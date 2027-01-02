"""Una ventana que en la pantalla ocupa menos de lo que cree, para los compositores que no respetan lo transparente.

La isla y la mascota tienen una ventana más grande que lo que dibujan. En Windows, GNOME y KDE el mouse atraviesa la
parte vacía (en macOS, la isla lo pide con ventanas.dejar_pasar_mouse). Sway y los demás compositores hechos con wlroots (y Hyprland) no miran la zona de mouse de las ventanas
de XWayland: ese lugar vacío se comería los clics de lo que hay atrás. Ahí la ventana de verdad se achica a lo que se ve
(recortar), y para el resto del código sigue siendo la grande: mismo tamaño, mismas coordenadas.

En Windows cuida además que la ventana no cambie de tamaño sola al pasar a un monitor con otra escala (resizeEvent).

Al dibujar hay que correr el QPainter por -desfase(), y sumarle desfase() a la posición de los eventos.
"""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, QSize

import ventanas


class VentanaAjustada:
    """Va antes de QWidget en las bases. Sin activar_recorte(), no cambia nada."""

    _recorte: QRect | None = None  # la parte de la ventana grande que existe de verdad
    _entera = QRect()              # la grande, en coordenadas de la pantalla
    _medida: QSize | None = None   # el último tamaño que se le pidió

    def activar_recorte(self) -> None:
        self._entera = QRect(super().pos(), super().size())
        self._recorte = QRect(QPoint(0, 0), self._entera.size())

    def recortar(self, zona: QRectF | None = None) -> None:
        """Deja solo esa zona (en coordenadas de la grande), o la ventana entera."""
        if self._recorte is None:
            return
        nuevo = self.rect() if zona is None else zona.toAlignedRect().intersected(self.rect())
        if nuevo != self._recorte and not nuevo.isEmpty():
            self._recorte = nuevo
            self._acomodar()
            super().update()

    def recorte(self) -> QRectF | None:
        return None if self._recorte is None else QRectF(self._recorte)

    def desfase(self) -> QPointF:
        return QPointF() if self._recorte is None else QPointF(self._recorte.topLeft())

    def _acomodar(self) -> None:
        super().setGeometry(self._recorte.translated(self._entera.topLeft()))

    # Lo de QWidget que usan la isla y la mascota, en las coordenadas de la ventana grande.

    def pos(self) -> QPoint:
        return super().pos() if self._recorte is None else self._entera.topLeft()

    def x(self) -> int:
        return self.pos().x()

    def y(self) -> int:
        return self.pos().y()

    def width(self) -> int:
        return super().width() if self._recorte is None else self._entera.width()

    def height(self) -> int:
        return super().height() if self._recorte is None else self._entera.height()

    def rect(self) -> QRect:
        return super().rect() if self._recorte is None else QRect(QPoint(0, 0), self._entera.size())

    def geometry(self) -> QRect:
        return super().geometry() if self._recorte is None else QRect(self._entera)

    def move(self, *donde) -> None:
        if self._recorte is None:
            super().move(*donde)
            return
        self._entera.moveTopLeft(QPoint(*donde))
        super().move(self._entera.topLeft() + self._recorte.topLeft())

    def resize(self, *medida) -> None:
        self._medida = QSize(*medida)
        super().resize(self._medida)

    def resizeEvent(self, evento) -> None:
        """Windows: al arrastrarla a un monitor con otra escala, Qt le cambia el tamaño (del 125 % al 100 %, un 20 %
        menos) y no se lo devuelve: con cada cruce quedaba más chica y cortaba lo dibujado. Solo mide lo que se pidió."""
        super().resizeEvent(evento)
        if ventanas.ES_WINDOWS and self._recorte is None and self._medida and super().size() != self._medida:
            super().resize(self._medida)
            super().update()

    def setGeometry(self, *donde) -> None:
        self._medida = QRect(*donde).size()
        if self._recorte is None:
            super().setGeometry(*donde)
            return
        self._entera = QRect(*donde)
        self._recorte = self.rect()  # entera, hasta que se la vuelva a recortar
        self._acomodar()

    def mapToGlobal(self, punto):
        return super().mapToGlobal(punto) if self._recorte is None else punto + type(punto)(self.pos())

    def mapFromGlobal(self, punto):
        return super().mapFromGlobal(punto) if self._recorte is None else punto - type(punto)(self.pos())

    def update(self, *zona) -> None:
        if self._recorte is not None and zona:
            zona = (QRect(*zona).translated(-self._recorte.topLeft()),)
        super().update(*zona)
