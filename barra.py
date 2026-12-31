"""La barra de sesiones: una pastilla de vidrio arriba al centro de la pantalla.

Chiquita muestra cuánto falta para la respuesta que viene, cuántas sesiones hay y una luna si está
prendido "No molestar" (que se prende desde los ajustes o el ícono, no desde acá). Al pasarle el mouse se estira como un líquido (resortes que rebotan apenas, con los bordes
que se abomban según la velocidad) y muestra cada sesión: hace cuánto empezó, cuántos tokens lleva,
cuántos agentes tiene trabajando y la estimación de lo que falta, que se va corrigiendo en vivo.

El vidrio desenfoca de verdad lo que tiene detrás (en Windows): una ventana vacía, justo debajo de la
barra, le pide el desenfoque al sistema. Windows solo desenfoca rectángulos, así que esa ventana va metida
adentro de la forma redondeada y el canto que queda sin desenfocar se pinta más cerrado, como el borde
grueso de un vidrio. Encima van los brillos, el reflejo que sigue al mouse y el borde iluminado. Donde no
hay desenfoque (macOS), el vidrio es casi opaco para que el texto de atrás no se mezcle con el de adentro.

Está siempre a la vista, menos cuando hay algo en pantalla completa; se puede apagar desde el menú del
ícono junto al reloj (bandeja.py). Se puede arrastrar a cualquier borde de cualquier monitor (se pega como un
imán a las esquinas y al medio, y recuerda dónde la dejaste en cada monitor) y, con la "pestañita", cuando no
hay nada que mirar se achica a una rayita contra ese borde. Los datos los lee seguimiento.py en un hilo
aparte, así la animación nunca se traba leyendo transcripts.
"""

from __future__ import annotations

import ctypes
import math
import re
import threading
import time

import json
import os

import animacion
import estadisticas
import limites
import mascota as m
import ojos
import pedidos
import seguimiento
import ventanas
from ventana_ajustada import VentanaAjustada
import idiomas
from idiomas import t
from agentes import NOMBRES
from aviso_isla import (ALCANCE, ALTO_AVISO, ALTO_CHICA, RADIO, unir, ancho_aviso, centro_icono, color_aviso, colores_isla, con_alfa,
                        pintar_aviso, pintar_icono, pintar_luna, pintar_vidrio)

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetricsF, QTextCharFormat, QTextLayout,
                         QTextOption, QGuiApplication, QRegion, QLinearGradient, QPainter,
                         QInputDevice, QPainterPath, QPen, QPixmap, QRadialGradient)
from PyQt6.QtWidgets import QWidget

ARRIBA = 6            # separación del borde de la pantalla donde está pegada
ALTO_PEDIDO = 34      # pidiendo permiso crece un poco, para que los botones respiren
BOTON = 24            # el alto de Permitir y Denegar
ANCHO_ABIERTA = 470
CABECERA = 58
FILA = 58
PIE = 12
USO = 38              # el renglón de uso (5 horas y 7 días) al pie de la barra abierta
MAX_FILAS = 8         # las que entran en la ventana; cuántas se listan lo dice la config (3, 5 u 8)
MARGEN = 18           # lugar alrededor para la sombra y los bordes que se abomban
K = 0.5523            # curva de Bézier que imita un cuarto de círculo
HISTORIAL = m.CONFIG_DIR / "duraciones.json"
AMARILLO = QColor(255, 209, 102)  # el color de "permiso" de la mascota
VERDE = QColor(52, 199, 89)       # el borde al permitir
ROJO = QColor(255, 69, 58)        # el borde al denegar
SEG_BORDE = 1.0                   # lo que tarda el borde en pasar a ese color
ANCHO_DETALLE = 470               # con el pedido desplegado (la flechita), para leerlo entero
MAX_DETALLE = 240                 # lo más alto que se despliega el texto del pedido
RELLENO = 12                      # el aire alrededor del comando, adentro de su recuadro
# Arrastrarla: se pega al borde más cercano y, cerca de una esquina o del medio de ese borde, se va ahí.
CORRIDO = 10          # lo que queda libre en las puntas del borde donde está pegada
ALTO_LIBRE = 24       # pegada a un costado: el lugar arriba y abajo del cuerpo, adentro de la ventana
IMAN = 56             # a cuántos píxeles de una esquina (o del medio) se va sola ahí
# La pestañita: sin nada que mirar se achica a una rayita contra el borde.
RAYA = (56.0, 5.0)    # (largo, grosor)
PEGADA = 2            # la rayita, a 2 px del borde
SEG_ARRANQUE = 4.0    # recién aparecida se queda desplegada un momento, para que se vea dónde está
SEG_AVISO = 7.0       # terminó una sesión: se despliega este rato
SEG_SOLTAR = 1.4      # se fue el mouse: espera esto antes de volver a ser rayita
# En la muesca de la cámara (MacBook): negra como ella y pegada al borde de la pantalla.
ALTO_MUESCA = 40      # lugar de más en la ventana: ahí lo de adentro empieza debajo de la muesca
OREJA = 7             # las curvas de afuera, donde se une con el borde de la pantalla
ASOMA = 26            # chica y con Claude trabajando, lo que asoma debajo de la muesca: los ojos
SEG_ROTAR = 4.0       # con varias trabajando, cada cuánto pasa al nombre de la siguiente
SEG_PASAR = 0.35      # lo que tarda en pasar
AL_LADO = 20          # desplegada, lo que sobresale como mínimo a cada lado de la muesca
# Meterla y sacarla arrastrándola: cerca de la muesca las une un cuello, como dos gotas de agua. Para salir hay que
# alejarse más que para entrar: así no se suelta (ni se mete) sin querer.
ENTRA = (24, 44)      # desde cuánto la atrae la muesca: (a los costados, abajo), hasta el mouse
SALE = (44, 96)       # hasta dónde la sigue teniendo agarrada (a los costados, lo que entra en la ventana)
SEG_TINTA = 1.2       # lo que tarda en volverse negra al unirse, y en recuperar su color al soltarse
RADIO_MUESCA = 10     # las esquinas de abajo de la muesca
# Metida ahí, sale (y se esconde) como una gota que trae los ojos o el ícono del aviso (ver pasar_por_gota).
GOTA = (54.0, 34.0)   # (ancho, alto)
CAIDA = 46            # hasta dónde cuelga antes de abrirse, y donde se junta antes de volver a subir
SEG_VUELO = 0.55      # lo que tarda en ir sola de un lado al otro, al elegirlo en los ajustes
ESPERA_DESPLEGAR = 0.3  # el mouse tiene que quedarse un momento sobre la rayita (no al pasar de largo)


def corto(segundos: float) -> str:
    """1:20, 45 s, 1 h 05: lo que entra en la pastilla."""
    s = max(0, round(segundos))
    if s < 60:
        return idiomas.unidades(f"{s} s")
    if s < 3600:
        return f"{s // 60}:{s % 60:02d}"
    return idiomas.unidades(f"{s // 3600} h {s % 3600 // 60:02d}")


def mezcla(a: QColor, b: QColor, k: float) -> QColor:
    k = min(1.0, max(0.0, k))
    return QColor(round(a.red() + (b.red() - a.red()) * k), round(a.green() + (b.green() - a.green()) * k),
                  round(a.blue() + (b.blue() - a.blue()) * k), round(a.alpha() + (b.alpha() - a.alpha()) * k))


def ventana_de(sesion: str) -> int:
    """La ventana (terminal, editor o app) donde corre esa sesión: la anota el hook al mandar un mensaje."""
    try:
        datos = json.loads((m.SESIONES / f"{sesion}.json").read_text(encoding="utf-8"))
        ventana = int(datos.get("ventana") or 0) if isinstance(datos, dict) else 0
        proceso = int(datos.get("proceso") or 0) if ventana else 0
    except (OSError, ValueError, TypeError):
        return 0
    # Si esa ventana se cerró, Windows puede darle el mismo número a otra: tiene que seguir siendo del
    # mismo proceso que la abrió.
    if ventana and ventanas.ES_WINDOWS and proceso and ventanas.pid_de_ventana(ventana) != proceso:
        return 0
    return ventana


def chat_de(sesion: str) -> str:
    """El chat de esa sesión en la app de Claude o en VS Code ("programa:id"), también anotado por el hook."""
    try:
        chat = json.loads((m.SESIONES / f"{sesion}.json").read_text(encoding="utf-8")).get("chat")
    except (OSError, ValueError, AttributeError):
        return ""
    return chat if ventanas.enlace_de_chat(chat) else ""


def horizontal(borde: str) -> bool:
    """Pegada arriba o abajo (se corre a lo ancho); si no, a un costado (se corre a lo alto)."""
    return borde in ("arriba", "abajo", "muesca")


def lugar_ventana(borde: str, k: float, area: QRect, ancho: int, alto: int) -> QPoint:
    """Dónde va la ventana (que no cambia de tamaño) para que su cuerpo quede en ese borde del área, a la
    fracción k de su recorrido. El lado de la ventana coincide con ese borde de la pantalla."""
    if horizontal(borde):
        x = area.left() + CORRIDO - MARGEN + k * (area.width() - 2 * CORRIDO - (ancho - 2 * MARGEN))
        y = area.top() if borde == "arriba" else area.bottom() + 1 - alto
    else:
        x = area.left() if borde == "izquierda" else area.right() + 1 - ancho
        y = area.top() + CORRIDO - ALTO_LIBRE + k * (area.height() - 2 * CORRIDO - (alto - 2 * ALTO_LIBRE))
    return QPoint(round(x), round(y))


def lugar_cuerpo(borde: str, k: float, ancho: int, alto: int, w: float, h: float, separacion: float) -> QPointF:
    """Dónde va el cuerpo (w × h) adentro de la ventana. Junto con lugar_ventana, en la pantalla queda a
    CORRIDO + k * (lo que sobra) del principio del borde: crezca lo que crezca, nunca se sale."""
    if horizontal(borde):
        x = MARGEN + k * (ancho - 2 * MARGEN - w)
        y = separacion if borde == "arriba" else alto - separacion - h
    else:
        x = separacion if borde == "izquierda" else ancho - separacion - w
        y = ALTO_LIBRE + k * (alto - 2 * ALTO_LIBRE - h)
    return QPointF(x, y)


def elegir_lugar(area: QRect, cuerpo: QRectF) -> tuple[str, float]:
    """Al soltarla: el borde más cercano a su centro (donde la lleva el mouse; medido desde sus bordes, una
    pastilla ancha soltada en una esquina de arriba se iría al costado) y dónde queda a lo largo de él (de 0 a
    1). Cerca de una esquina o del medio, se va justo ahí (el imán)."""
    centro = cuerpo.center()
    distancias = {"arriba": centro.y() - area.top(), "abajo": area.bottom() + 1 - centro.y(),
                  "izquierda": centro.x() - area.left(), "derecha": area.right() + 1 - centro.x()}
    borde = min(distancias, key=distancias.get)
    if horizontal(borde):
        recorrido = area.width() - 2 * CORRIDO - cuerpo.width()
        desde = cuerpo.left() - area.left() - CORRIDO
    else:
        recorrido = area.height() - 2 * CORRIDO - cuerpo.height()
        desde = cuerpo.top() - area.top() - CORRIDO
    if recorrido <= 0:
        return borde, 0.5
    k = min(1.0, max(0.0, desde / recorrido))
    for punto in (0.0, 0.5, 1.0):
        if abs(k - punto) * recorrido < IMAN:
            return borde, punto
    return borde, round(k, 4)


def contorno_muesca(r: QRectF, ancho: float, tope: float, abajo: float = 0.0, oreja: float = 1.0) -> QPainterPath:
    """El cuerpo pegado al borde de la pantalla, como la muesca (que mide `ancho` × `tope`): recto arriba, con una
    curva hacia afuera en cada punta, y redondeado abajo. Las curvas de afuera salen a medida que se ensancha: chica,
    asomarían. abajo: cuánto se adelanta la panza. oreja: cuánto salieron las curvas de afuera, de 0 a 1."""
    x, y, w, h = r.x(), r.y(), r.width(), r.height()
    rad = min(RADIO, max(2.0, h * 0.32), w / 2)
    o = min(OREJA, max(0.0, (w - ancho) / 2)) * oreja
    if h <= tope + 8:
        abajo = 0.0
    c, d, tercio = rad * K, o * K, (w - 2 * rad) / 3
    p = QPainterPath(QPointF(x - o, y))
    p.lineTo(x + w + o, y)
    p.cubicTo(x + w + o - d, y, x + w, y + o - d, x + w, y + o)
    p.lineTo(x + w, y + h - rad)
    p.cubicTo(x + w, y + h - rad + c, x + w - rad + c, y + h, x + w - rad, y + h)
    p.cubicTo(x + w - rad - tercio, y + h + abajo, x + rad + tercio, y + h + abajo, x + rad, y + h)
    p.cubicTo(x + rad - c, y + h, x, y + h - rad + c, x, y + h - rad)
    p.lineTo(x, y + o)
    p.cubicTo(x, y + o - d, x - o + d, y, x - o, y)
    p.closeSubpath()
    return p


class Lector(threading.Thread):
    """Actualiza el Monitor cada segundo y medio, fuera del hilo de la interfaz."""

    def __init__(self, monitor: seguimiento.Monitor):
        super().__init__(daemon=True)
        self.monitor = monitor
        self.foto: tuple[float, list[dict]] = (time.time(), [])
        self.uso: dict | None = None     # tokens de las últimas 5 horas y 7 días (cada medio minuto)
        self.limites: list[dict] = []    # lo usado del plan: la sesión de 5 horas y la semana (limites.py)
        self.listo = threading.Event()
        self.parar = threading.Event()
        self.analisis = estadisticas.Analisis(monitor.carpeta, m.CONFIG_DIR / "cache" / "uso.json")
        self.analisis.cancelado = self.parar.is_set

    def run(self) -> None:
        self.monitor.cancelado = self.parar.is_set
        try:
            self.monitor.aprender_del_pasado()
        except Exception as e:  # un transcript raro no tiene que dejar la barra sin datos
            m.log(f"[barra] no se pudo leer el historial: {e}")
        vuelta = 0
        while not self.parar.is_set():
            try:
                sesiones = self.monitor.actualizar()
                for s in sesiones:
                    s["ventana"], s["chat_abierto"] = ventana_de(s["id"]), chat_de(s["id"])
                self.foto = (time.time(), sesiones)
                self.listo.set()
            except Exception as e:
                m.log(f"[barra] error leyendo sesiones: {e}")
            if vuelta % 20 == 0:  # cada medio minuto: el uso (solo se lee lo nuevo de cada transcript)
                try:
                    informe = self.analisis.actualizar()
                    if informe:
                        lapsos = informe["lapsos"]
                        self.uso = {"5h": lapsos["5h"]["tokens"], "7d": lapsos["7d"]["tokens"],
                                    "curva": curva_chica(lapsos["5h"]["serie"])}
                except Exception as e:
                    m.log(f"[barra] error leyendo el uso: {e}")
                try:
                    self.limites = limites.leer()
                except Exception as e:
                    m.log(f"[barra] error leyendo los límites: {e!r}")
            vuelta += 1
            self.parar.wait(1.5)


def curva_chica(serie: list) -> list[float]:
    """La curva del pie, de 0 a 1: la misma de Uso, con un punto cada cuarto de hora. Sin uso, vacía."""
    puntos = estadisticas.suavizar(estadisticas.curva(estadisticas.agrupar(serie, 3), 76))
    tope = max(puntos)
    return [x / tope for x in puntos] if tope else []


FLOTANTE = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)


class Desenfoque(QWidget):
    """Una ventana vacía que desenfoca lo que tiene detrás (Windows). Va justo debajo de la barra y sigue
    a su cuerpo cuadro a cuadro; no recibe el mouse."""

    def __init__(self):
        super().__init__(None, FLOTANTE | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("WaveMascot")
        self.caja: tuple[int, int, int, int] | None = None
        self.activo = False

    def prender(self, encima: QWidget, r: QRectF) -> bool:
        """Se muestra debajo de la barra y pide el desenfoque. False si el sistema no lo da."""
        self.caja = None
        self.resize(1, 1)
        self.show()
        self.activo = ventanas.desenfocar_detras(int(self.winId()))
        if self.activo:
            self.seguir(encima, r)
        else:
            self.hide()
        return self.activo

    def seguir(self, encima: QWidget, r: QRectF, forzar: bool = False) -> None:
        if not self.activo:
            return
        k = encima.devicePixelRatioF()  # Windows mueve ventanas en píxeles de pantalla
        # (de dónde está la barra le pregunta a Windows: en un segundo monitor con otra escala, la posición de
        # Qt por la escala da cualquier cosa)
        fisica = ventanas.esquina_de_ventana(int(encima.winId()))
        if fisica is None:
            origen = encima.mapToGlobal(QPoint(0, 0))
            fisica = (origen.x() * k, origen.y() * k)
        caja = (round(fisica[0] + r.left() * k), round(fisica[1] + r.top() * k),
                max(1, round(r.width() * k)), max(1, round(r.height() * k)))
        if caja != self.caja or forzar:
            self.caja = caja
            ventanas.poner_debajo(int(self.winId()), int(encima.winId()), *caja)


class Barra(VentanaAjustada, QWidget):
    def __init__(self, monitor: seguimiento.Monitor | None = None, leer: bool = True, desenfocar: bool = True):
        super().__init__(None, FLOTANTE)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if m.MAC:
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setWindowTitle("WaveMascot")
        self.setMouseTracking(True)
        # (30 px de más abajo: el rebote y la sombra de la isla más alta no se cortan)
        self.resize(ANCHO_ABIERTA + 2 * MARGEN, ARRIBA + CABECERA + MAX_FILAS * FILA + PIE + USO + 14 + MARGEN + 30
                    + (ALTO_MUESCA if m.MAC else 0))
        ventanas.sin_gestor(self)

        self.lector = Lector(monitor or seguimiento.Monitor(HISTORIAL))
        if leer:
            self.lector.start()
        self.sesiones: list[dict] = []        # las que se muestran (sin las quitadas con la ×)
        self.crudas: list[dict] = []          # todas las que leyó el Lector
        self.quitadas: dict[str, float] = {}  # {id: su última línea al quitarla}: vuelven si se mueven
        self.foto_hora = time.time()
        self.eta: dict[str, float] = {}       # lo que se muestra de cada sesión, suavizado
        self.config = m.cargar_config()
        self.config_guardada = -1              # la fecha del config.json que se leyó (para releerlo si cambia)
        self.abierta = False
        self.encima = False
        self.cursor = QPointF(-999, -999)
        self.raton_adentro = False             # (solo importa donde no se ve el mouse afuera: Wayland)
        self.reloj = self.arranque = time.monotonic()
        self.fase = 0.0                        # segundos desde que arrancó: el latido y los brillos
        self.trabajando = False
        self.zona = QRect()                    # lo último que se pintó: solo se repinta eso y lo nuevo
        self.desenfoque_previo = QRectF()      # dónde quedó el desenfoque en el cuadro anterior
        self.clave_quieto, self.foto_quieto = None, (QPoint(), QPixmap())
        self.desenfoque_posible = desenfocar and ventanas.ES_WINDOWS
        self.recortada = False                 # Linux sin compositor: la ventana toma la forma de la isla
        self.vidrio = Desenfoque() if self.desenfoque_posible and self.quiere_desenfoque else None
        self.mirada = ojos.Mirada()            # los ojos de la mascota, en vez de un punto de estado
        self.boton_ajustes = QRectF()          # dónde quedaron pintados, para los clics
        self.zona_uso = QRectF()
        self.filas: list[tuple[QRectF, dict]] = []
        self.cruces: list[tuple[QRectF, dict]] = []   # la × de la fila con el mouse encima
        self.cruz_suave: dict[str, tuple[float, float]] = {}  # por sesión: (cuánto se ve la ×, cuánto está encima)
        self.cruz_reloj = time.monotonic()
        # Recién quitada una: el segundo clic de un doble clic no toca la fila que subió (ni la quita ni salta
        # a su ventana), y esa fila no muestra su × hasta que el mouse se aleje unos píxeles.
        self.quitada_en = -999.0
        self.punto_quitar = QPointF(-999, -999)
        # Pedidos de permiso (pedidos.py): el que se muestra, los que esperan y lo que ya se contestó acá.
        self.pedido: dict | None = None
        self.en_cola = 0
        self.tomados: dict[str, dict] = {}              # clave -> pedido: los que la isla dijo que muestra
        self.respondidos: set[str] = set()
        self.hecho: tuple[str, float, str] | None = None  # (texto, hasta, decisión) un momento después del clic
        self.hecho_desde = 0.0                 # cuándo se contestó: el borde pasa al color de a poco
        self.detalle_abierto = False                    # la flechita: el pedido completo, desplegado
        self.mostrado: tuple[str, object] | None = None  # lo último que se pintó (para que se vaya suave)
        self.pedido_desde = 0.0
        self.ultimo_latido = 0.0
        self.en_pantalla_completa = False
        self.zonas_pedido: dict[str, QRectF] = {}
        self.mano = False
        self.detalle_maquetado: tuple[tuple, list, float] = ((), [], 0.0)  # (clave, renglones armados, alto)
        self.sonidos = m.Sonidos(self)
        # Dónde está pegada (ver ubicar) y el arrastre: dónde se apretó y, mientras se arrastra, dónde va.
        self.borde, self.k = "arriba", 0.5
        self.muesca: QRectF | None = None       # la de la cámara, si está metida ahí (ver poner_en_muesca)
        # Los nombres que asoman debajo de la muesca (ver elegir_asomada): (id, nombre) de ahora y de antes.
        self.asomada: tuple[str, str] = ("", "")
        self.asomada_antes = ""
        self.asomada_desde = -999.0
        self.asomadas_vistas: set[str] = set()
        self.destello = False                   # falta el destello de esta unión
        self.asomando = False                  # se ven (o todavía se están yendo)
        # Meterla y sacarla de ahí arrastrándola (ver revisar_muesca, fundir y volar).
        self.muescas: list[QRectF] = []         # las de las pantallas de ahora, mientras se la arrastra
        self.cerca: QRectF | None = None        # la que la está atrayendo
        self.ultima_cerca: QRectF | None = None  # (para dibujar cómo se achica después de soltarla)
        self.arranco_cerca = False              # la levantaron flotando justo debajo de la muesca (ver revisar_muesca)
        self.volando: tuple[QPointF, QPointF, bool] | None = None  # va sola: (desde, hasta, si termina en la muesca)
        self.gota: QRectF | None = None         # la pastilla subiendo a fundirse, en la pantalla
        self.base = QPoint()                   # dónde va la ventana sin contar el deslizamiento (r_dx, r_dy)
        self.apretado: tuple[QPointF, QPointF] | None = None  # (adentro de la ventana, en la pantalla)
        self.blanco: tuple[str, str] | None = None  # a qué se le apretó (ver que_hay_en): solo eso recibe el clic
        self.agarrable = False                 # se apretó sobre el cuerpo: desde ahí se puede arrastrar
        self.con_mouse = True                  # (con el dedo o un lápiz no se puede mirar el botón)
        self.suelto_desde: float | None = None  # desde cuándo el botón está suelto sin que llegara el soltar
        self.movido = False                    # el mouse se fue lejos de donde apretó: no es un clic
        self.arrastrando = False
        # La pestañita: True mientras es una rayita; se despliega hasta esa hora (avisos, recién aparecida).
        self.raya = False
        self.desplegada_hasta = 0.0
        self.encima_desde: float | None = None  # cuándo entró el mouse a la rayita (se despliega si se queda)
        self.trabajaban: set[str] | None = None  # las sesiones que trabajaban en el repaso anterior
        # Avisos comunes (si en los ajustes llegan a la isla): el que se muestra, los que esperan y hasta cuándo.
        self.aviso: dict | None = None
        self.aviso_visto: dict | None = None   # lo último que se pintó (para que se vaya suave)
        self.avisos_cola: list[dict] = []
        self.aviso_hasta = 0.0
        self.latido_avisos = 0.0
        self.avisos_contados = 0               # para darle a cada aviso su clave (ver que_hay_en)

        # El cuerpo líquido: ancho y alto rebotan distinto, así no se estira como una caja.
        repintar = self.repintar
        self.r_ancho = animacion.Resorte(self, 140, 0.42, 0.66, al_paso=repintar)
        self.r_alto = animacion.Resorte(self, ALTO_CHICA, 0.50, 0.70, al_paso=repintar)
        self.r_contenido = animacion.Resorte(self, 0.0, 0.28, 1.0, al_paso=repintar)
        self.r_brillo = animacion.Resorte(self, 0.0, 0.30, 1.0, al_paso=repintar)
        self.r_pedido = animacion.Resorte(self, 0.0, 0.28, 1.0, al_paso=repintar)
        self.r_aviso = animacion.Resorte(self, 0.0, 0.28, 1.0, al_paso=repintar)
        # Cuánto se tapa el vidrio mientras cambia de tamaño (ver alfa_vidrio): sube rápido, baja suave.
        self.r_tapar = animacion.Resorte(self, 0.0, 0.10, 1.0, al_paso=repintar)
        # 0 desplegada, 1 rayita: el contenido se va antes de que se achique y vuelve cuando ya creció.
        self.r_raya = animacion.Resorte(self, 0.0, 0.30, 1.0, al_paso=repintar)
        # Lo que le falta a la ventana para llegar a donde va: al soltarla se desliza (y rebota apenas) hasta
        # el borde, y al levantarla se acomoda debajo del mouse.
        self.empujada = 0                      # cuánto más abajo de lo pedido la dejó macOS (ver colocar)
        self.r_dx = animacion.Resorte(self, 0.0, 0.34, 0.74, al_paso=self.colocar)
        self.r_dy = animacion.Resorte(self, 0.0, 0.34, 0.74, al_paso=self.colocar)
        # La muesca: 0 lejos, 1 agarrada (el cuello y el negro), lo que asoma para recibirla, la pastilla fundiéndose
        # (1 recién soltada, 0 adentro) y el viaje de un lado al otro al elegirlo en los ajustes.
        self.r_iman = animacion.Resorte(self, 0.0, SEG_TINTA, 1.0, al_paso=self.subir_gota)  # cuán negra está
        self.r_union = animacion.Resorte(self, 0.0, 0.30, 0.62, al_paso=repintar)   # cuánto se atraen
        self.r_gota = animacion.Resorte(self, 0.0, 0.40, 0.74, al_paso=self.subir_gota)
        self.r_nombre = animacion.Resorte(self, 0.0, 0.22, 1.0, al_paso=repintar)  # recién sacada: lo que decía
        self.r_tiron = animacion.Resorte(self, 0.0, 0.26, 0.38, al_paso=repintar)  # los ojos, estirados
        self.r_destello = animacion.Resorte(self, 0.0, 0.70, 1.0, al_paso=repintar)  # el destello al unirse
        self.r_vuelo = animacion.Resorte(self, 0.0, SEG_VUELO, 1.0, al_paso=self.avanzar_vuelo)
        # Salir de la muesca y esconderse: 1 es una gota, 0 está abierta. brote dice por dónde va: "cae", "junta" (se
        # hace gota otra vez), "sube" (se la traga), "cambia" (se junta y se abre con otra cosa) o "" (nada de eso).
        self.brote = ""
        self.r_brote = animacion.Resorte(self, 0.0, 0.62, 0.76, al_paso=self.seguir_brote)
        self.r_lleva = animacion.Resorte(self, 0.0, 0.20, 1.0, al_paso=repintar)  # qué trae: 0 los ojos, 1 el aviso
        self.tono: QColor | None = None        # el color de su luz (None: el de la mascota)
        self.r_alto.al_paso = self.seguir_brote

        self.timer_abrir = QTimer(self, singleShot=True, interval=110, timeout=lambda: self.abrir(True))
        self.timer_cerrar = QTimer(self, singleShot=True, interval=420, timeout=lambda: self.abrir(False))
        # Dos relojes: el de los cuadros (mouse, latido, brillos: 60 por segundo mientras algo se mueve) y
        # el de los datos, más lento. Los resortes tienen el suyo (animacion.py).
        self.timer_cuadro = QTimer(self, interval=16, timeout=self.cuadro)
        self.timer_cuadro.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer_tic = QTimer(self, interval=250, timeout=self.tic)
        self.timer_pantalla = QTimer(self, interval=1000, timeout=self.revisar_pantalla)
        self.timer_pedidos = QTimer(self, interval=300, timeout=self.revisar_pedidos)
        self.timer_avisos = QTimer(self, interval=300, timeout=self.revisar_avisos)
        self.oculta = False                    # escondida sola: pantalla completa o ningún chat activo
        self.ultima_chat = 0.0                 # cuándo se movió algún chat (al abrir: nunca, arranca escondida)
        # Cambió la resolución, se movió la barra de tareas o se enchufó (o se sacó) un monitor: vuelve a su
        # lugar en ese monitor (o al principal, si el suyo ya no está).
        app = QGuiApplication.instance()
        if app:
            app.screenAdded.connect(self.pantalla_nueva)
            app.screenRemoved.connect(self.al_cambiar_pantalla)
        for pantalla in QGuiApplication.screens():
            pantalla.availableGeometryChanged.connect(self.al_cambiar_pantalla)

    # --- vida -------------------------------------------------------------------

    def mostrar(self) -> None:
        self.ubicar()
        self.oculta = self.debe_esconderse()
        if not self.oculta:
            self.aparecer()
        for timer in (self.timer_cuadro, self.timer_tic, self.timer_pantalla, self.timer_pedidos, self.timer_avisos):
            timer.start()
        self.aplicar_opciones()
        self.tic()

    def aparecer(self) -> None:
        self.desplegada_hasta = max(self.desplegada_hasta, time.monotonic() + SEG_ARRANQUE)
        self.show()
        self.recortada = ventanas.sin_transparencia()
        if m.MAC:
            ventanas.ventana_flotante(int(self.winId()))
            ventanas.sobre_la_barra_de_menus(self, self.muesca is not None)
            self.colocar()  # (recién ahora macOS la deja llegar hasta arriba)
        if not self.vidrio and self.desenfoque_posible and self.quiere_desenfoque:
            self.vidrio = Desenfoque()  # se pidió mientras estaba escondida
        if self.vidrio and not self.vidrio.prender(self, self.rect_desenfoque()):
            m.log("[barra] Windows no dio el desenfoque: vidrio pintado")
            self.vidrio.deleteLater()
            self.vidrio, self.desenfoque_posible = None, False

    def esconder(self) -> None:
        self.hide()
        # Escondida con el botón apretado no le llega el soltar: se olvida el clic (y el arrastre, si había;
        # vuelve a donde estaba).
        self.soltar_boton()
        if self.gota is not None:  # al fundirse, el alto lo lleva la gota (ver subir_gota): sin ella, ya llegó
            self.r_alto.fijar(self.r_alto.objetivo, avisar=False)
        self.volando = self.gota = self.cerca = None
        self.soltar_brote()
        for resorte in (self.r_vuelo, self.r_gota, self.r_iman, self.r_union, self.r_nombre, self.r_tiron,
                        self.r_destello):
            resorte.fijar(0.0, avisar=False)
        if self.arrastrando:
            self.arrastrando = False
            self.r_dx.fijar(0.0)
            self.r_dy.fijar(0.0)
            self.ubicar()
        # Vuelve chiquita y sin el mouse encima: al reaparecer no tiene que estar abierta.
        self.timer_abrir.stop()
        self.timer_cerrar.stop()
        self.encima = self.abierta = self.raton_adentro = False
        self.r_contenido.fijar(0.0)
        self.r_brillo.fijar(0.0)
        # Y desplegada: si vuelve por un permiso, los botones no esperan a que la rayita crezca.
        if self.raya or self.r_raya.x > 0:
            self.raya = False
            self.r_raya.fijar(0.0)
            self.medir()
            self.r_ancho.fijar(self.r_ancho.objetivo)
            self.r_alto.fijar(self.r_alto.objetivo)
        if self.vidrio:
            self.vidrio.hide()

    def cerrar(self) -> None:
        self.soltar_pedidos()
        self.timer_avisos.stop()
        self.soltar_avisos()
        for timer in (self.timer_cuadro, self.timer_tic, self.timer_pantalla, self.timer_pedidos, self.timer_abrir,
                      self.timer_cerrar):
            timer.stop()
        self.esconder()

    def apagar(self) -> None:
        self.cerrar()
        self.lector.parar.set()
        if self.vidrio:
            self.vidrio.deleteLater()
            self.vidrio = None

    @property
    def isla(self) -> dict:
        """Las opciones de la isla (sección Dynamic Island de los ajustes)."""
        return self.config["barra"]

    def pantalla_actual(self):
        """El monitor donde la dejaste (si sigue enchufado) o el principal. Fija en la muesca, el que la tiene."""
        if self.isla["donde"] == "muesca":
            con_muesca = next((s for s in QGuiApplication.screens() if ventanas.muesca(s) is not None), None)
            if con_muesca:
                return con_muesca
        nombre = self.isla["pantalla"]
        return next((s for s in QGuiApplication.screens() if nombre and s.name() == nombre),
                    QGuiApplication.primaryScreen())

    def lugar(self, pantalla) -> tuple[str, float]:
        """(borde, k) donde va en ese monitor: donde la dejaste o, si nunca la moviste ahí, lo que se había
        elegido antes de poder arrastrarla (arriba, a la izquierda, al centro o a la derecha)."""
        # (con la MacBook cerrada no hay muesca: queda flotando, como si no se hubiera elegido)
        if self.isla["donde"] == "muesca" and ventanas.muesca(pantalla) is not None:
            return "muesca", 0.5
        guardado = self.isla["lugares"].get(pantalla.name()) if pantalla else None
        if guardado:
            return guardado["borde"], guardado["k"]
        return "arriba", {"izquierda": 0.0, "derecha": 1.0}.get(self.isla["posicion"], 0.5)

    def ubicar(self) -> None:
        if self.arrastrando:
            return  # la lleva el mouse
        pantalla = self.pantalla_actual()
        if not pantalla:
            return
        area = ventanas.area_libre(pantalla)  # si la barra de tareas está arriba, queda debajo de ella
        borde, k = self.lugar(pantalla)
        if (borde, k) != (self.borde, self.k):
            self.borde, self.k = borde, k
            self.zona = self.rect()
            self.zonas_pedido = {}  # los botones se corrieron: hasta repintarlos no hay qué tocar
        self.poner_en_muesca(ventanas.muesca(pantalla) if borde == "muesca" else None)
        self.medir()  # (la rayita es acostada o parada según el borde)
        self.base = self.lugar_base(area)
        self.colocar()

    def poner_en_muesca(self, muesca: QRectF | None) -> None:
        if muesca != self.muesca:  # (si no cambió, lo que esté saliendo o escondiéndose sigue)
            self.soltar_brote()
        self.muesca = muesca
        if muesca is None and self.gota is not None:  # se cerró la MacBook mientras se fundía
            self.gota = None
            self.r_iman.fijar(0.0, avisar=False)
            self.r_union.fijar(0.0, avisar=False)
        if self.isVisible():
            ventanas.sobre_la_barra_de_menus(self, muesca is not None)

    def lugar_base(self, area: QRect) -> QPoint:
        if self.muesca is not None:
            centro = self.muesca.x() + self.muesca.width() / 2
            return QPoint(round(centro - self.width() / 2), round(self.muesca.y()))
        return lugar_ventana(self.borde, self.k, area, self.width(), self.height())

    @property
    def tope(self) -> int:
        """Metida en la muesca, lo que ocupa ella arriba: ahí en el medio no hay pantalla, así que lo que se
        despliega va debajo. Si no, 0."""
        return round(self.muesca.height()) if self.muesca is not None and not self.arrastrando else 0

    @property
    def asoma(self) -> int:
        """Metida en la muesca, lo que se ve de la chica: los ojos, solo mientras Claude trabaja."""
        return ASOMA if self.trabajando else 0

    def contenido(self) -> QRectF:
        """El cuerpo sin la franja de la muesca: donde van la lista, los permisos y los avisos."""
        return self.rect_cuerpo().adjusted(0, self.tope, 0, 0)

    def colocar(self, _valor: float | None = None) -> None:
        """Mueve la ventana a donde va (más lo que le falte deslizarse) y el desenfoque con ella."""
        destino = QPoint(round(self.base.x() + self.r_dx.x), round(self.base.y() + self.r_dy.x))
        if destino != self.pos():
            self.move(destino)
            if self.vidrio and self.isVisible():
                self.seguir_vidrio(forzar=True)
        # macOS no la deja pasar por encima de la barra de menús: lo que la haya empujado para abajo se le descuenta
        # al cuerpo adentro de la ventana (rect_cuerpo), así se ve donde tiene que estar.
        techo = ventanas.techo_real(self) if self.isVisible() else None
        self.empujada = 0 if techo is None else max(0, techo - destino.y())
        if self.empujada:
            self.move(destino.x(), techo)  # que Qt sepa dónde quedó: de ahí salen las coordenadas del mouse
        self.repintar()

    def pantalla_nueva(self, pantalla) -> None:
        pantalla.availableGeometryChanged.connect(self.al_cambiar_pantalla)
        self.al_cambiar_pantalla()

    def al_cambiar_pantalla(self, *_) -> None:
        # (un momento después: al sacar un monitor, Windows todavía está acomodando las ventanas)
        QTimer.singleShot(300, self.reubicar)

    def reubicar(self) -> None:
        if self.arrastrando:
            self.muescas = self.buscar_muescas()
        if self.timer_tic.isActive():  # (apagada no hace falta: se ubica al volver a mostrarla)
            self.ubicar()
            self.zona = self.rect()
            self.repintar()

    def guardar_lugar(self, pantalla: str, borde: str, k: float) -> None:
        """Anota dónde la dejaste en ese monitor, sobre lo que haya en disco (los ajustes pueden estar
        guardando otras cosas). La memoria queda igual que el disco: así al releerlo no se vuelve a ubicar.
        En la muesca solo se anota eso: dónde estaba flotando queda, para cuando vuelva a salir."""
        cambios: dict = {}
        if borde == "muesca" or self.muescas:  # (con la MacBook cerrada, moverla no cambia lo elegido)
            cambios["donde"] = "muesca" if borde == "muesca" else "flotante"
        if borde != "muesca":
            cambios["pantalla"] = pantalla

        def anotar(isla: dict) -> None:
            isla.update(cambios)
            if borde != "muesca":
                isla["lugares"] = {**isla["lugares"], pantalla: {"borde": borde, "k": k}}
        try:
            disco = m.cargar_config()
            anotar(disco["barra"])
            m.guardar_config(disco)
            self.isla["lugares"] = disco["barra"]["lugares"]
        except OSError as e:
            m.log(f"[barra] no se pudo guardar dónde quedó: {e}")
        anotar(self.isla)

    # --- arrastrarla ------------------------------------------------------------------

    def empezar_arrastre(self, cursor: QPointF) -> None:
        """La levanta: vuelve a pastilla y se acomoda (deslizándose) con el centro debajo del mouse. De la muesca
        sale como una gota: negra y unida a ella hasta que se aleja."""
        cuerpo, tope = self.rect_cuerpo(), self.tope
        self.gota = None
        self.soltar_brote()
        self.muescas = self.buscar_muescas()
        self.arranco_cerca = not tope and not self.volando and any(
            n.adjusted(-ENTRA[0], 0, ENTRA[0], ENTRA[1]).contains(cursor) for n in self.muescas)
        if tope:
            self.cerca = self.ultima_cerca = QRectF(self.muesca)
            self.r_iman.fijar(1.0, avisar=False)
            self.r_union.fijar(1.0, avisar=False)
            if self.asomando and not (self.pedido or self.hecho or self.aviso or self.abierta):
                self.r_nombre.ir_a(0.0, desde=1.0)
            # Desplegada, se achica desde donde está la lista; con los ojos asomando, sale de ahí (quedan en el mismo
            # lugar); si no, nace detrás de la muesca.
            asoma = cuerpo.height() - tope
            arriba, alto = (0, asoma) if asoma > ASOMA / 2 else (-ALTO_CHICA, ALTO_CHICA)
            cuerpo = (cuerpo.adjusted(0, tope, 0, 0) if asoma > ASOMA + ALTO_CHICA
                      else QRectF(cuerpo.x() + 2, cuerpo.y() + tope + arriba, cuerpo.width() - 4, alto))
            self.r_ancho.x, self.r_alto.x = cuerpo.width(), cuerpo.height()
        centro = QPointF(self.pos()) + cuerpo.center()
        self.arrastrando = True
        if self.muescas:  # (para poder pasar por encima de la barra de menús)
            ventanas.sobre_la_barra_de_menus(self, True)
        self.timer_abrir.stop()
        self.timer_cerrar.stop()
        self.detalle_abierto = False
        self.abrir(False)
        self.revisar_raya()  # (si era una rayita, deja de serlo)
        self.medir()
        if tope:  # (el objetivo pudo no cambiar, y el tamaño sí)
            self.r_ancho.ir_a(self.r_ancho.objetivo)
            self.r_alto.ir_a(self.r_alto.objetivo)
        self.zona = self.rect()
        self.base = (cursor - QPointF(self.width() / 2, self.height() / 2)).toPoint()
        # (rect_cuerpo, arrastrando, va centrado en la ventana: el desfase lo trae desde donde estaba)
        desfase = centro - cursor
        self.r_dx.configurar(0.16, 1.0)
        self.r_dy.configurar(0.16, 1.0)
        self.r_dx.ir_a(0.0, desde=desfase.x())
        self.r_dy.ir_a(0.0, desde=desfase.y())
        self.colocar()
        self.repaint()
        m.log("[barra] arrastrándola")

    def arrastrar(self, cursor: QPointF) -> None:
        self.base = (cursor - QPointF(self.width() / 2, self.height() / 2)).toPoint()
        self.revisar_muesca(cursor)
        # Cuanto más se estira el puente, más se le estira la cara; al cortarse, vuelve de golpe.
        tiron = 0.0
        if self.cerca is not None:
            tiron = min(1.0, max(0.0, (cursor.y() - ALTO_CHICA / 2 - self.cerca.bottom()) / ALCANCE))
        if abs(tiron - self.r_tiron.objetivo) > 0.01:
            self.r_tiron.ir_a(tiron)
        self.colocar()

    @staticmethod
    def buscar_muescas() -> list[QRectF]:
        return [n for n in map(ventanas.muesca, QGuiApplication.screens()) if n is not None]

    def revisar_muesca(self, cursor: QPointF) -> None:
        """¿Está cerca de una muesca? Mientras lo esté, la agarra: soltarla ahí es meterla (ver soltar). Si flotaba
        justo debajo, moverla un poco no es meterla: hay que llevar el mouse hasta la muesca (o alejarse y volver)."""
        def alcanza(n: QRectF, lado: float, abajo: float) -> bool:
            return n.adjusted(-lado, -abajo, lado, abajo).contains(cursor)
        self.arranco_cerca = self.arranco_cerca and any(alcanza(n, *ENTRA) for n in self.muescas)
        entra = (ENTRA[0], 0) if self.arranco_cerca else ENTRA
        cerca = next((n for n in self.muescas if alcanza(n, *(SALE if n == self.cerca else entra))), None)
        if self.volando and not self.volando[2] and self.r_vuelo.x > 0.3:
            cerca = None  # sale sola: se desprende en el camino, aunque vaya a quedar justo debajo
        if cerca == self.cerca:
            return
        self.cerca = cerca
        self.ultima_cerca = cerca or self.ultima_cerca
        self.r_iman.ir_a(1.0 if cerca else 0.0)
        self.r_union.ir_a(1.0 if cerca else 0.0)
        self.mirada.parpadear()  # (se da cuenta)

    def soltar(self, cursor: QPointF, volando: bool | None = None) -> None:
        """La suelta: se funde con la muesca si está cerca; si no, se pega al borde más cercano del monitor donde está
        el mouse y se desliza hasta ahí. volando: vino sola (True, a la muesca; False, a donde flotaba) y no hay nada
        que anotar."""
        pantalla = QGuiApplication.screenAt(cursor.toPoint()) or self.pantalla_actual()
        cuerpo = self.rect_cuerpo().translated(QPointF(self.pos()))  # donde se ve ahora, en la pantalla
        self.arrastrando = False
        self.empujada = 0  # (ya está contada en cuerpo; colocar la vuelve a medir)
        cerca, self.cerca = self.cerca, None
        if cerca is not None and volando is not False:
            if volando is None:
                self.guardar_lugar("", "muesca", 0.5)
            self.fundir(cerca, cuerpo)
            return
        for resorte in (self.r_iman, self.r_union, self.r_tiron):
            if resorte.x or resorte.objetivo:
                resorte.ir_a(0.0)
        self.poner_en_muesca(None)
        if not pantalla:
            self.ubicar()
            return
        if volando is None:
            area = ventanas.area_libre(pantalla)
            borde, k = elegir_lugar(area, cuerpo)
            self.guardar_lugar(pantalla.name(), borde, k)
        else:
            pantalla = self.pantalla_actual()
            area = ventanas.area_libre(pantalla)
            borde, k = self.lugar(pantalla)
        # Todo se calcula antes de mover la ventana, que se mueve una sola vez: ya en su lugar nuevo, con el
        # desfase que la deja justo donde se veía (y que se desliza hasta cero).
        self.borde, self.k = borde, k
        self.zona = self.rect()
        self.medir()
        self.base = self.lugar_base(area)
        nuevo = self.rect_cuerpo().translated(QPointF(self.base))
        self.r_dx.configurar(0.34, 0.74)
        self.r_dy.configurar(0.34, 0.74)
        self.r_dx.ir_a(0.0, desde=cuerpo.left() - nuevo.left())
        self.r_dy.ir_a(0.0, desde=cuerpo.top() - nuevo.top())
        self.colocar()
        self.repaint()  # lo de adentro ya en su lugar nuevo, en el mismo cuadro en que se movió
        self.desplegada_hasta = max(self.desplegada_hasta, time.monotonic() + SEG_SOLTAR)
        m.log(f"[barra] soltada: {borde} {k:.2f} en {pantalla.name()}")

    def fundir(self, muesca: QRectF, cuerpo: QRectF) -> None:
        """La muesca se la traga: la ventana ya va en su lugar definitivo y la pastilla (cuerpo: dónde se veía, en la
        pantalla) sube como una gota hasta quedar adentro."""
        self.borde, self.k = "muesca", 0.5
        self.r_dx.fijar(0.0, avisar=False)
        self.r_dy.fijar(0.0, avisar=False)
        self.poner_en_muesca(muesca)
        self.zonas_pedido = {}
        self.r_iman.ir_a(1.0)  # (antes que la gota: si ya era negra, llega en el acto)
        self.gota = cuerpo
        self.r_union.fijar(1.0, avisar=False)
        self.r_nombre.fijar(0.0, avisar=False)
        self.r_tiron.ir_a(0.0)
        self.llevar_en_la_gota(self.trae_aviso, True)
        self.tono = None
        self.zona = self.rect()
        self.base = self.lugar_base(QRect())
        self.medir()
        self.r_ancho.fijar(self.r_ancho.objetivo, avisar=False)
        alto = self.r_alto.objetivo
        self.r_alto.fijar(muesca.height(), avisar=False)  # (el cuerpo aparece con la gota: ver subir_gota)
        self.r_alto.objetivo = alto
        self.destello = True
        self.r_gota.ir_a(0.0, desde=1.0)
        self.colocar()
        self.repaint()
        m.log("[barra] en la muesca")

    def subir_gota(self, _valor: float) -> None:
        if self.gota is not None:
            if self.r_gota.moviendose and not self.r_alto.moviendose:  # el cuerpo crece a la par de la gota, que es la que se ve
                k = min(1.0, max(0.0, self.r_gota.x))
                self.r_alto.x = self.tope + (self.r_alto.objetivo - self.tope) * (1 - k)
            if self.destello and self.r_gota.x < 0.25:
                self.destello = False
                self.r_destello.ir_a(0.0, desde=1.0)
            if not self.r_gota.moviendose and not self.r_iman.moviendose:  # llegó, y ya es toda negra
                self.gota = None
                if not self.r_alto.moviendose:
                    self.r_alto.x = self.r_alto.objetivo
                self.r_iman.fijar(0.0, avisar=False)
                self.r_union.fijar(0.0, avisar=False)
        self.repintar()

    def rect_gota(self) -> QRectF:
        """Dónde está la gota ahora, en la ventana: de donde se la soltó a lo que va a asomar de la muesca (o, si no
        asoma nada, adentro de ella)."""
        if not self.r_gota.moviendose:  # ya entró: falta que termine de volverse negra
            r = self.rect_cuerpo()
            return (r.adjusted(0, self.tope - 27, 0, 0) if r.height() > self.tope + 1
                    else QRectF(r.x() + 8, r.bottom() - ALTO_CHICA - 2, r.width() - 16, ALTO_CHICA))
        k = 1.0 - self.r_gota.x  # (se pasa un poquito y vuelve)
        desde = self.gota.translated(-QPointF(self.pos()))
        ancho, alto = self.r_ancho.objetivo, self.r_alto.objetivo - self.empujada
        tope = self.tope - self.empujada
        x = (self.width() - ancho) / 2
        hasta = (QRectF(x, tope - 27, ancho, alto - tope + 27) if alto > tope + 1  # (sus esquinas de arriba, tapadas)
                 else QRectF(x + 8, tope - ALTO_CHICA - 2, ancho - 16, ALTO_CHICA))
        return QRectF(*(a + (b - a) * k for a, b in zip(desde.getRect(), hasta.getRect())))

    def volar(self, a_muesca: bool) -> None:
        """Se eligió en los ajustes: hace sola el mismo camino que arrastrándola. Si ya iba para el otro lado, da la
        vuelta desde donde está."""
        self.apretado = self.blanco = None  # (si justo la estaban apretando, ese clic ya no cuenta)
        destino = None
        if a_muesca:
            muesca = ventanas.muesca(self.pantalla_actual())
            if muesca is not None:
                destino = QPointF(muesca.center().x(), muesca.bottom() + 30)
        else:
            pantalla = self.pantalla_actual()
            borde, k = self.lugar(pantalla)
            base = lugar_ventana(borde, k, ventanas.area_libre(pantalla), self.width(), self.height())
            punto = lugar_cuerpo(borde, k, self.width(), self.height(), 150, ALTO_CHICA, ARRIBA)
            destino = QPointF(base) + punto + QPointF(75, ALTO_CHICA / 2)
        if destino is None:
            self.ubicar()
            return
        cuerpo = self.rect_cuerpo().translated(QPointF(self.pos()))
        desde = QPointF(cuerpo.center().x(), cuerpo.top() + self.tope) if self.tope else cuerpo.center()
        self.volando = (desde, destino, a_muesca)
        self.empezar_arrastre(desde)
        self.r_vuelo.ir_a(1.0, desde=0.0)

    def avanzar_vuelo(self, valor: float) -> None:
        if not self.volando:
            return
        desde, hasta, a_muesca = self.volando
        if self.r_vuelo.moviendose and valor < 0.985:
            self.arrastrar(desde + (hasta - desde) * valor)
            return
        self.arrastrar(hasta)
        pantalla = self.pantalla_actual()
        elegido = bool(pantalla) and self.lugar(pantalla)[0] == "muesca"
        if elegido != a_muesca:  # se cerró (o se abrió) la MacBook en el camino
            self.volar(elegido)
            return
        self.volando = None
        self.r_vuelo.fijar(1.0, avisar=False)
        self.soltar(hasta, volando=a_muesca)

    @property
    def quiere_desenfoque(self) -> bool:
        """Si con lo elegido va el desenfoque de atrás (lisa es opaca: no hace falta)."""
        isla = self.config["barra"]
        return isla["desenfoque"] and isla["estilo"] == "vidrio"

    def aplicar_opciones(self) -> None:
        """Lo que cambia al tocar las opciones en los ajustes: dónde va, el desenfoque y el rebote."""
        pantalla = self.pantalla_actual()
        a_muesca = bool(pantalla) and self.lugar(pantalla)[0] == "muesca"
        # En camino para el otro lado cuenta como si ya estuviera ahí. (Arrastrándola a mano no: decide dónde se suelta.)
        en_muesca = self.volando[2] if self.volando else self.muesca is not None
        if (pantalla and a_muesca != en_muesca and self.isVisible() and (self.volando or not self.arrastrando)
                and not animacion.reducir_movimiento()):
            self.volar(a_muesca)
        else:
            self.ubicar()
        if self.vidrio and not self.quiere_desenfoque:
            self.vidrio.hide()
            self.vidrio.deleteLater()
            self.vidrio = None
        elif (not self.vidrio and self.quiere_desenfoque and self.desenfoque_posible and self.isVisible()):
            self.vidrio = Desenfoque()
            if not self.vidrio.prender(self, self.rect_desenfoque()):
                self.vidrio.deleteLater()
                self.vidrio, self.desenfoque_posible = None, False
        rebote = self.isla["rebote"]
        self.r_ancho.configurar(0.42, 0.66 if rebote else 1.0)
        self.r_alto.configurar(0.50, 0.70 if rebote else 1.0)
        self.clave_quieto = None
        self.zona = self.rect()  # que se repinte todo: pudo cambiar de lugar o de tamaño
        self.repintar()

    def hay_pantalla_completa(self) -> bool:
        # Una ventana maximizada no cuenta (aunque tape todo porque la barra de tareas se esconde sola).
        return self.isla["pantalla_completa"] and ventanas.pantalla_completa(maximizada_no_cuenta=True)

    def sin_chats(self) -> bool:
        """Ningún chat se movió en los minutos elegidos (o Claude está cerrado): se va hasta que vuelva uno."""
        if not self.isla["esconder_sin_chats"]:
            return False
        if self.encima or self.abierta or self.arrastrando or self.apretado:
            return False  # no se le va de abajo del mouse (ni de la mano)
        if not self.lector.listo.is_set():
            return True  # hasta la primera lectura no se sabe nada: escondida, así no aparece y se va
        return seguimiento.sin_chats(self.ultima_chat, time.time(), self.isla["minutos_sin_chats"])

    def debe_esconderse(self) -> bool:
        # Un chat esperando permiso puede no moverse en un rato: con un pedido a la vista no se va.
        yendose = bool(self.brote) and self.isVisible()  # (que termine de esconderse, sin cortarse)
        return self.hay_pantalla_completa() or (
            self.sin_chats() and not (self.pedido or self.hecho or self.aviso or yendose))

    def quiere_raya(self) -> bool:
        """La pestañita: ¿hay algo que mirar? Un permiso, un aviso, el mouse encima, una sesión que recién
        terminó o recién aparecida, no; Claude trabajando sí puede ser rayita (late con tu color)."""
        if not self.isla["pestana"] or self.arrastrando or self.apretado:
            return False
        if self.muesca is not None:
            return False  # (ahí la chica ya se esconde sola)
        if self.encima or self.abierta or self.pedido or self.hecho or self.aviso:
            return False
        return time.monotonic() >= self.desplegada_hasta

    def revisar_raya(self) -> None:
        quiere = self.quiere_raya()
        if quiere != self.raya:
            self.raya = quiere
            self.encima_desde = None
            self.r_raya.ir_a(1.0 if quiere else 0.0)
            self.zona = self.rect()
            self.medir()

    def revisar_pantalla(self) -> None:
        """Está siempre, menos sobre un video, un juego o una presentación en pantalla completa y (si se
        eligió) cuando hace rato que no hay ningún chat activo."""
        self.en_pantalla_completa = self.hay_pantalla_completa()
        esconder = self.debe_esconderse()
        if esconder and not self.oculta:
            self.oculta = True
            self.esconder()
        elif not esconder and self.oculta:
            self.oculta = False
            self.aparecer()
            self.repintar()
        elif not esconder and self.vidrio:
            self.seguir_vidrio(forzar=True)  # que siga justo debajo

    def puede_pedir(self) -> bool:
        """¿La isla puede mostrar pedidos de permiso? (prendida, con la opción y no en pantalla completa)"""
        return self.timer_pedidos.isActive() and self.isla["permisos"] and not self.en_pantalla_completa

    def revisar_pedidos(self) -> None:
        """Cada 300 ms: ¿hay algún pedido de permiso esperando? La isla los toma todos (así el hook no saca el
        cartel de la mascota) y muestra el más viejo; los otros esperan su turno con un "+1". Cada pedido se
        reconoce por su clave (un pid se puede repetir)."""
        ahora = time.time()
        if self.hecho and time.monotonic() > self.hecho[1]:
            self.hecho = None
        puede = self.puede_pedir()
        if puede and ahora - self.ultimo_latido > pedidos.LATIDO:
            pedidos.latir(m.PEDIDOS)  # "acá estoy": si no, el hook ni la espera
            self.ultimo_latido = ahora
        if not puede:
            self.soltar_pedidos()
            return
        lista = pedidos.pendientes(m.PEDIDOS, ahora)
        claves = {d["clave"] for d in lista}
        self.tomados = {c: d for c, d in self.tomados.items() if c in claves}
        self.respondidos &= claves
        lista = [d for d in lista if d["clave"] not in self.respondidos]
        for d in lista:
            if d["clave"] not in self.tomados:
                try:
                    pedidos.contestar(m.PEDIDOS, d, visto=True)
                    self.tomados[d["clave"]] = d
                except OSError as e:
                    m.log(f"[barra] no se pudo tomar el pedido de permiso: {e}")
        lista = [d for d in lista if d["clave"] in self.tomados]
        antes = self.pedido
        if self.pedido and self.pedido["clave"] not in self.tomados:
            self.pedido = None  # se contestó en otro lado (terminal, cartel) o se le pasó el tiempo
        if not self.pedido and not self.hecho and lista:
            self.mostrar_pedido(lista[0])
        self.en_cola = max(0, len(lista) - (1 if self.pedido else 0))
        if antes and not self.pedido and not self.hecho:
            m.log("[barra] pedido de permiso cerrado")
            self.desplegada_hasta = max(self.desplegada_hasta, time.monotonic() + SEG_SOLTAR)
        self.r_pedido.ir_a(1.0 if self.pedido or self.hecho else 0.0)
        self.medir()

    def mostrar_pedido(self, pedido: dict) -> None:
        self.pedido, self.mostrado = pedido, ("pedido", pedido)
        self.detalle_abierto = False
        self.zonas_pedido = {}  # hasta que se pinten los botones de este, no hay nada que tocar
        self.pedido_desde = time.monotonic()  # un clic que iba para el anterior no cae en este
        self.sonidos.tocar(pedido.get("sonido") or "", self.config["volumen"])
        self.timer_abrir.stop()
        self.abrir(False)  # si estaba estirada mostrando las sesiones, vuelve a pastilla
        if self.oculta:
            self.revisar_pantalla()  # escondida por falta de chats: vuelve
        m.log(f"[barra] pedido de permiso a la vista: {pedido['etiqueta']}")

    def soltar_pedidos(self) -> None:
        """La isla no los puede mostrar más (se apagó, se sacó la opción o hay pantalla completa): les avisa a
        los hooks, que dejan de esperarla."""
        if self.ultimo_latido:
            pedidos.callar(m.PEDIDOS)
            self.ultimo_latido = 0.0
        if not self.tomados and not self.pedido:
            return
        for d in self.tomados.values():
            try:
                pedidos.contestar(m.PEDIDOS, d, visto=False)
            except OSError:
                pass
        m.log(f"[barra] suelta {len(self.tomados)} pedido(s) de permiso")
        self.tomados, self.pedido, self.en_cola = {}, None, 0
        self.zonas_pedido = {}
        self.detalle_abierto = False
        self.r_pedido.ir_a(1.0 if self.hecho else 0.0)
        self.medir()

    def decidir(self, decision: str) -> None:
        """Un clic en Permitir o Denegar: se le contesta al hook, que se lo devuelve a Claude Code."""
        pedido = self.pedido
        if not pedido:
            return
        try:
            pedidos.contestar(m.PEDIDOS, pedido, visto=True, decision=decision)
        except OSError as e:  # (ya se reintentó): los botones quedan, se puede volver a tocar
            m.log(f"[barra] no se pudo contestar el permiso: {e}")
            return
        m.log(f"[barra] permiso {decision}: {pedido['etiqueta']}")
        self.respondidos.add(pedido["clave"])
        self.tomados.pop(pedido["clave"], None)
        self.pedido = None
        texto = t("Permitido") if decision == "allow" else t("Denegado")
        self.hecho_desde = time.monotonic()
        self.hecho, self.mostrado = (texto, self.hecho_desde + SEG_BORDE + 1.0, decision), ("hecho", (texto, decision))
        self.desplegada_hasta = max(self.desplegada_hasta, self.hecho_desde + SEG_BORDE + 1.0 + SEG_SOLTAR)
        self.detalle_abierto = False
        self.medir()
        self.repintar()

    # --- avisos (terminó, necesita algo, error...) ------------------------------------
    # Llegan si en los ajustes están prendidos los "Avisos en la Dynamic Island" (el hook los deja en m.AVISOS). La
    # isla se estira a dos renglones, los muestra unos segundos (más si el mouse está encima) y vuelve. Un
    # pedido de permiso tiene prioridad: el aviso espera a que se conteste.

    def revisar_avisos(self) -> None:
        ahora = time.time()
        puede = self.timer_avisos.isActive() and not self.en_pantalla_completa
        if not puede:
            self.soltar_avisos()
            return
        if ahora - self.latido_avisos > pedidos.LATIDO:
            pedidos.latir(m.AVISOS)  # "acá estoy": si no, el hook manda el aviso a la mascota
            self.latido_avisos = ahora
        for d in pedidos.avisos_nuevos(m.AVISOS, ahora):
            self.encolar_aviso(d)
        # "Necesito tu permiso" de una sesión cuyo pedido ya está en la isla, con sus botones, sobra (aunque el
        # aviso haya llegado una vuelta antes que el pedido): ni el que se ve ni los que esperan.
        con_pedido = {p.get("sesion") for p in (self.pedido or {}, *self.tomados.values())} - {None, ""}
        if con_pedido:
            def sobra(a: dict | None) -> bool:
                return bool(a) and a["estado"] == "permiso" and a["sesion"] in con_pedido
            self.avisos_cola = [a for a in self.avisos_cola if not sobra(a)]
            if sobra(self.aviso):
                self.aviso = None
        reloj = time.monotonic()
        if self.aviso and (self.pedido or self.hecho):  # llegó un permiso: el aviso vuelve a la fila
            self.avisos_cola.insert(0, self.aviso)
            self.aviso = None
        elif self.aviso and self.encima:
            self.aviso_hasta = max(self.aviso_hasta, reloj + 1.5)  # no se va de abajo del mouse
        elif self.aviso and reloj > self.aviso_hasta:
            self.aviso = None
        # El siguiente, recién cuando la isla volvió a achicarse: se cierra y se abre de nuevo, como en el iPhone.
        if not self.aviso and self.avisos_cola and not (self.pedido or self.hecho) and self.r_aviso.x < 0.1:
            self.mostrar_aviso(self.avisos_cola.pop(0))
        self.r_aviso.ir_a(1.0 if self.aviso else 0.0)
        self.medir()

    def encolar_aviso(self, crudo: dict) -> None:
        # Solo lo que se usa, con el tipo que corresponde (un archivo raro no traba la isla).
        d = {clave: crudo.get(clave) if isinstance(crudo.get(clave), str) else ""
             for clave in ("estado", "mensaje", "titulo", "detalle", "sesion", "sonido", "chat_abierto", "abrir")}
        try:
            d["ventana"], d["segundos"] = int(crudo.get("ventana") or 0), float(crudo.get("segundos") or 5)
        except (TypeError, ValueError):
            d["ventana"], d["segundos"] = 0, 5.0
        self.avisos_contados += 1
        d["_clave"] = str(self.avisos_contados)  # (uno nuevo de la misma sesión puede reemplazarlo)
        sesion = d["sesion"]
        if sesion and self.aviso and self.aviso.get("sesion") == sesion:
            self.mostrar_aviso(d)  # lo nuevo de esa misma sesión reemplaza al que se ve
            return
        self.avisos_cola = [a for a in self.avisos_cola if not sesion or a.get("sesion") != sesion][-5:] + [d]

    def mostrar_aviso(self, d: dict) -> None:
        self.aviso = self.aviso_visto = d
        try:
            segundos = max(2.0, min(60.0, float(d.get("segundos") or 5)))
        except (TypeError, ValueError, OverflowError):
            segundos = 5.0
        self.aviso_hasta = time.monotonic() + segundos
        d["_segundos"] = segundos
        # La pestañita: el aviso es lo que la despliega (ver tic); después queda un momento antes de achicarse.
        self.desplegada_hasta = max(self.desplegada_hasta, self.aviso_hasta + SEG_SOLTAR)
        if not d.get("_sonado"):  # (si volvió a la fila por un permiso, no suena otra vez)
            d["_sonado"] = True
            self.sonidos.tocar(d.get("sonido") or "", self.config["volumen"])
        self.timer_abrir.stop()
        self.abrir(False)  # si estaba estirada mostrando las sesiones, vuelve a pastilla
        if self.oculta:
            self.revisar_pantalla()  # escondida por falta de chats: vuelve
        self.revisar_raya()  # si era una rayita, se despliega ya
        m.log(f"[barra] aviso a la vista: {d.get('estado')} · {d.get('titulo')}")

    def soltar_avisos(self) -> None:
        """La isla no puede mostrar avisos (se apagó o hay pantalla completa): deja de decir "acá estoy" y los
        próximos van a la mascota, si está prendida. Los que esperaban su turno se sueltan: con "Las dos" la
        mascota ya los mostró, y con "Dynamic Island" está apagada."""
        if self.latido_avisos:
            pedidos.callar(m.AVISOS)
            self.latido_avisos = 0.0
        if self.aviso or self.avisos_cola:
            visto = self.aviso and self.aviso_hasta - time.monotonic() < self.aviso.get("_segundos", 5.0) - 3
            if any(a.get("abrir") for a in [*([] if visto else [self.aviso or {}]), *self.avisos_cola]):
                import wrapped  # el de los lunes sale una vez por semana: si no se llegó a ver, vuelve después
                wrapped.olvidar_avisada()
            self.aviso, self.avisos_cola = None, []
            self.r_aviso.ir_a(0.0)
            self.medir()

    def ancho_aviso(self) -> float:
        return ancho_aviso(self.aviso or {})

    def pintar_aviso(self, p: QPainter, r: QRectF, col: dict, entra: float) -> None:
        d = self.aviso_visto
        queda = None
        if d is self.aviso:
            queda = max(0.0, min(1.0, (self.aviso_hasta - time.monotonic()) / d.get("_segundos", 5.0)))
        pintar_aviso(p, r, col, d, entra, queda, self.encima, icono=not (self.tope and self.r_brote.x > 0.01))

    def tic(self) -> None:
        """Los datos: sesiones nuevas, la cuenta regresiva y el ancho que hace falta."""
        ahora = time.monotonic()
        dt = min(1.5, ahora - self.reloj)
        self.reloj = ahora
        foto_hora, sesiones = self.lector.foto
        if foto_hora != self.foto_hora or sesiones is not self.crudas:
            self.foto_hora, self.crudas = foto_hora, sesiones
        self.sesiones = seguimiento.visibles(self.crudas, self.quitadas)
        try:  # la config se vuelve a leer apenas cambia el archivo: las opciones se ven al instante
            guardada = m.CONFIG.stat().st_mtime_ns
        except OSError:
            guardada = 0
        if guardada != self.config_guardada:
            self.config_guardada = guardada
            antes, self.config = self.config["barra"], m.cargar_config()
            if self.config["barra"] != antes:
                self.aplicar_opciones()
        self.trabajando = any(s["trabajando"] for s in self.sesiones)
        # Una sesión que trabajaba y ya no (y sigue en la lista): terminó, se despliega un rato. (Recién en la
        # segunda lectura: al arrancar, las que esperan no "terminaron".) Si los avisos llegan a la isla, el
        # aviso es el que la despliega (mostrar_aviso), con su propio tiempo: esto es para cuando van a la
        # mascota.
        trabajan = {s["id"] for s in self.sesiones if s["trabajando"]}
        if self.lector.listo.is_set():
            por_su_canal = self.config["avisos_en"] != "mascota" and bool(self.latido_avisos)
            if (not por_su_canal and self.trabajaban is not None
                    and (self.trabajaban - trabajan) & {s["id"] for s in self.sesiones}):
                self.desplegada_hasta = max(self.desplegada_hasta, time.monotonic() + SEG_AVISO)
            self.trabajaban = trabajan
        ahora_reloj, minutos = time.time(), self.isla["minutos_sin_chats"]
        antes = self.ultima_chat
        self.ultima_chat = seguimiento.ultima_actividad(self.sesiones, antes, ahora_reloj)
        if (self.oculta and seguimiento.sin_chats(antes, ahora_reloj, minutos)
                and not seguimiento.sin_chats(self.ultima_chat, ahora_reloj, minutos)):
            self.revisar_pantalla()  # se activó un chat: vuelve ya, sin esperar el repaso de cada segundo
        self.suavizar(dt)
        self.medir()
        self.repintar()
        # Sin nada trabajando ni el mouse encima, alcanza con un repaso por segundo (los relojes de "hace").
        self.timer_tic.setInterval(250 if self.encima or self.abierta or self.trabajando else 1000)

    def cuadro(self) -> None:
        """Los cuadros: dónde está el mouse y, si algo se mueve (latido, brillos, reflejo), repintar."""
        if not self.isVisible():  # escondida por la pantalla completa: nada que animar
            if self.timer_cuadro.interval() != 500:
                self.timer_cuadro.setInterval(500)
            return
        self.vigilar_boton()
        self.revisar_encima()
        self.revisar_raya()
        cerca = self.encima or self.abierta
        pidiendo = bool(self.pedido or self.hecho or self.aviso)
        self.mirada.animo = ("despierta" if self.trabajando or pidiendo else "tranquila" if self.sesiones
                             else "dormida")
        r = self.rect_cuerpo()
        dx, dy = self.cursor.x() - (r.left() + 30), self.cursor.y() - (r.top() + 15)
        if self.brote:  # cayendo miran para abajo; al esconderse, a la muesca
            self.mirada.seguir = (0.0, 1.0 if self.brote == "cae" else -1.0)
        elif self.arrastrando and self.cerca is not None:  # la muesca la llama
            self.mirada.seguir = (max(-1.0, min(1.0, (self.cerca.center().x() - self.pos().x() - r.left() - 30) / 90)), -1.0)
        elif (abs(dx) < 420 and -40 < dy < 320
                and self.mirada.animo != "dormida"):  # el mouse anda cerca: lo miran
            self.mirada.seguir = (max(-1.0, min(1.0, dx / 120)), max(-1.0, min(1.0, dy / 80)))
        else:
            self.mirada.seguir = None
        if self.mirada.avanzar() or cerca or self.trabajando or pidiendo:
            self.repintar()
        # 60 por segundo con el mouse encima, 30 para el latido solo, y casi nada si no pasa nada.
        intervalo = 16 if cerca else 33 if self.trabajando or pidiendo else 60
        if self.timer_cuadro.interval() != intervalo:
            self.timer_cuadro.setInterval(intervalo)

    def vigilar_boton(self) -> None:
        """Windows le sacó el mouse con el botón apretado (la tecla Windows, un aviso de UAC) y no llegó el
        soltar: se suelta acá. Se espera un momento, que el soltar puede estar por llegar (y es un clic)."""
        if not self.apretado or not self.con_mouse or self.boton_apretado():
            self.suelto_desde = None
        elif self.suelto_desde is None:
            self.suelto_desde = time.monotonic()
        elif time.monotonic() - self.suelto_desde > 0.2:
            self.soltar_boton()
            if self.arrastrando:
                self.soltar(QPointF(QCursor.pos()))

    @staticmethod
    def boton_apretado() -> bool:
        """¿El botón izquierdo sigue apretado de verdad? (Qt solo lo sabe por los eventos que le llegan.)"""
        if ventanas.ES_WINDOWS:
            # GetAsyncKeyState mira los botones físicos: con el mouse para zurdos, el principal es el otro.
            u32 = ctypes.windll.user32
            principal = 0x02 if u32.GetSystemMetrics(23) else 0x01  # SM_SWAPBUTTON
            return bool(u32.GetAsyncKeyState(principal) & 0x8000)
        return bool(QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton)

    def repintar(self, _valor: float | None = None) -> None:
        """Repinta solo el cuerpo (y lo que ocupaba antes), no la ventana entera, y corre el desenfoque."""
        if not self.isVisible():
            return
        self.ajustar_ventana()
        if self.recortada:
            forma = QRegion(self.forma().toFillPolygon().toPolygon())
            if forma != self.mask():
                self.setMask(forma)
        cuerpo = self.rect_cuerpo()
        if self.gota is not None:
            cuerpo = cuerpo.united(self.rect_gota())
        elif not self.tope and (self.r_iman.x > 0.01 or self.r_union.x > 0.01) and self.ultima_cerca is not None:
            cuerpo = cuerpo.united(self.ultima_cerca.translated(-QPointF(self.pos())))
        zona = cuerpo.adjusted(-MARGEN, -MARGEN, MARGEN, MARGEN).toAlignedRect()
        self.update(zona.united(self.zona))
        self.zona = zona
        # (moviéndose de lugar también: Windows corre el desenfoque con un cuadro de atraso)
        cambiando = (self.r_ancho.moviendose or self.r_alto.moviendose or self.arrastrando
                     or self.r_dx.moviendose or self.r_dy.moviendose or self.r_brote.moviendose)
        if cambiando and self.r_tapar.objetivo != 1.0:
            self.r_tapar.configurar(0.10, 1.0)
            self.r_tapar.ir_a(1.0)
        elif not cambiando and self.r_tapar.objetivo != 0.0:
            self.r_tapar.configurar(0.45, 1.0)
            self.r_tapar.ir_a(0.0)
        # (el desenfoque se mueve en paintEvent, junto con lo que se dibuja: si se movía acá, iba un cuadro
        # adelantado y al achicarse asomaba un rectángulo borroso al costado de la pastilla)

    def ajustar_ventana(self) -> None:
        """Donde el compositor no deja pasar el mouse por lo transparente, la ventana se achica a la pastilla. Se
        agranda entera al empezar a cambiar y se achica recién al quedarse quieta: así no cambia en cada cuadro. También
        al apretarla: si creciera con el mouse ya moviéndose, Sway creería que salió y cortaría el arrastre."""
        recorte = self.recorte()
        if recorte is None:
            return
        quieta = not (self.r_ancho.moviendose or self.r_alto.moviendose or self.r_raya.moviendose or self.apretado
                      or self.r_brote.moviendose
                      or self.arrastrando)
        hace_falta = self.rect_cuerpo().adjusted(-MARGEN, -MARGEN, MARGEN, MARGEN)
        if quieta:
            self.recortar(hace_falta)
        elif self.apretado or self.arrastrando or not recorte.contains(hace_falta.intersected(QRectF(self.rect()))):
            self.recortar(None)

    def suavizar(self, dt: float) -> None:
        """La cuenta regresiva baja de a un segundo y se acerca de a poco a la estimación nueva."""
        atraso = time.time() - self.foto_hora
        vivas = set()
        for s in self.sesiones:
            if not s["trabajando"] or s["falta"] is None:
                continue
            vivas.add(s["id"])
            objetivo = max(1.0, s["falta"] - atraso)
            actual = self.eta.get(s["id"])
            if actual is None or abs(actual - objetivo) > 600:
                self.eta[s["id"]] = objetivo
                continue
            actual = max(1.0, actual - dt)
            self.eta[s["id"]] = actual + (objetivo - actual) * min(1.0, dt * 0.9)
        for ident in list(self.eta):
            if ident not in vivas:
                del self.eta[ident]

    def transcurrido(self, s: dict) -> float:
        return s["transcurrido"] + (time.time() - self.foto_hora) if s["trabajando"] else 0.0

    # --- tamaño y mouse -----------------------------------------------------------

    def elegido(self, s: dict) -> str:
        """Lo que se eligió ver de una sesión que trabaja, o "" si no lo tiene (sin lista de tareas, sin haber usado
        ninguna herramienta...): ahí se muestra lo que lleva."""
        muestra, plan = self.isla["muestra"], s.get("plan")
        if muestra == "tareas" and plan and plan[1]:
            return f"{plan[0]}/{plan[1]} " + t("tareas")
        if muestra == "herramienta":
            return s["herramienta"].rsplit("__", 1)[-1]  # (las de un MCP: solo su nombre)
        if muestra == "tokens" and s["turno"]:
            return t("{tokens} tokens", tokens=seguimiento.formato_tokens(s["turno"]))
        return ""

    def texto_chica(self) -> tuple[str, str]:
        """(lo principal, lo de al lado) para la pastilla chica."""
        trabajando = [s for s in self.sesiones if s["trabajando"]]
        n = len(self.sesiones)
        resto = []
        if n and self.isla["sesiones"]:
            resto.append(t("1 sesión") if n == 1 else t("{n} sesiones", n=n))
        agentes = sum(s["agentes"] for s in self.sesiones)
        if agentes:
            resto.append(t("1 agente") if agentes == 1 else t("{n} agentes", n=agentes))
        if not self.isla["tiempo"]:  # con "Mientras trabaja" en Nada no hay texto principal: lo dicen los ojos
            return "", " · ".join(resto)
        if not trabajando:
            return (t("Sin sesiones activas") if not n else t("En espera")), " · ".join(resto)
        if self.isla["muestra"] != "falta":
            fm = QFontMetricsF(m.fuente(9, QFont.Weight.DemiBold))
            elegido = fm.elidedText(self.elegido(trabajando[0]), Qt.TextElideMode.ElideRight, 120)
            lleva = corto(self.transcurrido(trabajando[0]))
            return elegido or t("Pensando {tiempo}", tiempo=lleva), " · ".join(resto)
        con_eta = [s for s in trabajando if s["id"] in self.eta]
        if con_eta:
            proxima = min(con_eta, key=lambda s: self.eta[s["id"]])
            return "~" + corto(self.eta[proxima["id"]]), " · ".join(resto)
        return t("Pensando {tiempo}", tiempo=corto(self.transcurrido(trabajando[0]))), " · ".join(resto)

    def medir(self) -> None:
        if self.tope:
            self.medir_muesca()
            return
        if self.raya:  # una rayita acostada contra el borde de arriba o abajo, parada contra un costado
            largo, grosor = RAYA
            ancho, alto = (largo, grosor) if horizontal(self.borde) else (grosor, largo * 0.8)
            if abs(self.r_ancho.objetivo - ancho) > 0.5:
                self.r_ancho.ir_a(ancho)
            if abs(self.r_alto.objetivo - alto) > 0.5:
                self.r_alto.ir_a(alto)
            return
        if self.pedido or self.hecho:  # se alarga para el permiso (y no se estira con el mouse)
            ancho = math.ceil(self.ancho_pedido() / 2) * 2
            alto = ALTO_PEDIDO + (self.alto_detalle(ancho) if self.pedido and self.detalle_abierto else 0)
            if abs(self.r_ancho.objetivo - ancho) > 0.5:
                self.r_ancho.ir_a(ancho)
            if abs(self.r_alto.objetivo - alto) > 0.5:
                self.r_alto.ir_a(alto)
            return
        if self.aviso:  # un aviso: dos renglones, y tampoco se estira con el mouse
            ancho = self.aviso["_ancho"] = math.ceil(self.ancho_aviso() / 2) * 2
            if abs(self.r_ancho.objetivo - ancho) > 0.5:
                self.r_ancho.ir_a(ancho)
            if abs(self.r_alto.objetivo - ALTO_AVISO) > 0.5:
                self.r_alto.ir_a(ALTO_AVISO)
            return
        if self.abierta:
            alto = self.alto_abierta()
            if self.r_ancho.objetivo != ANCHO_ABIERTA:
                self.r_ancho.ir_a(ANCHO_ABIERTA)
            if abs(self.r_alto.objetivo - alto) > 0.5:
                self.r_alto.ir_a(alto)
            return
        principal, resto = self.texto_chica()
        fm1 = QFontMetricsF(m.fuente(9, QFont.Weight.DemiBold))
        fm2 = QFontMetricsF(m.fuente(9))
        # Lo mismo que ocupa en pintar_chica: los ojos, el texto principal, el resto y la luna.
        ancho = 12 + self.ancho_ojos() + 8 + fm1.horizontalAdvance(principal) + 18
        if resto:
            ancho += (10 if principal else 0) + fm2.horizontalAdvance(resto)
        if m.silenciada(self.config):
            ancho += 18
        if principal or resto:
            # De a 6 px: que el ancho no se re-anime cada vez que cambia un número de la cuenta regresiva.
            ancho = math.ceil(max(110, min(ancho, ANCHO_ABIERTA - 60)) / 6) * 6
        else:  # solo los ojos (o el punto): justo a su medida, con el mismo aire a los dos lados
            ancho = 24 + self.ancho_ojos() + (18 if m.silenciada(self.config) else 0)
        ancho += 8 if self.encima else 0
        if abs(self.r_ancho.objetivo - ancho) > 0.5:
            self.r_ancho.ir_a(ancho)
        if abs(self.r_alto.objetivo - ALTO_CHICA) > 0.5:
            self.r_alto.ir_a(ALTO_CHICA)

    def medir_muesca(self) -> None:
        """Como medir, metida en la muesca: chica queda escondida atrás de ella (que no se vea más ancha que la de
        verdad), con los ojos asomando debajo si Claude trabaja; lo demás se despliega debajo."""
        minimo = self.muesca.width() + 2 * AL_LADO
        if self.pedido or self.hecho:
            ancho = max(minimo, math.ceil(self.ancho_pedido() / 2) * 2)
            alto = ALTO_PEDIDO + (self.alto_detalle(ancho) if self.pedido and self.detalle_abierto else 0)
        elif self.aviso:
            ancho = self.aviso["_ancho"] = max(minimo + 80,  # (que su halo no llegue a la muesca)
                                                    math.ceil(self.ancho_aviso() / 2) * 2)
            alto = ALTO_AVISO
        elif self.abierta:
            ancho, alto = ANCHO_ABIERTA, self.alto_abierta()
        else:
            ancho, alto = self.muesca.width(), self.asoma
        if self.gota is None and not animacion.reducir_movimiento():
            ancho, alto = self.pasar_por_gota(ancho, alto)
        for resorte, objetivo in ((self.r_ancho, ancho), (self.r_alto, self.tope + alto)):
            if abs(resorte.objetivo - objetivo) > 0.5:
                resorte.ir_a(objetivo)

    # --- salir de la muesca y esconderse ----------------------------------------------
    # Para salir, de la muesca cae una gota con los ojos (o el ícono del aviso), cuelga un instante y se abre hacia los
    # costados. Para esconderse, lo mismo al revés. Los resortes marcan los tiempos: cada paso arranca cuando el anterior
    # ya casi llegó, así se puede arrepentir a mitad de camino sin saltos.

    def pasar_por_gota(self, ancho: float, alto: float) -> tuple[float, float]:
        """A dónde van ahora el ancho y el alto (debajo de la muesca) para terminar midiendo esto. Estirarse con el
        mouse no pasa por la gota: ahí se quiere la lista ya."""
        se_ve = self.r_alto.x - self.tope
        if alto > 0:
            escondida = se_ve < 2 and self.r_alto.objetivo <= self.tope + 0.5
            distinto = self.trae_aviso != (self.r_lleva.objetivo > 0.5)
            apurada = self.abierta or bool(self.pedido or self.hecho)  # (ya a la vista, un permiso no espera)
            if self.abierta or (self.brote == "cambia" and (apurada or not distinto)):
                self.r_lleva.ir_a(1.0 if self.trae_aviso else 0.0)
                if self.brote:
                    self.brote = ""
                    self.r_brote.ir_a(0.0)
            elif escondida or self.brote in ("junta", "sube"):
                self.brote = "cae"
                self.llevar_en_la_gota(self.trae_aviso, escondida)
                if escondida:
                    self.r_ancho.fijar(ancho, avisar=False)
                    self.r_brote.fijar(1.0, avisar=False)
                    self.r_tiron.ir_a(0.0, desde=0.9)
            elif not self.brote and distinto:
                if apurada:
                    self.llevar_en_la_gota(self.trae_aviso, True)
                else:
                    self.brote = "cambia"
                    self.r_brote.ir_a(1.0)
            if self.brote == "cambia":
                return self.r_ancho.objetivo, CAIDA
            return ancho, max(alto, CAIDA) if self.brote == "cae" else alto
        if self.brote in ("", "cae", "cambia") and se_ve > 2:
            self.brote = "junta"
            self.llevar_en_la_gota(self.r_aviso.x > 0.5, False)
            self.r_tiron.ir_a(0.0)
            self.r_brote.ir_a(1.0)  # (si ya era una gota, sigue de largo: ver seguir_brote)
        if self.brote:
            return self.r_ancho.objetivo, CAIDA if self.brote == "junta" else 0
        return ancho, 0

    @property
    def trae_aviso(self) -> bool:
        return bool(self.aviso) and not (self.pedido or self.hecho)

    def llevar_en_la_gota(self, aviso: bool, ya: bool) -> None:
        if aviso:
            self.asomando = False  # (los ojos no vuelven a aparecer mientras se va)
            self.tono = color_aviso(self.aviso_visto or {})
        else:
            self.tono = AMARILLO if self.pedido else None
        (self.r_lleva.fijar if ya else self.r_lleva.ir_a)(1.0 if aviso else 0.0)

    def seguir_brote(self, _valor: float | None = None) -> None:
        """En cada cuadro: ¿ya llegó a donde empieza el paso que sigue?"""
        se_ve = self.r_alto.x - self.tope
        if self.brote == "cae" and se_ve > CAIDA * 0.97:
            self.brote = ""
            self.r_brote.ir_a(0.0)
            self.r_destello.ir_a(0.0, desde=1.0)
            self.medir()
        elif self.brote == "cambia" and self.r_brote.x > 0.6:
            if self.trae_aviso != (self.r_lleva.objetivo > 0.5):
                self.llevar_en_la_gota(self.trae_aviso, False)
            if self.r_brote.x > 0.93:
                self.brote = ""
                self.r_brote.ir_a(0.0)
                self.r_destello.ir_a(0.0, desde=1.0)
                self.medir()
        elif self.brote == "junta" and self.r_brote.x > 0.93 and se_ve < CAIDA + 4:
            self.brote = "sube"
            self.r_tiron.ir_a(0.7)  # la muesca tira de ellos
            self.r_alto.ir_a(self.tope)
        elif self.brote == "sube" and se_ve < 0.5:
            self.soltar_brote()
            self.r_tiron.fijar(0.0, avisar=False)
            self.r_destello.ir_a(0.0, desde=0.8)
            if self.muesca is not None:
                self.r_ancho.fijar(self.muesca.width(), avisar=False)
        self.repintar()

    def soltar_brote(self) -> None:
        self.brote = ""
        self.r_brote.fijar(0.0, avisar=False)

    def rect_brote(self) -> QRectF:
        """El cuerpo mientras sale o se esconde: de la gota, debajo del medio de la muesca, a estar abierto y pegado al
        borde de la pantalla (con las esquinas de arriba del otro lado). Al abrirse se pasa un poquito."""
        r, k = self.rect_cuerpo(), self.r_brote.x
        gota = min(1.0, max(0.0, k))
        ancho = max(GOTA[0] * 0.8, r.width() + (GOTA[0] - r.width()) * k)
        arriba = (r.top() - 2 * RADIO) * (1 - gota) + (r.bottom() - GOTA[1]) * gota
        return QRectF(r.center().x() - ancho / 2, arriba, ancho, r.bottom() - arriba)

    def muesca_en_ventana(self) -> QRectF:
        n = self.muesca.translated(-QPointF(self.pos()))
        n.moveCenter(QPointF(self.width() / 2, n.center().y()))
        return n

    def viaje(self, contenido: QRectF) -> tuple[QPointF, QPointF, QPointF]:
        """(dónde van los ojos y el ícono estando abierta, dónde los lleva la gota)."""
        gota = self.rect_brote()
        if self.pedido or self.hecho:
            ojos_en = QPointF(contenido.left() + 12 + self.ancho_ojos() / 2, contenido.top() + ALTO_PEDIDO / 2)
        else:
            ojos_en = QPointF(contenido.left() + 14 + self.ancho_ojos() / 2, contenido.bottom() - ASOMA / 2)
        return ojos_en, centro_icono(contenido), QPointF(gota.center().x(), gota.bottom() - GOTA[1] / 2)

    def pintar_llevado(self, p: QPainter, contenido: QRectF, col: dict) -> None:
        """Lo que trae la gota, viajando del medio a su lugar a la izquierda (o al revés)."""
        k, aviso = min(1.0, max(0.0, self.r_brote.x)), min(1.0, max(0.0, self.r_lleva.x))
        ojos_en, icono_en, en_gota = self.viaje(contenido)
        for fuerza, lugar, que in ((1 - aviso, ojos_en, "ojos"), (aviso, icono_en, "aviso")):
            if fuerza < 0.01 or (que == "aviso" and not self.aviso_visto):
                continue
            centro = lugar + (en_gota - lugar) * k
            p.save()
            p.setOpacity(fuerza)
            p.translate(centro)
            p.scale(0.6 + 0.4 * fuerza, 0.6 + 0.4 * fuerza)
            p.translate(-centro)
            if que == "ojos" and self.pedido and not self.isla["ojos"]:  # sin ojos, el punto de los permisos
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(AMARILLO)
                p.drawEllipse(centro, 4, 4)
            elif que == "ojos":
                self.pintar_ojos(p, centro, col)
            else:
                pintar_icono(p, centro, self.aviso_visto, 1 - 0.2 * k)
            p.restore()

    def ancho_pedido(self) -> float:
        """Lo que ocupa la pastilla pidiendo permiso: ojos, la etiqueta, "+1" y los dos botones."""
        inicio = 12 + self.ancho_ojos() + 9
        fuerte = QFontMetricsF(m.fuente(9, QFont.Weight.DemiBold))
        if self.hecho or not self.pedido:
            return inicio + fuerte.horizontalAdvance(self.hecho[0] if self.hecho else "") + 18
        etiqueta = min(190.0, fuerte.horizontalAdvance(self.pedido["etiqueta"]) + 2)
        mas = QFontMetricsF(m.fuente(8)).horizontalAdvance(f"+{self.en_cola}") + 6 if self.en_cola else 0
        ancho = (inicio + etiqueta + mas + 14 + self.ancho_boton("deny") + 5 + self.ancho_boton("allow") + 5
                 + BOTON + 5)  # (la flechita)
        return max(ancho, ANCHO_DETALLE) if self.detalle_abierto else ancho

    @staticmethod
    def fuente_detalle():
        """La letra del pedido desplegado: la misma de la isla, un punto más grande que la de los datos."""
        return m.fuente(9)

    def texto_detalle(self) -> tuple[str, str, list[str]]:
        """(la herramienta, el proyecto y el chat, los renglones del pedido completo). Un comando encadenado va
        de a un comando por renglón."""
        pedido = self.pedido or {}
        herramienta = pedido.get("herramienta") or ""
        contexto = " · ".join(d for d in (pedido.get("proyecto"), pedido.get("chat")) if d)
        texto = pedido.get("detalle") or pedido.get("etiqueta") or ""
        lineas = pedidos.renglones(texto) if herramienta in ("Bash", "PowerShell") else [texto]
        # el operador del final nunca queda solo en un renglón: va pegado (espacio duro) a lo anterior
        lineas = [re.sub(r" (&&|\|\||\|)$", "\u00a0\\1", linea) for linea in lineas]
        return herramienta, contexto, lineas or [texto]

    def maquetar_detalle(self, ancho: float) -> tuple[list, float]:
        """Arma los renglones del pedido para un ancho: sin cortar palabras (salvo que una sola no entre), lo que
        no entra sigue abajo con sangría, y en cada comando el programa resaltado y los argumentos más tenues.
        Se guarda: se pinta 60 veces por segundo y no cambia."""
        herramienta, _, lineas = self.texto_detalle()
        claro = self.colores()["claro"]  # (en la muesca el fondo es negro aunque el tema sea claro)
        clave = (tuple(lineas), herramienta, round(ancho), claro)
        if clave == self.detalle_maquetado[0]:
            return self.detalle_maquetado[1], self.detalle_maquetado[2]
        letra = self.fuente_detalle()
        fm = QFontMetricsF(letra)
        texto = QColor(22, 22, 30) if claro else QColor(246, 246, 250)
        util = max(40.0, ancho - 2 * RELLENO)
        sangria = fm.horizontalAdvance("    ")
        opciones = QTextOption()
        opciones.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        armados, y = [], 0.0
        for linea in lineas:
            # Que corte solo en los espacios: después de un guion o una barra va una "unión" invisible (U+2060),
            # así "--maxfail=1" o "build/dist" no se parten (salvo que una palabra sola no entre).
            linea = re.sub(r"([-/])(?=\S)", "\\1\u2060", linea)
            capa = QTextLayout(linea, letra)
            capa.setTextOption(opciones)
            if herramienta in ("Bash", "PowerShell"):
                capa.setFormats(self.formatos_comando(linea, texto))
            capa.beginLayout()
            primera = True
            while True:
                renglon = capa.createLine()
                if not renglon.isValid():
                    break
                x = 0.0 if primera else sangria
                renglon.setLineWidth(util - x)
                renglon.setPosition(QPointF(x, y))
                y += fm.lineSpacing() + 3
                primera = False
            capa.endLayout()
            armados.append(capa)
            y += 5  # un respiro entre comando y comando
        alto = max(0.0, y - 5)
        self.detalle_maquetado = (clave, armados, alto)
        return armados, alto

    @staticmethod
    def formatos_comando(linea: str, texto: QColor) -> list:
        """El programa (y su subcomando) bien visible, los argumentos un poco más tenues y el operador del final
        (&&, |, ;) apagado."""
        def formato(color: QColor, negrita: bool = False):
            f = QTextCharFormat()
            f.setForeground(color)
            if negrita:
                f.setFontWeight(QFont.Weight.DemiBold)
            return f

        def rango(inicio: int, largo: int, f) -> QTextLayout.FormatRange:
            r = QTextLayout.FormatRange()
            r.start, r.length, r.format = inicio, largo, f
            return r

        rangos = [rango(0, len(linea), formato(con_alfa(texto, 0.72)))]
        programa = re.match(r"\s*((?:\w+=\S+\s+)*)(\S+)(\s+[a-z][\w:-]*)?", linea)
        if programa:
            inicio = programa.start(2)
            fin = programa.end(3) if programa.group(3) else programa.end(2)
            rangos.append(rango(inicio, fin - inicio, formato(texto, negrita=True)))
        operador = re.search(r"\s*(&&|\|\||\||;)$", linea)
        if operador:
            rangos.append(rango(operador.start(1), len(operador.group(1)), formato(con_alfa(texto, 0.40))))
        return rangos

    def alto_detalle(self, ancho: float) -> float:
        """Lo que crece hacia abajo con el pedido desplegado: la cabecera y el recuadro del comando (con tope)."""
        _, alto = self.maquetar_detalle(ancho - 36)
        return 10 + 22 + 10 + min(MAX_DETALLE, alto) + 2 * RELLENO + 14

    @staticmethod
    def ancho_boton(decision: str) -> float:
        texto = t("Permitir") if decision == "allow" else t("Denegar")
        return QFontMetricsF(m.fuente(8, QFont.Weight.DemiBold)).horizontalAdvance(texto) + 24

    def ancho_ojos(self) -> float:
        """Lo que ocupa el display de los ojos en la pastilla, a 2 px por píxel de arte (o el punto)."""
        return 2.0 * ojos.ANCHO if self.isla["ojos"] else 10.0

    def alto_abierta(self) -> float:
        filas = max(1, min(len(self.sesiones), self.max_filas()))
        return (CABECERA + filas * FILA + PIE + (USO if self.isla["uso"] else 0)
                + (14 if len(self.sesiones) > self.max_filas() else 0))

    def max_filas(self) -> int:
        return min(MAX_FILAS, self.isla["filas"])

    def rect_cuerpo(self) -> QRectF:
        w, h = self.r_ancho.x, self.r_alto.x
        if self.arrastrando:  # la lleva el mouse, por el medio
            return QRectF((self.width() - w) / 2, (self.height() - h) / 2 - self.empujada, w, h)
        if self.muesca is not None:  # pegada al borde de la pantalla, sin aire
            return QRectF((self.width() - w) / 2, -self.empujada, w, h)
        separacion = ARRIBA + (PEGADA - ARRIBA) * min(1.0, max(0.0, self.r_raya.x))  # la rayita, contra el borde
        punto = lugar_cuerpo(self.borde, self.k, self.width(), self.height(), w, h, separacion)
        return QRectF(punto.x(), punto.y() - self.empujada, w, h)

    def hacia_el_borde(self, r: QRectF, cuanto: float) -> QRectF:
        """El rectángulo estirado hasta el borde de la pantalla donde está pegada (más `cuanto` a los otros
        lados): el mouse contra el borde también cuenta como encima."""
        if self.arrastrando:
            return r.adjusted(-cuanto, -cuanto, cuanto, cuanto)
        return QRectF(QPointF(0 if self.borde == "izquierda" else r.left() - cuanto,
                              0 if self.borde in ("arriba", "muesca") else r.top() - cuanto),
                      QPointF(self.width() if self.borde == "derecha" else r.right() + cuanto,
                              self.height() if self.borde == "abajo" else r.bottom() + cuanto))

    def canto(self) -> float:
        """Cuánto se mete el desenfoque (un rectángulo) adentro de la forma redondeada: lo justo para que
        sus esquinas no asomen más de un par de píxeles, que quedan debajo del borde y la sombra."""
        r = self.rect_cuerpo()
        return 0.22 * min(r.height() / 2, RADIO, r.width() / 2)

    def rect_desenfoque(self) -> QRectF:
        c = self.canto()
        return self.rect_cuerpo().adjusted(c, c, -c, -c)

    def revisar_encima(self) -> None:
        if not self.isVisible():
            return
        if self.raton_adentro or self.apretado or ventanas.ve_el_mouse_afuera():
            self.cursor = QPointF(self.mapFromGlobal(QCursor.pos()))
        else:
            self.cursor = QPointF(-999, -999)
        ventanas.dejar_pasar_mouse(self, not (self.apretado or self.arrastrando or any(
            zona.contains(self.cursor) for zona in self.zona_del_mouse())))
        if self.raya and not self.encima and not self.arrastrando:
            # La rayita se despliega si el mouse se queda un momento encima (o contra el borde), no al pasar de
            # largo camino a las pestañas del navegador.
            adentro = self.hacia_el_borde(self.rect_cuerpo(), 3).contains(self.cursor)
            if not adentro:
                self.encima_desde = None
            elif self.encima_desde is None:
                self.encima_desde = time.monotonic()
            adentro = adentro and time.monotonic() - self.encima_desde >= ESPERA_DESPLEGAR
        else:
            holgura = 10 if self.abierta else 4
            adentro = (self.arrastrando and not self.volando) or self.hacia_el_borde(self.rect_cuerpo(), holgura).contains(self.cursor)
        if adentro != self.encima:
            self.encima = adentro
            self.encima_desde = None
            if not adentro:  # se fue: queda desplegada un momento antes de volver a ser rayita
                self.desplegada_hasta = max(self.desplegada_hasta, time.monotonic() + SEG_SOLTAR)
            self.r_brillo.ir_a(1.0 if adentro else 0.0)
            if adentro:
                self.timer_cerrar.stop()
                # (pidiendo permiso no se estira: los botones no se le pueden ir de abajo del mouse)
                if not self.apretado:  # (con el botón apretado no se abre sola: al soltarlo se ve)
                    self.esperar_para_abrir()
            else:
                self.timer_abrir.stop()
                self.timer_cerrar.start()
            self.medir()
        # La manito sobre los botones (self.cursor es dónde está el mouse, no el cursor de Qt).
        zona = next((c for c, z in self.zonas_pedido.items() if z.contains(self.cursor)), None) if self.pedido else None
        mano = zona in ("allow", "deny", "flecha") or (zona == "etiqueta" and ventanas.se_puede_ir(self.pedido))
        mano = mano or bool(self.aviso and not self.pedido and self.encima and ventanas.se_puede_ir(self.aviso))
        if mano != self.mano:
            self.mano = mano
            self.setCursor(Qt.CursorShape.PointingHandCursor if mano else Qt.CursorShape.ArrowCursor)

    def showEvent(self, evento) -> None:
        super().showEvent(evento)
        ventanas.seguir_mouse(self, lambda adentro: setattr(self, "raton_adentro", adentro))

    def zona_del_mouse(self) -> list[QRectF]:
        """Donde la ventana recibe el mouse: el cuerpo con la misma holgura que usa revisar_encima."""
        return [self.hacia_el_borde(self.rect_cuerpo(), 10 if self.abierta else 4)]

    def abrir(self, abrir: bool) -> None:
        if abrir == self.abierta:
            return
        self.abierta = abrir
        self.r_contenido.ir_a(1.0 if abrir else 0.0)
        self.medir()

    def mousePressEvent(self, evento) -> None:
        """Al apretar se decide a qué se le apretó (blanco), pero no se hace nada: si el mouse se va lejos es un
        arrastre; si se suelta cerca, el clic. (Un doble clic también pasa por acá: Qt llama a esto con el
        segundo.)"""
        if evento.button() != Qt.MouseButton.LeftButton or self.volando:
            return
        punto = QPointF(evento.position())
        if self.recorte() is not None:  # la ventana pudo cambiar de tamaño después de que salió el evento
            punto = self.mapFromGlobal(QPointF(evento.globalPosition()))
        self.apretado = (punto, QPointF(evento.globalPosition()))
        self.movido, self.suelto_desde = False, None
        # Solo se vigila (en cuadro) si ahora mismo se ve apretado: con el dedo, un lápiz o una ventana de
        # administrador al frente Windows puede no informarlo, y se creería suelto.
        self.con_mouse = evento.deviceType() == QInputDevice.DeviceType.Mouse and self.boton_apretado()
        # Desde los botones del permiso no se arrastra (ni se contesta): es un clic que se arrepintió.
        en_boton = any(zona.contains(punto) for que, zona in self.zonas_pedido.items() if que != "etiqueta")
        # De la muesca se la saca tirando de ella (o de lo que asoma): desde la lista sería muy fácil sin querer.
        self.agarrable = (self.hacia_el_borde(self.rect_cuerpo(), 4).contains(punto)
                          and (not self.tope or punto.y() <= self.rect_cuerpo().top() + self.tope + ASOMA)
                          and not (self.pedido and en_boton))
        self.blanco = self.que_hay_en(punto)
        self.timer_abrir.stop()  # que no se abra sola con el botón apretado
        self.ajustar_ventana()

    def mouseMoveEvent(self, evento) -> None:
        if not self.apretado or not evento.buttons() & Qt.MouseButton.LeftButton:
            return
        cursor = QPointF(evento.globalPosition())
        if not self.arrastrando:
            if (cursor - self.apretado[1]).manhattanLength() < QGuiApplication.styleHints().startDragDistance():
                return
            self.movido = True  # ya no es un clic
            if not self.agarrable:
                return
            self.empezar_arrastre(cursor)
        self.arrastrar(cursor)

    def mouseReleaseEvent(self, evento) -> None:
        if evento.button() != Qt.MouseButton.LeftButton:
            return
        apretado, blanco, movido = self.apretado, self.blanco, self.movido
        self.soltar_boton()
        if self.volando:  # la apretaron justo antes de que saliera sola
            return
        if self.arrastrando:
            self.soltar(QPointF(evento.globalPosition()))
        elif apretado and blanco and not movido:
            self.clic(blanco, apretado[0])

    def soltar_boton(self) -> None:
        """Se olvida lo que se había apretado. Si el mouse sigue encima, vuelve a correr la espera para abrirla
        (se paró al apretar); después de arrastrarla no, que se acaba de acomodar."""
        if self.apretado and not self.arrastrando:
            self.esperar_para_abrir()
        self.apretado, self.blanco, self.movido, self.suelto_desde = None, None, False, None
        self.ajustar_ventana()

    def esperar_para_abrir(self) -> None:
        if (self.encima and not self.abierta and not self.arrastrando and self.isla["abrir"] == "mouse"  # si no, recién al tocarla
                and not (self.pedido or self.hecho or self.aviso)):
            # (desde la rayita, primero se despliega y recién después, si seguís ahí, se estira)
            self.timer_abrir.start(450 if self.raya or self.r_raya.x > 0.05 else 110)

    def que_hay_en(self, punto: QPointF) -> tuple[str, str] | None:
        """(qué, de cuál) hay en ese punto, como se ve en este momento: un botón de un pedido (con la clave del
        pedido), una fila o una × (con el id de la sesión)... None si ahí no hay nada que tocar o todavía no se
        puede. Se pregunta al apretar: la pastilla puede cambiar de ancho, de pedido o de filas antes de soltar,
        y lo que quedó debajo del mouse no es lo que se eligió."""
        if self.pedido or self.hecho:
            if (not self.pedido or self.r_pedido.x < 0.8 or self.r_raya.x > 0.05
                    or time.monotonic() - self.pedido_desde < 0.45):
                return None  # todavía se está alargando, recién cambió de pedido o ya se contestó
            que = next((c for c, zona in self.zonas_pedido.items() if zona.contains(punto)), None)
            return (que, self.pedido["clave"]) if que else None
        if self.aviso:  # el aviso entero es un botón: trae la ventana de esa sesión y se va
            if self.r_aviso.x > 0.8 and self.r_raya.x < 0.05 and self.rect_cuerpo().contains(punto):
                return "aviso", self.aviso["_clave"]
            return None
        if self.r_aviso.x > 0.1:
            return None  # el aviso todavía se ve yéndose (o el segundo clic de un doble clic sobre él)
        if not self.abierta:
            cuerpo = self.rect_cuerpo()
            if self.isla["pestana"]:  # la rayita es finita y se despliega bajo el mouse: vale contra el borde
                cuerpo = self.hacia_el_borde(cuerpo, 3)
            return ("abrir", "") if cuerpo.contains(punto) else None
        if time.monotonic() - self.quitada_en < self.intervalo_doble_clic():
            return None  # el segundo clic de un doble clic sobre la ×
        if self.r_contenido.x < 0.9:
            return None  # todavía se está abriendo: lo de adentro no está pintado (ni donde va a quedar)
        if self.boton_ajustes.contains(punto):
            return "ajustes", ""
        if cruz := next((s for caja, s in self.cruces if caja.contains(punto)), None):
            return "quitar", cruz["id"]
        if self.zona_uso.contains(punto):
            return "uso", ""
        if (punto - self.punto_quitar).manhattanLength() < 8:
            return None  # otro clic donde estaba la × que usaste: la fila que subió no es la que querías abrir
        fila = next((s for caja, s in self.filas if caja.contains(punto)), None)
        return ("sesion", fila["id"]) if fila else None

    def clic(self, blanco: tuple[str, str], punto: QPointF) -> None:
        """Un clic corto (sin arrastrar) sobre lo que había al apretar, si sigue estando."""
        que, cual = blanco
        if que in ("allow", "deny", "flecha", "etiqueta"):
            if not self.pedido or self.pedido["clave"] != cual:
                return  # se contestó en otro lado con el botón apretado: lo que se ve ahora es otro pedido
            if que in ("allow", "deny"):
                self.decidir(que)
            elif que == "flecha":  # despliega (o pliega) el pedido completo
                self.detalle_abierto = not self.detalle_abierto
                self.medir()
                self.repintar()
            elif ventanas.se_puede_ir(self.pedido):  # la etiqueta lleva a esa sesión
                ventanas.ir_al_chat(int(self.pedido.get("ventana") or 0), self.pedido.get("chat_abierto") or "")
            return
        if self.pedido or self.hecho:
            return  # llegó un permiso con el botón apretado: ya no está lo que se quiso tocar
        if que == "aviso":
            if not self.aviso or self.aviso["_clave"] != cual:
                return  # con el botón apretado se fue o llegó otro: no es el que se tocó
            if self.aviso["abrir"] == "wrapped":
                import wrapped
                wrapped.abrir()
            elif ventanas.se_puede_ir(self.aviso):
                ventanas.ir_al_chat(self.aviso["ventana"], self.aviso["chat_abierto"])
            self.aviso = None  # (ya: con el mouse encima, revisar_avisos lo dejaría un rato más)
            self.desplegada_hasta = max(self.desplegada_hasta, time.monotonic() + SEG_SOLTAR)
            self.revisar_avisos()
            return
        if self.aviso:
            return  # apareció un aviso con el botón apretado: lo que se quiso tocar ya no está
        if que == "abrir":
            self.abrir(True)
            return
        if not self.abierta:
            return
        if que == "ajustes":
            self.abrir_ajustes()
        elif que == "uso":
            self.abrir_ajustes("uso")
        else:
            s = next((s for s in self.sesiones if s["id"] == cual), None)
            if s and que == "quitar" and not s["trabajando"] and not s["agentes"]:
                self.quitar(s, punto)
            elif s and que == "sesion" and self.se_puede_saltar(s):  # salta a donde corre
                if ventanas.ir_al_chat(s["ventana"], s.get("chat_abierto") or ""):
                    self.abrir(False)

    def se_puede_saltar(self, s: dict) -> bool:
        return bool(self.isla["saltar"] and ventanas.se_puede_ir(s))

    @staticmethod
    def intervalo_doble_clic() -> float:
        return max(0.2, QGuiApplication.styleHints().mouseDoubleClickInterval() / 1000)

    def quitar(self, s: dict, punto: QPointF) -> None:
        """La × de una sesión en espera: sale de la isla hasta que se vuelva a mover."""
        self.quitadas[s["id"]] = s.get("ultima") or time.time()
        self.sesiones = seguimiento.visibles(self.crudas, self.quitadas)
        self.cruces = []
        self.quitada_en = time.monotonic()
        self.punto_quitar = QPointF(punto)
        self.medir()
        self.repintar()

    @staticmethod
    def abrir_ajustes(seccion: str = "") -> None:
        if os.name == "nt":  # el clic es nuestro: dejamos que la ventana de ajustes tome el foco
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
        m.lanzar_desacoplado([str(m.DIR / "ajustes.py"), *([f"--seccion={seccion}"] if seccion else [])])

    # --- dibujo -------------------------------------------------------------------

    def forma(self) -> QPainterPath:
        """El cuerpo: un rectángulo redondeado cuyos bordes se abomban con la velocidad, como un líquido."""
        r = self.rect_cuerpo()
        if self.tope:
            return self.forma_muesca(r)
        x, y, w, h = r.x(), r.y(), r.width(), r.height()
        rad = min(h / 2, RADIO, w / 2)
        abajo = max(-7.0, min(7.0, self.r_alto.v * 0.010))     # crece hacia abajo: la panza se adelanta
        if not self.isla["rebote"]:
            abajo = 0.0
        # Los costados solo se abomban si tienen un tramo recto: en la pastilla chica harían un pico.
        lados = (max(-5.0, min(5.0, self.r_ancho.v * 0.006)) * min(1.0, max(0.0, (h - 2 * rad) / 40))
                 * min(1.0, w / 60))  # (la rayita parada es finita: no se abomba)
        tercio_h, tercio_w = (h - 2 * rad) / 3, (w - 2 * rad) / 3
        c = rad * K
        p = QPainterPath(QPointF(x + rad, y))
        p.lineTo(x + w - rad, y)
        p.cubicTo(x + w - rad + c, y, x + w, y + rad - c, x + w, y + rad)
        p.cubicTo(x + w + lados, y + rad + tercio_h, x + w + lados, y + h - rad - tercio_h, x + w, y + h - rad)
        p.cubicTo(x + w, y + h - rad + c, x + w - rad + c, y + h, x + w - rad, y + h)
        p.cubicTo(x + w - rad - tercio_w, y + h + abajo, x + rad + tercio_w, y + h + abajo, x + rad, y + h)
        p.cubicTo(x + rad - c, y + h, x, y + h - rad + c, x, y + h - rad)
        p.cubicTo(x - lados, y + h - rad - tercio_h, x - lados, y + rad + tercio_h, x, y + rad)
        p.cubicTo(x, y + rad - c, x + rad - c, y, x + rad, y)
        p.closeSubpath()
        return p

    def forma_muesca(self, r: QRectF) -> QPainterPath:
        """Metida en la muesca. Saliendo o escondiéndose, la muesca y la gota son un solo líquido."""
        k, oreja = self.r_brote.x, 1.0
        if k > 0.004:
            gota = self.rect_brote()
            tapada = r.top() - RADIO - gota.top()  # cuánto pasaron sus esquinas de arriba el borde de la pantalla
            if tapada < 0:
                n, radio = self.muesca_en_ventana(), min(RADIO, gota.height() / 2, gota.width() / 2)
                if gota.top() < n.top() - 3 and gota.left() < n.left():  # ya la tapa entera
                    camino = QPainterPath()
                    camino.addRoundedRect(gota, radio, radio)
                    return camino
                return unir(n, RADIO_MUESCA, gota, radio, min(1.0, -tapada / 26))
            r, oreja = QRectF(gota.x(), r.y(), gota.width(), r.height()), min(1.0, tapada / RADIO)
        if k < 0:  # recién abierta se pasa un poquito de ancho
            pasa = (r.width() - GOTA[0]) * -k / 2
            r = r.adjusted(-pasa, 0, pasa, 0)
        abajo = (max(-7.0, min(7.0, self.r_alto.v * 0.010))
                 if self.isla["rebote"] and not self.r_brote.moviendose else 0.0)
        return contorno_muesca(r, self.muesca.width(), self.tope, abajo, oreja)

    def colores(self) -> dict:
        negra = {**colores_isla({**self.config, "tema": "oscuro"}), "fondo": QColor(0, 0, 0)}
        if self.tope and self.gota is None:  # negra como la muesca, también con el tema claro
            return negra
        # Con el desenfoque de atrás alcanza con un tinte; sin él, el vidrio tiene que tapar casi todo para que
        # el texto de atrás no se mezcle con el de adentro.
        col = colores_isla(self.config, self.alfa_vidrio() if self.vidrio else None)
        k = min(1.0, max(0.0, self.r_iman.x))
        if k > 0.01:  # acercándose a la muesca (o alejándose), de un color al otro
            col = {clave: mezcla(col[clave], negra[clave], k) if isinstance(col[clave], QColor)
                   else (negra if k > 0.5 else col)[clave] for clave in col}
        return col

    def alfa_vidrio(self) -> int:
        """Cuánto tapa el vidrio. Mientras la pastilla cambia de tamaño, tapa más: Windows redibuja el desenfoque
        de atrás con atraso al redimensionarlo (y a veces se saltea un par de cuadros), y el fondo titilaba entre
        nítido y borroso. Sube rápido apenas empieza a moverse (y más si va rápido) y vuelve suave al quedarse
        quieta, así el cambio no se nota."""
        alfa = 255 * self.isla["opacidad"] / 100
        if self.vidrio:
            rapidez = min(1.0, max(abs(self.r_ancho.v), abs(self.r_alto.v)) / 220.0)  # píxeles por segundo
            alfa += (238 - alfa) * max(rapidez, min(1.0, self.r_tapar.x))
        return round(alfa)

    def paintEvent(self, evento) -> None:
        self.fase = time.monotonic() - self.arranque
        ventanas.recibir_mouse_en(self, self.zona_del_mouse())
        p = QPainter(self)
        p.translate(-self.desfase())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        col = self.colores()
        forma = self.forma()
        cuerpo, tope = self.rect_cuerpo(), self.tope
        iman = min(1.0, max(0.0, self.r_iman.x)) if not tope else 0.0
        # Con la pantalla al 125 % o 150 % la foto guardada caería a medio píxel: ahí se pinta siempre.
        if self.gota is not None:
            self.pintar_gota(p, col)
        elif tope:
            self.pintar_destello(p, forma, cuerpo, col)
            if self.r_brote.x > 0.01:  # la gota, con su luz en el borde
                brota, abajo = min(1.0, self.r_brote.x), cuerpo.bottom()
                p.save()
                p.setClipRect(QRectF(-20, tope - self.empujada - 2, self.width() + 40, self.height()))
                self.halo(p, forma, self.tono or col["acento"], QPointF(cuerpo.center().x(), abajo - 14), 90,
                          brota * min(1.0, max(0.0, (cuerpo.height() - tope) / 14)))
                p.restore()
            p.fillPath(forma, col["fondo"])
        elif self.ultima_cerca is not None and (iman > 0.01 or self.r_union.x > 0.01):
            self.pintar_iman(p, forma, cuerpo, col, iman)
        elif (self.r_ancho.moviendose or self.r_alto.moviendose or self.r_tapar.moviendose
                or not self.devicePixelRatioF().is_integer()):
            self.pintar_vidrio(p, forma, cuerpo, col, bool(self.vidrio))
        else:  # quieto, el vidrio es siempre el mismo: se pinta una vez y se guarda
            p.drawPixmap(*self.vidrio_quieto(forma, cuerpo, col))
        # (los brillos son del vidrio: de negro no lleva; y en la muesca, aparece a medida que entra la gota)
        trabaja = self.trabajando or bool(self.pedido)
        if self.gota is None:
            p.setOpacity(1.0 - iman)
            self.pintar_luces(p, forma, cuerpo, col, trabaja)
        else:
            p.setOpacity(min(1.0, max(0.0, self.r_iman.x)) * (1 - min(1.0, max(0.0, self.r_gota.x))) ** 2)
            abajo, hueco = QRectF(cuerpo.x(), cuerpo.y(), cuerpo.width(), self.rect_gota().bottom() - cuerpo.y()), QPainterPath()
            hueco.addRect(abajo)
            self.pintar_luces(p, hueco, abajo, col, trabaja)
        p.setOpacity(1.0)
        if self.r_raya.x > 0.01 and not tope:
            self.pintar_raya(p, forma, col)
        p.save()
        p.setClipPath(forma)
        # Lo de la pastilla chica se va rápido; lo de adentro aparece recién cuando el cuerpo ya casi creció,
        # así nunca se ven las dos cosas encimadas.
        k = self.r_contenido.x
        minimo = ASOMA if tope else ALTO_CHICA  # (fijo: al terminar Claude, los ojos suben sin apagarse de golpe)
        base = ALTO_PEDIDO if self.r_pedido.x > 0.01 else ALTO_AVISO if self.r_aviso.x > 0.01 else minimo
        alto = self.r_alto.x - tope
        crecio = max(0.0, (alto - base) / max(1.0, self.alto_abierta() - base))
        # (en la muesca cuelga un poco más antes de acomodarse: eso no es estirarse)
        chica = max(0.0, 1 - k * 2.5) * max(0.0, 1 - max(0.0, crecio - (0.17 if tope else 0.0)) * 3)
        adentro = min(max(0.0, (k - 0.5) / 0.5), max(0.0, min(1.0, (crecio - 0.55) / 0.4)))
        # Lo del permiso entra cuando la pastilla ya casi se alargó; lo de siempre se va antes.
        pedido = max(0.0, (self.r_pedido.x - 0.4) / 0.6)
        chica *= max(0.0, 1 - max(self.r_pedido.x, self.r_aviso.x) * 2.5)
        chica *= max(0.0, 1 - self.r_raya.x * 2.5)  # haciéndose rayita, lo de adentro se va primero
        pedido *= max(0.0, 1 - self.r_raya.x * 2.5)
        # El aviso, igual: entra cuando la isla ya casi creció (y se va antes de que se achique).
        aviso = max(0.0, (self.r_aviso.x - 0.4) / 0.6) * max(0.0, min(1.0, (alto - minimo) / (ALTO_AVISO - minimo)))
        aviso *= max(0.0, 1 - max(self.r_pedido.x, self.r_raya.x) * 2.5)  # (un permiso que llega lo tapa)
        nombre = 0.0 if tope else min(1.0, max(0.0, self.r_nombre.x))  # recién sacada, el nombre todavía se va
        brota = min(1.0, max(0.0, self.r_brote.x)) if tope and self.gota is None else 0.0
        corre = 0.0
        if brota > 0.01:  # los ojos (o el ícono) van aparte; lo demás aparece cuando ya se abrió
            escrito = max(0.0, 1 - brota * 2.2)
            lleva = min(1.0, max(0.0, self.r_lleva.x))
            pedido, aviso, chica = pedido * escrito, aviso * escrito * lleva, chica * (1 - lleva)
            ojos_en, icono_en, en_gota = self.viaje(self.contenido())
            corre = (en_gota.x() - (icono_en if self.r_lleva.x > 0.5 else ojos_en).x()) * brota  # (lo escrito va con ellos)
            p.translate(corre, 0)
        if self.gota is not None:  # lo de la muesca aparece cuando la pastilla ya casi entró
            chica *= max(0.0, 1 - self.r_gota.x * 2.2)
        if chica > 0.01:
            if tope:
                p.setOpacity(chica)
                viaja = (self.centro_ojos(self.rect_gota(), 1 - self.r_gota.x).y() if self.gota is not None
                         else cuerpo.bottom() - ASOMA / 2 if brota > 0.01 else None)
                self.pintar_asomada(p, cuerpo, col, viaja)
            else:
                p.setOpacity(chica * max(0.0, 1 - nombre * 1.6))
                self.pintar_chica(p, cuerpo, col, con_ojos=False)
                p.setOpacity(chica)
                self.pintar_ojos(p, self.centro_ojos(cuerpo), col)
                if nombre > 0.01:
                    p.setOpacity(chica * nombre)
                    self.pintar_nombre(p, cuerpo, cuerpo.center().y(), col)
        contenido = self.contenido()
        if pedido > 0.01 and self.mostrado:
            p.setOpacity(pedido)
            self.pintar_pedido(p, contenido, col)
            if brota > 0.01:  # corridos, todavía no están donde se los va a tocar: que nadie permita sin querer
                self.zonas_pedido = {}
            if self.mostrado[0] == "hecho":  # completado: un borde verde (permitido) o rojo (denegado)
                p.restore()
                p.save()
                k = min(1.0, (time.monotonic() - self.hecho_desde) / SEG_BORDE)
                self.pintar_borde(p, forma, VERDE if self.mostrado[1][1] == "allow" else ROJO,
                                  pedido * k * k * (3 - 2 * k))
                p.setClipPath(forma)
                p.translate(corre, 0)
        if aviso > 0.01 and self.aviso_visto:
            p.setOpacity(aviso)
            self.pintar_aviso(p, contenido, col, aviso)
        if adentro > 0.01:
            p.setOpacity(adentro)
            self.pintar_abierta(p, contenido, col)
        if brota > 0.01:
            p.translate(-corre, 0)
            self.pintar_llevado(p, contenido, col)
        p.restore()
        p.end()
        self.seguir_vidrio()

    def pintar_iman(self, p: QPainter, forma: QPainterPath, r: QRectF, col: dict, k: float) -> None:
        """Arrastrándola cerca de la muesca: se buscan y se unen como dos gotas, y el negro le entra de a poco por la
        unión. Al soltarse, se va por el mismo lugar."""
        n = self.ultima_cerca.translated(-QPointF(self.pos()))
        if k < 1.0:
            p.setOpacity(1.0 - k ** 3)  # (el borde y la sombra también son del vidrio: se van con él)
            self.pintar_vidrio(p, forma, r, col, bool(self.vidrio))
            p.setOpacity(1.0)
        if self.r_union.x > 0.01:
            camino = unir(n, RADIO_MUESCA, r, min(r.height() / 2, RADIO), self.r_union.x)
            self.pintar_union(p, camino, n, r, col, k, self.r_union.x)
        else:
            p.fillPath(forma, self.tinta(n, r, k))

    def pintar_union(self, p: QPainter, camino: QPainterPath, n: QRectF, r: QRectF, col: dict, k: float,
                     fuerza: float) -> None:
        """La muesca (n) y la pastilla (r) en una sola forma (camino), con una luz del color de la mascota en los bordes
        del puente. k: cuánto negro le entró a la pastilla."""
        hueco, fuerza = r.top() - n.bottom(), min(1.0, max(0.0, fuerza))
        if hueco > 0 and fuerza > 0.02:
            estira = min(1.0, hueco / ALCANCE) * fuerza
            medio = QPointF(self.medio(n, r), (n.bottom() + r.top()) / 2)
            p.save()
            p.setClipRect(QRectF(-20, n.bottom() - 12, self.width() + 40, r.center().y() - n.bottom() + 12))
            self.halo(p, camino, col["acento"], medio, 100 - 40 * estira, (0.35 + 0.65 * estira) * fuerza)
            p.restore()
        if k > 0.995:
            p.fillPath(camino, QColor(0, 0, 0))
            return
        # El puente va del negro de la muesca al color que tenga la pastilla donde se unen.
        puente = QLinearGradient(0, n.bottom(), 0, max(n.bottom() + 1, r.top() + 3))
        puente.setColorAt(0.0, QColor(0, 0, 0))
        puente.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillPath(camino, puente)
        p.fillPath(camino, self.tinta(n, r, k))

    @staticmethod
    def medio(n: QRectF, r: QRectF) -> float:
        """Por dónde se unen, a lo ancho."""
        x = (max(n.left(), r.left()) + min(n.right(), r.right())) / 2
        return min(max(x, r.left() + 20), r.right() - 20)

    def tinta(self, n: QRectF, r: QRectF, k: float) -> QRadialGradient:
        """El negro que entra por la unión y se va corriendo hasta las puntas. k: 0, nada; 1, toda negra."""
        x = self.medio(n, r)
        suave = 70.0
        lejos = math.hypot(max(x - r.left(), r.right() - x), r.height()) + suave
        frente = max(1.0, k * lejos)
        negro = QRadialGradient(QPointF(x, r.top()), frente)
        lleno = max(0.0, 1 - suave / frente)
        pico = round(255 * min(1.0, k * 5))
        negro.setColorAt(0.0, QColor(0, 0, 0, pico))
        negro.setColorAt(lleno, QColor(0, 0, 0, pico))
        negro.setColorAt(lleno + (1 - lleno) * 0.5, QColor(0, 0, 0, pico // 2))
        negro.setColorAt(1.0, QColor(0, 0, 0, 0))
        return negro

    @staticmethod
    def halo(p: QPainter, camino: QPainterPath, color: QColor, centro: QPointF, radio: float, fuerza: float) -> None:
        """Una luz pegada al contorno, que se apaga lejos del centro."""
        for ancho, alfa in ((10.0, 0.22), (2.4, 0.82)):
            luz = QRadialGradient(centro, radio)
            luz.setColorAt(0.0, con_alfa(color, alfa * fuerza))
            luz.setColorAt(0.45, con_alfa(color, alfa * fuerza * 0.7))
            luz.setColorAt(1.0, con_alfa(color, 0.0))
            p.strokePath(camino, QPen(QBrush(luz), ancho))

    def pintar_destello(self, p: QPainter, camino: QPainterPath, r: QRectF, col: dict) -> None:
        """Al terminar de unirse, un destello que recorre el borde de la muesca y se apaga."""
        k = min(1.0, max(0.0, self.r_destello.x))
        if k > 0.01:
            self.halo(p, camino, self.tono or col["acento"], QPointF(r.center().x(), r.bottom()), 40 + 130 * (1 - k), k)

    def pintar_gota(self, p: QPainter, col: dict) -> None:
        """Recién soltada en la muesca: la pastilla sube, se funde y termina de volverse negra. Lo que decía se va y los
        ojos viajan hasta su lugar."""
        r, k = self.rect_gota(), min(1.0, max(0.0, self.r_gota.x))
        negra = min(1.0, max(0.0, self.r_iman.x))
        n = self.muesca.translated(-QPointF(self.pos()))
        n.moveCenter(QPointF(self.width() / 2, n.center().y()))
        fuerza, radio = min(1.0, k * 4), min(r.height() / 2, RADIO)  # (ya adentro no se atraen: son una sola)
        camino = unir(n, RADIO_MUESCA, r, radio, fuerza)
        self.pintar_destello(p, camino, r, col)
        if negra < 1.0:
            forma = QPainterPath()
            forma.addRoundedRect(r, radio, radio)
            p.setOpacity(1.0 - negra ** 3)
            self.pintar_vidrio(p, forma, r, col, bool(self.vidrio))
            p.setOpacity(1.0)
            p.fillRect(QRectF(n.x(), n.top(), n.width(), n.height() - RADIO_MUESCA), QColor(0, 0, 0))
        # Adentro, el negro le entra desde el borde de la muesca.
        visible = QRectF(r.x(), max(r.top(), n.bottom()), r.width(), max(1.0, r.bottom() - max(r.top(), n.bottom())))
        self.pintar_union(p, camino, n, visible if r.top() < n.bottom() else r, col, negra, fuerza)
        otra_cosa = bool(self.pedido or self.hecho or self.aviso or self.abierta)
        p.save()
        p.setClipPath(camino)
        if k > 0.55:
            p.setOpacity((k - 0.55) / 0.45)
            self.pintar_chica(p, QRectF(r.x(), r.bottom() - ALTO_CHICA, r.width(), ALTO_CHICA), col, con_ojos=False)
        p.setOpacity(k if otra_cosa or not self.trabajando else 1.0)
        self.pintar_ojos(p, self.centro_ojos(r, 1 - k), col)
        p.restore()

    def pintar_raya(self, p: QPainter, forma: QPainterPath, col: dict) -> None:
        """La pestañita: un tinte parejo, para que se vea sobre cualquier fondo. Si Claude trabaja, late con el
        color de la mascota; pidiendo permiso (si llegara a verse así), en amarillo."""
        k = min(1.0, max(0.0, self.r_raya.x))
        if self.trabajando and self.isla["latido"] and not animacion.reducir_movimiento():
            latido = 0.5 + 0.5 * math.sin(self.fase * 2.4)
            color, alfa = col["acento"], 0.55 + 0.35 * latido
        else:
            color, alfa = col["texto"], 0.42
        p.fillPath(forma, con_alfa(color, alfa * k * k))

    def seguir_vidrio(self, forzar: bool = False) -> None:
        """El desenfoque va debajo de lo que se acaba de dibujar. Mientras cambia de tamaño, nunca más grande que
        el cuadro anterior, este ni el que viene (se calcula siguiendo la misma velocidad): Windows puede mostrar
        la ventana del desenfoque un cuadro antes o después que la pastilla, y así nunca asoma por fuera (adentro,
        el borde sin desenfocar lo tapa el canto del vidrio)."""
        if not self.vidrio or not self.vidrio.activo:
            return
        actual = self.rect_desenfoque()
        if min(actual.width(), actual.height()) < 8:  # la rayita: tan fina que no hay nada que desenfocar
            if self.vidrio.isVisible():
                self.vidrio.hide()
            self.desenfoque_previo = QRectF()
            return
        if not self.vidrio.isVisible():
            self.vidrio.show()
            forzar = True  # (que se vuelva a poner debajo de la barra)
        moviendose = self.r_ancho.moviendose or self.r_alto.moviendose
        previo = self.desenfoque_previo
        self.desenfoque_previo = actual
        if moviendose and not previo.isEmpty():
            siguiente = QRectF(QPointF(2 * actual.left() - previo.left(), 2 * actual.top() - previo.top()),
                               QPointF(2 * actual.right() - previo.right(), 2 * actual.bottom() - previo.bottom()))
            destino = actual.intersected(previo)
            if siguiente.isValid():
                destino = destino.intersected(siguiente)
            if destino.isEmpty():
                destino = actual
        else:
            destino = actual
        self.vidrio.seguir(self, destino, forzar)

    def vidrio_quieto(self, forma: QPainterPath, r: QRectF, col: dict) -> tuple[QPoint, QPixmap]:
        escala = self.devicePixelRatioF()
        clave = (r.x(), r.y(), r.width(), r.height(), col["claro"], bool(self.vidrio), escala, self.alfa_vidrio())
        if clave != self.clave_quieto:
            zona = r.adjusted(-MARGEN, -MARGEN, MARGEN, MARGEN).toAlignedRect()
            foto = QPixmap(round(zona.width() * escala), round(zona.height() * escala))
            foto.setDevicePixelRatio(escala)
            foto.fill(Qt.GlobalColor.transparent)
            q = QPainter(foto)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            q.translate(-zona.x(), -zona.y())
            self.pintar_vidrio(q, forma, r, col, bool(self.vidrio))
            q.end()
            self.clave_quieto, self.foto_quieto = clave, (zona.topLeft(), foto)
        return self.foto_quieto

    def pintar_vidrio(self, p: QPainter, forma: QPainterPath, r: QRectF, col: dict, desenfocado: bool) -> None:
        pintar_vidrio(p, forma, r, col, self.canto() if desenfocado else 0.0)

    def pintar_luces(self, p: QPainter, forma: QPainterPath, r: QRectF, col: dict, trabajando: bool) -> None:
        """Lo que se mueve sobre el vidrio: el latido, el reflejo del mouse y la línea de luz de arriba.
        Lisa no lleva ninguno: si trabaja, se nota en los ojos (o el punto) y en el texto."""
        if col["liso"]:
            return
        p.save()
        p.setClipPath(forma)
        # Si hay algo trabajando, el color de la mascota late desde abajo.
        if (trabajando and self.isla["latido"] and not animacion.reducir_movimiento()
                and r.height() > self.tope + 8):  # (chica en la muesca no hay dónde)
            latido = 0.5 + 0.5 * math.sin(self.fase * 2.4)
            radio = max(r.width() * 0.55, 60)
            if self.tope:  # sin llegar a la altura de la muesca: el brillo dejaría ver dónde termina
                radio = min(radio, max(1.0, r.height() - self.tope + 6))
            luz = QRadialGradient(QPointF(r.center().x(), r.bottom() + 6), radio)
            # Pidiendo permiso, el amarillo de "permiso", más suave: que se note sin molestar. En la muesca, sobre
            # negro, un poco más fuerte.
            color, fuerza = (AMARILLO, 0.6) if self.pedido else (col["acento"], 1.45 if self.tope else 1.0)
            luz.setColorAt(0.0, con_alfa(color, (0.20 + 0.16 * latido) * fuerza))
            luz.setColorAt(1.0, con_alfa(color, 0.0))
            p.fillRect(r.adjusted(-10, -10, 10, 10), luz)
        if self.tope:  # el reflejo y la línea de arriba son de vidrio: la muesca es negra y lisa
            p.restore()
            return
        # El reflejo que sigue al mouse.
        b = self.r_brillo.x
        if b > 0.01:
            cx = min(r.right() - 12, max(r.left() + 12, self.cursor.x()))
            reflejo = QRadialGradient(QPointF(cx, r.top() + min(r.height(), 60) * 0.35), 110)
            reflejo.setColorAt(0.0, QColor(255, 255, 255, round(48 * b)))
            reflejo.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(r.adjusted(-10, -10, 10, 10), reflejo)
        # La línea de luz del borde de arriba, más fuerte donde está el mouse (o al centro).
        centro = self.cursor.x() if b > 0.01 else r.center().x()
        linea = QLinearGradient(r.left(), 0, r.right(), 0)
        k = min(0.98, max(0.02, (centro - r.left()) / max(1.0, r.width())))
        linea.setColorAt(0.0, QColor(255, 255, 255, 0))
        linea.setColorAt(max(0.0, k - 0.35), QColor(255, 255, 255, 30))
        linea.setColorAt(k, QColor(255, 255, 255, 140 + round(60 * b)))
        linea.setColorAt(min(1.0, k + 0.35), QColor(255, 255, 255, 30))
        linea.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(QPen(linea, 1.2))
        p.drawLine(QPointF(r.left() + 10, r.top() + 0.8), QPointF(r.right() - 10, r.top() + 0.8))
        p.restore()

    def punto_estado(self, p: QPainter, centro: QPointF, s: dict | None, col: dict, radio: float = 4.0) -> None:
        if s is None:
            color, latido = QColor(150, 150, 160), 0.0
        elif s["trabajando"]:
            color, latido = col["acento"], 0.5 + 0.5 * math.sin(self.fase * 4.0)
        else:
            color, latido = QColor(96, 200, 140), 0.0
        if latido:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(con_alfa(color, 0.28 * (1 - latido)))
            p.drawEllipse(centro, radio + 4 * latido, radio + 4 * latido)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawEllipse(centro, radio, radio)

    @staticmethod
    def pintar_luna(p: QPainter, centro: QPointF, color: QColor, tam: float = 6.0) -> None:
        pintar_luna(p, centro, color, tam)

    def centro_ojos(self, r: QRectF, metida: float = 0.0) -> QPointF:
        """Dónde van los ojos en la pastilla. metida: 1, donde asoman debajo de la muesca; en el medio, viajando."""
        return QPointF(r.left() + 12 + 2 * metida + self.ancho_ojos() / 2,
                       r.bottom() - ALTO_CHICA / 2 + (ALTO_CHICA - ASOMA) / 2 * metida if metida
                       else r.top() + ALTO_CHICA / 2)

    def pintar_ojos(self, p: QPainter, centro: QPointF, col: dict) -> None:
        """Los ojos de la mascota (o el punto), estirados si tiran de la isla."""
        if not self.isla["ojos"]:
            trabajando = next((s for s in self.sesiones if s["trabajando"]), None)
            self.punto_estado(p, centro, trabajando or (self.sesiones[0] if self.sesiones else None), col)
            return
        tiron = max(-0.8, min(1.2, self.r_tiron.x))
        self.mirada.asombro = max(0.0, min(1.0, tiron * 1.4))
        p.save()
        if abs(tiron) > 0.01:
            p.translate(centro)
            p.scale(1 - 0.10 * tiron, 1 + 0.20 * tiron)
            p.translate(-centro)
        ojos.pintar(p, centro, 2, self.config["aspecto"], self.mirada)
        p.restore()

    def pintar_chica(self, p: QPainter, r: QRectF, col: dict, con_ojos: bool = True) -> None:
        principal, resto = self.texto_chica()
        cy = r.top() + ALTO_CHICA / 2
        ancho_ojos = self.ancho_ojos()
        if con_ojos:
            self.pintar_ojos(p, self.centro_ojos(r), col)
        x = r.left() + 12 + ancho_ojos + 8
        p.setFont(m.fuente(9, QFont.Weight.DemiBold))
        p.setPen(col["texto"])
        fm = QFontMetricsF(p.font())
        p.drawText(QRectF(x, r.top(), fm.horizontalAdvance(principal) + 2, ALTO_CHICA),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, principal)
        if principal:
            x += fm.horizontalAdvance(principal) + 10
        if resto:
            p.setFont(m.fuente(9))
            p.setPen(col["tenue"])
            lugar = max(0.0, r.right() - x - 14 - (18 if m.silenciada(self.config) else 0))
            p.drawText(QRectF(x, r.top(), lugar + 2, ALTO_CHICA), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                       QFontMetricsF(p.font()).elidedText(resto, Qt.TextElideMode.ElideRight, lugar + 2))
        if m.silenciada(self.config):
            self.pintar_luna(p, QPointF(r.right() - 17, cy), col["tenue"], 5.0)

    def elegir_asomada(self, ahora: float) -> None:
        """De qué sesión es el nombre que asoma: la que trabaja o, si son varias, una por vez; la que recién empieza
        pasa adelante. Si ya no trabaja ninguna queda la última, que se va con los ojos."""
        nombres = {s["id"]: s["titulo"] or s["proyecto"] for s in self.sesiones if s["trabajando"]}
        nuevas = [i for i in nombres if i not in self.asomadas_vistas]
        self.asomadas_vistas = set(nombres)
        if not nombres:
            return
        actual = self.asomada[0]
        orden = sorted(nombres)  # (la lista se reordena sola: con el id, la vuelta pasa por todas)
        if nuevas:
            siguiente = nuevas[0]
        elif actual not in nombres or ahora - self.asomada_desde >= SEG_ROTAR:
            siguiente = next((i for i in orden if i > actual), orden[0])
        else:
            siguiente = actual
        if siguiente != actual:
            self.asomada_antes, self.asomada_desde = self.asomada[1], ahora
        elif ahora - self.asomada_desde >= SEG_ROTAR:
            self.asomada_antes, self.asomada_desde = nombres[actual], ahora
        self.asomada = (siguiente, nombres[siguiente])

    def pintar_asomada(self, p: QPainter, r: QRectF, col: dict, viaja: float | None = None) -> None:
        """Debajo de la muesca, los ojos y la sesión que trabaja: bajan de atrás de ella cuando Claude empieza y
        vuelven a subir al terminar. Un nombre reemplaza al otro subiendo. viaja: todavía se
        está fundiendo; a qué altura van los ojos, que los pinta pintar_gota."""
        if r.height() <= self.tope + 1:
            self.asomando = False
            return
        self.asomando = self.asomando or self.trabajando
        if not self.asomando:  # (si no, al estirarse con Claude quieto se verían pasar)
            return
        cy = min(r.bottom(), self.tope + ASOMA) - ASOMA / 2 if viaja is None else viaja
        self.elegir_asomada(time.monotonic())
        if viaja is None:
            self.pintar_ojos(p, QPointF(r.left() + 14 + self.ancho_ojos() / 2, cy), col)
        if self.gota is None and self.r_brote.x > 0:
            p.setOpacity(p.opacity() * max(0.0, 1 - self.r_brote.x * 2.2))
        self.pintar_nombre(p, r, cy, col)

    def pintar_nombre(self, p: QPainter, r: QRectF, cy: float, col: dict) -> None:
        """La sesión que trabaja, a la derecha."""
        ahora, x = time.monotonic(), r.left() + 14 + self.ancho_ojos() + 8
        lugar = max(0.0, r.right() - 14 - x)
        pasa = min(1.0, (ahora - self.asomada_desde) / SEG_PASAR)
        if animacion.reducir_movimiento() or self.asomada_antes == self.asomada[1]:
            pasa = 1.0
        pasa = pasa * pasa * (3 - 2 * pasa)
        opacidad = p.opacity()
        p.save()
        p.setClipRect(QRectF(x, cy - ASOMA / 2, lugar + 2, ASOMA), Qt.ClipOperation.IntersectClip)
        p.setFont(m.fuente(9, QFont.Weight.DemiBold))
        p.setPen(col["texto"])
        fm = QFontMetricsF(p.font())
        for nombre, corrido, alfa in ((self.asomada_antes, -10 * pasa, 1 - pasa),
                                      (self.asomada[1], 10 * (1 - pasa), pasa)):
            if nombre and alfa > 0.01:
                p.setOpacity(opacidad * alfa)
                p.drawText(QRectF(x, cy - ASOMA / 2 + corrido, lugar, ASOMA),
                           Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                           fm.elidedText(nombre, Qt.TextElideMode.ElideRight, lugar))
        p.restore()

    @staticmethod
    def pintar_borde(p: QPainter, forma: QPainterPath, color: QColor, fuerza: float) -> None:
        """El borde de color de "completado": un tinte apenas adentro, el filo y un halo suave afuera."""
        p.setOpacity(1.0)
        p.save()
        p.setClipPath(forma)
        p.fillPath(forma, con_alfa(color, 0.10 * fuerza))
        p.restore()
        for ancho, alfa in ((7.0, 0.10), (4.0, 0.18)):
            p.strokePath(forma, QPen(con_alfa(color, alfa * fuerza), ancho))
        p.strokePath(forma, QPen(con_alfa(color, 0.95 * fuerza), 1.6))

    def pintar_pedido(self, p: QPainter, r: QRectF, col: dict) -> None:
        """Pidiendo permiso: los ojos, el permiso en una o dos palabras y, a la derecha, Denegar y Permitir.
        Al lado, una flechita que despliega el pedido completo. Abajo de todo, una línea finita que se acorta con
        el tiempo que queda para contestar."""
        cy = r.top() + ALTO_PEDIDO / 2
        fila = QRectF(r.left(), r.top(), r.width(), ALTO_PEDIDO)
        ancho_ojos = self.ancho_ojos()
        if self.r_brote.x > 0.01 and self.tope:
            pass  # vienen en la gota: ver pintar_llevado
        elif self.isla["ojos"]:
            ojos.pintar(p, QPointF(r.left() + 12 + ancho_ojos / 2, cy), 2, self.config["aspecto"], self.mirada)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(AMARILLO)
            p.drawEllipse(QPointF(r.left() + 12 + ancho_ojos / 2, cy), 4, 4)
        x = r.left() + 12 + ancho_ojos + 9
        fuerte = m.fuente(9, QFont.Weight.DemiBold)
        tipo, valor = self.mostrado  # (lo último, así se va suave aunque ya no esté)
        if tipo == "hecho":
            p.setFont(fuerte)
            p.setPen(col["texto"])
            p.drawText(QRectF(x, r.top(), r.right() - x, ALTO_PEDIDO), Qt.AlignmentFlag.AlignVCenter, valor[0])
            self.zonas_pedido = {}
            return
        pedido = valor
        # Los botones, de derecha a izquierda: Permitir (el que resalta) y Denegar (apenas un vidrio).
        derecha = r.right() - 5
        zonas: dict[str, QRectF] = {"flecha": QRectF(derecha - BOTON, cy - BOTON / 2, BOTON, BOTON)}
        derecha -= BOTON + 5
        for decision in ("allow", "deny"):
            ancho = self.ancho_boton(decision)
            zonas[decision] = QRectF(derecha - ancho, cy - BOTON / 2, ancho, BOTON)
            derecha -= ancho + 5
        abierto = self.detalle_abierto and self.pedido is pedido
        zona = zonas["flecha"]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(col["texto"], 0.20 if zona.contains(self.cursor) or abierto else 0.11))
        p.drawEllipse(zona)
        self.pintar_flecha(p, zona.center(), col["texto"], arriba=abierto)
        p.setFont(m.fuente(8, QFont.Weight.DemiBold))
        for decision in ("allow", "deny"):
            zona = zonas[decision]
            encima = zona.contains(self.cursor)
            p.setPen(Qt.PenStyle.NoPen)
            if decision == "allow":
                p.setBrush(con_alfa(col["texto"], 1.0 if encima else 0.88))
                tinta = QColor(20, 21, 28) if not col["claro"] else QColor(250, 250, 252)
            else:
                p.setBrush(con_alfa(col["texto"], 0.20 if encima else 0.11))
                tinta = col["texto"]
            p.drawRoundedRect(zona, BOTON / 2, BOTON / 2)
            p.setPen(tinta)
            p.drawText(zona, Qt.AlignmentFlag.AlignCenter, t("Permitir") if decision == "allow" else t("Denegar"))
        # La etiqueta (y cuántos más esperan); un clic ahí lleva a esa sesión.
        mas = f"+{self.en_cola}" if self.en_cola else ""
        ancho_mas = QFontMetricsF(m.fuente(8)).horizontalAdvance(mas) + 6 if mas else 0
        lugar = max(0.0, zonas["deny"].left() - 14 - ancho_mas - x)
        p.setFont(fuerte)
        texto = QFontMetricsF(fuerte).elidedText(pedido["etiqueta"], Qt.TextElideMode.ElideRight, lugar)
        ancho_texto = QFontMetricsF(fuerte).horizontalAdvance(texto)
        p.setPen(col["texto"])
        p.drawText(QRectF(x, r.top(), lugar + 2, ALTO_PEDIDO), Qt.AlignmentFlag.AlignVCenter, texto)
        if mas:
            p.setFont(m.fuente(8))
            p.setPen(col["tenue"])
            p.drawText(QRectF(x + ancho_texto + 6, r.top(), ancho_mas, ALTO_PEDIDO), Qt.AlignmentFlag.AlignVCenter, mas)
        # (la etiqueta: con un clic, a esa sesión)
        zonas["etiqueta"] = QRectF(r.left(), r.top(), x + ancho_texto + 4 - r.left(), ALTO_PEDIDO)
        self.zonas_pedido = zonas if self.pedido is pedido else {}
        if abierto and r.height() > ALTO_PEDIDO + 12:
            self.pintar_detalle(p, QRectF(r.left() + 18, fila.bottom(), r.width() - 36, r.bottom() - fila.bottom()), col)
        # El tiempo que queda para contestar (después decide la terminal).
        creado, vence = pedido.get("creado") or 0, pedido.get("vence") or 0
        queda = max(0.0, min(1.0, (vence - time.time()) / max(1.0, vence - creado)))
        if queda > 0:
            largo = (r.width() - 2 * RADIO) * queda
            pluma = QPen(con_alfa(AMARILLO, 0.75), 1.6)
            pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pluma)
            p.drawLine(QPointF(r.center().x() - largo / 2, r.bottom() - 1.6),
                       QPointF(r.center().x() + largo / 2, r.bottom() - 1.6))

    def pintar_detalle(self, p: QPainter, r: QRectF, col: dict) -> None:
        """El pedido completo, desplegado debajo de los botones (se va descubriendo mientras crece): una
        pastillita con la herramienta, el proyecto y el chat, y el comando en un recuadro como de terminal."""
        herramienta, contexto, _ = self.texto_detalle()
        ancho = max(40.0, self.r_ancho.objetivo - 36)  # el ancho final: que no se re-acomode en cada rebote
        y = r.top() + 10
        x = r.left()
        if herramienta:
            p.setFont(m.fuente(8, QFont.Weight.DemiBold))
            insignia = QRectF(x, y, QFontMetricsF(p.font()).horizontalAdvance(herramienta) + 20, 22)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(con_alfa(col["texto"], 0.12))
            p.drawRoundedRect(insignia, 11, 11)
            p.setPen(col["texto"])
            p.drawText(insignia, Qt.AlignmentFlag.AlignCenter, herramienta)
            x = insignia.right() + 10
        if contexto:
            p.setFont(m.fuente(9))
            p.setPen(col["tenue"])
            lugar = r.left() + ancho - x
            p.drawText(QRectF(x, y, lugar, 22), Qt.AlignmentFlag.AlignVCenter,
                       QFontMetricsF(p.font()).elidedText(contexto, Qt.TextElideMode.ElideRight, lugar))
        armados, alto = self.maquetar_detalle(ancho)
        recuadro = QRectF(r.left(), y + 22 + 10, ancho, min(MAX_DETALLE, alto) + 2 * RELLENO)
        p.setPen(QPen(con_alfa(col["texto"], 0.07), 1))
        p.setBrush(QColor(0, 0, 0, 16) if col["claro"] else QColor(0, 0, 0, 72))
        p.drawRoundedRect(recuadro, 10, 10)
        p.save()
        p.setClipRect(recuadro.adjusted(1, RELLENO - 2, -1, -RELLENO + 2))
        p.setPen(col["texto"])
        origen = QPointF(recuadro.left() + RELLENO, recuadro.top() + RELLENO)
        for capa in armados:
            capa.draw(p, origen)
        p.restore()

    @staticmethod
    def pintar_flecha(p: QPainter, centro: QPointF, color: QColor, arriba: bool) -> None:
        pluma = QPen(color, 1.6)
        pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
        pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pluma)
        p.setBrush(Qt.BrushStyle.NoBrush)
        d = -1.0 if arriba else 1.0
        flecha = QPainterPath(centro + QPointF(-4.0, -2.0 * d))
        flecha.lineTo(centro + QPointF(0.0, 2.2 * d))
        flecha.lineTo(centro + QPointF(4.0, -2.0 * d))
        p.drawPath(flecha)

    def pintar_abierta(self, p: QPainter, r: QRectF, col: dict) -> None:
        izq, der = r.left() + 18, r.right() - 18
        # Cabecera: los ojos, el título y el resumen; a la derecha, el botón de ajustes.
        izq_texto = izq
        if self.isla["ojos"]:
            ancho_ojos = self.ancho_ojos() * 1.5
            ojos.pintar(p, QPointF(izq + ancho_ojos / 2, r.top() + 28), 3, self.config["aspecto"], self.mirada)
            izq_texto = izq + ancho_ojos + 12
        p.setFont(m.fuente(10, QFont.Weight.DemiBold))
        p.setPen(col["texto"])
        p.drawText(QRectF(izq_texto, r.top() + 10, 260, 20), Qt.AlignmentFlag.AlignVCenter, t("Sesiones"))
        self.boton_ajustes = QRectF(der - 30, r.top() + 13, 30, 30)
        encima = self.boton_ajustes.contains(self.cursor)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(col["texto"], 0.20 if encima else 0.10))
        p.drawEllipse(self.boton_ajustes)
        self.pintar_engranaje(p, self.boton_ajustes.center(), col["texto"] if encima else col["tenue"])
        der_cabecera = self.boton_ajustes.left() - 10
        total = sum(s["tokens"] for s in self.sesiones)
        agentes = sum(s["agentes"] for s in self.sesiones)
        partes = [t("1 sesión") if len(self.sesiones) == 1 else t("{n} sesiones", n=len(self.sesiones)),
                  t("{tokens} tokens", tokens=seguimiento.formato_tokens(total))]
        if agentes:
            partes.append(t("1 agente") if agentes == 1 else t("{n} agentes", n=agentes))
        p.setFont(m.fuente(8))
        p.setPen(col["tenue"])
        p.drawText(QRectF(izq_texto, r.top() + 30, 260, 16), Qt.AlignmentFlag.AlignVCenter, " · ".join(partes))

        # No molestar se prende desde los ajustes o el ícono; acá solo se avisa que está puesto.
        if m.silenciada(self.config):
            self.pintar_luna(p, QPointF(der_cabecera - 6, r.top() + 28), col["tenue"], 5.5)

        y = r.top() + CABECERA
        self.filas = []
        self.cruces = []
        ahora = time.monotonic()
        # La × entra y sale con un fundido (~150 ms), no de golpe: cuánto avanza depende del tiempo del cuadro.
        paso = 1.0 - math.exp(-min(0.1, ahora - self.cruz_reloj) * 16)
        self.cruz_reloj = ahora
        suave, self.cruz_suave = self.cruz_suave, {}
        self.zona_uso = QRectF()
        if self.isla["uso"]:
            self.pintar_uso(p, QRectF(izq, r.top() + self.alto_abierta() - PIE - USO + 4, der - izq, USO), col)
        if not self.sesiones:
            p.setFont(m.fuente(9))
            p.setPen(col["tenue"])
            p.drawText(QRectF(izq, y, der - izq, FILA - 8), Qt.AlignmentFlag.AlignCenter,
                       t("Quitaste las sesiones en espera: vuelven solas si se mueven") if self.crudas
                       else t("No hay sesiones en la última media hora"))
            return
        for i, s in enumerate(self.sesiones[:self.max_filas()]):
            fila = QRectF(izq, y, der - izq, FILA)
            self.filas.append((fila, s))
            if self.se_puede_saltar(s) and fila.contains(self.cursor):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(con_alfa(col["texto"], 0.07))
                p.drawRoundedRect(fila.adjusted(-8, 3, 8, -3), 12, 12)
            cruz = self.pintar_cruz(p, fila, s, col, suave.get(s["id"], (0.0, 0.0)), paso)
            self.pintar_fila(p, fila, s, col, primera=i == 0, cruz=cruz)
            y += FILA
        if len(self.sesiones) > self.max_filas():
            p.setFont(m.fuente(8))
            p.setPen(col["tenue"])
            p.drawText(QRectF(izq, y - 4, der - izq, 16), Qt.AlignmentFlag.AlignCenter,
                       t("y {n} más", n=len(self.sesiones) - self.max_filas()))

    def pintar_cruz(self, p: QPainter, fila: QRectF, s: dict, col: dict, antes: tuple[float, float],
                    paso: float) -> float:
        """La × para quitar una sesión en espera, a la derecha de su fila, solo con el mouse encima.

        Aparece y se va con un fundido y crece un poco al entrar; devuelve cuánto se corre (0 a 1) el texto
        de la derecha para dejarle lugar."""
        quiere = (not s["trabajando"] and not s["agentes"] and fila.contains(self.cursor)
                  and (self.cursor - self.punto_quitar).manhattanLength() >= 8)  # no justo donde quitaste otra
        if quiere:
            self.punto_quitar = QPointF(-999, -999)  # ya se alejó: la × vuelve hasta la próxima que quites
        caja = QRectF(fila.right() - 24, fila.top() + (FILA - 24) / 2, 24, 24)
        encima_ya = quiere and caja.contains(self.cursor)
        visible = antes[0] + ((1.0 if quiere else 0.0) - antes[0]) * paso
        encima = antes[1] + ((1.0 if encima_ya else 0.0) - antes[1]) * paso
        if visible < 0.01 and not quiere:
            return 0.0  # ya se fue del todo: se olvida
        self.cruz_suave[s["id"]] = (visible, encima)
        if quiere:
            self.cruces.append((caja, s))
        lleno = visible * visible * (3 - 2 * visible)  # que arranque y frene suave
        tam = 0.7 + 0.3 * lleno
        c = caja.center()
        p.save()
        p.setOpacity(p.opacity() * lleno)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(col["texto"], 0.10 + 0.10 * encima))
        p.drawEllipse(c, 12 * tam, 12 * tam)
        pluma = QPen(mezcla(col["tenue"], col["texto"], encima), 1.5)
        pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pluma)
        d = 3.6 * tam
        p.drawLine(c + QPointF(-d, -d), c + QPointF(d, d))
        p.drawLine(c + QPointF(-d, d), c + QPointF(d, -d))
        p.restore()
        return 1 - (1 - visible) ** 3  # el texto se corre antes de que la × termine de aparecer: no se pisan

    @staticmethod
    def pintar_engranaje(p: QPainter, centro: QPointF, color: QColor) -> None:
        pluma = QPen(color, 1.5)
        pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pluma)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(8):
            a = i * math.pi / 4
            p.drawLine(centro + QPointF(4.9 * math.cos(a), 4.9 * math.sin(a)),
                       centro + QPointF(6.9 * math.cos(a), 6.9 * math.sin(a)))
        p.drawEllipse(centro, 4.7, 4.7)
        p.drawEllipse(centro, 1.7, 1.7)

    def pintar_uso(self, p: QPainter, r: QRectF, col: dict) -> None:
        """Al pie: lo usado de la sesión y de la semana, y cuánto falta para que se renueven (o, si no se sabe, los
        tokens de 5 horas y 7 días), con la curvita de las últimas 5 horas. Un clic abre Uso."""
        self.zona_uso = r.adjusted(-8, 0, 8, 2)
        p.setPen(QPen(col["linea"], 1))
        p.drawLine(QPointF(r.left(), r.top()), QPointF(r.right(), r.top()))
        if self.zona_uso.contains(self.cursor):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(con_alfa(col["texto"], 0.07))
            p.drawRoundedRect(self.zona_uso.adjusted(0, 4, 0, -2), 12, 12)
        uso = self.lector.uso
        cy = r.top() + 6 + (r.height() - 6) / 2
        x = r.left()
        del_plan = limites.uno(self.lector.limites)  # un plan solo (en Uso están los dos)
        de_codex = bool(del_plan) and del_plan[0]["agente"] == "codex"
        if del_plan:
            nombres = {"sesion": t("Sesión"), "semana": t("Semana")}
            datos = [(nombres[x["tipo"]], f"{round(x['usado'])} %", limites.falta(x["renueva"]) if x["renueva"] else "")
                     for x in del_plan]
            if de_codex:
                datos[0] = (f"Codex · {datos[0][0]}", *datos[0][1:])
        else:
            datos = [(etiqueta, seguimiento.formato_tokens(uso[clave]) if uso else "…", "")
                     for etiqueta, clave in ((t("5 h"), "5h"), (t("7 días"), "7d"))]
        for etiqueta, valor, resto in datos:
            p.setFont(m.fuente(8))
            p.setPen(col["tenue"])
            ancho = QFontMetricsF(p.font()).horizontalAdvance(etiqueta)
            p.drawText(QRectF(x, cy - 10, ancho + 2, 20), Qt.AlignmentFlag.AlignVCenter, etiqueta)
            x += ancho + 7
            p.setFont(m.fuente(9, QFont.Weight.DemiBold))
            p.setPen(col["texto"])
            ancho = QFontMetricsF(p.font()).horizontalAdvance(valor)
            p.drawText(QRectF(x, cy - 10, ancho + 2, 20), Qt.AlignmentFlag.AlignVCenter, valor)
            x += ancho
            if resto:
                p.setFont(m.fuente(8))
                p.setPen(col["tenue"])
                ancho = QFontMetricsF(p.font()).horizontalAdvance(resto)
                p.drawText(QRectF(x + 6, cy - 10, ancho + 2, 20), Qt.AlignmentFlag.AlignVCenter, resto)
                x += ancho + 6
            x += 20
        if uso and uso["curva"] and not de_codex:  # las últimas 5 horas de Claude, a la derecha
            self.pintar_curva(p, QRectF(r.right() - 150, cy - 11, 145, 22), uso["curva"], QColor(col["acento"]))

    @staticmethod
    def pintar_curva(p: QPainter, zona: QRectF, curva: list[float], color: QColor) -> None:
        """Como la de Uso, en chiquito: la línea, el área que se funde hacia abajo y un punto en el ahora."""
        puntos = [QPointF(zona.left() + zona.width() * i / (len(curva) - 1), zona.bottom() - zona.height() * alto)
                  for i, alto in enumerate(curva)]
        linea = QPainterPath(puntos[0])
        for punto in puntos[1:]:
            linea.lineTo(punto)
        area = QPainterPath(linea)
        area.lineTo(zona.bottomRight())
        area.lineTo(zona.bottomLeft())
        area.closeSubpath()
        tinte = QLinearGradient(0, zona.top(), 0, zona.bottom())
        tinte.setColorAt(0, con_alfa(color, 0.36))
        tinte.setColorAt(1, con_alfa(color, 0.0))
        p.fillPath(area, tinte)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(linea)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(color, 0.22))
        p.drawEllipse(puntos[-1], 5.0, 5.0)
        p.setBrush(color)
        p.drawEllipse(puntos[-1], 2.4, 2.4)

    def pintar_fila(self, p: QPainter, f: QRectF, s: dict, col: dict, primera: bool, cruz: float = 0.0) -> None:
        p.setPen(QPen(col["linea"], 1))
        p.drawLine(QPointF(f.left(), f.top()), QPointF(f.right(), f.top()))
        self.punto_estado(p, QPointF(f.left() + 4, f.top() + 19), s, col, 3.6)
        ahora = time.time()
        # Derecha: cuánto falta (o desde cuándo espera).
        if s["trabajando"]:
            if s["id"] in self.eta:
                grande, chico = "~" + corto(self.eta[s["id"]]), t("faltan")
            else:
                grande = m.formato_duracion(self.transcurrido(s))
                # Sin historial todavía no es "más de lo normal": es que no hay con qué comparar.
                chico = t("más de lo normal") if s.get("historial") else t("aprendiendo tus tiempos")
        else:
            grande, chico = t("en espera"), t("hace {tiempo}", tiempo=corto(ahora - s["ultima"]))
        if cruz:  # la × ocupa la punta derecha: lo de la derecha se corre a su lado, a la par de su fundido
            f = QRectF(f.left(), f.top(), f.width() - 32 * cruz, f.height())
        p.setFont(m.fuente(10, QFont.Weight.DemiBold))
        fm = QFontMetricsF(p.font())
        ancho_der = max(fm.horizontalAdvance(grande), QFontMetricsF(m.fuente(7)).horizontalAdvance(chico)) + 4
        p.setPen(col["texto"] if s["trabajando"] else col["tenue"])
        p.drawText(QRectF(f.right() - ancho_der, f.top() + 9, ancho_der, 20),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, grande)
        p.setFont(m.fuente(7))
        p.setPen(col["tenue"])
        p.drawText(QRectF(f.right() - ancho_der - 40, f.top() + 28, ancho_der + 40, 14),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, chico)
        # Título del chat y los datos.
        titulo = s["titulo"] or s["proyecto"]
        ancho_txt = f.width() - 14 - ancho_der - 12
        p.setFont(m.fuente(9, QFont.Weight.DemiBold))
        p.setPen(col["texto"])
        p.drawText(QRectF(f.left() + 14, f.top() + 9, ancho_txt, 20), Qt.AlignmentFlag.AlignVCenter,
                   QFontMetricsF(p.font()).elidedText(titulo, Qt.TextElideMode.ElideRight, ancho_txt))
        datos = []
        if s.get("agente", "claude") != "claude":
            datos.append(NOMBRES[s["agente"]])
        if s["titulo"] and s["proyecto"] and s["proyecto"] not in datos:
            datos.append(s["proyecto"])
        datos.append(t("sesión {tiempo}", tiempo=m.formato_duracion(ahora - s["inicio"])))
        if s["tokens"] or s.get("agente") != "cursor":  # Cursor no los dice
            datos.append(t("{tokens} tokens", tokens=seguimiento.formato_tokens(s["tokens"])))
        if s.get("plan") and s["plan"][1]:  # por dónde va la lista de tareas de Claude
            datos.append(f"{s['plan'][0]}/{s['plan'][1]}")
        if s["agentes"]:
            datos.append(t("1 agente") if s["agentes"] == 1 else t("{n} agentes", n=s["agentes"]))
        if s["herramienta"]:
            datos.append(s["herramienta"])
        p.setFont(m.fuente(8))
        p.setPen(col["tenue"])
        p.drawText(QRectF(f.left() + 14, f.top() + 28, ancho_txt, 14), Qt.AlignmentFlag.AlignVCenter,
                   QFontMetricsF(p.font()).elidedText(" · ".join(datos), Qt.TextElideMode.ElideRight, ancho_txt))
        # Barra de progreso: lo que lleva sobre lo que se estima en total, con un brillo que corre.
        if not s["trabajando"]:
            return
        barra = QRectF(f.left() + 14, f.top() + 46, f.width() - 14, 3)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col["linea"])
        p.drawRoundedRect(barra, 1.5, 1.5)
        lleva = self.transcurrido(s)
        falta = self.eta.get(s["id"])
        avance = lleva / (lleva + falta) if falta else 1.0
        lleno = QRectF(barra.left(), barra.top(), max(3.0, barra.width() * min(1.0, avance)), barra.height())
        p.setBrush(con_alfa(col["acento"], 0.95 if falta else 0.45))
        p.drawRoundedRect(lleno, 1.5, 1.5)
        corre = (self.fase * 0.6) % 1.0
        brillo = QLinearGradient(lleno.left() + lleno.width() * (corre - 0.25), 0,
                                 lleno.left() + lleno.width() * (corre + 0.25), 0)
        brillo.setColorAt(0.0, QColor(255, 255, 255, 0))
        brillo.setColorAt(0.5, QColor(255, 255, 255, 150))
        brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(brillo)
        p.drawRoundedRect(lleno, 1.5, 1.5)


def main() -> int:
    """Para probarla sola: python barra.py"""
    import sys

    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv[:1] + ventanas.argumentos_qt())
    import idiomas
    idiomas.usar(m.cargar_config()["idioma"])
    barra = Barra()

    def seguir_config() -> None:
        """Sola (sin el ícono, que es quien la prende y apaga): obedece "Mostrar la Dynamic Island"."""
        activa = m.cargar_config()["barra"]["activa"]
        if activa and not barra.timer_tic.isActive():
            barra.mostrar()
        elif not activa and barra.timer_tic.isActive():
            barra.cerrar()

    reloj = QTimer(interval=700, timeout=seguir_config)
    reloj.start()
    seguir_config()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
