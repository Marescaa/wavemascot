"""Los límites del plan: cuánto va usado de la sesión de 5 horas y de la semana, y cuándo se renuevan.

Solo se leen archivos de esta compu, como con los tokens: ni internet, ni credenciales, ni programas que se abran.
- Claude Code los recibe con cada respuesta. El complemento que pone el instalador (crear_complemento) los anota en
  cache/limites-claude.json al terminar cada una.
- Codex los escribe en los rollouts de sus chats, junto con los tokens.
- Cursor no los deja en el disco.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import agentes
import idiomas
import mascota as m
import seguimiento

SESION = 5 * 3600
SEMANA = 7 * 86400   # un dato más viejo que esto ya no dice nada
COLAS = (256 * 1024, 4 * 1024 * 1024)  # cuánto del final de un rollout se lee; lo segundo, si no estaba ahí
VENTANAS = {"sesion": SESION, "semana": SEMANA}
CLAUDE = {"five_hour": "sesion", "seven_day": "semana"}

_claude: tuple[tuple, list[dict]] = ((), [])        # (fecha y tamaño del archivo, lo que decía)
_codex: dict[Path, tuple[tuple, list[dict]]] = {}   # lo mismo, por rollout


def archivo_claude() -> Path:
    return m.CONFIG_DIR / "cache" / "limites-claude.json"


def limite(agente: str, tipo: str, usado, renueva, hora_: float) -> dict:
    """Con lo que no puede ser afuera: una fecha imposible rompería los textos."""
    renueva, tope = float(renueva or 0), hora_ + (SESION if tipo == "sesion" else SEMANA) + 86400
    if not (hora_ > 0 and 0 <= float(usado) < 1e6):
        raise ValueError("un límite sin sentido")
    return {"agente": agente, "tipo": tipo, "usado": min(100.0, float(usado)),
            "renueva": renueva if hora_ - 86400 < renueva < tope else None, "hora": hora_}


def interpretar_claude(texto: str) -> list[dict]:
    """{"hora": ms, "limites": [{"kind", "percentUsed", "resetsAt"}]}, como lo escribe el complemento."""
    d = json.loads(texto)
    salida = []
    for x in d["limites"]:
        try:
            if x["kind"] in CLAUDE:
                salida.append(limite("claude", CLAUDE[x["kind"]], x["percentUsed"], seguimiento.hora(x.get("resetsAt")),
                                     d["hora"] / 1000))
        except (KeyError, TypeError, ValueError):  # uno raro no se lleva puesto al otro
            continue
    if not salida:
        raise ValueError("sin límites")
    return salida


def de_claude() -> list[dict]:
    global _claude
    try:
        dato = archivo_claude().stat()
        marca = (dato.st_mtime_ns, dato.st_size)
        if marca != _claude[0]:
            _claude = marca, interpretar_claude(archivo_claude().read_text(encoding="utf-8"))
    except FileNotFoundError:
        _claude = (), []
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        pass  # se estaba escribiendo: vale lo de antes, y se vuelve a leer en un rato
    return _claude[1]


def interpretar_codex(lineas: list[bytes]) -> list[dict]:
    """El último aviso de tokens con límites. primary y secondary no dicen cuál es cuál: lo dice su duración."""
    for linea in reversed(lineas):
        if b'"rate_limits"' not in linea or b'"token_count"' not in linea:
            continue
        try:
            d = json.loads(linea)
            datos = d["payload"]["rate_limits"]
            if not datos or datos.get("limit_id") not in (None, "codex"):  # los otros son de un modelo aparte
                continue
            momento, salida = seguimiento.hora(d.get("timestamp")), {}
            for clave, tipo in (("primary", "sesion"), ("secondary", "semana")):
                x = datos.get(clave)
                if not x:
                    continue
                minutos = x.get("window_minutes")
                if minutos and minutos * 60 > SEMANA:  # por mes: no es ninguno de los dos
                    continue
                if minutos:
                    tipo = "sesion" if minutos < 1440 else "semana"
                elif tipo in salida:
                    continue
                try:
                    salida[tipo] = limite("codex", tipo, x["used_percent"], x.get("resets_at"), momento)
                except (KeyError, TypeError, ValueError):  # una rara no se lleva puesta a la otra
                    continue
            if salida:
                return [salida[tipo] for tipo in ("sesion", "semana") if tipo in salida]
        except (ValueError, KeyError, TypeError, AttributeError):  # la primera línea de la cola viene cortada
            continue
    return []


def de_codex(ahora: float) -> list[dict]:
    """Los del rollout más nuevo que los tenga, de los chats empezados en la última semana."""
    raiz, candidatos = agentes.carpeta_codex() / "sessions", []
    if not raiz.is_dir():
        return []
    for dias in range(8):
        for ruta in (raiz / f"{datetime.fromtimestamp(ahora) - timedelta(days=dias):%Y/%m/%d}").glob("rollout-*.jsonl"):
            try:
                dato = ruta.stat()
            except OSError:
                continue
            candidatos.append((dato.st_mtime_ns, dato.st_size, ruta))
    vistos = {}
    for *marca, ruta in sorted(candidatos, reverse=True)[:20]:
        marca = tuple(marca)
        anterior = _codex.get(ruta)
        vistos[ruta] = anterior if anterior and anterior[0] == marca else (marca, _cola_codex(ruta, marca[1]))
        if vistos[ruta][1]:
            break
    _codex.clear()
    _codex.update(vistos)
    return next((datos for _, datos in vistos.values() if datos), [])


def _cola_codex(ruta: Path, largo: int) -> list[dict]:
    for cola in COLAS:
        try:
            with open(ruta, "rb") as f:
                f.seek(max(0, largo - cola))
                datos = interpretar_codex(f.read(cola).splitlines())
        except OSError:
            return []
        if datos or largo <= cola:
            return datos
    return []


def leer(ahora: float | None = None) -> list[dict]:
    """[{"agente": "claude" | "codex", "tipo": "sesion" | "semana", "usado": 0 a 100, "renueva", "hora"}].
    Lo que ya se renovó vuelve a 0: recién se sabe más con la próxima respuesta."""
    ahora = ahora or time.time()
    return [dict(x, usado=0.0, renueva=None) if (x["renueva"] or x["hora"] + VENTANAS[x["tipo"]]) <= ahora else x
            for x in de_claude() + de_codex(ahora) if ahora - x["hora"] < SEMANA]


def uno(datos: list[dict]) -> list[dict]:
    """Los de un solo agente, para el pie de la isla: Claude o, si hace rato que no lo usás, el último que usaste."""
    if not datos:
        return []
    ultimo = max(datos, key=lambda x: x["hora"])
    de_el = [x for x in datos if x["agente"] == "claude" and ultimo["hora"] - x["hora"] < SESION]
    return de_el or [x for x in datos if x["agente"] == ultimo["agente"]]


def falta(renueva: float, ahora: float | None = None) -> str:
    """"3 d 22 h", "4 h 39" o "12 min"."""
    minutos = max(0, round((renueva - (ahora or time.time())) / 60))
    if minutos >= 1440:
        return idiomas.unidades(f"{minutos // 1440} d {minutos % 1440 // 60} h")
    return idiomas.unidades(f"{minutos // 60} h {minutos % 60:02d}" if minutos >= 60 else f"{minutos} min")


def hora(renueva: float, ahora: float | None = None) -> str:
    """"20:10" si es hoy; si no, "03/01 14:00"."""
    cuando, hoy = datetime.fromtimestamp(renueva), datetime.fromtimestamp(ahora or time.time())
    return f"{cuando:%H:%M}" if cuando.date() == hoy.date() else f"{cuando:%d/%m %H:%M}"
