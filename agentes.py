"""Codex y Cursor: lo que hacen distinto de Claude Code, para que el resto de la app no tenga que saberlo.

- Codex tiene hooks casi iguales a los de Claude Code (los instala instalador.py en ~/.codex/hooks.json, con
  --agente codex) y guarda cada sesión en ~/.codex/sessions/AAAA/MM/DD/rollout-*.jsonl: de ahí salen las
  filas de la isla, con sus tokens (otras_sesiones.py).
- Cursor corre solo los hooks de ~/.claude/settings.json: no hay que instalarle nada. Manda otros nombres
  (normalizar los pasa a los de Claude Code) y sus transcripts no tienen ni horas ni tokens: qué chats están
  trabajando lo va anotando el hook en ~/.wavemascot/cursor (anotar_cursor). No avisa cuando pide permiso.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

NOMBRES = {"claude": "Claude Code", "codex": "Codex", "cursor": "Cursor"}
CARPETA_CURSOR = Path.home() / ".wavemascot" / "cursor"
VISTOS = Path.home() / ".wavemascot" / "agentes"  # un archivo por agente cuyo hook ya corrió alguna vez

# Cursor -> Claude Code (en minúsculas: según de dónde cargue el hook manda "stop" o "Stop").
EVENTOS_CURSOR = {"stop": "Stop", "subagentstop": "SubagentStop", "beforesubmitprompt": "UserPromptSubmit",
                  "userpromptsubmit": "UserPromptSubmit"}


def carpeta_codex() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


# --- lo que mandan los hooks -------------------------------------------------------

def normalizar(evento: dict, agente: str = "") -> dict:
    """El evento con los nombres de Claude Code y de quién es, en "agente"."""
    if not evento:
        return evento
    # Un texto cortado puede traer medio emoji, que después no se puede guardar ni mostrar.
    evento = json.loads(json.dumps(evento, ensure_ascii=False).encode("utf-8", "replace"))
    if "cursor_version" not in evento:
        return {**evento, "agente": agente if agente in NOMBRES else "claude"}
    nombre = str(evento.get("hook_event_name") or "")
    evento = {**evento, "agente": "cursor", "hook_event_name": EVENTOS_CURSOR.get(nombre.lower(), nombre),
              "session_id": evento.get("conversation_id") or evento.get("session_id") or ""}
    carpetas = evento.get("workspace_roots")
    if not evento.get("cwd") and isinstance(carpetas, list) and carpetas:
        evento["cwd"] = ruta_de_cursor(str(carpetas[0]))
    if evento["hook_event_name"] == "SubagentStop":
        evento.setdefault("agent_type", evento.get("subagent_type") or "")
        evento.setdefault("last_assistant_message", evento.get("summary") or "")
    elif evento["hook_event_name"] == "Stop":
        evento.setdefault("last_assistant_message", ultimo_texto(evento.get("transcript_path")))
        if evento.get("status") == "error":
            evento["hook_event_name"] = "StopFailure"
    return evento


def ruta_de_cursor(ruta: str) -> str:
    """En Windows algunas versiones mandan "/c:/proyectos/x"."""
    return ruta[1:] if re.match(r"/[A-Za-z]:", ruta) else ruta


def ultimo_texto(ruta) -> str:
    """La última respuesta del transcript de Cursor ({"role", "message": {"content": [...]}} por línea)."""
    try:
        with open(ruta, "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - 400_000))
            lineas = f.read().splitlines()
    except (OSError, TypeError):
        return ""
    for linea in reversed(lineas):
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("role") != "assistant":
            continue
        mensaje = d.get("message")
        partes = mensaje.get("content") if isinstance(mensaje, dict) else mensaje
        texto = partes if isinstance(partes, str) else " ".join(
            str(p.get("text") or "") for p in (partes if isinstance(partes, list) else ())
            if isinstance(p, dict) and p.get("type") == "text")
        if texto.strip():
            return texto
    return ""


def titulo(evento: dict) -> str | None:
    """El título del chat si es de Codex o de Cursor; None si es de Claude Code (lo busca mascota.py)."""
    if evento.get("agente") == "codex":
        return titulos_codex().get(str(evento.get("session_id") or ""), "")
    if evento.get("agente") == "cursor":
        return str(leer_cursor(evento.get("session_id")).get("titulo") or "")
    return None


def marcar_visto(agente: str) -> None:
    """Su hook corrió: está conectado de verdad (en Codex, además, lo aprobaste en /hooks)."""
    if agente in ("", "claude") or (VISTOS / agente).exists():
        return
    try:
        VISTOS.mkdir(parents=True, exist_ok=True)
        (VISTOS / agente).touch()
    except OSError:
        pass


def visto(agente: str) -> bool:
    return (VISTOS / agente).exists()


def corto(texto: str, largo: int = 60) -> str:
    texto = " ".join(str(texto or "").split())
    return texto if len(texto) <= largo else texto[:largo - 1].rstrip() + "…"


# --- Codex ---------------------------------------------------------------------------

def titulos_codex(carpeta: Path | None = None) -> dict[str, str]:
    """{id: título} de session_index.jsonl (se le agregan líneas: vale la última de cada sesión)."""
    titulos = {}
    try:
        with open((carpeta or carpeta_codex()) / "session_index.jsonl", "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - 1_000_000))
            lineas = f.read().splitlines()
    except OSError:
        return titulos
    for linea in lineas:
        try:
            d = json.loads(linea)
            titulos[str(d["id"])] = corto(d["thread_name"])
        except (ValueError, KeyError, TypeError):
            continue
    return titulos


# --- Cursor --------------------------------------------------------------------------

def archivo_cursor(sesion, carpeta: Path | None = None) -> Path | None:
    sesion = re.sub(r"[^\w-]", "", str(sesion or ""))
    return (carpeta or CARPETA_CURSOR) / f"{sesion}.json" if sesion else None


def leer_cursor(sesion, carpeta: Path | None = None) -> dict:
    archivo = archivo_cursor(sesion, carpeta)
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8")) if archivo else {}
    except (OSError, ValueError):
        return {}
    return datos if isinstance(datos, dict) else {}


def anotar_cursor(evento: dict, ahora: float | None = None) -> None:
    """Un mensaje tuyo o el final de un turno en Cursor: queda anotado para que la isla lo muestre."""
    nombre, ahora = evento.get("hook_event_name"), ahora or time.time()
    archivo = archivo_cursor(evento.get("session_id"))
    if evento.get("agente") != "cursor" or not archivo or nombre not in ("UserPromptSubmit", "Stop", "StopFailure"):
        return
    datos = leer_cursor(evento["session_id"])
    datos.setdefault("inicio", ahora)
    datos.update(cwd=evento.get("cwd") or datos.get("cwd") or "",
                 transcript=evento.get("transcript_path") or datos.get("transcript") or "")
    if nombre == "UserPromptSubmit":
        datos["prompt"] = ahora
        datos["titulo"] = datos.get("titulo") or corto(evento.get("prompt"))
    else:
        datos["fin"] = ahora
    try:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = archivo.with_suffix(f".{os.getpid()}.tmp")
        temporal.write_text(json.dumps(datos), encoding="utf-8")  # en ASCII: puede venir medio emoji
        os.replace(temporal, archivo)
        for viejo in archivo.parent.iterdir():
            if ahora - viejo.stat().st_mtime > 86400:
                viejo.unlink(missing_ok=True)
    except OSError:
        pass
