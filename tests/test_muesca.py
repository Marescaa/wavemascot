"""La isla y la muesca de la MacBook: meterla y sacarla arrastrándola, y lo que se ve en el camino. La muesca es de
mentira (ninguna máquina de las pruebas tiene) y los resortes se avanzan a mano."""

import copy
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import animacion  # noqa: E402
import barra  # noqa: E402
import idiomas  # noqa: E402
import seguimiento  # noqa: E402
from PyQt6.QtCore import QEvent, QPointF, QRect, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QGuiApplication, QMouseEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

m = barra.m
MUESCA = QRectF(300, 0, 186, 32)
AREA = QRect(0, 32, 800, 768)


class Arrastre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])  # una para todas: con ella se irían los relojes

    def setUp(self):
        idiomas.usar("es")
        ruta = Path(tempfile.mkdtemp(prefix="wave-muesca-")) / "config.json"
        self.hay = True  # si la pantalla tiene muesca (con la MacBook cerrada, no)
        for parche in (mock.patch.object(m, "CONFIG", ruta), mock.patch.object(m, "log"),
                       mock.patch.object(m.cargar_config, "__defaults__", (ruta,)),
                       mock.patch.object(m.guardar_config, "__defaults__", (ruta,)),
                       mock.patch.object(animacion, "_reducir", False),
                       mock.patch.object(barra.ventanas, "muesca", lambda _p: QRectF(MUESCA) if self.hay else None),
                       mock.patch.object(barra.ventanas, "area_libre", lambda _p: AREA),
                       mock.patch.object(barra.ventanas, "sobre_la_barra_de_menus", self.nivel)):
            parche.start()
            self.addCleanup(parche.stop)
        self.niveles = []
        self.addCleanup(self.frenar)

    @staticmethod
    def frenar():
        for resorte in list(animacion._reloj().activos):  # los de esta isla no siguen en la prueba que viene
            animacion._reloj().sacar(resorte)

    def nivel(self, _ventana, encima):
        self.niveles.append(encima)

    def isla(self, donde="flotante", trabajando=True, **opciones):
        config = copy.deepcopy(m.CONFIG_DEFECTO)
        config["barra"].update(donde=donde, **opciones)
        m.guardar_config(config)
        b = barra.Barra(seguimiento.Monitor(None, Path(tempfile.mkdtemp())), leer=False, desenfocar=False)
        b.config = m.cargar_config()
        b.config_guardada = m.CONFIG.stat().st_mtime_ns
        b.resize(b.width(), b.height() + (0 if m.MAC else barra.ALTO_MUESCA))
        b.sesiones = [{"id": "a", "agente": "claude", "proyecto": "p", "titulo": "Una sesión", "inicio": 0.0, "ultima": 0.0,
                       "trabajando": trabajando, "transcurrido": 30.0, "falta": None, "historial": True, "tokens": 1,
                       "turno": 1, "salida": 1, "cache": 0, "contexto": 0, "agentes": 0, "herramienta": "", "plan": None}]
        b.trabajando = trabajando
        b.ubicar()
        for resorte in (b.r_ancho, b.r_alto):
            resorte.fijar(resorte.objetivo)
        b.show()
        b.ubicar()
        self.addCleanup(b.hide)
        return b

    def avanzar(self, veces=240):
        for _ in range(veces):
            for resorte in list(animacion._reloj().activos):
                if resorte.moviendose:  # otro lo pudo frenar en este mismo cuadro
                    resorte.avanzar(1 / 60)

    def mouse(self, b, tipo, punto):
        """Un evento del mouse en ese punto de la pantalla."""
        izquierdo = Qt.MouseButton.LeftButton
        local = punto - QPointF(b.pos())
        evento = QMouseEvent(tipo, local, punto, izquierdo, izquierdo, Qt.KeyboardModifier.NoModifier)
        {QEvent.Type.MouseButtonPress: b.mousePressEvent, QEvent.Type.MouseMove: b.mouseMoveEvent,
         QEvent.Type.MouseButtonRelease: b.mouseReleaseEvent}[tipo](evento)

    def llevar(self, b, *puntos):
        """Aprieta en el primero, pasa por los del medio y suelta en el último."""
        self.mouse(b, QEvent.Type.MouseButtonPress, puntos[0])
        for punto in puntos[1:]:
            self.mouse(b, QEvent.Type.MouseMove, punto)
            self.avanzar(12)
            self.assertFalse(b.grab().isNull())
        self.mouse(b, QEvent.Type.MouseButtonRelease, puntos[-1])

    def test_soltarla_cerca_de_la_muesca_la_mete(self):
        lugares = {QGuiApplication.primaryScreen().name(): {"borde": "abajo", "k": 0.25}}
        b = self.isla(lugares=lugares)
        desde = QPointF(b.pos()) + b.rect_cuerpo().center()
        self.llevar(b, desde, QPointF(393, 300), QPointF(393, 66))
        self.assertIsNotNone(b.gota)  # todavía subiendo
        self.avanzar()
        self.assertEqual((b.borde, b.muesca, b.arrastrando, b.gota), ("muesca", MUESCA, False, None))
        self.assertEqual(b.rect_cuerpo().translated(QPointF(b.pos())), QRectF(300, 0, 186, 32 + barra.ASOMA))
        disco = m.cargar_config()["barra"]
        self.assertEqual((disco["donde"], disco["lugares"]), ("muesca", lugares))  # y se acuerda de dónde flotaba
        self.assertEqual(b.isla, disco)  # la memoria igual que el disco: al releerlo no se vuelve a acomodar
        self.assertTrue(self.niveles[-1])

    def test_tirar_de_la_muesca_la_saca(self):
        for trabajando, abierta in ((True, False), (False, False), (True, True)):
            with self.subTest(trabajando=trabajando, abierta=abierta):
                b = self.isla("muesca", trabajando)
                b.abrir(abierta)
                self.avanzar()
                self.llevar(b, QPointF(393, 20), QPointF(393, 40), QPointF(393, 600), QPointF(200, 790))
                self.avanzar()
                self.assertEqual((b.borde, b.muesca, b.tope, b.r_iman.x), ("abajo", None, 0, 0.0))
                self.assertEqual(m.cargar_config()["barra"]["donde"], "flotante")
                self.assertEqual(b.isla, m.cargar_config()["barra"])
                self.assertFalse(self.niveles[-1])

    def test_si_no_se_aleja_vuelve_a_la_muesca(self):
        b = self.isla("muesca")
        self.llevar(b, QPointF(393, 40), QPointF(393, 90), QPointF(400, 120))  # estirando el cuello, sin cortarlo
        self.avanzar()
        self.assertEqual((b.borde, b.muesca), ("muesca", MUESCA))
        self.assertEqual(m.cargar_config()["barra"]["donde"], "muesca")

    def test_para_salir_hay_que_alejarse_mas_que_para_entrar(self):
        entre = QPointF(393, 32 + (barra.ENTRA[1] + barra.SALE[1]) / 2)
        b = self.isla()
        b.empezar_arrastre(QPointF(393, 400))
        b.arrastrar(entre)
        self.assertIsNone(b.cerca)       # viniendo de lejos, ahí todavía no la atrae
        b.arrastrar(QPointF(393, 40))
        self.assertEqual(b.cerca, MUESCA)
        b.arrastrar(entre)
        self.assertEqual(b.cerca, MUESCA)  # y ya agarrada, ahí todavía la tiene
        b.arrastrar(QPointF(393, 400))
        self.assertIsNone(b.cerca)

    def test_desde_la_lista_no_se_saca_sin_querer(self):
        b = self.isla("muesca")
        b.abrir(True)
        self.avanzar()
        self.llevar(b, QPointF(393, 32 + barra.ASOMA + 60), QPointF(393, 600))
        self.assertEqual((b.arrastrando, b.borde), (False, "muesca"))

    def test_sin_muesca_a_la_vista_moverla_no_cambia_lo_elegido(self):
        self.hay = False  # la MacBook cerrada, con un monitor
        b = self.isla("muesca")
        self.assertEqual(b.borde, "arriba")
        self.llevar(b, QPointF(b.pos()) + b.rect_cuerpo().center(), QPointF(393, 600), QPointF(200, 790))
        self.assertEqual(b.borde, "abajo")
        self.assertEqual(m.cargar_config()["barra"]["donde"], "muesca")  # al abrirla, vuelve

    def test_elegirlo_en_los_ajustes_la_lleva_sola(self):
        b = self.isla()
        for donde, borde in (("muesca", "muesca"), ("flotante", "arriba")):
            self.elegir(b, donde)
            config = m.cargar_config()
            self.assertTrue(b.arrastrando and b.volando)
            b.aplicar_opciones()  # otra opción tocada en el camino no la frena
            b.revisar_encima()
            self.assertFalse(b.timer_abrir.isActive())
            self.avanzar()
            self.assertEqual((b.borde, b.arrastrando, b.volando), (borde, False, None))
            self.assertEqual(m.cargar_config(), config)  # no anota nada

    def elegir(self, b, donde):
        """Como si se tocara en los ajustes."""
        config = m.cargar_config()
        config["barra"]["donde"] = donde
        m.guardar_config(config)
        b.config = config
        b.aplicar_opciones()

    def test_cambiarlo_dos_veces_seguidas_vale_lo_ultimo(self):
        for primero, borde in (("flotante", "arriba"), ("muesca", "muesca")):
            for cuadros in (0, 3, 10, 25, 45):  # en el aire, llegando o todavía fundiéndose
                with self.subTest(primero=primero, cuadros=cuadros):
                    b = self.isla(primero)
                    self.elegir(b, "muesca" if primero == "flotante" else "flotante")
                    self.avanzar(cuadros)
                    self.elegir(b, primero)
                    self.avanzar()
                    self.assertEqual((b.borde, b.muesca is not None, b.arrastrando, b.volando, b.gota),
                                     (borde, primero == "muesca", False, None, None))

    def test_apretarla_justo_antes_de_que_salga_sola_no_cambia_lo_elegido(self):
        b = self.isla("muesca")
        self.mouse(b, QEvent.Type.MouseButtonPress, QPointF(393, 40))
        self.elegir(b, "flotante")
        self.avanzar(5)
        self.mouse(b, QEvent.Type.MouseMove, QPointF(393, 300))
        self.mouse(b, QEvent.Type.MouseButtonRelease, QPointF(393, 40))
        self.avanzar()
        self.assertEqual((b.borde, b.volando, m.cargar_config()["barra"]["donde"]), ("arriba", None, "flotante"))

    def test_si_cambia_mientras_se_la_arrastra_vale_donde_se_la_suelta(self):
        b = self.isla()
        desde = QPointF(b.pos()) + b.rect_cuerpo().center()
        self.mouse(b, QEvent.Type.MouseButtonPress, desde)
        self.mouse(b, QEvent.Type.MouseMove, QPointF(393, 500))
        self.elegir(b, "muesca")
        self.mouse(b, QEvent.Type.MouseMove, QPointF(200, 790))
        self.avanzar(12)
        self.mouse(b, QEvent.Type.MouseButtonRelease, QPointF(200, 790))
        self.avanzar()
        self.assertEqual((b.borde, b.isla["donde"], m.cargar_config()["barra"]["donde"]), ("abajo", "flotante", "flotante"))

    def test_cerrar_la_macbook_en_el_camino(self):
        for cuadros in (10, 45):  # en el aire y fundiéndose
            with self.subTest(cuadros=cuadros):
                self.hay = True
                b = self.isla()
                self.elegir(b, "muesca")
                self.avanzar(cuadros)
                self.hay = False
                b.ubicar()  # (lo que hace el cambio de pantalla)
                self.avanzar()
                self.assertFalse(b.grab().isNull())
                self.assertEqual((b.borde, b.muesca, b.arrastrando, b.gota), ("arriba", None, False, None))
                self.assertEqual(b.r_iman.x, 0.0)  # vuelve al vidrio, no queda negra
                self.assertEqual(m.cargar_config()["barra"]["donde"], "muesca")  # al abrirla, vuelve

    def test_sacarla_con_un_permiso_a_la_vista_no_la_deja_angosta(self):
        b = self.isla("muesca")
        b.mostrar_pedido({"clave": "x", "pid": 1, "etiqueta": "npm", "herramienta": "Bash", "detalle": "npm i", "sonido": "",
                          "proyecto": "un-proyecto-largo", "chat": "Un chat", "vence": 9e9, "creado": 0})
        self.avanzar()
        self.llevar(b, QPointF(393, 10), QPointF(393, 300), QPointF(393, 700))
        self.avanzar()
        self.assertEqual((b.r_ancho.x, b.r_alto.x), (b.r_ancho.objetivo, b.r_alto.objetivo))

    def test_un_arrastre_corto_desde_justo_debajo_no_la_mete(self):
        b = self.isla()  # arriba al centro: ya flota pegada a la muesca
        desde = QPointF(b.pos()) + b.rect_cuerpo().center()
        self.llevar(b, desde, desde + QPointF(14, 4), desde + QPointF(16, 6))
        self.assertEqual(b.borde, "arriba")
        self.avanzar()
        desde = QPointF(b.pos()) + b.rect_cuerpo().center()
        self.llevar(b, desde, QPointF(393, 40), QPointF(393, 24))  # hasta la muesca, sí
        self.avanzar()
        self.assertEqual(b.borde, "muesca")

    def test_sin_muesca_soltarla_no_mueve_la_ventana_de_mas(self):
        self.hay = False
        b = self.isla()
        desde = QPointF(b.pos()) + b.rect_cuerpo().center()
        self.mouse(b, QEvent.Type.MouseButtonPress, desde)
        self.mouse(b, QEvent.Type.MouseMove, QPointF(393, 700))
        self.avanzar()
        with mock.patch.object(b, "repintar") as repintar:
            b.soltar(QPointF(393, 700))
        self.assertEqual(repintar.call_count, 1)

    def test_esconderla_en_el_camino_no_la_deja_a_medias(self):
        b = self.isla()
        b.config["barra"]["donde"] = "muesca"
        b.aplicar_opciones()
        self.avanzar(8)
        b.esconder()
        self.assertEqual((b.borde, b.arrastrando, b.volando, b.gota), ("muesca", False, None, None))
        self.avanzar()
        self.assertEqual(b.r_labio.x, 0.0)

    def test_el_comando_de_un_permiso_se_lee_con_el_tema_claro(self):
        b = self.isla("muesca")
        b.config["tema"] = "claro"
        b.pedido = {"clave": "x", "herramienta": "Bash", "detalle": "npm install vitest"}
        colores = [f.format.foreground().color() for capa in b.maquetar_detalle(400)[0] for f in capa.formats()]
        self.assertTrue(colores and all(c.lightness() > 200 for c in colores), colores)  # claro: el fondo es negro
        b.poner_en_muesca(None)
        colores = [f.format.foreground().color() for capa in b.maquetar_detalle(400)[0] for f in capa.formats()]
        self.assertTrue(all(c.lightness() < 60 for c in colores), colores)

    def test_al_terminar_los_ojos_se_van_suave(self):
        b = self.isla("muesca")
        fuerzas = []
        with mock.patch.object(b, "pintar_asomada", lambda p, _r, _c: fuerzas.append(p.opacity())):
            b.trabajando = False
            b.medir()
            for _ in range(30):
                b.grab()
                self.avanzar(1)
        self.assertTrue(fuerzas and min(fuerzas) > 0.99, fuerzas)  # se esconden subiendo, no se apagan

    def test_el_cuello_se_corta_al_estirarse(self):
        boca = barra.labio(MUESCA, barra.LABIO)
        cerca, lejos = (QRectF(320, boca.bottom() + d, 146, 30) for d in (20, barra.ALCANCE + 5))
        self.assertFalse(barra.cuello(boca, cerca).isEmpty())
        self.assertTrue(barra.cuello(boca, lejos).isEmpty())


if __name__ == "__main__":
    unittest.main()
