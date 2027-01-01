#!/usr/bin/env python3
"""Centro de ajustes de la mascota de Claude Code.

Uso:  pythonw ajustes.py   (o click en el ícono de la mascota junto al reloj)

Se abre en un proceso aparte y vuelve enseguida. Los cambios se guardan solos en
~/.wavemascot/config.json y mascota.py los lee en cada aviso.
"""

from __future__ import annotations

import ctypes
import json
import math
import os
import threading
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mascota as m  # noqa: E402
import actualizacion  # noqa: E402
import agentes  # noqa: E402
import idiomas  # noqa: E402
import sprites  # noqa: E402
import ventanas  # noqa: E402
from idiomas import t  # noqa: E402

if __name__ == "__main__" and "--ventana" not in sys.argv[1:]:
    # Lanzador: abre la ventana desacoplada y sale sin cargar Qt.
    m.lanzar_desacoplado([str(Path(__file__).resolve()), "--ventana", *sys.argv[1:]])
    os._exit(0)

import html  # noqa: E402
import aviso_isla as isla_dibujo  # noqa: E402  (la vista previa: el aviso tal cual lo pinta la isla)

from PyQt6.QtCore import (QEasingCurve, QElapsedTimer, QEvent, QLibraryInfo, QObject, QPoint, QPointF, QRectF, QSize,  # noqa: E402
                          Qt, QTimer, QTranslator, QUrl, pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QDesktopServices, QFont, QFontMetrics, QIcon,  # noqa: E402
                         QKeySequence, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPixmap,
                         QRadialGradient, QShortcut)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402
from PyQt6.QtCore import QFileSystemWatcher, QTime  # noqa: E402
from PyQt6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QApplication, QButtonGroup, QCheckBox, QComboBox,  # noqa: E402
                             QFrame, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                             QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
                             QSlider, QTimeEdit, QToolTip, QVBoxLayout, QWidget)

import bandeja  # noqa: E402
import marco  # noqa: E402
import ojos  # noqa: E402
import paneles  # noqa: E402
import proyectos  # noqa: E402
import seguimiento  # noqa: E402
import wrapped  # noqa: E402
from animacion import Resorte, Velo, mezcla, reducir_movimiento  # noqa: E402

CANAL_AJUSTES = m.CANAL + "-ajustes"
NOMBRES_ESTADO = {"listo": "Listo", "permiso": "Permiso", "pensando": "Pensando", "subagente": "Subagente",
                  "limite": "Límite", "renovado": "Renovado", "error": "Error"}
ESTADOS_ORDEN = ("listo", "permiso", "pensando", "subagente", "limite", "renovado", "error")
# Las secciones de la barra lateral: (clave, nombre, ícono). La última va abajo de todo.
PAGINAS = {"avisos": ("Avisos", "campana"), "isla": ("Dynamic Island", "isla"), "uso": ("Uso", "medidor"),
           "proyectos": ("Proyectos", "rama"), "mascota": ("Mascota", "cara"), "general": ("General", "engranaje")}
# Arriba de General, lo que se abre en GitHub: (texto, ícono, qué abre, dirección).
# El formulario del bug ya va con la versión.
ENLACES = (("Reportar un bug", "bicho", "Abre un issue nuevo en GitHub",
            f"https://github.com/{actualizacion.REPO}/issues/new?template=bug.yml&version={m.__version__}"),
           ("Tengo una idea", "lamparita", "Abre la discusión de ideas en GitHub",
            f"https://github.com/{actualizacion.REPO}/discussions/40"))
DE_DATOS = ("uso",)  # las secciones que muestran el análisis de uso (a todo el ancho)
SIN_VISTA = ("isla", "proyectos", *DE_DATOS)  # donde no va la vista previa del aviso
VESTUARIO = {"cabeza": "Cabeza", "ropa": "Ropa", "accesorio": "Accesorio"}
ANCHO_VISTA = 310  # la columna de la vista previa, con su margen
# Desde este ancho entran todas las páginas al lado de la vista previa (medido en en/es/pt: con 1030 ya se
# cortaba Avisos); más angosta, la vista previa se pliega y las opciones usan ese lugar.
ANCHO_CON_VISTA = 1040
NOMBRES_ESQUINA = {"arriba-derecha": "Arriba a la derecha", "arriba-izquierda": "Arriba a la izquierda",
                   "abajo-derecha": "Abajo a la derecha", "abajo-izquierda": "Abajo a la izquierda"}
NOMBRES_TAMANO = {2: "Chica", 3: "Mediana", 4: "Grande", 5: "Enorme"}
# Lo que mostraría cada aviso, y valores de ejemplo para la vista previa.
AUTOMATICO = {"listo": "¡Listo! Terminé", "permiso": "Necesito permiso para usar Bash", "error": "Error de la API",
              "pensando": "Pensando…", "subagente": "Terminó el subagente Explore", "limite": "Llegué al límite de uso",
              "renovado": "¡Se renovaron tus tokens!"}
EJEMPLO = {"proyecto": "mi-proyecto", "chat": "Título del chat"}
RESUMEN_EJEMPLO = {"listo": "Agregué la validación y los tests pasan.", "permiso": "npm install --save-dev vitest",
                   "pensando": "Arreglá el bug del login", "subagente": "Encontré 3 archivos que usan el hook.",
                   "limite": "Claude usage limit reached. Your limit will reset at 3pm.",
                   "renovado": "",  # como el aviso real (bandeja.revisar_renovacion): solo el mensaje
                   "error": "API Error: 500 Internal server error"}
RECORTE = (4, 14, 52, 56)  # lo que se ve en las miniaturas, en píxeles de arte

UI = (m.ASSETS / "ui").as_posix()  # flechas de las listas desplegables (una por tema)
C_OSCURO = {"fondo": "#1C1513", "panel": "#251D1A", "campo": "#2F2623", "borde": "#43362F",
            "texto": "#F4EDE8", "suave": "#B3A39A", "acento": "#D97757", "acento2": "#E8906F",
            "sobre": "#1C1513", "flecha": f"{UI}/flecha-oscuro.svg"}
C_CLARO = {"fondo": "#F3EDE6", "panel": "#FFFBF7", "campo": "#EFE6DD", "borde": "#D9CBBE",
           "texto": "#2B1A14", "suave": "#7A675C", "acento": "#C8643F", "acento2": "#D97757",
           "sobre": "#1C1513", "flecha": f"{UI}/flecha-claro.svg"}
CLAVES_PALETA = ("fondo", "panel", "campo", "borde", "texto", "suave", "acento", "acento2", "sobre")
# Cada estilo cambia solo los colores de esta ventana (oscuro, claro); el Clásico es el de siempre.
PALETAS = {
    "clasico": (C_OSCURO, C_CLARO),
    "sakura": (dict(zip(CLAVES_PALETA, ("#1E1418", "#281B21", "#33232B", "#4A3440", "#F8EAF0", "#BDA2AF", "#E8709F",
                                       "#F090B6", "#1E1418")), flecha=C_OSCURO["flecha"]),
               dict(zip(CLAVES_PALETA, ("#F7EEF2", "#FFFAFC", "#F1E4EA", "#E0CBD5", "#2E1823", "#7C5F6C", "#D4558A",
                                       "#E8709F", "#1E1418")), flecha=C_CLARO["flecha"])),
    "ninja": (dict(zip(CLAVES_PALETA, ("#141416", "#1B1B1E", "#252528", "#3A3A40", "#EFEFF1", "#A3A3AB", "#E0453F",
                                      "#EA6863", "#141416")), flecha=C_OSCURO["flecha"]),
              dict(zip(CLAVES_PALETA, ("#EFEFF1", "#FBFBFC", "#E6E6E9", "#D0D0D6", "#18181B", "#5F5F68", "#CC2F2A",
                                      "#E0453F", "#FFFFFF")), flecha=C_CLARO["flecha"])),
    "robot": (dict(zip(CLAVES_PALETA, ("#121820", "#18212A", "#212C37", "#344352", "#E7EEF4", "#9AA9B6", "#39B6D6",
                                      "#5FC8E2", "#121820")), flecha=C_OSCURO["flecha"]),
              dict(zip(CLAVES_PALETA, ("#EDF2F6", "#F9FBFD", "#E3EAF0", "#CCD7E0", "#142029", "#5B6B78", "#1F97B8",
                                      "#39B6D6", "#121820")), flecha=C_CLARO["flecha"])),
    "hamburguesa": (dict(zip(CLAVES_PALETA, ("#1D1612", "#271E18", "#32271F", "#4A3A2C", "#F6EEE4", "#B8A592",
                                            "#E8A93A", "#F2C063", "#1D1612")), flecha=C_OSCURO["flecha"]),
                    dict(zip(CLAVES_PALETA, ("#F6EFE4", "#FFFBF5", "#F0E5D6", "#DDCBB4", "#2C1D12", "#7C6650",
                                            "#C7861C", "#E0A53A", "#1D1612")), flecha=C_CLARO["flecha"])),
}
C = dict(C_OSCURO)  # colores en uso: el tema y el estilo los reemplazan en el lugar
paneles.C = C  # las tarjetas de Uso y Proyectos usan los mismos
marco.usar_colores(C)  # los botones de la ventana (Windows)
ESTILO = """
QWidget { color: %(texto)s; font-family: "Segoe UI"; font-size: 10pt; }
QWidget#raiz { background: %(raiz)s; }
QLabel#marca { font-size: 11pt; font-weight: 700; }
QLabel#ayuda, QLabel#estado, QLabel#valor, QLabel#detalle, QLabel#columna { color: %(suave)s; }
QLabel#ayuda { font-size: 9pt; }
QLabel#detalle { font-size: 8.5pt; }
QLabel:disabled { color: %(apagado)s; }
QLabel#columna { font-size: 8pt; font-weight: 600; }
QLabel#columna:disabled { color: %(apagado)s; }
QLabel#seccion { color: %(suave)s; font-size: 9pt; font-weight: 600; padding: 0 0 2px 4px; }
QPushButton#enlace { background: transparent; border: none; color: %(acento)s; padding: 2px 0; font-weight: 600; }
QPushButton#enlace:hover { color: %(acento2)s; }

QFrame#franja { background: %(panel)s; border: 1px solid %(borde)s; border-radius: 20px; }
QLabel#franja_titulo { font-size: 12pt; font-weight: 600; }
QPushButton { background: %(campo)s; border: 1px solid %(borde)s; border-radius: 16px; padding: 7px 16px; }
QPushButton:hover { border-color: %(acento)s; }
QPushButton:pressed { background: %(borde)s; }
QPushButton:disabled { color: #6E605A; border-color: %(borde)s; }
QPushButton#primario { background: %(acento)s; border-color: %(acento)s; color: %(sobre)s; font-weight: 600; }
QPushButton#primario:hover { background: %(acento2)s; border-color: %(acento2)s; }
QPushButton#peligro, QPushButton#peligro:hover { border-color: %(rojo)s; color: %(rojo_texto)s; }
QSlider { min-height: 22px; }
QSlider::groove:horizontal { height: 4px; background: %(borde)s; border-radius: 2px; margin: 0 7px; }
QSlider::sub-page:horizontal { background: %(acento)s; border-radius: 2px; margin-left: 7px; }
QSlider::add-page:horizontal { margin-right: 7px; }
QSlider::sub-page:horizontal:disabled { background: #5A4A44; }
QSlider::handle:horizontal { background: %(texto)s; width: 14px; height: 14px; margin: -5px -7px; border-radius: 7px; }
QSlider::handle:horizontal:disabled { background: #7A6C66; }
QListWidget { background: transparent; border: none; outline: none; font-size: 9pt; }
QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: %(borde)s; border-radius: 4px; min-height: 30px; }
QScrollBar[vacia="true"]::handle:vertical { background: transparent; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QListWidget::item { border: 1px solid transparent; border-radius: 10px; padding: 2px; color: %(texto)s; }
QListWidget::item:hover { background: %(campo)s; }
QListWidget::item:selected { background: %(campo)s; border-color: %(acento)s; color: %(texto)s; }
QToolTip { background: %(campo)s; color: %(texto)s; border: 1px solid %(borde)s; border-radius: 8px;
           padding: 5px 8px; }
QMessageBox { background: %(fondo)s; }
QComboBox, QTimeEdit { background: %(campo)s; border: 1px solid %(borde)s; border-radius: 10px; padding: 5px 10px; }
QComboBox { padding-right: 30px; }
QComboBox:hover, QTimeEdit:hover, QTimeEdit:focus { border-color: %(acento)s; }
QComboBox:disabled, QTimeEdit:disabled { color: %(suave)s; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; width: 28px;
                       border: none; background: transparent; }
QComboBox::down-arrow { image: url(%(flecha)s); width: 12px; height: 8px; }
QComboBox::down-arrow:on { top: 1px; }
QComboBox QAbstractItemView { background: %(campo)s; border: 1px solid %(borde)s; padding: 4px; outline: none;
                              selection-background-color: %(acento)s; selection-color: %(sobre)s; }
QMenu { background: %(campo)s; border: 1px solid %(borde)s; padding: 4px; }
QMenu::item { padding: 6px 18px 6px 10px; border-radius: 6px; }
QMenu::item:selected { background: %(acento)s; color: %(sobre)s; }
QMenu::icon { padding-left: 6px; }
"""  # se completa con C (ver aplicar_tema)
if os.name != "nt":
    # La letra del sistema y los mismos píxeles que en Windows (macOS cuenta 72 puntos por pulgada, no 96, y
    # Linux los que diga el escritorio).
    ESTILO = re.sub(r"(\d+(?:\.\d+)?)pt\b", lambda x: f"{round(float(x.group(1)) * 96 / 72)}px",
                    ESTILO.replace('font-family: "Segoe UI"; ', ""))


def aplicar_tema(tema: str, estilo: str = "clasico") -> None:
    """Tema de la ventana: el claro usa colores claros; oscuro y acento, los oscuros. Cada estilo de
    mascota tiene su propia versión de esos colores."""
    oscuro, claro = PALETAS.get(estilo, PALETAS["clasico"])
    C.clear()
    C.update(claro if tema == "claro" else oscuro)
    C["apagado"] = mezcla(C["suave"], C["fondo"], 0.45).name()  # textos de opciones desactivadas
    # Lo que borra algo: el mismo rojo en todos los estilos.
    C["rojo"], C["rojo_texto"] = ("#CC3238", "#B4232A") if tema == "claro" else ("#E5484D", "#FF8A8D")
    # De vidrio, la ventana no tiene fondo propio: el tinte lo pinta Ajustes sobre el desenfoque de atrás.
    C["raiz"] = "transparent" if paneles.VIDRIO else C["fondo"]
    app = QApplication.instance()
    paleta = QPalette()
    for rol, color in ((QPalette.ColorRole.Window, C["fondo"]), (QPalette.ColorRole.WindowText, C["texto"]),
                       (QPalette.ColorRole.Base, C["campo"]), (QPalette.ColorRole.Text, C["texto"]),
                       (QPalette.ColorRole.Button, C["campo"]), (QPalette.ColorRole.ButtonText, C["texto"]),
                       (QPalette.ColorRole.Highlight, C["acento"])):
        paleta.setColor(rol, QColor(color))
    app.setPalette(paleta)
    app.setStyleSheet(ESTILO % C)
    for ventana in app.topLevelWidgets():  # los controles dibujados a mano leen C al pintarse
        ventana.update()


def seccion(texto: str) -> QLabel:
    """El título chiquito de un grupo de ajustes, como en macOS: en minúsculas y apagado."""
    etiqueta = QLabel(t(texto))
    etiqueta.setObjectName("seccion")
    return etiqueta


def ayuda(texto: str) -> QLabel:
    etiqueta = QLabel(t(texto))
    etiqueta.setObjectName("ayuda")
    etiqueta.setWordWrap(True)
    return etiqueta


def valor() -> QLabel:
    """Etiqueta para el valor de un control deslizante: ancho fijo, alineada a la derecha."""
    etiqueta = QLabel(objectName="valor")
    etiqueta.setFixedWidth(64)
    etiqueta.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return etiqueta


def fila(*widgets, espacio: int = 14) -> QHBoxLayout:
    caja = QHBoxLayout()
    caja.setSpacing(espacio)
    for w in widgets:
        caja.addWidget(w, 1 if isinstance(w, QSlider) else 0)
    return caja


def opcion(texto: str, al_cambiar, info: str = "") -> tuple["Interruptor", "Fila"]:
    """Una fila con su texto a la izquierda y el interruptor a la derecha."""
    interruptor = Interruptor()
    interruptor.toggled.connect(al_cambiar)
    return interruptor, Fila(texto, interruptor, info=info)


def segmentado(opciones: dict[str, str], al_elegir, suave: bool = False) -> "Segmentos":
    """Opciones pegadas de las que se elige una; la marca se desliza hasta la elegida."""
    control = Segmentos({clave: t(texto) for clave, texto in opciones.items()}, suave=suave)
    control.elegido.connect(al_elegir)
    return control


def fuente(px: float, peso: QFont.Weight = QFont.Weight.Normal) -> QFont:
    """La letra de la ventana a un tamaño en píxeles (igual en Windows y en macOS)."""
    letra = QFont(QApplication.font())
    if os.name == "nt":
        letra.setFamily("Segoe UI")
    letra.setPixelSize(round(px))
    letra.setWeight(peso)
    return letra


def lapiz(color, ancho: float = 1.6) -> QPen:
    pluma = QPen(QColor(color), ancho)
    pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
    pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pluma


def con_alfa(color, alfa: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, alfa)))
    return c


def pixmap_png(datos: bytes, dpr: float) -> QPixmap:
    pixmap = QPixmap()
    pixmap.loadFromData(datos)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def miniatura(aspecto: dict, dpr: float, escala: float = 2) -> QPixmap:
    """La mascota quieta, recortada, a `escala` px lógicos por pixel de arte y nítida en cualquier DPI."""
    fisica = max(1, round(escala * dpr))
    return pixmap_png(sprites.miniatura(aspecto, RECORTE, fisica), fisica / escala)


def traducir_qt(app: QApplication, idioma: str) -> None:
    """Los textos propios de Qt (Sí/No, Copiar/Pegar...) en el mismo idioma que el resto."""
    for viejo in getattr(app, "traductores", []):
        app.removeTranslator(viejo)
    app.traductores = []
    archivo = {"es": "qtbase_es", "pt": "qtbase_pt_BR", "tr": "qtbase_tr", "fr": "qtbase_fr"}.get(idioma)
    traductor = QTranslator(app)
    if archivo and traductor.load(archivo, QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(traductor)
        app.traductores.append(traductor)


def bandera(idioma: str, dpr: float) -> QPixmap:
    """Banderita de 22x15 dibujada a mano: Estados Unidos (en), Argentina (es), Brasil (pt), Turquía (tr)
    y Francia (fr)."""
    ancho, alto = 22, 15
    lienzo = QPixmap(round(ancho * dpr), round(alto * dpr))
    lienzo.fill(Qt.GlobalColor.transparent)
    lienzo.setDevicePixelRatio(dpr)
    p = QPainter(lienzo)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    forma = QPainterPath()
    forma.addRoundedRect(QRectF(0, 0, ancho, alto), 2.5, 2.5)
    p.setClipPath(forma)
    p.setPen(Qt.PenStyle.NoPen)
    if idioma == "en":
        for franja in range(7):  # 7 franjas en vez de 13: a este tamaño se leen mejor
            p.setBrush(QColor("#B22234" if franja % 2 == 0 else "#FFFFFF"))
            p.drawRect(QRectF(0, franja * alto / 7, ancho, alto / 7 + 0.5))
        p.setBrush(QColor("#3C3B6E"))
        p.drawRect(QRectF(0, 0, ancho * 0.45, alto * 4 / 7))
        p.setBrush(QColor("#FFFFFF"))
        for fila_e in range(3):
            for col in range(4 - fila_e % 2):
                p.drawEllipse(QPointF(1.6 + col * 2.4 + (fila_e % 2) * 1.2, 1.5 + fila_e * 2.3), 0.55, 0.55)
    elif idioma == "es":
        for franja, color in enumerate(("#74ACDF", "#FFFFFF", "#74ACDF")):
            p.setBrush(QColor(color))
            p.drawRect(QRectF(0, franja * alto / 3, ancho, alto / 3 + 0.5))
        p.setBrush(QColor("#F6B40E"))
        p.drawEllipse(QPointF(ancho / 2, alto / 2), 1.9, 1.9)
    elif idioma == "tr":
        p.setBrush(QColor("#E30A17"))
        p.drawRect(QRectF(0, 0, ancho, alto))
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(8.2, alto / 2), 4.1, 4.1)
        p.setBrush(QColor("#E30A17"))  # la luna: un círculo rojo corrido tapa parte del blanco
        p.drawEllipse(QPointF(9.4, alto / 2), 3.3, 3.3)
        p.setBrush(QColor("#FFFFFF"))
        p.drawPolygon([QPointF(14.2 - (2.2 if k % 2 == 0 else 0.85) * math.cos(k * math.pi / 5),
                               alto / 2 - (2.2 if k % 2 == 0 else 0.85) * math.sin(k * math.pi / 5)) for k in range(10)])
    elif idioma == "fr":
        for franja, color in enumerate(("#0055A4", "#FFFFFF", "#EF4135")):
            p.setBrush(QColor(color))
            p.drawRect(QRectF(franja * ancho / 3, 0, ancho / 3 + 0.5, alto))
    else:
        p.setBrush(QColor("#009C3B"))
        p.drawRect(QRectF(0, 0, ancho, alto))
        p.setBrush(QColor("#FFDF00"))
        p.drawPolygon([QPointF(ancho / 2, 1.6), QPointF(ancho - 2, alto / 2), QPointF(ancho / 2, alto - 1.6),
                       QPointF(2, alto / 2)])
        p.setBrush(QColor("#002776"))
        p.drawEllipse(QPointF(ancho / 2, alto / 2), 3.6, 3.6)
        p.setPen(QPen(QColor("#FFFFFF"), 0.8))
        p.drawArc(QRectF(ancho / 2 - 5, alto / 2 - 1.4, 10, 8), 40 * 16, 100 * 16)
    p.setClipping(False)
    p.setPen(QPen(QColor(0, 0, 0, 60), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(0.5, 0.5, ancho - 1, alto - 1), 2.5, 2.5)
    p.end()
    return lienzo


def traer_al_frente(ventana: QWidget) -> None:
    """La ventana la pidió el usuario: que aparezca adelante y con foco."""
    ventana.setWindowState(ventana.windowState() & ~Qt.WindowState.WindowMinimized)
    ventana.show()
    ventana.raise_()
    ventana.activateWindow()
    if m.MAC or m.LINUX:
        ventanas.activar_esta_app()
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    u32.GetForegroundWindow.restype = wintypes.HWND
    u32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.c_void_p)
    u32.SetForegroundWindow.argtypes = u32.BringWindowToTop.argtypes = (wintypes.HWND,)
    hwnd = wintypes.HWND(int(ventana.winId()))
    hilo_frente = u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), None)
    hilo = k32.GetCurrentThreadId()
    # Windows solo deja tomar el foco a quien ya lo tiene: nos "pegamos" un instante a ese hilo.
    if hilo_frente and hilo_frente != hilo and u32.AttachThreadInput(hilo, hilo_frente, True):
        u32.SetForegroundWindow(hwnd)
        u32.BringWindowToTop(hwnd)
        u32.AttachThreadInput(hilo, hilo_frente, False)


# --- controles propios -------------------------------------------------------------

class BotonEscuchar(QAbstractButton):
    """Botón cuadrado con un triángulo de "reproducir", del alto de las listas de sonidos."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(32, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(t("Escuchar"))

    def paintEvent(self, evento) -> None:
        from PyQt6.QtGui import QPolygonF

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        borde = C["acento"] if self.underMouse() or self.isDown() else C["borde"]
        p.setPen(QPen(QColor(borde), 1))
        p.setBrush(QColor(C["borde"] if self.isDown() else C["campo"]))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C["acento"] if self.isEnabled() else C["suave"]))
        cx, cy = self.width() / 2 + 1, self.height() / 2
        p.drawPolygon(QPolygonF([QPointF(cx - 4, cy - 5.5), QPointF(cx + 5.5, cy), QPointF(cx - 4, cy + 5.5)]))

    def enterEvent(self, evento) -> None:
        self.update()

    def leaveEvent(self, evento) -> None:
        self.update()


class Interruptor(QCheckBox):
    """Interruptor como los de iOS: la perilla se desliza con un resorte, el color de la pista se funde y,
    mientras se aprieta, la perilla se estira hacia el lado al que va a ir."""

    def __init__(self):
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.posicion = Resorte(self, 0.0, 0.3, 0.86, al_paso=lambda _: self.update())
        self.apriete = Resorte(self, 0.0, 0.2, 1.0, al_paso=lambda _: self.update())
        self.pintado = False

    def sizeHint(self) -> QSize:
        return QSize(42, 24)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def mousePressEvent(self, evento) -> None:
        self.apriete.ir_a(1.0)
        super().mousePressEvent(evento)

    def mouseReleaseEvent(self, evento) -> None:
        self.apriete.ir_a(0.0)
        super().mouseReleaseEvent(evento)

    def paintEvent(self, evento) -> None:
        destino = 1.0 if self.isChecked() else 0.0
        if self.posicion.objetivo != destino:  # también cuando se cambia por código (con las señales bloqueadas)
            if self.pintado:
                self.posicion.ir_a(destino)
            else:
                self.posicion.x = self.posicion.objetivo = destino
        self.pintado = True
        k = min(1.0, max(0.0, self.posicion.x))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pista = QRectF(1, (self.height() - 22) / 2, 40, 22)
        if not self.isEnabled():
            p.setOpacity(0.4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla(C["borde"], C["acento"], k))
        p.drawRoundedRect(pista, 11, 11)
        ancho = 18 + 5 * self.apriete.x  # se estira al apretar
        izquierda, derecha = pista.left() + 2, pista.right() - 2 - ancho
        perilla = QRectF(izquierda + (derecha - izquierda) * k, pista.top() + 2, ancho, 18)
        p.setBrush(QColor(0, 0, 0, 45))
        p.drawRoundedRect(perilla.translated(0, 1), 9, 9)
        p.setBrush(QColor("#FFF9F4"))  # la perilla siempre clara, en cualquier tema
        p.drawRoundedRect(perilla, 9, 9)


class BotonNoMolestar(QAbstractButton):
    """El botón rápido de No molestar, arriba en la barra lateral (a la vista en todas las secciones):
    silencia todos los avisos hasta que se lo apague. Prendido se llena con el color de la mascota."""

    ALTO = 40

    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(self.ALTO)
        self.prendido = Resorte(self, 0.0, 0.3, 0.86, al_paso=lambda _: self.update())
        self.brillo = Resorte(self, 0.0, 0.16, 1.0, al_paso=lambda _: self.update())
        self.toggled.connect(lambda v: self.prendido.ir_a(1.0 if v else 0.0))

    def letra_para(self, texto: str, lugar: int) -> QFont:
        """La de siempre o, si el texto no entra (en francés), una apenas más chica."""
        for px in (13.5, 13, 12, 11):
            letra = fuente(px, QFont.Weight.DemiBold)
            if QFontMetrics(letra).horizontalAdvance(texto) <= lugar:
                break
        return letra

    def marcar(self, prendido: bool) -> None:
        """Refleja lo guardado (lo pudo cambiar el ícono o la compañera), sin avisar que cambió."""
        if prendido != self.isChecked():
            self.blockSignals(True)
            self.setChecked(prendido)
            self.blockSignals(False)
            destino = 1.0 if prendido else 0.0
            self.prendido.ir_a(destino) if self.isVisible() else self.prendido.fijar(destino)

    def enterEvent(self, evento) -> None:
        self.brillo.ir_a(1.0)

    def leaveEvent(self, evento) -> None:
        self.brillo.ir_a(0.0)

    def paintEvent(self, evento) -> None:
        k = min(1.0, max(0.0, self.prendido.x))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        caja = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        apagado = con_alfa(C["texto"], 0.07 + 0.05 * self.brillo.x)
        p.setPen(QPen(mezcla(con_alfa(C["texto"], 0.10), con_alfa(C["acento"], 0.0), k), 1))
        p.setBrush(mezcla(apagado, mezcla(C["acento"], C["acento2"], 0.5 * self.brillo.x), k))
        p.drawRoundedRect(caja, 10, 10)
        tinta = mezcla(C["texto"], "#FFF9F4", k)
        # la luna
        centro, radio = QPointF(caja.left() + 20, caja.center().y()), 6.5
        luna, hueco = QPainterPath(), QPainterPath()
        luna.addEllipse(centro, radio, radio)
        hueco.addEllipse(centro + QPointF(radio * 0.55, -radio * 0.45), radio * 0.85, radio * 0.85)
        p.fillPath(luna.subtracted(hueco), mezcla(C["suave"], "#FFF9F4", k))
        texto, lugar = t("No molestar"), int(caja.width() - 84)
        p.setFont(self.letra_para(texto, lugar))
        p.setPen(tinta)
        p.drawText(caja.adjusted(40, 0, -44, 0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                   p.fontMetrics().elidedText(texto, Qt.TextElideMode.ElideRight, lugar))
        # un interruptor chiquito a la derecha: se ve de un vistazo si está puesto
        pista = QRectF(caja.right() - 38, caja.center().y() - 8, 28, 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla(con_alfa(C["texto"], 0.16), con_alfa("#000000", 0.22), k))
        p.drawRoundedRect(pista, 8, 8)
        p.setBrush(QColor("#FFF9F4"))
        p.drawEllipse(QPointF(pista.left() + 8 + 12 * k, pista.center().y()), 6, 6)
        if self.hasFocus():
            p.setPen(QPen(con_alfa(C["acento"], 0.6), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(caja.adjusted(-0.0, 0, 0, 0), 10, 10)


class BotonNovedad(QAbstractButton):
    """Hay una versión nueva: una píldora del tamaño de la banderita con una flecha de descarga y el número
    de versión, y un puntito que late en la esquina. Al tocarla se abre el cartelito con la actualización."""

    ALTO = 32

    def __init__(self):
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.version = ""
        self.reloj = QElapsedTimer()
        self.reloj.start()
        self.timer = QTimer(self, interval=40, timeout=self.update)  # el latido del puntito
        self.poner_version("")

    def fuente(self):
        fuente = self.font()
        fuente.setBold(True)
        return fuente

    def poner_version(self, version: str) -> None:
        self.version = version
        ancho = QFontMetrics(self.fuente()).horizontalAdvance(version) if version else 0
        self.setFixedSize(12 + 14 + (6 + ancho if version else 0) + 12 + 4, self.ALTO + 4)  # + lugar del puntito
        self.update()

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        acento = QColor(C["acento"])
        caja = QRectF(0.5, 4.5, self.width() - 5, self.ALTO - 1)  # el puntito sobresale arriba a la derecha
        fondo = QColor(acento)
        fondo.setAlpha(70 if self.underMouse() or self.isDown() else 34)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fondo)
        p.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
        # Flecha de descarga: palito, punta y la bandejita de abajo.
        x, y = caja.left() + 12, caja.center().y()
        lapiz = QPen(QColor(C["texto"]), 1.8)
        lapiz.setCapStyle(Qt.PenCapStyle.RoundCap)
        lapiz.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(lapiz)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QPointF(x + 7, y - 6), QPointF(x + 7, y + 2))
        p.drawPolyline([QPointF(x + 3.5, y - 1.5), QPointF(x + 7, y + 2), QPointF(x + 10.5, y - 1.5)])
        p.drawPolyline([QPointF(x + 1, y + 3), QPointF(x + 1, y + 6), QPointF(x + 13, y + 6), QPointF(x + 13, y + 3)])
        if self.version:
            p.setFont(self.fuente())
            p.setPen(QColor(C["texto"]))
            p.drawText(QRectF(x + 20, caja.top(), caja.width(), caja.height()),
                       int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.version)
        # Puntito que late: un aro que se agranda y se desvanece cada 1,6 s.
        centro = QPointF(caja.right() - 1, caja.top() + 1)
        fase = (self.reloj.elapsed() % 1600) / 1600
        aro = QColor(acento)
        aro.setAlphaF(0.55 * (1 - fase))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(aro)
        p.drawEllipse(centro, 4 + 5 * fase, 4 + 5 * fase)
        p.setPen(QPen(QColor(C["fondo"]), 1.5))
        p.setBrush(acento)
        p.drawEllipse(centro, 4, 4)

    def showEvent(self, evento) -> None:
        self.timer.start()
        super().showEvent(evento)

    def hideEvent(self, evento) -> None:
        self.timer.stop()
        super().hideEvent(evento)

    def enterEvent(self, evento) -> None:
        self.update()

    def leaveEvent(self, evento) -> None:
        self.update()


class Novedades(QWidget):
    """Lo que trae la versión nueva: un renglón por cosa, con un puntito de color."""

    def __init__(self):
        super().__init__()
        self.caja = QVBoxLayout(self)
        self.caja.setContentsMargins(0, 14, 0, 0)
        self.caja.setSpacing(9)
        self.renglones: list[QLabel] = []

    def poner(self, textos: list[str]) -> None:
        for renglon in self.renglones:
            self.caja.removeWidget(renglon)
            renglon.hide()
            renglon.deleteLater()
        self.renglones = []
        for texto in textos:
            renglon = QLabel(texto, wordWrap=True)
            renglon.setTextFormat(Qt.TextFormat.PlainText)
            renglon.setContentsMargins(16, 0, 0, 0)
            self.caja.addWidget(renglon)
            renglon.ensurePolished()  # con su letra de verdad: si no, la medida sale chica y se corta
            renglon.setFixedHeight(renglon.heightForWidth(300))
            renglon.show()  # con el cartelito ya abierto nace oculto, y no contaba para la altura
            self.renglones.append(renglon)
        self.setVisible(bool(textos))

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C["acento"]))
        for renglon in self.renglones:  # a la altura del primer renglón
            p.drawEllipse(QPointF(5, renglon.y() + QFontMetrics(renglon.font()).height() / 2 + 0.5), 3, 3)


class Avance(QWidget):
    """La barrita de la descarga, como las de Uso."""

    def __init__(self):
        super().__init__()
        self.parte = 0.0
        self.setFixedHeight(20)

    def poner(self, parte: float | None) -> None:
        self.parte = parte or 0.0
        self.setVisible(parte is not None)
        self.update()

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        r = QRectF(0, self.height() - 6, self.width(), 6)
        p.setBrush(con_alfa(C["texto"], 0.10))
        p.drawRoundedRect(r, 3, 3)
        if self.parte > 0:
            p.setBrush(QColor(C["acento"]))
            p.drawRoundedRect(QRectF(r.left(), r.top(), max(6.0, r.width() * min(1.0, self.parte)), 6), 3, 3)


class MuestraColor(QAbstractButton):
    """Un círculo de color para elegir el color de la mascota (o, con pieles=True, el tono de piel del ninja)."""

    def __init__(self, color_id: str, pieles: bool = False):
        super().__init__()
        if pieles:
            nombre, cuerpo = sprites.PIELES[color_id]
            sombra = tuple(round(x * 0.78) for x in cuerpo)
        else:
            nombre, cuerpo, sombra, _ = sprites.COLORES[color_id]
        self.color_id, self.cuerpo, self.sombra = color_id, QColor(*cuerpo), QColor(*sombra)
        self.setCheckable(True)
        self.setToolTip(t(nombre))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(36, 36)

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        centro = QPointF(18, 18)
        if self.isChecked() or self.underMouse():
            p.setPen(QPen(QColor(C["acento"] if self.isChecked() else C["suave"]), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(centro, 16, 16)
        p.setPen(QPen(self.sombra, 2))
        p.setBrush(self.cuerpo)
        p.drawEllipse(centro, 11, 11)

    def enterEvent(self, evento) -> None:
        self.update()

    def leaveEvent(self, evento) -> None:
        self.update()


class Galeria(QListWidget):
    """Grilla de miniaturas elegibles, con la altura justa para que no haga falta scroll."""

    elegido = pyqtSignal(str)

    def __init__(self, lado_icono: QSize, ancho: int = 0):
        super().__init__()
        self.setViewMode(QListWidget.ViewMode.IconMode)
        self.setIconSize(lado_icono)
        self.setGridSize(QSize(ancho or max(lado_icono.width() + 12, 82), lado_icono.height() + 30))
        self.setMovement(QListWidget.Movement.Static)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setWordWrap(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Se avisa en el ciclo siguiente: quien escucha puede reconstruir esta misma galería.
        self.currentItemChanged.connect(lambda item, _: item and QTimer.singleShot(
            0, lambda clave=item.data(Qt.ItemDataRole.UserRole): self.elegido.emit(clave)))

    def cargar(self, opciones: list[tuple[str, str, QPixmap]], elegido: str | None) -> None:
        """opciones: (id, nombre, miniatura). Si elegido no está, no queda nada seleccionado."""
        self.blockSignals(True)
        self.clear()
        # Una segunda línea de texto solo si algún nombre no entra (pasa en algunos idiomas).
        self.ensurePolished()  # con la fuente de la hoja de estilo, no la de por defecto
        fm = self.fontMetrics()
        largo = any(fm.horizontalAdvance(nombre) > self.gridSize().width() - 13 for _, nombre, _ in opciones)
        self.setGridSize(QSize(self.gridSize().width(), self.iconSize().height() + 30 + (fm.height() if largo else 0)))
        for clave, nombre, pixmap in opciones:
            icono = QIcon(pixmap)
            icono.addPixmap(pixmap, QIcon.Mode.Selected)  # sin el tinte que Qt le pone al elegido
            item = QListWidgetItem(icono, nombre)
            item.setData(Qt.ItemDataRole.UserRole, clave)
            item.setToolTip(nombre)
            item.setSizeHint(self.gridSize())  # así el nombre puede usar la segunda línea
            self.addItem(item)
            if clave == elegido:
                self.setCurrentItem(item)
        if elegido is None or self.currentItem() is None:
            self.clearSelection()
            self.setCurrentItem(None)
        self.blockSignals(False)
        self.ajustar_alto()

    def ajustar_alto(self) -> None:
        por_fila = max(1, self.viewport().width() // self.gridSize().width())
        filas = max(1, -(-self.count() // por_fila))
        self.setFixedHeight(filas * self.gridSize().height() + 4)

    def resizeEvent(self, evento) -> None:
        super().resizeEvent(evento)
        self.ajustar_alto()


class SelectorEsquina(QWidget):
    """Un monitor en miniatura: se hace click en la esquina donde aparece la mascota."""

    cambio = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setFixedSize(204, 128)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.esquina, self.encima = m.ESQUINAS[0], None
        self.pantalla = QRectF(16, 10, 172, 94)

    def zona(self, esquina: str) -> QRectF:
        w, h, s = 56, 34, self.pantalla
        x = s.right() - 6 - w if esquina.endswith("derecha") else s.left() + 6
        y = s.top() + 6 if esquina.startswith("arriba") else s.bottom() - 6 - h
        return QRectF(x, y, w, h)

    def esquina_en(self, pos) -> str:
        arriba = pos.y() < self.pantalla.center().y()
        derecha = pos.x() > self.pantalla.center().x()
        return f"{'arriba' if arriba else 'abajo'}-{'derecha' if derecha else 'izquierda'}"

    def elegir(self, esquina: str) -> None:
        if esquina != self.esquina:
            self.esquina = esquina
            self.update()
            self.cambio.emit(esquina)

    def mousePressEvent(self, evento) -> None:
        self.elegir(self.esquina_en(evento.position()))

    def mouseMoveEvent(self, evento) -> None:
        self.encima = self.esquina_en(evento.position())
        self.update()

    def leaveEvent(self, evento) -> None:
        self.encima = None
        self.update()

    def keyPressEvent(self, evento) -> None:
        vertical, horizontal = self.esquina.split("-")
        tecla = evento.key()
        if tecla in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            vertical = "arriba" if tecla == Qt.Key.Key_Up else "abajo"
        elif tecla in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            horizontal = "izquierda" if tecla == Qt.Key.Key_Left else "derecha"
        else:
            return super().keyPressEvent(evento)
        self.elegir(f"{vertical}-{horizontal}")

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(C["borde"]), 1.5))
        p.setBrush(QColor(C["campo"]))
        p.drawRoundedRect(QRectF(9, 3, 186, 108), 9, 9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C["borde"]))
        p.drawRect(QRectF(94, 111, 16, 6))
        p.drawRoundedRect(QRectF(72, 117, 60, 6), 3, 3)
        p.setBrush(QColor("#2A3039"))
        p.drawRoundedRect(self.pantalla, 4, 4)
        for esquina in m.ESQUINAS:
            z = self.zona(esquina)
            if esquina == self.esquina:
                relleno = QColor(C["acento"])
                relleno.setAlpha(60)
                p.setPen(QPen(QColor(C["acento"]), 1.5))
                p.setBrush(relleno)
                p.drawRoundedRect(z, 6, 6)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(C["acento"]))
                p.drawEllipse(QPointF(z.center().x(), z.top() + 11), 6, 5.5)
                p.setBrush(QColor(C["fondo"]))
                p.drawRoundedRect(QRectF(z.center().x() - 15, z.top() + 20, 30, 7), 3.5, 3.5)
            else:
                color = QColor(C["suave"] if esquina == self.encima else C["borde"])
                p.setPen(QPen(color, 1.2, Qt.PenStyle.DashLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(z, 6, 6)
        if self.hasFocus():
            p.setPen(QPen(QColor(C["acento"]), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(7, 1, 190, 112), 10, 10)


# --- controles con movimiento (ver animacion.py) ----------------------------------

class Segmentos(QWidget):
    """Opciones pegadas, como el control segmentado de iOS: una pastilla sólida se desliza hasta la elegida.
    Al moverse se estira apenas: el borde de adelante sale primero y el de atrás lo alcanza; al apretar, se
    infla un poquito. El texto de la elegida se tiñe y engorda de a poco a medida que la pastilla la cubre."""

    elegido = pyqtSignal(str)
    ALTO = 34
    RELLENO = 30  # aire a cada lado del texto

    def __init__(self, opciones: dict[str, str], suave: bool = False):
        super().__init__()
        self.claves, self.textos = list(opciones), list(opciones.values())
        self.suave = suave  # suave: la elegida con el color del texto (pestañas); si no, con el de acento
        self.actual, self.encima, self.pintado = self.claves[0], -1, False
        self.letra = fuente(13, QFont.Weight.Medium)  # (la hoja de estilo le ganaría a setFont)
        # Sin ajustar las letras al píxel: si no, el contorno que las engorda cae corrido ("Tareas" se veía doble).
        self.letra.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        self.foco_teclado = False  # el contorno de foco, solo si se llegó con Tab (no al hacer clic)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.izq = Resorte(self, 0.0, 0.34, 0.86, al_paso=lambda _: self.update())
        self.der = Resorte(self, 0.0, 0.34, 0.86, al_paso=lambda _: self.update())
        self.presion = Resorte(self, 0.0, 0.22, 0.7, al_paso=lambda _: self.update())
        self.desactivadas: dict[str, str] = {}  # clave -> por qué no se puede elegir
        self.repetible = False  # tocar la que ya está elegida también avisa
        self.a_lo_ancho = False  # ver estirar

    def estirar(self) -> "Segmentos":
        """De lado a lado, con todas las opciones igual de anchas: las pestañas de una página."""
        self.a_lo_ancho = True
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        return self

    def desactivar(self, clave: str, motivo: str) -> None:
        """La opción se ve en gris y no se puede elegir; al pasar el mouse se explica por qué."""
        self.desactivadas[clave] = motivo
        self.update()

    def anchos(self) -> list[float]:
        """Cada opción tan ancha como su texto: así entran también las largas ("Dynamic Island")."""
        fm = QFontMetrics(self.letra)
        return [fm.horizontalAdvance(texto) + self.RELLENO for texto in self.textos]

    def sizeHint(self) -> QSize:
        return QSize(round(sum(self.anchos())) + 6, self.ALTO)

    def rects(self) -> list[QRectF]:
        x, salida = 3.0, []
        anchos = self.anchos()
        if self.a_lo_ancho and self.width() > sum(anchos) + 6:
            anchos = [(self.width() - 6) / len(anchos)] * len(anchos)
        elif self.a_lo_ancho:  # no entran cómodas: menos aire, parejo
            falta = (sum(anchos) + 6 - self.width()) / len(anchos)
            anchos = [max(1.0, ancho - falta) for ancho in anchos]
        for ancho in anchos:
            salida.append(QRectF(x, 2.5, ancho, self.height() - 5))
            x += ancho
        return salida

    def elegir(self, clave: str, animar: bool = True) -> None:
        self.actual = clave
        r = self.rects()[self.claves.index(clave)]
        if animar and self.pintado and self.isVisible():
            # El borde que va adelante es más ágil que el de atrás: la gota se estira y se vuelve a juntar.
            hacia_derecha = r.center().x() > (self.izq.x + self.der.x) / 2
            adelante, atras = (self.der, self.izq) if hacia_derecha else (self.izq, self.der)
            adelante.configurar(0.26, 0.82)
            atras.configurar(0.40, 0.92)
            self.izq.ir_a(r.left())
            self.der.ir_a(r.right())
        else:
            self.izq.fijar(r.left())
            self.der.fijar(r.right())
        self.update()

    def indice_en(self, pos) -> int:
        return next((i for i, r in enumerate(self.rects()) if r.contains(QPointF(pos))), -1)

    def tocar(self, i: int) -> None:
        if 0 <= i < len(self.claves) and self.claves[i] in self.desactivadas:
            QToolTip.showText(self.mapToGlobal(self.rects()[i].bottomLeft().toPoint()),
                              self.desactivadas[self.claves[i]], self)
        elif 0 <= i < len(self.claves) and (self.repetible or self.claves[i] != self.actual):
            self.elegir(self.claves[i])
            self.elegido.emit(self.actual)

    def mousePressEvent(self, evento) -> None:
        i = self.indice_en(evento.position())
        if self.foco_teclado:  # al hacer clic, el contorno de Tab se va
            self.foco_teclado = False
            self.update()
        if 0 <= i < len(self.claves) and self.claves[i] not in self.desactivadas:
            self.presion.ir_a(1.0)
        self.tocar(i)

    def mouseReleaseEvent(self, evento) -> None:
        self.presion.ir_a(0.0)

    def mouseMoveEvent(self, evento) -> None:
        self.encima = self.indice_en(evento.position())
        apagada = 0 <= self.encima < len(self.claves) and self.claves[self.encima] in self.desactivadas
        self.setCursor(Qt.CursorShape.ForbiddenCursor if apagada else Qt.CursorShape.PointingHandCursor)
        self.setToolTip(self.desactivadas[self.claves[self.encima]] if apagada else "")
        self.update()

    def leaveEvent(self, evento) -> None:
        self.encima = -1
        self.presion.ir_a(0.0)
        self.update()

    def focusInEvent(self, evento) -> None:
        self.foco_teclado = evento.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(evento)
        self.update()

    def focusOutEvent(self, evento) -> None:
        self.foco_teclado = False
        super().focusOutEvent(evento)
        self.update()

    def keyPressEvent(self, evento) -> None:
        paso = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}.get(evento.key())
        if paso is None:
            return super().keyPressEvent(evento)
        i = self.claves.index(self.actual) + paso
        while 0 <= i < len(self.claves) and self.claves[i] in self.desactivadas:  # se saltea las apagadas
            i += paso
        self.tocar(i)

    def resizeEvent(self, evento) -> None:
        if not self.izq.moviendose:
            self.elegir(self.actual, animar=False)

    def gota(self) -> QRectF:
        """Dónde está la gota ahora: estirada, se afina un poquito (como un líquido), y apretada se infla."""
        r = self.rects()[self.claves.index(self.actual)]
        estirada = max(0.0, (self.der.x - self.izq.x) - r.width())
        afinar = min(2.0, estirada * 0.035)
        inflar = 1.6 * min(1.0, max(0.0, self.presion.x))
        return QRectF(self.izq.x - inflar, 2.5 + afinar - inflar * 0.6,
                      max(0.0, self.der.x - self.izq.x) + 2 * inflar, self.height() - 5 - 2 * afinar + inflar * 1.2)

    def paintEvent(self, evento) -> None:
        if not self.pintado:
            self.pintado = True
            self.elegir(self.actual, animar=False)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setFont(self.letra)
        claro = QColor(C["fondo"]).lightness() > 140
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        redondo = r.height() / 2
        # El riel: una cápsula apenas más oscura que la tarjeta, sin borde.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(C["texto"], 0.06 if claro else 0.07) if paneles.VIDRIO else QColor(C["campo"]))
        p.drawRoundedRect(r, redondo, redondo)
        rects = self.rects()
        marca = self.gota()
        radio = marca.height() / 2
        forma = QPainterPath()
        forma.addRoundedRect(marca, radio, radio)
        # Las rayitas entre opciones, como en iOS: se borran al lado de la pastilla (y debajo de ella).
        for i, izquierda in enumerate(rects[:-1]):
            x = izquierda.right()
            lejos = min(abs(x - marca.left()), abs(x - marca.right()))
            adentro = marca.left() - 2 < x < marca.right() + 2
            alfa = 0.0 if adentro else min(1.0, max(0.0, (lejos - 8) / 16))
            if self.encima in (i, i + 1):  # tampoco al lado de la que tiene el mouse encima
                alfa = 0.0
            if alfa > 0:
                p.setPen(QPen(con_alfa(C["texto"], (0.14 if claro else 0.11) * alfa), 1))
                p.drawLine(QPointF(x, izquierda.top() + 8), QPointF(x, izquierda.bottom() - 8))
        p.setPen(Qt.PenStyle.NoPen)
        if (0 <= self.encima < len(rects) and self.claves[self.encima] != self.actual
                and self.claves[self.encima] not in self.desactivadas):
            p.setBrush(con_alfa(C["texto"], 0.05))
            p.drawRoundedRect(rects[self.encima], rects[self.encima].height() / 2, rects[self.encima].height() / 2)
        # La pastilla: sólida y plana, como el control segmentado de iOS, con una sombra corta que la despega
        # del riel. En el claro, blanca; en el oscuro, un gris más claro que el riel con un filo de luz arriba.
        for desplazo, alfa in ((2.0, 0.05), (1.0, 0.10)):
            p.setBrush(QColor(0, 0, 0, round(255 * alfa * (0.8 if claro else 1.8))))
            p.drawRoundedRect(marca.translated(0, desplazo), radio, radio)
        if claro:
            p.fillPath(forma, QColor("#FFFFFF"))
            p.strokePath(forma, QPen(QColor(0, 0, 0, 14), 0.8))
        else:
            p.fillPath(forma, mezcla(C["campo"], C["texto"], 0.17))
            filo = QLinearGradient(0, marca.top(), 0, marca.top() + radio)
            filo.setColorAt(0.0, QColor(255, 255, 255, 26))
            filo.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.strokePath(forma, QPen(filo, 1.0))
        # El texto de cada opción va tomando el color de la elegida (naranja; en las suaves, el del texto) a
        # medida que la pastilla la cubre, así el cambio es un fundido y no un corte a mitad de palabra.
        elegida = QColor(C["texto"] if self.suave else C["acento"])
        p.setFont(self.letra)
        metricas = QFontMetrics(self.letra)
        for clave, texto, rect in zip(self.claves, self.textos, rects):
            tapado = max(0.0, min(marca.right(), rect.right()) - max(marca.left(), rect.left())) / rect.width()
            k = tapado * tapado * (3 - 2 * tapado)  # suavizado en los extremos
            base = QColor(C["apagado"] if clave in self.desactivadas else C["suave"])
            p.setPen(mezcla(base, elegida, k))
            x = rect.center().x() - metricas.horizontalAdvance(texto) / 2
            base_y = rect.center().y() + (metricas.ascent() - metricas.descent()) / 2
            p.drawText(QPointF(x, base_y), texto)
            if k > 0:
                # La elegida, además, más firme: un contorno finito del mismo color que engorda los trazos de
                # a poco. Las letras no cambian de lugar ni de ancho, así no hay lupa ni imagen doble.
                trazo = QPainterPath()
                trazo.addText(QPointF(x, base_y), self.letra, texto)
                p.strokePath(trazo, QPen(p.pen().color(), 0.55 * k, Qt.PenStyle.SolidLine,
                                         Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if self.hasFocus() and self.foco_teclado:
            p.setPen(QPen(con_alfa(C["acento"], 0.6), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r, redondo, redondo)


class SelectorEstilo(Segmentos):
    """Vidrio o Liso, con la pastilla dibujada de cada manera: se elige mirando, no leyendo. El contorno de la
    elegida se funde de una a otra."""

    ALTO = 92
    AIRE, ESCENA = 12, 62  # entre una y otra, y el alto del dibujo (abajo va el nombre)

    def __init__(self, opciones: dict[str, str], config):
        """config: una función que da la configuración de los ajustes."""
        super().__init__(opciones, suave=True)
        self.config = config
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def rects(self) -> list[QRectF]:
        n = len(self.claves)
        ancho = (self.width() - self.AIRE * (n - 1)) / n
        return [QRectF(i * (ancho + self.AIRE), 0, ancho, self.height()) for i in range(n)]

    def paintEvent(self, evento) -> None:
        if not self.pintado:
            self.pintado = True
            self.elegir(self.actual, animar=False)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(self.letra)
        rects = self.rects()
        for i, (clave, texto, r) in enumerate(zip(self.claves, self.textos, rects)):
            tapado = max(0.0, min(self.der.x, r.right()) - max(self.izq.x, r.left())) / max(1.0, r.width())
            k = min(1.0, tapado)
            k = k * k * (3 - 2 * k)
            escena = QRectF(r.left() + 1.5, 1.5, r.width() - 3, self.ESCENA - 3)
            p.save()
            p.setClipPath(fondo_vista(p, escena))
            luces_vista(p, escena, 0.42)
            config = self.config()
            col = isla_dibujo.colores_isla(dict(config, barra=dict(config["barra"], estilo=clave)), 150)
            cuerpo = QRectF(escena.center().x() - 46, escena.center().y() - 13, 92, 26)
            forma = QPainterPath()
            forma.addRoundedRect(cuerpo, 13, 13)
            isla_dibujo.pintar_vidrio(p, forma, cuerpo, col)
            p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            encima = 0.35 if i == self.encima else 0.0
            p.setPen(QPen(mezcla(C["borde"], C["acento"], max(k, encima)), 1 + 0.8 * k))
            p.drawRoundedRect(escena, 14, 14)
            p.setPen(mezcla(C["suave"], C["texto"], k))
            p.drawText(QRectF(r.left(), self.ESCENA, r.width(), self.ALTO - self.ESCENA),
                       int(Qt.AlignmentFlag.AlignCenter), texto)
            if self.hasFocus() and self.foco_teclado and clave == self.actual:
                p.setPen(QPen(con_alfa(C["acento"], 0.45), 1))
                p.drawRoundedRect(QRectF(r.left() + 0.5, 0.5, r.width() - 1, self.ALTO - 1), 15, 15)


class SelectorColor(Segmentos):
    """El color de la isla lisa: cinco círculos, los del tema en uso. El aro de la elegida se funde de uno a otro."""

    ALTO = 36
    LADO, RADIO = 36, 11

    def __init__(self, config):
        """config: una función que da la configuración de los ajustes."""
        self.config = config
        super().__init__(self.opciones(), suave=True)
        self.sincronizar()

    @property
    def tema(self) -> str:
        return "claro" if self.config()["tema"] == "claro" else "oscuro"

    @property
    def guarda_en(self) -> str:
        """La opción de la isla donde va lo elegido: cada tema guarda su color."""
        return f"color_{self.tema}"

    def opciones(self) -> dict[str, str]:
        return {clave: t(nombre) for clave, (nombre, _) in m.COLORES_LISOS[self.tema].items()}

    def sincronizar(self) -> None:
        """Los colores del tema de ahora y el elegido (al cargar, y si cambió el tema)."""
        opciones, elegido = self.opciones(), self.config()["barra"][self.guarda_en]
        if list(opciones) != self.claves:
            self.claves, self.textos = list(opciones), list(opciones.values())
            self.elegir(elegido, animar=False)
        elif elegido != self.actual:
            self.elegir(elegido)

    def showEvent(self, evento) -> None:
        self.sincronizar()

    def anchos(self) -> list[float]:
        return [self.LADO] * len(self.claves)

    def rects(self) -> list[QRectF]:
        return [QRectF(3 + i * self.LADO, 0, self.LADO, self.height()) for i in range(len(self.claves))]

    def mouseMoveEvent(self, evento) -> None:
        super().mouseMoveEvent(evento)
        self.setToolTip(self.textos[self.encima] if self.encima >= 0 else "")

    def paintEvent(self, evento) -> None:
        if not self.pintado:
            self.pintado = True
            self.elegir(self.actual, animar=False)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i, (clave, r) in enumerate(zip(self.claves, self.rects())):
            k = max(0.0, min(1.0, (min(self.der.x, r.right()) - max(self.izq.x, r.left())) / r.width()))
            k = k * k * (3 - 2 * k)
            p.setPen(QPen(con_alfa(C["texto"], 0.30), 1))
            p.setBrush(QColor(*m.COLORES_LISOS[self.tema][clave][1]))
            p.drawEllipse(r.center(), self.RADIO, self.RADIO)
            aro = con_alfa(C["acento"], k) if k > 0.01 else con_alfa(C["suave"], 0.7 if i == self.encima else 0.0)
            p.setPen(QPen(aro, 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(r.center(), self.RADIO + 4, self.RADIO + 4)
        if self.hasFocus() and self.foco_teclado:
            p.setPen(QPen(con_alfa(C["acento"], 0.45), 1))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 17, 17)


def pintar_icono(p: QPainter, nombre: str, centro: QPointF, color) -> None:
    """Íconos de línea de la barra lateral, de 16 px, dibujados a mano."""
    p.save()
    p.translate(centro)
    p.setPen(lapiz(color, 1.6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if nombre == "campana":
        forma = QPainterPath(QPointF(-6.5, 4))
        forma.cubicTo(-5, 2.5, -5, 0, -5, -1.5)
        forma.cubicTo(-5, -5.2, -2.8, -7, 0, -7)
        forma.cubicTo(2.8, -7, 5, -5.2, 5, -1.5)
        forma.cubicTo(5, 0, 5, 2.5, 6.5, 4)
        forma.closeSubpath()
        p.drawPath(forma)
        p.drawArc(QRectF(-2.2, 3.6, 4.4, 4.2), 200 * 16, 140 * 16)
    elif nombre == "cara":
        p.drawEllipse(QPointF(0, 0), 7, 7)
        p.setBrush(QColor(color))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(-2.6, -1.5), 1.1, 1.3)
        p.drawEllipse(QPointF(2.6, -1.5), 1.1, 1.3)
        p.setPen(lapiz(color, 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(-3.4, -1.6, 6.8, 5.6), 200 * 16, 140 * 16)
    elif nombre == "isla":  # la pastilla, con sus dos ojitos
        p.drawRoundedRect(QRectF(-8, -4.5, 16, 9), 4.5, 4.5)
        p.setBrush(QColor(color))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(-3, 0), 1.2, 1.4)
        p.drawEllipse(QPointF(3, 0), 1.2, 1.4)
    elif nombre == "rama":  # el tronco y una rama que sale de él
        p.drawLine(QPointF(-3.5, -7), QPointF(-3.5, 7))
        curva = QPainterPath(QPointF(-3.5, 3.5))
        curva.cubicTo(QPointF(-3.5, -1), QPointF(4, 1), QPointF(4, -3.2))
        p.drawPath(curva)
        p.setBrush(QColor(color))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(4, -4.4), 2.1, 2.1)
        p.drawEllipse(QPointF(-3.5, 7), 1.6, 1.6)
    elif nombre == "globo":  # el globito del cartel
        forma = QPainterPath()
        forma.addRoundedRect(QRectF(-7.5, -6.5, 15, 10.5), 3.5, 3.5)
        p.drawPath(forma)
        p.drawPolyline([QPointF(-3.2, 4), QPointF(-4.6, 7.4), QPointF(0, 4)])
    elif nombre == "bicho":
        p.drawEllipse(QRectF(-4, -3.4, 8, 10.4))
        p.drawArc(QRectF(-2.6, -6.4, 5.2, 6), 10 * 16, 160 * 16)  # la cabeza
        p.drawLine(QPointF(0, -3.4), QPointF(0, 7))
        for lado in (-1, 1):  # las patitas
            p.drawPolyline([QPointF(3.8 * lado, -0.6), QPointF(6 * lado, -1.6), QPointF(6.6 * lado, -3.6)])
            p.drawLine(QPointF(4 * lado, 1.8), QPointF(7.2 * lado, 1.8))
            p.drawPolyline([QPointF(3.6 * lado, 4.2), QPointF(5.8 * lado, 5.2), QPointF(6.4 * lado, 7.2)])
    elif nombre == "lamparita":
        forma = QPainterPath(QPointF(-2.4, 3.4))
        forma.cubicTo(-2.4, 1.4, -5, 0.6, -5, -2.4)
        forma.cubicTo(-5, -5.4, -2.8, -7.4, 0, -7.4)
        forma.cubicTo(2.8, -7.4, 5, -5.4, 5, -2.4)
        forma.cubicTo(5, 0.6, 2.4, 1.4, 2.4, 3.4)
        forma.closeSubpath()
        p.drawPath(forma)
        p.drawLine(QPointF(-1.6, 6.4), QPointF(1.6, 6.4))
    elif nombre == "medidor":
        p.drawArc(QRectF(-7.5, -6, 15, 15), 0, 180 * 16)
        p.drawLine(QPointF(0, 1.5), QPointF(3.6, -3.2))
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(0, 1.5), 1.2, 1.2)
    else:  # engranaje
        import math
        for i in range(8):
            a = i * math.pi / 4
            p.drawLine(QPointF(5.2 * math.cos(a), 5.2 * math.sin(a)), QPointF(7.4 * math.cos(a), 7.4 * math.sin(a)))
        p.drawEllipse(QPointF(0, 0), 5, 5)
        p.drawEllipse(QPointF(0, 0), 1.9, 1.9)
    p.restore()


class Enlace(QAbstractButton):
    """Un renglón de la barra lateral que se abre en el navegador. Es más chico y apagado que las secciones, para
    que no compita con ellas; al pasarle por encima se aclara y asoma la flechita de "sale de la app"."""

    ALTO = 28

    def __init__(self, texto: str, icono: str):
        super().__init__()
        self.setText(texto)
        self.icono = icono
        self.letra = fuente(12.5)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # con Tab, no al hacer clic
        self.brillo = Resorte(self, 0.0, 0.16, 1.0, al_paso=lambda _: self.update())

    def enterEvent(self, evento) -> None:
        self.brillo.ir_a(1.0)

    def leaveEvent(self, evento) -> None:
        self.brillo.ir_a(0.0)

    def paintEvent(self, evento) -> None:
        brillo = min(1.0, max(0.0, self.brillo.x))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(C["texto"], (0.10 if self.isDown() else 0.06) * brillo))
        p.drawRoundedRect(r, 9, 9)
        color = mezcla(C["suave"], C["texto"], 0.7 * brillo)
        p.save()
        p.translate(r.left() + 20, r.center().y())
        p.scale(0.86, 0.86)
        pintar_icono(p, self.icono, QPointF(0, 0), color)
        p.restore()
        p.setFont(self.letra)
        p.setPen(QColor(color))
        p.drawText(r.adjusted(42, 0, -26, 0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                   p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(r.width() - 68)))
        if brillo > 0.01:
            p.setOpacity(brillo)
            p.setPen(lapiz(color, 1.4))
            x, y = r.right() - 15, r.center().y()
            p.drawLine(QPointF(x - 3, y + 3), QPointF(x + 3, y - 3))
            p.drawPolyline([QPointF(x - 1.6, y - 3), QPointF(x + 3, y - 3), QPointF(x + 3, y + 1.6)])
            p.setOpacity(1)
        if self.hasFocus():
            p.setPen(QPen(con_alfa(C["acento"], 0.5), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 9, 9)


class Navegacion(QWidget):
    """Las secciones de la barra lateral. La marca de la elegida se desliza hasta la nueva (y el ícono de
    cada una se enciende a medida que la marca le pasa por encima); la última sección va abajo de todo, con los
    enlaces a GitHub justo arriba."""

    elegido = pyqtSignal(int)
    ALTO, ALTO_MIN, SEPARACION = 36, 30, 2

    def __init__(self, items: list[tuple[str, str]], abajo: int = 1, enlaces: tuple[Enlace, ...] = ()):
        super().__init__()
        self.items, self.abajo = items, abajo  # (texto, ícono)
        self.enlaces = enlaces
        for enlace in enlaces:
            enlace.setParent(self)
            enlace.installEventFilter(self)
        self.actual, self.encima = 0, -1
        self.letra = fuente(13.5, QFont.Weight.Medium)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        # Con poco lugar las filas se achican hasta ALTO_MIN (laptops con zoom): la ventana entra igual.
        self.setMinimumHeight(len(items) * (self.ALTO_MIN + self.SEPARACION) + 24)
        self.marca = Resorte(self, 0.0, 0.38, 0.84, al_paso=lambda _: self.update())
        self.brillo = [Resorte(self, 0.0, 0.16, 1.0, al_paso=lambda _: self.update()) for _ in items]

    @property
    def alto_enlaces(self) -> int:
        """Lo que ocupan los enlaces, con el aire que los separa de abajo. 0 si no entran: en una ventana muy bajita
        se esconden, para que no obliguen a hacerla más alta."""
        alto = len(self.enlaces) * Enlace.ALTO + 8
        return alto if self.enlaces and self.height() >= self.minimumHeight() + alto else 0

    @property
    def alto(self) -> float:
        """El alto de cada sección: ALTO si hay lugar; si no, lo que entre (nunca menos de ALTO_MIN)."""
        libre = self.height() - 24 - self.alto_enlaces
        return max(self.ALTO_MIN, min(self.ALTO, libre / max(1, len(self.items)) - self.SEPARACION))

    def rect_item(self, i: int) -> QRectF:
        n, paso = len(self.items), self.alto + self.SEPARACION
        y = i * paso if i < n - self.abajo else self.height() - (n - i) * paso + self.SEPARACION
        return QRectF(0, y, self.width(), self.alto)

    def elegir(self, i: int, animar: bool = True) -> None:
        self.actual = i
        y = self.rect_item(i).top()
        self.marca.ir_a(y) if animar and self.isVisible() else self.marca.fijar(y)
        self.update()

    def indice_en(self, pos) -> int:
        return next((i for i in range(len(self.items)) if self.rect_item(i).contains(QPointF(pos))), -1)

    def tocar(self, i: int) -> None:
        if 0 <= i < len(self.items) and i != self.actual:
            self.elegir(i)
            self.elegido.emit(i)

    def mousePressEvent(self, evento) -> None:
        i = self.indice_en(evento.position())
        if i < 0:
            return evento.ignore()
        self.tocar(i)

    def mouseMoveEvent(self, evento) -> None:
        self.encima = self.indice_en(evento.position())
        self.setCursor(Qt.CursorShape.PointingHandCursor if self.encima >= 0 else Qt.CursorShape.ArrowCursor)
        for i, brillo in enumerate(self.brillo):
            brillo.ir_a(1.0 if i == self.encima else 0.0)

    def leaveEvent(self, evento) -> None:
        self.encima = -1
        for brillo in self.brillo:
            brillo.ir_a(0.0)

    def eventFilter(self, objeto, evento) -> bool:
        if evento.type() == QEvent.Type.Enter:  # al pasar a un enlace, Qt no avisa que el mouse dejó la sección
            self.leaveEvent(evento)
        return super().eventFilter(objeto, evento)

    def keyPressEvent(self, evento) -> None:
        paso = {Qt.Key.Key_Up: -1, Qt.Key.Key_Down: 1}.get(evento.key())
        if paso is None:
            return super().keyPressEvent(evento)
        self.tocar(self.actual + paso)

    def resizeEvent(self, evento) -> None:
        if not self.marca.moviendose:
            self.marca.fijar(self.rect_item(self.actual).top())
        alto = self.alto_enlaces
        y = round(self.rect_item(len(self.items) - self.abajo).top()) - alto
        for i, enlace in enumerate(self.enlaces):
            enlace.setVisible(alto > 0)
            enlace.setGeometry(0, y + i * Enlace.ALTO, self.width(), Enlace.ALTO)

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(self.letra)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(con_alfa(C["acento"], 0.17))
        p.drawRoundedRect(QRectF(0, self.marca.x, self.width(), self.alto), 9, 9)
        for i, (texto, icono) in enumerate(self.items):
            r = self.rect_item(i)
            brillo = self.brillo[i].x
            if i != self.actual and brillo > 0.01:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(con_alfa(C["texto"], 0.06 * brillo))
                p.drawRoundedRect(r, 9, 9)
            cerca = max(0.0, 1 - abs(self.marca.x - r.top()) / self.alto)
            pintar_icono(p, icono, QPointF(r.left() + 20, r.center().y()), mezcla(C["suave"], C["acento"], cerca))
            p.setPen(mezcla(C["suave"], C["texto"], max(cerca, 0.7 * brillo)))
            p.drawText(r.adjusted(42, 0, -8, 0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), texto)
        if self.hasFocus():
            p.setPen(QPen(con_alfa(C["acento"], 0.5), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(self.rect_item(self.actual).adjusted(0.5, 0.5, -0.5, -0.5), 9, 9)


class Lateral(QWidget):
    """La barra lateral: un panel que flota sobre la ventana, separado de los bordes y con las esquinas bien
    redondas (como las de iPadOS). De vidrio deja pasar más de lo de atrás que el contenido y tiene el canto
    de arriba iluminado; sin vidrio es un panel apenas más claro que la ventana."""

    AIRE = 8  # lo que la separa de los bordes de la ventana

    def forma(self) -> QPainterPath:
        camino = QPainterPath()
        camino.addRoundedRect(QRectF(self.rect()).adjusted(self.AIRE + 0.5, self.AIRE + 0.5, -self.AIRE - 0.5,
                                                           -self.AIRE - 0.5), 20, 20)
        return camino

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        forma = self.forma()
        base = mezcla(C["fondo"], C["panel"], 0.6)
        if not paneles.VIDRIO:
            p.fillPath(forma, base)
            p.strokePath(forma, QPen(con_alfa(C["borde"], 0.7), 1))
            return
        r = forma.boundingRect()
        p.fillPath(forma, con_alfa(mezcla(base, C["texto"], 0.04), 0.82))
        brillo = QLinearGradient(0, r.top(), 0, r.top() + 120)
        brillo.setColorAt(0.0, con_alfa(C["texto"], 0.07))
        brillo.setColorAt(1.0, con_alfa(C["texto"], 0.0))
        p.fillPath(forma, QBrush(brillo))
        borde = QLinearGradient(0, r.top(), 0, r.bottom())
        borde.setColorAt(0.0, con_alfa(C["texto"], 0.34))
        borde.setColorAt(0.08, con_alfa(C["texto"], 0.10))
        borde.setColorAt(1.0, con_alfa(C["texto"], 0.14))
        p.strokePath(forma, QPen(QBrush(borde), 1))


class TextoSuave(QWidget):
    """Un texto que, al cambiar, se funde con el anterior y se corre apenas hacia arriba o hacia abajo. Con
    renglones=2, el que no entra en uno sigue abajo (y crece solo mientras hace falta)."""

    def __init__(self, px: float, peso: QFont.Weight = QFont.Weight.Normal, color: str = "texto", renglones: int = 1):
        super().__init__()
        self.renglones = renglones
        self.texto = self.viejo = ""
        self.direccion, self.color = 0, color
        self.letra = fuente(px, peso)
        self.setFixedHeight(QFontMetrics(self.letra).height() + 6)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.cambio = Resorte(self, 1.0, 0.32, 1.0, al_paso=lambda _: self.update())

    def setText(self, texto: str, direccion: int = 0, animar: bool = True) -> None:
        if texto == self.texto:
            return
        self.viejo, self.texto, self.direccion = self.texto, texto, direccion
        animar = animar and self.isVisible() and bool(self.viejo)
        alto = self.height()
        self.setToolTip("")
        self.medir()
        if self.height() < alto:  # el de antes ocupaba dos renglones: en uno se vería cortado mientras se funde
            self.viejo = ""
        if animar:
            self.cambio.ir_a(1.0, desde=0.0)
        else:
            self.cambio.fijar(1.0)

    def medir(self) -> None:
        """Si no entra a lo ancho: el texto entero en el globo y, si puede, otro renglón."""
        fm = QFontMetrics(self.letra)
        largo = fm.horizontalAdvance(self.texto) > self.width()
        if self.toolTip() in ("", self.texto):  # (sin pisar uno puesto a mano)
            self.setToolTip(self.texto if largo else "")
        if self.renglones > 1:
            self.setFixedHeight(fm.height() * (self.renglones if largo else 1) + 6)

    def resizeEvent(self, evento) -> None:
        if evento.size().width() != evento.oldSize().width():
            self.medir()

    def text(self) -> str:
        return self.texto

    def sizeHint(self) -> QSize:
        return QSize(QFontMetrics(self.letra).horizontalAdvance(self.texto) + 4, self.height())

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        k = min(1.0, max(0.0, self.cambio.x))
        p.setFont(self.letra)
        fm = QFontMetrics(self.letra)
        p.setPen(QColor(C[self.color]))
        alineado = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        for texto, alfa, dy in ((self.viejo, max(0.0, 1 - k * 1.8), -self.direccion * 7 * k),
                                (self.texto, k, self.direccion * 9 * (1 - k))):
            if texto and alfa > 0:
                p.setOpacity(alfa)
                if self.renglones > 1 and self.height() >= 2 * fm.height():  # (corta entre palabras: se pierde un poco)
                    p.drawText(QRectF(0, dy, self.width(), self.height()), alineado | int(Qt.TextFlag.TextWordWrap),
                               fm.elidedText(texto, Qt.TextElideMode.ElideRight, int(self.width() * 1.7)))
                else:
                    p.drawText(QRectF(0, dy, self.width(), self.height()), alineado,
                               fm.elidedText(texto, Qt.TextElideMode.ElideRight, self.width()))


class BotonInfo(QAbstractButton):
    """La "i" en un circulito: la explicación larga queda escondida y aparece al pasar el mouse o al tocarla."""

    def __init__(self, texto: str):
        super().__init__()
        self.setFixedSize(16, 16)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(f"<p style='margin:2px'>{html.escape(texto)}</p>")  # con etiquetas, el globo corta líneas
        self.clicked.connect(lambda: QToolTip.showText(self.mapToGlobal(QPoint(0, self.height() + 4)),
                                                       self.toolTip(), self))

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(C["acento"] if self.underMouse() else C["suave"])
        p.setPen(QPen(color, 1.2))
        p.drawEllipse(QPointF(8, 8), 6.6, 6.6)
        p.setPen(lapiz(color, 1.5))
        p.drawLine(QPointF(8, 7.2), QPointF(8, 11))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawEllipse(QPointF(8, 4.9), 0.95, 0.95)

    def enterEvent(self, evento) -> None:
        self.update()

    def leaveEvent(self, evento) -> None:
        self.update()


class Etiqueta(QLabel):
    """Texto que corta línea solo si no entra: pide el ancho de su texto en una línea (un QLabel con
    wordWrap pide mucho menos y termina partiéndose aunque sobre lugar)."""

    def sizeHint(self) -> QSize:
        alto = super().sizeHint().height()
        return QSize(QFontMetrics(self.font()).horizontalAdvance(self.text()) + 4, alto)

    def minimumSizeHint(self) -> QSize:
        return QSize(min(90, self.sizeHint().width()), super().minimumSizeHint().height())


class Fila(QWidget):
    """Una fila de ajustes: el texto (y su "i") a la izquierda y los controles a la derecha; con debajo=True,
    los controles van en una segunda línea. Desactivar la fila apaga también su texto."""

    def __init__(self, texto: str = "", *controles, detalle: str = "", info: str = "", debajo: bool = False,
                 alto: int = 46):
        super().__init__()
        self.setMinimumHeight(alto)
        # Con la fila como padre desde el vamos: un widget sin padre al que se le pide mostrarse aparece un
        # instante como ventanita suelta (se veían parpadear al abrir los ajustes).
        self.etiqueta = Etiqueta(t(texto), self, wordWrap=True)
        self.etiqueta.setVisible(bool(texto))
        cabeza = QHBoxLayout()
        cabeza.setSpacing(6)
        cabeza.addWidget(self.etiqueta, 0 if info else 1)
        if info:
            cabeza.addWidget(BotonInfo(t(info)), 0, Qt.AlignmentFlag.AlignVCenter)
            cabeza.addStretch(1)
        self.textos = QVBoxLayout()
        self.textos.setSpacing(1)
        self.textos.addStretch(1)
        self.textos.addLayout(cabeza)
        if texto or not detalle:
            self.detalle = Etiqueta(detalle, self, objectName="detalle", wordWrap=True)
            self.detalle.setVisible(bool(detalle))
            self.textos.addWidget(self.detalle)
        else:  # solo un texto chico: va en el lugar del título
            self.detalle = self.etiqueta
            self.etiqueta.setObjectName("detalle")
            self.etiqueta.setText(detalle.strip())
        self.textos.addStretch(1)
        self.controles = QHBoxLayout()
        self.controles.setSpacing(8)
        con_barra = any(isinstance(c, QSlider) for c in controles)
        for control in controles:
            if isinstance(control, QPushButton):  # un botón no se estira a costa del texto
                control.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            self.controles.addWidget(control, 1 if isinstance(control, QSlider) else 0)
        if debajo:
            caja = QVBoxLayout(self)
            caja.setContentsMargins(16, 10, 14, 10)
            caja.setSpacing(6)
            caja.addLayout(self.textos)
            caja.addLayout(self.controles)
        else:
            caja = QHBoxLayout(self)
            caja.setContentsMargins(16, 6, 14, 6)
            caja.setSpacing(12)
            caja.addLayout(self.textos, 2 if con_barra else 1)
            caja.addLayout(self.controles, 3 if con_barra else 0)


class Filas(QWidget):
    """Filas una debajo de otra, separadas por una línea finita que no llega a los bordes (como en iOS)."""

    def __init__(self, linea_arriba: bool = False):
        super().__init__()
        self.linea_arriba = linea_arriba
        self.caja = QVBoxLayout(self)
        self.caja.setContentsMargins(0, 0, 0, 0)
        self.caja.setSpacing(0)

    def agregar(self, widget: QWidget) -> QWidget:
        self.caja.addWidget(widget)
        return widget

    def pintar_fondo(self, p: QPainter) -> None:
        pass

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.pintar_fondo(p)
        visibles = [w for w in (self.caja.itemAt(i).widget() for i in range(self.caja.count()))
                    if w is not None and not w.isHidden() and w.height() > 0]
        alturas = [w.geometry().bottom() + 1 for w in visibles[:-1]]
        if self.linea_arriba and visibles:
            alturas.insert(0, 0)
        p.setPen(QPen(con_alfa(C["borde"], 0.75), 1))
        for y in alturas:
            p.drawLine(QPointF(16, y + 0.5), QPointF(self.width() - 16, y + 0.5))


class Grupo(Filas):
    """Una tarjeta redondeada con filas adentro."""

    RADIO = 16

    def pintar_fondo(self, p: QPainter) -> None:
        paneles.pintar_tarjeta(p, self.rect(), self.RADIO)


class Plegable(QWidget):
    """Filas que se abren y se cierran deslizándose: la altura sigue a un resorte y las filas aparecen y se
    van con un fundido (moviéndose apenas 8 px), como al abrir una sección en los ajustes de macOS."""

    def __init__(self, abierto: bool = False, al_mover=None):
        super().__init__()
        self.filas = Filas(linea_arriba=True)
        self.filas.setParent(self)
        self.abierto, self.al_mover, self.n = abierto, al_mover, 0
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        # Dos resortes: la altura, y la opacidad de las filas, que sigue a la altura con su propia inercia
        # (si dependiera directo de la altura, al darse vuelta a mitad de camino cambiaría de golpe).
        self.opacidad = Resorte(self, 1.0 if abierto else 0.0, 0.16, 1.0, al_paso=self.pintar_filas)
        self.apertura = Resorte(self, 1.0 if abierto else 0.0, 0.32 if abierto else 0.4, 1.0, al_paso=self.ubicar)
        self.ubicar()

    @property
    def alfa(self) -> float:
        return min(1.0, max(0.0, self.opacidad.x))

    def agregar(self, widget: QWidget) -> QWidget:
        self.filas.agregar(widget)
        self.ubicar()
        return widget

    def natural(self) -> int:
        caja = self.filas.caja
        ancho = max(self.width(), 200)
        return caja.totalHeightForWidth(ancho) if caja.hasHeightForWidth() else self.filas.sizeHint().height()

    def ubicar(self, _=None, ya: bool = True) -> None:
        """ya: acomodar también la página, sin esperar a la vuelta siguiente."""
        self.n = self.natural()
        k = min(1.0, max(0.0, self.apertura.x))  # si el resorte se pasa un poquito, no queda un hueco
        alto = round(self.n * k)
        if alto != self.height():
            self.setFixedHeight(alto)
            if ya and self.isVisible():
                # La página tiene que crecer en este mismo cuadro: si espera a la vuelta siguiente, Qt aprieta
                # las tarjetas de arriba para hacerle lugar y las suelta después, y la pantalla tiembla.
                for _ in range(8):
                    QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest.value)
        # La coreografía de Apple: al abrir, primero se hace lugar y las filas aparecen en la segunda mitad,
        # bajando apenas; al cerrar, las filas se desvanecen enseguida (subiendo apenas) y después se cierra
        # el hueco. Así nunca se ven filas cortadas a medio camino.
        def suave(x: float) -> float:  # una S: arranca y termina sin pendiente
            x = min(1.0, max(0.0, x))
            return x * x * (3 - 2 * x)
        destino = suave((k - 0.25) / 0.75) if self.abierto else suave((k - 0.4) / 0.6)
        if self.isVisible() and (self.apertura.moviendose or self.opacidad.moviendose):
            self.opacidad.ir_a(destino)  # la sigue con inercia: nunca salta
        else:
            self.opacidad.fijar(destino)
        self.pintar_filas()
        if self.al_mover:
            self.al_mover(k)
        if self.parentWidget():
            self.parentWidget().update()  # sus líneas separadoras

    def pintar_filas(self, _=None) -> None:
        alfa = self.alfa
        self.filas.setGeometry(0, -round((1 - alfa) * 8), self.width(), self.n)
        # Invisibles (o sin lugar): ocultas, así no se ven sin fundido ni reciben el foco con Tab.
        self.filas.setVisible(self.height() > 0 and alfa > 0.001)
        if 0.001 < alfa < 0.999:
            efecto = self.filas.graphicsEffect()
            if efecto is None:
                efecto = QGraphicsOpacityEffect(self.filas)
                self.filas.setGraphicsEffect(efecto)
            efecto.setOpacity(alfa)
        elif self.filas.graphicsEffect() is not None:  # quieta: sin efecto (es más liviano y más nítido)
            self.filas.setGraphicsEffect(None)

    def abrir(self, si: bool, animar: bool = True) -> None:
        if si != self.abierto:  # cerrar es un poco más rápido que abrir, como en iOS
            self.apertura.configurar(0.4 if si else 0.32, 1.0)
        self.abierto = si
        destino = 1.0 if si else 0.0
        self.apertura.ir_a(destino) if animar and self.isVisible() else self.apertura.fijar(destino)

    def resizeEvent(self, evento) -> None:
        if not self.apertura.moviendose:
            # La página se está acomodando ahora mismo: volver a acomodarla acá adentro dejaba corridas las filas de
            # abajo. Qt la repasa enseguida, ya con el alto nuevo.
            self.ubicar(ya=False)


class CabeceraDesplegable(QAbstractButton):
    """El título de una sección que se despliega: la flechita gira mientras se abre."""

    SIGUE = False  # si abajo siempre hay otra fila de la misma tarjeta

    def __init__(self, texto: str):
        super().__init__()
        self.texto, self.resumen, self.giro = texto, "", 0.0
        self.dibujo: QPixmap | None = None  # va a la izquierda del resumen
        self.setMinimumHeight(48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.letra, self.letra_resumen = fuente(13, QFont.Weight.DemiBold), fuente(12)

    def girar(self, k: float) -> None:
        self.giro = k
        self.update()

    def poner_resumen(self, texto: str) -> None:
        if texto != self.resumen:
            self.resumen = texto
            self.update()

    def sizeHint(self) -> QSize:
        return QSize(200, 48)

    def forma_resaltada(self) -> QPainterPath:
        """El botón entero, con las esquinas de su tarjeta. Abierta, lo de abajo sigue con las filas: esas dos
        se enderezan a medida que se despliega."""
        sigue = 1.0 if self.SIGUE else min(1.0, max(0.0, self.giro))
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5 * (1 - sigue))
        arriba, abajo = Grupo.RADIO, Grupo.RADIO * (1 - sigue)
        forma = QPainterPath(QPointF(r.left() + arriba, r.top()))
        forma.lineTo(r.right() - arriba, r.top())
        forma.arcTo(QRectF(r.right() - 2 * arriba, r.top(), 2 * arriba, 2 * arriba), 90, -90)
        forma.lineTo(r.right(), r.bottom() - abajo)
        forma.arcTo(QRectF(r.right() - 2 * abajo, r.bottom() - 2 * abajo, 2 * abajo, 2 * abajo), 0, -90)
        forma.lineTo(r.left() + abajo, r.bottom())
        forma.arcTo(QRectF(r.left(), r.bottom() - 2 * abajo, 2 * abajo, 2 * abajo), 270, -90)
        forma.lineTo(r.left(), r.top() + arriba)
        forma.arcTo(QRectF(r.left(), r.top(), 2 * arriba, 2 * arriba), 180, -90)
        forma.closeSubpath()
        return forma

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        if self.underMouse():
            p.fillPath(self.forma_resaltada(), con_alfa(C["texto"], 0.06))
        p.setFont(self.letra)
        p.setPen(QColor(C["texto"]))
        centrado = Qt.AlignmentFlag.AlignVCenter
        p.drawText(r.adjusted(16, 0, -40, 0), int(Qt.AlignmentFlag.AlignLeft | centrado), self.texto)
        if self.resumen:
            p.setFont(self.letra_resumen)
            p.setPen(QColor(C["suave"]))
            p.drawText(r.adjusted(16, 0, -40, 0), int(Qt.AlignmentFlag.AlignRight | centrado), self.resumen)
            if self.dibujo:
                lado = self.dibujo.deviceIndependentSize()
                x = r.right() - 40 - p.fontMetrics().horizontalAdvance(self.resumen) - 8 - lado.width()
                p.drawPixmap(QPointF(x, r.center().y() - lado.height() / 2), self.dibujo)
        p.translate(r.right() - 22, r.center().y())
        p.rotate(90 * self.giro)
        p.setPen(lapiz(C["suave"], 1.7))
        p.drawPolyline([QPointF(-2.5, -4.5), QPointF(2.5, 0), QPointF(-2.5, 4.5)])

    def enterEvent(self, evento) -> None:
        self.update()

    def leaveEvent(self, evento) -> None:
        self.update()


class RenglonIdioma(CabeceraDesplegable):
    """La fila Idioma: dice el elegido, con su banderita, y al tocarla se abren todos ahí mismo."""

    SIGUE = True  # abajo va el Tema

    def __init__(self):
        super().__init__(t("Idioma"))
        self.letra = self.letra_resumen = fuente(13)

    def mostrar(self, idioma: str) -> None:
        self.dibujo = bandera(idioma, self.devicePixelRatioF())
        self.setAccessibleName(idiomas.rotulo(self.texto, idiomas.IDIOMAS[idioma]))
        self.poner_resumen(idiomas.IDIOMAS[idioma])


class RejillaIdiomas(QWidget):
    """Todos los idiomas, cada uno con su banderita y su nombre, en columnas parejas: al sumar uno crece para
    abajo y nunca a lo ancho. La pastilla y el naranja se funden del elegido de antes al nuevo."""

    elegido = pyqtSignal(str)
    ALTO, ENTRE = 34, 6  # una pastilla, y lo que la separa de las de al lado
    MARGENES = (16, 8, 14, 12)
    TEXTO = 42           # dónde empieza el nombre: después de la banderita

    def __init__(self, actual: str):
        super().__init__()
        self.claves, self.textos = list(idiomas.IDIOMAS), list(idiomas.IDIOMAS.values())
        self.actual = self.antes = actual
        self.encima, self.foco, self.foco_teclado = -1, self.claves.index(actual), False
        self.letra = fuente(13, QFont.Weight.Medium)
        self.banderas = [bandera(clave, self.devicePixelRatioF()) for clave in self.claves]
        self.cambio = Resorte(self, 1.0, 0.24, 1.0, al_paso=lambda _: self.update())
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(t("Idioma"))
        medidas = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        medidas.setHeightForWidth(True)
        self.setSizePolicy(medidas)

    def minimo(self) -> int:
        """Lo más angosta que puede ser una columna sin cortar ningún nombre."""
        fm = QFontMetrics(self.letra)
        return max(130, self.TEXTO + max(fm.horizontalAdvance(texto) for texto in self.textos) + 14)

    def columnas(self, ancho: int) -> int:
        util = ancho - self.MARGENES[0] - self.MARGENES[2]
        return max(1, min(len(self.claves), (util + self.ENTRE) // (self.minimo() + self.ENTRE)))

    def heightForWidth(self, ancho: int) -> int:
        renglones = math.ceil(len(self.claves) / self.columnas(ancho))
        return self.MARGENES[1] + renglones * (self.ALTO + self.ENTRE) - self.ENTRE + self.MARGENES[3]

    def minimumSizeHint(self) -> QSize:
        return QSize(self.MARGENES[0] + self.minimo() + self.MARGENES[2], self.ALTO)

    def sizeHint(self) -> QSize:
        ancho = self.MARGENES[0] + 3 * (self.minimo() + self.ENTRE) - self.ENTRE + self.MARGENES[2]
        return QSize(ancho, self.heightForWidth(ancho))

    def rects(self) -> list[QRectF]:
        n = self.columnas(self.width())
        izq, arriba, der, _ = self.MARGENES
        ancho = (self.width() - izq - der - self.ENTRE * (n - 1)) / n
        return [QRectF(izq + (i % n) * (ancho + self.ENTRE), arriba + (i // n) * (self.ALTO + self.ENTRE), ancho, self.ALTO)
                for i in range(len(self.claves))]

    def indice_en(self, pos) -> int:
        return next((i for i, r in enumerate(self.rects()) if r.contains(QPointF(pos))), -1)

    def tocar(self, i: int) -> None:
        """Elige uno. Tocar el que ya está también avisa: es la manera de cerrar sin cambiar nada."""
        if not 0 <= i < len(self.claves):
            return
        self.foco = i
        if self.claves[i] != self.actual:
            self.antes, self.actual = self.actual, self.claves[i]
            self.cambio.ir_a(1.0, desde=0.0)
        self.update()
        self.elegido.emit(self.actual)

    def mousePressEvent(self, evento) -> None:
        self.foco_teclado = False
        if evento.button() == Qt.MouseButton.LeftButton:
            self.tocar(self.indice_en(evento.position()))

    def mouseMoveEvent(self, evento) -> None:
        encima = self.indice_en(evento.position())
        if encima != self.encima:
            self.encima = encima
            self.setCursor(Qt.CursorShape.PointingHandCursor if encima >= 0 else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, evento) -> None:
        self.encima = -1
        self.update()

    def keyPressEvent(self, evento) -> None:
        """Las flechas solo mueven el contorno: se elige con Enter o Espacio (elegir rearma la ventana)."""
        if evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            return self.tocar(self.foco)
        n = self.columnas(self.width())
        paso = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: -n, Qt.Key.Key_Down: n}.get(evento.key())
        if paso is None:
            return super().keyPressEvent(evento)
        self.foco_teclado = True
        if 0 <= self.foco + paso < len(self.claves):
            self.foco += paso
        self.update()

    def focusInEvent(self, evento) -> None:
        self.foco_teclado = evento.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(evento)
        self.update()

    def focusOutEvent(self, evento) -> None:
        self.foco_teclado = False
        super().focusOutEvent(evento)
        self.update()

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setFont(self.letra)
        claro = QColor(C["fondo"]).lightness() > 140
        llega = min(1.0, max(0.0, self.cambio.x))
        for i, (clave, texto, foto, r) in enumerate(zip(self.claves, self.textos, self.banderas, self.rects())):
            k = llega if clave == self.actual else 1.0 - llega if clave == self.antes else 0.0
            radio = r.height() / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(con_alfa(C["texto"], 0.09 if i == self.encima else 0.04))
            p.drawRoundedRect(r, radio, radio)
            if k > 0:
                # (en el claro, teñida: blanca no se despega de la tarjeta)
                p.setBrush(con_alfa(C["acento"], 0.16 * k) if claro else con_alfa(mezcla(C["campo"], C["texto"], 0.17), k))
                p.drawRoundedRect(r, radio, radio)
            p.drawPixmap(QPointF(r.left() + 12, r.center().y() - foto.deviceIndependentSize().height() / 2), foto)
            p.setPen(mezcla(C["suave"], C["acento"], k))
            p.drawText(r.adjusted(self.TEXTO, 0, 0, 0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), texto)
            if self.hasFocus() and self.foco_teclado and i == self.foco:
                p.setPen(QPen(con_alfa(C["acento"], 0.6), 1))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radio, radio)


class Desplegable(Grupo):
    """Una tarjeta que muestra solo su título hasta que se la toca."""

    def __init__(self, titulo: str):
        super().__init__()
        self.cabecera = CabeceraDesplegable(t(titulo))
        self.plegable = Plegable(False, al_mover=self.al_mover)
        self.abierto_en = 0.0  # cuándo se tocó para abrir: si después la persona desplaza, manda ella
        self.cabecera.clicked.connect(self.alternar)
        self.agregar(self.cabecera)
        self.agregar(self.plegable)

    def agregar_fila(self, widget: QWidget) -> QWidget:
        return self.plegable.agregar(widget)

    def alternar(self) -> None:
        self.abierto_en = time.monotonic()
        self.plegable.abrir(not self.plegable.abierto)

    def al_mover(self, k: float) -> None:
        self.cabecera.girar(k)
        plegable = getattr(self, "plegable", None)  # (el Plegable ya llama al nacer, antes de quedar guardado)
        if plegable is not None and plegable.abierto and plegable.apertura.moviendose:
            self.mostrar_entero()

    def mostrar_entero(self) -> None:
        """Mientras se abre, la página acompaña: si lo que aparece queda por debajo de lo visible, se desplaza
        lo justo para mostrarlo (sin esconder nunca el título, por si es más alto que la ventana)."""
        area = self.parentWidget()
        while area is not None and not isinstance(area, ScrollSuave):
            area = area.parentWidget()
        if area is None or area.widget() is None:
            return
        if area.ultimo_gesto > self.abierto_en or area.verticalScrollBar().isSliderDown():
            return  # la persona movió la página mientras se abría: no se la discutimos
        barra, alto_visible = area.verticalScrollBar(), area.viewport().height()
        arriba = self.mapTo(area.widget(), QPoint(0, 0)).y()
        falta = arriba + self.height() + 16 - (barra.value() + alto_visible)
        if falta <= 0:
            return
        destino = min(barra.value() + falta, arriba - 8, barra.maximum())
        if destino > barra.value() and (not area.rueda.moviendose or destino > area.rueda.objetivo):
            if not area.rueda.moviendose:
                area.rueda.x = barra.value()
            area.rueda.ir_a(destino)  # con el mismo resorte que la ruedita: acompaña, no salta


class TablaEventos(QWidget):
    """Una fila por cada aviso con lo que hace en la pantalla y qué sonido usa.
    La fila elegida (la que se ve en la vista previa) tiene una marca que se desliza de una a otra."""

    elegido = pyqtSignal(str)
    COLUMNA, SONIDO = 66, 182

    def __init__(self, nombres_sonido: dict[str, str]):
        super().__init__()
        caja = QVBoxLayout(self)
        caja.setContentsMargins(6, 2, 6, 6)
        caja.setSpacing(0)
        cabecera = QHBoxLayout()
        cabecera.setContentsMargins(34, 8, 8, 2)
        cabecera.setSpacing(0)
        cabecera.addStretch(1)
        self.cabeceras = {}
        for clave, texto, ancho in (("pantalla", "Pantalla", self.COLUMNA), ("sonido", "Sonido", self.SONIDO)):
            etiqueta = QLabel(t(texto), objectName="columna", alignment=Qt.AlignmentFlag.AlignCenter)
            etiqueta.setFixedWidth(ancho)
            self.cabeceras[clave] = etiqueta
            cabecera.addWidget(etiqueta)
        caja.addLayout(cabecera)
        self.filas, self.pantalla, self.sonido, self.escuchar = {}, {}, {}, {}
        for estado in ESTADOS_ORDEN:
            fila_evento = QWidget()
            fila_evento.setMinimumHeight(44)
            fila_evento.setCursor(Qt.CursorShape.PointingHandCursor)
            linea = QHBoxLayout(fila_evento)
            linea.setContentsMargins(34, 3, 8, 3)
            linea.setSpacing(0)
            linea.addWidget(QLabel(t(NOMBRES_ESTADO[estado])), 1)
            self.pantalla[estado] = Interruptor()
            linea.addWidget(self.celda(self.pantalla[estado], self.COLUMNA))
            combo = QComboBox()
            for clave, nombre in nombres_sonido.items():
                combo.addItem(nombre, clave)
            self.sonido[estado], self.escuchar[estado] = combo, BotonEscuchar()
            sonido = QWidget()
            sonido.setFixedWidth(self.SONIDO)
            fila_sonido = QHBoxLayout(sonido)
            fila_sonido.setContentsMargins(6, 0, 0, 0)
            fila_sonido.setSpacing(6)
            fila_sonido.addWidget(combo, 1)
            fila_sonido.addWidget(self.escuchar[estado])
            linea.addWidget(sonido)
            self.filas[estado] = fila_evento
            for widget in (fila_evento, *fila_evento.findChildren(QWidget)):
                widget.installEventFilter(self)
            caja.addWidget(fila_evento)
        self.actual, self.encima = "listo", None
        self.marca = Resorte(self, 0.0, 0.34, 0.86, al_paso=lambda _: self.update())
        self.brillo = Resorte(self, 0.0, 0.14, 1.0, al_paso=lambda _: self.update())

    @staticmethod
    def celda(widget: QWidget, ancho: int) -> QWidget:
        celda = QWidget()
        celda.setFixedWidth(ancho)
        caja = QHBoxLayout(celda)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.addWidget(widget, 0, Qt.AlignmentFlag.AlignCenter)
        return celda

    def estado_de(self, widget) -> str | None:
        while widget is not None and widget is not self:
            for estado, fila_evento in self.filas.items():
                if widget is fila_evento:
                    return estado
            widget = widget.parentWidget()
        return None

    def eventFilter(self, objeto, evento) -> bool:
        tipo = evento.type()
        if tipo == QEvent.Type.MouseButtonPress:  # tocar cualquier cosa de la fila (también su sonido) la elige
            estado = self.estado_de(objeto)
            if estado and estado != self.actual:
                self.elegir(estado)
                self.elegido.emit(estado)
        elif tipo == QEvent.Type.Enter and objeto in self.filas.values():
            self.encima = self.estado_de(objeto)
            self.brillo.ir_a(1.0, desde=0.0)
        elif tipo == QEvent.Type.Leave and objeto in self.filas.values():
            self.brillo.ir_a(0.0)
        return False

    def elegir(self, estado: str, animar: bool = True) -> None:
        self.actual = estado
        y = self.filas[estado].geometry().top()
        self.marca.ir_a(y) if animar and self.isVisible() else self.marca.fijar(y)
        self.update()

    def resizeEvent(self, evento) -> None:
        if not self.marca.moviendose:
            self.marca.fijar(self.filas[self.actual].geometry().top())

    def showEvent(self, evento) -> None:
        self.resizeEvent(evento)

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        alto = self.filas[self.actual].height()
        if self.encima and self.encima != self.actual and self.brillo.x > 0.01:
            p.setBrush(con_alfa(C["texto"], 0.04 * self.brillo.x))
            p.drawRoundedRect(QRectF(self.filas[self.encima].geometry()).adjusted(0, 1, 0, -1), 9, 9)
        p.setBrush(mezcla(C["panel"], C["acento"], 0.13))
        p.drawRoundedRect(QRectF(0, self.marca.x + 1, self.width(), alto - 2).adjusted(6, 0, -6, 0), 9, 9)
        for estado, fila_evento in self.filas.items():
            g = fila_evento.geometry()
            p.setBrush(QColor(m.ESTADOS[estado]["acento"]))
            p.drawEllipse(QPointF(g.left() + 19, g.center().y() + 0.5), 4.5, 4.5)


class Paginas(QWidget):
    """Muestra una página por vez. Al cambiar, la foto de la anterior se desvanece encima mientras la nueva
    (la de verdad, que ya se puede usar) se desliza los últimos píxeles hasta su lugar."""

    DISTANCIA = 18

    def __init__(self):
        super().__init__()
        self.lista: list[QWidget] = []
        self.actual = 0
        self.desliz = Resorte(self, 0.0, 0.46, 1.0, al_paso=lambda _: self.ubicar())
        self.velo = Velo(self)

    def agregar(self, widget: QWidget) -> QWidget:
        widget.setParent(self)
        widget.setVisible(not self.lista)
        self.lista.append(widget)
        self.ubicar()
        return widget

    def mostrar(self, i: int, direccion: int = 1, animar: bool = True, fondo=None) -> None:
        if i == self.actual:
            return
        if animar and self.isVisible() and not reducir_movimiento():
            self.velo.tapar(self.grab(), fondo)
        self.lista[self.actual].hide()
        self.actual = i
        self.lista[i].show()
        self.velo.raise_()
        if animar and self.isVisible():
            self.desliz.ir_a(0.0, desde=direccion * self.DISTANCIA)
        else:
            self.desliz.fijar(0.0)
        self.updateGeometry()
        self.ubicar()

    def ubicar(self) -> None:
        if self.lista:
            self.lista[self.actual].setGeometry(self.rect().translated(0, round(self.desliz.x)))

    def sizeHint(self) -> QSize:
        return self.lista[self.actual].sizeHint() if self.lista else super().sizeHint()

    def minimumSizeHint(self) -> QSize:
        return self.lista[self.actual].minimumSizeHint() if self.lista else super().minimumSizeHint()

    def event(self, evento) -> bool:
        if evento.type() == QEvent.Type.LayoutRequest:  # la página cambió de alto (por ejemplo, una galería)
            self.updateGeometry()
            self.ubicar()
        return super().event(evento)

    def resizeEvent(self, evento) -> None:
        self.ubicar()
        self.velo.setGeometry(self.rect())


class ScrollSuave(QScrollArea):
    """Un área con desplazamiento suave: cada vuelta de la ruedita lleva a un resorte en vez de saltar
    (con el touchpad, que ya manda movimientos finos, se usa tal cual)."""

    def __init__(self, pagina: QWidget):
        super().__init__(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # La barra siempre ocupa su lugar (invisible si no hay nada que desplazar): si apareciera recién al
        # abrir un "Avanzado", la página se angostaría de golpe y los textos saltarían de renglón.
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setWidget(pagina)
        barra = self.verticalScrollBar()
        barra.rangeChanged.connect(lambda _min, maximo: self.marcar_barra(maximo == 0))
        self.marcar_barra(True)
        self.rueda = Resorte(self, 0.0, 0.26, 1.0, al_paso=lambda v: barra.setValue(round(v)))
        self.ultimo_gesto = 0.0  # la última vez que la persona desplazó (ruedita, touchpad, barra o teclas)
        self.arriba: QWidget | None = None  # lo que queda fijo arriba (ver fijar_arriba)
        barra.sliderPressed.connect(self.al_agarrar_barra)
        # Clic en la pista, RePág/AvPág, flechas: todo pasa por una "acción" de la barra (setValue no).
        barra.actionTriggered.connect(lambda _accion: self.al_agarrar_barra())

    def fijar_arriba(self, widget: QWidget) -> None:
        """Un widget de alto fijo que queda arriba de la página, sin desplazarse con ella."""
        self.arriba = widget
        widget.setParent(self)
        self.setViewportMargins(0, widget.height() + 8, 0, 0)

    def resizeEvent(self, evento) -> None:  # (el evento es el del área visible)
        super().resizeEvent(evento)
        if self.arriba is not None:
            self.arriba.setGeometry(0, 0, self.viewport().width() - 14, self.arriba.height())  # 14: como en hoja()

    def marcar_barra(self, vacia: bool) -> None:
        barra = self.verticalScrollBar()
        if barra.property("vacia") != vacia:
            barra.setProperty("vacia", vacia)
            barra.style().unpolish(barra)
            barra.style().polish(barra)

    def al_agarrar_barra(self) -> None:
        self.ultimo_gesto = time.monotonic()
        if self.rueda.moviendose:  # si la página venía siguiendo algo, manda la persona
            # sliderPosition y no value: durante una acción ya apunta adonde pidió ir, y value todavía no.
            self.rueda.fijar(self.verticalScrollBar().sliderPosition())

    def wheelEvent(self, evento) -> None:
        self.ultimo_gesto = time.monotonic()
        barra, delta = self.verticalScrollBar(), evento.angleDelta().y()
        if not evento.pixelDelta().isNull() or not delta or reducir_movimiento():
            return super().wheelEvent(evento)
        desde = self.rueda.objetivo if self.rueda.moviendose else barra.value()
        destino = max(barra.minimum(), min(barra.maximum(), desde - delta / 120 * 96))
        if not self.rueda.moviendose:
            self.rueda.x = barra.value()
        self.rueda.ir_a(destino)
        evento.accept()


class FiltroRueda(QObject):
    """Que la ruedita sobre una lista o una barra no cambie su valor sin querer mientras se recorre la
    página: si el control no tiene el foco (no se lo tocó), la ruedita desplaza la página."""

    def eventFilter(self, objeto, evento) -> bool:
        if evento.type() == QEvent.Type.Wheel and not objeto.hasFocus():
            area = objeto.parentWidget()
            while area is not None and not isinstance(area, ScrollSuave):
                area = area.parentWidget()
            if area is not None:
                area.wheelEvent(evento)
                return True
        return False


class ColumnaVista(QWidget):
    """La columna de la vista previa: en la sección Mascota se va hacia la derecha (el probador ocupa su lugar)
    y vuelve al salir. El ancho sigue a un resorte; el contenido no se aprieta, se corre."""

    def __init__(self, ancho: int):
        super().__init__()
        self.ancho = ancho
        self.interior = QWidget(self)
        self.setFixedWidth(ancho)
        self.abierta = Resorte(self, 1.0, 0.44, 1.0, al_paso=self.ubicar)

    def plegar(self, si: bool, animar: bool = True) -> None:
        if not si:
            self.interior.show()
        destino = 0.0 if si else 1.0
        self.abierta.ir_a(destino) if animar and self.isVisible() else self.abierta.fijar(destino)

    def ubicar(self, k: float) -> None:
        k = max(0.0, min(1.0, k))
        self.setFixedWidth(round(self.ancho * k))
        if 0.0 < k < 1.0:
            efecto = self.interior.graphicsEffect()
            if efecto is None:
                efecto = QGraphicsOpacityEffect(self.interior)
                self.interior.setGraphicsEffect(efecto)
            efecto.setOpacity(k * k)
        else:
            self.interior.setGraphicsEffect(None)
            self.interior.setVisible(k > 0)

    def resizeEvent(self, evento) -> None:
        self.interior.setGeometry(0, 0, self.ancho, self.height())


def cuadro_en(cuadros: list, ms: float, repetir: bool = True):
    """El cuadro que se ve a los ms de empezar una animación (la última imagen si no se repite)."""
    total = sum(d for _, d in cuadros)
    ms = ms % total if repetir else min(ms, total - 1)
    for pm, d in cuadros:
        if ms < d:
            return pm
        ms -= d
    return cuadros[-1][0]


def fondo_vista(p: QPainter, r: QRectF) -> QPainterPath:
    """El fondo oscuro de las vistas previas, que hace de escritorio. Devuelve su forma, para recortar."""
    fondo = QLinearGradient(r.topLeft(), r.bottomRight())
    fondo.setColorAt(0, QColor("#3A4250"))
    fondo.setColorAt(1, QColor("#20242C"))
    forma = QPainterPath()
    forma.addRoundedRect(r, 14, 14)
    p.fillPath(forma, fondo)
    p.setPen(QPen(QColor(C["borde"]), 1))
    p.drawPath(forma)
    return forma


def luces_vista(p: QPainter, r: QRectF, escala: float = 1.0) -> None:
    """Unas luces atrás, como ventanas de colores: sin algo detrás no se ve cuánto deja pasar el vidrio."""
    for lado, color in ((-70, QColor(120, 170, 255, 150)), (70, QColor(255, 170, 120, 130))):
        luz = QRadialGradient(r.center() + QPointF(lado * escala, 0), 150 * escala)
        luz.setColorAt(0.0, color)
        luz.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
        p.fillRect(r, luz)


class VistaPrevia(QWidget):
    """Dibuja el aviso completo tal como se ve en la pantalla: la mascota entra desde el costado (con la
    animación de su estilo, si tiene), avisa con el cartel durante la duración elegida, se va y vuelve. Si los
    avisos llegan a la Dynamic Island, la isla de arriba se estira con el aviso al mismo ritmo (y con "Solo la isla"
    sola, la mascota no sale)."""

    RETRASO = 0.18   # como en mascota.py: el cartel llega un poco después que la mascota
    ENTRADA, SALIDA, PAUSA = 650, 480, 900  # ms del Clásico (solo se desliza) y de la pausa entre avisos

    def __init__(self):
        super().__init__()
        self.setMinimumSize(280, 392)
        self.cartel = m.Cartel()
        self.cuadros: list = []
        self.entrada = self.salida = self.bucle = None
        self.clave, self.estado, self.duracion, self.fase = None, "listo", 5.0, "entrada"
        self.donde, self.aviso_isla, self.config = "mascota", {}, None
        self.curva = QEasingCurve(QEasingCurve.Type.OutBack)
        self.curva.setOvershoot(1.2)
        self.reloj = QElapsedTimer()
        self.reloj.start()
        self.tic = QTimer(self, interval=30, timeout=self.update)
        self.tic.start()

    def mostrar(self, config: dict, estado: str, mensaje: str, resumen: str, meta: str, botones=(),
                aviso_isla: dict | None = None) -> None:
        """aviso_isla: lo que mostraría la isla (ver barra.pintar_aviso); va si los avisos llegan ahí."""
        self.config, self.aviso_isla = config, aviso_isla or {}
        self.donde = config["avisos_en"] if aviso_isla else "mascota"
        dpr = self.devicePixelRatioF()
        clave = (json.dumps(config["aspecto"], sort_keys=True), estado, config["tamano"], dpr)
        if clave != self.clave:  # otra mascota u otro estado: el aviso vuelve a empezar
            self.clave = clave
            aspecto, tamano = config["aspecto"], config["tamano"]
            self.cuadros = m.cargar_cuadros(aspecto, estado, tamano, dpr)
            self.bucle = None
            propia = sprites.tiene_entrada(aspecto)
            self.entrada = m.cargar_cuadros(aspecto, "entrada", tamano, dpr) if propia else None
            self.salida = m.cargar_cuadros(aspecto, "salida", tamano, dpr) if propia else None
            self.fase = "entrada"
            self.reloj.restart()
        self.duracion = config["duracion"]
        self.estado = estado
        self.cartel.tema = config["tema"]
        self.cartel.estilo = config["aspecto"]["estilo"]
        self.cartel.medir(mensaje, resumen, meta, botones)
        self.update()

    def avance(self, t: float, retraso: float) -> float:
        return self.curva.valueForProgress(min(1.0, max(0.0, (t - retraso) / (1 - self.RETRASO))))

    def cuadro_estado(self, dt: float):
        """La animación del aviso: con un paquete, la acción una vez y después la espera en loop."""
        if not self.bucle:
            return cuadro_en(self.cuadros, dt)
        accion = sum(d for _, d in self.cuadros)
        return cuadro_en(self.cuadros, dt, repetir=False) if dt < accion else cuadro_en(self.bucle, dt - accion)

    def momento(self):
        """(cuadro, línea de tiempo 0..1, cuánto queda del cartel 0..1, barra del cartel) según la fase."""
        n = sprites.CUADROS_DESLIZ
        dt = self.reloj.elapsed()
        siguiente = None
        pm, t, k, barra = None, 1.0, 1.0, 1.0
        if self.fase == "entrada":
            if self.entrada:
                largo = sum(d for _, d in self.entrada[:n]) / (1 - self.RETRASO)
                pm, t = cuadro_en(self.entrada, dt, repetir=False), min(1.0, dt / largo)
                fin = max(largo, sum(d for _, d in self.entrada))
            else:
                pm, t, fin = cuadro_en(self.cuadros, dt), min(1.0, dt / self.ENTRADA), self.ENTRADA
            siguiente = "estado" if dt >= fin else None
        elif self.fase == "estado":
            ms = max(1000, self.duracion * 1000)
            pm, barra = self.cuadro_estado(dt), 1 - min(1.0, dt / ms)
            siguiente = "salida" if dt >= ms else None
        elif self.fase == "salida":
            barra = 0.0
            if self.salida:
                quieta = sum(d for _, d in self.salida[:-n]) or 1
                largo = sum(d for _, d in self.salida[-n:]) / (1 - self.RETRASO)
                pm = cuadro_en(self.salida, dt, repetir=False)
                k = 1 - min(1.0, dt / quieta) ** 3  # el cartel se va primero
                t = 1 - min(1.0, max(0.0, (dt - quieta) / largo))
                siguiente = "pausa" if dt >= quieta + largo else None
            else:
                pm, t = self.cuadro_estado(dt), 1 - min(1.0, dt / self.SALIDA)
                siguiente = "pausa" if dt >= self.SALIDA else None
        else:
            t = 0.0
            siguiente = "entrada" if dt >= self.PAUSA else None
        if siguiente:
            self.fase = siguiente
            self.reloj.restart()
        return pm, t, k, barra

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        forma = fondo_vista(p, r)
        if not self.cuadros:
            return
        pm, t, k, barra = self.momento()
        p.setClipPath(forma)
        techo = r.top()
        if self.donde != "mascota":
            techo = self.pintar_isla(p, r, t * k, barra)
            if self.donde == "isla":
                return
        if t <= 0 or pm is None:
            return
        sw, sh = pm.width() / pm.devicePixelRatio(), pm.height() / pm.devicePixelRatio()
        hueco = m.Cartel.hueco(sh)  # la mascota parada sobre el vidrio, como en la pantalla
        # (debajo de la isla, si está: si no entra todo, que no la tape; lo que sobre se corta abajo)
        arriba = techo + max(0.0, (r.bottom() - techo - sh - hueco - self.cartel.alto) / 2)
        cx = r.center().x()
        recorrido = r.width()  # entra y sale por el costado derecho, como en la esquina por defecto
        p.save()
        p.translate((1 - self.avance(t, 0.0)) * recorrido, 0)
        m.pintar_sombra(p, cx, arriba + sh, sw)
        p.drawPixmap(QPointF(cx - sw / 2, arriba), pm)
        p.restore()
        p.translate((1 - self.avance(t, self.RETRASO) * k) * recorrido, 0)
        self.cartel.pintar(p, cx, arriba + sh + hueco, QColor(m.ESTADOS[self.estado]["acento"]), barra)

    def pintar_isla(self, p: QPainter, r: QRectF, t: float, barra: float) -> float:
        """La Dynamic Island arriba al centro: chiquita mientras no hay aviso; con el aviso se estira a dos
        renglones, con la línea del tiempo que le queda. Devuelve dónde termina (lo de abajo va debajo)."""
        e = max(0.0, min(1.0, t))
        e = e * e * (3 - 2 * e)
        chica, grande = 96.0, min(isla_dibujo.ancho_aviso(self.aviso_isla), r.width() - 24)
        w = chica + (grande - chica) * e
        h = isla_dibujo.ALTO_CHICA + (isla_dibujo.ALTO_AVISO - isla_dibujo.ALTO_CHICA) * e
        cuerpo = QRectF(r.center().x() - w / 2, r.top() + 8, w, h)
        forma = QPainterPath()
        radio = min(h / 2, isla_dibujo.RADIO)
        forma.addRoundedRect(cuerpo, radio, radio)
        col = isla_dibujo.colores_isla(self.config)
        p.save()
        isla_dibujo.pintar_vidrio(p, forma, cuerpo, col)
        p.setClipPath(forma, Qt.ClipOperation.IntersectClip)
        aviso = max(0.0, (e - 0.55) / 0.45)  # lo de adentro entra cuando ya casi creció
        if aviso > 0.01:
            p.setOpacity(aviso)
            isla_dibujo.pintar_aviso(p, cuerpo, col, self.aviso_isla, aviso, barra if self.fase == "estado" else None)
        if e < 0.4:  # chiquita: el puntito de "esperando" y el nombre, como cuando no pasa nada
            p.setOpacity(1 - e / 0.4)
            cy = cuerpo.top() + isla_dibujo.ALTO_CHICA / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(96, 200, 140))
            p.drawEllipse(QPointF(cuerpo.left() + 16, cy), 3.5, 3.5)
            p.setFont(m.fuente(9, QFont.Weight.DemiBold))
            p.setPen(col["texto"])
            p.drawText(QRectF(cuerpo.left() + 26, cy - 9, cuerpo.width() - 34, 18),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "Claude")
        p.restore()
        return r.top() + 8 + isla_dibujo.ALTO_AVISO + 2


class VistaPastilla(QWidget):
    """La pastilla de la Dynamic Island, sin estirar, como queda con lo elegido: con tres sesiones inventadas y una
    trabajando. La mide y la pinta la isla de verdad (barra.Barra), armada sin mostrarla: no lee sesiones, no suena
    ni deja relojes andando. Se redibuja solo cuando se toca una opción: el ancho va con un resorte, como en la
    isla, y lo de adentro pasa de lo que había a lo nuevo sin saltos."""

    ALTO = 64
    SESION = {"trabajando": True, "agentes": 0, "transcurrido": 160.0, "plan": (2, 5), "herramienta": "Edit",
              "turno": 48_200}
    FALTA = 80.0  # lo que le queda a la que trabaja

    def __init__(self, config):
        """config: una función que da la configuración de los ajustes."""
        super().__init__()
        self.config = config
        self.isla = None
        self.setFixedHeight(self.ALTO)
        repintar = lambda _: self.update()
        self.ancho = Resorte(self, 0.0, 0.42, 0.66, al_paso=repintar)
        self.tapa = Resorte(self, 0.0, 0.30, 1.0, al_paso=repintar)   # cuánto tapa el vidrio
        self.liso = Resorte(self, 0.0, 0.34, 1.0, al_paso=repintar)   # 0 de vidrio, 1 lisa
        self.tono = Resorte(self, 1.0, 0.34, 1.0, al_paso=repintar)   # de un color de la lisa al otro
        self.tonos = (QColor(), QColor())
        self.cambio = Resorte(self, 1.0, 0.40, 1.0, al_paso=repintar)  # 0 lo de antes, 1 lo de ahora
        self.antes: tuple[QPixmap, QPixmap] | None = None  # las capas de adentro (ver contenido)
        self.ahora: tuple[QPixmap, QPixmap] | None = None

    def preparar(self):
        """La isla de muestra, con la configuración de ahora y ya medida (sin animar)."""
        if self.isla is None:
            import barra  # recién acá: los ajustes no cargan la isla entera si no se la mira

            monitor = seguimiento.Monitor(None, m.CONFIG_DIR / "sin-sesiones")  # no hay nada que leer
            self.isla = barra.Barra(monitor, leer=False, desenfocar=False)
        isla = self.isla
        isla.config = self.config()
        isla.sesiones = [dict(self.SESION, id=ident, trabajando=ident == "1") for ident in ("1", "2", "3")]
        isla.eta = {"1": self.FALTA}
        isla.foto_hora = time.time()  # los tiempos no corren: se ve siempre lo mismo
        isla.trabajando = True
        isla.mirada.animo = "despierta"
        # Como si tuviera el desenfoque de Windows atrás: así se nota "Cuánto tapa el vidrio".
        isla.vidrio = ventanas.ES_WINDOWS and isla.quiere_desenfoque
        isla.medir()
        for resorte in (isla.r_ancho, isla.r_alto):
            resorte.fijar(resorte.objetivo)
        return isla

    def actualizar(self, animar: bool = True) -> None:
        """Toma lo elegido y va hasta ahí (sin animar: de una, al aparecer)."""
        if animar and not self.isVisible():
            return  # fuera de la vista no se anima nada: al volver aparece como quedó
        isla = self.preparar()
        nuevo = self.contenido(isla)
        ancho, tapa = isla.r_ancho.x, isla.colores()["fondo"].alpha()
        liso = 1.0 if isla.colores()["liso"] else 0.0
        if liso and isla.colores()["fondo"] != self.tonos[1]:
            seguido = animar and self.liso.x > 0.0  # si no se la veía lisa, no hay de qué color venir
            self.tonos = (self.tono_liso() if seguido else isla.colores()["fondo"], isla.colores()["fondo"])
            self.tono.ir_a(1.0, desde=0.0) if seguido else self.tono.fijar(1.0)
        if not animar or self.ahora is None:
            self.ahora, self.antes = nuevo, None
            self.cambio.fijar(1.0)
            self.ancho.fijar(ancho)
            self.tapa.fijar(tapa)
            self.liso.fijar(liso)
        else:
            if any(a.toImage() != b.toImage() for a, b in zip(nuevo, self.ahora)):
                self.antes, self.ahora = self.mezclado(), nuevo  # desde lo que se ve, aunque venga a medias
                self.cambio.ir_a(1.0, desde=0.0)
            self.ancho.ir_a(ancho)
            self.tapa.ir_a(tapa)
            self.liso.ir_a(liso)
        self.update()

    def tono_liso(self) -> QColor:
        return mezcla(*self.tonos, max(0.0, min(1.0, self.tono.x)))

    def contenido(self, isla) -> tuple[QPixmap, QPixmap]:
        """Lo de adentro de la pastilla, ya a su ancho final y sobre transparente, en dos capas: los ojos (o el
        punto) y lo escrito (textos y luna)."""
        cuerpo, col, escala = isla.rect_cuerpo(), isla.colores(), self.devicePixelRatioF()
        ancho, alto = isla.width(), cuerpo.height()  # siempre igual de ancha, para poder fundir una con otra
        corte = 12 + isla.ancho_ojos() + 4           # donde terminan los ojos y empieza lo escrito

        def vacia() -> QPixmap:
            foto = QPixmap(round(ancho * escala), round(alto * escala))
            foto.setDevicePixelRatio(escala)
            foto.fill(Qt.GlobalColor.transparent)
            return foto

        entera = vacia()
        q = QPainter(entera)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        q.translate(-cuerpo.topLeft())
        isla.pintar_chica(q, cuerpo, col)
        q.end()
        capas = []
        for zona in (QRectF(0, 0, corte, alto), QRectF(corte, 0, ancho - corte, alto)):
            capa = vacia()  # (se corta después: los ojos, al pintarse, pisan cualquier recorte puesto antes)
            q = QPainter(capa)
            q.setClipRect(zona)
            q.drawPixmap(QPointF(), entera)
            q.end()
            capas.append(capa)
        return tuple(capas)

    @staticmethod
    def sumar(*partes: tuple[QPixmap, float, float]) -> QPixmap:
        """Junta capas (imagen, cuánto se ve, cuánto baja) sumándolas: lo que no cambia queda firme."""

        def nueva() -> QPixmap:
            foto = QPixmap(partes[0][0].size())
            foto.setDevicePixelRatio(partes[0][0].devicePixelRatio())
            foto.fill(Qt.GlobalColor.transparent)
            return foto

        suma = nueva()
        q = QPainter(suma)
        q.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        for capa, opacidad, baja in partes:
            tenue = nueva()  # la opacidad va aparte: junto con la suma, Qt no suma parejo y todo se apaga
            r = QPainter(tenue)
            r.setOpacity(opacidad)
            r.drawPixmap(QPointF(0, baja), capa)
            r.end()
            q.drawPixmap(QPointF(), tenue)
        q.end()
        return suma

    def mezclado(self) -> tuple[QPixmap, QPixmap]:
        """Las dos capas como se ven ahora. Los ojos se funden en el lugar; lo escrito de antes se va primero y
        lo nuevo entra desde abajo, así no se pisan."""
        k = max(0.0, min(1.0, self.cambio.x))
        if self.antes is None or k >= 1.0:
            return self.ahora
        (ojos_antes, texto_antes), (ojos_ahora, texto) = self.antes, self.ahora
        ojos_ahora = self.sumar((ojos_antes, 1.0 - k, 0.0), (ojos_ahora, k, 0.0))
        if texto_antes.toImage() != texto.toImage():
            sale, entra = max(0.0, 1.0 - k / 0.45), max(0.0, (k - 0.4) / 0.6)
            texto = self.sumar((texto_antes, sale, 0.0), (texto, entra, 6.0 * (1.0 - entra)))
        return ojos_ahora, texto

    def showEvent(self, evento) -> None:
        self.actualizar(animar=False)

    def paintEvent(self, evento) -> None:
        if self.ahora is None:
            return
        isla = self.isla
        isla.r_ancho.fijar(max(1.0, self.ancho.x))  # por dónde va el resorte
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        caja = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setClipPath(fondo_vista(p, caja))
        luces_vista(p, caja)
        cuerpo, forma, col = isla.rect_cuerpo(), isla.forma(), isla.colores()
        col["fondo"].setAlpha(max(0, min(255, round(self.tapa.x))))
        escala = min(1.0, (self.width() - 20) / cuerpo.width())  # con textos muy largos se achica, no se corta
        p.translate(self.width() // 2, self.height() // 2)
        p.scale(escala, escala)
        p.translate(-cuerpo.center())
        liso = max(0.0, min(1.0, self.liso.x))
        if liso < 1.0:
            isla.pintar_vidrio(p, forma, cuerpo, dict(col, liso=False), bool(isla.vidrio))
            isla.pintar_luces(p, forma, cuerpo, dict(col, liso=False), isla.trabajando)
        if liso > 0.0:  # lisa, encima: aparece de a poco
            p.setOpacity(liso)
            isla.pintar_vidrio(p, forma, cuerpo, dict(col, liso=True, fondo=self.tono_liso()), False)
            p.setOpacity(1.0)
        p.setClipPath(forma)
        dpr = self.devicePixelRatioF()  # a píxeles enteros: a mitad de camino los ojos no se emborronan
        esquina = QPointF(round(cuerpo.x() * dpr) / dpr, cuerpo.y())
        for capa in self.mezclado():
            p.drawPixmap(esquina, capa)


# --- ventana principal -------------------------------------------------------------

class Ajustes(QWidget):
    idioma_cambiado = pyqtSignal(str)
    DE_LA_MASCOTA = ("mascota", "modo", "avisos_en")  # lo que también cambian el ícono y la compañera
    respuesta_version = pyqtSignal(str, object)   # búsqueda y descarga de la versión nueva

    def __init__(self):
        super().__init__()
        self.setObjectName("raiz")
        self.config = m.cargar_config()
        self.mascota_guardada = [self.config[clave] for clave in self.DE_LA_MASCOTA]
        self.vidrio: marco.Vidrio | None = None  # el desenfoque, en una ventana aparte justo debajo
        self.moviendo = False
        self.vidrio_listo = False                # recién cuando terminó de aparecer
        # 1: sin desenfoque atrás (apareciendo, o mientras se la mueve o se la estira): el tinte tapa todo.
        self.firme = Resorte(self, 1.0, 0.2, 1.0, al_paso=lambda _: self.update())
        self.timer_vidrio = QTimer(self, singleShot=True, interval=0, timeout=self.acomodar_vidrio)
        # Al cambiar de escritorio virtual Windows esconde esta ventana sin avisar, pero no la del desenfoque.
        self.timer_escritorio = QTimer(self, interval=100, timeout=self.revisar_escritorio)
        self.preparar_vidrio()  # y el marco: sin la barra de título del sistema, con los colores de la app
        idiomas.usar(self.config["idioma"])  # antes de cualquier texto
        self.setWindowTitle(t("Ajustes de WaveMascot"))
        self.setWindowIcon(bandeja.icono_mascota("terracota", grande=m.MAC))
        self.estado_vista, self.pagina, self.aparecio = "listo", 0, False
        self.sonidos = m.Sonidos(self)
        self.timer_guardar = QTimer(self, singleShot=True, interval=300, timeout=self.guardar)
        # El modo nuevo se aplica (guardar y abrir la compañera) cuando la animación ya terminó.
        self.timer_modo = QTimer(self, singleShot=True, interval=450, timeout=self.aplicar_modo)
        self.version, self.actualizando = None, False
        self.respuesta_version.connect(self.al_responder_version)

        # Barra lateral | título y páginas | vista previa.
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)
        raiz.addWidget(self.barra_lateral())
        principal = QVBoxLayout()
        principal.setContentsMargins(28, 14, 22, 18)
        principal.setSpacing(10)
        arriba = QHBoxLayout()
        arriba.setSpacing(10)
        self.titulo = TextoSuave(30, QFont.Weight.Bold)  # título grande, como en iOS
        arriba.addWidget(self.titulo, 1, Qt.AlignmentFlag.AlignVCenter)
        self.boton_novedad = BotonNovedad()  # flecha de descarga + versión: solo si hay una nueva
        self.boton_novedad.setToolTip(t("Hay una versión nueva"))
        self.boton_novedad.clicked.connect(self.abrir_franja)
        self.boton_novedad.setVisible(False)
        arriba.addWidget(self.boton_novedad, 0, Qt.AlignmentFlag.AlignTop)
        if marco.ACTIVO:  # lugar para minimizar, maximizar y cerrar
            arriba.addSpacing(marco.ANCHO_BOTONES - 12)
        principal.addLayout(arriba)
        self.franja_version()  # el cartelito de la versión nueva (se abre desde la píldora de arriba)
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(0)
        self.paginas = Paginas()
        self.analista = paneles.Analista(self)
        self.analista.listo.connect(self.al_analizar)
        self.timer_uso = QTimer(self, timeout=self.analizar)
        self.analizado: float | None = None  # cuándo se pidió el último análisis
        self.isla: dict[str, QWidget] = {}  # los controles de la isla
        for clave in PAGINAS:
            self.paginas.agregar(ScrollSuave(getattr(self, f"pagina_{clave}")()))
        self.pastilla = VistaPastilla(lambda: self.config)  # su vista previa: una franja arriba de las opciones
        self.paginas.lista[list(PAGINAS).index("isla")].fijar_arriba(self.pastilla)
        cuerpo.addWidget(self.paginas, 1)
        cuerpo.addWidget(self.panel_vista())
        self.cuerpo = cuerpo
        self.uso.ancho_final = self.ancho_final_uso
        principal.addLayout(cuerpo, 1)
        raiz.addLayout(principal, 1)
        if marco.ACTIVO:
            self.botones_ventana = marco.BotonesVentana(self)  # minimizar, maximizar y cerrar, arriba a la derecha
        QShortcut(QKeySequence("Esc"), self, activated=self.close)
        if m.MAC:
            QShortcut(QKeySequence("Ctrl+W"), self, activated=self.close)  # Qt lo muestra como ⌘W
        for i in range(len(PAGINAS)):  # Ctrl+1..9: cada sección
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.ir_a(i))
        self.filtro_rueda = FiltroRueda(self)
        self.pastilla.installEventFilter(self.filtro_rueda)  # está fija sobre la página: la ruedita la desplaza igual
        for tipo in (QComboBox, QSlider, QTimeEdit):
            for control in self.findChildren(tipo):
                control.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                control.installEventFilter(self.filtro_rueda)

        self.titulo.setText(t(PAGINAS["avisos"][0]), animar=False)
        self.cargar_en_controles()
        self.nav.setFocus()  # el foco inicial va a las secciones, no al botón de No molestar de arriba
        self.estado_guardado.setText(t("Los cambios se guardan solos"), animar=False)
        self.buscar_version()
        m.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.vigia = QFileSystemWatcher([str(m.CONFIG_DIR)], self)
        self.vigia.directoryChanged.connect(lambda _: QTimer.singleShot(300, self.sincronizar))

    def preparar_vidrio(self) -> None:
        """La ventana de vidrio (Windows): translúcida, con el desenfoque del sistema detrás y un tinte encima.
        Si el sistema no lo da (o es macOS, o una captura fuera de pantalla), queda opaca como siempre."""
        posible = (ventanas.ES_WINDOWS and QApplication.platformName() == "windows"
                   and not os.environ.get("WAVEMASCOT_SIN_VIDRIO"))  # la variable: para comparar o si molesta
        if posible:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        marco.preparar(self)
        if posible:
            self.vidrio = marco.Vidrio()
        paneles.VIDRIO = self.vidrio is not None and self.vidrio.posible
        if posible and not paneles.VIDRIO:
            self.vidrio = None
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
            marco.preparar(self)
            m.log("[ajustes] Windows no dio el desenfoque: ventana opaca")
        aplicar_tema(self.config["tema"], self.config["aspecto"]["estilo"])

    def paintEvent(self, evento) -> None:
        if paneles.VIDRIO:  # el tinte sobre el desenfoque; la barra lateral flota encima con el suyo, más liviano
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            firme = min(1.0, max(0.0, self.firme.x)) if self.vidrio is not None else 0.0  # (en las capturas no hay)
            todo, r = QPainterPath(), self.radio_esquina()
            todo.addRoundedRect(QRectF(self.rect()), r, r)
            lateral = self.lateral.forma().translated(QPointF(self.lateral.pos()))
            contenido = todo.subtracted(lateral)
            p.fillPath(contenido, con_alfa(C["fondo"], 0.88 + 0.12 * firme))
            if firme > 0:
                p.fillPath(lateral, con_alfa(C["fondo"], firme))
            if r:  # el canto, donde no llega el desenfoque: más cerrado, y con un filo de luz
                adentro = QPainterPath()
                c = marco.METIDO
                adentro.addRect(QRectF(self.rect()).adjusted(c, c, -c, -c))
                p.fillPath(contenido.subtracted(adentro), con_alfa(C["fondo"], 0.85))
                filo = QPainterPath()
                filo.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), r - 0.5, r - 0.5)
                p.strokePath(filo, QPen(con_alfa(C["texto"], 0.16), 1))

    def radio_esquina(self) -> int:
        """Las esquinas de la ventana: redondas, salvo maximizada (llega hasta los bordes) o sin vidrio."""
        return marco.RADIO if paneles.VIDRIO and not (self.isMaximized() or self.isFullScreen()) else 0

    def acomodar_vidrio(self) -> None:
        """El desenfoque, justo debajo de la ventana (o escondido si no se la ve)."""
        if self.vidrio is None or not self.vidrio_listo:
            return
        if not self.isVisible() or self.isMinimized() or marco.en_otro_escritorio(self):
            self.soltar_vidrio()
            return
        self.vidrio.poner_detras(self, marco.METIDO if self.radio_esquina() else 0)
        if self.firme.objetivo != 0.0:
            self.firme.ir_a(0.0)

    def soltar_vidrio(self) -> None:
        """Mientras la ventana se mueve o se estira: Windows llevaría el desenfoque con un cuadro de atraso y
        asomaría por un costado. Se esconde y el tinte tapa todo hasta que se queda quieta."""
        if self.vidrio is not None:
            self.firme.fijar(1.0)
            self.vidrio.hide()

    def estrenar_vidrio(self) -> None:
        if self.vidrio is not None:  # (se pudo cerrar antes)
            self.vidrio_listo = True
            self.acomodar_vidrio()
            self.timer_escritorio.start()

    def revisar_escritorio(self) -> None:
        if self.vidrio is None or self.moviendo or not self.isVisible() or self.isMinimized():
            return
        if marco.en_otro_escritorio(self) == self.vidrio.isVisible():  # se fue (o volvió)
            self.acomodar_vidrio()

    def showEvent(self, evento) -> None:
        super().showEvent(evento)
        if not self.aparecio:  # la ventana aparece con un fundido corto, como las de macOS
            self.aparecio = True
            if not reducir_movimiento() and not self.testAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen):
                self.setWindowOpacity(0.0)
                self.aparicion = Resorte(self, 0.0, 0.26, 1.0,
                                         al_paso=lambda v: self.setWindowOpacity(max(0.0, min(1.0, v))))
                self.aparicion.ir_a(1.0)
        if self.vidrio is not None and not self.vidrio_listo:
            QTimer.singleShot(320, self.estrenar_vidrio)  # con el fundido ya terminado

    # armado

    def barra_lateral(self) -> QWidget:
        barra = self.lateral = Lateral()
        barra.setFixedWidth(204 + 2 * Lateral.AIRE)
        caja = QVBoxLayout(barra)
        caja.setContentsMargins(14 + Lateral.AIRE, 16 + Lateral.AIRE, 14 + Lateral.AIRE, 14 + Lateral.AIRE)
        caja.setSpacing(0)
        marca = QHBoxLayout()
        marca.setSpacing(8)
        self.icono_cabecera = ojos.Ojos(52, 42)  # solo los ojos de tu mascota, mirando para los costados
        marca.addWidget(self.icono_cabecera)
        nombre = QVBoxLayout()
        nombre.setSpacing(0)
        nombre.addWidget(QLabel("WaveMascot", objectName="marca"))
        nombre.addWidget(QLabel(f"v{m.__version__}", objectName="detalle"))
        marca.addLayout(nombre, 1)
        caja.addLayout(marca)
        caja.addSpacing(16)
        # El botón rápido: silencia todo hasta apagarlo. (El silencio por horario está en Avisos.)
        self.boton_nm = BotonNoMolestar()
        self.boton_nm.setToolTip(t("Silencia todos los avisos (pantalla y sonido) hasta que lo apagues"))
        self.boton_nm.toggled.connect(self.cambiar_no_molestar)
        self.boton_nm.marcar(m.no_molestar_ahora(self.config))
        caja.addWidget(self.boton_nm)
        caja.addSpacing(14)
        enlaces = []
        for texto, icono, ayuda, url in ENLACES:
            enlace = Enlace(t(texto), icono)
            enlace.setToolTip(t(ayuda))
            enlace.clicked.connect(lambda _, url=url: self.abrir_enlace(url))
            enlaces.append(enlace)
        self.nav = Navegacion([(t(texto), icono) for texto, icono in PAGINAS.values()], enlaces=tuple(enlaces))
        self.nav.elegido.connect(self.ir_a)
        caja.addWidget(self.nav, 1)
        caja.addSpacing(10)
        self.estado_guardado = TextoSuave(11.5, color="suave", renglones=2)
        caja.addWidget(self.estado_guardado)
        return barra

    def cambiar_no_molestar(self, activo: bool) -> None:
        """No molestar se guarda al instante y sobre lo que haya en disco: es el mismo interruptor que el
        del ícono y el de la compañera (guardar() nunca pisa silenciado_hasta)."""
        try:
            disco = m.cargar_config()
            disco["silenciado_hasta"] = m.INDEFINIDO if activo else 0
            m.guardar_config(disco)
        except OSError as e:
            self.boton_nm.marcar(not activo)
            self.estado_guardado.setText(t("No se pudo guardar: {error}", error=e))
            m.log(f"[ajustes] no se pudo guardar: {e}")
            return
        self.config["silenciado_hasta"] = disco["silenciado_hasta"]
        self.pastilla.actualizar()  # la luna
        m.log(f"[ajustes] no molestar {'activado' if activo else 'apagado'}")

    def acomodar_vista(self, animar: bool = True) -> None:
        """La vista previa se va en las secciones que no la usan y también si la ventana es angosta (por
        ejemplo, en media pantalla): así las opciones nunca quedan cortadas."""
        clave = list(PAGINAS)[self.pagina]
        self.columna_vista.plegar(clave in SIN_VISTA or self.width() < ANCHO_CON_VISTA, animar)

    def resizeEvent(self, evento) -> None:
        super().resizeEvent(evento)
        angosta = self.width() < ANCHO_CON_VISTA
        if hasattr(self, "columna_vista") and angosta != getattr(self, "angosta", None):
            self.angosta = angosta
            self.acomodar_vista(animar=self.isVisible())

    def ir_a(self, i: int, animar: bool = True) -> None:
        """Cambia de sección: la marca de la barra se desliza, el título se funde y la página llega desde
        abajo si la nueva está más abajo en la lista (o desde arriba si está más arriba)."""
        i = max(0, min(len(PAGINAS) - 1, i))
        if i == self.pagina:
            return
        direccion = 1 if i > self.pagina else -1
        self.pagina = i
        clave = list(PAGINAS)[i]
        self.nav.elegir(i, animar)
        self.titulo.setText(t(PAGINAS[clave][0]), direccion, animar)
        self.paginas.mostrar(i, direccion, animar, None if paneles.VIDRIO else C["fondo"])
        self.acomodar_vista(animar)
        if clave == "general":
            self.reflejar_agentes()
        self.programar_uso()
        self.programar_proyectos()

    # Dynamic Island: las opciones de la isla de sesiones (barra.py), que las aplica al instante

    def pagina_isla(self) -> QWidget:
        """Tres pestañas cortas: cómo se ve, qué muestra y cómo se comporta. Lo que no hace nada con lo elegido
        no aparece (el desenfoque, si es lisa; el color, si es de vidrio)."""
        pagina, caja = self.hoja()
        caja.setSpacing(12)

        def interruptor(grupo, clave: str, texto: str, info: str = "") -> None:
            self.isla[clave], fila_isla = opcion(texto, lambda v, clave=clave: self.cambiar_isla(clave, v), info)
            grupo.agregar(fila_isla)

        def segmentos(grupo, clave: str, texto: str, opciones: dict[str, str]) -> None:
            self.isla[clave] = Segmentos(opciones, suave=True)
            self.isla[clave].elegido.connect(lambda v, clave=clave: self.cambiar_isla(clave, v))
            grupo.agregar(Fila(texto, self.isla[clave]))

        def deslizable(grupo, clave: str, texto: str, minimo: int, maximo: int) -> tuple[Fila, QLabel]:
            self.isla[clave] = QSlider(Qt.Orientation.Horizontal, minimum=minimo, maximum=maximo, singleStep=1,
                                       pageStep=5)
            self.isla[clave].valueChanged.connect(lambda v, clave=clave: self.cambiar_isla(clave, v))
            numero = valor()
            return grupo.agregar(Fila(texto, self.isla[clave], numero)), numero

        grupo = Grupo()
        caja.addWidget(grupo)
        interruptor(grupo, "activa", t("Mostrar la Dynamic Island"))

        self.partes_isla = Paginas()
        pestanas = Segmentos({"aspecto": t("Aspecto"), "muestra": t("Qué muestra"),
                              "comportamiento": t("Comportamiento")}, suave=True).estirar()
        pestanas.elegido.connect(self.ir_a_parte_isla)
        self.pestanas_isla = pestanas
        caja.addWidget(pestanas)
        caja.addWidget(self.partes_isla)
        caja.addStretch(1)

        def parte() -> Grupo:
            hoja = QWidget()
            interior = QVBoxLayout(hoja)
            interior.setContentsMargins(0, 0, 0, 0)
            grupo = Grupo()
            interior.addWidget(grupo)
            interior.addStretch(1)
            self.partes_isla.agregar(hoja)
            return grupo

        grupo = parte()
        self.isla["estilo"] = SelectorEstilo({"vidrio": t("Vidrio"), "liso": t("Liso")}, lambda: self.config)
        self.isla["estilo"].elegido.connect(lambda v: self.cambiar_isla("estilo", v))
        marco_estilo = QWidget()
        interior = QVBoxLayout(marco_estilo)
        interior.setContentsMargins(14, 14, 14, 6)
        interior.addWidget(self.isla["estilo"])
        grupo.agregar(marco_estilo)
        self.si_liso = Plegable(False)
        grupo.agregar(self.si_liso)
        self.color_liso = SelectorColor(lambda: self.config)
        self.color_liso.elegido.connect(lambda v: self.cambiar_isla(self.color_liso.guarda_en, v))
        self.si_liso.agregar(Fila("Color", self.color_liso))
        interruptor(grupo, "ojos", t("Los ojos de tu mascota"),
                    t("Despiertos si Claude trabaja, tranquilos si espera y cerrados si no hay sesiones. "
                      "Apagado, queda un punto de color."))
        self.si_vidrio, self.si_desenfoca = Plegable(True), Plegable(True)
        grupo.agregar(self.si_vidrio)
        grupo.agregar(self.si_desenfoca)
        interruptor(self.si_vidrio, "desenfoque", t("Desenfocar lo de atrás"),
                    t("En Windows. Apagado, el vidrio es casi opaco para que el texto de atrás no se mezcle."))
        self.fila_opacidad, self.valor_opacidad = deslizable(self.si_desenfoca, "opacidad",
                                                             t("Cuánto tapa el vidrio"), 40, 95)

        grupo = parte()
        # "Nada" en vez de un interruptor aparte para no mostrarlo.
        self.isla["muestra"] = Segmentos({"falta": t("Falta"), "lleva": t("Lleva"), "tareas": t("Tareas"),
                                          "herramienta": t("Herramienta"), "tokens": t("Tokens"),
                                          "nada": t("Nada")}, suave=True).estirar()
        self.isla["muestra"].elegido.connect(self.cambiar_muestra)
        self.fila_muestra = Fila("Mientras trabaja", self.isla["muestra"], detalle=" ", debajo=True)
        grupo.agregar(self.fila_muestra)
        interruptor(grupo, "sesiones", t("Cantidad de sesiones"))
        segmentos(grupo, "filas", t("Sesiones a la vista al estirarla"), {"3": "3", "5": "5", "8": "8"})
        interruptor(grupo, "uso", t("Uso de 5 horas y 7 días"),
                    t("El de Claude Code, al pie: con un clic se abre la sección Uso."))

        grupo = parte()
        segmentos(grupo, "abrir", t("Se estira"), {"mouse": t("Al pasar el mouse"), "clic": t("Al hacer clic")})
        interruptor(grupo, "permisos", t("Permitir o denegar desde la isla"),
                    t("Cuando Claude Code o Codex piden permiso para usar una herramienta, podés contestar "
                      "sin ir a la terminal. Si no elegís a tiempo, decide la terminal. Las preguntas se "
                      "contestan en la terminal. Cursor no deja contestar sus permisos desde afuera."))
        interruptor(grupo, "pestana", t("Achicarla a una rayita si no hay nada que mirar"),
                    t("Se despliega al pasarle el mouse o cuando Claude pide permiso o termina, y vuelve a ser "
                      "rayita sola."))
        # Una sola barra: de a un minuto, y al final de todo "Nunca" (en vez de un interruptor aparte).
        self.isla["minutos_sin_chats"] = QSlider(Qt.Orientation.Horizontal, minimum=1, maximum=self.NUNCA,
                                                 singleStep=1, pageStep=5)
        self.isla["minutos_sin_chats"].valueChanged.connect(self.cambiar_sin_chats)
        self.valor_sin_chats = valor()
        grupo.agregar(Fila("Esconderla si no hay ningún chat activo", self.isla["minutos_sin_chats"],
                           self.valor_sin_chats,
                           info=t("Cuántos minutos espera desde que se movió el último chat. Vuelve sola apenas uno se "
                                  "mueve. Con la barra hasta el final, no se esconde nunca.")))
        self.cargar_isla()
        return pagina

    def ir_a_parte_isla(self, clave: str) -> None:
        i = self.pestanas_isla.claves.index(clave)
        direccion = 1 if i > self.partes_isla.actual else -1
        # Escondida, la parte quedó con otro ancho, y sus filas plegables se miden según el ancho: sin esto podían
        # aparecer con el alto de cuando el texto se cortaba en dos renglones.
        hoja = self.partes_isla.lista[i]
        hoja.resize(self.partes_isla.width(), hoja.sizeHint().height())
        for caja in (hoja.layout(), *(grupo.layout() for grupo in hoja.findChildren(Grupo))):
            caja.activate()
        for plegable in hoja.findChildren(Plegable):
            plegable.ubicar()
        self.partes_isla.mostrar(i, direccion, True, None if paneles.VIDRIO else C["fondo"])

    NUNCA = 61  # la barra de los minutos llega a 60; un paso más, y no se esconde

    def cambiar_sin_chats(self, minutos: int) -> None:
        if minutos < self.NUNCA:
            self.config["barra"]["minutos_sin_chats"] = minutos
        self.cambiar_isla("esconder_sin_chats", minutos < self.NUNCA)

    def cambiar_muestra(self, clave: str) -> None:
        """"Nada" apaga el texto y deja guardado lo último que mostraba."""
        self.config["barra"]["tiempo"] = clave != "nada"
        self.cambiar_isla("muestra", clave if clave != "nada" else self.config["barra"]["muestra"])

    def cargar_isla(self) -> None:
        """Pone en los controles lo que dice la config (al abrir, al restablecer y si el ícono la apaga)."""
        if not hasattr(self, "valor_sin_chats"):
            return
        isla = self.config["barra"]
        for clave, control in self.isla.items():
            control.blockSignals(True)
            if isinstance(control, Segmentos):
                control.elegir(str(isla[clave]), animar=False)
            elif isinstance(control, QSlider):
                nunca = clave == "minutos_sin_chats" and not isla["esconder_sin_chats"]
                control.setValue(self.NUNCA if nunca else isla[clave])
            else:
                control.setChecked(isla[clave])
            control.blockSignals(False)
        if not isla["tiempo"]:
            self.isla["muestra"].elegir("nada", animar=False)
        self.reflejar_isla()

    def reflejar_isla(self) -> None:
        isla = self.config["barra"]
        # Debajo del nombre, qué muestra la elegida (una sola frase por vez).
        explica = {"falta": t("Cuánto le falta para terminar, más o menos."),
                   "lleva": t("Hace cuánto que está con tu pedido."),
                   "tareas": t("Cuántas terminó de su lista. Si no armó una, el tiempo que lleva."),
                   "herramienta": t("Qué está usando en ese momento, como Edit o Bash."),
                   "tokens": t("Cuántos gastó en tu pedido."),
                   "nada": t("Solo los ojos y las sesiones.")}
        de_vidrio = isla["estilo"] == "vidrio"
        self.si_liso.abrir(not de_vidrio)
        self.si_vidrio.abrir(de_vidrio and ventanas.ES_WINDOWS)
        self.si_desenfoca.abrir(de_vidrio and isla["desenfoque"] and ventanas.ES_WINDOWS)
        self.color_liso.sincronizar()
        self.isla["estilo"].update()  # (dibuja la lisa con el color elegido)
        self.valor_opacidad.setText(f"{isla['opacidad']} %")
        self.valor_sin_chats.setText(idiomas.unidades(f"{isla['minutos_sin_chats']} min") if isla["esconder_sin_chats"] else t("Nunca"))
        self.fila_opacidad.setEnabled(isla["desenfoque"])
        self.fila_muestra.detalle.setText(explica[isla["muestra"] if isla["tiempo"] else "nada"])
        if hasattr(self, "pastilla"):  # (al armar las páginas todavía no está)
            self.pastilla.actualizar()

    def cambiar_isla(self, clave: str, nuevo) -> None:
        if clave == "filas":
            nuevo = int(nuevo)
        self.config["barra"][clave] = nuevo
        self.reflejar_isla()
        if clave == "activa":  # como el ícono: al instante y sobre lo que haya en disco
            try:
                disco = m.cargar_config()
                disco["barra"]["activa"] = bool(nuevo)
                m.guardar_config(disco)
            except OSError as e:
                m.log(f"[ajustes] no se pudo guardar: {e}")
            self.reflejar_destinos()
            self.refrescar_vista()
            return
        self.cambio()

    # Uso: el análisis de los transcripts corre en un hilo y llega por al_analizar

    def pagina_uso(self) -> QWidget:
        pagina, caja = self.hoja()
        caja.setContentsMargins(0, 4, 14, 6)  # justa: con los límites arriba entra entera en la ventana de siempre
        self.seg_lapso = Segmentos({clave: t(texto) for clave, texto in paneles.BOTON_LAPSO.items()}, suave=True)
        self.seg_lapso.elegir(self.config["uso"]["lapso"], animar=False)
        self.seg_lapso.elegido.connect(self.cambiar_lapso)
        self.uso = paneles.Uso(self.seg_lapso, self.config["uso"]["lapso"])
        self.boton_semana = QPushButton(t("Ver tu semana"), clicked=wrapped.abrir)
        self.boton_semana.setToolTip(t("Tu semana con Claude"))
        self.uso.arriba.addSpacing(10)
        self.uso.arriba.addWidget(self.boton_semana)
        caja.addWidget(self.uso)
        self.op_semana, fila = opcion("Avisarme los lunes cuando mi semana está lista",
                                      lambda v: self.cambiar_grupo("uso", "avisar_semana", v))
        grupo = Grupo()
        grupo.agregar(fila)
        margen = QHBoxLayout()  # al ras de las tarjetas, que tienen su sombra adentro
        margen.setContentsMargins(paneles.SOMBRA, 2, paneles.SOMBRA, paneles.SOMBRA)
        margen.addWidget(grupo)
        caja.addLayout(margen)
        caja.addStretch(1)
        return pagina

    def ancho_final_uso(self) -> int:
        """Lo que va a medir Uso con la vista previa plegada. Sale de la fila entera, que no depende de cómo
        venga el plegado ni del ancho mínimo de la página."""
        ancho = self.cuerpo.geometry().width()
        if ancho <= 0:  # todavía no se acomodó la ventana
            return self.uso.width()
        barra = self.paginas.lista[self.paginas.actual].verticalScrollBar()
        return ancho - 14 - (barra.width() if barra.isVisible() else 0)  # 14: el margen derecho de hoja()

    def cambiar_lapso(self, clave: str) -> None:
        self.uso.elegir(clave)
        self.cambiar_grupo("uso", "lapso", clave)

    def programar_uso(self) -> None:
        """Mientras se mira Uso, los datos se vuelven a leer cada pocos segundos (solo lo nuevo
        de cada transcript: es barato). Afuera de esa sección, nada."""
        if list(PAGINAS)[self.pagina] not in DE_DATOS:
            self.timer_uso.stop()
            return
        if not self.timer_uso.isActive():
            self.timer_uso.start(paneles.VIVO * 1000)
        if self.analizado is None or time.monotonic() - self.analizado >= paneles.VIVO:
            self.analizar()

    def analizar(self) -> None:
        if self.sender() is self.timer_uso and (self.isMinimized() or not self.isVisible()):
            return  # minimizada no hace falta
        if self.analista.pedir():
            self.analizado = time.monotonic()

    def al_analizar(self, informe) -> None:
        self.uso.mostrar(informe)

    # Proyectos: ramas, carpetas y qué está subido de cada repo (repos.py lee git en un hilo)

    def pagina_proyectos(self) -> QWidget:
        pagina, caja = self.hoja()
        grupo = Grupo()
        caja.addWidget(grupo)
        self.seguir_proyectos, fila_seguir = opcion("Seguir mis proyectos", self.cambiar_proyectos, info=t(
            "Mientras mirás esta sección, lee tus repos con tu git y cada cinco minutos les hace un git fetch para "
            "saber qué hay en GitHub. Apagado no hace ninguna de las dos cosas."))
        grupo.agregar(fila_seguir)
        self.proyectos_apagado = ayuda("Está apagado: no se leen tus repos ni se les hace git fetch.")
        caja.addWidget(self.proyectos_apagado)
        caja.addSpacing(6)
        self.proyectos = proyectos.Proyectos()
        caja.addWidget(self.proyectos)
        caja.addStretch(1)
        self.revisor = proyectos.Revisor(self)
        self.revisor.listo.connect(self.proyectos.mostrar)
        self.revisor.buscando.connect(self.proyectos.buscar)
        self.proyectos.revisar.connect(lambda: self.revisor.pedir(github=True, forzar=True))
        self.timer_proyectos = QTimer(self, timeout=self.revisar_proyectos)
        return pagina

    def programar_proyectos(self) -> None:
        """Solo mientras se mira Proyectos: git se lee cada pocos segundos y GitHub cada cinco minutos."""
        if list(PAGINAS)[self.pagina] != "proyectos" or not self.config["proyectos"]["activo"]:
            self.timer_proyectos.stop()
            return
        if not self.timer_proyectos.isActive():
            self.timer_proyectos.start(proyectos.VIVO * 1000)
            self.revisor.pedir(github=False)  # lo de la compu, ya; GitHub en la próxima vuelta

    def cambiar_proyectos(self, si: bool) -> None:
        self.cambiar_grupo("proyectos", "activo", si)
        self.programar_proyectos()

    def reflejar_proyectos(self) -> None:
        si = self.config["proyectos"]["activo"]
        self.revisor.prender(si)
        self.proyectos.setVisible(si)
        self.proyectos_apagado.setVisible(not si)

    def revisar_proyectos(self) -> None:
        if self.isMinimized() or not self.isVisible():
            return
        self.revisor.pedir(github=True)

    @staticmethod
    def hoja() -> tuple[QWidget, QVBoxLayout]:
        pagina = QWidget()
        caja = QVBoxLayout(pagina)
        caja.setContentsMargins(0, 4, 14, 28)
        caja.setSpacing(6)
        return pagina, caja

    @staticmethod
    def tarjeta() -> tuple[Grupo, QVBoxLayout]:
        """Una tarjeta con aire adentro, para galerías y botones que no son filas."""
        grupo = Grupo()
        interior = QWidget()
        caja = QVBoxLayout(interior)
        caja.setContentsMargins(12, 12, 12, 12)
        caja.setSpacing(8)
        grupo.agregar(interior)
        return grupo, caja

    # sin la barra del sistema (Windows): la franja de arriba hace de barra para arrastrar la ventana

    def en_cabecera(self, evento) -> bool:
        return (marco.ACTIVO and evento.button() == Qt.MouseButton.LeftButton
                and evento.position().y() < 60)

    def mousePressEvent(self, evento) -> None:
        if self.en_cabecera(evento):
            marco.arrastrar(self)
        else:
            super().mousePressEvent(evento)

    def mouseDoubleClickEvent(self, evento) -> None:
        if self.en_cabecera(evento):
            marco.alternar_maximizada(self)
        else:
            super().mouseDoubleClickEvent(evento)

    def nativeEvent(self, tipo, mensaje):
        # (False, 0) y no super().nativeEvent: en PyQt6 llamar al original rompe el programa.
        if self.vidrio is not None:
            numero = marco.mensaje_de(tipo, mensaje)
            if numero == marco.WM_ENTERSIZEMOVE:  # empieza a arrastrarla o a estirarla
                self.moviendo = True
                self.soltar_vidrio()
            elif numero == marco.WM_EXITSIZEMOVE:
                self.moviendo = False
                self.timer_vidrio.start()
            elif numero == marco.WM_WINDOWPOSCHANGED and not self.moviendo:  # (también al pasar adelante de otra)
                self.timer_vidrio.start()
        respuesta = marco.evento_nativo(self, tipo, mensaje)
        return respuesta if respuesta is not None else (False, 0)

    def franja_version(self) -> QFrame:
        """El cartelito que se abre al tocar la píldora de la versión: qué trae y el botón para actualizar."""
        # Ventana emergente transparente (para las esquinas redondeadas y la sombra) con el marco dibujado adentro.
        self.franja = QWidget(self)
        self.franja.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
                                   | Qt.WindowType.NoDropShadowWindowHint)
        self.franja.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.franja.setFixedWidth(340 + 2 * self.SOMBRA)
        exterior = QVBoxLayout(self.franja)
        exterior.setContentsMargins(self.SOMBRA, self.SOMBRA, self.SOMBRA, self.SOMBRA)
        self.franja_marco = marco_franja = QFrame(objectName="franja")
        sombra = QGraphicsDropShadowEffect(marco_franja, blurRadius=26, xOffset=0, yOffset=6)
        sombra.setColor(QColor(0, 0, 0, 90))
        marco_franja.setGraphicsEffect(sombra)
        exterior.addWidget(marco_franja)
        caja = QVBoxLayout(marco_franja)
        caja.setContentsMargins(20, 18, 20, 16)
        caja.setSpacing(0)
        self.franja_titulo = QLabel(objectName="franja_titulo", wordWrap=True)
        self.franja_texto = QLabel(objectName="ayuda", wordWrap=True)
        self.franja_puntos = Novedades()
        self.franja_avance = Avance()
        self.boton_actualizar = QPushButton(t("Actualizar ahora"), objectName="primario",
                                            clicked=self.empezar_actualizacion)
        self.boton_novedades = QPushButton(t("Ver novedades"), objectName="enlace", clicked=lambda: self.abrir_enlace(
            (self.version or {}).get("pagina") or actualizacion.PAGINA))
        self.boton_ahora_no = QPushButton(t("Ahora no"), objectName="enlace", clicked=self.ignorar_version)
        for boton in (self.boton_actualizar, self.boton_novedades, self.boton_ahora_no):
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
        self.boton_actualizar.setMinimumHeight(38)  # a todo el ancho: no se corta en ningún idioma
        caja.addWidget(self.franja_titulo)
        caja.addSpacing(2)
        caja.addWidget(self.franja_texto)
        caja.addWidget(self.franja_puntos)
        caja.addWidget(self.franja_avance)
        self.franja_botones = QWidget()  # mientras se actualiza no están: no hay nada que elegir
        caja.addWidget(self.franja_botones)
        botones = QVBoxLayout(self.franja_botones)
        botones.setContentsMargins(0, 16, 0, 0)
        botones.setSpacing(8)
        botones.addWidget(self.boton_actualizar)
        abajo = QHBoxLayout()
        abajo.setContentsMargins(4, 0, 4, 0)
        abajo.addWidget(self.boton_novedades)
        abajo.addStretch(1)
        abajo.addWidget(self.boton_ahora_no)
        botones.addLayout(abajo)
        return self.franja

    SOMBRA = 28  # lugar para la sombra del cartelito, a cada lado

    def acomodar_franja(self) -> None:
        """A la medida de lo que dice, debajo de la píldora de la versión y alineado a su borde derecho."""
        for x in (self.franja_titulo, self.franja_texto):  # (con renglones que se cortan, Qt no la calcula solo)
            x.ensurePolished()
            x.setFixedHeight(x.heightForWidth(300))
        for x in (self.franja_puntos, self.franja_botones, self.franja_marco):
            x.layout().invalidate()
            x.layout().activate()
        self.franja.setFixedHeight(self.franja_marco.layout().sizeHint().height() + 2 * self.SOMBRA)
        abajo_derecha = self.boton_novedad.mapToGlobal(self.boton_novedad.rect().bottomRight())
        self.franja.move(abajo_derecha.x() - self.franja.width() + self.SOMBRA - 4, abajo_derecha.y() + 8 - self.SOMBRA)

    def decir_en_franja(self, titulo: str, texto: str = "", puntos: list[str] = (), avance: float | None = None) -> None:
        """Lo que dice el cartelito: la versión nueva con lo que trae, o cómo va la actualización."""
        self.franja_titulo.setText(titulo)
        self.franja_texto.setText(texto)
        self.franja_texto.setVisible(bool(texto))
        self.franja_puntos.poner(puntos)
        self.franja_avance.poner(avance)
        self.franja_botones.setVisible(avance is None)
        self.acomodar_franja()

    def abrir_franja(self) -> None:
        self.acomodar_franja()
        self.franja.show()
        self.franja.raise_()

    def pagina_avisos(self) -> QWidget:
        """Qué eventos avisan, con qué sonido, y cuándo callarse."""
        pagina, caja = self.hoja()

        self.sin_avisos = ayuda("Así no te va a llegar ningún aviso: la Dynamic Island y la mascota están apagadas.")
        self.sin_avisos.setContentsMargins(0, 0, 0, 12)
        caja.addWidget(self.sin_avisos)
        caja.addWidget(seccion("Dónde llegan"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.seg_avisos_en = segmentado({"mascota": "Mascota", "isla": "Dynamic Island", "ambas": "Las dos"},
                                        self.cambiar_avisos_en)
        grupo.agregar(Fila("Quién avisa", self.seg_avisos_en, info=t(
            "Dynamic Island: la isla se estira con el aviso y la mascota queda apagada. Mascota o Las dos: la mascota "
            "se prende.")))
        caja.addSpacing(16)

        caja.addWidget(seccion("Eventos"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.volumen = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, singleStep=5, pageStep=10)
        self.valor_volumen = valor()
        self.volumen.valueChanged.connect(self.cambiar_volumen)
        self.volumen.sliderReleased.connect(self.escuchar)
        self.fila_volumen = grupo.agregar(Fila("Volumen", self.volumen, self.valor_volumen,
                                               info=t("En 0 no suena ningún aviso.")))
        nombres = {"ninguno": t("Sin sonido"), **{c: t(n) for c, (n, _) in sprites.SONIDOS.items()}}
        self.tabla = grupo.agregar(TablaEventos(nombres))
        self.tabla.elegido.connect(self.ver_estado)
        self.pantalla_estado, self.sonidos_evento = self.tabla.pantalla, self.tabla.sonido
        for estado in ESTADOS_ORDEN:
            self.tabla.pantalla[estado].toggled.connect(
                lambda v, e=estado: self.cambiar_grupo("eventos", m.EVENTO_POR_ESTADO[e], v))
            combo = self.tabla.sonido[estado]
            combo.currentIndexChanged.connect(lambda _, e=estado, cb=combo: self.cambiar_sonido(e, cb.currentData()))
            self.tabla.escuchar[estado].clicked.connect(lambda _=False, e=estado: self.escuchar(e))
        for estado in ("limite", "error"):  # los dos salen del mismo hook (StopFailure)
            self.tabla.pantalla[estado].setToolTip(t("Límite y Error se prenden y se apagan juntos en la pantalla."))
        caja.addWidget(ayuda("Tocá un evento para verlo en la vista previa."))

        caja.addSpacing(16)
        caja.addWidget(seccion("No molestar"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.no_molestar = Interruptor()
        self.no_molestar.toggled.connect(lambda v: self.cambiar_grupo("no_molestar", "activo", v))
        self.desde, self.hasta = QTimeEdit(displayFormat="HH:mm"), QTimeEdit(displayFormat="HH:mm")
        for hora in (self.desde, self.hasta):  # sin los botoncitos: se escribe o se usa la ruedita
            hora.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            hora.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hora.setFixedWidth(66)
            hora.setToolTip(t("Escribí la hora o cambiala con la ruedita del mouse o las flechas"))
        self.desde.timeChanged.connect(lambda h: self.cambiar_grupo("no_molestar", "desde", h.toString("HH:mm")))
        self.hasta.timeChanged.connect(lambda h: self.cambiar_grupo("no_molestar", "hasta", h.toString("HH:mm")))
        grupo.agregar(Fila("Silenciar entre", self.desde, QLabel(t("y")), self.hasta, self.no_molestar))

        caja.addSpacing(16)
        avanzado = Desplegable("Avanzado")
        self.enfocada, fila_foco = opcion("No avisar si la terminal o el editor de Claude ya tiene el foco",
                                          lambda v: self.cambiar("omitir_si_enfocada", v))
        avanzado.agregar_fila(fila_foco)
        self.umbral = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=300, singleStep=5, pageStep=30)
        self.valor_umbral = valor()
        self.umbral.valueChanged.connect(lambda v: self.cambiar("umbral_segundos", v))
        avanzado.agregar_fila(Fila("Avisar «terminó» solo si la tarea duró más de", self.umbral,
                                   self.valor_umbral, debajo=True))
        self.espera = QSlider(Qt.Orientation.Horizontal, minimum=5, maximum=120, singleStep=5, pageStep=15)
        self.valor_espera = valor()
        self.espera.valueChanged.connect(lambda v: self.cambiar("espera_permiso", v))
        self.fila_espera = avanzado.agregar_fila(Fila("Esperar mi respuesta a un permiso", self.espera,
                                                      self.valor_espera, debajo=True))
        caja.addWidget(avanzado)
        caja.addStretch(1)
        return pagina

    def pagina_mascota(self) -> QWidget:
        """La mascota entera en una página: prenderla, su estilo y su color, dónde aparece y, plegado, el resto."""
        pagina, caja = self.hoja()
        grupo = Grupo()
        caja.addWidget(grupo)
        self.mascota, fila_mascota = opcion("Mostrar la mascota", self.cambiar_mascota, info=t(
            "Un personaje que aparece en una esquina con cada aviso. Apagada no sale nunca: los avisos y los "
            "permisos quedan en la Dynamic Island."))
        grupo.agregar(fila_mascota)
        self.permisos, self.fila_permisos = opcion(
            "Permitir o denegar desde su cartel", lambda v: self.cambiar("permisos_desde_mascota", v),
            info=t("Si la isla también aprueba permisos y está a la vista, el pedido va a la isla."))
        grupo.agregar(self.fila_permisos)

        caja.addSpacing(16)
        caja.addWidget(seccion("Estilo y color"))
        tarjeta, interior = self.tarjeta()
        self.galeria_estilos = Galeria(QSize(72, 63), ancho=93)
        self.galeria_estilos.elegido.connect(self.cambiar_estilo)
        interior.addWidget(self.galeria_estilos)
        cabeza = QHBoxLayout()
        cabeza.setSpacing(6)
        self.nombre_color = QLabel()
        cabeza.addWidget(self.nombre_color)
        cabeza.addWidget(BotonInfo(t("Cada estilo guarda su propio color. También son los de los ojos de la Dynamic "
                                     "Island y los de esta ventana.")))
        cabeza.addStretch(1)
        interior.addLayout(cabeza)
        self.grupo_color = QButtonGroup(self)
        self.muestras = {}
        filas_color = [[]]  # por tono, y los neutros en otra fila
        for color_id in sprites.ORDEN_COLORES:
            if color_id is None:
                filas_color.append([])
            else:
                filas_color[-1].append(color_id)
        for colores in filas_color:
            interior.addLayout(self.fila_de_muestras(colores, self.grupo_color, self.muestras, "color"))
        self.bloque_piel = QWidget()  # solo el Ninja: la cara se le ve por la franja de la máscara
        piel = QVBoxLayout(self.bloque_piel)
        piel.setContentsMargins(0, 8, 0, 0)
        piel.setSpacing(6)
        self.nombre_piel = QLabel()
        piel.addWidget(self.nombre_piel)
        self.grupo_piel = QButtonGroup(self)
        self.muestras_piel = {}
        piel.addLayout(self.fila_de_muestras(sprites.PIELES, self.grupo_piel, self.muestras_piel, "piel"))
        interior.addWidget(self.bloque_piel)
        caja.addWidget(tarjeta)

        self.bloque_mascota = QWidget()  # lo que solo importa si aparece
        resto = QVBoxLayout(self.bloque_mascota)
        resto.setContentsMargins(0, 16, 0, 0)
        resto.setSpacing(16)
        grupo = Grupo()
        self.selector = SelectorEsquina()
        self.selector.cambio.connect(lambda e: self.cambiar("esquina", e))
        fila_esquina = grupo.agregar(Fila("Esquina de la pantalla", self.selector, alto=146))
        self.nombre_esquina = fila_esquina.detalle
        self.nombre_esquina.show()
        resto.addWidget(grupo)

        avanzado = Desplegable("Avanzado")
        self.seg_modo = segmentado({"aviso": "Aviso", "compania": "Compañera"}, self.cambiar_modo)
        avanzado.agregar_fila(Fila("Modo", self.seg_modo, info=t(
            "Aviso: aparece desde el borde y se va sola. Compañera: vive sobre el Dock (arrastrala a donde "
            "quieras), crece para avisarte y se duerme si se termina el límite de uso." if m.MAC else
            "Aviso: aparece desde el borde y se va sola. Compañera: vive sobre la barra de tareas (arrastrala a "
            "donde quieras), crece para avisarte y se duerme si se termina el límite de uso.")))
        self.tamano = QSlider(Qt.Orientation.Horizontal, minimum=m.TAMANOS[0], maximum=m.TAMANOS[1], pageStep=1)
        self.valor_tamano = valor()
        self.tamano.valueChanged.connect(lambda v: self.cambiar("tamano", v))
        avanzado.agregar_fila(Fila("Tamaño", self.tamano, self.valor_tamano))
        self.duracion = QSlider(Qt.Orientation.Horizontal, minimum=2, maximum=30)
        self.valor_duracion = valor()
        self.duracion.valueChanged.connect(lambda v: self.cambiar("duracion", v))
        avanzado.agregar_fila(Fila("Duración en pantalla", self.duracion, self.valor_duracion))
        self.vestuario = {}
        for parte, texto in VESTUARIO.items():
            combo = self.vestuario[parte] = QComboBox()
            combo.setMinimumWidth(150)
            for clave, nombre in sprites.OPCIONES[parte].items():
                combo.addItem(t(nombre), clave)
            combo.currentIndexChanged.connect(lambda _, p=parte, cb=combo: self.cambiar_aspecto(p, cb.currentData()))
            avanzado.agregar_fila(Fila(texto, combo))
        ancho = max(combo.sizeHint().width() for combo in self.vestuario.values())
        for combo in self.vestuario.values():  # las tres iguales, según lo más largo en este idioma
            combo.setMinimumWidth(max(150, ancho))
        self.resumen, fila_resumen = opcion("Mostrar el último mensaje de Claude",
                                            lambda v: self.cambiar_grupo("contenido", "resumen", v))
        avanzado.agregar_fila(fila_resumen)
        resto.addWidget(avanzado)
        caja.addWidget(self.bloque_mascota)
        caja.addStretch(1)
        return pagina

    def fila_de_muestras(self, claves, grupo: QButtonGroup, guardar: dict, parte: str) -> QHBoxLayout:
        """Una fila de circulitos de color (o de piel) que se eligen de a uno."""
        muestras = QHBoxLayout()
        muestras.setSpacing(4)
        for clave in claves:
            muestra = guardar[clave] = MuestraColor(clave, pieles=parte == "piel")
            muestra.clicked.connect(lambda _, c=clave: self.cambiar_aspecto(parte, c))
            grupo.addButton(muestra)
            muestras.addWidget(muestra)
        muestras.addStretch(1)
        return muestras

    def pagina_general(self) -> QWidget:
        pagina, caja = self.hoja()

        caja.addWidget(seccion("Apariencia"))
        grupo = Grupo()
        caja.addWidget(grupo)
        # Un solo renglón con el idioma elegido: los demás se abren debajo, así se pueden sumar sin cargar la página.
        self.renglon_idioma = RenglonIdioma()
        self.renglon_idioma.mostrar(idiomas.actual())
        self.plegable_idioma = Plegable(False, al_mover=self.renglon_idioma.girar)
        self.renglon_idioma.clicked.connect(lambda: self.plegable_idioma.abrir(not self.plegable_idioma.abierto))
        self.rejilla_idioma = RejillaIdiomas(idiomas.actual())
        self.plegable_idioma.agregar(self.rejilla_idioma)
        grupo.agregar(self.renglon_idioma)
        grupo.agregar(self.plegable_idioma)
        # Se ve la marca llegar, se cierra, y recién ahí la ventana se rearma con los textos nuevos: si se rearmara
        # abierta, la página saltaría. (Si se tocan dos idiomas seguidos, vale el último.)
        self.timer_cerrar_idioma = QTimer(self, singleShot=True, interval=200,
                                          timeout=lambda: self.plegable_idioma.abrir(False))
        self.timer_idioma = QTimer(self, singleShot=True, interval=540,
                                   timeout=lambda: self.cambiar_idioma(self.rejilla_idioma.actual))
        self.rejilla_idioma.elegido.connect(self.al_elegir_idioma)
        self.seg_tema = segmentado({"oscuro": "Oscuro", "claro": "Claro", "acento": "Acento"}, self.cambiar_tema)
        grupo.agregar(Fila("Tema", self.seg_tema, info=t(
            "El cartel del aviso y esta ventana. Acento pinta el cartel con el color de cada estado.")))

        caja.addSpacing(16)
        caja.addWidget(seccion("En toda la app"))
        grupo = Grupo()
        caja.addWidget(grupo)
        # Junta dos opciones que antes estaban por separado (la de la isla y la de la mascota).
        self.pantalla_completa, fila_pc = opcion(
            "Silencio en pantalla completa", self.cambiar_pantalla_completa,
            info=t("Juegos, videos y presentaciones: no salen avisos y la Dynamic Island se esconde. Una ventana "
                   "maximizada no cuenta."))
        grupo.agregar(fila_pc)

        caja.addSpacing(16)
        caja.addWidget(seccion("Ícono en la barra de menús" if m.MAC else "Ícono junto al reloj"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.inicio, fila_inicio = opcion(
            "Abrir al iniciar sesión" if os.name != "nt" else "Abrir al iniciar Windows", self.cambiar_inicio,
            info=t("Click en el ícono de la mascota (en la barra de menús) para volver a estos ajustes o silenciar "
                   "los avisos." if m.MAC else
                   "Click en el ícono de la mascota (junto al reloj) para volver a estos ajustes; click derecho "
                   "para silenciar los avisos."))
        grupo.agregar(fila_inicio)

        caja.addSpacing(16)
        caja.addWidget(seccion("Con qué anda"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.boton_codex = QPushButton(t("Conectar"), clicked=self.conectar_codex)
        self.boton_agy = QPushButton(t("Conectar"), clicked=self.conectar_agy)
        self.filas_agentes = {"claude": grupo.agregar(Fila("Claude Code", detalle=" ")),
                              "codex": grupo.agregar(Fila("Codex", self.boton_codex, detalle=" ")),
                              "cursor": grupo.agregar(Fila("Cursor", detalle=" ")),
                              "agy": grupo.agregar(Fila("Antigravity CLI", self.boton_agy, detalle=" "))}
        self.limites_agy, self.fila_limites_agy = opcion(
            "Límites de Antigravity", lambda v: self.cambiar_grupo("antigravity", "limites", v),
            info=t("Mientras usás agy, cada cinco minutos corre agy usage, que le pregunta a Google cuánto va usado de tu "
                   "plan. Apagado no pregunta nada y esos límites no se muestran. Necesita la Dynamic Island prendida."))
        grupo.agregar(self.fila_limites_agy)
        self.reflejar_agentes()

        caja.addSpacing(16)
        caja.addWidget(seccion("Actualizaciones"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.buscar_versiones, fila_versiones = opcion("Avisarme cuando haya una versión nueva",
                                                       lambda v: self.cambiar_grupo("actualizaciones", "buscar", v))
        grupo.agregar(fila_versiones)
        self.boton_buscar = QPushButton(t("Buscar ahora"), clicked=lambda: self.buscar_version(forzar=True))
        fila_buscar = grupo.agregar(Fila("", self.boton_buscar, detalle=" "))
        self.estado_version = fila_buscar.detalle
        self.estado_version.show()
        caja.addWidget(ayuda("WaveMascot no manda nada tuyo a ningún lado. Usa internet solo para tres cosas: preguntarle "
                             "a GitHub cuál es la última versión (se apaga acá); mientras mirás Proyectos, hacer un git "
                             "fetch de tus repos (se apaga ahí); y, si prendés los límites de Antigravity, pedírselos a "
                             "agy, que se los pregunta a Google."))

        caja.addSpacing(22)
        caja.addWidget(QPushButton(t("Restablecer valores"), clicked=self.restablecer), 0, Qt.AlignmentFlag.AlignLeft)

        caja.addSpacing(22)
        caja.addWidget(seccion("Desinstalar"))
        grupo = Grupo()
        caja.addWidget(grupo)
        self.boton_desinstalar = QPushButton(t("Desinstalar"), objectName="peligro", clicked=self.desinstalar)
        grupo.agregar(Fila("Sacar WaveMascot de esta computadora", self.boton_desinstalar, detalle=t(
            "Borra la app, sus accesos y solo sus hooks. Los tuyos quedan como estaban.")))
        caja.addStretch(1)
        return pagina

    def reflejar_agentes(self) -> None:
        """Con qué programas está conectada y qué falta en cada uno."""
        import instalador

        try:
            hooks = json.loads((seguimiento.carpeta_claude() / "settings.json").read_text(encoding="utf-8-sig"))["hooks"]
            claude = any(instalador.es_hook_nuestro(h) for g in hooks.get("Stop") or () for h in g.get("hooks") or ())
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            claude = False
        hay_codex = agentes.carpeta_codex().is_dir()
        codex = hay_codex and instalador.codex_conectado(*instalador.esta_instalacion())
        hay_agy = agentes.carpeta_agy().is_dir()
        agy = hay_agy and instalador.agy_conectado(*instalador.esta_instalacion())
        textos = {
            "claude": t("Conectado") if claude else t("Sin conectar: volvé a instalar WaveMascot"),
            "codex": (t("No está instalado en esta computadora") if not hay_codex else t("Sin conectar") if not codex
                      else t("Conectado") if agentes.visto("codex")
                      else t("Falta un paso: abrí Codex, escribí /hooks y aprobá los de WaveMascot")),
            "cursor": (t("Conectado. Los permisos se contestan en Cursor.") if agentes.visto("cursor")
                       else t("Anda solo: usa los hooks de Claude Code") if (Path.home() / ".cursor").is_dir()
                       else t("No está instalado en esta computadora")),
            "agy": (t("No está instalado en esta computadora") if not hay_agy else t("Sin conectar") if not agy
                    else t("Conectado. Los permisos se contestan en la terminal."))}
        for agente, texto in textos.items():
            self.filas_agentes[agente].detalle.setText(texto)
        self.boton_codex.setVisible(hay_codex and not codex)
        self.boton_agy.setVisible(hay_agy and not agy)
        self.fila_limites_agy.setVisible(hay_agy)

    def conectar_codex(self) -> None:
        import instalador

        try:
            m.log("[ajustes] " + instalador.conectar_codex_despues())
        except (instalador.ErrorInstalacion, OSError) as e:
            m.log(f"[ajustes] no se pudo conectar con Codex: {e}")
            QMessageBox.warning(self, "Codex", str(e))
        self.reflejar_agentes()

    def conectar_agy(self) -> None:
        import instalador

        try:
            m.log("[ajustes] " + instalador.conectar_agy_despues())
        except (instalador.ErrorInstalacion, OSError) as e:
            m.log(f"[ajustes] no se pudo conectar con Antigravity: {e}")
            QMessageBox.warning(self, "Antigravity CLI", str(e))
        self.reflejar_agentes()

    def panel_vista(self) -> QWidget:
        self.columna_vista = ColumnaVista(ANCHO_VISTA)
        columna = QVBoxLayout(self.columna_vista.interior)
        columna.setContentsMargins(22, 0, 0, 0)
        columna.setSpacing(10)
        columna.addWidget(seccion("Vista previa"))
        self.vista = VistaPrevia()
        columna.addWidget(self.vista, 1)
        self.probar = QPushButton(objectName="primario", clicked=self.probar_aviso)
        self.probar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.probar.setToolTip(t("Muestra el aviso real en tu pantalla, con lo guardado."))
        columna.addWidget(self.probar)
        return self.columna_vista

    # datos <-> controles

    def cargar_en_controles(self) -> None:
        c = self.config
        self.cargar_isla()
        controles = [self.duracion, self.volumen, self.tamano, self.inicio, self.no_molestar, self.mascota,
                     self.desde, self.hasta, self.pantalla_completa, self.enfocada, self.umbral, self.permisos,
                     self.espera, self.resumen, self.seguir_proyectos, self.op_semana, *self.sonidos_evento.values(), self.buscar_versiones,
                     self.limites_agy,
                     *self.pantalla_estado.values()]
        for control in controles:
            control.blockSignals(True)
        self.selector.esquina = c["esquina"]
        self.selector.update()
        self.duracion.setValue(round(c["duracion"]))
        self.volumen.setValue(c["volumen"] if c["sonido"] else 0)  # en 0: sin sonido
        self.tamano.setValue(c["tamano"])
        self.inicio.setChecked(bandeja.inicio_automatico())
        self.mascota.setChecked(c["mascota"])
        self.resumen.setChecked(c["contenido"]["resumen"])
        nm = c["no_molestar"]
        self.no_molestar.setChecked(nm["activo"])
        self.desde.setTime(QTime.fromString(nm["desde"], "HH:mm"))
        self.hasta.setTime(QTime.fromString(nm["hasta"], "HH:mm"))
        # Junta dos: prendida solo si las dos lo están (al tocarla se igualan).
        self.pantalla_completa.setChecked(nm["pantalla_completa"] and c["barra"]["pantalla_completa"])
        self.enfocada.setChecked(c["omitir_si_enfocada"])
        self.umbral.setValue(c["umbral_segundos"])
        self.permisos.setChecked(c["permisos_desde_mascota"])
        self.espera.setValue(c["espera_permiso"])
        for estado, combo in self.sonidos_evento.items():
            combo.setCurrentIndex(max(0, combo.findData(c["sonidos"][estado])))
        for estado, interruptor in self.pantalla_estado.items():
            interruptor.setChecked(c["eventos"][m.EVENTO_POR_ESTADO[estado]])
        self.seg_modo.elegir(c["modo"], animar=False)
        self.seguir_proyectos.setChecked(c["proyectos"]["activo"])
        self.op_semana.setChecked(c["uso"]["avisar_semana"])
        self.seg_tema.elegir(c["tema"], animar=False)
        self.tabla.elegir(self.estado_vista, animar=False)
        self.buscar_versiones.setChecked(c["actualizaciones"]["buscar"])
        self.limites_agy.setChecked(c["antigravity"]["limites"])
        for control in controles:
            control.blockSignals(False)
        self.cargar_aspecto()
        self.actualizar_etiquetas()
        self.refrescar_vista()

    def cargar_aspecto(self) -> None:
        """El estilo, el color y el vestuario elegidos, en sus controles (las miniaturas, con el aspecto actual)."""
        dpr = self.devicePixelRatioF()
        aspecto = self.config["aspecto"]
        self.galeria_estilos.cargar([(e, t(nombre), miniatura(sprites.con_estilo(aspecto, e), dpr, escala=1.5))
                                     for e, nombre in sprites.ESTILOS.items()], aspecto["estilo"])
        self.muestras[aspecto["color"]].setChecked(True)
        self.muestras_piel[aspecto["piel"]].setChecked(True)
        self.bloque_piel.setVisible(aspecto["estilo"] == "ninja")
        for parte, combo in self.vestuario.items():
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0, combo.findData(aspecto[parte])))
            combo.blockSignals(False)
        self.icono_cabecera.poner(aspecto)  # los ojos de la mascota elegida

    def actualizar_etiquetas(self) -> None:
        c = self.config
        self.nombre_esquina.setText(t(NOMBRES_ESQUINA[c["esquina"]]))
        self.valor_duracion.setText(idiomas.unidades(f"{round(c['duracion'])} s"))
        self.valor_volumen.setText(f"{c['volumen']} %" if c["sonido"] else t("Sin sonido"))
        self.valor_tamano.setText(t(NOMBRES_TAMANO.get(c["tamano"], "")))
        self.nombre_color.setText(idiomas.rotulo(t("Color"), t(sprites.COLORES[c["aspecto"]["color"]][0])))
        self.nombre_piel.setText(idiomas.rotulo(t("Piel"), t(sprites.PIELES[c["aspecto"]["piel"]][0])))
        self.bloque_mascota.setVisible(c["mascota"])
        self.fila_permisos.setEnabled(c["mascota"])  # apagada, su permiso también se ve apagado (se recuerda cuál era)
        self.permisos.blockSignals(True)
        self.permisos.setChecked(c["mascota"] and c["permisos_desde_mascota"])
        self.permisos.blockSignals(False)
        self.reflejar_proyectos()
        self.probar.setText(t("Probar aviso «{estado}»", estado=t(NOMBRES_ESTADO[self.estado_vista])))
        self.valor_umbral.setText(t("Siempre") if not c["umbral_segundos"] else m.formato_duracion(c["umbral_segundos"]))
        self.valor_espera.setText(idiomas.unidades(f"{c['espera_permiso']} s"))
        self.reflejar_destinos()
        for control in (self.desde, self.hasta):
            control.setEnabled(c["no_molestar"]["activo"])
        for estado in ESTADOS_ORDEN:  # Límite y Error comparten interruptor en la pantalla
            interruptor = self.pantalla_estado[estado]
            interruptor.blockSignals(True)
            interruptor.setChecked(c["eventos"][m.EVENTO_POR_ESTADO[estado]])
            interruptor.blockSignals(False)
            self.sonidos_evento[estado].setEnabled(c["sonido"])
            self.tabla.escuchar[estado].setEnabled(c["sonido"])
        self.tabla.cabeceras["sonido"].setEnabled(c["sonido"])

    def donde_avisa(self) -> str:
        """Quién avisa de verdad: con la isla apagada, la mascota sola (si está prendida)."""
        return self.config["avisos_en"] if self.config["barra"]["activa"] or not self.config["mascota"] else "mascota"

    def reflejar_destinos(self) -> None:
        """Avisos: quién avisa, y una advertencia si no avisa nadie."""
        isla, mascota = self.config["barra"]["activa"], self.config["mascota"]
        self.sin_avisos.setVisible(not isla and not mascota)
        donde = self.donde_avisa()
        if self.seg_avisos_en.actual != donde:
            self.seg_avisos_en.elegir(donde)
        self.seg_avisos_en.repetible = not isla and not mascota  # tocar Dynamic Island la prende
        self.fila_espera.setEnabled(mascota and self.config["permisos_desde_mascota"]
                                    or isla and self.config["barra"]["permisos"])  # el cartel o la isla

    def refrescar_vista(self) -> None:
        c, estado = {**self.config, "avisos_en": self.donde_avisa()}, self.estado_vista
        mensaje, chat, proyecto = t(AUTOMATICO[estado]), t(EJEMPLO["chat"]), t(EJEMPLO["proyecto"])
        datos = [idiomas.unidades("2 min 05 s") if estado == "listo" else "", proyecto, chat]
        botones = ["permitir", "denegar"] if estado == "permiso" and c["permisos_desde_mascota"] else []
        if estado != "renovado":  # la renovación no es de ninguna sesión
            botones.append("enfocar")
        if estado == "renovado":
            datos = ["", "", ""]
        aviso_isla = None
        if estado == "renovado" and c["avisos_en"] != "mascota":
            aviso_isla = {"estado": estado, "mensaje": mensaje, "ventana": 0, "titulo": "Claude Code", "detalle": ""}
        elif c["avisos_en"] != "mascota":  # como lo arma el hook (mascota.main): el chat y, abajo, el mensaje,
            aviso_isla = {"estado": estado, "mensaje": mensaje, "ventana": 1, "titulo": chat,  # cuánto duró y el
                          "detalle": " · ".join(d for d in datos[:2] if d)}                     # proyecto
        self.vista.mostrar(c, estado, mensaje,
                           t(RESUMEN_EJEMPLO[estado]) if c["contenido"]["resumen"] else "",
                           " · ".join(d for d in datos if d), botones, aviso_isla)

    # cambios

    def cambiar(self, clave: str, nuevo) -> None:
        self.config[clave] = nuevo
        self.cambio()

    def cambiar_grupo(self, grupo: str, clave: str, nuevo) -> None:
        self.config[grupo][clave] = nuevo
        self.cambio()

    def cambiar_sonido(self, estado: str, sonido: str) -> None:
        self.config["sonidos"][estado] = sonido
        self.cambio()
        self.escuchar(estado)

    def cambiar_tema(self, tema: str) -> None:
        aplicar_tema(tema, self.config["aspecto"]["estilo"])
        self.cambiar("tema", tema)

    def cambiar_pantalla_completa(self, activo: bool) -> None:
        """Una sola opción para las dos de antes: el silencio de los avisos y esconder la isla."""
        self.config["no_molestar"]["pantalla_completa"] = activo
        self.config["barra"]["pantalla_completa"] = activo
        self.cambio()

    def cambiar_volumen(self, volumen: int) -> None:
        """El volumen hace también de interruptor: en 0 no suena nada (y se recuerda el volumen de antes)."""
        self.config["sonido"] = volumen > 0
        if volumen > 0:
            self.config["volumen"] = volumen
        self.cambio()

    def cambiar_mascota(self, prendida: bool) -> None:
        """El interruptor de la mascota: se guarda al instante, como en el menú del ícono."""
        m.prender_mascota(self.config, prendida)
        self.cambio()
        self.guardar()
        self.timer_modo.start()

    def cambiar_avisos_en(self, donde: str) -> None:
        """"Quién avisa" prende y apaga lo que haga falta: solo la isla es la mascota apagada."""
        if donde != "mascota" and not self.config["barra"]["activa"]:
            self.isla["activa"].setChecked(True)
        self.config["avisos_en"] = donde
        if self.mascota.isChecked() != (donde != "isla"):  # el interruptor de la sección Mascota acompaña
            self.mascota.blockSignals(True)
            self.mascota.setChecked(donde != "isla")
            self.mascota.blockSignals(False)
            self.config["mascota"] = donde != "isla"
            self.timer_modo.start()  # la compañera, si es el modo elegido
        self.cambio()
        self.guardar()

    def cambiar_modo(self, modo: str) -> None:
        self.cambiar("modo", modo)
        # Guardar y abrir la compañera recién cuando terminó de moverse la ventana: lanzar otro programa
        # traba un instante y se notaba como un tirón justo al empezar la animación. (Si se cambia de modo
        # varias veces seguidas, cuenta el último; si se cierra la ventana antes, se aplica al cerrar.)
        self.timer_modo.start()

    def aplicar_modo(self) -> None:
        self.timer_modo.stop()
        if self.timer_guardar.isActive():  # la compañera y el ícono leen config.json
            self.guardar()
        if self.config["mascota"] and self.config["modo"] == "compania":  # si ya está abierta, la nueva se cierra sola
            m.lanzar_desacoplado([str(m.DIR / "mascota.py"), "--compania"])

    def cambiar_aspecto(self, parte: str, opcion: str) -> None:
        """Un color, una piel o una prenda. El color queda guardado para el estilo elegido (normalizar lo copia
        a "colores")."""
        self.config["aspecto"][parte] = opcion
        self.config["aspecto"] = sprites.normalizar(self.config["aspecto"])
        self.cargar_aspecto()
        self.cambio()

    def cambiar_estilo(self, estilo: str) -> None:
        """Otro estilo: su cara, sus animaciones y su color guardado; la ventana toma sus colores."""
        self.config["aspecto"] = sprites.con_estilo(self.config["aspecto"], estilo)
        aplicar_tema(self.config["tema"], estilo)
        self.cargar_aspecto()
        self.cambio()

    def cambio(self) -> None:
        self.actualizar_etiquetas()
        self.refrescar_vista()
        self.estado_guardado.setText(t("Guardando…"))
        self.timer_guardar.start()

    def escuchar(self, estado: str | None = None) -> None:
        if self.config["sonido"]:
            self.sonidos.tocar(self.config["sonidos"][estado or self.estado_vista], self.config["volumen"])

    def ver_estado(self, estado: str) -> None:
        self.estado_vista = estado
        self.tabla.elegir(estado)
        self.actualizar_etiquetas()
        self.refrescar_vista()

    def cambiar_inicio(self, activar: bool) -> None:
        self.setCursor(Qt.CursorShape.WaitCursor)
        try:
            bandeja.activar_inicio_automatico(activar)
            if activar:
                bandeja.lanzar()
        except (OSError, subprocess.SubprocessError) as e:
            m.log(f"[ajustes] no se pudo cambiar el inicio automático: {e}")
            self.estado_guardado.setText(t("No se pudo crear el acceso directo de inicio"))
        finally:
            self.unsetCursor()
            self.inicio.blockSignals(True)
            self.inicio.setChecked(bandeja.inicio_automatico())
            self.inicio.blockSignals(False)

    def restablecer(self) -> None:
        if QMessageBox.question(self, t("Restablecer"), t("¿Volver a los valores por defecto?")) != QMessageBox.StandardButton.Yes:
            return
        idioma = self.config["idioma"]
        self.config = json.loads(json.dumps(m.CONFIG_DEFECTO))  # copia profunda
        self.config["idioma"] = idioma  # el idioma elegido se queda
        self.config["aspecto"] = sprites.normalizar(self.config["aspecto"])
        self.config["actualizaciones"]["ignorada"] = ""
        disco = m.cargar_config()
        for clave in ("activa", "lugares", "pantalla"):  # prendida o apagada y donde la dejaste, como estaba
            self.config["barra"][clave] = disco["barra"][clave]
        m.prender_mascota(self.config, disco["mascota"])  # (la mascota también)
        aplicar_tema(self.config["tema"], self.config["aspecto"]["estilo"])
        self.cargar_en_controles()
        self.cambio()

    def desinstalar(self) -> None:
        """Pregunta, lanza el desinstalador y cierra esta ventana (él espera a que termine para borrar)."""
        cuadro = QMessageBox(QMessageBox.Icon.Question, t("Desinstalar"), t("¿Desinstalar WaveMascot?"), parent=self)
        cuadro.setInformativeText(t(
            "Se borran la app, sus accesos, /wavemascot y solo sus hooks de Claude Code, Codex y Antigravity. Antes de tocar esos "
            "archivos se guarda una copia al lado (.bak)."))
        borrar = QCheckBox(t("Borrar también mis ajustes y estadísticas (~/.wavemascot)"), cuadro)
        cuadro.setCheckBox(borrar)
        si = cuadro.addButton(t("Desinstalar"), QMessageBox.ButtonRole.AcceptRole)
        no = cuadro.addButton(t("Cancelar"), QMessageBox.ButtonRole.RejectRole)
        cuadro.setDefaultButton(no)
        cuadro.setEscapeButton(no)
        cuadro.exec()
        if cuadro.clickedButton() is not si:
            return
        try:
            bandeja.lanzar_desinstalador("--confirmado", "--despues-de", str(os.getpid()),
                                         *(["--borrar-config"] if borrar.isChecked() else []))
        except OSError as e:
            m.log(f"[ajustes] no se pudo abrir el desinstalador: {e}")
            QMessageBox.warning(self, t("Desinstalar"), str(e))
            return
        QApplication.quit()

    def sincronizar(self) -> None:
        """La mascota, su modo y No molestar también se cambian desde el ícono o el menú de la compañera: se
        reflejan acá."""
        disco = m.cargar_config()
        self.config["silenciado_hasta"] = disco["silenciado_hasta"]
        self.boton_nm.marcar(m.no_molestar_ahora(disco))
        self.config["barra"]["activa"] = disco["barra"]["activa"]
        self.cargar_isla()
        if self.timer_guardar.isActive():
            return self.reflejar_destinos()
        self.tomar_mascota(disco)

    def tomar_mascota(self, disco: dict) -> None:
        """La mascota, su modo y quién avisa, como están en el disco."""
        cambio = any(disco[clave] != self.config[clave] for clave in self.DE_LA_MASCOTA)
        for clave in self.DE_LA_MASCOTA:
            self.config[clave] = disco[clave]
        self.mascota_guardada = [disco[clave] for clave in self.DE_LA_MASCOTA]
        if cambio:
            self.mascota.blockSignals(True)
            self.mascota.setChecked(disco["mascota"])
            self.mascota.blockSignals(False)
            self.seg_modo.elegir(disco["modo"])
            self.refrescar_vista()
        self.actualizar_etiquetas()

    def guardar(self) -> None:
        self.timer_guardar.stop()
        try:
            # El silencio y la barra de sesiones (ícono del reloj) y la posición (arrastrar la compañera) se
            # manejan en otro lado: se respeta lo que esté guardado.
            disco = m.cargar_config()
            for clave in ("silenciado_hasta", "posicion"):
                self.config[clave] = disco[clave]
            # La mascota también se prende y se apaga desde el ícono: si acá no se tocó, vale lo del disco.
            if [self.config[clave] for clave in self.DE_LA_MASCOTA] == self.mascota_guardada:
                self.tomar_mascota(disco)
            # (también la prende y apaga el ícono, y dónde está lo anota la isla al arrastrarla)
            for clave in ("activa", "lugares", "pantalla"):
                self.config["barra"][clave] = disco["barra"][clave]
            m.guardar_config(self.config)
            self.mascota_guardada = [self.config[clave] for clave in self.DE_LA_MASCOTA]
        except OSError as e:
            self.estado_guardado.setText(t("No se pudo guardar: {error}", error=e))
            m.log(f"[ajustes] no se pudo guardar: {e}")
            return
        self.estado_guardado.setText(t("✓ Guardado"))
        self.estado_guardado.setToolTip(f"~/{m.CONFIG.parent.name}/{m.CONFIG.name}")  # (al lado no entraba)

    def probar_aviso(self) -> None:
        self.guardar()  # el aviso de prueba lee config.json, igual que uno real
        if not self.config["mascota"] and not self.config["barra"]["activa"]:
            self.estado_guardado.setText(t("Prendé la Dynamic Island o la mascota para ver el aviso"))
            return
        m.lanzar_desacoplado([str(m.DIR / "mascota.py"), f"--estado={self.estado_vista}", "--forzar",
                              "--detalle=" + t("Prueba desde ajustes")])

    # versión nueva

    def buscar_version(self, forzar: bool = False) -> None:
        self.estado_version.setText(t("Buscando…") if forzar else t("Tenés la versión {version}.",
                                                                     version=m.__version__))
        if not forzar and not self.config["actualizaciones"]["buscar"]:
            return  # apagado: no se consulta nada hasta que toques Buscar ahora
        self.boton_buscar.setEnabled(False)

        def correr():
            try:
                tipo, resultado = "buscar", actualizacion.buscar(forzar)
            except actualizacion.ErrorActualizacion as e:
                tipo, resultado = "buscar_error", e
            try:
                self.respuesta_version.emit(tipo, resultado)
            except RuntimeError:
                pass
        threading.Thread(target=correr, daemon=True).start()

    def mostrar_franja(self, info: dict) -> None:
        self.version = info
        # Sin quién lo hizo ni el número del pedido: eso está en «Ver novedades».
        novedades = [re.sub(r"(,? (asked for )?by @[\w-]+)?( \(#\d+\))?$", "", n) for n in info.get("novedades") or []][:3]
        self.decir_en_franja(t("Hay una versión nueva: {version}", version=info["version"]),
                             t("Tenés la {version}", version=m.__version__) if novedades else
                             t("Tenés la {version}. Mirá qué trae en «Ver novedades».", version=m.__version__), novedades)
        self.boton_actualizar.setText(t("Actualizar ahora") if actualizacion.se_instala_sola(info) else t("Descargar"))
        self.boton_novedad.setToolTip(t("Hay una versión nueva: {version}", version=info["version"]))
        self.boton_novedad.poner_version(info["version"])
        self.boton_novedad.setVisible(True)

    def empezar_actualizacion(self) -> None:
        """Baja la versión nueva y la instala (Windows); en macOS o desde el código, abre la descarga."""
        if self.actualizando:
            return
        self.actualizando = True
        self.boton_novedad.setVisible(True)
        QTimer.singleShot(0, self.abrir_franja)  # recién armada la ventana, el botón ya tiene su lugar
        self.decir_en_franja(t("Buscando la versión nueva…"), avance=0.0)
        for boton in (self.boton_actualizar, self.boton_novedades, self.boton_ahora_no):
            boton.setEnabled(False)
        info = self.version

        def correr():
            try:
                datos = info or actualizacion.buscar(forzar=True)
                if not datos:
                    tipo, resultado = "al_dia", None
                elif not actualizacion.se_instala_sola(datos):
                    tipo, resultado = "pagina", datos
                else:
                    self.respuesta_version.emit("bajando", datos)
                    ruta = actualizacion.descargar(datos, lambda f: self.respuesta_version.emit("progreso", f))
                    tipo, resultado = "bajado", ruta
            except actualizacion.ErrorActualizacion as e:
                tipo, resultado = "actualizar_error", e
            try:
                self.respuesta_version.emit(tipo, resultado)
            except RuntimeError:
                pass
        threading.Thread(target=correr, daemon=True).start()

    def al_responder_version(self, tipo: str, resultado) -> None:
        if tipo == "buscar":
            self.boton_buscar.setEnabled(True)
            if resultado:
                self.estado_version.setText(t("Tenés la {actual}; hay una nueva: {version}.", actual=m.__version__,
                                              version=resultado["version"]))
                if not self.actualizando:
                    self.mostrar_franja(resultado)
            else:
                self.estado_version.setText(t("Tenés la versión {version}: es la última.", version=m.__version__))
        elif tipo == "buscar_error":
            self.boton_buscar.setEnabled(True)
            self.estado_version.setText(t("Tenés la versión {version}. No pude buscar si hay una nueva ({error}).",
                                          version=m.__version__, error=resultado))
        elif tipo == "bajando":
            self.version = resultado
            self.decir_en_franja(t("Bajando la versión {version}…", version=resultado["version"]), avance=0.0)
        elif tipo == "progreso":
            self.decir_en_franja(self.franja_titulo.text(), t(
                "{porcentaje} % · cuando termine, WaveMascot se cierra y vuelve a abrir sola.",
                porcentaje=round(resultado * 100)), avance=resultado)
            self.boton_novedad.setToolTip(self.franja_texto.text())
        elif tipo == "bajado":
            self.decir_en_franja(t("Instalando la versión {version}…", version=self.version["version"]),
                                 t("WaveMascot se cierra y vuelve a abrir sola en unos segundos."), avance=1.0)
            self.guardar()
            actualizacion.instalar(resultado)
            QTimer.singleShot(1500, QApplication.quit)  # el instalador reemplaza también esta ventana
        elif tipo == "pagina":
            self.abrir_enlace(resultado.get("url") or resultado.get("pagina") or actualizacion.PAGINA)
            self.terminar_actualizacion(resultado)
        elif tipo == "al_dia":
            self.actualizando = False
            self.franja.hide()
            self.boton_novedad.setVisible(False)
            self.estado_version.setText(t("Tenés la versión {version}: es la última.", version=m.__version__))
        elif tipo == "actualizar_error":
            self.terminar_actualizacion(self.version)
            self.decir_en_franja(t("No se pudo actualizar"),
                                 t("{error}. Probá de nuevo o bajala desde «Ver novedades».", error=resultado))

    def terminar_actualizacion(self, info) -> None:
        self.actualizando = False
        for boton in (self.boton_actualizar, self.boton_novedades, self.boton_ahora_no):
            boton.setEnabled(True)
        if info:
            self.mostrar_franja(info)

    def ignorar_version(self) -> None:
        if self.version:
            self.config["actualizaciones"]["ignorada"] = self.version["version"]
            self.cambio()
        self.franja.hide()
        self.boton_novedad.setVisible(False)

    def abrir_enlace(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    def al_elegir_idioma(self, idioma: str) -> None:
        self.renglon_idioma.mostrar(idioma)
        self.timer_cerrar_idioma.start()
        self.timer_idioma.start()

    def cambiar_idioma(self, idioma: str) -> None:
        """Guarda el idioma y pide rearmar la ventana con los textos nuevos."""
        if idioma == self.config["idioma"]:
            return
        self.config["idioma"] = idioma
        self.guardar()  # el ícono, la mascota y el próximo aviso lo leen de config.json
        self.idioma_cambiado.emit(idioma)

    def closeEvent(self, evento) -> None:
        if self.timer_modo.isActive():  # también al rearmarse por un cambio de idioma
            self.aplicar_modo()
        if self.timer_guardar.isActive():
            self.guardar()
        self.timer_uso.stop()
        self.analista.cerrar()
        self.timer_proyectos.stop()
        self.revisor.cerrar()
        self.timer_escritorio.stop()
        if self.vidrio is not None:
            self.vidrio.close()
            self.vidrio.deleteLater()
            self.vidrio = None
        super().closeEvent(evento)


def identidad_en_barra() -> None:
    """Sin esto Windows agrupa la ventana con pythonw.exe y la barra de tareas muestra el ícono de Python.
    (En macOS la ventana aparece en el Dock con el ícono de la mascota: ver ejecutar_ventana.)"""
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("WaveMascot.Ajustes")
        except (AttributeError, OSError):
            pass


ANCHO_MINIMO = 800  # sin la vista previa (se pliega por debajo de ANCHO_CON_VISTA), todas las páginas entran


def ejecutar_ventana() -> int:
    # Un error se registra en el log; no cierra la ventana (PyQt6 aborta ante errores no atrapados).
    sys.excepthook = lambda tipo, valor, tb: m.log("[ajustes] error:\n" + "".join(
        traceback.format_exception(tipo, valor, tb)))
    if ventanas.sin_pantalla():  # por ssh: Qt cerraría el proceso de golpe
        m.log("[ajustes] no hay escritorio donde abrirse")
        return 0
    identidad_en_barra()  # antes de crear cualquier ventana
    app = QApplication(sys.argv[:1])
    if m.LINUX:  # con esto el escritorio sabe que la ventana es la del menú de aplicaciones (y le pone su ícono)
        app.setApplicationName("WaveMascot")
        app.setDesktopFileName("wavemascot")
    app.setWindowIcon(bandeja.icono_mascota("terracota", grande=m.MAC))  # también para los diálogos (y el Dock)
    ventanas.app_con_ventana()  # macOS: la app empaquetada arranca sin Dock (LSUIElement); los ajustes lo usan
    app.setStyle("Fusion")
    config = m.cargar_config()
    aplicar_tema(config["tema"], config["aspecto"]["estilo"])
    traducir_qt(app, config["idioma"])

    # --seccion=uso: abrir directo en esa sección (lo usa la barra de sesiones).
    seccion = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--seccion=")), "")
    seccion = seccion if seccion in PAGINAS else ""
    # Una sola ventana de ajustes: si ya hay una abierta, se la trae al frente.
    s = QLocalSocket()
    s.connectToServer(CANAL_AJUSTES)
    if s.waitForConnected(300):
        pedido = f"seccion:{seccion}\n".encode() if seccion else b"mostrar\n"
        s.write(b"actualizar\n" if "--actualizar" in sys.argv[1:] else pedido)
        s.flush()
        s.waitForBytesWritten(300)
        return 0
    servidor = QLocalServer()
    m.escuchar(servidor, CANAL_AJUSTES)

    actual = {}

    def abrir(anterior: Ajustes | None = None) -> None:
        """Arma la ventana; al cambiar de idioma se rearma en el mismo lugar y en la misma pestaña."""
        ventana = Ajustes()
        ventana.aparecio = anterior is not None  # rearmada: aparece de una, en el lugar de la anterior
        ventana.idioma_cambiado.connect(lambda idioma: (traducir_qt(app, idioma), abrir(ventana)))
        # Más angosta, ni sin la vista previa entran las opciones de todas las páginas.
        # (En una pantalla más chica que eso, no más ancha que la pantalla.)
        pantalla = app.primaryScreen()
        disponible = pantalla.availableGeometry().width() if pantalla else ANCHO_MINIMO
        ventana.setMinimumWidth(min(ANCHO_MINIMO, disponible))
        if anterior is None:
            ventana.resize(1080, 760)
        else:
            ventana.setGeometry(anterior.normalGeometry() if anterior.isMaximized() else anterior.geometry())
            ventana.ir_a(anterior.pagina, animar=False)
            if anterior.isMaximized():
                ventana.setWindowState(Qt.WindowState.WindowMaximized)
        actual["ventana"] = ventana
        traer_al_frente(ventana)
        if anterior is not None:  # recién ahora: si se cerrara antes, la app terminaría
            anterior.close()
            anterior.deleteLater()

    def al_conectarse() -> None:
        conexion = servidor.nextPendingConnection()
        traer_al_frente(actual["ventana"])
        if conexion and (conexion.bytesAvailable() or conexion.waitForReadyRead(300)):
            pedido = bytes(conexion.readAll()).decode("utf-8", "replace").strip()
            if pedido.startswith("actualizar"):
                actual["ventana"].empezar_actualizacion()
            elif pedido.startswith("seccion:") and pedido[8:] in PAGINAS:
                actual["ventana"].ir_a(list(PAGINAS).index(pedido[8:]))

    servidor.newConnection.connect(al_conectarse)
    ventanas.al_reabrir(lambda: traer_al_frente(actual["ventana"]))  # macOS: click en el Dock o abrir la app
    abrir()
    if seccion:
        actual["ventana"].ir_a(list(PAGINAS).index(seccion), animar=False)
    m.log("[ajustes] ventana abierta")
    if "--actualizar" in sys.argv[1:]:  # desde el cartel de Wave o el menú del ícono
        actual["ventana"].empezar_actualizacion()
    return app.exec()


if __name__ == "__main__":
    try:
        codigo = ejecutar_ventana()
    except Exception:
        m.log("[ajustes] error:\n" + traceback.format_exc())
        codigo = 1
    os._exit(codigo)
