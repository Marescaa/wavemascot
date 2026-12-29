"""Las sesiones de Codex y de Cursor para la isla (las de Claude Code las lee seguimiento.py)."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

import agentes
import seguimiento

REPASO = 60.0  # cada cuánto se buscan sesiones de Codex retomadas (siguen en la carpeta del día que empezaron)


class TranscriptCodex(seguimiento.Transcript):
    """Un rollout-*.jsonl de Codex. Lleva las mismas cuentas que un transcript de Claude Code: cambia solo cómo
    está escrita cada línea ({"timestamp", "type", "payload"})."""

    def __init__(self, ruta: Path):
        super().__init__(ruta)
        self.ident = self.ruta.stem[-36:]  # rollout-<fecha>-<uuid>
        self.meta = False
        self.es_agente, self.padre = False, ""
        self.primer_mensaje = ""
        self.total = 0

    @property
    def sesion(self) -> str:
        return self.ident

    def _procesar(self, linea: bytes) -> None:
        if len(linea) > 200_000 and b'_output"' in linea[:400]:  # la salida de una herramienta: solo la hora
            m = re.search(rb'"timestamp":\s*"([^"]+)"', linea[:400])
            self.anotar_hora(seguimiento.hora(m.group(1).decode()) if m else None)
            self.herramienta_pendiente = False
            return
        d = json.loads(linea)
        momento, tipo, datos = seguimiento.hora(d.get("timestamp")), d.get("type"), d.get("payload")
        if not isinstance(datos, dict):
            return
        if tipo == "session_meta":
            self.empezar_sesion(datos, momento)
            return
        self.anotar_hora(momento)
        if tipo == "event_msg":
            self.evento(datos, momento)
        elif tipo == "response_item":
            self.item(datos, momento)

    def anotar_hora(self, momento: float | None) -> None:
        self.marcar_hora(momento)
        if momento is not None:
            self.actividad = max(self.actividad or momento, momento)

    def empezar_sesion(self, datos: dict, momento: float | None) -> None:
        if self.meta:  # una bifurcada trae después la de su original: vale la primera
            return
        self.meta = True
        self.marcar_hora(momento)
        self.ident = str(datos.get("id") or self.ident)
        self.cwd = str(datos.get("cwd") or "")
        fuente = datos.get("source")
        raiz = str(datos.get("session_id") or "")
        self.padre = str(datos.get("parent_thread_id") or "") or (raiz if raiz != self.ident else "")
        # Los hilos que Codex abre solo (subagentes, revisiones, resumir memorias) no son chats tuyos.
        self.es_agente = bool(self.padre) or isinstance(fuente, dict) and ("subagent" in fuente or "internal" in fuente) \
            or datos.get("thread_source") in ("subagent", "guardian_review", "memory_consolidation")

    def evento(self, datos: dict, momento: float | None) -> None:
        tipo = datos.get("type")
        if tipo in ("task_started", "turn_started"):
            self.empezar_turno(momento)
            self.herramienta_pendiente = False
        elif tipo in ("task_complete", "turn_complete", "turn_aborted"):
            self.terminar_turno(momento)
            self.herramienta_pendiente = False
        elif tipo == "user_message":
            self.mensaje(datos.get("message"))
        elif tipo == "token_count" and isinstance(datos.get("info"), dict):
            self.contar_tokens(datos["info"])

    def contar_tokens(self, info: dict) -> None:
        """Codex da el total de la sesión; lo que entra incluye lo leído de la caché, que va aparte."""
        def numeros(uso) -> tuple[int, int, int]:
            uso = uso if isinstance(uso, dict) else {}
            entrada, cache = int(uso.get("input_tokens") or 0), int(uso.get("cached_input_tokens") or 0)
            return max(0, entrada - cache), cache, int(uso.get("output_tokens") or 0)

        self.entrada, self.cache, self.salida = numeros(info.get("total_token_usage"))
        nuevos = self.tokens - self.total
        self.total = self.tokens
        self.tokens_desde_prompt += max(0, nuevos)
        entrada, cache, _ = numeros(info.get("last_token_usage"))
        self.contexto = entrada + cache

    def mensaje(self, texto) -> None:
        texto = texto if isinstance(texto, str) else ""
        if not texto.strip() or texto.lstrip().startswith(("<", "# AGENTS.md")):  # contexto que agrega Codex
            return
        self.primer_mensaje = self.primer_mensaje or agentes.corto(texto)
        self.largo = self.largo or len(texto)

    def item(self, datos: dict, momento: float | None) -> None:
        tipo = str(datos.get("type") or "")
        if tipo.endswith("_output"):
            self.herramienta_pendiente = False
        elif tipo.endswith("_call"):  # function_call, custom_tool_call, local_shell_call, web_search_call...
            nombre = str(datos.get("name") or {"local_shell_call": "shell", "web_search_call": "web_search"}.get(tipo, ""))
            self.herramienta = nombre or self.herramienta
            self.herramienta_pendiente = tipo != "web_search_call"  # esa queda escrita cuando ya terminó
            if momento is not None and self.prompt is not None and len(self.pasos) < seguimiento.MAX_PASOS:
                self.pasos.append(round(max(0.0, momento - self.prompt), 1))
                if nombre == "update_plan":
                    entrada = json.loads(datos.get("arguments") or "{}")
                    if self.plan.anotar(nombre, {"items": entrada.get("plan")}):
                        self.avances.append((self.pasos[-1], *self.avance()))
        elif tipo == "message" and datos.get("role") == "user":
            self.mensaje(" ".join(str(c.get("text") or "") for c in datos.get("content") or ()
                                  if isinstance(c, dict)))


class SesionesCodex:
    """Los rollouts que se movieron hace poco, ya leídos."""

    def __init__(self, carpeta: Path | None = None):
        self.carpeta = carpeta or agentes.carpeta_codex()
        self.transcripts: dict[Path, TranscriptCodex] = {}
        self.titulos: dict[str, str] = {}
        self.conocidos: set[Path] = set()  # los de otros días que se movieron hace poco
        self.repasado = self.indice = 0.0

    def archivos(self, ahora: float, ventana: float, todos: bool = False) -> list[tuple[float, Path]]:
        """Los de hoy y ayer se miran siempre; todos los demás, cada REPASO segundos."""
        raiz = self.carpeta / "sessions"
        if not raiz.is_dir():
            return []
        if todos or ahora - self.repasado > REPASO:
            candidatos = set(raiz.glob("*/*/*/rollout-*.jsonl"))
        else:
            candidatos = set(self.conocidos)
            for dia in (ahora, ahora - 86400):
                candidatos.update((raiz / f"{datetime.fromtimestamp(dia):%Y/%m/%d}").glob("rollout-*.jsonl"))
        recientes = []
        for archivo in candidatos:
            try:
                mtime = archivo.stat().st_mtime
            except OSError:
                continue
            if ahora - mtime < ventana:
                recientes.append((mtime, archivo))
        if not todos:
            if ahora - self.repasado > REPASO:
                self.repasado = ahora
            self.conocidos = {archivo for _, archivo in recientes}
        return sorted(recientes, reverse=True)

    def leer(self, ahora: float) -> list[tuple[TranscriptCodex, int, int]]:
        """[(transcript de un chat, agentes activos, tokens de sus agentes)]."""
        vivos = {}
        for _, archivo in self.archivos(ahora, seguimiento.ACTIVA):
            t = vivos[archivo] = self.transcripts.get(archivo) or TranscriptCodex(archivo)
            t.leer()
        self.transcripts = vivos
        self.leer_titulos()
        chats = [t for t in vivos.values() if not t.es_agente]
        salida = []
        for t in chats:
            suyos = [a for a in vivos.values() if a.es_agente and a.padre == t.sesion]
            t.titulo = self.titulos.get(t.sesion) or t.primer_mensaje
            activos = sum(1 for a in suyos if a.trabajando(ahora) and ahora - (a.ultima or 0) < seguimiento.AGENTE_VIVO)
            salida.append((t, activos, sum(a.tokens for a in suyos)))
        return salida

    def leer_titulos(self) -> None:
        try:
            cuando = (self.carpeta / "session_index.jsonl").stat().st_mtime
        except OSError:
            return
        if cuando != self.indice:
            self.indice, self.titulos = cuando, agentes.titulos_codex(self.carpeta)


def sesiones_cursor(ahora: float, carpeta: Path | None = None) -> list[dict]:
    """[{id, cwd, titulo, inicio, prompt, ultima, trabajando}] de los chats de Cursor que se movieron hace poco."""
    salida = []
    try:
        archivos = list((carpeta or agentes.CARPETA_CURSOR).glob("*.json"))
    except OSError:
        return salida
    for archivo in archivos:
        datos = agentes.leer_cursor(archivo.stem, archivo.parent)
        try:
            prompt, fin = float(datos.get("prompt") or 0), float(datos.get("fin") or 0)
            inicio = float(datos.get("inicio") or prompt or fin)
        except (TypeError, ValueError):
            continue
        ultima = max(prompt, fin)
        if prompt > fin and datos.get("transcript"):  # mientras trabaja lo va escribiendo
            try:
                ultima = max(ultima, os.stat(datos["transcript"]).st_mtime)
            except (OSError, TypeError, ValueError):
                pass
        if not ultima or ahora - ultima > seguimiento.ACTIVA:
            continue
        salida.append({"id": archivo.stem, "cwd": str(datos.get("cwd") or ""), "titulo": str(datos.get("titulo") or ""),
                       "inicio": inicio, "prompt": prompt, "ultima": ultima,
                       "trabajando": prompt > fin and ahora - ultima < seguimiento.COLGADA})
    return salida
