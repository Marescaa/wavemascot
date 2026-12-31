"""El aviso de la Dynamic Island (terminó, necesita algo, error...) y el vidrio de la isla: lo pintan la isla
(barra.py) y la vista previa de los ajustes. Aparte de barra.py para que los ajustes no carguen la isla entera
(su lector de transcripts, el seguimiento de sesiones...)."""

from __future__ import annotations

import math

import mascota as m
import sprites
import ventanas

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient

ALTO_CHICA = 30
ALTO_AVISO = 50       # con un aviso (terminó, necesita algo...) crece a dos renglones
ICONO = 30            # el circulito de color del aviso, a la izquierda
RADIO = 20


def con_alfa(color: QColor, alfa: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(min(1.0, max(0.0, alfa)))
    return c


def textos_aviso(d: dict) -> tuple[str, str]:
    """(el nombre de la sesión, el texto corto: el mensaje y, si hay, cuánto duró y el proyecto)."""
    return d.get("titulo") or "Claude Code", " · ".join(x for x in (d.get("mensaje"), d.get("detalle")) if x)


def ancho_aviso(d: dict) -> float:
    titulo, texto = textos_aviso(d)
    ancho = max(QFontMetricsF(m.fuente(9, QFont.Weight.DemiBold)).horizontalAdvance(titulo),
                QFontMetricsF(m.fuente(9)).horizontalAdvance(texto))
    flecha = 16 if ventanas.se_puede_ir(d) else 0
    return max(230.0, min(400.0, 10 + ICONO + 11 + ancho + 16 + flecha))


def color_aviso(d: dict) -> QColor:
    return QColor("#E8906F" if d.get("estado") == "semana" else
                  m.ESTADOS.get(d.get("estado"), m.ESTADOS["idle"])["acento"])


def centro_icono(r: QRectF) -> QPointF:
    return QPointF(r.left() + 10 + ICONO / 2, r.top() + ALTO_AVISO / 2)


def pintar_icono(p: QPainter, centro: QPointF, d: dict, escala: float = 1.0) -> None:
    """El circulito de color con el dibujito del aviso."""
    color = color_aviso(d)
    p.save()
    p.translate(centro)
    p.scale(escala, escala)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(con_alfa(color, 0.24))
    p.drawEllipse(QPointF(0, 0), ICONO / 2, ICONO / 2)
    pintar_icono_aviso(p, QPointF(0, 0), d.get("estado") or "", color)
    p.restore()


def pintar_aviso(p: QPainter, r: QRectF, col: dict, d: dict, entra: float, queda: float | None,
                 encima: bool = False, icono: bool = True) -> None:
    """El circulito de color con su ícono, el nombre de la sesión y el texto corto; si se puede ir a la
    terminal, una flechita. Abajo, una línea finita que se acorta con el tiempo que le queda (queda, de 1 a 0;
    None: sin línea, el aviso ya se está yendo). icono=False: lo pinta otro (viene en la gota de la muesca)."""
    color = color_aviso(d)
    cy = r.top() + ALTO_AVISO / 2
    sube = (1 - entra) * 4  # lo de adentro sube apenas mientras aparece
    centro = centro_icono(r) + QPointF(0, sube)
    halo = QRadialGradient(centro, ICONO * 1.6)
    halo.setColorAt(0.0, con_alfa(color, 0.22))
    halo.setColorAt(1.0, con_alfa(color, 0.0))
    # (un poco más arriba también: en la muesca de una MacBook el cuerpo sigue, y el halo se cortaría de golpe)
    p.fillRect(QRectF(r.left(), r.top() - ICONO, ICONO * 3, r.height() + ICONO), halo)
    if icono:
        pintar_icono(p, centro, d)
    titulo, texto = textos_aviso(d)
    x = r.left() + 10 + ICONO + 11
    flecha = ventanas.se_puede_ir(d)
    # (con su ancho completo: que el texto no se corte mientras la isla crece o se achica)
    derecha = r.left() + max(r.width(), d.get("_ancho") or 0.0)
    lugar = max(0.0, derecha - 14 - (16 if flecha else 0) - x)
    fuerte, suave = m.fuente(9, QFont.Weight.DemiBold), m.fuente(9)
    p.setFont(fuerte)
    p.setPen(col["texto"])
    p.drawText(QRectF(x, cy - 18 + sube, lugar + 2, 18), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft,
               QFontMetricsF(fuerte).elidedText(titulo, Qt.TextElideMode.ElideRight, lugar))
    p.setFont(suave)
    p.setPen(col["tenue"])
    p.drawText(QRectF(x, cy + 1 + sube, lugar + 2, 18), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
               QFontMetricsF(suave).elidedText(texto, Qt.TextElideMode.ElideRight, lugar))
    if flecha:  # "›": un clic lleva a esa sesión
        fx, pluma = r.right() - 19, QPen(con_alfa(col["texto"], 0.75 if encima else 0.4), 1.6)
        pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
        pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pluma)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline([QPointF(fx - 2.5, cy - 5 + sube), QPointF(fx + 2.5, cy + sube),
                        QPointF(fx - 2.5, cy + 5 + sube)])
    if queda and queda > 0:
        largo = (r.width() - 2 * RADIO) * queda
        pluma = QPen(con_alfa(color, 0.7), 1.6)
        pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pluma)
        p.drawLine(QPointF(r.center().x() - largo / 2, r.bottom() - 1.6),
                   QPointF(r.center().x() + largo / 2, r.bottom() - 1.6))


def pintar_icono_aviso(p: QPainter, c: QPointF, estado: str, color: QColor) -> None:
    """El dibujito de cada aviso: tilde (terminó), signo de admiración (necesita algo), cruz (error) y
    luna (límite de uso: duerme hasta que se renueve)."""
    pluma = QPen(color, 2.0)
    pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
    pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pluma)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if estado in ("listo", "subagente"):
        p.drawPolyline([c + QPointF(-5, 0.5), c + QPointF(-1.5, 4), c + QPointF(5.5, -3.5)])
    elif estado == "permiso":
        p.drawLine(c + QPointF(0, -6), c + QPointF(0, 1.5))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawEllipse(c + QPointF(0, 5.5), 1.4, 1.4)
    elif estado == "error":
        p.drawLine(c + QPointF(-4.5, -4.5), c + QPointF(4.5, 4.5))
        p.drawLine(c + QPointF(4.5, -4.5), c + QPointF(-4.5, 4.5))
    elif estado == "limite":
        pintar_luna(p, c + QPointF(-1, 0.5), color, 6.0)
    elif estado == "renovado":  # una flecha que da la vuelta: se renovó
        p.drawArc(QRectF(c.x() - 5.5, c.y() - 5.5, 11, 11), 40 * 16, 280 * 16)
        p.drawPolyline([c + QPointF(2.5, -7), c + QPointF(5.2, -4.4), c + QPointF(1.6, -2.8)])
    elif estado == "semana":  # la chispa de Wave: tu semana está lista
        chispa = QPainterPath(c + QPointF(0, -8))
        for dx, dy in ((8, 0), (0, 8), (-8, 0), (0, -8)):
            chispa.quadTo(c, c + QPointF(dx, dy))
        p.fillPath(chispa, color)
    else:  # (pensando u otro): tres puntitos
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        for dx in (-5, 0, 5):
            p.drawEllipse(c + QPointF(dx, 0), 1.6, 1.6)


def pintar_luna(p: QPainter, centro: QPointF, color: QColor, tam: float = 6.0) -> None:
    luna = QPainterPath()
    luna.addEllipse(centro, tam, tam)
    hueco = QPainterPath()
    hueco.addEllipse(centro + QPointF(tam * 0.55, -tam * 0.45), tam * 0.85, tam * 0.85)
    p.fillPath(luna.subtracted(hueco), color)


def color_liso(config: dict) -> tuple[int, int, int]:
    """El color elegido para la isla lisa: cada tema guarda el suyo."""
    tema = "claro" if config["tema"] == "claro" else "oscuro"
    return m.COLORES_LISOS[tema][config["barra"][f"color_{tema}"]][1]


def colores_isla(config: dict, alfa_fondo: int | None = None) -> dict:
    """Los colores de la isla según el tema y la mascota. alfa_fondo: cuánto tapa el vidrio (None: casi todo,
    como sin desenfoque). Con el estilo liso el fondo es opaco."""
    claro = config["tema"] == "claro"
    liso = config.get("barra", {}).get("estilo") == "liso"  # (Tu semana no pasa la config entera)
    cuerpo = QColor(*sprites.COLORES.get(config["aspecto"]["color"], sprites.COLORES["terracota"])[1])
    return {
        "claro": claro,
        "liso": liso,
        "acento": cuerpo,
        "fondo": (QColor(*color_liso(config)) if liso else
                  QColor(246, 246, 250, 242 if alfa_fondo is None else alfa_fondo) if claro
                  else QColor(20, 21, 28, 240 if alfa_fondo is None else alfa_fondo)),
        "texto": QColor(22, 22, 30) if claro else QColor(246, 246, 250),
        "tenue": QColor(22, 22, 30, 170 if liso else 150) if claro else QColor(236, 236, 245, 150),
        "linea": QColor(0, 0, 0, 22) if claro else QColor(255, 255, 255, 20),
    }


def pintar_vidrio(p: QPainter, forma: QPainterPath, r: QRectF, col: dict, canto: float = 0.0) -> None:
    """El vidrio en sí (lo que no cambia de un cuadro a otro): sombra, tinte, canto, brillo y borde. canto: con
    desenfoque atrás, cuánto se cierra el vidrio hacia el borde (ver Barra.canto). Con el estilo liso, solo el
    color y un borde finito."""
    if col["liso"]:
        p.fillPath(forma, col["fondo"])
        p.strokePath(forma, QPen(QColor(0, 0, 0, 36) if col["claro"] else QColor(255, 255, 255, 34), 1.0))
        return
    # Sombra suave, sin cajas: el mismo contorno, cada vez más ancho y más transparente.
    sombra = forma.translated(0, 3)
    for i in range(6, 0, -1):
        p.strokePath(sombra, QPen(QColor(0, 0, 0, 7 if not col["claro"] else 5), i * 2.4))
    p.fillPath(forma, col["fondo"])
    p.save()
    p.setClipPath(forma)
    if canto:
        # El canto: ahí atrás no hay desenfoque, así que el vidrio se cierra hacia el borde (en tres
        # pasadas, para que no se note el escalón), como el espesor de un vidrio de verdad.
        for ancho, alfa in ((canto * 2.6, 0.42), (canto * 1.5, 0.42), (canto * 0.7, 0.36)):
            p.strokePath(forma, QPen(con_alfa(col["fondo"], alfa), ancho))
    # El brillo de arriba, como la luz sobre una gota.
    brillo = QLinearGradient(0, r.top(), 0, r.bottom())
    brillo.setColorAt(0.0, QColor(255, 255, 255, 46 if not col["claro"] else 90))
    brillo.setColorAt(0.42, QColor(255, 255, 255, 6))
    brillo.setColorAt(1.0, QColor(0, 0, 0, 26 if not col["claro"] else 6))
    p.fillRect(r.adjusted(-10, -10, 10, 10), brillo)
    p.restore()
    # Borde: claro arriba y apagado abajo, como el canto de un vidrio.
    borde = QLinearGradient(0, r.top(), 0, r.bottom())
    borde.setColorAt(0.0, QColor(255, 255, 255, 120 if not col["claro"] else 230))
    borde.setColorAt(0.55, QColor(255, 255, 255, 26 if not col["claro"] else 120))
    borde.setColorAt(1.0, QColor(255, 255, 255, 60 if not col["claro"] else 200))
    p.strokePath(forma, QPen(borde, 1.1))
    if col["claro"]:
        p.strokePath(forma, QPen(QColor(0, 0, 0, 28), 0.6))


# --- la isla y la muesca de la MacBook, como dos gotas

ALCANCE = 78.0   # lo más que se estira el puente antes de cortarse, en px
PASO = 2.2       # cada cuánto se toma un punto del borde


def _caja(r: QRectF, radio: float) -> tuple[float, ...]:
    radio = min(radio, r.width() / 2, r.height() / 2)
    c = r.center()
    return c.x(), c.y(), r.width() / 2 - radio, r.height() / 2 - radio, radio


def unir(arriba: QRectF, radio_arriba: float, gota: QRectF, radio_gota: float, fuerza: float = 1.0) -> QPainterPath:
    """El contorno de los dos cuerpos juntos: `arriba`, pegado al borde de la pantalla, y `gota`. fuerza: 0, cada uno
    por su lado; 1, se atraen (un poco más, al llegar de golpe).

    Cada cuerpo es una distancia: cuánto le falta a un punto para tocarlo (negativa, adentro). La unión toma la menor
    de las dos, y donde las dos superficies están cerca las suma un poco. De ahí sale solo lo que hace un líquido:
    antes de tocarse se buscan, al tocarse se unen sin esquinas, al alejarse el puente se afina y se corta. El contorno
    se camina por el borde, sin calcular la superficie entera: tarda un par de milisegundos."""
    fuerza = max(0.0, fuerza)
    techo = arriba.top() - 4
    alto = arriba.adjusted(0, -60, 0, 0)  # (sigue más allá del borde de la pantalla)
    a, b = _caja(alto, radio_arriba), _caja(gota, radio_gota)
    hueco = gota.top() - arriba.bottom()
    cerca = 1 - min(1.0, max(0.0, hueco / ALCANCE))
    # Dónde nace el puente: en el medio de lo que tienen enfrentado. Cerca es ancho; lejos, un hilo.
    izq, der = max(arriba.left(), gota.left()), min(arriba.right(), gota.right())
    medio = (izq + der) / 2 if der > izq else min(max(gota.center().x(), arriba.left() + 24), arriba.right() - 24)
    ancho = max(26.0, gota.width() / 2 * cerca ** 1.3 + 66 * (1 - cerca))
    # Lo que se redondea el encuentro (pegadas, tapa la ranura que quedaría entre las dos)...
    filete = (9 + 15 * max(0.0, 1 - abs(hueco - 5) / 19)) * min(1.0, fuerza)
    # ...y lo que tira el puente: se tocan cuando los dos suman el doble del hueco, que es hasta ALCANCE.
    tira = max(0.0, 2 * max(0.0, hueco) + 30 * cerca ** 0.8 - 9) * fuerza
    al_lado = max(0.0, izq - der)  # de costado no se buscan
    tira *= max(0.0, 1 - al_lado / 30)
    if hueco > ALCANCE:
        tira *= max(0.0, 1 - (hueco - ALCANCE) / 34)
    fondo, grosor = gota.bottom(), max(1.0, gota.height() * 0.7)
    ax, ay, aw, ah, ar = a
    bx, by, bw, bh, br = b

    def campo(x: float, y: float) -> float:
        dx, dy = abs(x - ax) - aw, abs(y - ay) - ah
        da = (math.sqrt(dx * dx + dy * dy) if dx > 0 and dy > 0 else dx if dx > dy else dy) - ar
        dx, dy = abs(x - bx) - bw, abs(y - by) - bh
        db = (math.sqrt(dx * dx + dy * dy) if dx > 0 and dy > 0 else dx if dx > dy else dy) - br
        k = filete
        u = (x - medio) / ancho
        if -1 < u < 1 and y < fondo:
            u = 1 - (math.sqrt(u * u + 0.0064) - 0.08) / 0.9232  # en punta (apenas roma): así los costados son redondos
            k += tira * u * u * min(1.0, (fondo - y) / grosor)
        h = k - abs(da - db)
        return (da if da < db else db) - (h * h / (4 * k) if h > 0 else 0.0)

    def seguir(x: float, y: float, cerrado: bool) -> tuple[list[QPointF], bool]:
        """Camina por el borde desde (x, y), con el cuerpo a la izquierda, hasta salir por arriba o dar la vuelta. En
        lo recto da pasos más largos."""
        puntos, paso, nx, ny, e = [], PASO, 0.0, 0.0, 0.02
        for _ in range(700):
            for _ in range(4):  # al borde justo
                f = campo(x, y)
                gx, gy = (campo(x + e, y) - f) / e, (campo(x, y + e) - f) / e
                n = max(0.05, gx * gx + gy * gy)
                x, y = x - f * gx / n, y - f * gy / n
                if abs(f) < 0.05:
                    break
            puntos.append(QPointF(x, y))
            if len(puntos) > 6:
                if not cerrado and y < techo:
                    return puntos, True
                if cerrado and math.hypot(x - puntos[0].x(), y - puntos[0].y()) < paso * 0.8:
                    return puntos, True
            n = math.sqrt(gx * gx + gy * gy) or 1.0
            gx, gy = gx / n, gy / n
            paso = min(5.0, paso * 1.4) if gx * nx + gy * ny > 0.9998 else PASO
            nx, ny = gx, gy
            x, y = x + gy * paso, y - gx * paso
        return puntos, False

    camino = QPainterPath()
    borde, bien = seguir(arriba.left(), techo + 1, False)
    suelta = not bien or max(q.y() for q in borde) < min(gota.center().y(), gota.bottom() - 2)
    if bien:
        camino.addPolygon(QPolygonF(borde))
        camino.closeSubpath()
    else:  # no debería pasar: cada una por su lado
        camino.addRoundedRect(alto, radio_arriba, radio_arriba)
    if suelta and gota.bottom() > arriba.bottom():
        vuelta, bien = seguir(gota.center().x(), gota.bottom(), True)
        if bien:
            camino.addPolygon(QPolygonF(vuelta))
            camino.closeSubpath()
        else:
            camino.addRoundedRect(gota, radio_gota, radio_gota)
    camino.setFillRule(Qt.FillRule.WindingFill)
    return camino
