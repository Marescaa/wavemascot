"""Las sesiones de Codex, de Antigravity y de Cursor para la isla (las de Claude Code las lee seguimiento.py)."""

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


def sin_comillas(valor) -> str:
    """agy guarda cada argumento como JSON: un texto viene con sus comillas y sus barras."""
    try:
        return str(json.loads(valor))
    except (ValueError, TypeError):
        return str(valor)


class TranscriptAgy(seguimiento.Transcript):
    """Un transcript.jsonl de Antigravity: un paso por línea ({"type", "status", "created_at", "tool_calls"...}).
    created_at es cuándo empezó el paso, y la línea se escribe cuando terminó."""

    def __init__(self, ruta: Path):
        super().__init__(ruta)
        self.es_agente, self.padre = False, ""
        self.primer_mensaje = self.ultimo_texto = ""
        self.cerro = False  # la última línea es el final de un turno
        self.mensaje = 0.0  # cuándo escribiste por última vez
        self.respuestas = 0
        self.pedido: tuple[str, str] = ("", "")  # la última herramienta que pidió y con qué
        self.esperan: list[TranscriptAgy] = []   # él o sus subagentes, los que esperan un permiso tuyo

    @property
    def sesion(self) -> str:
        return self.ruta.parents[2].name  # brain/<id>/.system_generated/logs/transcript.jsonl

    def leer(self, pedazo: int = 8_000_000) -> bool:
        hubo = super().leer(pedazo)
        if hubo and self.cerro and self.fin is not None:
            try:
                escrito = self.ruta.stat().st_mtime
            except OSError:
                return hubo
            if escrito > self.fin:  # el turno terminó cuando se escribió, no cuando empezó su último paso
                if self.turnos and self.turnos[-1][0] == self.fin:
                    self.turnos[-1] = (escrito, self.turnos[-1][1] + escrito - self.fin)
                self.fin = escrito
                self.marcar_hora(escrito)
        return hubo

    def _procesar(self, linea: bytes) -> None:
        d = json.loads(linea)
        if not isinstance(d, dict):
            return
        momento, tipo, previa = seguimiento.hora(d.get("created_at")), d.get("type"), self.actividad
        if momento is None:
            return
        self.marcar_hora(momento)
        self.actividad = max(self.actividad or momento, momento)
        self.cerro = False
        if tipo == "USER_INPUT":
            self.mensaje = momento
            texto = agentes.pedido_agy(d.get("content"))
            self.primer_mensaje = self.primer_mensaje or agentes.corto(texto)
            colgado = previa is not None and momento - previa > seguimiento.COLGADA
            if not self.en_curso() or colgado:  # si no, es un mensaje en cola
                self.empezar_turno(momento)
                self.ultimo_texto = agentes.corto(texto, 300)
                self.largo = len(texto)
                self.herramienta_pendiente = False
        elif tipo == "SYSTEM_MESSAGE":  # el informe de un subagente, una tarea que terminó... puede hacerlo seguir
            if not self.en_curso():
                self.despertador = momento
        elif tipo == "PLANNER_RESPONSE":
            self.respuesta(d, momento)
        elif tipo == "CHECKPOINT":  # resumió la conversación: son tokens gastados
            self.sumar(d)
        elif d.get("status") != "RUNNING":  # el resultado de una herramienta
            self.herramienta_pendiente = False

    def sumar(self, d: dict) -> int:
        entrada, cache, salida = (int(d.get(c) or 0) for c in ("input_tokens", "cache_read_tokens", "output_tokens"))
        self.entrada += entrada
        self.cache += cache
        self.salida += salida
        self.tokens_desde_prompt += entrada + salida
        return entrada + cache

    def respuesta(self, d: dict, momento: float) -> None:
        if not self.en_curso():  # siguió sin que escribas
            self.empezar_turno(self.despertador or momento)
        self.respuestas += 1
        self.contexto = self.sumar(d) or self.contexto
        pedidas = [x for x in d.get("tool_calls") or () if isinstance(x, dict) and x.get("name")]
        for x in pedidas:
            self.herramienta = str(x["name"])
            args = x.get("args") if isinstance(x.get("args"), dict) else {}
            self.pedido = self.herramienta, next((sin_comillas(args[c]) for c in ("CommandLine", "Path", "Url", "ToolName", "query")
                                                  if args.get(c)), "")
            if len(self.pasos) < seguimiento.MAX_PASOS:
                self.pasos.append(round(max(0.0, momento - self.prompt), 1))
                if self.herramienta == "update_steps" and self.anotar_plan(x.get("args")):
                    self.avances.append((self.pasos[-1], *self.avance()))
        self.herramienta_pendiente = bool(pedidas)
        if not pedidas:
            self.terminar_turno(momento)
            self.cerro = True

    def anotar_plan(self, args) -> bool:
        pasos = args.get("steps") if isinstance(args, dict) else None
        try:
            pasos = json.loads(pasos) if isinstance(pasos, str) else pasos
        except ValueError:
            return False
        if not isinstance(pasos, list):
            return False
        return self.plan.anotar("update_plan", {"items": [
            {"status": "completed" if p.get("status") == "done" else p.get("status", "pending")}
            for p in pasos if isinstance(p, dict)]})


class SesionesAgy:
    """Las conversaciones de Antigravity (el CLI) que se movieron hace poco, ya leídas."""

    def __init__(self, carpeta: Path | None = None):
        self.carpeta = carpeta or agentes.carpeta_agy()
        self.transcripts: dict[Path, TranscriptAgy] = {}
        self.vistas: set[str] = set()    # las carpetas que ya se miraron
        self.conocidos: set[Path] = set()  # los transcripts que se movieron hace poco
        self.repasado = 0.0

    def archivos(self, ahora: float, ventana: float, todos: bool = False) -> list[tuple[float, Path]]:
        """Los recientes y las conversaciones nuevas se miran siempre; las viejas, cada REPASO segundos."""
        raiz = self.carpeta / "brain"
        try:
            carpetas = set(os.listdir(raiz))
        except OSError:
            return []
        repaso = todos or ahora - self.repasado > REPASO
        candidatos = {raiz / c / ".system_generated" / "logs" / "transcript.jsonl"
                      for c in (carpetas if repaso else carpetas - self.vistas)}
        if not repaso:
            candidatos |= self.conocidos
        recientes, sin_transcript = [], set()
        for archivo in candidatos:
            try:
                mtime = archivo.stat().st_mtime
            except OSError:  # recién creada: todavía no escribió nada
                sin_transcript.add(archivo.parents[2].name)
                continue
            if ahora - mtime < ventana:
                recientes.append((mtime, archivo))
        if not todos:
            self.repasado = ahora if repaso else self.repasado
            self.vistas = carpetas - sin_transcript
            self.conocidos = {archivo for _, archivo in recientes}
        return sorted(recientes, reverse=True)

    def para_aprender(self, ahora: float, ventana: float) -> list[tuple[float, Path]]:
        """Los de tus chats (sin subagentes), para el historial de duraciones."""
        indice = agentes.indice_agy(self.carpeta)
        return [(mtime, archivo) for mtime, archivo in self.archivos(ahora, ventana, todos=True)
                if not indice.get(archivo.parents[2].name, {}).get("padre")]

    def leer(self, ahora: float) -> list[tuple[TranscriptAgy, int, int]]:
        """[(transcript de un chat, agentes activos, tokens de sus agentes)]."""
        vivos = {}
        for _, archivo in self.archivos(ahora, seguimiento.ACTIVA):
            t = vivos[archivo] = self.transcripts.get(archivo) or TranscriptAgy(archivo)
            t.leer()
        self.transcripts = vivos
        indice = agentes.indice_agy(self.carpeta) if vivos else {}
        for t in vivos.values():
            dato = indice.get(t.sesion, {})
            t.padre = self.raiz(t.sesion, indice)
            # Sin índice: a los subagentes no les escribís vos.
            t.es_agente = bool(t.padre) or not dato and not t.primer_mensaje
            t.titulo, t.cwd = dato.get("titulo") or t.primer_mensaje, dato.get("cwd") or ""
            # Si lo cortás no queda escrito en el transcript, pero el índice dice que está quieto desde entonces.
            cuando = seguimiento.hora(dato.get("cuando")) if dato.get("estado") == "IDLE" else None
            if cuando and t.en_curso() and cuando > t.prompt and cuando >= (t.actividad or 0):
                t.terminar_turno(cuando)
        salida = []
        for t in vivos.values():
            if t.es_agente:
                continue
            suyos = [a for a in vivos.values() if a.es_agente and a.padre == t.sesion]
            activos = sum(1 for a in suyos if a.trabajando(ahora) and ahora - (a.ultima or 0) < seguimiento.AGENTE_VIVO)
            t.esperan = [x for x in (t, *suyos) if x.herramienta_pendiente and indice.get(x.sesion, {}).get("espera")]
            salida.append((t, activos, sum(a.tokens for a in suyos)))
        return salida

    @staticmethod
    def raiz(sesion: str, indice: dict[str, dict]) -> str:
        """El chat del que cuelga un subagente (o un subagente de un subagente); "" si es un chat."""
        padre = ""
        for _ in range(20):
            arriba = indice.get(padre or sesion, {}).get("padre")
            if not arriba:
                break
            padre = arriba
        return padre


class AvisosAgy:
    """Lo que Antigravity no avisa con un hook, visto desde las sesiones ya leídas: que le escribiste ("pensando")
    y que espera un permiso o una respuesta tuya. Devuelve cómo llamar a mascota.py, que decide si se muestra."""

    def __init__(self, desde: float):
        self.desde = desde                    # lo de antes de abrir la isla no se avisa
        self.mensajes: dict[str, float] = {}
        self.esperas: dict[str, tuple] = {}   # la última espera vista de cada chat
        self.avisadas: dict[str, tuple] = {}

    def nuevos(self, sesiones: list[dict]) -> list[list[str]]:
        salida = []
        for s in sesiones:
            dato = s.get("agy")
            if not dato:
                continue
            ident, espera = s["id"], tuple(dato["espera"])
            evento = {"conversationId": ident, "cwd": dato["cwd"], "ventana": s.get("ventana") or 0}
            if dato["mensaje"] > self.mensajes.get(ident, self.desde):
                self.mensajes[ident] = dato["mensaje"]
                if s["trabajando"]:
                    salida.append(["--estado", "pensando", "--agente", "agy", "--evento", json.dumps(
                        {**evento, "hookEventName": "UserPromptSubmit", "lastUserInput": dato["texto"][:300]})])
            # Dos vueltas seguidas: el índice tarda un segundo en enterarse de que ya contestaste.
            if espera and espera == self.esperas.get(ident) and espera != self.avisadas.get(ident):
                self.avisadas[ident] = espera
                herramienta, detalle = dato["pedido"]
                usar = "AskUserQuestion" if herramienta == "ask_question" else herramienta  # (así lo traduce mascota.py)
                aviso = ["--estado", "permiso", "--agente", "agy", "--evento", json.dumps(
                    {**evento, "hookEventName": "Notification", "message": f"needs your permission to use {usar}"})]
                salida.append(aviso + ([f"--detalle={' '.join(detalle.split())[:120]}"] if detalle.strip() else []))
            self.esperas[ident] = espera
        return salida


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
