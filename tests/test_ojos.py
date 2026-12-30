"""Los ojos de la mascota (ojos.py) y lo que la barra lee de cada sesión: python -m unittest discover tests"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import barra  # noqa: E402
import ojos  # noqa: E402
import sprites  # noqa: E402
from PyQt6.QtCore import QRectF  # noqa: E402
from PyQt6.QtGui import QColor, QImage, QPainter  # noqa: E402


class Mirada(unittest.TestCase):
    def test_mira_parpadea_y_se_queda_en_rango(self):
        mirada = ojos.Mirada(semilla=3)
        mirada.animo = "despierta"
        se_movio = parpadeo = False
        t = 0.0
        for _ in range(1500):  # un minuto, a 25 cuadros por segundo
            t += 0.04
            se_movio |= mirada.avanzar(mirada.reloj + 0.04)
            parpadeo |= mirada.parpadeo_desde >= 0
            self.assertLessEqual(abs(mirada.x), 1.0001)
            self.assertLessEqual(abs(mirada.y), 1.0001)
        self.assertTrue(se_movio and parpadeo)

    def test_dormida_y_siguiendo_al_mouse(self):
        mirada = ojos.Mirada(semilla=1)
        mirada.animo = "dormida"
        self.assertTrue(mirada.cerrados)
        mirada.animo = "tranquila"
        mirada.seguir = (1.0, -1.0)
        for _ in range(40):
            mirada.avanzar(mirada.reloj + 0.04)
        self.assertAlmostEqual(mirada.x, 1.0, delta=0.02)
        self.assertAlmostEqual(mirada.y, -1.0, delta=0.02)

    def test_cada_estilo_tiene_sus_colores_y_su_ancho(self):
        for estilo in sprites.ESTILOS:
            aspecto = dict(sprites.ASPECTO_DEFECTO, estilo=estilo)
            self.assertEqual(ojos.colores(aspecto)["estilo"], estilo)
        for raro in ({"color": "no-existe"}, {"estilo": "no-existe"}, {}):  # un aspecto raro no rompe
            self.assertEqual(ojos.colores(raro)["estilo"], "clasico")

    def test_se_pintan_los_cuatro_estilos(self):
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QImage, QPainter
        from PyQt6.QtWidgets import QApplication
        app = type(self).app = QApplication.instance() or QApplication([])  # (con referencia: si no, muere al salir)
        for estilo in sprites.ESTILOS:
            for cerrados in (False, True):
                imagen = QImage(60, 40, QImage.Format.Format_ARGB32_Premultiplied)
                imagen.fill(0)
                mirada = ojos.Mirada(semilla=1)
                mirada.animo = "dormida" if cerrados else "tranquila"
                p = QPainter(imagen)
                ojos.pintar(p, QPointF(30, 20), 3, dict(sprites.ASPECTO_DEFECTO, estilo=estilo), mirada)
                p.end()
                pintados = sum(1 for x in range(60) for y in range(40) if imagen.pixelColor(x, y).alpha())
                self.assertGreater(pintados, 600, (estilo, cerrados))  # el display entero, igual en los cuatro
                # el filo claro por fuera y el contorno oscuro enseguida: se despega de cualquier fondo
                borde, adentro = imagen.pixelColor(30, 20 - 13), imagen.pixelColor(30, 20 - 11)
                self.assertGreater(borde.lightness(), 100, estilo)
                self.assertLess(adentro.lightness(), 90, estilo)
        del app


class VentanaDeSesion(unittest.TestCase):
    def test_lee_la_ventana_que_anoto_el_hook(self):
        import barra
        import mascota as m
        carpeta = Path(tempfile.mkdtemp())
        original, m.SESIONES = m.SESIONES, carpeta
        try:
            (carpeta / "a.json").write_text(json.dumps({"inicio": 1.0, "ventana": 1234}), encoding="utf-8")
            # de otro proceso que el que la anotó (la ventana se cerró y el número se recicló): no se salta
            (carpeta / "ajena.json").write_text(json.dumps({"ventana": 1234, "proceso": 99999999}), encoding="utf-8")
            if barra.ventanas.ES_WINDOWS:
                self.assertEqual(barra.ventana_de("ajena"), 0)
            (carpeta / "vieja.json").write_text(json.dumps({"inicio": 1.0}), encoding="utf-8")
            (carpeta / "rota.json").write_text("{roto", encoding="utf-8")
            (carpeta / "rara.json").write_text('{"ventana": "x"}', encoding="utf-8")
            self.assertEqual(barra.ventana_de("a"), 1234)
            for sesion in ("vieja", "rota", "rara", "no-existe"):
                self.assertEqual(barra.ventana_de(sesion), 0, sesion)
        finally:
            m.SESIONES = original


class CurvaDelPie(unittest.TestCase):
    def test_va_de_cero_a_uno_y_sin_uso_no_hay(self):
        self.assertEqual(barra.curva_chica([0] * 60), [])
        for serie in ([0] * 59 + [900], [5] * 60, [0, 40, 3] * 20):
            curva = barra.curva_chica(serie)
            self.assertEqual(max(curva), 1.0)
            self.assertGreaterEqual(min(curva), 0.0)

    def test_se_dibuja_y_no_se_sale_del_pie(self):
        foto = QImage(170, 40, QImage.Format.Format_ARGB32_Premultiplied)
        foto.fill(0)
        p = QPainter(foto)
        barra.Barra.pintar_curva(p, QRectF(10, 9, 145, 22), barra.curva_chica([0] * 59 + [900]), QColor("#d97757"))
        p.end()
        con_tinta = [(x, y) for x in range(170) for y in range(40) if foto.pixelColor(x, y).alpha()]
        self.assertTrue(con_tinta)
        self.assertTrue(all(8 <= x <= 160 and 3 <= y <= 32 for x, y in con_tinta))


class OpcionesDeLaIsla(unittest.TestCase):
    """Las opciones de la sección Dynamic Island cambian lo que la barra muestra (sin abrir ninguna ventana)."""

    def setUp(self):
        import copy
        import barra
        import mascota as m
        import seguimiento
        from PyQt6.QtWidgets import QApplication
        import idiomas
        idiomas.usar("es")
        self.app = QApplication.instance() or QApplication([])
        self.barra = barra.Barra(seguimiento.Monitor(None, Path(tempfile.mkdtemp())), leer=False, desenfocar=False)
        self.barra.config = copy.deepcopy(m.CONFIG_DEFECTO)
        sesion = {"id": "a", "proyecto": "p", "titulo": "Una sesión", "inicio": 0.0, "ultima": 0.0, "trabajando": True,
                  "transcurrido": 30.0, "falta": 60.0, "historial": True, "tokens": 1000, "turno": 10, "salida": 5,
                  "cache": 0, "contexto": 0, "agentes": 0, "herramienta": "Bash", "plan": (1, 3), "ventana": 0}
        self.barra.sesiones = [dict(sesion, id=str(i)) for i in range(9)]
        self.barra.eta = {"0": 60.0}
        self.barra.trabajando = True

    def test_arranca_escondida_sin_chats(self):
        # Al abrir la app no aparece: ni antes de la primera lectura ni después, si ningún chat se movió.
        import time
        import seguimiento
        b, isla = self.barra, self.barra.config["barra"]
        self.assertTrue(b.sin_chats())
        b.lector.listo.set()
        self.assertTrue(b.sin_chats())
        b.ultima_chat = seguimiento.ultima_actividad([{"ultima": time.time() - 60}], b.ultima_chat, time.time())
        self.assertFalse(b.sin_chats())  # un chat que se movió hace un minuto la trae
        isla["esconder_sin_chats"] = False
        b.ultima_chat = 0.0
        self.assertFalse(b.sin_chats())  # con la opción apagada está siempre

    def test_pastilla(self):
        b, isla = self.barra, self.barra.config["barra"]
        self.assertEqual(b.texto_chica(), ("~1:00", "9 sesiones"))
        isla["tiempo"], isla["sesiones"] = False, False
        principal, resto = b.texto_chica()
        self.assertNotIn("~", principal)
        self.assertEqual(resto, "")
        con_ojos = b.ancho_ojos()
        isla["ojos"] = False
        self.assertLess(b.ancho_ojos(), con_ojos)

    def test_se_elige_que_mostrar_mientras_trabaja(self):
        b, isla = self.barra, self.barra.config["barra"]
        for campo in ("eta", "foto_hora", "sesiones"):
            self.addCleanup(setattr, b, campo, getattr(b, campo))
        self.addCleanup(isla.__setitem__, "muestra", isla["muestra"])
        self.addCleanup(isla.__setitem__, "tiempo", isla["tiempo"])
        isla["tiempo"] = True
        b.foto_hora = time.time() + 3600  # (transcurrido suma desde la foto: acá no importa)
        completa = {"id": "x", "trabajando": True, "transcurrido": 3690.0, "plan": (1, 4), "turno": 42_000,
                    "herramienta": "mcp__slack__enviar", "historial": True, "agentes": 0}
        vacia = {**completa, "plan": None, "turno": 0, "herramienta": ""}
        b.eta = {"x": 30.0}
        for muestra, chica in (("falta", "~30 s"), ("lleva", "1:30"), ("tareas", "1/4 tareas"),
                               ("herramienta", "enviar"), ("tokens", "42 k tokens")):
            isla["muestra"] = muestra
            b.sesiones = [completa]
            self.assertIn(chica, b.texto_chica()[0])
            if muestra != "falta":  # sin ese dato: lo que lleva
                b.sesiones = [vacia]
                self.assertIn("1:30", b.texto_chica()[0], muestra)

    def test_abierta(self):
        import barra
        b, isla = self.barra, self.barra.config["barra"]
        altos = {}
        for filas in (3, 5, 8):
            isla["filas"] = filas
            altos[filas] = b.alto_abierta()
            self.assertEqual(b.max_filas(), filas)
            self.assertLessEqual(barra.ARRIBA + altos[filas] + 10, b.height())  # entra en la ventana, con la sombra
        self.assertLess(altos[3], altos[5])
        self.assertLess(altos[5], altos[8])
        isla["uso"] = False
        self.assertEqual(b.alto_abierta(), altos[8] - barra.USO)

    def test_a_los_costados_no_se_sale_de_la_pantalla(self):
        from PyQt6.QtGui import QGuiApplication
        b, isla = self.barra, self.barra.config["barra"]
        area = QGuiApplication.primaryScreen().availableGeometry()
        for posicion in ("izquierda", "centro", "derecha"):
            isla["posicion"] = posicion
            b.ubicar()
            for ancho in (140.0, 470.0):  # chica y abierta
                b.r_ancho.fijar(ancho)
                cuerpo = b.rect_cuerpo()
                izquierda = b.x() + cuerpo.left()
                self.assertGreaterEqual(izquierda, area.left(), posicion)
                self.assertLessEqual(izquierda + cuerpo.width(), area.right() + 1, posicion)
        isla["posicion"] = "izquierda"
        b.ubicar()
        b.r_ancho.fijar(140.0)
        self.assertLess(b.x() + b.rect_cuerpo().left() - area.left(), 20)  # la pastilla queda en la esquina

    def test_arrastrada_sigue_al_mouse_contra_la_barra_de_menus(self):
        """macOS no deja que la ventana pase por encima de la barra de menús: aunque la empuje para abajo, el cuerpo
        sigue centrado en el mouse, y al soltarla sale de donde se veía."""
        from unittest import mock
        import animacion
        import ventanas
        from PyQt6.QtCore import QPointF
        b, techo = self.barra, 34
        b.ubicar()
        with mock.patch.object(b, "isVisible", return_value=True), mock.patch.object(b, "guardar_lugar"), \
                mock.patch.object(animacion, "_reducir", False), \
                mock.patch.object(ventanas, "techo_real", side_effect=lambda v: max(techo, v.pos().y())):
            b.empezar_arrastre(QPointF(400, 300))
            b.r_dx.fijar(0.0)
            b.r_dy.fijar(0.0)
            for y in (60, 200, 500):
                b.arrastrar(QPointF(400, y))
                centro = QPointF(b.pos()) + b.rect_cuerpo().center()
                self.assertGreaterEqual(b.pos().y(), techo)
                self.assertAlmostEqual(centro.x(), 400, delta=1)
                self.assertAlmostEqual(centro.y(), y, delta=1)
            b.arrastrar(QPointF(400, 60))
            b.soltar(QPointF(400, 60))
            centro = QPointF(b.pos()) + b.rect_cuerpo().center()
            self.assertAlmostEqual(centro.y(), 60, delta=2)

    def test_lo_transparente_deja_pasar_el_mouse(self):
        """En macOS la ventana entera recibe los clics: solo los tiene que recibir con el mouse sobre el cuerpo o
        mientras se la aprieta."""
        from unittest import mock
        import barra
        import ventanas
        from PyQt6.QtCore import QPoint, QPointF
        b = self.barra
        b.ubicar()
        cuerpo = b.mapToGlobal(b.rect_cuerpo().center().toPoint())
        vacio = b.mapToGlobal(QPoint(b.width() // 2, b.height() // 2))
        with mock.patch.object(b, "isVisible", return_value=True), \
                mock.patch.object(ventanas, "ve_el_mouse_afuera", return_value=True), \
                mock.patch.object(ventanas, "dejar_pasar_mouse") as dejar, \
                mock.patch.object(barra.QCursor, "pos") as pos:
            for donde, apretado, pasa in ((vacio, None, True), (cuerpo, None, False),
                                          (vacio, (QPointF(), QPointF()), False)):
                pos.return_value, b.apretado = donde, apretado
                b.revisar_encima()
                dejar.assert_called_with(b, pasa)
        b.apretado = None

    def test_en_cualquier_borde_no_se_sale_de_la_pantalla(self):
        """Arrastrada a cualquier borde y a cualquier altura: chica, abierta o rayita, queda entera en la
        pantalla y pegada a ese borde."""
        from PyQt6.QtGui import QGuiApplication
        b, isla = self.barra, self.barra.config["barra"]
        pantalla = QGuiApplication.primaryScreen()
        area = pantalla.availableGeometry()
        import barra
        for borde in barra.m.BORDES:
            for k in (0.0, 0.3, 0.5, 1.0):
                isla["lugares"] = {pantalla.name(): {"borde": borde, "k": k}}
                b.ubicar()
                for ancho, alto in ((140.0, 30.0), (470.0, b.alto_abierta()), (5.0, 44.0)):
                    b.r_ancho.fijar(ancho)
                    b.r_alto.fijar(alto)
                    cuerpo = b.rect_cuerpo().translated(b.x(), b.y())
                    caso = f"{borde} {k} {ancho}x{alto}"
                    self.assertGreaterEqual(cuerpo.left(), area.left(), caso)
                    self.assertGreaterEqual(cuerpo.top(), area.top(), caso)
                    self.assertLessEqual(cuerpo.right(), area.right() + 1, caso)
                    self.assertLessEqual(cuerpo.bottom(), area.bottom() + 1, caso)
                    adentro = b.rect_cuerpo()  # y entra en la ventana (con lugar para la sombra a los lados)
                    self.assertTrue(b.rect().toRectF().contains(adentro), caso)
                    hueco = {"arriba": cuerpo.top() - area.top(), "abajo": area.bottom() + 1 - cuerpo.bottom(),
                             "izquierda": cuerpo.left() - area.left(), "derecha": area.right() + 1 - cuerpo.right()}
                    self.assertLessEqual(hueco[borde], barra.ARRIBA + 1, caso)  # pegada a su borde
        isla["lugares"] = {}

    def test_al_soltarla_se_pega_al_borde_mas_cercano(self):
        import barra
        from PyQt6.QtCore import QRect, QRectF
        area = QRect(0, 0, 1920, 1040)
        def soltar(x, y, w=140, h=30):
            return barra.elegir_lugar(area, QRectF(x, y, w, h))
        self.assertEqual(soltar(890, 20), ("arriba", 0.5))      # cerca del medio: el imán la centra
        self.assertEqual(soltar(40, 20), ("arriba", 0.0))       # cerca de la esquina: va a la esquina
        self.assertEqual(soltar(1760, 1000), ("abajo", 1.0))
        self.assertEqual(soltar(5, 300)[0], "izquierda")
        self.assertEqual(soltar(1900 - 140, 500), ("derecha", 0.5))
        borde, k = soltar(500, 1000)                             # lejos de los imanes: queda donde la soltaste
        self.assertEqual(borde, "abajo")
        self.assertAlmostEqual(k, (500 - barra.CORRIDO) / (1920 - 2 * barra.CORRIDO - 140), places=3)

    def en_la_muesca(self, muesca):
        """La isla metida en una muesca de mentira (en las pruebas la pantalla no tiene)."""
        import barra
        from unittest import mock
        b = self.barra
        for parche in (mock.patch.object(barra.ventanas, "muesca", lambda _p: muesca),
                       mock.patch.object(b, "guardar_lugar", lambda *_a: None),
                       mock.patch.object(b, "lugar", lambda _p: ("muesca", 0.5))):
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(b.poner_en_muesca, None)
        b.trabajando = False
        b.ubicar()
        return b

    def quieta(self):
        b = self.barra
        b.medir()
        for resorte in (b.r_ancho, b.r_alto):
            resorte.fijar(resorte.objetivo)
        return b.rect_cuerpo()

    def test_en_la_muesca_nada_queda_atras_de_ella(self):
        from PyQt6.QtCore import QPointF, QRectF
        muesca = QRectF(300, 0, 186, 34)
        b = self.en_la_muesca(muesca)
        chica = self.quieta()
        self.assertEqual(chica.height(), 34)
        for encima in (False, True):  # chica no sobresale de la muesca de verdad, tampoco con el mouse encima
            b.encima = encima
            self.quieta()
            caja = b.forma().boundingRect().translated(QPointF(b.base))
            self.assertTrue(muesca.contains(caja), caja)
        b.encima = False
        b.abierta = True
        self.addCleanup(setattr, b, "abierta", False)
        self.assertEqual(self.quieta().height(), 34 + b.alto_abierta())
        self.assertEqual(b.contenido().top(), 34)
        self.assertEqual(b.contenido().height(), b.alto_abierta())
        self.assertFalse(b.grab().isNull())

    def test_en_la_muesca_los_ojos_asoman_si_claude_trabaja(self):
        import barra
        from PyQt6.QtCore import QPointF, QRectF
        muesca = QRectF(300, 0, 186, 34)
        b = self.en_la_muesca(muesca)
        self.addCleanup(setattr, b, "trabajando", False)
        for trabajando, alto in ((True, 34 + barra.ASOMA), (False, 34)):
            b.trabajando = trabajando
            self.assertEqual(self.quieta().height(), alto)
            caja = b.forma().boundingRect().translated(QPointF(b.base))
            self.assertGreaterEqual(caja.left(), muesca.left())  # más alta, pero nunca más ancha
            self.assertLessEqual(caja.right(), muesca.right())
            self.assertFalse(b.grab().isNull())

    def test_el_nombre_que_asoma_rota_entre_las_que_trabajan(self):
        import barra
        b = self.barra
        self.addCleanup(setattr, b, "sesiones", b.sesiones)
        b.asomada, b.asomada_antes, b.asomada_desde, b.asomadas_vistas = ("", ""), "", -999.0, set()

        def ver(ahora, *trabajan):
            b.sesiones = [{"id": i, "titulo": "" if i == "c" else i.upper(), "proyecto": "wave",
                           "trabajando": i in trabajan} for i in ("b", "a", "c")]
            b.elegir_asomada(ahora)
            return b.asomada[1]
        vuelta = barra.SEG_ROTAR
        self.assertEqual(ver(0, "a"), "A")
        self.assertEqual(ver(vuelta * 3, "a"), "A")                  # una sola: no cambia
        self.assertEqual(ver(vuelta * 3 + 1, "a", "b"), "B")         # la que recién empieza, adelante
        self.assertEqual(ver(vuelta * 3 + 2, "a", "b"), "B")         # todavía no le toca a la otra
        self.assertEqual(ver(vuelta * 4 + 1, "a", "b"), "A")
        self.assertEqual(ver(vuelta * 4 + 2, "a", "b", "c"), "wave")  # sin título, el proyecto
        self.assertEqual({ver(vuelta * n + 2, "a", "b", "c") for n in (5, 6, 7)}, {"A", "B", "wave"})
        self.assertEqual(ver(vuelta * 7 + 3, "b"), "B")              # la que se veía terminó: pasa ya
        self.assertEqual(ver(vuelta * 9), "B")                       # ninguna: queda mientras se esconde

    def test_en_la_muesca_no_hay_rayita(self):
        from PyQt6.QtCore import QRectF
        b = self.en_la_muesca(QRectF(300, 0, 186, 34))
        self.addCleanup(b.isla.__setitem__, "pestana", b.isla["pestana"])
        b.isla["pestana"] = True
        self.addCleanup(setattr, b, "desplegada_hasta", b.desplegada_hasta)
        b.desplegada_hasta = 0.0
        self.assertFalse(b.quiere_raya())
        b.poner_en_muesca(None)
        self.assertTrue(b.quiere_raya())

    def test_fija_en_la_muesca_no_se_arrastra(self):
        from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt
        from PyQt6.QtGui import QMouseEvent
        b = self.barra
        izquierdo, nada = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
        for donde, arrastra in (("muesca", False), ("flotante", True)):
            if donde == "muesca":
                self.en_la_muesca(QRectF(300, 0, 186, 34))
            else:
                b.poner_en_muesca(None)
                b.borde, b.k = "arriba", 0.5
            punto = self.quieta().center()
            lejos = punto + QPointF(0, 200)
            b.mousePressEvent(QMouseEvent(QEvent.Type.MouseButtonPress, punto, b.mapToGlobal(punto), izquierdo,
                                          izquierdo, nada))
            b.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove, lejos, b.mapToGlobal(lejos), izquierdo, izquierdo,
                                         nada))
            self.assertEqual(b.arrastrando, arrastra, donde)
            b.apretado, b.arrastrando = None, False

    def test_donde_va_lo_dice_el_ajuste(self):
        import barra
        from unittest import mock
        from PyQt6.QtCore import QRectF
        b, isla = self.barra, self.barra.isla
        pantalla = b.pantalla_actual()
        self.addCleanup(isla.__setitem__, "donde", isla["donde"])
        self.addCleanup(isla.__setitem__, "lugares", isla["lugares"])
        isla["lugares"] = {pantalla.name(): {"borde": "abajo", "k": 0.25}}
        for donde, muesca, lugar in (("flotante", QRectF(300, 0, 186, 34), ("abajo", 0.25)),
                                     ("muesca", QRectF(300, 0, 186, 34), ("muesca", 0.5)),
                                     ("muesca", None, ("abajo", 0.25))):  # la MacBook cerrada: flota
            isla["donde"] = donde
            with mock.patch.object(barra.ventanas, "muesca", lambda _p, m=muesca: m):
                self.assertEqual(b.lugar(pantalla), lugar)

    def test_lugares_guardados_se_validan(self):
        import barra
        lugares = barra.m.lugares_validos({"\\\\.\\DISPLAY1": {"borde": "abajo", "k": 2},
                                           "b": {"borde": "afuera", "k": 0.5}, "c": {"borde": "arriba", "k": "x"},
                                           "d": {"borde": "arriba", "k": float("nan")}, "e": "roto",
                                           "f": {"borde": "izquierda", "k": True}})
        self.assertEqual(lugares, {"\\\\.\\DISPLAY1": {"borde": "abajo", "k": 1.0}})
        self.assertEqual(barra.m.lugares_validos("roto"), {})

    def test_pestanita(self):
        """Con la opción, sin nada que mirar es una rayita; con un permiso o el mouse encima, no."""
        import time
        b, isla = self.barra, self.barra.config["barra"]
        b.desplegada_hasta = 0.0
        self.assertFalse(b.quiere_raya())          # apagada por defecto
        isla["pestana"] = True
        self.assertTrue(b.quiere_raya())
        b.revisar_raya()
        self.assertTrue(b.raya)
        self.assertLess(b.r_alto.objetivo, 10)     # acostada contra el borde de arriba
        b.pedido = {"clave": "x", "etiqueta": "Bash"}
        self.assertFalse(b.quiere_raya())
        b.pedido = None
        b.encima = True
        self.assertFalse(b.quiere_raya())
        b.encima = False
        b.desplegada_hasta = time.monotonic() + 5  # terminó una sesión: un rato desplegada
        self.assertFalse(b.quiere_raya())
        isla["pestana"] = False

    def mouse(self, tipo: str, punto) -> None:
        from PyQt6.QtCore import QEvent, QPointF, Qt
        from PyQt6.QtGui import QMouseEvent
        izq, nada = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
        clase, boton, botones = {"apretar": (QEvent.Type.MouseButtonPress, izq, izq),
                                 "mover": (QEvent.Type.MouseMove, nada, izq),
                                 "soltar": (QEvent.Type.MouseButtonRelease, izq, nada)}[tipo]
        evento = QMouseEvent(clase, QPointF(punto), QPointF(self.barra.mapToGlobal(QPointF(punto))), boton, botones,
                             Qt.KeyboardModifier.NoModifier)
        {"apretar": self.barra.mousePressEvent, "mover": self.barra.mouseMoveEvent,
         "soltar": self.barra.mouseReleaseEvent}[tipo](evento)

    def pedir(self, clave: str, hace: float = 5.0, en_cola: int = 0) -> dict:
        """Un pedido a la vista desde hace tantos segundos, ya pintado. Devuelve sus botones."""
        import time
        b = self.barra
        pedido = {"clave": clave, "etiqueta": "Bash", "ventana": 0}
        b.mostrar_pedido(pedido)
        b.en_cola = en_cola
        b.pedido_desde = time.monotonic() - hace
        b.r_pedido.fijar(1.0)
        b.medir()
        b.r_ancho.fijar(b.r_ancho.objetivo)
        b.r_alto.fijar(b.r_alto.objetivo)
        b.grab()
        return dict(b.zonas_pedido)

    def test_el_permiso_recibe_lo_que_se_apreto(self):
        """Lo que vale es lo que había al apretar: ese botón de ese pedido, ya a la vista."""
        from PyQt6.QtCore import QPointF
        b, decididos = self.barra, []
        b.decidir = lambda que: decididos.append((que, b.pedido["clave"]))

        boton = self.pedir("x")["allow"].center()
        self.mouse("apretar", boton)            # apretado para x, que se contesta en otro lado y llega y
        self.pedir("y")
        self.mouse("soltar", boton)
        self.assertEqual(decididos, [])

        boton = self.pedir("x", hace=0.1)["allow"].center()
        self.mouse("apretar", boton)            # recién aparecido: el clic iba para otra cosa, aunque se
        self.assertFalse(b.agarrable)           # suelte mucho después (y de ahí tampoco se arrastra)
        b.pedido_desde -= 5
        self.mouse("soltar", boton)
        self.assertEqual(decididos, [])

        boton = self.pedir("x")["allow"].center()
        self.mouse("apretar", boton)            # desde el botón no se arrastra ni se contesta
        self.mouse("mover", boton + QPointF(60, 60))
        self.assertFalse(b.arrastrando)
        self.mouse("soltar", boton + QPointF(60, 60))
        self.assertEqual(decididos, [])

        for que in ("allow", "deny"):
            self.mouse("apretar", boton := b.zonas_pedido[que].center())
            self.mouse("soltar", boton)
        self.assertEqual(decididos, [("allow", "x"), ("deny", "x")])

    def avisar(self, sesion: str = "s1", ventana: int = 77) -> dict:
        """Un aviso a la vista (como si hubiera llegado por ~/.wavemascot/avisos), ya estirado y pintado."""
        b = self.barra
        b.encolar_aviso({"estado": "listo", "mensaje": "Terminé", "titulo": "Un chat", "sesion": sesion,
                         "ventana": ventana, "segundos": 30})
        if not b.aviso:
            b.mostrar_aviso(b.avisos_cola.pop(0))
        b.r_aviso.fijar(1.0)
        b.medir()
        b.r_ancho.fijar(b.r_ancho.objetivo)
        b.r_alto.fijar(b.r_alto.objetivo)
        b.grab()
        return b.aviso

    def test_el_aviso_recibe_lo_que_se_apreto(self):
        """Un clic en el aviso trae la ventana de esa sesión, pero solo si sigue siendo el aviso que se apretó."""
        import barra
        import mascota as m
        b, enfocadas = self.barra, []
        antes_enfocar, antes_avisos = barra.ventanas.enfocar, m.AVISOS
        barra.ventanas.enfocar = lambda v: enfocadas.append(v) or True
        m.AVISOS = Path(tempfile.mkdtemp())  # (revisar_avisos no toca la carpeta de verdad)
        try:
            self.assertEqual(self.avisar()["ventana"], 77)
            centro = b.rect_cuerpo().center()
            self.mouse("apretar", centro)
            self.assertEqual(b.blanco[0], "aviso")
            self.avisar(ventana=88)                 # lo nuevo de esa sesión lo reemplaza con el botón apretado
            self.mouse("soltar", centro)
            self.assertEqual(enfocadas, [])
            self.assertIsNotNone(b.aviso)           # (y el nuevo sigue a la vista)

            self.mouse("apretar", centro)
            b.aviso = None                          # se fue con el botón apretado: al soltar no se abre la lista
            self.mouse("soltar", centro)
            self.assertEqual(enfocadas, [])
            self.assertFalse(b.abierta)

            self.avisar(sesion="s2", ventana=99)
            self.mouse("apretar", centro := b.rect_cuerpo().center())
            self.mouse("soltar", centro)
            self.assertEqual(enfocadas, [99])
            self.assertIsNone(b.aviso)
            self.assertFalse(b.abierta)             # el clic en el aviso no estira la isla
            self.mouse("apretar", centro)           # el segundo clic de un doble clic: el aviso se está yendo
            self.mouse("soltar", centro)
            self.assertFalse(b.abierta)
            self.assertEqual(enfocadas, [99])
        finally:
            barra.ventanas.enfocar, m.AVISOS = antes_enfocar, antes_avisos

    def test_un_aviso_despliega_la_rayita_y_no_se_estira(self):
        b, isla = self.barra, self.barra.config["barra"]
        isla["pestana"], b.desplegada_hasta = True, 0.0
        b.revisar_raya()
        self.assertTrue(b.raya)
        self.avisar()
        self.assertFalse(b.raya)                    # se despliega ya
        self.assertFalse(b.quiere_raya())
        b.encima = True                             # con el mouse encima del aviso no se abre la lista
        b.esperar_para_abrir()
        self.assertFalse(b.timer_abrir.isActive())
        b.encima, isla["pestana"] = False, False

    def test_el_aviso_se_pinta_en_cualquier_borde(self):
        b = self.barra
        self.avisar()
        for borde in ("arriba", "abajo", "izquierda", "derecha"):
            b.borde = borde
            self.assertFalse(b.grab().isNull(), borde)
        b.borde = "arriba"

    def test_apretar_denegar_nunca_permite(self):
        """Con otro pedido en cola la pastilla es más ancha: si se contesta en otro lado con el botón apretado,
        se angosta y debajo del mouse puede quedar Permitir."""
        from PyQt6.QtCore import QPointF
        b, decididos = self.barra, []
        b.decidir = decididos.append
        cruzados = 0
        for borde in ("arriba", "abajo", "izquierda", "derecha"):
            for k in (0.0, 0.5, 1.0):
                b.borde, b.k = borde, k
                for antes, despues in ((1, 0), (0, 1)):
                    ancho = int(self.pedir("x", en_cola=antes)["deny"].width())
                    for x in range(1, ancho, 2):
                        zona = self.pedir("x", en_cola=antes)["deny"]
                        punto = QPointF(zona.left() + x, zona.center().y())
                        self.mouse("apretar", punto)
                        b.en_cola = despues
                        b.medir()
                        b.r_ancho.fijar(b.r_ancho.objetivo)
                        b.grab()
                        cruzados += b.zonas_pedido["allow"].contains(punto)
                        self.mouse("soltar", punto)
        self.assertGreater(cruzados, 0)  # (si no, este test no prueba nada)
        self.assertEqual(set(decididos), {"deny"})

    def test_un_pedido_nuevo_no_hereda_los_botones_del_anterior(self):
        b = self.barra
        for olvidar in (b.soltar_pedidos, lambda: b.mostrar_pedido({"clave": "y", "etiqueta": "Bash"})):
            self.assertTrue(self.pedir("x"))
            olvidar()
            self.assertEqual(b.zonas_pedido, {})

    def test_las_filas_reciben_lo_que_se_apreto(self):
        """La × saca la sesión que se apretó aunque las filas se reordenen con el botón apretado, y un clic en la
        pastilla cerrada no toca lo de adentro si se abre."""
        from PyQt6.QtCore import QPointF, QRectF
        b = self.barra
        b.sesiones = [dict(s, trabajando=False, ventana=7) for s in b.sesiones[:3]]
        quitadas, saltos = [], []
        b.quitar = lambda s, punto: quitadas.append(s["id"])
        b.abierta = True
        b.r_contenido.fijar(1.0)
        punto = QPointF(200, 100)
        b.cruces = [(QRectF(190, 90, 20, 20), b.sesiones[1])]
        self.mouse("apretar", punto)
        b.cruces = [(QRectF(190, 90, 20, 20), b.sesiones[2])]
        self.mouse("soltar", punto)
        self.assertEqual(quitadas, ["1"])
        b.cruces, b.abierta = [], False
        b.r_contenido.fijar(0.0)
        import barra
        original, barra.ventanas.enfocar = barra.ventanas.enfocar, lambda v: saltos.append(v)
        try:
            centro = b.rect_cuerpo().center()
            b.timer_abrir.start(0)
            self.mouse("apretar", centro)
            self.assertFalse(b.timer_abrir.isActive())   # no se abre sola con el botón apretado
            b.filas = [(QRectF(0, 0, 600, 600), b.sesiones[0])]
            self.mouse("soltar", centro)
        finally:
            barra.ventanas.enfocar = original
            b.timer_abrir.stop()
        self.assertEqual(saltos, [])
        self.assertTrue(b.abierta)

    def test_la_rayita_se_toca_y_al_esconderse_vuelve_desplegada(self):
        from PyQt6.QtCore import QPointF
        b, isla = self.barra, self.barra.config["barra"]
        isla["pestana"] = True
        for borde, punto in (("arriba", QPointF(0, 1)), ("abajo", QPointF(0, -1)),
                             ("izquierda", QPointF(1, 0)), ("derecha", QPointF(-1, 0))):
            b.borde, b.abierta, b.desplegada_hasta, b.raya = borde, False, 0.0, False
            b.revisar_raya()
            for resorte in (b.r_raya, b.r_ancho, b.r_alto):
                resorte.fijar(resorte.objetivo)
            c = b.rect_cuerpo().center()
            orilla = {"arriba": QPointF(c.x(), 0), "abajo": QPointF(c.x(), b.height()),
                      "izquierda": QPointF(0, c.y()), "derecha": QPointF(b.width(), c.y())}[borde]
            self.mouse("apretar", orilla + punto)   # contra el borde de la pantalla
            b.revisar_raya()                        # (al apretar se despliega)
            self.mouse("soltar", orilla + punto)
            self.assertTrue(b.abierta, borde)
            b.abierta, b.encima = False, True       # ya desplegada por el mouse, en el mismo lugar
            b.revisar_raya()
            for resorte in (b.r_raya, b.r_ancho, b.r_alto):
                resorte.fijar(resorte.objetivo)
            self.assertEqual(b.que_hay_en(orilla + punto), ("abrir", ""), borde)
            b.encima = False
            b.revisar_raya()
            self.assertTrue(b.raya)
            b.r_raya.fijar(1.0)
            b.esconder()
            self.assertEqual((b.raya, b.r_raya.x), (False, 0.0))
            self.assertGreater(b.rect_cuerpo().height(), 20)

    def test_si_no_llega_el_soltar_se_suelta_sola(self):
        b = self.barra
        fisico = [True]
        b.boton_apretado = lambda: fisico[0]
        centro = b.rect_cuerpo().center()
        self.mouse("apretar", centro)
        self.assertTrue(b.con_mouse)
        fisico[0] = False
        b.vigilar_boton()
        self.assertIsNotNone(b.apretado)      # el soltar puede estar por llegar: es un clic
        b.suelto_desde -= 1
        b.vigilar_boton()
        self.assertIsNone(b.apretado)
        self.mouse("apretar", centro)         # con el dedo o un administrador al frente no se ve apretado:
        b.vigilar_boton()                     # no se sabe, así que no se lo da por suelto
        self.assertIsNone(b.suelto_desde)
        self.mouse("soltar", centro)
        self.assertTrue(b.abierta)

    def test_abrirla_con_el_mouse_encima_espera_a_que_se_suelte_el_boton(self):
        from PyQt6.QtCore import QPointF
        b, isla = self.barra, self.barra.config["barra"]
        b.encima = True
        afuera = QPointF(b.rect_cuerpo().center().x(), 1)   # encima, pero arriba del cuerpo: no hay qué tocar
        b.esperar_para_abrir()
        self.mouse("apretar", afuera)
        self.assertFalse(b.timer_abrir.isActive())
        self.mouse("soltar", afuera)
        self.assertTrue(b.timer_abrir.isActive())
        b.timer_abrir.stop()
        isla["abrir"] = "clic"
        self.mouse("apretar", afuera)
        self.mouse("soltar", afuera)
        self.assertFalse(b.timer_abrir.isActive())

    @unittest.skipUnless(os.name == "nt", "GetAsyncKeyState es de Windows")
    def test_boton_apretado_con_el_mouse_para_zurdos(self):
        import barra
        from unittest import mock
        for invertido, principal in ((0, 0x01), (1, 0x02)):
            falso = mock.Mock()
            falso.GetSystemMetrics.return_value = invertido
            falso.GetAsyncKeyState.side_effect = lambda tecla, p=principal: -0x8000 if tecla == p else 0
            with mock.patch.object(barra.ctypes, "windll", mock.Mock(user32=falso)):
                self.assertTrue(barra.Barra.boton_apretado(), invertido)

    def test_se_pinta_con_cualquier_combinacion(self):
        b, isla = self.barra, self.barra.config["barra"]
        for abierta in (False, True):
            for valor in (True, False):
                for clave in ("ojos", "seguir_mouse", "tiempo", "sesiones", "uso", "saltar", "rebote", "latido"):
                    isla[clave] = valor
                b.abierta = abierta
                b.r_contenido.fijar(1.0 if abierta else 0.0)
                b.medir()
                b.r_ancho.fijar(b.r_ancho.objetivo)
                b.r_alto.fijar(b.r_alto.objetivo)
                self.assertFalse(b.grab().isNull())
        self.assertFalse(b.hay_pantalla_completa() and not isla["pantalla_completa"])
        isla["pantalla_completa"] = False
        self.assertFalse(b.hay_pantalla_completa())


if __name__ == "__main__":
    unittest.main()
