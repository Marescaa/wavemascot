"""El mensaje en vivo de Telegram: uno solo, fijado arriba del chat, con cómo van tus sesiones.

Mientras no estás en la compu (las mismas reglas que los avisos: "Solo si no estás" y los minutos), el
proceso del ícono (bandeja.py) lo va editando con lo mismo que muestra la Dynamic Island: qué hace cada
sesión, cuántas tareas de su lista terminó, cuánto lleva y cuánto le falta. Las ediciones de Telegram no
suenan; lo que suena son los checkpoints (celular.py: terminó, error, límite), que van aparte.

- Se crea recién cuando hay algo trabajando (o pidiendo permiso) y no estás.
- Se edita como mucho cada INTERVALO segundos, y solo si cambió el texto. Los tiempos van en minutos, así
  el texto cambia cuando pasa algo de verdad (cada edición es un pedido al servidor gratis). Lo terminado
  lleva la hora en que terminó, que no cambia: sin nada trabajando no se edita más.
- Una sesión que ya se mostró no se borra del mensaje aunque el Lector la deje de listar (pasa a los 30 min
  sin movimiento): queda como terminada.
- Al volver a la compu queda congelado con "Volviste a la compu" (y "En pausa" si lo apagás); la próxima vez
  que te vayas se desfija y se fija uno nuevo. El viejo también se borra si tiene menos de 48 horas (después
  Telegram ya no deja). Con silencio o "no molestar" no se toca.
- Su id lo guarda la app (celular-envivo.json), no el servidor.
- No lleva comandos ni rutas: solo el nombre de la herramienta, así no viaja nada sensible cada minuto.

Los datos salen del Lector de la isla (barra.tomar_lector): uno solo por proceso, compartido, porque cada uno
guarda el historial de duraciones con el que se estima cuánto falta. Se toma mientras no estás y se suelta al
volver. "Esperando tu permiso" sale solo si la isla muestra los permisos (es la que anota los pedidos).
"""

from __future__ import annotations

import html
import json
import os
import threading
import time
import traceback
from pathlib import Path

import mascota as m
from idiomas import t

ARCHIVO = m.CONFIG_DIR / "celular-envivo.json"
INTERVALO = 30          # segundos mínimos entre ediciones (salvo que una sesión termine o empiece)
ESPERA_ERROR = 60       # tras un error pasajero (sin conexión, Telegram caído)
ESPERA_FIJO = 3600      # tras uno que no se arregla solo: servidor viejo sin /v1/envivo, llave o chat que ya no valen
VUELTA = 5              # cada cuánto se mira
MAX_SESIONES = 6


# --- el texto ------------------------------------------------------------------------

def minutos(segundos: float) -> int:
    return max(1, round(segundos / 60))


def barrita(hechas: int, total: int, largo: int = 8) -> str:
    llenas = round(largo * hechas / total) if total else 0
    return "▰" * llenas + "▱" * (largo - llenas)


def corto(texto: str, largo: int = 48) -> str:
    texto = " ".join((texto or "").split())
    return texto if len(texto) <= largo else texto[:largo - 1].rstrip() + "…"


def renglon(s: dict, pidiendo: bool, ahora: float) -> str:
    """Una sesión en dos líneas: quién es y cómo va."""
    nombre = f"<b>{html.escape(corto(s.get('proyecto') or '', 32), quote=False)}</b>"
    titulo = corto(s.get("titulo") or "", 44)
    if titulo and titulo != s.get("proyecto"):
        nombre += f" · {html.escape(titulo, quote=False)}"
    if pidiendo:
        return f"🔐 {nombre}\n      {t('esperando tu permiso')}"
    if s.get("trabajando") or s.get("agentes"):
        datos = []
        plan = s.get("plan")
        if plan and plan[1]:
            datos.append(f"{barrita(*plan)} {t('{hechas} de {total}', hechas=plan[0], total=plan[1])}")
        if s.get("herramienta"):
            datos.append(html.escape(corto(s["herramienta"], 24), quote=False))
        if s.get("transcurrido"):
            datos.append(t("{n} min", n=minutos(s["transcurrido"])))
        if s.get("falta"):
            datos.append(t("faltan ~{n} min", n=minutos(s["falta"])))
        if s.get("agentes"):
            datos.append(t("1 agente") if s["agentes"] == 1 else t("{n} agentes", n=s["agentes"]))
        return f"⏳ {nombre}\n      " + (" · ".join(datos) or t("trabajando"))
    hora = time.strftime("%H:%M", time.localtime(s.get("ultima") or ahora))
    return f"✅ {nombre}\n      {t('terminó a las {hora}', hora=hora)}"


def texto(sesiones: list[dict], pidiendo: set[str], ahora: float, nota: str = "") -> str:
    lineas = [f"<b>{t('Tus sesiones')}</b>", ""]
    for s in sesiones[:MAX_SESIONES]:
        lineas.append(renglon(s, s.get("id") in pidiendo, ahora))
    if len(sesiones) > MAX_SESIONES:
        lineas.append(t("y {n} más", n=len(sesiones) - MAX_SESIONES))
    if nota:  # al congelarlo: "💻 Volviste a la compu" o "⏸ En pausa"
        lineas += ["", f"<i>{html.escape(nota, quote=False)}</i>"]
    return "\n".join(lineas)


def ocupada(s: dict, pidiendo: set[str]) -> bool:
    return bool(s.get("trabajando") or s.get("agentes") or s.get("id") in pidiendo)


def pidiendo_permiso(carpeta: Path, ahora: float) -> set[str]:
    """Las sesiones con un pedido de permiso esperando en la isla (solo lectura: la isla limpia lo viejo)."""
    sesiones = set()
    try:
        entradas = list(os.scandir(carpeta))
    except OSError:
        return sesiones
    for e in entradas:
        if not e.name.endswith(".json") or e.name.endswith(".isla.json"):
            continue
        try:
            datos = json.loads(Path(e.path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(datos, dict) and datos.get("sesion") and (datos.get("vence") or 0) > ahora:
            sesiones.add(datos["sesion"])
    return sesiones


# --- el hilo que lo mantiene ------------------------------------------------------------

class EnVivo(threading.Thread):
    """Lo arranca el ícono (bandeja.py). Lee las sesiones del Lector compartido con la isla (barra.tomar_lector),
    y solo mientras no estás: al volver lo suelta."""

    def __init__(self):
        super().__init__(daemon=True, name="envivo")
        import barra  # en el hilo principal: el módulo trae Qt (no crea ventanas)
        self.barra = barra
        self.lector = None
        self.parar = threading.Event()
        self.id: int | None = None      # el mensaje que se está editando
        self.anterior: int | None = None  # el de la vez pasada: se desfija (y se borra si se puede) al fijar uno nuevo
        self.desde: float | None = None   # desde cuándo no estás
        self.ultimo = ""                # el último texto mandado
        self.mostradas: list[dict] = []  # las sesiones de ese texto (para congelarlo sin volver a leer)
        self.enviado = 0.0
        self.ocupadas: set[str] = set()  # las sesiones trabajando en el último envío
        self.pausa_hasta = 0.0
        self.llave: str | None = None     # con otra llave (volviste a vincular) no vale la pausa de la anterior
        self.sin_chat = 0                 # vueltas seguidas que se vio desconectado (una sola puede ser una mala lectura)
        guardado = _leer(ARCHIVO)
        if isinstance(guardado.get("id"), int):
            self.anterior = guardado["id"]

    # -- datos --
    def sesiones(self) -> list[dict] | None:
        if self.lector is None:
            self.lector = self.barra.tomar_lector()
        return self.lector.foto[1] if self.lector.listo.is_set() else None

    def soltar(self) -> None:
        if self.lector is not None:
            self.barra.soltar_lector(self.lector)
            self.lector = None

    # -- envío --
    def mandar(self, llave: str, contenido: str) -> bool:
        import celular
        try:
            respuesta = celular.en_vivo(llave, contenido, self.id, None if self.id else self.anterior)
        except celular.ErrorCelular as e:
            espera = (e.datos or {}).get("espera")
            if isinstance(espera, (int, float)):
                pausa = float(espera)
            else:
                pausa = ESPERA_FIJO if e.estado in (401, 404, 409) else ESPERA_ERROR
            self.pausa_hasta = time.time() + pausa
            m.log(f"[envivo] no se pudo actualizar: {e}")
            return False
        if respuesta.get("nuevo"):
            self.anterior = None
            m.log(f"[envivo] mensaje en vivo nuevo ({respuesta.get('id')})")
        self.id = respuesta.get("id") or self.id
        self.ultimo, self.enviado = contenido, time.time()
        _escribir(ARCHIVO, {"id": self.id, "cuando": time.time()})
        return True

    def congelar(self, llave: str, nota: str) -> None:
        """Deja el mensaje con su último estado y una nota al pie, y pasa a ser "el anterior"."""
        if self.id and self.ultimo and time.time() >= self.pausa_hasta:
            self.mandar(llave, texto(self.mostradas, set(), time.time(), nota=nota))
        if self.id:
            self.anterior, self.id = self.id, None
        self.ocupadas, self.ultimo, self.mostradas = set(), "", []

    def vuelta(self) -> None:
        config = m.cargar_config()
        cel = config["celular"]
        conectado = bool(cel["llave"] and cel["conectado"])  # el chat sigue vinculado: se puede editar
        if cel["llave"] and cel["llave"] != self.llave:
            self.llave, self.pausa_hasta = cel["llave"], 0.0
        if not (conectado and cel["activo"] and cel["en_vivo"]):
            if conectado:  # apagaste Telegram o el mensaje en vivo en los ajustes: queda congelado
                self.congelar(cel["llave"], "⏸ " + t("En pausa"))
            else:          # desconectado: ya no se puede editar, y el próximo chat puede ser otro
                # (si config.json no se pudo leer una vez, cargar_config da los valores por defecto, sin
                # llave: se olvida recién si se ve dos vueltas seguidas)
                self.sin_chat += 1
                if self.sin_chat >= 2:
                    self.id, self.anterior, self.ultimo, self.ocupadas = None, None, "", set()
                    self.pausa_hasta, self.mostradas = 0.0, []
                    _borrar(ARCHIVO)
            self.soltar()
            self.desde = None
            return
        self.sin_chat = 0
        nm = config["no_molestar"]
        if m.silenciada(config) or (nm["activo"] and m.en_franja(nm["desde"], nm["hasta"])):
            self.soltar()
            return  # silencio o "no molestar": queda como está, sin editarlo
        import ventanas
        ahora = time.time()
        inactivo = ventanas.segundos_inactivo()
        # como los avisos: si no se sabe cuánto hace que no tocás nada, cuenta como que no estás
        ausente = not cel["solo_ausente"] or inactivo is None or inactivo >= cel["minutos"] * 60
        if not ausente:
            self.congelar(cel["llave"], "💻 " + t("Volviste a la compu"))
            self.soltar()
            self.desde = None
            return
        if self.desde is None:
            self.desde = ahora - (inactivo or 0)
        sesiones = self.sesiones()
        if sesiones is None or ahora < self.pausa_hasta:
            return
        pidiendo = pidiendo_permiso(m.PEDIDOS, ahora)
        elegidas = self.elegir(sesiones, pidiendo, ahora)
        ocupadas = {s["id"] for s in elegidas if ocupada(s, pidiendo)}
        if not self.id and not ocupadas:
            return  # nada trabajando: todavía no hace falta un mensaje
        contenido = texto(elegidas, pidiendo, ahora)
        cambio_fuerte = ocupadas != self.ocupadas  # una sesión empezó, terminó o pidió permiso
        if contenido != self.ultimo and (cambio_fuerte or ahora - self.enviado >= INTERVALO):
            if self.mandar(cel["llave"], contenido):
                self.ocupadas, self.mostradas = ocupadas, elegidas

    def elegir(self, sesiones: list[dict], pidiendo: set[str], ahora: float) -> list[dict]:
        """Las que importan: las que trabajan o piden permiso, y las que se movieron desde que te fuiste."""
        desde = self.desde if self.desde is not None else ahora
        elegidas = [s for s in sesiones if ocupada(s, pidiendo) or (s.get("ultima") or 0) >= desde - 60]
        # las que ya estaban en el mensaje y el Lector dejó de listar (30 min sin escribir nada) quedan como se
        # vieron la última vez: una terminada sigue terminada, y una con una herramienta larga (un build) sigue
        # trabajando, sin decir que terminó
        if self.id:
            vistas = {s.get("id") for s in elegidas}
            elegidas += [s for s in self.mostradas if s.get("id") not in vistas]
        return elegidas

    def run(self) -> None:
        while not self.parar.wait(VUELTA):
            try:
                self.vuelta()
            except Exception:
                m.log("[envivo] error:\n" + traceback.format_exc())
        self.soltar()


def _leer(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def _escribir(ruta: Path, datos: dict) -> None:
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_name(f"{ruta.stem}.{os.getpid()}.tmp")
        temporal.write_text(json.dumps(datos), encoding="utf-8")
        os.replace(temporal, ruta)
    except OSError:
        pass


def _borrar(ruta: Path) -> None:
    try:
        ruta.unlink()
    except OSError:
        pass
