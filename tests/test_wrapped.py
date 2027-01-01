"""Tu semana con Claude: qué cuenta, cuándo avisa, que se dibuje en los tres idiomas y a dónde llevan los clics."""

import os
import sys
import tempfile
import time
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt":  # sin pantalla, Qt no encuentra solo las fuentes de Windows
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from PyQt6.QtCore import QEvent, QPointF, Qt, QUrl, QUrlQuery
    from PyQt6.QtGui import QFontDatabase, QImage, QKeyEvent, QPainter
    from PyQt6.QtWidgets import QApplication
except ImportError:  # sin PyQt6 no hay nada que probar
    QApplication = None

LUNES = date(2026, 12, 21)


def seg(dia, hora=0, minuto=0):
    return (datetime.combine(LUNES, datetime.min.time()) + timedelta(days=dia, hours=hora, minutes=minuto)).timestamp()


def chat(sesion, turnos=(), tokens=(), proy="demo", titulo="", modelo="claude-opus-5-6"):
    import estadisticas
    return {"sesion": sesion, "proy": proy, "titulo": titulo, "turnos": [[seg(*fin), dura] for fin, dura in turnos],
            "tramos": {str(int(seg(*cuando) // estadisticas.TRAMO)): {modelo: [n, 999, 0, 1]} for cuando, n in tokens}}


@unittest.skipIf(QApplication is None, "falta PyQt6")
class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import idiomas
        import wrapped
        cls.w, cls.idiomas = wrapped, idiomas
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.carpeta = Path(tempfile.mkdtemp(prefix="wave-semana-"))
        self.lanzados = []
        for parche in (mock.patch.object(self.w.m, "CONFIG_DIR", self.carpeta), mock.patch.object(self.w.m, "log"),
                       mock.patch.object(self.w, "AVISADA", self.carpeta / "semana-avisada"),
                       mock.patch.object(self.w, "carpeta_imagenes", lambda: self.carpeta / "imagenes"),
                       mock.patch.object(self.w.m, "lanzar_desacoplado", self.lanzados.append)):
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(self.idiomas.usar, "es")
        self.idiomas.usar("es")

    def semana(self, **cambios):
        datos = self.w.resumir([chat("a", [((i, 18), 1800) for i in range(6)], [((1, 18), 2_500_000), ((-3, 9), 1_000_000)],
                                     "tienda-web", "Arreglar el carrito")], LUNES)
        return {**datos, **cambios}


class Datos(Base):
    def test_ultima_semana(self):
        for hoy, lunes in (((28, 0, 0), 21), ((28, 23, 59), 21), ((27, 23, 59), 14), ((30, 12, 0), 21)):
            self.assertEqual(self.w.ultima_semana(datetime(2026, 12, *hoy)), date(2026, 12, lunes))

    def test_bordes_de_la_semana(self):
        d = self.w.resumir([chat("a", [((0, 0, 30), 600), ((-1, 23, 50), 600), ((7, 0, 5), 600)],
                                 [((0, 0), 100), ((6, 23, 30), 10), ((7, 0), 5), ((-7, 0), 40), ((-8, 23), 7)])], LUNES)
        self.assertEqual((d["tokens"], d["anterior"]), (110, 40))  # sin los de la caché
        self.assertEqual(d["pedidos"], 2)  # el del domingo a la noche empezó en la semana
        self.assertAlmostEqual(d["dias"][0], 600, 0)
        self.assertAlmostEqual(d["dias"][6], 300, 0)  # lo que siguió el lunes es de la otra

    def test_reparte_por_hora_y_corta_lo_que_estuvo_esperando(self):
        d = self.w.resumir([chat("a", [((2, 18, 20), 3600)], titulo="corto"),
                            chat("b", [((3, 20), 11 * 3600)], titulo="esperando un permiso", proy="otro")], LUNES)
        self.assertAlmostEqual(d["horas"][17], 2400, 0)
        self.assertAlmostEqual(d["horas"][18], 1200, 0)
        self.assertEqual((d["largo"]["titulo"], d["largo"]["segundos"]), ("corto", 3600))
        self.assertAlmostEqual(d["trabajo"], 3600 + self.w.PEDIDO_MAXIMO, 0)
        self.assertEqual([n for n, _ in d["proyectos"]], ["otro", "demo"])

    def test_semana_vacia_o_con_poco(self):
        vacia = self.w.resumir([], LUNES)
        self.assertFalse(self.w.alcanza(vacia))
        self.assertFalse(self.w.alcanza(None))
        self.assertTrue(self.w.alcanza(self.semana()))
        self.assertEqual(self.semana()["modelos"][0][0], "Opus 5.6")

    def test_textos(self):
        w = self.w
        self.assertEqual(w.comparar(self.semana()), "de tokens: un 150 % más que la semana anterior.")
        for antes, dice in ((0, "de tokens."), (2_500_000, "casi igual"), (5_000_000, "50 % menos"), (250_000, "10 veces")):
            self.assertIn(dice, w.comparar(self.semana(anterior=antes)))
        self.assertEqual(w.comparar(self.semana(tokens=84_000, anterior=0)), "tokens.")  # "84 mil tokens"
        self.assertEqual((w.corto(18_147_532), w.corto(999_600), w.corto(840), w.lapso(43_485), w.lapso(3599), w.lapso(5)),
                         ("18,1 M", "1,0 M", "840", "12 h 05", "1 h 00", "1 min"))
        self.assertEqual((w.fechas(LUNES), w.fechas(date(2026, 9, 28), corta=True)),
                         ("Del 21 al 27 de diciembre", "28 sep – 4 oct"))
        self.idiomas.usar("en")
        self.assertEqual((w.corto(18_147_532), w.fechas(LUNES), w.fechas(date(2026, 9, 28), corta=True)),
                         ("18.1 M", "December 21 to 27", "Sep 28 – Oct 4"))

    def test_textos_en_frances(self):
        w = self.w
        self.idiomas.usar("fr")
        self.assertEqual((w.fechas(date(2026, 6, 1)), w.fechas(date(2026, 5, 26))),
                         ("Du 1er au 7 juin", "Du 26 mai au 1er juin"))
        self.assertEqual(w.fechas(date(2026, 6, 29), corta=True), "29 juin – 5 juil.")  # no "29 – 5 jui"
        self.assertEqual(w.comillas("Hola"), "«\u00a0Hola\u00a0»")
        for tokens, unidad in ((1_000_000, "million"), (1_800_000, "million"), (2_000_000, "millions"), (18_000_000, "millions")):
            with mock.patch.object(w, "numero", return_value=300) as numero:
                foto = QImage(540, 960, QImage.Format.Format_RGB32)
                p = QPainter(foto)
                w.Historias(self.semana(tokens=tokens), {}).tokens(p, w.FIN, 1.0)
                p.end()
            self.assertEqual(numero.call_args.args[3], unidad, tokens)


class Dibujo(Base):
    # Con la mascota prendida, con la isla y con la isla sin ojos.
    VERSIONES = ({"mascota": True}, {"mascota": False}, {"barra": {"ojos": False}})

    def test_la_mascota_solo_si_esta_prendida(self):
        for config, va in (({"mascota": True}, True), ({"mascota": False}, False)):
            with mock.patch.object(self.w.Wave, "pintar") as wave, mock.patch.object(self.w.Isla, "cara") as isla:
                h = self.w.Historias(self.semana(), config)
                foto = QImage(540, 960, QImage.Format.Format_RGB32)
                for i in range(len(h.lista)):
                    p = QPainter(foto)
                    h.pintar(p, i, .3, 1.0)  # la isla todavía cerrada: ahí se le ven los ojos
                    h.pintar(p, i, self.w.FIN, 1.0)
                    p.end()
                h.imagen()
            self.assertEqual((wave.call_count > 0, isla.call_count > 0), (va, not va))

    def test_todas_las_historias_en_todos_los_idiomas(self):
        raras = (self.semana(), self.semana(anterior=0, tokens=84_000), self.semana(proyectos=[], modelos=[], sesiones=1),
                 self.semana(tokens=950_400_000, anterior=1, pico=0,
                             proyectos=[("un-nombre-de-proyecto-larguisimo-que-no-entra", 9000.0)],
                             largo={"segundos": 10_799, "titulo": "palabra " * 60}))
        for idioma in ("es", "en", "pt", "tr", "fr"):
            self.idiomas.usar(idioma)
            for d, config in [(d, config) for d in raras for config in self.VERSIONES]:
                h = self.w.Historias(d, config)
                foto = QImage(540, 960, QImage.Format.Format_RGB32)
                for i in range(len(h.lista)):
                    for e in (0.0, 0.4, self.w.FIN):
                        p = QPainter(foto)
                        h.pintar(p, i, e, 1.0)
                        self.assertTrue(p.isActive())
                        p.end()
                    self.assertTrue(h.en_palabras(i))

    def test_ningun_texto_se_corta(self):
        if "Segoe UI" not in QFontDatabase.families():
            self.skipTest("hay que medir con la letra de Windows")
        cortados, real = [], self.w.QFontMetricsF.elidedText

        def elidir(fm, texto, modo, ancho):
            if fm.horizontalAdvance(texto) > ancho:
                cortados.append((self.idiomas.actual(), texto))
            return real(fm, texto, modo, ancho)
        with mock.patch.object(self.w.QFontMetricsF, "elidedText", elidir):
            for idioma in ("es", "en", "pt", "tr", "fr"):
                self.idiomas.usar(idioma)
                foto = QImage(540, 960, QImage.Format.Format_RGB32)
                for config in self.VERSIONES:
                    h = self.w.Historias(self.semana(tokens=118_400_000, sesiones=147, pedidos=1357), config)
                    for h.con_proyecto in (False, True):
                        for i in range(len(h.lista)):
                            p = QPainter(foto)
                            h.pintar(p, i, self.w.FIN, 1.0)
                            p.end()
        self.assertEqual(cortados, [])

    def test_historias_sin_datos_no_estan(self):
        d = self.semana(proyectos=[], modelos=[], largo={"segundos": 0.0, "titulo": ""})
        self.assertEqual(self.w.Historias(d, {}).lista, ["portada", "horas", "tokens", "pico", "resumen"])

    def test_la_imagen_no_dice_en_que_trabajaste(self):
        dichos = []
        real = self.w.escribir
        with mock.patch.object(self.w, "escribir", lambda p, x, y, a, texto, *r, **k: (dichos.append(texto), real(
                p, x, y, a, texto, *r, **k))[1]):
            h = self.w.Historias(self.semana(), {})
            foto = h.imagen()
            self.assertEqual((foto.width(), foto.height()), (1080, 1350))
            self.assertFalse([x for x in dichos if "tienda-web" in x or "carrito" in x])
            h.con_proyecto = True
            h.imagen()
            self.assertTrue([x for x in dichos if "tienda-web" in x])
            self.assertFalse([x for x in dichos if "carrito" in x])  # el título del chat, nunca


class LaVentana(Base):
    def abrir(self, datos, reducir=True):
        import animacion
        parche = mock.patch.object(animacion, "_reducir", reducir)
        parche.start()
        self.addCleanup(parche.stop)
        ventana = self.w.Ventana(self.w.m.cargar_config(self.carpeta / "config.json"))
        ventana.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        ventana.resize(1920, 1080)
        ventana.show()
        self.addCleanup(lambda: (ventana.timer.stop(), ventana.close(), ventana.deleteLater()))
        ventana.mostrar(datos)
        self.app.processEvents()
        return ventana

    def tecla(self, ventana, tecla, texto=""):
        ventana.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, tecla, Qt.KeyboardModifier.NoModifier, texto))

    def test_teclas_y_clics(self):
        v = self.abrir(self.semana())
        ultima = len(v.h.lista) - 1
        self.tecla(v, Qt.Key.Key_Left)
        self.assertEqual(v.actual, 0)
        self.tecla(v, Qt.Key.Key_Right)
        self.assertEqual(v.actual, 1)
        self.assertEqual(v.destino(QPointF(960, 500)), 2)      # el medio: la que sigue
        self.assertEqual(v.destino(QPointF(730, 500)), 0)      # el borde izquierdo: la anterior
        self.assertEqual(v.destino(QPointF(1500, 500)), 2)     # la de al lado
        self.assertIsNone(v.destino(QPointF(20, 20)))
        for _ in range(20):
            self.tecla(v, Qt.Key.Key_Right)
        self.assertEqual(v.actual, ultima)
        self.assertFalse(v.grab().isNull())
        self.tecla(v, Qt.Key.Key_Escape)
        self.assertFalse(v.isVisible())

    def test_clics_seguidos_siempre_avanzan(self):
        v = self.abrir(self.semana(), reducir=False)
        for espera in (0.0, 0.06, 0.2):
            v.ir_a(0)
            v.pos.fijar(0)
            pasos = []
            for _ in range(4):
                v.ir_a(v.destino(QPointF(960, 540)))
                pasos.append(v.actual)
                hasta = time.monotonic() + espera
                while time.monotonic() < hasta:
                    self.app.processEvents()
            self.assertEqual(pasos, [1, 2, 3, 4], espera)

    def test_la_tecla_apretada_no_toca_nada_al_llegar(self):
        v = self.abrir(self.semana())
        for tecla in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_P):
            v.ir_a(len(v.h.lista) - 2)
            for _ in range(10):
                v.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, tecla, Qt.KeyboardModifier.NoModifier, "", True))
            v.ir_a(len(v.h.lista) - 1)
            v.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, tecla, Qt.KeyboardModifier.NoModifier, "", True))
            self.assertFalse(v.h.con_proyecto or v.h.guardada)
        self.tecla(v, Qt.Key.Key_Space)
        self.assertFalse(v.h.con_proyecto)
        self.tecla(v, Qt.Key.Key_P)
        self.assertTrue(v.h.con_proyecto)

    def test_compartir_en_las_redes(self):
        for idioma, frase in (("es", "Mi semana con Claude"), ("en", "My week with Claude"), ("pt", "Minha semana com o Claude"),
                              ("tr", "Claude ile haftam"), ("fr", "Ma semaine avec Claude")):
            self.idiomas.usar(idioma)
            v = self.abrir(self.semana())
            v.ir_a(len(v.h.lista) - 1)
            for red, app, sitio in (("x", False, "x.com"), ("linkedin", False, "www.linkedin.com"),
                                    ("whatsapp", False, "wa.me"), ("whatsapp", True, "send")):
                copiada = mock.Mock()
                with mock.patch.object(self.w.QGuiApplication, "clipboard", return_value=copiada), \
                        mock.patch.object(self.w.QDesktopServices, "openUrl", return_value=True) as abre, \
                        mock.patch.object(v, "showMinimized") as baja, \
                        mock.patch.object(self.w.ventanas, "abre_enlaces", return_value=app), \
                        mock.patch.object(v, "pegar") as pega:
                    v.tocar(red)
                url = abre.call_args[0][0]
                texto = QUrlQuery(url).queryItemValue("text", QUrl.ComponentFormattingOption.FullyDecoded)
                self.assertEqual((url.scheme(), url.host()), ("whatsapp" if app else "https", sitio))
                self.assertEqual(pega.call_args[0][:2], (red, texto))  # espera justo esa frase para pegar la imagen
                self.assertTrue(texto.startswith(frase) and texto.endswith(self.w.SITIO), texto)
                for dato in ("tienda-web", "carrito", "2,5", "2.5"):  # tus datos van en la imagen, no en el enlace
                    self.assertNotIn(dato, url.toString())
                self.assertEqual(copiada.setImage.call_args[0][0].width(), 1080)
                baja.assert_called_once()

    def test_la_isla_dice_que_hace_cada_boton(self):
        v = self.abrir(self.semana())
        v.ir_a(len(v.h.lista) - 1)
        h = v.h
        self.assertEqual(h.leer_leyenda(), "Compartí tu semana")
        self.assertTrue(all(h.ISLA.contains(r) for n, r in h.BOTONES.items() if n != "proyecto"))
        for red, (nombre, _) in self.w.REDES.items():
            h.encima = red
            self.assertTrue(h.leer_leyenda().startswith(nombre))
        h.encima = ""
        with mock.patch.object(self.w.QGuiApplication, "clipboard", return_value=mock.Mock()):
            v.tocar("copiar")
        self.assertEqual(h.leer_leyenda(), "Imagen copiada")
        v.tocar("proyecto")  # la imagen cambió: lo copiado ya no es esto
        self.assertEqual(h.leer_leyenda(), "Compartí tu semana")
        self.assertFalse(h.copiada)

    def test_los_botones_se_funden_y_terminan(self):
        h = self.w.Historias(self.semana(), {"mascota": False})
        h.fundir(10.0)
        h.encima, h.con_proyecto = "x", True
        self.assertTrue(h.fundir(10.016))
        self.assertTrue(0 < h.valores["x"] < 1 and 0 < h.valores["proyecto"] < 1)
        ahora = 10.016
        while h.fundir(ahora) and ahora < 12:
            ahora += .016
        self.assertLess(ahora, 10.7)
        self.assertEqual((h.valores["x"], h.valores["proyecto"], h.valores["leyenda"]), (1.0, 1.0, 1.0))
        h.encima = ""
        self.assertFalse(h.fundir(ahora + .016, True))  # sin animaciones: de una
        self.assertEqual(h.valores["x"], 0.0)

    def test_pega_solo_en_la_publicacion(self):
        frase = f"Mi semana con Claude, contada por WaveMascot: {self.w.SITIO}"
        es = self.w.ventanas.es_la_publicacion
        self.assertTrue(es(frase, frase))
        self.assertTrue(es(f"\n{frase.replace(' ', chr(160))}\n ", frase))  # con espacios duros, como los editores web
        for otro in ("", "Hola", self.w.SITIO, f"x.com/intent/post?text={frase}"):
            self.assertFalse(es(otro, frase), otro)

    def test_guardar_la_imagen(self):
        v = self.abrir(self.semana())
        v.ir_a(len(v.h.lista) - 1)
        r = v.lugar(v.actual)
        for nombre, caja in v.h.BOTONES.items():
            punto = QPointF(r.x() + caja.center().x() * r.width() / 540, r.y() + caja.center().y() * r.height() / 960)
            self.assertEqual(v.boton_en(punto), nombre)
        self.tecla(v, Qt.Key.Key_Return)
        self.assertTrue(v.h.guardada)
        self.assertEqual([x.name for x in (self.carpeta / "imagenes").iterdir()], ["semana-2026-12-21.png"])
        v.tocar("proyecto")
        self.assertFalse(v.h.guardada)  # la imagen cambió: hay que guardarla de nuevo
        with mock.patch.object(self.w, "carpeta_imagenes", lambda: Path(__file__) / "no"):
            v.tocar("guardar")
        self.assertFalse(v.h.guardada)

    def test_sin_semana(self):
        for datos in (None, self.w.resumir([], LUNES)):
            v = self.abrir(datos)
            self.assertTrue(v.vacia)
            self.tecla(v, Qt.Key.Key_Right)
            self.assertFalse(v.grab().isNull())


class ElLunes(Base):
    def test_cuando_toca(self):
        toca = self.w.toca_avisar
        self.assertIsNone(toca(datetime(2026, 12, 28, 8, 59)))
        self.assertEqual(toca(datetime(2026, 12, 28, 9, 0)), LUNES)
        self.assertEqual(toca(datetime(2026, 12, 30, 3, 0)), LUNES)  # el lunes no prendiste la compu
        self.w.anotar_avisada(LUNES)
        self.assertIsNone(toca(datetime(2026, 12, 28, 9, 0)))
        self.assertIsNone(toca(datetime(2027, 1, 3, 23, 0)))
        self.assertEqual(toca(datetime(2027, 1, 4, 9, 0)), LUNES + timedelta(days=7))

    def bandeja(self, datos, puede=True):
        """Lo que hace el ícono de la bandeja un lunes, sin crear el ícono."""
        import bandeja
        config = self.w.m.cargar_config(self.carpeta / "config.json")
        config["avisos_en"] = "isla"
        icono = mock.Mock(contando_semana=False, icono_normal=None, semana_vista=None)
        icono.se_puede_avisar_semana.return_value = puede
        with mock.patch.object(bandeja.m, "cargar_config", lambda: config), \
                mock.patch.object(bandeja.pedidos, "isla_viva", lambda _: icono.barra is not None):
            yield bandeja.Bandeja, icono, config
            bandeja.Bandeja.al_contar_semana(icono, LUNES, datos)

    def test_avisa_en_la_isla_una_vez(self):
        for _, icono, _ in self.bandeja(self.semana()):
            pass
        aviso = icono.barra.encolar_aviso.call_args[0][0]
        self.assertEqual((aviso["estado"], aviso["abrir"]), ("semana", "wrapped"))
        icono.showMessage.assert_not_called()
        self.assertIsNone(self.w.toca_avisar(datetime(2026, 12, 28, 10, 0)))

    def test_sin_isla_avisa_el_sistema(self):
        for _, icono, _ in self.bandeja(self.semana()):
            icono.barra = None
        icono.showMessage.assert_called_once()
        self.assertTrue(icono.mensaje_de_semana)

    def test_con_poco_uso_no_avisa(self):
        for _, icono, _ in self.bandeja(self.w.resumir([], LUNES)):
            pass
        icono.barra.encolar_aviso.assert_not_called()
        icono.showMessage.assert_not_called()

    def test_no_avisa_si_mientras_leia_pediste_silencio(self):
        for _, icono, _ in self.bandeja(self.semana(), puede=False):
            pass
        icono.barra.encolar_aviso.assert_not_called()
        self.assertEqual(self.w.toca_avisar(datetime(2026, 12, 28, 10, 0)), LUNES)  # queda para después

    def test_si_falla_descansa_y_si_no_puede_anotar_no_repite(self):
        for _, icono, _ in self.bandeja(None):
            pass
        self.assertFalse(icono.contando_semana)
        self.assertGreater(icono.semana_desde, time.monotonic() + 3600)
        (self.carpeta / "semana-avisada").mkdir()  # no se puede escribir
        for _, icono, _ in self.bandeja(self.semana()):
            pass
        icono.barra.encolar_aviso.assert_called_once()
        self.assertEqual(icono.semana_vista, LUNES)

    def test_si_la_isla_lo_suelta_sin_verse_vuelve(self):
        import barra
        aviso = {"abrir": "wrapped", "_segundos": 12.0}
        for visible, cola, queda, vuelve in ((aviso, [], 11.5, True), (aviso, [], 5, False), (None, [aviso], 0, True),
                                             ({"abrir": ""}, [], 5, False)):
            self.w.anotar_avisada(LUNES)
            isla = mock.Mock(aviso=visible, avisos_cola=cola, latido_avisos=0.0, aviso_hasta=time.monotonic() + queda)
            barra.Barra.soltar_avisos(isla)
            self.assertEqual(bool(self.w.toca_avisar(datetime(2026, 12, 28, 10, 0))), vuelve, (visible, cola, queda))

    def test_revisar_respeta_los_ajustes(self):
        import bandeja
        for apagado, silencio, ausente, arranca in ((False, 0, 5, True), (True, 0, 5, False), (False, time.time() + 3600, 5, False),
                                                    (False, 0, 900, False)):
            config = self.w.m.cargar_config(self.carpeta / "config.json")
            config["uso"]["avisar_semana"], config["silenciado_hasta"] = not apagado, silencio
            icono = mock.Mock(contando_semana=False, semana_vista=None, semana_desde=0.0)
            icono.se_puede_avisar_semana = bandeja.Bandeja.se_puede_avisar_semana
            with mock.patch.object(bandeja.m, "cargar_config", lambda c=config: c), \
                    mock.patch.object(self.w, "toca_avisar", lambda: LUNES), \
                    mock.patch.object(bandeja.ventanas, "segundos_inactivo", lambda a=ausente: a), \
                    mock.patch.object(bandeja.ventanas, "pantalla_completa", lambda: False), \
                    mock.patch.object(bandeja.threading, "Thread") as hilo:
                bandeja.Bandeja.revisar_semana(icono)
                self.assertEqual(hilo.called, arranca, (apagado, silencio, ausente))

    def test_la_isla_lo_muestra_y_el_clic_lo_abre(self):
        import aviso_isla
        import barra
        isla = mock.Mock(aviso=None, aviso_visto=None, pedido=None, hecho=None, avisos_cola=[], avisos_contados=0, desplegada_hasta=0.0)
        isla.abierta = False
        barra.Barra.encolar_aviso(isla, {"estado": "semana", "titulo": "Tu semana con Claude", "abrir": "wrapped"})
        aviso = isla.avisos_cola[-1]
        self.assertEqual(aviso["abrir"], "wrapped")
        self.assertTrue(barra.ventanas.se_puede_ir(aviso))
        self.assertEqual(aviso_isla.textos_aviso(aviso)[0], "Tu semana con Claude")
        isla.aviso = {**aviso, "_clave": "k"}
        with mock.patch.object(barra.ventanas, "ir_al_chat") as chat_:
            barra.Barra.clic(isla, ("aviso", "k"), QPointF())
        chat_.assert_not_called()
        self.assertEqual([Path(x[0]).name for x in self.lanzados], ["wrapped.py"])


if __name__ == "__main__":
    unittest.main()
