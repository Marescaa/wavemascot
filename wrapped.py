#!/usr/bin/env python3
"""Tu semana con Claude: ocho historias a pantalla completa y una imagen para compartir.

    python wrapped.py

Cuenta la última semana cerrada, de lunes a domingo. Los números salen de los transcripts de Claude Code
(estadisticas.py) y no salen de la compu. Se abre desde Uso o tocando el aviso de los lunes (bandeja.py).
"""

from __future__ import annotations

import math
import os
import sys
import threading
import time
import traceback
from collections import Counter
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import mascota as m
import aviso_isla
import bandeja
import estadisticas
import idiomas
import ojos
import sprites
import ventanas
from idiomas import t

from PyQt6.QtCore import QObject, QPointF, QRectF, QStandardPaths, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import (QColor, QCursor, QDesktopServices, QFont, QFontMetricsF, QGuiApplication, QImage,
                         QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QWidget

import animacion

CANAL_WRAPPED = m.CANAL + "-wrapped"
AVISADA = m.CONFIG_DIR / "semana-avisada"  # el lunes de la última semana que se avisó
HORA_AVISO = 9               # los lunes, desde esta hora
PEDIDOS_MINIMOS = 5          # con menos que esto no hay semana que contar
# Un pedido que "duró" más que esto estuvo esperando algo (un permiso, la compu suspendida): cuenta hasta acá y no
# compite por el más largo.
PEDIDO_MAXIMO = 3 * 3600


# --- la semana ---------------------------------------------------------------------

def ultima_semana(ahora: datetime | None = None) -> date:
    """El lunes de la última semana que ya terminó."""
    hoy = (ahora or datetime.now()).date()
    return hoy - timedelta(days=hoy.weekday() + 7)


def _instante(dia: date) -> float:
    return datetime.combine(dia, datetime.min.time()).timestamp()


def resumir(resumenes: list[dict], lunes: date) -> dict:
    """Los números de la semana que empieza ese lunes (hora local), a partir de los resúmenes de cada chat."""
    desde, hasta = _instante(lunes), _instante(lunes + timedelta(days=7))
    previa = _instante(lunes - timedelta(days=7))
    dias, horas = [0.0] * 7, [0.0] * 24
    modelos, proyectos, sesiones = Counter(), Counter(), set()
    tokens = anterior = pedidos = 0
    largo = {"segundos": 0.0, "titulo": ""}
    for r in resumenes:
        for clave, por_modelo in (r.get("tramos") or {}).items():
            try:
                momento = int(clave) * estadisticas.TRAMO
            except ValueError:
                continue
            cuantos = sum(int(c[0]) + int(c[2]) for c in por_modelo.values())
            if previa <= momento < desde:
                anterior += cuantos
            elif desde <= momento < hasta:
                tokens += cuantos
                sesiones.add(r.get("sesion"))
                for modelo, c in por_modelo.items():
                    modelos[estadisticas.nombre_modelo(modelo)] += int(c[0]) + int(c[2])
        for fin, segundos in r.get("turnos") or ():
            inicio = fin - segundos
            if desde <= inicio < hasta:
                pedidos += 1
                sesiones.add(r.get("sesion"))
                if largo["segundos"] < segundos <= PEDIDO_MAXIMO:
                    largo = {"segundos": segundos, "titulo": r.get("titulo") or ""}
            # Cada rato va a la hora y al día en que pasó: un pedido puede cruzar la medianoche (o la semana).
            a, b = max(inicio, desde), min(fin, inicio + PEDIDO_MAXIMO, hasta)
            while a < b:
                cuando = datetime.fromtimestamp(a)
                corte = min(b, a + 3600 - cuando.minute * 60 - cuando.second - cuando.microsecond / 1e6)
                corte = max(corte, a + 0.001)
                horas[cuando.hour] += corte - a
                dias[cuando.weekday()] += corte - a
                proyectos[r.get("proy") or "?"] += corte - a
                a = corte
    modelos.pop("—", None)
    proyectos.pop("?", None)
    return {"lunes": lunes, "tokens": tokens, "anterior": anterior, "trabajo": sum(dias), "dias": dias, "horas": horas,
            "pico": max(range(24), key=lambda h: horas[h]), "pedidos": pedidos, "sesiones": len(sesiones),
            "modelos": [(n, v) for n, v in modelos.most_common(3) if v > 0], "de_modelos": sum(modelos.values()),
            "proyectos": [(n, v) for n, v in proyectos.most_common(3) if v >= 60], "largo": largo}


def alcanza(d: dict | None) -> bool:
    return bool(d and d["pedidos"] >= PEDIDOS_MINIMOS and d["tokens"] > 0 and d["trabajo"] >= 60)


def leer(lunes: date | None = None, cancelado=None) -> dict | None:
    """Lee los transcripts (va en un hilo) y resume la semana; None si se canceló."""
    analisis = estadisticas.Analisis(cache=m.CONFIG_DIR / "cache" / "uso.json")
    if cancelado:
        analisis.cancelado = cancelado
    if analisis.actualizar() is None:
        return None
    return resumir(analisis.resumenes, lunes or ultima_semana())


# --- el aviso de los lunes (lo pregunta bandeja.py cada tanto) -------------------------

def toca_avisar(ahora: datetime | None = None) -> date | None:
    """El lunes de la semana que falta avisar, o None. Se avisa una vez por semana, desde el lunes a la mañana."""
    ahora = ahora or datetime.now()
    if ahora.weekday() == 0 and ahora.hour < HORA_AVISO:
        return None
    lunes = ultima_semana(ahora)
    try:
        if AVISADA.read_text(encoding="utf-8").strip() == lunes.isoformat():
            return None
    except (OSError, ValueError):
        pass
    return lunes


def anotar_avisada(lunes: date) -> bool:
    try:
        AVISADA.parent.mkdir(parents=True, exist_ok=True)
        AVISADA.write_text(lunes.isoformat(), encoding="utf-8")
        return True
    except OSError as e:
        m.log(f"[wrapped] no se pudo anotar la semana avisada: {e}")
        return False


def olvidar_avisada() -> None:
    try:
        AVISADA.unlink(missing_ok=True)
    except OSError:
        pass


def abrir() -> None:
    """Lanza las historias en su propio proceso."""
    if os.name == "nt":  # el clic es nuestro: que la ventana pueda ponerse adelante
        ventanas.u32.AllowSetForegroundWindow(-1)
    m.lanzar_desacoplado([str(m.DIR / "wrapped.py")])


# --- textos ------------------------------------------------------------------------

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre")
# Con tres letras, en francés junio y julio serían iguales ("jui").
MESES_CORTOS = {"fr": ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")}
FRANJAS = ((5, "Trasnochás: a esta hora solo quedan vos y Claude."),
           (9, "Arrancás temprano: antes del primer café ya hay algo andando."),
           (13, "Sos del turno mañana: lo importante sale antes de almorzar."),
           (17, "Sos de la siesta corta: después de almorzar, a full."),
           (21, "Sos del turno tarde: cuando otros cierran la compu, vos seguís."),
           (24, "Sos del turno noche: de noche se programa mejor."))


def fechas(lunes: date, corta: bool = False) -> str:
    domingo = lunes + timedelta(days=6)
    mes, mes2 = t(MESES[lunes.month - 1]), t(MESES[domingo.month - 1])
    a, b = ("1er" if x.day == 1 and idiomas.actual() == "fr" else x.day for x in (lunes, domingo))
    if corta:
        cortos = MESES_CORTOS.get(idiomas.actual())
        mes, mes2 = (cortos[lunes.month - 1], cortos[domingo.month - 1]) if cortos else (mes[:3], mes2[:3])
        if mes == mes2:
            return t("{a} – {b} {mes}", a=a, b=b, mes=mes)
        return t("{a} {mes} – {b} {mes2}", a=a, b=b, mes=mes, mes2=mes2)
    if mes == mes2:
        return t("Del {a} al {b} de {mes}", a=a, b=b, mes=mes)
    return t("Del {a} de {mes} al {b} de {mes2}", a=a, b=b, mes=mes, mes2=mes2)


def comillas(texto: str) -> str:
    """Con las comillas de cada idioma (en francés, con un espacio duro adentro)."""
    abre, cierra = {"es": ("«", "»"), "fr": ("«\u00a0", "\u00a0»")}.get(idiomas.actual(), ("“", "”"))
    return f"{abre}{texto}{cierra}"


def decimal(x: float, cuantos: int = 1) -> str:
    return idiomas.decimales(f"{x:.{cuantos}f}")


def corto(tokens: float) -> str:
    """18,1 M · 840 k"""
    if tokens >= 999_500:
        return decimal(tokens / 1e6) + " M"
    return f"{round(tokens / 1000)} k" if tokens >= 1000 else str(round(tokens))


def lapso(segundos: float) -> str:
    minutos = round(segundos / 60)
    return idiomas.unidades(f"{minutos // 60} h {minutos % 60:02d}" if minutos >= 60 else f"{max(1, minutos)} min")


def en_punto(hora: int) -> str:
    """Una hora del día: "16 h" (en turco "16:00", porque "16 sa" serían dieciséis horas)."""
    return f"{hora}:00" if idiomas.actual() == "tr" else f"{hora} h"


def comparar(d: dict) -> str:
    """Cuánto cambió contra la semana anterior, en una frase que sigue a "18,1 millones" o a "84 mil"."""
    texto = _comparar(d)
    return texto if d["tokens"] >= 999_500 else texto.removeprefix("de ")  # "millones de tokens", pero "mil tokens"


def _comparar(d: dict) -> str:
    if not d["anterior"]:
        return t("de tokens.")
    veces = d["tokens"] / d["anterior"]
    if veces >= 3:
        return t("de tokens: {n} veces los de la semana anterior.", n=decimal(veces, 0))
    cambio = round((veces - 1) * 100)
    if cambio == 0:
        return t("de tokens, casi igual que la semana anterior.")
    if cambio > 0:
        return t("de tokens: un {p} % más que la semana anterior.", p=cambio)
    return t("de tokens: un {p} % menos que la semana anterior.", p=-cambio)


# --- dibujo --------------------------------------------------------------------------
# Todo se dibuja sobre una hoja de 540 × 960 y se escala al tamaño de la pantalla.

ANCHO, ALTO, MARGEN, PIE = 540, 960, 44, 912
FONDO, LOMA, TEXTO, ACENTO = "#1C1513", "#2A201C", "#F4EDE8", "#E8906F"
AFUERA = "#120D0B"
CHICO, SEMI = QFont.Weight.Normal, QFont.Weight.DemiBold
IZQ, CENTRO, DER = 0, 1, 2
FIN = 99.0  # "ya terminó de entrar"


def alfa(color, a: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, a)))
    return c


SUAVE, TENUE = alfa(TEXTO, .62), alfa(TEXTO, .16)


def fuente(px: float, peso=CHICO) -> QFont:
    f = m.fuente(10, peso)
    f.setPixelSize(max(1, round(px)))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)  # escalada, que las letras no bailen
    return f


def paso(tiempo: float, desde: float, dura: float) -> float:
    """De 0 a 1, frenando al llegar: cuánto avanzó una animación que arranca en `desde`."""
    k = max(0.0, min(1.0, (tiempo - desde) / dura))
    return 1 - (1 - k) ** 3


def escribir(p: QPainter, x: float, y: float, ancho: float, texto: str, px: float, peso=CHICO, color=TEXTO,
             lado: int = IZQ, inter: float = 1.12, renglones: int = 9) -> float:
    """Escribe cortando en renglones; devuelve la y de abajo."""
    p.setFont(fuente(px, peso))
    fm = QFontMetricsF(p.font())
    p.setPen(QColor(color))
    lista, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if actual and fm.horizontalAdvance(prueba) > ancho:
            lista.append(actual)
            actual = palabra
        else:
            actual = prueba
    lista.append(actual)
    if len(lista) > renglones:
        lista = [*lista[:renglones - 1], " ".join(lista[renglones - 1:])]
    for renglon in lista:
        renglon = fm.elidedText(renglon, Qt.TextElideMode.ElideRight, ancho + 1)
        libre = ancho - fm.horizontalAdvance(renglon)
        p.drawText(QPointF(x + (0, libre / 2, libre)[lado], y + fm.ascent() - (fm.ascent() - fm.capHeight()) * .55),
                   renglon)
        y += px * inter
    return y


def que_entre(texto: str, px: float, ancho: float, peso=SEMI, minimo: float = 34) -> float:
    """El tamaño de letra más grande (hasta px) con el que el texto entra en ese ancho."""
    mide = QFontMetricsF(fuente(px, peso)).horizontalAdvance(texto)
    return px if mide <= ancho else max(minimo, math.floor(px * ancho / mide) - 1)


def en_dos(p: QPainter, x: float, y: float, ancho: float, texto: str, px: float, inter: float) -> float:
    """Un título en dos renglones lo más parejos posible, achicado si hace falta para que entre."""
    palabras, fm = texto.split(), QFontMetricsF(fuente(px, SEMI))
    cortes = [(" ".join(palabras[:i]), " ".join(palabras[i:])) for i in range(1, len(palabras))] or [(texto,)]
    renglones = min(cortes, key=lambda c: max(map(fm.horizontalAdvance, c)))
    px = min(que_entre(r, px, ancho, minimo=20) for r in renglones)
    for renglon in renglones:
        y = escribir(p, x, y, ancho, renglon, px, SEMI, inter=inter, renglones=1)
    return y


def numero(p: QPainter, y: float, texto: str, unidad: str, px: float, final: str = "") -> float:
    """Un número enorme con su unidad al lado. `final`: cómo va a quedar (mientras cuenta, el tamaño no cambia)."""
    ancho = ANCHO - 2 * MARGEN + 20
    modelo = final or texto
    mide = QFontMetricsF(fuente(px, SEMI)).horizontalAdvance(modelo) + px * .04
    mide += QFontMetricsF(fuente(px * .3, SEMI)).horizontalAdvance(unidad) if unidad else 0
    px *= min(1.0, ancho / mide)
    letra = fuente(px, SEMI)
    letra.setKerning(False)  # mientras cuenta, todos los dígitos ocupan lo mismo
    p.setFont(letra)
    fm = QFontMetricsF(p.font())
    base = y + fm.capHeight()
    p.setPen(QColor(ACENTO))
    p.drawText(QPointF(MARGEN - px * .04, base), texto)
    if unidad:
        x = MARGEN + fm.horizontalAdvance(modelo) + px * .04
        p.setFont(fuente(px * .3, SEMI))
        p.setPen(QColor(TEXTO))
        p.drawText(QPointF(x, base), unidad)
    return base


class Wave:
    """Los cuadros de la mascota, con el color y la ropa que elegiste."""

    def __init__(self, aspecto: dict):
        self.aspecto = sprites.normalizar(aspecto)
        self.guardados: dict[str, tuple[list[QImage], int]] = {}

    def cuadros(self, estado: str) -> tuple[list[QImage], int]:
        if estado not in self.guardados:
            cuadros, ms = sprites.ESTADOS[estado](self.aspecto)
            lista = []
            for cuadro in cuadros:
                c = cuadro.convert("RGBA")
                lista.append(QImage(c.tobytes(), c.width, c.height, c.width * 4, QImage.Format.Format_RGBA8888).copy())
            self.guardados[estado] = lista, ms
        return self.guardados[estado]

    def pintar(self, p: QPainter, estado: str, reloj: float, cx: float, suelo: float, escala: float,
               quieto: int | None = None) -> None:
        cuadros, ms = self.cuadros(estado)
        i = quieto if quieto is not None else int(reloj * 1000 / max(40, ms))
        lado = sprites.LADO * escala
        p.save()
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        p.drawImage(QRectF(cx - lado / 2, suelo - (sprites.SUELO + 1) * escala, lado, lado), cuadros[i % len(cuadros)])
        p.restore()


def rebote(tiempo: float, desde: float, respuesta: float = .5, amortiguacion: float = .74) -> float:
    """De 0 a 1 como un resorte (la fórmula de animacion.Resorte): se pasa apenas y vuelve, como la isla."""
    pasaron = tiempo - desde
    if pasaron <= 0:
        return 0.0
    w = 2 * math.pi / respuesta
    wd = w * math.sqrt(1 - amortiguacion ** 2)
    return 1 - math.exp(-amortiguacion * w * pasaron) * (
        math.cos(wd * pasaron) + amortiguacion * w / wd * math.sin(wd * pasaron))


class Isla:
    """La Dynamic Island contando la semana, para quien tiene la mascota apagada: el mismo vidrio, los mismos ojos y
    el mismo aviso que la de verdad (barra.py). Se mide en los píxeles de la isla y se agranda `escala` veces."""

    def __init__(self, config: dict):
        self.config = config
        self.aspecto = sprites.normalizar(config.get("aspecto") or {})
        self.con_ojos = (config.get("barra") or {}).get("ojos", True)
        self.col = aviso_isla.colores_isla({"tema": "oscuro", "aspecto": self.aspecto})  # las historias son oscuras
        self.ojos = 2.0 * ojos.ANCHO if self.con_ojos else 10.0
        self.cerrada = 12 + self.ojos + 12
        self.viva, self.quieta = ojos.Mirada(), ojos.Mirada()
        self.viva.animo = "despierta"

    def cuerpo(self, p: QPainter, ancho: float, alto: float, reloj: float) -> QRectF:
        r = QRectF(-ancho / 2, -alto / 2, ancho, alto)
        forma = QPainterPath()
        radio = min(alto / 2, aviso_isla.RADIO)
        forma.addRoundedRect(r, radio, radio)
        aviso_isla.pintar_vidrio(p, forma, r, self.col)
        p.setClipPath(forma, Qt.ClipOperation.IntersectClip)
        latido = .5 + .5 * math.sin(reloj * 2.4)  # el color de tu mascota late desde abajo, como cuando trabaja
        luz = QRadialGradient(QPointF(0, r.bottom() + 6), max(ancho * .55, 60))
        luz.setColorAt(0, alfa(self.col["acento"], .16 + .12 * latido))
        luz.setColorAt(1, alfa(self.col["acento"], 0))
        p.fillRect(r, luz)
        return r

    def cara(self, p: QPainter, r: QRectF, reloj: float, visible: float = 1.0) -> None:
        centro = QPointF(r.left() + 12 + self.ojos / 2, 0)
        if self.con_ojos:
            if reloj:
                self.viva.avanzar()
            ojos.pintar(p, centro, 2, self.aspecto, self.viva if reloj else self.quieta, max(0.0, visible))
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(self.col["acento"], visible))
            p.drawEllipse(centro, 4, 4)

    def pintar(self, p: QPainter, cx: float, cy: float, escala: float, reloj: float, abre: float = 0.0,
               fuerte: str = "", suave: str = "") -> None:
        """La pastilla: cerrada son los ojos; al abrirse (abre, de 0 a 1) se estira y dice algo."""
        letra, comun = fuente(12, SEMI), fuente(12)
        ancho_fuerte = QFontMetricsF(letra).horizontalAdvance(fuerte)
        abierta = 12 + self.ojos + 9 + ancho_fuerte + 7 + QFontMetricsF(comun).horizontalAdvance(suave) + 15
        escala = min(escala, (ANCHO - 2 * MARGEN) / abierta) if fuerte else escala
        p.save()
        p.translate(cx, cy)
        p.scale(escala, escala)
        r = self.cuerpo(p, self.cerrada + (abierta - self.cerrada) * abre if fuerte else self.cerrada,
                        aviso_isla.ALTO_CHICA, reloj)
        self.cara(p, r, reloj)
        visible = max(0.0, min(1.0, (abre - .5) / .45))
        if fuerte and visible:
            x = r.left() + 12 + self.ojos + 9
            for texto, tipo, color, corre in ((fuerte, letra, TEXTO, 0.0), (suave, comun, SUAVE, ancho_fuerte + 7)):
                p.setOpacity(p.opacity() if corre else p.opacity() * visible)
                p.setFont(tipo)
                p.setPen(QColor(color))
                p.drawText(QPointF(x + corre, QFontMetricsF(tipo).capHeight() / 2), texto)
        p.restore()

    def despertar(self, p: QPainter, cx: float, cy: float, escala: float, e: float, reloj: float) -> None:
        """La portada: de rayita a pastilla, y ahí abre los ojos."""
        crece = rebote(e, .35, .55, .68)
        p.save()
        p.translate(cx, cy)
        p.scale(escala, escala)
        alto = 4 + (aviso_isla.ALTO_CHICA - 4) * crece
        r = self.cuerpo(p, 38 + (self.cerrada - 38) * crece, max(3.0, alto), reloj)
        self.cara(p, r, reloj, min(1.0, (crece - .65) / .3))
        p.restore()

    def avisar(self, p: QPainter, cx: float, cy: float, e: float, reloj: float, titulo: str, mensaje: str,
               detalle: str) -> None:
        """El aviso de "terminó", igual al de verdad: los ojos dejan lugar a la tilde."""
        aviso = {"estado": "listo", "titulo": titulo, "mensaje": mensaje, "detalle": detalle}
        abre = rebote(e, 1.05)
        ancho = min(300.0, aviso_isla.ancho_aviso(aviso))
        escala = min(1.9, (ANCHO - 2 * MARGEN) / ancho)
        p.save()
        p.translate(cx, cy)
        p.scale(escala, escala)
        r = self.cuerpo(p, self.cerrada + (ancho - self.cerrada) * abre,
                        aviso_isla.ALTO_CHICA + (aviso_isla.ALTO_AVISO - aviso_isla.ALTO_CHICA) * abre, reloj)
        if abre < .5:
            self.cara(p, r, reloj, 1 - abre * 2.5)
        visible = max(0.0, min(1.0, (abre - .4) / .6))
        if visible:
            p.setOpacity(p.opacity() * visible)
            aviso_isla.pintar_aviso(p, r, self.col, {**aviso, "_ancho": ancho}, visible, None)
        p.restore()


def redondo(p: QPainter, r: QRectF, radio: float, color) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(r, radio, radio)


def loma(p: QPainter, r: QRectF, alto: float, curva: float) -> None:
    borde = r.bottom() - alto
    c = QPainterPath(QPointF(r.left(), borde + curva))
    c.quadTo(r.center().x(), borde - curva, r.right(), borde + curva)
    c.lineTo(r.right(), r.bottom())
    c.lineTo(r.left(), r.bottom())
    p.fillPath(c, QColor(LOMA))


# Dónde compartir: (nombre, dirección para escribir una publicación). Se abren en tu navegador recién cuando los
# tocás, con una frase y el enlace de la app; tus números van solo en la imagen, que la pegás vos.
REDES = {"x": ("X", "https://x.com/intent/post?text="),
         "linkedin": ("LinkedIn", "https://www.linkedin.com/feed/?shareActive=true&text="),
         "whatsapp": ("WhatsApp", "https://wa.me/?text=")}
SITIO = "https://github.com/Marescaa/wavemascot"

# Los íconos para compartir, en una hoja de 24 × 24: los de las redes van llenos y los demás, en línea.
LLENOS = {
    "x": ("M 18.9 1.15 L 22.58 1.15 L 14.54 10.34 L 24 22.85 L 16.59 22.85 L 10.79 15.26 L 4.16 22.85 L 0.47 22.85 "
          "L 9.07 13.02 L 0 1.15 L 7.59 1.15 L 12.84 8.09 Z M 17.61 20.64 L 19.65 20.64 L 6.49 3.24 L 4.3 3.24 Z"),
    "linkedin": ("M 20.45 20.45 L 16.89 20.45 L 16.89 14.88 C 16.89 13.56 16.87 11.85 15.04 11.85 C 13.19 11.85 12.91 "
          "13.29 12.91 14.79 L 12.91 20.45 L 9.35 20.45 L 9.35 9 L 12.77 9 L 12.77 10.56 L 12.81 10.56 C 13.29 9.66 "
          "14.45 8.71 16.18 8.71 C 19.78 8.71 20.45 11.08 20.45 14.17 L 20.45 20.45 Z M 5.34 7.43 C 4.19 7.43 3.27 "
          "6.51 3.27 5.37 C 3.27 4.23 4.19 3.31 5.34 3.31 C 6.48 3.31 7.4 4.23 7.4 5.37 C 7.4 6.51 6.48 7.43 5.34 "
          "7.43 Z M 7.12 20.45 L 3.56 20.45 L 3.56 9 L 7.12 9 L 7.12 20.45 Z"),
    "whatsapp": ("M 17.47 14.38 C 17.18 14.23 15.71 13.52 15.44 13.41 C 15.17 13.32 14.97 13.27 14.77 13.56 C 14.58 13.86 "
          "14.01 14.53 13.83 14.73 C 13.66 14.93 13.49 14.95 13.19 14.8 C 12.89 14.65 11.93 14.34 10.8 13.33 C 9.92 "
          "12.54 9.32 11.57 9.15 11.27 C 8.97 10.97 9.13 10.81 9.28 10.66 C 9.41 10.53 9.57 10.32 9.72 10.14 C 9.87 "
          "9.97 9.92 9.85 10.02 9.65 C 10.12 9.45 10.07 9.28 9.99 9.13 C 9.92 8.98 9.33 7.52 9.08 6.92 C 8.84 6.34 "
          "8.59 6.42 8.41 6.41 C 8.24 6.4 8.04 6.4 7.84 6.4 C 7.64 6.4 7.32 6.47 7.05 6.77 C 6.78 7.07 6.01 7.79 "
          "6.01 9.25 C 6.01 10.71 7.07 12.13 7.22 12.33 C 7.37 12.52 9.32 15.53 12.3 16.81 C 13.01 17.12 13.56 17.3 "
          "13.99 17.44 C 14.7 17.66 15.35 17.63 15.86 17.55 C 16.43 17.47 17.62 16.84 17.87 16.14 C 18.12 15.45 "
          "18.12 14.85 18.04 14.73 C 17.97 14.6 17.77 14.53 17.47 14.38 M 12.05 21.79 L 12.05 21.79 C 10.28 21.79 "
          "8.54 21.31 7.02 20.41 L 6.65 20.19 L 2.91 21.18 L 3.91 17.53 L 3.68 17.15 C 2.69 15.58 2.16 13.75 2.17 "
          "11.89 C 2.17 6.44 6.6 2.01 12.05 2.01 C 14.69 2.01 17.18 3.04 19.04 4.91 C 20.9 6.76 21.94 9.28 21.93 "
          "11.9 C 21.93 17.35 17.5 21.79 12.05 21.79 M 20.46 3.49 C 18.24 1.25 15.21 -0.01 12.05 -0 C 5.5 0 0.16 "
          "5.33 0.16 11.89 C 0.16 13.99 0.7 16.03 1.75 17.84 L 0.06 24 L 6.36 22.35 C 8.11 23.3 10.06 23.79 12.04 "
          "23.79 L 12.05 23.79 C 18.6 23.79 23.94 18.46 23.94 11.9 C 23.95 8.74 22.7 5.72 20.46 3.49 Z"),
}
LINEAS = {
    "guardar": "M 12 3.5 L 12 14.5 M 7.2 10 L 12 14.8 L 16.8 10 M 4 16.5 L 4 18 C 4 19.4 5.1 20.5 6.5 20.5 L 17.5 20.5 "
               "C 18.9 20.5 20 19.4 20 18 L 20 16.5",
    "copiar": "M 10.8 8.5 L 18.2 8.5 C 19.5 8.5 20.5 9.5 20.5 10.8 L 20.5 18.2 C 20.5 19.5 19.5 20.5 18.2 20.5 "
              "L 10.8 20.5 C 9.5 20.5 8.5 19.5 8.5 18.2 L 8.5 10.8 C 8.5 9.5 9.5 8.5 10.8 8.5 Z "
              "M 5.6 15.5 C 4.4 15.5 3.5 14.5 3.5 13.3 L 3.5 5.8 C 3.5 4.5 4.5 3.5 5.8 3.5 L 13.3 3.5 "
              "C 14.5 3.5 15.5 4.4 15.5 5.6",
    "hecho": "M 5 12.6 L 10 17.5 L 19.2 7"}


@lru_cache(maxsize=None)
def trazo(nombre: str) -> QPainterPath:
    camino, partes = QPainterPath(), (LLENOS.get(nombre) or LINEAS[nombre]).split()
    while partes:
        letra = partes.pop(0)
        if letra == "Z":
            camino.closeSubpath()
            continue
        n = [float(partes.pop(0)) for _ in range(6 if letra == "C" else 2)]
        {"M": camino.moveTo, "L": camino.lineTo, "C": camino.cubicTo}[letra](*n)
    return camino


def icono(p: QPainter, nombre: str, centro: QPointF, lado: float, color, visible: float = 1.0) -> None:
    if visible <= 0:
        return
    p.save()
    p.setOpacity(p.opacity() * min(1.0, visible))
    p.translate(centro)
    p.scale(lado / 24, lado / 24)
    p.translate(-12, -12)
    if nombre in LLENOS:
        p.fillPath(trazo(nombre), QColor(color))
    else:
        p.strokePath(trazo(nombre), QPen(QColor(color), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                         Qt.PenJoinStyle.RoundJoin))
    p.restore()


def mezclar(a, b, k: float) -> QColor:
    a, b = QColor(a), QColor(b)
    return QColor(*(round(x + (y - x) * k) for x, y in zip(a.getRgb(), b.getRgb())))


class Historias:
    """Dibuja cada historia. `e` son los segundos que lleva a la vista (FIN: terminada), `reloj` mueve a Wave.
    Las cuenta la mascota si la tenés prendida; si no, la Dynamic Island."""

    def __init__(self, datos: dict, config: dict):
        self.d = datos
        self.wave = Wave(config.get("aspecto") or {}) if config.get("mascota") else None
        self.isla = Isla(config)
        self.con_proyecto = False      # el nombre del proyecto en la imagen: solo si lo prendés
        self.guardada = False          # la imagen ya está guardada: el botón abre la carpeta
        self.copiada = False
        self.encima = ""               # el botón que tiene el mouse encima
        self.ultimo = ""               # lo último que hiciste con la imagen: queda dicho abajo de la isla
        self.leyenda = self.leyenda_vieja = ""
        self.valores: dict[str, float] = {}  # cuánto avanzó cada cosa que se funde (de 0 a 1)
        self.visto = 0.0
        d = datos
        self.lista = [n for n, va in (
            ("portada", True), ("horas", True), ("tokens", True), ("pico", True), ("modelo", bool(d["modelos"])),
            ("proyecto", bool(d["proyectos"])), ("largo", d["largo"]["segundos"] >= 60), ("resumen", True)) if va]

    def pintar(self, p: QPainter, i: int, e: float, reloj: float) -> None:
        p.fillRect(QRectF(0, 0, ANCHO, ALTO), QColor(AFUERA if self.lista[i] == "resumen" else FONDO))
        getattr(self, self.lista[i])(p, e, reloj)
        hueco = 5
        ancho = (ANCHO - 40 - hueco * (len(self.lista) - 1)) / len(self.lista)
        for k in range(len(self.lista)):
            redondo(p, QRectF(20 + k * (ancho + hueco), 20, ancho, 4), 2, alfa(TEXTO, .95 if k <= i else .28))
        escribir(p, 20, 40, 300, "WaveMascot", 15, SEMI)
        escribir(p, ANCHO - 260, 40, 240, fechas(self.d["lunes"], corta=True), 15, color=SUAVE, lado=DER)

    def fundir(self, ahora: float, quieta: bool = False) -> bool:
        """Lleva cada botón, la leyenda y el interruptor hacia donde van. True mientras algo se mueva."""
        if self.leer_leyenda() != self.leyenda:
            self.leyenda_vieja, self.leyenda = self.leyenda, self.leer_leyenda()
            self.valores["leyenda"] = 0.0
        destinos = {"leyenda": 1.0, "proyecto": float(self.con_proyecto), "hecho-guardar": float(self.guardada),
                    "hecho-copiar": float(self.copiada), **{b: float(b == self.encima) for b in self.BOTONES if b != "proyecto"}}
        k = 1.0 if quieta or not self.visto else 1 - math.exp(-min(.1, ahora - self.visto) * 14)
        self.visto = ahora
        for nombre, destino in destinos.items():
            valor = self.valores.get(nombre, destino)
            valor += (destino - valor) * k
            self.valores[nombre] = destino if abs(destino - valor) < .004 else valor
        return any(self.valores[n] != d for n, d in destinos.items())

    def leer_leyenda(self) -> str:
        """Lo que dice abajo de la isla: qué hace el botón que tenés al lado del mouse, o qué acabás de hacer."""
        boton = self.encima if self.encima != "proyecto" else ""
        boton = boton or self.ultimo
        if boton in REDES:
            if ventanas.ES_WINDOWS:
                return t("{red}: la imagen se pega sola. Si no, Ctrl + V.", red=REDES[boton][0])
            return t("{red}: pegá la imagen con {teclas}.", red=REDES[boton][0], teclas="⌘ V" if m.MAC else "Ctrl + V")
        if boton == "guardar":
            return t("Guardada. Tocá para abrir la carpeta") if self.guardada else t("Guardar imagen")
        if boton == "copiar":
            return t("Imagen copiada") if self.copiada else t("Copiar imagen")
        return t("Compartí tu semana")

    def suelo(self, p: QPainter, alto: float = 124) -> float:
        if self.wave:
            loma(p, QRectF(0, 0, ANCHO, ALTO), alto, 34)
        return ALTO - alto + 4

    def abajo(self, p: QPainter, e: float, reloj: float, pose: str, fuerte: str, suave: str) -> None:
        """Al pie: la mascota con esa pose, o la isla, que se estira para sumar un dato."""
        if self.wave:
            self.wave.pintar(p, pose, reloj, ANCHO / 2, PIE, 4)
        else:
            self.isla.pintar(p, ANCHO / 2, 832, 2.3, reloj, rebote(e, .8), fuerte, suave)

    def titulo(self, p: QPainter, e: float, texto: str) -> None:
        self.aparecer(p, e, 0.05)
        escribir(p, MARGEN, 112, ANCHO - 2 * MARGEN, texto, que_entre(texto, 30, ANCHO - 2 * MARGEN, minimo=22), SEMI)
        p.restore()

    @staticmethod
    def aparecer(p: QPainter, e: float, desde: float) -> None:
        """Lo que se pinte hasta el restore() entra de a poco, subiendo apenas."""
        k = paso(e, desde, .45)
        p.save()
        p.setOpacity(p.opacity() * k)
        p.translate(0, 14 * (1 - k))

    def debajo(self, p: QPainter, e: float, y: float, texto: str, desde: float = .45) -> float:
        self.aparecer(p, e, desde)
        y = escribir(p, MARGEN, y, ANCHO - 2 * MARGEN, texto, 24, color=SUAVE)
        p.restore()
        return y

    # las historias

    def portada(self, p, e, reloj):
        arriba = self.suelo(p, 250)
        self.aparecer(p, e, .1)
        y = en_dos(p, MARGEN, 150, ANCHO - 2 * MARGEN, t("Tu semana con Claude"), 74, 1.0)
        p.restore()
        self.debajo(p, e, y + 14, fechas(self.d["lunes"]), .3)
        if self.wave:
            self.wave.pintar(p, "idle_saludo", reloj, ANCHO / 2, arriba + 50, 8)
        else:
            self.isla.despertar(p, ANCHO / 2, 610, 5.2, e, reloj)

    def horas(self, p, e, reloj):
        self.suelo(p)
        d, k = self.d, paso(e, .15, 1.0)
        self.titulo(p, e, t("Claude trabajó para vos"))
        minutos = round(d["trabajo"] / 60)
        h, resto = divmod(minutos, 60)
        if e > 0:
            valor = h or minutos
            unidad = (t("hora") if h == 1 else t("horas")) if h else t("minuto") if minutos == 1 else t("minutos")
            y = numero(p, 168, str(round(valor * k)), unidad, 190, str(valor))
            if h and resto == 1:
                texto = t("y 1 minuto, en {n} pedidos.", n=d["pedidos"])
            elif h and resto:
                texto = t("y {m} minutos, en {n} pedidos.", m=resto, n=d["pedidos"])
            else:
                texto = t("en {n} pedidos.", n=d["pedidos"])
            self.debajo(p, e, y + 28, texto)
        paso_x, alto, base, maximo = (ANCHO - 2 * MARGEN) / 7, 190, 652, max(d["dias"]) or 1
        mejor = d["dias"].index(max(d["dias"]))
        for i, segundos in enumerate(d["dias"]):
            x, a = MARGEN + i * paso_x + 7, paso_x - 14
            mide = max(8, alto * segundos / maximo) * paso(e, .3 + i * .05, .7)
            if mide > 0.5:
                redondo(p, QRectF(x, base - mide, a, mide), min(a / 2, mide / 2, 12),
                        ACENTO if i == mejor else alfa(TEXTO, .24))
            escribir(p, x - 7, base + 12, paso_x, t("LMMJVSD")[i], 17, SEMI if i == mejor else CHICO,
                     TEXTO if i == mejor else SUAVE, CENTRO)
        self.aparecer(p, e, .9)
        escribir(p, MARGEN + mejor * paso_x - 20, base - alto - 28, paso_x + 40,
                 idiomas.unidades(decimal(maximo / 3600) + " h") if maximo >= 3600 else lapso(maximo), 18, SEMI, lado=CENTRO)
        p.restore()
        self.abajo(p, e, reloj, "subagente", str(d["sesiones"]), t("chat") if d["sesiones"] == 1 else t("chats"))

    def tokens(self, p, e, reloj):
        self.suelo(p)
        d = self.d
        self.titulo(p, e, t("Gastaste"))
        if e > 0:
            k = paso(e, .15, 1.0)
            if d["tokens"] >= 999_500:
                final, vivo = decimal(d["tokens"] / 1e6), decimal(d["tokens"] / 1e6 * k)
                uno = final in ("1,0", "1.0") or idiomas.actual() == "fr" and final.startswith("1,")  # "1,8 million"
                unidad = t("millón") if uno else t("millones")
            else:
                final, vivo, unidad = str(round(d["tokens"] / 1000)), str(round(d["tokens"] / 1000 * k)), t("mil")
            self.debajo(p, e, numero(p, 168, vivo, unidad, 150, final) + 28, comparar(d))
        mayor = max(d["tokens"], d["anterior"], 1)
        crece = paso(e, .35, .9)
        esta, otra = (125 * math.sqrt(x / mayor) for x in (d["tokens"], d["anterior"]))
        entran = min(1.0, (ANCHO - 2 * MARGEN - 8) / (2 * (esta + otra)))  # parecidas: más chicos, que no se pisen
        esta, otra = esta * entran, otra * entran
        lista = [(ANCHO - MARGEN - max(esta, 60), esta, d["tokens"], t("esta"), ACENTO, FONDO)]
        if d["anterior"]:
            lista.insert(0, (MARGEN + max(otra, 60), otra, d["anterior"], t("la anterior"), alfa(TEXTO, .2), TEXTO))
        else:
            lista[0] = (ANCHO / 2, *lista[0][1:])
        for x, radio, cuantos, nombre, color, letra in lista:
            if crece <= 0:
                break
            radio = max(8, radio)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(x, 676 - radio * crece), radio * crece, radio * crece)
            self.aparecer(p, e, .8)
            adentro = radio >= 62  # si no entra, el texto va arriba del círculo
            px = 40 if radio > 105 else 30 if radio > 74 else 22
            y = 676 - radio - px * .7 if adentro else 676 - 2 * radio - 58
            escribir(p, x - 110, y, 220, corto(cuantos), px, SEMI, letra if adentro else TEXTO, CENTRO)
            escribir(p, x - 110, y + px * 1.15, 220, nombre, 16, SEMI if color == ACENTO else CHICO,
                     (letra if color == ACENTO else SUAVE) if adentro else SUAVE, CENTRO)
            p.restore()
        self.abajo(p, e, reloj, "permiso", corto(d["tokens"] / 7), t("por día"))

    def pico(self, p, e, reloj):
        self.suelo(p)
        d = self.d
        self.titulo(p, e, t("Tu hora pico"))
        if e > 0:
            y = numero(p, 168, f"{round(d['pico'] * paso(e, .15, .8))}:00", "", 165, f"{d['pico']}:00")
            self.debajo(p, e, y + 28, t(next(texto for hasta, texto in FRANJAS if d["pico"] < hasta)))
        curva = estadisticas.suavizar(estadisticas.curva(d["horas"], 121), 3, 2)
        maximo = max(curva) or 1
        arriba, abajo = 490, 664
        puntos = [QPointF(ANCHO * i / 120, abajo - (abajo - arriba) * v / maximo) for i, v in enumerate(curva)]
        linea = QPainterPath(puntos[0])
        for punto in puntos[1:]:
            linea.lineTo(punto)
        area = QPainterPath(linea)
        area.lineTo(ANCHO, abajo)
        area.lineTo(0, abajo)
        degrade = QLinearGradient(0, arriba, 0, abajo)
        degrade.setColorAt(0, alfa(ACENTO, .5))
        degrade.setColorAt(1, alfa(ACENTO, .04))
        p.save()
        p.setClipRect(QRectF(0, arriba - 20, ANCHO * paso(e, .3, 1.1), abajo - arriba + 40), Qt.ClipOperation.IntersectClip)
        p.fillPath(area, degrade)
        p.strokePath(linea, QPen(QColor(ACENTO), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                 Qt.PenJoinStyle.RoundJoin))
        p.restore()
        # El punto va en lo más alto de la curva adentro de esa hora (cada hora se dibuja en su mitad).
        cima = max((i for i in range(121) if abs(i * 23 / 120 - d["pico"]) <= .5), key=lambda i: curva[i])
        cima = puntos[max(4, min(116, cima))]  # a las 0 y a las 23, que se vea entero
        k = paso(e, .95, .35)
        if k > 0:
            p.setPen(QPen(QColor(FONDO), 5))
            p.setBrush(QColor(TEXTO))
            p.drawEllipse(cima, 11 * k, 11 * k)
        for hora in (6, 12, 18):
            escribir(p, ANCHO * (hora - .5) / 23 - 40, abajo + 10, 80, en_punto(hora), 16, color=SUAVE, lado=CENTRO)
        self.abajo(p, e, reloj, "idle_mirar", lapso(d["horas"][d["pico"]]), t("a esa hora"))

    def modelo(self, p, e, reloj):
        self.suelo(p)
        d = self.d
        nombre, cuantos = d["modelos"][0]
        parte = round(100 * cuantos / d["de_modelos"])
        self.titulo(p, e, t("Tu compañero de la semana"))
        self.aparecer(p, e, .2)
        px = que_entre(nombre, 86, ANCHO - 2 * MARGEN)
        y = escribir(p, MARGEN, 166, ANCHO - 2 * MARGEN, nombre, px, SEMI, ACENTO, inter=1.05)
        p.restore()
        self.debajo(p, e, y + 8, t("Se llevó el {p} % de tus tokens.", p=parte))
        caja = QRectF(ANCHO / 2 - 125, 418, 250, 250)
        queda, inicio = 360 * paso(e, .3, 1.1), 90.0
        for (_, valor), color in zip(d["modelos"], (QColor(ACENTO), alfa(TEXTO, .5), alfa(TEXTO, .25))):
            entero = 360 * valor / d["de_modelos"]
            grados = min(entero, queda)
            queda -= grados
            if grados <= 0:
                break
            aire = (0 if entero > 359 else 4 if grados > 9 else min(1.0, grados / 4))
            arco = QPainterPath()
            arco.arcMoveTo(caja, inicio - aire)
            arco.arcTo(caja, inicio - aire, -max(.4, grados - 2 * aire))
            p.strokePath(arco, QPen(color, 36, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            inicio -= entero
        if e > 0:
            p.setPen(QColor(TEXTO))
            p.setFont(fuente(64, SEMI))
            p.drawText(caja, Qt.AlignmentFlag.AlignCenter, f"{round(parte * paso(e, .3, 1.1))} %")
        segundo = (corto(d["tokens"]), t("tokens"))
        if len(d["modelos"]) > 1:  # el que sigue en la dona
            otro = 100 * d["modelos"][1][1] / d["de_modelos"]
            segundo = (d["modelos"][1][0], f"{round(otro)} %" if otro >= 1 else "< 1 %")
        self.abajo(p, e, reloj, "listo", *segundo)

    def proyecto(self, p, e, reloj):
        self.suelo(p)
        d, ancho = self.d, ANCHO - 2 * MARGEN
        nombre, segundos = d["proyectos"][0]
        self.titulo(p, e, t("Tu proyecto de la semana"))
        self.aparecer(p, e, .2)
        px = que_entre(nombre, 96, ancho)
        y = escribir(p, MARGEN, 166, ancho, nombre, px, SEMI, ACENTO, inter=1.05, renglones=1)
        p.restore()
        parte = min(100, round(100 * segundos / d["trabajo"]))
        self.debajo(p, e, y + 8, t("{tiempo}: {p} de cada 100 minutos fueron para él.", tiempo=lapso(segundos), p=parte))
        y = 450
        for i, (nombre, valor) in enumerate(d["proyectos"]):
            self.aparecer(p, e, .35 + i * .1)
            escribir(p, MARGEN, y, ancho - 110, nombre, 21, SEMI, renglones=1)
            escribir(p, MARGEN, y, ancho, lapso(valor), 21, color=SUAVE, lado=DER)
            redondo(p, QRectF(MARGEN, y + 34, ancho, 14), 7, TENUE)
            p.restore()
            k = paso(e, .5 + i * .1, .8)
            if k > 0:
                redondo(p, QRectF(MARGEN, y + 34, max(14, ancho * k * valor / segundos), 14), 7,
                        ACENTO if i == 0 else alfa(TEXTO, .5))
            y += 78
        self.abajo(p, e, reloj, "caminar", lapso(d["trabajo"]), t("en total"))

    def largo(self, p, e, reloj):
        arriba = self.suelo(p, 220)
        largo = self.d["largo"]
        self.titulo(p, e, t("Tu pedido más largo"))
        if e > 0:
            minutos = max(1, round(largo["segundos"] / 60))
            y = numero(p, 168, str(round(minutos * paso(e, .15, 1.0))), t("minuto") if minutos == 1 else t("minutos"),
                       190, str(minutos))
            if largo["titulo"] and self.wave:
                y = self.debajo(p, e, y + 28, t("en un solo pedido, en el chat"))
                self.aparecer(p, e, .6)
                escribir(p, MARGEN, y + 4, ANCHO - 2 * MARGEN, comillas(largo["titulo"]), 30, SEMI, renglones=2)
                p.restore()
            else:
                self.debajo(p, e, y + 28, t("en un solo pedido."))
        if self.wave:
            self.wave.pintar(p, "idle_bostezo", reloj, ANCHO / 2, arriba + 70, 6)
        else:  # como te avisó ese día
            self.isla.avisar(p, ANCHO / 2, 620, e, reloj, largo["titulo"] or "Claude Code", t("¡Listo!"),
                             lapso(largo["segundos"]))

    # Los botones adentro de la isla, y el interruptor de abajo.
    ISLA = QRectF(49, 688, 442, 84)
    BOTONES = {**{n: QRectF(x, 698, 64, 64) for n, x in
                  (("x", 59), ("linkedin", 141), ("whatsapp", 223), ("guardar", 335), ("copiar", 417))},
               "proyecto": QRectF(80, 834, 380, 52)}

    def resumen(self, p, e, reloj):
        """La imagen, y la isla que se abre para compartirla: los ojos dejan lugar a los botones."""
        if not self.leyenda:
            self.fundir(0.0, True)
        self.aparecer(p, e, .05)
        forma = QPainterPath()
        p.translate(ANCHO / 2 - 480 * .95 / 2, 78)
        p.scale(.95, .95)
        forma.addRoundedRect(QRectF(0, 0, 480, 600), 30, 30)
        p.setClipPath(forma, Qt.ClipOperation.IntersectClip)
        self.imagen_en(p, reloj, proyecto=self.valores["proyecto"])
        p.restore()

        self.aparecer(p, e, .25)
        p.save()
        escala, abre = 2.3, rebote(e, .6)
        p.translate(self.ISLA.center())
        p.scale(escala, escala)
        cerrada, alto = self.isla.cerrada, aviso_isla.ALTO_CHICA
        r = self.isla.cuerpo(p, cerrada + (self.ISLA.width() / escala - cerrada) * abre,
                             alto + (self.ISLA.height() / escala - alto) * abre, reloj)
        if abre < .5 and not self.wave:
            p.translate(r.center().x() - (r.left() + 12 + self.isla.ojos / 2), 0)
            self.isla.cara(p, r, reloj, 1 - abre * 2.5)
        p.restore()
        for i, boton in enumerate(n for n in self.BOTONES if n != "proyecto"):
            self.boton(p, boton, paso(e, .78 + i * .05, .35))
        redondo(p, QRectF(310.25, 714, 1.5, 32), .75, alfa(TEXTO, .16 * paso(e, .9, .35)))
        p.restore()

        self.aparecer(p, e, 1.0)
        k = self.valores["leyenda"]  # primero se va lo que decía y después entra lo nuevo
        escribir(p, 20, 792, ANCHO - 40, self.leyenda if k >= .5 else self.leyenda_vieja, 18,
                 color=alfa(TEXTO, .72 * abs(2 * k - 1)), lado=CENTRO, renglones=1)
        if self.d["proyectos"]:
            self.interruptor(p, self.BOTONES["proyecto"], t("Mostrar mi proyecto"), self.valores["proyecto"])
        p.restore()

    def boton(self, p: QPainter, nombre: str, entra: float) -> None:
        """Un botón de la isla. Con el mouse encima se llena del color de acento; al terminar, se vuelve una tilde."""
        if entra <= 0:
            return
        luz, hecho = self.valores[nombre], self.valores.get(f"hecho-{nombre}", 0.0)
        centro, color = self.BOTONES[nombre].center(), mezclar(TEXTO, FONDO, luz)
        p.save()
        p.setOpacity(p.opacity() * entra)
        p.translate(centro)
        p.scale(.7 + .3 * entra, .7 + .3 * entra)
        radio = 29 + 3 * luz
        if luz:
            redondo(p, QRectF(-radio, -radio, 2 * radio, 2 * radio), radio, alfa(ACENTO, luz))
        lado = {"linkedin": 29}.get(nombre, 25 if nombre in LLENOS else 28)  # (el "in" se ve más chico)
        icono(p, nombre, QPointF(), lado * (1 - .4 * hecho), color, 1 - 2 * hecho)
        icono(p, "hecho", QPointF(), 28 * (.6 + .4 * hecho), mezclar(ACENTO, FONDO, luz), 2 * hecho - 1)
        p.restore()

    @staticmethod
    def interruptor(p: QPainter, r: QRectF, texto: str, k: float) -> None:
        """El mismo interruptor de los ajustes, con su texto al lado y centrado."""
        ancho = QFontMetricsF(fuente(17)).horizontalAdvance(texto)
        x, y = r.center().x() - (ancho + 12 + 44) / 2, r.center().y()
        escribir(p, x, y - 7, ancho + 4, texto, 17, color=SUAVE, renglones=1)
        redondo(p, QRectF(x + ancho + 12, y - 12, 44, 24), 12, mezclar("#3A2D27", ACENTO, k))
        perilla = QRectF(x + ancho + 14 + 20 * k, y - 10, 20, 20)
        redondo(p, perilla.translated(0, 1), 10, QColor(0, 0, 0, 45))
        redondo(p, perilla, 10, "#FFF9F4")

    def imagen_en(self, p: QPainter, reloj: float = 0.0, quieto: int | None = None,
                  proyecto: float | None = None) -> None:
        """La imagen para compartir, de 480 × 600 (4:5). Nunca lleva títulos de chats; el proyecto, solo si se pide."""
        d, x, ancho = self.d, 36, 408
        p.fillRect(QRectF(0, 0, 480, 600), QColor(FONDO))
        if self.wave:
            loma(p, QRectF(0, 0, 480, 600), 100, 16)
        y = en_dos(p, x, 38, ancho, t("Mi semana con Claude"), 46, 1.02)
        escribir(p, x, y + 6, ancho, fechas(d["lunes"]), 18, color=SUAVE)
        celdas = [(lapso(d["trabajo"]), t("de trabajo")), (corto(d["tokens"]), t("tokens")),
                  (str(d["pedidos"]), t("pedidos")), (str(d["sesiones"]), t("chat") if d["sesiones"] == 1 else t("chats")),
                  (en_punto(d['pico']), t("hora pico")),
                  (lapso(d["largo"]["segundos"]), t("el más largo")) if d["largo"]["segundos"] else
                  (str(sum(x > 0 for x in d["dias"])), t("días activos"))]
        cada, alto = (ancho - 16) / 2, 90
        for i, (valor, nombre) in enumerate(celdas):
            cx, cy = x + (i % 2) * (cada + 16), 184 + (i // 2) * (alto + 12)
            redondo(p, QRectF(cx, cy, cada, alto), 20, alfa(TEXTO, .09))
            escribir(p, cx + 18, cy + 14, cada - 30, valor, 37, SEMI, ACENTO if i == 0 else TEXTO)
            escribir(p, cx + 18, cy + 58, cada - 30, nombre, 16, color=SUAVE)
        con = ""
        if d["modelos"]:
            con = t("Con {modelo}", modelo=d["modelos"][0][0])
        # En la pantalla, al prender o apagar el proyecto ese renglón se funde.
        proyecto = float(self.con_proyecto) if proyecto is None or not d["proyectos"] else proyecto
        if proyecto >= .5 and d["proyectos"]:
            con = f"{con} · {d['proyectos'][0][0]}".removeprefix(" · ")
        escribir(p, x, 534, 280, con, 19, SEMI, alfa(TEXTO, abs(2 * proyecto - 1)), renglones=1)
        escribir(p, x, 560, 280, t("Hecho con WaveMascot"), 15, color=SUAVE)
        if self.wave:
            self.wave.pintar(p, "idle_saludo", reloj, 396, 576, 2.5, quieto)
        else:
            self.isla.pintar(p, x + ancho - self.isla.cerrada, 554, 2, reloj)

    def imagen(self) -> QImage:
        """1080 × 1350, lista para publicar."""
        foto = QImage(1080, 1350, QImage.Format.Format_RGB32)
        p = QPainter(foto)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        p.scale(2.25, 2.25)
        self.imagen_en(p, quieto=5)
        p.end()
        return foto

    def en_palabras(self, i: int) -> str:
        """La historia en una frase, para los lectores de pantalla."""
        d, nombre = self.d, self.lista[i]
        return {"portada": lambda: f"{t('Tu semana con Claude')}. {fechas(d['lunes'])}",
                "horas": lambda: idiomas.rotulo(t("Claude trabajó para vos"), lapso(d["trabajo"])),
                "tokens": lambda: f"{t('Gastaste')} {corto(d['tokens'])} {comparar(d)}",
                "pico": lambda: idiomas.rotulo(t("Tu hora pico"), f"{d['pico']}:00"),
                "modelo": lambda: idiomas.rotulo(t("Tu compañero de la semana"), d["modelos"][0][0]),
                "proyecto": lambda: idiomas.rotulo(t("Tu proyecto de la semana"), d["proyectos"][0][0]),
                "largo": lambda: idiomas.rotulo(t("Tu pedido más largo"), lapso(d["largo"]["segundos"])),
                "resumen": lambda: f"{t('Mi semana con Claude')}. " + idiomas.rotulo(t("Guardar imagen"), "Enter")}[nombre]()


# --- la ventana ------------------------------------------------------------------------

class Lector(QObject):
    """Junta los números en un hilo."""

    listo = pyqtSignal(object)

    def __init__(self, padre=None):
        super().__init__(padre)
        self.cerrado = threading.Event()

    def pedir(self, lunes: date | None = None) -> None:
        threading.Thread(target=self.correr, args=(lunes,), daemon=True).start()

    def correr(self, lunes: date | None) -> None:
        datos = None
        try:
            datos = leer(lunes, self.cerrado.is_set)
        except Exception:  # un transcript raro no puede dejar la ventana esperando
            m.log("[wrapped] error juntando la semana:\n" + traceback.format_exc())
        if not self.cerrado.is_set():
            try:
                self.listo.emit(datos)
            except RuntimeError:
                pass


class Ventana(QWidget):
    """Las historias a pantalla completa: la actual al medio y las de al lado asomadas."""

    ENTRA = 1.7  # segundos hasta que una historia termina de entrar

    def __init__(self, config: dict):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle(t("Tu semana con Claude"))
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setMouseTracking(True)
        self.config = config
        self.pegando = threading.Event()
        self.espera = Wave(config["aspecto"]) if config["mascota"] else Isla(config)
        self.h: Historias | None = None
        self.vacia = False
        self.actual = 0
        self.desde: dict[int, float] = {}  # cuándo apareció cada historia (las que ya se vieron no se repiten)
        self.fotos: dict[tuple, QPixmap] = {}
        self.nacio = time.monotonic()
        self.pos = animacion.Resorte(self, 0.0, 0.5, 1.0, al_paso=lambda _: self.update())
        self.rueda = 0
        self.timer = QTimer(self, interval=16, timeout=self.tic)
        self.timer.start()
        self.quieta = animacion.reducir_movimiento()

    # datos

    def mostrar(self, datos: dict | None) -> None:
        if alcanza(datos):
            self.h = Historias(datos, self.config)
            self.desde = {0: time.monotonic()}
            self.contar()
        else:
            self.vacia = True
            self.setAccessibleName(t("Todavía no hay una semana para contar"))
        self.timer.start(16)
        self.update()

    def contar(self) -> None:
        self.setAccessibleName(self.h.en_palabras(self.actual))

    def tiempo(self, i: int) -> float:
        if i not in self.desde:
            return 0.0
        return FIN if self.quieta else min(FIN, time.monotonic() - self.desde[i])

    def reloj(self) -> float:
        return 0.0 if self.quieta else time.monotonic() - self.nacio

    # tamaños

    @property
    def escala(self) -> float:
        return min(self.height() * .889 / ALTO, self.width() * .94 / ANCHO)

    def lugar(self, i: int, final: bool = False) -> QRectF:
        """Dónde va la historia i: las de al lado, más chicas y corridas. final: donde va a quedar (los clics miran
        eso: con dos seguidos, el segundo cae cuando todavía se están moviendo)."""
        lejos = i - (self.actual if final else self.pos.x)
        escala = self.escala * (1 - .222 * min(1.0, abs(lejos)))
        ancho, alto = ANCHO * escala, ALTO * escala
        cx = self.width() / 2 + self.escala * (570 * max(-1.0, min(1.0, lejos)) + 510 * (lejos - max(-1.0, min(1.0, lejos))))
        return QRectF(cx - ancho / 2, self.height() * .4945 - alto / 2, ancho, alto)

    @property
    def cruz(self) -> QRectF:
        return QRectF(self.width() - 68, 24, 44, 44)

    # movimiento

    def tic(self) -> None:
        if self.isMinimized():
            return
        entrando = bool(self.h) and not self.quieta and self.tiempo(self.actual) < self.ENTRA
        fundiendo = bool(self.h) and self.h.lista[self.actual] == "resumen" and self.h.fundir(time.monotonic(), self.quieta)
        intervalo = 16 if entrando or fundiendo or self.pos.moviendose else 40  # quieta: solo se mueven Wave o los ojos
        if self.timer.interval() != intervalo:
            self.timer.setInterval(intervalo)
        if self.h and not entrando and not self.pos.moviendose:
            self.update(self.lugar(self.actual).toAlignedRect())
        else:
            self.update()
        if self.quieta:
            self.timer.stop()

    def ir_a(self, i: int) -> None:
        if not self.h or not 0 <= i < len(self.h.lista) or i == self.actual:
            return
        self.actual = i
        self.desde.setdefault(i, time.monotonic() + (0 if self.quieta else .12))
        self.fotos.clear()
        self.contar()
        self.pos.ir_a(i)
        self.timer.start(16)
        self.apuntar(self.mapFromGlobal(QCursor.pos()).toPointF())

    # dibujo

    def pintar_historia(self, p: QPainter, i: int, r: QRectF) -> None:
        p.save()
        forma = QPainterPath()
        radio = 30 * r.width() / ANCHO
        forma.addRoundedRect(r, radio, radio)
        p.setClipPath(forma)
        p.translate(r.topLeft())
        p.scale(r.width() / ANCHO, r.height() / ALTO)
        self.h.pintar(p, i, self.tiempo(i), self.reloj())
        p.restore()

    def foto(self, i: int, r: QRectF) -> QPixmap:
        """Una historia de al lado, ya dibujada (la que viene, sin contar todavía lo que trae)."""
        clave = (i, self.width(), self.height(), i in self.desde)
        if clave not in self.fotos:
            dpr = self.devicePixelRatioF()
            escala = self.escala * dpr
            foto = QPixmap(max(1, round(ANCHO * escala)), max(1, round(ALTO * escala)))
            foto.fill(QColor(FONDO))
            p = QPainter(foto)
            p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
            p.scale(foto.width() / ANCHO, foto.height() / ALTO)
            self.h.pintar(p, i, FIN if i in self.desde else 0.0, 0.0)
            p.end()
            self.fotos[clave] = foto
        return self.fotos[clave]

    def paintEvent(self, evento) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
                         | QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(evento.rect(), QColor(AFUERA))
        if not self.h:
            self.pintar_espera(p)
        else:
            orden = sorted((i for i in range(len(self.h.lista)) if abs(i - self.pos.x) < 2.2),
                           key=lambda i: -abs(i - self.pos.x))
            for i in orden:
                r = self.lugar(i)
                if not r.intersects(QRectF(evento.rect())):
                    continue
                if i == self.actual:
                    p.setOpacity(1 - .62 * min(1.0, abs(i - self.pos.x)))
                    self.pintar_historia(p, i, r)
                else:
                    p.setOpacity(1 - .62 * min(1.0, abs(i - self.pos.x)))
                    p.save()
                    forma = QPainterPath()
                    forma.addRoundedRect(r, 30 * r.width() / ANCHO, 30 * r.width() / ANCHO)
                    p.setClipPath(forma)
                    p.drawPixmap(r, self.foto(i, r), QRectF(self.foto(i, r).rect()))
                    p.restore()
                p.setOpacity(1)
            escribir(p, 0, self.height() - max(26, self.height() * .033), self.width(),
                     t("Clic o flechas para pasar · Esc para cerrar"), 15, color=alfa(TEXTO, .5), lado=CENTRO)
        c = self.cruz
        encima = c.contains(self.mapFromGlobal(QCursor.pos()).toPointF())
        redondo(p, c, 22, alfa(TEXTO, .18 if encima else .08))
        p.setPen(QPen(QColor(TEXTO), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        o = c.center()
        p.drawLine(o + QPointF(-6, -6), o + QPointF(6, 6))
        p.drawLine(o + QPointF(6, -6), o + QPointF(-6, 6))
        p.end()

    def pintar_espera(self, p: QPainter) -> None:
        cx, cy = self.width() / 2, self.height() / 2
        if self.config["mascota"]:
            self.espera.pintar(p, "idle_saludo" if self.vacia else "pensando", self.reloj(), cx, cy + 40, 5)
        else:
            self.espera.pintar(p, cx, cy - 10, 3, self.reloj())
        ancho = min(520.0, self.width() - 40.0)
        if self.vacia:
            y = escribir(p, cx - ancho / 2, cy + 70, ancho, t("Todavía no hay una semana para contar"), 26, SEMI,
                         lado=CENTRO)
            escribir(p, cx - ancho / 2, y + 8, ancho, t("Usá Claude Code esta semana y el lunes la tenés lista."), 17,
                     color=SUAVE, lado=CENTRO)
        else:
            escribir(p, cx - ancho / 2, cy + 70, ancho, t("Juntando tu semana…"), 22, SEMI, lado=CENTRO)

    # mouse y teclado

    def boton_en(self, punto: QPointF) -> str:
        if not self.h or self.h.lista[self.actual] != "resumen":
            return ""
        r = self.lugar(self.actual, final=True)
        x, y = (punto.x() - r.x()) * ANCHO / r.width(), (punto.y() - r.y()) * ALTO / r.height()
        return next((n for n, b in self.h.BOTONES.items()
                     if b.contains(QPointF(x, y)) and (n != "proyecto" or self.h.d["proyectos"])), "")

    def apuntar(self, punto: QPointF) -> None:
        boton = self.boton_en(punto)
        if self.h and boton != self.h.encima:
            self.h.encima = boton
            self.refrescar()
        self.setCursor(Qt.CursorShape.PointingHandCursor if boton or self.cruz.contains(punto) or self.destino(punto)
                       is not None else Qt.CursorShape.ArrowCursor)
        self.update()

    def refrescar(self) -> None:
        """Cambió algo de los botones: que se empiece a fundir ya, sin esperar al próximo cuadro (o de una, sin
        animaciones)."""
        self.h.fundir(time.monotonic(), self.quieta)
        if not self.quieta:
            self.timer.start(16)
        self.update()

    def destino(self, punto: QPointF) -> int | None:
        """A qué historia lleva un clic ahí (None: a ninguna)."""
        if not self.h:
            return None
        for i in (self.actual, self.actual - 1, self.actual + 1):
            if not 0 <= i < len(self.h.lista) or not self.lugar(i, final=True).contains(punto):
                continue
            if i != self.actual:
                return i
            r = self.lugar(i, final=True)
            i += -1 if punto.x() < r.x() + r.width() * .3 else 1
            if self.h.lista[self.actual] == "resumen" and i > self.actual - 1:
                return None
            return i if 0 <= i < len(self.h.lista) else None
        return None

    def mouseMoveEvent(self, evento) -> None:
        self.apuntar(evento.position())

    def mousePressEvent(self, evento) -> None:
        if evento.button() != Qt.MouseButton.LeftButton:
            return
        punto = evento.position()
        if self.cruz.contains(punto):
            self.close()
        elif boton := self.boton_en(punto):
            self.tocar(boton)
        elif (i := self.destino(punto)) is not None:
            self.ir_a(i)

    def wheelEvent(self, evento) -> None:
        delta = evento.angleDelta()
        self.rueda += delta.y() or delta.x()
        if abs(self.rueda) >= 120:
            if not self.pos.moviendose:  # un giro largo no se saltea historias
                self.ir_a(self.actual + (-1 if self.rueda > 0 else 1))
            self.rueda = 0

    def keyPressEvent(self, evento) -> None:
        tecla, ctrl = evento.key(), bool(evento.modifiers() & Qt.KeyboardModifier.ControlModifier)
        final = bool(self.h) and self.h.lista[self.actual] == "resumen"
        if tecla == Qt.Key.Key_Escape:
            self.close()
        elif final and evento.isAutoRepeat():
            pass  # la tecla con la que se venía pasando, todavía apretada
        elif final and (tecla in (Qt.Key.Key_Return, Qt.Key.Key_Enter) or ctrl and tecla == Qt.Key.Key_S):
            self.tocar("guardar")
        elif final and ctrl and tecla == Qt.Key.Key_C:
            self.tocar("copiar")
        elif final and tecla == Qt.Key.Key_P and self.h.d["proyectos"]:
            self.tocar("proyecto")
        elif tecla in (Qt.Key.Key_Right, Qt.Key.Key_Down, Qt.Key.Key_Space, Qt.Key.Key_PageDown):
            self.ir_a(self.actual + 1)
        elif tecla in (Qt.Key.Key_Left, Qt.Key.Key_Up, Qt.Key.Key_Backspace, Qt.Key.Key_PageUp):
            self.ir_a(self.actual - 1)
        else:
            super().keyPressEvent(evento)

    def tocar(self, boton: str) -> None:
        if boton == "proyecto":
            self.h.con_proyecto = not self.h.con_proyecto
            self.h.guardada = self.h.copiada = False  # la imagen es otra
            self.h.ultimo = ""
        elif boton == "copiar":
            QGuiApplication.clipboard().setImage(self.h.imagen())
            self.h.copiada, self.h.ultimo = True, boton
        elif boton in REDES:
            self.compartir(boton)
        elif boton == "guardar" and self.h.guardada:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(carpeta_imagenes())))
            self.close()  # la carpeta se abre atrás de una ventana a pantalla completa
            return
        elif boton == "guardar":
            self.h.guardada = self.guardar()
            self.h.ultimo = boton if self.h.guardada else ""
        self.refrescar()

    def compartir(self, red: str) -> None:
        """Abre la publicación con la frase y el enlace, y le pega la imagen. Publicar, publica quien la usa."""
        self.pegando.set()  # si venías de tocar otra red
        QGuiApplication.clipboard().setImage(self.h.imagen())
        self.h.copiada = True
        texto = t("Mi semana con Claude, contada por WaveMascot:") + " " + SITIO
        sitio = REDES[red][1]
        if red == "whatsapp" and ventanas.abre_enlaces("whatsapp"):
            sitio = "whatsapp://send?text="  # directo a la app: ahí se puede pegar
        if QDesktopServices.openUrl(QUrl.fromEncoded((sitio + quote(texto, safe="")).encode())):
            self.pegando = threading.Event()
            threading.Thread(target=self.pegar, args=(red, texto, self.pegando), daemon=True).start()
            self.showMinimized()  # si no, el navegador podría quedar tapado (cerrada, en Linux se pierde lo copiado)
        else:
            m.log(f"[wrapped] no se pudo abrir {red}")

    @staticmethod
    def pegar(red: str, texto: str, cancelar: threading.Event) -> None:
        try:
            pegada = ventanas.pegar_cuando_se_abra(texto, cancelar)
        except OSError as e:
            pegada = e
        m.log(f"[wrapped] imagen en {red}: {'pegada' if pegada is True else f'no se pegó sola ({pegada})'}")

    def guardar(self) -> bool:
        ruta = carpeta_imagenes() / f"{t('semana')}-{self.h.d['lunes'].isoformat()}.png"
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            m.log(f"[wrapped] no se pudo crear {ruta.parent}: {e}")
            return False
        if not self.h.imagen().save(str(ruta)):
            m.log(f"[wrapped] no se pudo guardar {ruta}")
            return False
        m.log(f"[wrapped] imagen guardada: {ruta}")
        return True

    def resizeEvent(self, evento) -> None:
        self.fotos.clear()
        super().resizeEvent(evento)


def carpeta_imagenes() -> Path:
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
    return Path(base or Path.home()) / "WaveMascot"


def main() -> int:
    sys.excepthook = lambda tipo, valor, tb: m.log("[wrapped] error:\n" + "".join(
        traceback.format_exception(tipo, valor, tb)))
    app = QApplication(sys.argv[:1])
    if m.LINUX:
        app.setApplicationName("WaveMascot")
        app.setDesktopFileName("wavemascot")
    app.setWindowIcon(bandeja.icono_mascota("terracota", grande=m.MAC))
    s = QLocalSocket()
    s.connectToServer(CANAL_WRAPPED)
    if s.waitForConnected(300):
        return 0  # ya está abierta: al conectarse, viene al frente
    servidor = QLocalServer()
    m.escuchar(servidor, CANAL_WRAPPED)
    ventanas.app_con_ventana()  # macOS: la app empaquetada arranca sin Dock
    config = m.cargar_config()
    idiomas.usar(config["idioma"])
    ventana = Ventana(config)

    def al_frente() -> None:
        ventana.raise_()
        ventana.activateWindow()
        if m.LINUX:
            ventanas.activar_esta_app()

    servidor.newConnection.connect(al_frente)
    pantalla = QGuiApplication.screenAt(QCursor.pos()) or app.primaryScreen()
    if pantalla:
        ventana.setGeometry(pantalla.geometry())
    ventana.showFullScreen()
    al_frente()
    lector = Lector()
    lector.listo.connect(ventana.mostrar)
    lector.pedir()
    m.log("[wrapped] abierto")
    codigo = app.exec()
    lector.cerrado.set()
    return codigo


if __name__ == "__main__":
    try:
        codigo = main()
    except Exception:
        m.log("[wrapped] error:\n" + traceback.format_exc())
        codigo = 1
    os._exit(codigo)
