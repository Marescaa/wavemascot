"""Los límites del plan de Claude: cuánto va usado de la sesión de 5 horas y de la semana, y cuándo se renuevan.

Se los pregunta a Claude Code con `claude -p /usage`, que contesta solo (no usa el modelo ni gasta tokens). Así la app
nunca toca la cuenta ni sus credenciales. Va sin los hooks ni los plugins de la persona, para que no avise de sí mismo.

La respuesta se guarda en cache/limites.json, que comparten la isla y los ajustes: la pregunta la hace el primero que la
encuentra vieja, en un hilo aparte.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import mascota as m

CADA = 300          # segundos entre una pregunta y la siguiente
CADA_MIRANDO = 60   # lo mismo, con la sección Uso a la vista
REINTENTO = 60      # lo mismo, si la última vez no contestó y antes sí
VIEJO = 1800        # pasado este tiempo sin respuesta, no se muestra más
PAUSA = 3           # antes de volver a preguntar, si contestó sin los límites
ESPERA = 30         # lo que se espera a Claude Code
TIPOS = {"session": "sesion", "weekly_all": "semana", "weekly_scoped": "modelo"}

_preguntando = threading.Lock()


def archivo() -> Path:
    return m.CONFIG_DIR / "cache" / "limites.json"


def buscar_claude() -> str | None:
    """El comando claude. Al arrancar con la sesión el PATH es mínimo: se mira también donde se suele instalar."""
    casa = Path.home()
    lugares = [str(casa / ".local" / "bin"), str(casa / ".claude" / "local"), "/opt/homebrew/bin", "/usr/local/bin"]
    if sys.platform == "win32":
        lugares.append(str(Path(os.environ.get("APPDATA", casa)) / "npm"))
    return shutil.which("claude") or shutil.which("claude", path=os.pathsep.join(lugares))


def interpretar(salida: str) -> list[dict]:
    """[{"tipo": "sesion" | "semana" | "modelo", "nombre", "usado": 0 a 100, "renueva"}] de los mensajes de Claude Code
    (uno por línea). Con una clave de API, o con una versión vieja, no viene el informe: []."""
    for linea in salida.splitlines():
        informe = json.loads(linea).get("usage_report") if '"usage_report"' in linea else None
        if informe:
            break
    else:
        return []
    limites = []
    for x in (informe.get("rate_limits") or {}).get("limits") or []:
        tipo = TIPOS.get(x.get("kind"))
        nombre = (((x.get("scope") or {}).get("model") or {}).get("display_name") or "") if tipo == "modelo" else ""
        if not tipo or x.get("percent") is None or (tipo == "modelo" and not nombre):
            continue
        renueva = datetime.fromisoformat(x["resets_at"].replace("Z", "+00:00")).timestamp() if x.get("resets_at") else None
        limites.append({"tipo": tipo, "nombre": nombre, "usado": max(0.0, min(100.0, float(x["percent"]))),
                        "renueva": renueva})
    return limites


def preguntar() -> list[dict]:
    """Pregunta, y si el informe viene sin los límites, una vez más: cuando Claude Code contesta con lo que tenía
    guardado los manda vacíos, y mientras tanto los actualiza."""
    salida = _correr()
    limites = interpretar(salida)
    if not limites and '"rate_limits"' in salida:
        time.sleep(PAUSA)
        limites = interpretar(_correr())
    return limites


def _correr() -> str:
    claude = buscar_claude()
    if not claude:
        return ""
    carpeta = archivo().parent  # una carpeta sin proyecto: que no lea ningún CLAUDE.md
    carpeta.mkdir(parents=True, exist_ok=True)
    entorno = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")}
    r = subprocess.run([claude, "-p", "/usage", "--output-format", "stream-json", "--verbose",
                        "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config"],
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=ESPERA, cwd=carpeta, env=entorno,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.decode("utf-8")


def _cargar() -> dict:
    try:
        d = json.loads(archivo().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def prendidos() -> bool:
    return m.cargar_config()["uso"]["limites"]


def leer(ahora: float | None = None) -> list[dict]:
    """Lo último que se supo, sin lo que ya se renovó; [] si no se sabe, quedó viejo o están apagados."""
    if not prendidos():
        return []
    ahora, d = ahora or time.time(), _cargar()
    try:
        if not 0 <= ahora - d["hora"] < VIEJO:
            return []
        return [x for x in d["limites"] if not x["renueva"] or x["renueva"] > ahora]
    except (KeyError, TypeError):
        return []


def _actualizar() -> None:
    try:
        d = dict(_cargar(), intento=time.time())
        try:
            limites = preguntar()
            if limites:
                d.update(hora=time.time(), limites=limites)
        except Exception as e:  # sin red, sin sesión iniciada, una versión que contesta otra cosa...
            m.log(f"[limites] no se pudieron leer: {type(e).__name__}")
        ruta = archivo()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        nuevo = ruta.with_suffix(f".{os.getpid()}.tmp")
        nuevo.write_text(json.dumps(d), encoding="utf-8")
        os.replace(nuevo, ruta)
    except OSError as e:
        m.log(f"[limites] no se pudieron guardar: {e}")
    finally:
        _preguntando.release()


def pedir(cada: float = CADA) -> bool:
    """Los vuelve a preguntar en un hilo, si lo que hay es más viejo que `cada`."""
    if not prendidos():
        return False
    d = _cargar()
    intento, hora_ = d.get("intento", 0), d.get("hora")
    if hora_ and hora_ < intento:  # (si nunca los dio, como con una clave de API, no hay apuro)
        cada = min(cada, REINTENTO)
    if 0 <= time.time() - intento < cada:
        return False
    if not _preguntando.acquire(blocking=False):
        return False
    threading.Thread(target=_actualizar, daemon=True).start()
    return True


def falta(renueva: float, ahora: float | None = None) -> str:
    """"3 d 22 h", "4 h 39" o "12 min"."""
    minutos = max(0, round((renueva - (ahora or time.time())) / 60))
    if minutos >= 1440:
        return f"{minutos // 1440} d {minutos % 1440 // 60} h"
    return f"{minutos // 60} h {minutos % 60:02d}" if minutos >= 60 else f"{minutos} min"


def hora(renueva: float, ahora: float | None = None) -> str:
    """"20:10" si es hoy; si no, "03/01 14:00"."""
    cuando, hoy = datetime.fromtimestamp(renueva), datetime.fromtimestamp(ahora or time.time())
    return f"{cuando:%H:%M}" if cuando.date() == hoy.date() else f"{cuando:%d/%m %H:%M}"
