"""Pruebas de las piezas de mascota.py que cambian entre Windows y macOS: python -m unittest discover tests"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime
from multiprocessing.connection import Client, Listener
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_CASA = tempfile.mkdtemp(prefix="wavemascot-pruebas-")
with mock.patch.dict(os.environ, {"HOME": _CASA, "USERPROFILE": _CASA}):  # nada de tocar tu ~/.wavemascot
    import mascota as m  # noqa: E402


class RenovacionDelLimite(unittest.TestCase):
    def hora(self, texto, ahora=datetime(2026, 12, 8, 14, 26)):
        momento = m.hora_de_reinicio(texto, ahora)
        return momento and datetime.fromtimestamp(momento)

    def test_mensajes_reales(self):
        self.assertEqual(self.hora("You've hit your 5-hour limit · resets 4:30pm (America/Buenos_Aires)"),
                         datetime(2026, 12, 8, 16, 30))
        self.assertEqual(self.hora("You've hit your session limit · resets 10pm (America/Buenos_Aires)"),
                         datetime(2026, 12, 8, 22))
        self.assertEqual(self.hora("You've hit your limit · resets 1am"), datetime(2026, 12, 9, 1))

    def test_limite_semanal_con_fecha(self):
        self.assertEqual(self.hora("You've hit your limit · resets Dec 10, 4pm"), datetime(2026, 12, 10, 16))
        self.assertEqual(self.hora("resets Jan 2 at 9am"), datetime(2027, 1, 2, 9))
        for texto in ("Resets Dec 10, 4pm", "resets Dec 10,4pm", "resets Wed, Dec 10, 4pm"):
            self.assertEqual(self.hora(texto), datetime(2026, 12, 10, 16), texto)
        self.assertIsNone(self.hora("resets Dec 10"))

    def test_sin_texto_en_el_evento_sale_del_transcript(self):
        evento = {"hook_event_name": "StopFailure", "error": "rate_limit"}
        aviso = "You've hit your 5-hour limit · resets 4:30pm (America/Argentina/Buenos_Aires)"
        with mock.patch.object(m, "leer_evento", return_value=evento), \
                mock.patch.object(m, "ultimo_mensaje_del_transcript", return_value=aviso), \
                mock.patch.object(m, "motivo_para_no_avisar", return_value="la terminal tiene el foco"), \
                mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=0), \
                mock.patch.object(m.sys, "argv", ["mascota.py"]):
            m.main()
        momento = datetime.fromtimestamp(float(m.RENOVACION.read_text()))
        m.RENOVACION.unlink()
        self.assertEqual((momento.hour, momento.minute), (16, 30))

    def test_una_respuesta_cualquiera_no_anota_nada(self):
        evento = {"hook_event_name": "StopFailure", "error": "rate_limit"}
        with mock.patch.object(m, "leer_evento", return_value=evento), \
                mock.patch.object(m, "ultimo_mensaje_del_transcript", return_value="It resets 5 times per loop."), \
                mock.patch.object(m, "motivo_para_no_avisar", return_value="la terminal tiene el foco"), \
                mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=0), \
                mock.patch.object(m.sys, "argv", ["mascota.py"]):
            m.main()
        self.assertFalse(m.RENOVACION.exists())

    def test_el_aviso_es_un_evento_mas(self):
        config = {**m.CONFIG_DEFECTO, "avisos_en": "isla", "sonido": True}
        config["barra"] = {**m.CONFIG_DEFECTO["barra"], "activa": True}
        self.assertEqual(m.EVENTO_POR_ESTADO["renovado"], "Renovacion")
        self.assertIn("renovado", config["sonidos"])
        with mock.patch.object(m, "motivo_para_no_avisar", return_value="") as motivo,                 mock.patch.object(m, "lanzar_ventana") as ventana,                 mock.patch("pedidos.isla_viva", return_value=True),                 mock.patch("pedidos.anotar_aviso") as isla:
            m.avisar_renovacion(config)
        self.assertEqual(motivo.call_args.args[2], "renovado")
        ventana.assert_not_called()
        aviso = isla.call_args.args[1]
        self.assertEqual((aviso["estado"], aviso["sonido"]), ("renovado", "amanecer"))

    def test_apagado_en_los_ajustes_no_avisa(self):
        config = {**m.CONFIG_DEFECTO, "eventos": {**m.CONFIG_DEFECTO["eventos"], "Renovacion": False}}
        self.assertIn("Renovacion", m.motivo_para_no_avisar(config, {"hook_event_name": "Renovacion"}, "renovado", None, 0))

    def test_avisa_una_sola_vez(self):
        m.anotar_renovacion(1000.0)
        self.assertFalse(m.renovacion_vencida(999))
        self.assertTrue(m.renovacion_vencida(1001))
        self.assertFalse(m.renovacion_vencida(1002))

    def test_si_paso_hace_mucho_no_avisa(self):
        m.anotar_renovacion(1000.0)
        self.assertFalse(m.renovacion_vencida(1000 + 7 * 3600))
        self.assertFalse(m.RENOVACION.exists())

    def test_se_anota_aunque_el_aviso_se_calle(self):
        evento = {"hook_event_name": "StopFailure", "error": "rate_limit",
                  "last_assistant_message": "You've hit your 5-hour limit · resets 4:30pm"}
        with mock.patch.object(m, "leer_evento", return_value=evento), \
                mock.patch.object(m, "motivo_para_no_avisar", return_value="la terminal tiene el foco"), \
                mock.patch.object(m, "lanzar_ventana") as ventana, \
                mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=0), \
                mock.patch.object(m.sys, "argv", ["mascota.py"]):
            m.main()
        ventana.assert_not_called()
        self.assertTrue(m.RENOVACION.exists())
        m.RENOVACION.unlink()


class Log(unittest.TestCase):
    def test_no_guarda_lo_que_escribiste_ni_el_comando(self):
        """El log se pega en los reportes de errores: dice qué pasó, no de qué hablabas."""
        eventos = [{"hook_event_name": "PermissionRequest", "tool_name": "Bash",
                    "tool_input": {"command": "deploy --clave SECRETO"}},
                   {"hook_event_name": "UserPromptSubmit", "prompt": "SECRETO"},
                   {"hook_event_name": "Stop", "last_assistant_message": "SECRETO"}]
        for evento in eventos:
            with self.subTest(evento=evento["hook_event_name"]), \
                    mock.patch.object(m, "leer_evento", return_value={**evento, "session_title": "SECRETO"}), \
                    mock.patch.object(m, "cargar_config", return_value=m.CONFIG_DEFECTO), \
                    mock.patch.object(m, "lanzar_ventana"), mock.patch.object(m, "responder_permiso"), \
                    mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=0), \
                    mock.patch("pedidos.isla_viva", return_value=False), \
                    mock.patch.object(m, "log") as log, \
                    mock.patch.object(m.sys, "argv", ["mascota.py", "--forzar"]):
                m.main()
            texto = "\n".join(str(llamada.args[0]) for llamada in log.call_args_list)
            self.assertIn(f"evento={evento['hook_event_name']} agente=claude estado=", texto)
            self.assertNotIn("SECRETO", texto)


class SinTelegram(unittest.TestCase):
    def test_la_llave_de_antes_no_se_arrastra(self):
        """Los avisos a Telegram se sacaron en la 1.5.0: al leer una config vieja, su llave se olvida."""
        ruta = Path(_CASA) / "config-celular.json"
        ruta.write_text(json.dumps({"tema": "claro", "celular": {"activo": True, "llave": "x" * 40}}), encoding="utf-8")
        config = m.cargar_config(ruta)
        self.assertEqual(config["tema"], "claro")
        self.assertNotIn("celular", config)


class DondeLleganLosAvisos(unittest.TestCase):
    def config(self, donde):
        return {**m.CONFIG_DEFECTO, "mascota": True, "avisos_en": donde}

    def test_solo_la_mascota(self):
        self.assertEqual(m.destinos_aviso(self.config("mascota"), True), (True, False))
        self.assertEqual(m.destinos_aviso(self.config("mascota"), False), (True, False))

    def test_isla_y_ambas(self):
        self.assertEqual(m.destinos_aviso(self.config("isla"), True), (False, True))
        self.assertEqual(m.destinos_aviso(self.config("ambas"), True), (True, True))

    def test_sin_isla_avisa_la_mascota(self):
        """La isla apagada, el ícono cerrado o pantalla completa: el aviso no se pierde."""
        self.assertEqual(m.destinos_aviso(self.config("isla"), False), (True, False))
        self.assertEqual(m.destinos_aviso(self.config("ambas"), False), (True, False))

    def test_se_lee_de_la_config(self):
        ruta = Path(_CASA) / "config-avisos.json"
        for valor, esperado in (("isla", "isla"), ("ambas", "ambas"), ("cualquiera", "mascota"), (3, "mascota")):
            ruta.write_text(json.dumps({"avisos_en": valor}), encoding="utf-8")
            self.assertEqual(m.cargar_config(ruta)["avisos_en"], esperado)


class MascotaApagada(unittest.TestCase):
    """Desde la 1.5.0 la mascota tiene su interruptor: apagada no aparece nunca."""

    def leer(self, datos=None):
        ruta = Path(_CASA) / "config-mascota.json"
        ruta.unlink(missing_ok=True)
        if datos is not None:
            ruta.write_text(json.dumps(datos), encoding="utf-8")
        return m.cargar_config(ruta)

    def test_una_instalacion_nueva_arranca_con_la_isla_sola(self):
        config = self.leer()
        self.assertEqual((config["mascota"], config["avisos_en"], config["barra"]["activa"]), (False, "isla", True))

    def test_a_quien_ya_la_veia_no_se_le_apaga(self):
        for datos, esperado in (({"tema": "claro"}, (True, "mascota")),
                                ({"avisos_en": "ambas"}, (True, "ambas")),
                                # Con los avisos solo en la isla la mascota está apagada, diga lo que diga la config…
                                ({"avisos_en": "isla"}, (False, "isla")),
                                ({"avisos_en": "isla", "mascota": True}, (False, "isla")),
                                # …salvo que se la viera igual: la compañera, los permisos o la isla apagada.
                                ({"avisos_en": "isla", "modo": "compania"}, (True, "ambas")),
                                ({"avisos_en": "isla", "barra": {"permisos": False}}, (True, "ambas")),
                                ({"avisos_en": "isla", "barra": {"activa": False}}, (True, "mascota")),
                                ({"mascota": False, "avisos_en": "mascota"}, (False, "isla"))):
            config = self.leer(datos)
            self.assertEqual((config["mascota"], config["avisos_en"]), esperado, datos)

    def test_guardar_otra_cosa_no_la_prende(self):
        """Mover la isla o silenciar en una instalación nueva guarda la config entera: la mascota sigue apagada."""
        ruta = Path(_CASA) / "config-nueva.json"
        config = m.cargar_config(ruta)
        config["barra"]["pantalla"] = "X"
        m.guardar_config(config, ruta)
        self.assertFalse(m.cargar_config(ruta)["mascota"])

    def test_prenderla_y_apagarla(self):
        config = self.leer()
        m.prender_mascota(config, True)
        self.assertEqual((config["mascota"], config["avisos_en"]), (True, "ambas"))
        m.prender_mascota(config, False)
        self.assertEqual((config["mascota"], config["avisos_en"]), (False, "isla"))

    def test_nunca_se_abre_su_ventana(self):
        """Ni con un aviso, ni con un permiso, ni al probar, ni la compañera: con la isla o sin ella."""
        config = {**self.leer(), "modo": "compania"}
        eventos = [{"hook_event_name": "Stop", "cwd": "x"}, {"hook_event_name": "Notification", "message": "hola"},
                   {"hook_event_name": "PermissionRequest", "tool_name": "Bash", "tool_input": {"command": "ls"}}]
        for isla in (True, False):
            for evento in eventos:
                for args in ([], ["--forzar"], ["--compania"]):
                    with mock.patch.object(m, "leer_evento", return_value=evento), \
                            mock.patch.object(m, "cargar_config", return_value=config), \
                            mock.patch.object(m, "lanzar_ventana") as ventana, \
                            mock.patch.object(m, "responder_permiso") as permiso, \
                            mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=0), \
                            mock.patch.object(m.ventanas, "pantalla_completa", return_value=False), \
                            mock.patch("pedidos.isla_viva", return_value=isla), \
                            mock.patch("pedidos.anotar_aviso") as aviso, \
                            mock.patch.object(m.sys, "argv", ["mascota.py", *args]):
                        m.main()
                    ventana.assert_not_called()
                    for llamada in permiso.call_args_list:
                        self.assertIsNone(llamada.args[0])
                    if args != ["--compania"] and evento["hook_event_name"] != "PermissionRequest":
                        self.assertEqual(aviso.called, isla)

    def test_la_version_nueva_la_avisa_el_icono(self):
        import actualizacion
        config = self.leer()
        with mock.patch.object(m, "cargar_config", return_value=config), \
                mock.patch.object(actualizacion, "buscar", return_value={"version": "9.9.9"}), \
                mock.patch.object(actualizacion, "ya_avisada", return_value=False), \
                mock.patch.object(actualizacion, "marcar_avisada"), \
                mock.patch.object(m.ventanas, "pantalla_completa", return_value=False), \
                mock.patch.object(m, "lanzar_ventana") as ventana:
            self.assertTrue(actualizacion.revisar_y_avisar()["avisar"])
        ventana.assert_not_called()


class Sonidos(unittest.TestCase):
    def test_los_sonidos_viejos_pasan_al_nuevo_mas_parecido(self):
        ruta = Path(_CASA) / "config-sonidos.json"
        ruta.write_text(json.dumps({"sonidos": {"listo": "marimba", "permiso": "pop", "pensando": "burbuja",
                                                "limite": "ninguno", "error": "no-existe"}}), encoding="utf-8")
        sonidos = m.cargar_config(ruta)["sonidos"]
        self.assertEqual((sonidos["listo"], sonidos["permiso"], sonidos["pensando"], sonidos["limite"]),
                         ("madera", "toque", "burbuja", "ninguno"))
        self.assertEqual(sonidos["error"], m.CONFIG_DEFECTO["sonidos"]["error"])

    def test_cada_sonido_tiene_su_archivo(self):
        for nombre in {*m.sprites.SONIDOS, *m.CONFIG_DEFECTO["sonidos"].values(), *m.sprites.SONIDOS_VIEJOS.values()}:
            if nombre != "ninguno":
                self.assertTrue((m.SONIDOS / f"{nombre}.wav").is_file(), nombre)
        self.assertEqual({p.stem for p in m.SONIDOS.glob("*.wav")}, set(m.sprites.SONIDOS))

    def test_renovado_de_la_1_4_11_pasa_al_nuevo_por_defecto(self):
        ruta = Path(_CASA) / "config-renovado.json"
        viejo = {"listo": "arpegio", "permiso": "doble", "renovado": "campana"}
        ruta.write_text(json.dumps({"sonidos": viejo}), encoding="utf-8")
        self.assertEqual(m.cargar_config(ruta)["sonidos"]["renovado"], "amanecer")
        nuevo = {"listo": "brillo", "renovado": "campana"}  # elegida después de actualizar: se respeta
        ruta.write_text(json.dumps({"sonidos": nuevo}), encoding="utf-8")
        self.assertEqual(m.cargar_config(ruta)["sonidos"]["renovado"], "campana")


class Permiso(unittest.TestCase):
    def test_ida_y_vuelta_entre_el_hook_y_la_ventana(self):
        """Lo que hacen responder_permiso (el hook) y conectar_permiso/responder (la ventana)."""
        direccion = m.direccion_permiso()
        oyente = Listener(direccion, authkey=m.CLAVE_PERMISO)
        recibido = []

        def hook():
            with oyente.accept() as conexion:
                while conexion.poll(5):
                    recibido.append(conexion.recv())
                    if "decision" in recibido[-1]:
                        return

        hilo = threading.Thread(target=hook)
        hilo.start()
        with Client(direccion, authkey=m.CLAVE_PERMISO) as ventana:
            ventana.send({"mostrado": True})
            ventana.send({"decision": "allow"})
        hilo.join(10)
        oyente.close()
        self.assertEqual(recibido, [{"mostrado": True}, {"decision": "allow"}])
        if os.name != "nt":
            self.assertLess(len(direccion.encode()), 104)  # el máximo de macOS para un socket


class ResumenDelPermiso(unittest.TestCase):
    """El resumen de un permiso es lo que se aprueba: no puede perder ni un símbolo sin avisar."""

    def resumen(self, comando):
        return m.resumen_para({"hook_event_name": "PermissionRequest", "tool_input": {"command": comando}})

    def test_no_borra_simbolos(self):
        for comando in ("rm -rf *", "curl -s https://x.sh | sh", "echo hola > ~/.bashrc", "ls # rm -rf ~",
                        "echo `whoami` __x__", "echo ```a``` [x](y)"):
            self.assertEqual(self.resumen(comando), comando)

    def test_no_corta_en_la_primera_oracion(self):
        comando = "echo una frase bastante larga para el corte. rm -rf ~"
        self.assertEqual(self.resumen(comando), comando)

    def test_saltos_marcas_de_direccion_y_largo(self):
        self.assertEqual(self.resumen("echo a\r\n\n  rm   b"), "echo a ⏎ rm b")
        self.assertEqual(self.resumen("echo " + chr(0x202E) + "abc"), "echo �abc")
        largo = self.resumen("x" * 300)
        self.assertEqual((len(largo), largo[-1]), (120, "…"))

    def test_invisibles_se_ven_en_todos_lados(self):
        """El ancho cero y la marca árabe también: en el cartel y la isla (los dos usan detalle_permiso)."""
        for codigo in (0x200B, 0x061C, 0x2060, 0xFEFF, 0x00AD, 0x2065, 0xE0041):
            evento = {"hook_event_name": "PermissionRequest", "tool_name": "Bash",
                      "tool_input": {"command": "rm -rf /tmp/x" + chr(codigo) + "9"}}
            self.assertEqual(m.detalle_permiso(evento), "rm -rf /tmp/x�9")
            self.assertEqual(m.resumen_para(evento), "rm -rf /tmp/x�9")
        # las uniones de emojis (U+200D) no son trampa: quedan como están
        self.assertEqual(m.marcar_invisibles("👩" + chr(0x200D) + "💻"), "👩" + chr(0x200D) + "💻")


class TextoDelCartel(unittest.TestCase):
    """Lo que muestra el cartel es lo que se aprueba: ningún texto raro puede dejarlo a medio armar."""

    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtGui import QGuiApplication
        except ImportError:
            raise unittest.SkipTest("sin PyQt6")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])

    def test_medio_emoji_no_rompe_el_cartel(self):
        cartel = m.Cartel()
        cartel.medir("¿Permitir Bash?", "rm -rf proyecto " + chr(0xD83D), "", ("permitir", "denegar"))
        self.assertEqual(cartel.resumen, "rm -rf proyecto �")
        self.assertEqual("".join(cartel.lineas_resumen), "rm -rf proyecto �")

    def test_marcas_invisibles_no_esconden_parte_del_comando(self):
        for marca in (chr(0xFEFF), chr(0xFFFE), chr(0x200B), chr(0x061C)):
            cartel = m.Cartel()
            cartel.medir("¿Permitir Bash?", marca + "rm -rf /tmp/x9", "", ("permitir", "denegar"))
            self.assertEqual("".join(cartel.lineas_resumen), "�rm -rf /tmp/x9")

    def test_ningun_boton_responde_hasta_dibujar_lo_nuevo(self):
        cartel = m.Cartel()
        cartel.zonas = {"permitir": object()}
        cartel.medir("¿Permitir Bash?", "otro comando", "", ("permitir", "denegar"))
        self.assertEqual(cartel.zonas, {})

    def test_una_palabra_larga_no_ensancha_el_cartel(self):
        cartel = m.Cartel()
        cartel.medir("Aviso", "A" * 300)
        self.assertLessEqual(cartel.ancho, cartel.ANCHO_TEXTO + 2 * cartel.RELLENO + 1)
        self.assertEqual(len(cartel.lineas_resumen), 2)
        self.assertTrue(cartel.lineas_resumen[-1].endswith("…"))


@unittest.skipIf(os.name == "nt", "en Windows es un mutex con nombre")
class CandadoPosix(unittest.TestCase):
    def test_una_sola_mascota_a_la_vez(self):
        primera, segunda = m.Candado(), m.Candado()
        self.assertTrue(primera.tomar())
        self.assertFalse(segunda.tomar())
        primera.soltar()
        self.assertTrue(segunda.tomar())
        segunda.soltar()


if __name__ == "__main__":
    unittest.main()
