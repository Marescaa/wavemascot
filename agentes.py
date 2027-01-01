"""Codex, Cursor y Antigravity: lo que hacen distinto de Claude Code, para que el resto de la app no tenga que saberlo.

- Codex tiene hooks casi iguales a los de Claude Code (los instala instalador.py en ~/.codex/hooks.json, con
  --agente codex) y guarda cada sesión en ~/.codex/sessions/AAAA/MM/DD/rollout-*.jsonl: de ahí salen las
  filas de la isla, con sus tokens (otras_sesiones.py).
- Cursor corre solo los hooks de ~/.claude/settings.json: no hay que instalarle nada. Manda otros nombres
  (normalizar los pasa a los de Claude Code) y sus transcripts no tienen ni horas ni tokens: qué chats están
  trabajando lo va anotando el hook en ~/.wavemascot/cursor (anotar_cursor). No avisa cuando pide permiso.
- Antigravity (el CLI, agy) tiene un solo hook nuestro, Stop, en ~/.gemini/config/hooks.json: los otros corren
  antes de cada llamada al modelo o herramienta y la demorarían. Las filas de la isla salen de sus transcripts
  (~/.gemini/antigravity-cli/brain/<id>/.system_generated/logs) y de su índice de conversaciones (indice_agy).
  De ahí mismo la isla ve cuándo le escribís y cuándo espera un permiso, y avisa (otras_sesiones.AvisosAgy).
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

NOMBRES = {"claude": "Claude Code", "codex": "Codex", "cursor": "Cursor", "agy": "Antigravity"}
CARPETA_CURSOR = Path.home() / ".wavemascot" / "cursor"
VISTOS = Path.home() / ".wavemascot" / "agentes"  # un archivo por agente cuyo hook ya corrió alguna vez

# Cursor -> Claude Code (en minúsculas: según de dónde cargue el hook manda "stop" o "Stop").
EVENTOS_CURSOR = {"stop": "Stop", "subagentstop": "SubagentStop", "beforesubmitprompt": "UserPromptSubmit",
                  "userpromptsubmit": "UserPromptSubmit"}


def carpeta_codex() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def carpeta_agy() -> Path:
    return Path.home() / ".gemini" / "antigravity-cli"


# --- lo que mandan los hooks -------------------------------------------------------

def normalizar(evento: dict, agente: str = "") -> dict:
    """El evento con los nombres de Claude Code y de quién es, en "agente"."""
    if not evento:
        return evento
    # Un texto cortado puede traer medio emoji, que después no se puede guardar ni mostrar.
    evento = json.loads(json.dumps(evento, ensure_ascii=False).encode("utf-8", "replace"))
    if agente == "agy":
        return normalizar_agy(evento)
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


def normalizar_agy(evento: dict) -> dict:
    """El Stop de Antigravity: también lo manda cuando lo cortás, cuando falla y cuando termina un subagente."""
    nombre, motivo = str(evento.get("hookEventName") or ""), str(evento.get("terminationReason") or "")
    carpetas, sesion = evento.get("workspacePaths"), str(evento.get("conversationId") or "")
    transcript = evento.get("transcriptPath") or ""
    salida = {"agente": "agy", "hook_event_name": nombre, "session_id": sesion, "transcript_path": transcript,
              "cwd": evento.get("cwd") or (carpetas[0] if isinstance(carpetas, list) and carpetas else ""),
              "prompt": evento.get("lastUserInput") or ""}
    if nombre != "Stop":  # los que arma la isla (AvisosAgy)
        salida.update({c: evento[c] for c in ("message", "ventana") if evento.get(c)})
        return salida
    if motivo == "USER_CANCELED":
        salida["status"] = "aborted"
    if (evento.get("rootConversationId") or sesion) != sesion:
        salida["hook_event_name"] = "SubagentStop"
    elif motivo == "ERROR" or motivo.startswith("MAX_"):
        return {**salida, "hook_event_name": "StopFailure", "error": motivo,
                "error_details": str(evento.get("error") or "")}
    salida["last_assistant_message"] = turno_agy(transcript)[1]
    return salida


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
    """El título del chat si es de Codex, de Cursor o de Antigravity; None si es de Claude Code (lo busca mascota.py)."""
    if evento.get("agente") == "codex":
        return titulos_codex().get(str(evento.get("session_id") or ""), "")
    if evento.get("agente") == "cursor":
        return str(leer_cursor(evento.get("session_id")).get("titulo") or "")
    if evento.get("agente") == "agy":
        return indice_agy().get(str(evento.get("session_id") or ""), {}).get("titulo", "")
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


# --- Antigravity ---------------------------------------------------------------------

def pedido_agy(contenido) -> str:
    """Lo que escribiste vos: agy lo guarda entre etiquetas, con la hora y otros datos atrás."""
    contenido = contenido if isinstance(contenido, str) else ""
    m = re.search(r"<USER_REQUEST>(.*?)(?:</USER_REQUEST>|$)", contenido, re.S)
    return (m.group(1) if m else contenido).strip()


def turno_agy(ruta) -> tuple[str, str]:
    """(la hora de tu último mensaje, la última respuesta) del transcript."""
    hora = respuesta = ""
    try:
        with open(ruta, "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - 4_000_000))
            lineas = f.read().splitlines()
    except (OSError, TypeError):
        return hora, respuesta
    for linea in reversed(lineas):
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        if d.get("type") == "USER_INPUT":
            return str(d.get("created_at") or ""), respuesta
        if d.get("type") == "PLANNER_RESPONSE" and not respuesta and isinstance(d.get("content"), str):
            respuesta = d["content"].strip()
    return hora, respuesta


def inicio_agy(ruta) -> float | None:
    """Cuándo mandaste el último mensaje."""
    try:
        return datetime.fromisoformat(turno_agy(ruta)[0].replace("Z", "+00:00")).timestamp()
    except (ValueError, OSError, OverflowError):
        return None


def indice_agy(carpeta: Path | None = None) -> dict[str, dict]:
    """{id: {titulo, cwd, padre, estado, cuando, espera}} de las últimas conversaciones. Se lee sin escribir nada; si
    otra versión de agy lo cambia, queda vacío y las filas salen igual, con lo que diga el transcript."""
    ruta = (carpeta or carpeta_agy()) / "conversation_summaries.db"
    if not ruta.is_file():
        return {}
    filas = []
    for modo in ("mode=ro", "immutable=1"):  # (cerrado del todo, el modo normal puede querer crear archivos)
        try:
            conexion = sqlite3.connect(f"{ruta.resolve().as_uri()}?{modo}", uri=True, timeout=0.5)
            try:
                columnas = {c[1] for c in conexion.execute("PRAGMA table_info(conversation_summaries)")}
                filas = conexion.execute(
                    "SELECT conversation_id, title, workspace_uris, parent_conversation_id, status, last_modified_time, "
                    + ("has_waiting_steps" if "has_waiting_steps" in columnas else "0")
                    + " FROM conversation_summaries ORDER BY last_modified_time DESC LIMIT 300").fetchall()
            finally:
                conexion.close()
            break
        except sqlite3.Error:
            continue
    salida = {}
    for ident, titulo_, carpetas, padre, estado, cuando, espera in filas:
        try:
            uri = (json.loads(carpetas or "[]") or [""])[0]
            cwd = url2pathname(urlparse(uri).path) if str(uri).startswith("file:") else ""
        except (ValueError, TypeError, KeyError, OSError):
            cwd = ""
        salida[str(ident)] = {"titulo": corto(titulo_), "cwd": cwd, "padre": str(padre or ""),
                              "estado": str(estado or "").rsplit("_", 1)[-1],
                              "espera": bool(espera),  # te pide un permiso o te pregunta algo
                              "cuando": re.sub(r"\.\d+", "", str(cuando or ""))}
    return salida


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
