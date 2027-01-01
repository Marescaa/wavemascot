"""La ventana de ajustes, armada fuera de pantalla: quién avisa, la mascota, los permisos y Proyectos."""

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from PyQt6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
    from PyQt6.QtGui import QFontMetrics, QFontMetricsF, QKeyEvent, QWheelEvent
    from PyQt6.QtWidgets import QApplication
except ImportError:  # sin PyQt6 no hay nada que probar
    QApplication = None


@unittest.skipIf(QApplication is None, "falta PyQt6")
class Ventana(unittest.TestCase):
    # No se destruyen: con varias ventanas borradas en el mismo proceso, el recolector de Python 3.14 a veces cortaba
    # todo con un acceso inválido adentro de PyQt. La app abre una sola y termina con ella.
    abiertas = []

    @classmethod
    def setUpClass(cls):
        import ajustes
        import animacion
        cls.ajustes, cls.m, cls.animacion = ajustes, ajustes.m, animacion
        cls.app = QApplication.instance() or QApplication([])
        # El estilo, una sola vez: si no, cada ventana nueva recalcula el de todas las de antes.
        ajustes.aplicar_tema("oscuro", "clasico")
        parche = mock.patch.object(ajustes, "aplicar_tema")
        parche.start()
        cls.addClassCleanup(parche.stop)

    def setUp(self):
        """Nada de lo tuyo: otra config, sin red, sin leer transcripts ni repos y sin abrir ningún programa."""
        carpeta = Path(tempfile.mkdtemp(prefix="wave-ajustes-"))
        self.ruta = carpeta / "config.json"
        defectos = self.m.cargar_config.__defaults__, self.m.guardar_config.__defaults__
        self.m.cargar_config.__defaults__ = self.m.guardar_config.__defaults__ = (self.ruta,)
        self.addCleanup(lambda: (setattr(self.m.cargar_config, "__defaults__", defectos[0]),
                                 setattr(self.m.guardar_config, "__defaults__", defectos[1])))
        self.pedidos = []  # las lecturas de repos que de verdad arrancaron: (github, forzar)
        for parche in (mock.patch.object(self.m, "CONFIG_DIR", carpeta), mock.patch.object(self.m, "CONFIG", self.ruta),
                       mock.patch.object(self.m, "log"), mock.patch.object(self.m, "lanzar_desacoplado"),
                       mock.patch.object(self.ajustes.Ajustes, "buscar_version"),
                       mock.patch.object(self.ajustes.Ajustes, "programar_uso"),
                       mock.patch.object(self.ajustes.proyectos.Revisor, "correr",
                                         lambda revisor, *pedido: self.pedidos.append(pedido)),
                       mock.patch.object(self.ajustes.bandeja, "inicio_automatico", return_value=False),
                       mock.patch.object(self.animacion, "_reducir", True)):
            parche.start()
            self.addCleanup(parche.stop)

    def abrir(self, **config):
        self.ruta.write_text(json.dumps(config), encoding="utf-8")
        ventana = self.ajustes.Ajustes()
        ventana.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        ventana.resize(1080, 760)
        ventana.show()
        self.app.processEvents()

        def cerrar():
            for timer in (ventana.timer_guardar, ventana.timer_modo, ventana.timer_proyectos):
                timer.stop()
            ventana.close()
            self.abiertas.append(ventana)
            self.app.processEvents()
        self.addCleanup(cerrar)
        return ventana

    def guardado(self):
        datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        return datos["mascota"], datos["avisos_en"], datos["barra"]["activa"]

    def tocar(self, ventana, clave):
        ventana.seg_avisos_en.tocar(ventana.seg_avisos_en.claves.index(clave))

    def ir_a(self, ventana, clave):
        ventana.ir_a(list(self.ajustes.PAGINAS).index(clave), animar=False)
        self.app.processEvents()

    def test_general_entra_a_lo_ancho_en_todos_los_idiomas(self):
        """La lista de idiomas crece: si ensancha la página, se cortan los controles de la derecha."""
        import idiomas
        self.addCleanup(idiomas.usar, idiomas.actual())
        for idioma in idiomas.IDIOMAS:
            with self.subTest(idioma=idioma):
                idiomas.usar(idioma)
                ventana = self.abrir(idioma=idioma)
                self.ir_a(ventana, "general")
                area = ventana.paginas.lista[list(self.ajustes.PAGINAS).index("general")]
                self.assertLessEqual(area.widget().minimumSizeHint().width(), area.viewport().width())
                rejilla = ventana.rejilla_idioma
                fm, angosto = QFontMetrics(rejilla.letra), rejilla.minimumSizeHint().width()
                for ancho in range(angosto, 1400, 40):  # con cualquier ancho, ningún nombre se corta ni se pisa
                    rejilla.resize(ancho, rejilla.heightForWidth(ancho))
                    rects = rejilla.rects()
                    for i, (r, texto) in enumerate(zip(rects, rejilla.textos)):
                        self.assertGreaterEqual(r.width(), rejilla.TEXTO + fm.horizontalAdvance(texto), ancho)
                        self.assertTrue(QRectF(rejilla.rect()).contains(r), ancho)
                        self.assertFalse(any(r.intersects(otro) for otro in rects[i + 1:]), ancho)

    def test_cada_idioma_tiene_su_bandera(self):
        """Uno nuevo sin dibujar saldría con la de Brasil."""
        import idiomas
        fotos = [self.ajustes.bandera(idioma, 1.0).toImage() for idioma in idiomas.IDIOMAS]
        for i, foto in enumerate(fotos):
            self.assertNotIn(foto, fotos[i + 1:], list(idiomas.IDIOMAS)[i])

    def test_elegir_idioma_cierra_la_lista_y_despues_cambia(self):
        ventana = self.abrir(idioma="es")
        self.ir_a(ventana, "general")
        avisos = []
        ventana.idioma_cambiado.connect(avisos.append)
        rejilla, plegable = ventana.rejilla_idioma, ventana.plegable_idioma
        self.assertFalse(plegable.abierto)
        ventana.renglon_idioma.click()
        self.assertTrue(plegable.abierto)
        rejilla.tocar(rejilla.claves.index("tr"))
        rejilla.tocar(rejilla.claves.index("fr"))  # cambió de opinión enseguida: vale el último
        self.assertEqual((ventana.renglon_idioma.resumen, avisos), ("Français", []))
        self.assertLess(ventana.timer_cerrar_idioma.interval(), ventana.timer_idioma.interval())
        for timer in (ventana.timer_cerrar_idioma, ventana.timer_idioma):
            self.assertTrue(timer.isActive())
            timer.stop()
            timer.timeout.emit()
        self.assertEqual((plegable.abierto, avisos), (False, ["fr"]))
        self.assertEqual(json.loads(self.ruta.read_text(encoding="utf-8"))["idioma"], "fr")

    def test_cambiar_el_ancho_con_los_idiomas_abiertos(self):
        """Cambian las columnas y el alto: el Tema sigue pegado abajo, adentro de la tarjeta."""
        ventana = self.abrir(idioma="es")
        self.ir_a(ventana, "general")
        plegable, tema = ventana.plegable_idioma, ventana.seg_tema.parentWidget()
        plegable.abrir(True, animar=False)
        vistas = set()
        for ancho in (1080, 800, 1080, 1700, 800):
            ventana.resize(ancho, 760)
            for _ in range(5):
                self.app.processEvents()
            vistas.add(ventana.rejilla_idioma.columnas(ventana.rejilla_idioma.width()))
            self.assertEqual(plegable.height(), ventana.rejilla_idioma.heightForWidth(plegable.width()), ancho)
            self.assertEqual(tema.y(), plegable.geometry().bottom() + 1, ancho)
            self.assertLessEqual(tema.geometry().bottom(), tema.parentWidget().height(), ancho)
        self.assertGreater(len(vistas), 1)  # si no, la prueba no mira nada

    def test_los_idiomas_con_el_teclado(self):
        ventana = self.abrir(idioma="en")
        rejilla, elegidos = ventana.rejilla_idioma, []
        rejilla.elegido.disconnect()
        rejilla.elegido.connect(elegidos.append)

        def tecla(cual):
            QApplication.sendEvent(rejilla, QKeyEvent(QEvent.Type.KeyPress, cual, Qt.KeyboardModifier.NoModifier))
        tecla(Qt.Key.Key_Left)  # ya es el primero: se queda
        tecla(Qt.Key.Key_Right)
        self.assertEqual((rejilla.actual, elegidos), ("en", []))  # moverse no elige
        tecla(Qt.Key.Key_Return)
        self.assertEqual((rejilla.actual, elegidos), ("es", ["es"]))

    def test_el_texto_de_la_barra_lateral_se_acomoda_al_ancho(self):
        texto = self.ajustes.TextoSuave(11.5, renglones=2)
        texto.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        texto.show()
        self.addCleanup(texto.hide)
        un_renglon = texto.height()
        largo = "Un mensaje bastante largo, que en la barra lateral no entra"
        ancho = texto.fontMetrics().horizontalAdvance(largo) * 3
        texto.resize(ancho, texto.height())
        texto.setText(largo)
        self.assertEqual((texto.height(), texto.toolTip()), (un_renglon, ""))
        texto.resize(60, texto.height())
        self.assertGreater(texto.height(), un_renglon)
        self.assertEqual(texto.toolTip(), largo)
        texto.resize(ancho, texto.height())
        self.assertEqual((texto.height(), texto.toolTip()), (un_renglon, ""))
        texto.setToolTip("a mano")
        texto.resize(60, texto.height())
        self.assertEqual(texto.toolTip(), "a mano")

    def test_la_hora_en_los_graficos_de_uso(self):
        """"16 h" en turco serían dieciséis horas: ahí va "16:00". Por día, solo la fecha."""
        import idiomas
        import paneles
        self.addCleanup(idiomas.usar, idiomas.actual())
        for idioma, por_hora in (("en", r"\d\d/\d\d \d\d h"), ("tr", r"\d\d/\d\d \d\d:00")):
            idiomas.usar(idioma)
            for paso, forma in ((1800, r"\d\d:\d\d"), (21600, por_hora), (86400, r"\d\d/\d\d")):
                self.assertRegex(paneles.Uso.ayudas(1, paso, [1])[0][0], f"^{forma}$")

    def test_los_mensajes_de_la_barra_lateral_se_leen_enteros(self):
        import idiomas
        self.addCleanup(idiomas.usar, idiomas.actual())
        for idioma in idiomas.IDIOMAS:
            idiomas.usar(idioma)
            ventana = self.abrir(idioma=idioma)
            mensaje = ventana.estado_guardado
            ventana.guardar()
            un_renglon = mensaje.height()
            self.assertLess(mensaje.sizeHint().width(), mensaje.width(), idioma)
            self.assertIn("config.json", mensaje.toolTip())
            mensaje.setText(idiomas.t("Prendé la Dynamic Island o la mascota para ver el aviso"))
            self.assertGreater(mensaje.height(), un_renglon)  # no entra en uno: dos
            ventana.guardar()
            self.assertEqual(mensaje.height(), un_renglon)

    def test_las_listas_del_vestuario_miden_lo_mismo(self):
        import idiomas
        self.addCleanup(idiomas.usar, idiomas.actual())
        for idioma in idiomas.IDIOMAS:
            idiomas.usar(idioma)
            ventana = self.abrir(idioma=idioma, mascota=True)
            self.ir_a(ventana, "mascota")
            anchos = {max(x.minimumWidth(), x.sizeHint().width()) for x in ventana.vestuario.values()}
            self.assertEqual(len(anchos), 1, idioma)

    def test_el_cartel_de_version_no_se_corta_si_cambia_abierto(self):
        ventana = self.abrir()
        ventana.franja.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        info = {"version": "9.0.0", "novedades": ["Una cosa", "Otra bastante más larga, que ocupa dos renglones enteros"]}
        ventana.mostrar_franja(info)
        ventana.abrir_franja()
        self.addCleanup(ventana.franja.hide)
        alto = ventana.franja.height()
        ventana.mostrar_franja(info)  # terminó otra búsqueda con el cartel a la vista
        self.assertEqual(ventana.franja.height(), alto)

    def test_no_molestar_se_achica_si_no_entra(self):
        boton, texto = self.ajustes.BotonNoMolestar(), "Ne pas déranger"
        ancho = QFontMetrics(boton.letra_para(texto, 1000)).horizontalAdvance(texto)
        self.assertEqual(boton.letra_para(texto, ancho).pixelSize(), 14)
        self.assertLess(boton.letra_para(texto, ancho - 1).pixelSize(), 14)
        self.assertEqual(boton.letra_para(texto, 1).pixelSize(), 11)  # más chica no: se corta

    def test_solo_la_isla_apaga_la_mascota(self):
        ventana = self.abrir(mascota=True, avisos_en="ambas")
        self.assertTrue(ventana.mascota.isChecked())
        self.tocar(ventana, "isla")
        self.assertFalse(ventana.mascota.isChecked())
        self.assertEqual(self.guardado(), (False, "isla", True))
        self.tocar(ventana, "mascota")
        self.assertTrue(ventana.mascota.isChecked())
        self.assertEqual(self.guardado(), (True, "mascota", True))

    def test_al_abrir_con_solo_la_isla_ya_esta_apagada(self):
        for config in ({"avisos_en": "isla"}, {"avisos_en": "isla", "mascota": True}, {"avisos_en": "isla", "mascota": False}):
            ventana = self.abrir(**config)
            self.assertFalse(ventana.mascota.isChecked(), config)
            self.assertEqual(ventana.seg_avisos_en.actual, "isla")

    def test_apagar_la_mascota_deja_quien_avisa_a_la_vista(self):
        ventana = self.abrir(mascota=True, avisos_en="mascota")
        ventana.mascota.setChecked(False)
        self.assertEqual(ventana.seg_avisos_en.actual, "isla")
        self.assertTrue(ventana.seg_avisos_en.isVisible())
        ventana.mascota.setChecked(True)
        self.assertEqual(ventana.seg_avisos_en.actual, "ambas")

    def test_sin_isla_avisa_la_mascota_y_elegirla_la_prende(self):
        ventana = self.abrir(mascota=True, avisos_en="ambas", barra={"activa": False})
        self.assertEqual(ventana.seg_avisos_en.actual, "mascota")
        self.tocar(ventana, "isla")
        self.assertTrue(ventana.isla["activa"].isChecked())
        self.assertEqual(self.guardado(), (False, "isla", True))

    def test_la_vista_previa_muestra_quien_avisa(self):
        ventana = self.abrir(mascota=True, avisos_en="ambas")
        self.assertEqual(ventana.vista.donde, "ambas")
        ventana.isla["activa"].setChecked(False)
        self.assertEqual((ventana.seg_avisos_en.actual, ventana.vista.donde), ("mascota", "mascota"))

    def test_la_isla_muestra_la_pastilla_en_una_franja_fija(self):
        ventana = self.abrir()
        self.assertIsNone(ventana.pastilla.isla)  # no se arma hasta que se la mira
        self.ir_a(ventana, "isla")
        area = ventana.paginas.lista[ventana.paginas.actual]
        self.assertTrue(ventana.pastilla.isVisible())
        self.assertEqual(ventana.columna_vista.width(), 0)  # las opciones usan todo el ancho
        self.assertLessEqual(ventana.pastilla.geometry().bottom(), area.viewport().y())  # no tapa nada
        antes = ventana.pastilla.pos()
        area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
        self.assertEqual(ventana.pastilla.pos(), antes)  # se sigue viendo al bajar
        for seccion in ("avisos", "mascota", "general"):
            self.ir_a(ventana, seccion)
            self.assertFalse(ventana.pastilla.isVisible(), seccion)
            self.assertGreater(ventana.columna_vista.width(), 0, seccion)

    def test_la_ruedita_sobre_la_pastilla_desplaza_la_pagina(self):
        ventana = self.abrir()
        ventana.resize(ventana.width(), ventana.minimumSizeHint().height())  # de alto normal entra toda, sin bajar
        self.ir_a(ventana, "isla")
        barra = ventana.paginas.lista[ventana.paginas.actual].verticalScrollBar()
        centro = QPointF(ventana.pastilla.rect().center())
        rueda = QWheelEvent(centro, ventana.pastilla.mapToGlobal(centro), QPoint(), QPoint(0, -120),
                            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                            Qt.ScrollPhase.NoScrollPhase, False)
        QApplication.sendEvent(ventana.pastilla, rueda)
        self.assertGreater(barra.value(), 0)

    def test_la_pastilla_de_muestra_sigue_lo_elegido(self):
        ventana = self.abrir(idioma="es")
        self.ir_a(ventana, "isla")

        def textos():
            return ventana.pastilla.preparar().texto_chica()

        for muestra, texto in (("falta", "~1:20"), ("lleva", "Pensando 2:40"), ("tareas", "2/5 tareas"),
                               ("herramienta", "Edit"), ("tokens", "48,2 k tokens")):
            ventana.isla["muestra"].elegido.emit(muestra)
            principal, resto = textos()
            if muestra == "tokens":  # con una letra más ancha (sin las de Windows) la isla lo recorta
                principal, texto = principal[:6], texto[:6]
            self.assertEqual((principal, resto), (texto, "3 sesiones"), muestra)
        ventana.isla["sesiones"].setChecked(False)
        self.assertEqual(textos()[1], "")
        ventana.isla["muestra"].tocar(ventana.isla["muestra"].claves.index("nada"))
        self.assertEqual((ventana.config["barra"]["tiempo"], ventana.config["barra"]["muestra"]), (False, "tokens"))
        self.assertEqual(textos(), ("", ""))  # con "Nada", nada de texto principal: solo los ojos
        foto = ventana.pastilla.grab().toImage()
        ancho = ventana.pastilla.preparar().r_ancho.x
        ventana.isla["ojos"].setChecked(False)
        self.assertLess(ventana.pastilla.preparar().r_ancho.x, ancho)
        self.assertNotEqual(ventana.pastilla.grab().toImage(), foto)
        ventana.isla["desenfoque"].setChecked(False)
        self.assertEqual(ventana.pastilla.preparar().colores()["fondo"].alpha(), 240)
        with mock.patch.object(self.ajustes.ventanas, "ES_WINDOWS", True):
            ventana.isla["desenfoque"].setChecked(True)
            ventana.isla["opacidad"].setValue(50)
            self.assertEqual(ventana.pastilla.preparar().colores()["fondo"].alpha(), 128)

    def test_la_isla_lisa_y_su_color(self):
        ventana = self.abrir(idioma="es", barra={"estilo": "liso", "color_oscuro": "bosque"})
        self.ir_a(ventana, "isla")

        def fondo():
            return ventana.pastilla.preparar().colores()["fondo"].getRgb()

        self.assertEqual(ventana.color_liso.actual, "bosque")
        self.assertTrue(ventana.color_liso.isVisible())
        self.assertFalse(ventana.isla["desenfoque"].isVisible())  # las del vidrio no hacen nada: no están
        self.assertEqual(fondo(), (*self.m.COLORES_LISOS["oscuro"]["bosque"][1], 255))
        ventana.color_liso.tocar(1)
        self.assertEqual((ventana.config["barra"]["color_oscuro"], fondo()),
                         ("grafito", (*self.m.COLORES_LISOS["oscuro"]["grafito"][1], 255)))
        ventana.cambiar_tema("claro")  # cada tema tiene los suyos y recuerda el que se eligió
        self.addCleanup(self.ajustes.aplicar_tema, "oscuro")
        ventana.color_liso.sincronizar()
        self.assertEqual(ventana.color_liso.claves, list(self.m.COLORES_LISOS["claro"]))
        ventana.color_liso.tocar(3)
        self.assertEqual((ventana.config["barra"]["color_claro"], ventana.config["barra"]["color_oscuro"]),
                         ("menta", "grafito"))
        ventana.isla["estilo"].tocar(0)
        self.assertFalse(ventana.pastilla.preparar().colores()["liso"])

    def test_los_colores_lisos_dejan_leer_el_texto(self):
        """Contraste de 4,5 a 1 (WCAG AA) del texto apagado, el más difícil, en los diez colores."""
        import aviso_isla

        def luz(rgb):
            return sum(peso * (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
                       for peso, v in zip((0.2126, 0.7152, 0.0722), (x / 255 for x in rgb)))

        for tema, colores in self.m.COLORES_LISOS.items():
            self.assertEqual(len(colores), 5)
            for clave in colores:
                config = self.m.cargar_config(Path("no-existe.json"))
                config["tema"] = tema
                config["barra"].update({"estilo": "liso", f"color_{tema}": clave})
                col = aviso_isla.colores_isla(config)
                fondo, tenue = col["fondo"].getRgb()[:3], col["tenue"]
                visto = [f + (c - f) * tenue.alphaF() for f, c in zip(fondo, tenue.getRgb())]
                a, b = sorted((luz(fondo), luz(visto)))
                self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5, clave)

    def test_los_minutos_y_nunca_van_en_una_sola_barra(self):
        ventana = self.abrir(idioma="es", barra={"minutos_sin_chats": 120})  # antes llegaba a 120
        barra, isla = ventana.isla["minutos_sin_chats"], ventana.config["barra"]
        self.assertEqual((barra.value(), isla["minutos_sin_chats"]), (60, 60))
        for minutos in (1, 7, 60):
            barra.setValue(minutos)
            self.assertEqual((isla["esconder_sin_chats"], isla["minutos_sin_chats"], ventana.valor_sin_chats.text()),
                             (True, minutos, f"{minutos} min"))
        barra.setValue(barra.maximum())
        self.assertEqual((isla["esconder_sin_chats"], isla["minutos_sin_chats"], ventana.valor_sin_chats.text()),
                         (False, 60, "Nunca"))
        ventana = self.abrir(idioma="es", barra={"esconder_sin_chats": False, "minutos_sin_chats": 12})
        self.assertEqual((ventana.isla["minutos_sin_chats"].value(), ventana.valor_sin_chats.text()), (61, "Nunca"))
        self.assertEqual(ventana.config["barra"]["minutos_sin_chats"], 12)  # abrir los ajustes no lo cambia

    def test_las_pestanas_de_la_isla(self):
        ventana = self.abrir()
        ventana.resize(1080, 760)
        self.ir_a(ventana, "isla")
        for parte, clave in (("muestra", "filas"), ("comportamiento", "abrir"), ("aspecto", "ojos")):
            ventana.pestanas_isla.tocar(ventana.pestanas_isla.claves.index(parte))
            for otra in ("filas", "abrir", "ojos"):
                self.assertEqual(ventana.isla[otra].isVisible(), otra == clave, (parte, otra))

    def test_la_pastilla_de_muestra_se_anima(self):
        ventana = self.abrir()
        self.ir_a(ventana, "isla")
        pastilla = ventana.pastilla
        ancho = pastilla.ancho.x
        with mock.patch.object(self.animacion, "_reducir", False):
            ventana.isla["sesiones"].setChecked(False)
            self.assertEqual((pastilla.cambio.x, pastilla.ancho.x), (0.0, ancho))  # arranca desde lo de antes
            for resorte in (pastilla.cambio, pastilla.ancho, pastilla.tapa):
                for _ in range(200):
                    if resorte.moviendose:
                        resorte.avanzar(0.05)
                self.assertFalse(resorte.moviendose)  # y después se queda quieta: no gasta nada
        self.assertLess(pastilla.ancho.x, ancho)
        # A mitad del fundido, lo que no cambia (los ojos) no se apaga.
        ojos = pastilla.ahora[0]
        entera, mezcla = ojos.toImage(), pastilla.sumar((ojos, 0.5, 0.0), (ojos, 0.5, 0.0)).toImage()
        for x in range(12, 44, 4):
            self.assertAlmostEqual(mezcla.pixelColor(x, 15).alpha(), entera.pixelColor(x, 15).alpha(), delta=2)

    def test_la_pastilla_de_muestra_no_es_otra_isla_andando(self):
        ventana = self.abrir()
        self.ir_a(ventana, "isla")
        ventana.pastilla.grab()
        isla = ventana.pastilla.isla
        self.assertFalse(isla.isVisible() or isla.lector.is_alive())
        for nombre in ("timer_cuadro", "timer_tic", "timer_pantalla", "timer_pedidos", "timer_avisos"):
            self.assertFalse(getattr(isla, nombre).isActive(), nombre)
        self.assertFalse(isla.r_ancho.moviendose or isla.r_alto.moviendose or isla.r_tapar.moviendose)

    def test_un_guardado_pendiente_no_pisa_lo_del_icono(self):
        ventana = self.abrir(mascota=True, avisos_en="ambas")
        ventana.duracion.setValue(9)  # queda por guardarse
        disco = self.m.cargar_config()
        self.m.prender_mascota(disco, False)
        self.m.guardar_config(disco)
        ventana.guardar()
        self.assertEqual(self.guardado(), (False, "isla", True))
        self.assertEqual(self.m.cargar_config()["duracion"], 9)
        self.assertFalse(ventana.mascota.isChecked())
        self.assertEqual(ventana.seg_avisos_en.actual, "isla")

    def test_con_todo_apagado_tocar_la_isla_la_prende(self):
        ventana = self.abrir(mascota=False, barra={"activa": False})
        self.assertTrue(ventana.sin_avisos.isVisible())
        self.tocar(ventana, "isla")
        self.assertFalse(ventana.sin_avisos.isVisible())
        self.assertEqual(self.guardado(), (False, "isla", True))

    def test_lo_que_cambia_el_icono_se_refleja(self):
        ventana = self.abrir(mascota=True, avisos_en="ambas")
        disco = self.m.cargar_config()
        self.m.prender_mascota(disco, False)
        self.m.guardar_config(disco)
        ventana.sincronizar()
        self.assertFalse(ventana.mascota.isChecked())
        self.assertEqual(ventana.seg_avisos_en.actual, "isla")

    def test_cada_permiso_en_su_seccion(self):
        self.assertNotIn("permisos", self.ajustes.PAGINAS)
        ventana = self.abrir(mascota=False)
        self.ir_a(ventana, "isla")
        ventana.pestanas_isla.tocar(ventana.pestanas_isla.claves.index("comportamiento"))
        self.assertTrue(ventana.isla["permisos"].isVisible())
        self.ir_a(ventana, "mascota")
        self.assertTrue(ventana.fila_permisos.isVisible())  # apagada la mascota no desaparece: queda gris
        self.assertFalse(ventana.fila_permisos.isEnabled())
        self.assertFalse(ventana.permisos.isChecked())
        ventana.mascota.setChecked(True)
        self.assertTrue(ventana.fila_permisos.isEnabled())
        self.assertTrue(ventana.permisos.isChecked())  # vuelve a lo que habías elegido

    def test_el_interruptor_de_los_limites_de_antigravity(self):
        import agentes
        with mock.patch.object(agentes, "carpeta_agy", return_value=self.ruta.parent):  # como si agy estuviera
            ventana = self.abrir()
            self.ir_a(ventana, "general")
            self.assertTrue(ventana.fila_limites_agy.isVisible())
            self.assertFalse(ventana.limites_agy.isChecked())  # usa internet: viene apagado
            ventana.limites_agy.setChecked(True)
            ventana.guardar()
            self.assertTrue(self.m.cargar_config()["antigravity"]["limites"])
            prendida = self.abrir(antigravity={"limites": True})
            self.assertTrue(prendida.limites_agy.isChecked())
            self.assertFalse(prendida.timer_guardar.isActive())  # abrir los ajustes no cuenta como un cambio
        with mock.patch.object(agentes, "carpeta_agy", return_value=self.ruta.parent / "no-existe"):
            ventana = self.abrir()
            self.ir_a(ventana, "general")
            self.assertFalse(ventana.fila_limites_agy.isVisible())

    def test_proyectos_apagado_no_lee_ni_va_a_la_red(self):
        ventana = self.abrir(proyectos={"activo": False})
        self.ir_a(ventana, "proyectos")
        ventana.revisar_proyectos()
        ventana.proyectos.revisar.emit()  # la flechita de "preguntar a GitHub ahora"
        self.assertEqual(self.pedidos, [])
        self.assertFalse(ventana.timer_proyectos.isActive())
        self.assertFalse(ventana.proyectos.isVisible())
        ventana.seguir_proyectos.setChecked(True)
        self.assertTrue(ventana.proyectos.isVisible())
        self.assertTrue(ventana.timer_proyectos.isActive())
        self.assertEqual(self.pedidos, [(False, False)])
        ventana.seguir_proyectos.setChecked(False)
        self.assertFalse(ventana.timer_proyectos.isActive())
        ventana.guardar()
        self.assertFalse(self.m.cargar_config()["proyectos"]["activo"])

    def test_apagarlo_corta_lo_que_estaba_leyendo(self):
        revisor = self.ajustes.proyectos.Revisor()
        avisos = []
        revisor.listo.connect(avisos.append)
        revisor.pedir()
        revisor.pedir(forzar=True)  # espera su turno
        revisor.prender(False)
        self.assertTrue(revisor.proyectos.cancelado())
        self.assertIsNone(revisor.pendiente)
        revisor.avisar(revisor.listo, {"repos": [], "error": ""})
        self.assertEqual(avisos, [])
        revisor.prender(True)
        self.assertFalse(revisor.proyectos.cancelado())

    def test_avanzado_se_resalta_entero(self):
        ventana = self.abrir()
        cabecera = next(c for c in ventana.findChildren(self.ajustes.CabeceraDesplegable) if c.isVisible())
        forma, alto, ancho = cabecera.forma_resaltada(), cabecera.height(), cabecera.width()
        self.assertEqual(cabecera.size(), cabecera.parentWidget().size())  # cerrada, es toda la tarjeta
        for x, y in ((1.5, alto / 2), (ancho - 1.5, alto / 2), (ancho / 2, 1.5), (ancho / 2, alto - 1.5)):
            self.assertTrue(forma.contains(QPointF(x, y)), (x, y))
        for x, y in ((1, 1), (ancho - 1, 1), (1, alto - 1), (ancho - 1, alto - 1)):  # las esquinas, redondas
            self.assertFalse(forma.contains(QPointF(x, y)), (x, y))
        cabecera.girar(1.0)  # abierta: lo de abajo sigue con las filas
        self.assertTrue(cabecera.forma_resaltada().contains(QPointF(1, alto - 1)))

    def test_reportar_un_bug_y_tengo_una_idea(self):
        ventana = self.abrir()
        bug, idea = ventana.nav.enlaces
        minimo = ventana.nav.minimumHeight()
        ventana.nav.resize(ventana.nav.width(), minimo)
        self.assertFalse(bug.isVisible() or idea.isVisible())  # no entran: no obligan a agrandar la ventana
        for alto in (600, minimo + 2 * self.ajustes.Enlace.ALTO + 8):
            ventana.nav.resize(ventana.nav.width(), alto)
            self.assertTrue(bug.isVisible() and idea.isVisible())
            general = ventana.nav.rect_item(len(self.ajustes.PAGINAS) - 1)
            anterior = ventana.nav.rect_item(len(self.ajustes.PAGINAS) - 2)
            self.assertGreaterEqual(bug.y(), anterior.bottom())
            self.assertGreaterEqual(idea.y(), bug.geometry().bottom())
            self.assertLess(idea.geometry().bottom(), general.top())
        pagina = ventana.pagina
        with mock.patch.object(self.ajustes.QDesktopServices, "openUrl") as abrir:
            bug.click()
            idea.click()
        direcciones = [c.args[0].toString() for c in abrir.call_args_list]
        self.assertEqual(direcciones, [
            f"https://github.com/Marescaa/wavemascot/issues/new?template=bug.yml&version={self.m.__version__}",
            "https://github.com/Marescaa/wavemascot/discussions/40"])
        self.assertEqual(ventana.pagina, pagina)  # no cambian de sección
        ventana.nav.encima = 4  # el mouse salta de Mascota al enlace: Mascota no queda resaltada
        QApplication.sendEvent(bug, QEvent(QEvent.Type.Enter))
        self.assertEqual(ventana.nav.encima, -1)

    def test_desinstalar_pregunta_antes(self):
        ventana = self.abrir()
        ventana.ir_a(list(self.ajustes.PAGINAS).index("general"), animar=False)
        for elegido, con_ajustes in (("Cancel", False), ("Uninstall", False), ("Uninstall", True)):
            def contestar(cuadro):
                self.assertEqual(cuadro.defaultButton().text(), "Cancel")  # un Enter apurado no desinstala
                cuadro.checkBox().setChecked(con_ajustes)
                next(b for b in cuadro.buttons() if b.text() == elegido).click()
            with self.subTest(elegido, con_ajustes=con_ajustes), \
                    mock.patch.object(self.ajustes.QMessageBox, "exec", contestar), \
                    mock.patch.object(self.ajustes.bandeja, "lanzar_desinstalador") as lanzar, \
                    mock.patch.object(self.ajustes.QApplication, "quit") as salir:
                ventana.boton_desinstalar.click()
                if elegido == "Cancel":
                    lanzar.assert_not_called()
                    salir.assert_not_called()
                else:
                    lanzar.assert_called_once_with("--confirmado", "--despues-de", str(os.getpid()),
                                                   *(["--borrar-config"] if con_ajustes else []))
                    salir.assert_called_once()

    def test_limites_del_plan(self):
        ventana = self.abrir()
        self.ir_a(ventana, "uso")
        tarjeta, ahora = ventana.uso.limites, time.time()
        self.assertFalse(tarjeta.isVisible())  # hasta que se sepan
        sesion = {"agente": "claude", "tipo": "sesion", "usado": 95.0, "renueva": ahora + 4000, "hora": ahora}
        semana = dict(sesion, tipo="semana", usado=0.0, renueva=None, hora=ahora - 7300)
        tarjeta.poner([sesion, semana])
        self.assertTrue(tarjeta.isVisible())
        tarjeta.grab()
        fm = QFontMetricsF(tarjeta.font())
        self.assertIn("1 h 07", tarjeta.renueva(sesion, fm, 500))
        self.assertEqual(tarjeta.renueva(sesion, fm, 1), "1 h 07")
        self.assertIn("2 h", tarjeta.renueva(semana, fm, 500))  # de cuándo es
        self.assertNotIn("Claude", tarjeta.nombre(sesion))
        tarjeta.poner([sesion, dict(sesion, agente="codex")])
        self.assertEqual([tarjeta.nombre(d).split(" · ")[0] for d in tarjeta.datos], ["Claude", "Codex"])
        tarjeta.grab()
        alto = tarjeta.height()
        tarjeta.poner([dict(x, agente=a) for a in ("claude", "codex", "agy") for x in (sesion, semana)])
        self.assertEqual(len({tarjeta.nombre(d) for d in tarjeta.datos}), 2)  # el programa va una vez, arriba
        self.assertEqual(tarjeta.lugares, [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)])  # una columna por programa
        self.assertGreater(tarjeta.height(), alto)
        tarjeta.grab()
        tarjeta.poner([dict(x, agente="agy") for x in (sesion, semana)])  # solo Antigravity: uno al lado del otro
        self.assertEqual((tarjeta.lugares, tarjeta.height()), ([(0, 0), (1, 0)], alto))
        tarjeta.poner([])
        self.assertFalse(tarjeta.isVisible())

    def test_tu_semana(self):
        ventana = self.abrir(uso={"lapso": "hoy", "avisar_semana": False})
        self.assertFalse(ventana.op_semana.isChecked())
        self.ir_a(ventana, "uso")
        self.assertTrue(ventana.op_semana.isVisible() and ventana.boton_semana.isVisible())
        ventana.op_semana.setChecked(True)
        ventana.guardar()
        self.assertTrue(self.m.cargar_config()["uso"]["avisar_semana"])
        ventana.boton_semana.click()
        self.assertTrue(self.m.lanzar_desacoplado.call_args[0][0][0].endswith("wrapped.py"))

    def test_el_cartel_de_version_nueva(self):
        ventana = self.abrir()
        info = {"version": "99.0.0", "novedades": ["A flat island, asked for by @alguien (#44)", "Dos", "Tres", "Cuatro"]}
        botones = ventana.boton_actualizar, ventana.boton_novedades, ventana.boton_ahora_no
        ventana.franja.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        with mock.patch.object(self.ajustes.actualizacion, "se_instala_sola", return_value=True):
            ventana.mostrar_franja(info)
        ventana.abrir_franja()
        self.addCleanup(ventana.franja.hide)
        self.app.processEvents()
        self.assertEqual([r.text() for r in ventana.franja_puntos.renglones], ["A flat island", "Dos", "Tres"])
        for boton in botones:  # «Actualizar ahora» salía cortado
            self.assertGreaterEqual(boton.width(), boton.sizeHint().width(), boton.text())
        alto = ventana.franja.height()
        ventana.al_responder_version("bajando", info)
        ventana.al_responder_version("progreso", 0.46)
        self.assertTrue(ventana.franja_avance.isVisible())
        self.assertFalse(any(b.isVisible() for b in botones))
        self.assertLess(ventana.franja.height(), alto)
        ventana.al_responder_version("actualizar_error", "sin conexión")
        self.assertFalse(ventana.franja_avance.isVisible())
        self.assertTrue(all(b.isVisible() and b.isEnabled() for b in botones))


if __name__ == "__main__":
    unittest.main()
