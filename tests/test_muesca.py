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
        self.assertEqual(b.r_union.x, 0.0)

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
        with mock.patch.object(b, "pintar_asomada", lambda p, _r, _c, _v=None: fuerzas.append(p.opacity())):
            b.trabajando = False
            b.medir()
            for _ in range(30):
                b.grab()
                self.avanzar(1)
        self.assertTrue(fuerzas and min(fuerzas) > 0.99, fuerzas)  # se esconden subiendo, no se apagan

    def test_se_unen_como_gotas_y_se_cortan_al_estirarse(self):
        def partes(hueco, fuerza=1.0, x=310):
            gota = QRectF(x, MUESCA.bottom() + hueco, 168, 30)
            return len(barra.unir(MUESCA, 10, gota, 15, fuerza).toSubpathPolygons())
        for hueco in range(-40, 74, 3):
            self.assertEqual(partes(hueco), 1, hueco)
        for hueco in range(82, 140, 3):
            self.assertEqual(partes(hueco), 2, hueco)
        self.assertEqual(partes(30, 0.0), 2)   # sin fuerza, cada una por su lado
        self.assertEqual(partes(10, x=560), 2)  # al costado no se buscan

    def test_si_se_arrepiente_vuelve_a_asomar(self):
        b = self.isla("muesca")
        self.llevar(b, QPointF(393, 40), QPointF(393, 90), QPointF(393, 95))
        self.avanzar()
        self.assertEqual((b.borde, b.gota, b.r_alto.x), ("muesca", None, 32 + barra.ASOMA))

    def test_se_vuelve_negra_de_a_poco(self):
        b = self.isla()
        desde = QPointF(b.pos()) + b.rect_cuerpo().center()
        self.mouse(b, QEvent.Type.MouseButtonPress, desde)
        for y in (120, 40, 24):
            self.mouse(b, QEvent.Type.MouseMove, QPointF(393, y))
        self.avanzar(12)
        self.assertTrue(0.1 < b.r_iman.x < 0.7, b.r_iman.x)      # ya se unieron, y todavía tiene su color
        self.assertGreater(b.r_union.x, 0.9)
        self.avanzar(80)
        self.assertGreater(b.r_iman.x, 0.99)
        self.mouse(b, QEvent.Type.MouseMove, QPointF(393, 300))
        self.avanzar(12)
        self.assertTrue(0.3 < b.r_iman.x < 0.9, b.r_iman.x)      # se cortó, y sigue oscura un rato

    def test_los_ojos_no_se_apagan_al_entrar(self):
        b = self.isla()
        vistos = []
        self.llevar(b, QPointF(b.pos()) + b.rect_cuerpo().center(), QPointF(393, 40), QPointF(393, 24))
        with mock.patch.object(b, "pintar_ojos", lambda p, c, _col: vistos.append((p.opacity(), c.y() + b.pos().y()))):
            for _ in range(60):
                b.grab()
                self.avanzar(1)
        self.assertTrue(vistos and min(o for o, _ in vistos) > 0.99)
        self.assertLess(max(abs(y - z) for (_, y), (_, z) in zip(vistos, vistos[1:])), 8)  # viajan: no saltan

    # --- salir de la muesca con un aviso y esconderse

    def avisar(self, b, **otros):
        b.mostrar_aviso({"estado": "listo", "titulo": "Una sesión", "mensaje": "Terminó", "detalle": "", "sesion": "a",
                         "sonido": "", "segundos": 5.0, "ventana": 0, "chat_abierto": "", "abrir": "", "_clave": "1", **otros})
        b.r_aviso.ir_a(1.0)
        b.medir()

    def callar(self, b):
        b.aviso = None
        b.r_aviso.ir_a(0.0)
        b.medir()

    def pasos(self, b, veces=240):
        """Los pasos por los que va y, en cada cuadro, cuántos pedazos tiene y si sigue abajo de la muesca."""
        vistos = []
        for _ in range(veces):
            self.avanzar(1)
            b.medir()  # (en la app pasa todo el tiempo: no tiene que frenar nada)
            self.assertFalse(b.grab().isNull())
            forma = b.forma()
            self.assertEqual(len(forma.toSubpathPolygons()), 1)
            self.assertTrue(forma.contains(QPointF(b.width() / 2, 16)))  # nunca deja de tapar la muesca
            if not vistos or vistos[-1] != b.brote:
                vistos.append(b.brote)
        return vistos

    def test_un_aviso_sale_como_una_gota_y_se_esconde_igual(self):
        b = self.isla("muesca", trabajando=False)
        self.avanzar()
        self.assertEqual((b.brote, b.r_alto.x), ("", 32))
        self.avisar(b)
        self.assertEqual(self.pasos(b), ["cae", ""])
        self.assertEqual((b.r_alto.x, b.r_brote.x, b.r_lleva.x), (32 + barra.ALTO_AVISO, 0.0, 1.0))
        self.callar(b)
        self.assertEqual(self.pasos(b), ["junta", "sube", ""])
        self.assertEqual((b.r_alto.x, b.r_ancho.x, b.r_brote.x), (32, 186, 0.0))

    def test_al_empezar_y_terminar_claude_tambien(self):
        b = self.isla("muesca", trabajando=False)
        self.avanzar()
        b.trabajando = b.sesiones[0]["trabajando"] = True
        b.medir()
        self.assertEqual(self.pasos(b), ["cae", ""])
        self.assertEqual((b.r_alto.x, b.r_ancho.x), (32 + barra.ASOMA, 186))
        b.trabajando = b.sesiones[0]["trabajando"] = False
        b.medir()
        self.assertEqual(self.pasos(b), ["junta", "sube", ""])

    def test_con_claude_trabajando_los_ojos_se_cambian_por_el_aviso(self):
        b = self.isla("muesca")
        self.avanzar()
        self.avisar(b)
        self.assertEqual(self.pasos(b), ["cambia", ""])
        self.assertEqual((b.r_alto.x, b.r_lleva.x), (32 + barra.ALTO_AVISO, 1.0))
        self.callar(b)
        self.assertEqual(self.pasos(b), ["cambia", ""])
        self.assertEqual((b.r_alto.x, b.r_lleva.x), (32 + barra.ASOMA, 0.0))

    def test_se_puede_arrepentir_en_cualquier_momento(self):
        for trabajando in (False, True):
            for cuadros in range(0, 60, 4):
                with self.subTest(trabajando=trabajando, cuadros=cuadros):
                    b = self.isla("muesca", trabajando)
                    self.avanzar()
                    alto = b.r_alto.x
                    self.avisar(b)
                    self.avanzar(cuadros)
                    self.callar(b)          # se va antes de terminar de salir
                    self.avanzar(cuadros)
                    self.avisar(b)          # y llega otro antes de que se esconda
                    self.avanzar()
                    self.assertEqual((b.brote, b.r_brote.x, b.r_alto.x), ("", 0.0, 32 + barra.ALTO_AVISO))
                    self.callar(b)
                    self.avanzar()
                    self.assertEqual((b.brote, b.r_brote.x, b.r_alto.x), ("", 0.0, alto))

    def test_un_permiso_no_espera_a_la_gota(self):
        b = self.isla("muesca")
        self.avanzar()
        self.avisar(b)
        self.avanzar(6)
        b.aviso = None
        b.mostrar_pedido({"clave": "x", "pid": 1, "etiqueta": "npm", "herramienta": "Bash", "detalle": "npm i", "sonido": "",
                          "proyecto": "p", "chat": "c", "vence": 9e9, "creado": 0})
        b.r_pedido.ir_a(1.0)
        b.medir()
        self.assertEqual((b.brote, b.r_brote.objetivo), ("", 0.0))
        self.avanzar()
        b.grab()
        self.assertIn("allow", b.zonas_pedido)
        self.assertEqual(b.r_alto.x, 32 + barra.ALTO_PEDIDO)

    def test_los_ojos_nunca_se_salen_de_la_gota(self):
        b = self.isla("muesca", trabajando=False)
        self.avanzar()
        b.hecho, b.hecho_desde = ("Permitido", 9e9, "allow"), 0.0
        b.mostrado = ("hecho", ("Permitido", "allow"))
        b.r_pedido.ir_a(1.0)
        b.medir()
        for cuadros in (240, 60):  # sale y se esconde
            for _ in range(cuadros):
                self.avanzar(1)
                donde = []
                with mock.patch.object(b, "pintar_ojos", lambda p, c, _col: donde.append(p.transform().map(c).x())):
                    b.grab()
                if donde:
                    escala, gota = b.devicePixelRatioF(), b.rect_brote()
                    self.assertGreater(donde[-1] / escala, gota.left() + 14)
                    self.assertLess(donde[-1] / escala, gota.right() - 14)
            b.hecho = None
            b.r_pedido.ir_a(0.0)
            b.medir()

    def test_mientras_se_abre_un_permiso_no_hay_nada_que_tocar(self):
        b = self.isla("muesca", trabajando=False)
        self.avanzar()
        b.mostrar_pedido({"clave": "x", "pid": 1, "etiqueta": "npm", "herramienta": "Bash", "detalle": "npm i", "sonido": "",
                          "proyecto": "p", "chat": "c", "vence": 9e9, "creado": 0})
        b.r_pedido.ir_a(1.0)
        b.medir()
        for _ in range(90):
            self.avanzar(1)
            b.grab()
            if b.r_brote.x > 0.01:  # los botones todavía viajan: "Denegar" se ve donde va a ir "Permitir"
                self.assertEqual(b.zonas_pedido, {})
        self.assertIn("deny", b.zonas_pedido)

    def test_otra_opcion_tocada_mientras_sale_no_la_corta(self):
        b = self.isla("muesca", trabajando=False)
        self.avanzar()
        self.avisar(b)
        self.avanzar(6)
        antes = (b.brote, b.r_brote.x)
        self.assertEqual(antes[0], "cae")
        b.ubicar()
        self.assertEqual((b.brote, b.r_brote.x), antes)

    def test_esconderla_mientras_se_funde_no_la_deja_baja(self):
        for cuadros in (0, 3, 9):
            b = self.isla()
            self.llevar(b, QPointF(b.pos()) + b.rect_cuerpo().center(), QPointF(393, 300), QPointF(393, 66))
            self.avanzar(cuadros)
            b.esconder()
            b.show()
            b.medir()
            self.avanzar()
            self.assertEqual(b.r_alto.x, 32 + barra.ASOMA)

    def test_levantarla_mientras_sale_no_la_deja_a_medias(self):
        for cuadros in (4, 14, 24):
            b = self.isla("muesca", trabajando=False)
            self.avanzar()
            self.avisar(b)
            self.avanzar(cuadros)
            self.llevar(b, QPointF(393, 20), QPointF(393, 300), QPointF(393, 700))
            self.avanzar()
            self.assertEqual((b.brote, b.r_brote.x, b.muesca), ("", 0.0, None))

    def test_sin_animaciones_aparece_de_una(self):
        with mock.patch.object(animacion, "_reducir", True):
            b = self.isla("muesca", trabajando=False)
            self.avisar(b)
            self.assertEqual((b.brote, b.r_brote.x, b.r_alto.x), ("", 0.0, 32 + barra.ALTO_AVISO))
            self.callar(b)
            self.assertEqual((b.brote, b.r_brote.x, b.r_alto.x), ("", 0.0, 32))

    def test_no_se_corta_al_esconderse_si_ya_no_hay_chats(self):
        b = self.isla("muesca", trabajando=False)
        self.avanzar()
        self.avisar(b)
        self.avanzar()
        with mock.patch.object(b, "sin_chats", lambda: True), mock.patch.object(b, "hay_pantalla_completa", lambda: False):
            self.assertFalse(b.debe_esconderse())
            self.callar(b)
            self.assertFalse(b.debe_esconderse())  # todavía se está yendo
            self.avanzar()
            self.assertTrue(b.debe_esconderse())


if __name__ == "__main__":
    unittest.main()
