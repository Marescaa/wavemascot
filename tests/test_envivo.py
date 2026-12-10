"""Pruebas del mensaje en vivo de Telegram (sin conectarse de verdad): python -m unittest discover tests"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_CASA = tempfile.mkdtemp(prefix="wavemascot-pruebas-")
with mock.patch.dict(os.environ, {"HOME": _CASA, "USERPROFILE": _CASA}):  # nada de tocar tu ~/.wavemascot
    import mascota as m  # noqa: E402
    import celular  # noqa: E402
    import envivo  # noqa: E402
    import idiomas  # noqa: E402
    import ventanas  # noqa: E402

AHORA = 1_800_000_000.0


def sesion(**datos) -> dict:
    return {"id": "s1", "proyecto": "wavemascot", "titulo": "Arreglar tests", "trabajando": True,
            "transcurrido": 720, "falta": 240, "plan": (3, 5), "herramienta": "Bash", "agentes": 0,
            "ultima": AHORA, **datos}


class Texto(unittest.TestCase):
    def setUp(self):
        idiomas.usar("es")

    def test_trabajando_con_lista_herramienta_y_tiempos(self):
        texto = envivo.texto([sesion()], set(), AHORA)
        self.assertIn("<b>wavemascot</b> · Arreglar tests", texto)
        self.assertIn("▰▰▰▰▰▱▱▱ 3 de 5 · Bash · 12 min · faltan ~4 min", texto)
        self.assertTrue(texto.startswith("<b>Tus sesiones</b>"))

    def test_terminada_permiso_y_escapado(self):
        texto = envivo.texto([sesion(id="a", trabajando=False, ultima=AHORA - 300, proyecto="<x&y>"),
                              sesion(id="b", proyecto="api")], {"b"}, AHORA)
        self.assertIn("✅ <b>&lt;x&amp;y&gt;</b>", texto)
        self.assertIn("terminó a las " + envivo.time.strftime("%H:%M", envivo.time.localtime(AHORA - 300)), texto)
        self.assertIn("🔐 <b>api</b>", texto)
        self.assertIn("esperando tu permiso", texto)

    def test_volviste_y_muchas_sesiones(self):
        texto = envivo.texto([sesion(id=str(i)) for i in range(9)], set(), AHORA, nota="💻 Volviste a la compu")
        self.assertIn("y 3 más", texto)
        self.assertTrue(texto.endswith("<i>💻 Volviste a la compu</i>"))

    def test_tiempos_en_minutos_redondos(self):
        # los segundos no cambian el texto: así no se edita a cada rato
        uno = envivo.texto([sesion(transcurrido=721, falta=241)], set(), AHORA)
        otro = envivo.texto([sesion(transcurrido=740, falta=230)], set(), AHORA)
        self.assertEqual(uno, otro)


class PedidosDeLaIsla(unittest.TestCase):
    def test_solo_los_vigentes(self):
        carpeta = Path(tempfile.mkdtemp())
        (carpeta / "1.json").write_text(json.dumps({"sesion": "a", "vence": AHORA + 60}), encoding="utf-8")
        (carpeta / "2.json").write_text(json.dumps({"sesion": "b", "vence": AHORA - 1}), encoding="utf-8")
        (carpeta / "1.isla.json").write_text(json.dumps({"sesion": "c", "vence": AHORA + 60}), encoding="utf-8")
        (carpeta / "3.json").write_text("roto", encoding="utf-8")
        self.assertEqual(envivo.pidiendo_permiso(carpeta, AHORA), {"a"})
        self.assertEqual(envivo.pidiendo_permiso(carpeta / "no-existe", AHORA), set())


class Lector:
    def __init__(self, sesiones):
        self.foto = (AHORA, sesiones)
        self.listo = threading.Event()
        self.listo.set()


class Hilo(unittest.TestCase):
    """EnVivo.vuelta() con el reloj, el mouse y el servidor de mentira."""

    def setUp(self):
        idiomas.usar("es")
        self.carpeta = Path(tempfile.mkdtemp())
        self.config = json.loads(json.dumps(m.CONFIG_DEFECTO))
        self.config["celular"].update(activo=True, llave="x" * 40, conectado=True)
        self.inactivo = 600.0
        self.ahora = AHORA
        self.lector = Lector([sesion()])
        self.enviados = []
        self.respuestas = []
        parches = [
            mock.patch.object(envivo, "ARCHIVO", self.carpeta / "envivo.json"),
            mock.patch.object(m, "PEDIDOS", self.carpeta / "permisos"),
            mock.patch.object(m, "cargar_config", lambda *a: self.config),
            mock.patch.object(ventanas, "segundos_inactivo", lambda: self.inactivo),
            mock.patch.object(envivo.time, "time", lambda: self.ahora),
            mock.patch.object(celular, "en_vivo", self.en_vivo),
            mock.patch.object(envivo.EnVivo, "__init__", self.iniciar(envivo.EnVivo.__init__)),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)
        self.tomados = []
        self.hilo = envivo.EnVivo()

    def iniciar(self, original):
        """El hilo con un barra de mentira: el Lector compartido es self.lector y se cuenta quién lo tiene."""
        prueba = self

        def __init__(hilo):
            original(hilo)
            hilo.barra = mock.Mock()
            hilo.barra.tomar_lector = lambda: (prueba.tomados.append(1), prueba.lector)[1]
            hilo.barra.soltar_lector = lambda lector: prueba.tomados.pop()
        return __init__

    def en_vivo(self, llave, texto, id_mensaje=None, anterior=None):
        self.enviados.append({"texto": texto, "id": id_mensaje, "anterior": anterior})
        if self.respuestas:
            r = self.respuestas.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        return {"ok": True, "id": id_mensaje or 50, **({} if id_mensaje else {"nuevo": True})}

    def test_crea_edita_cada_tanto_y_congela_al_volver(self):
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)
        self.assertIsNone(self.enviados[0]["id"])           # nuevo
        self.ahora += 10
        self.lector.foto = (self.ahora, [sesion(transcurrido=900)])
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)              # cambió, pero hace muy poco del último
        self.ahora += envivo.INTERVALO
        self.hilo.vuelta()
        self.assertEqual(self.enviados[-1]["id"], 50)       # ahora sí: edita el mismo
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 2)              # sin cambios no se manda nada
        self.assertEqual(self.tomados, [1])                  # tomó el Lector compartido una sola vez
        self.inactivo = 3.0                                  # volviste
        self.hilo.vuelta()
        self.assertIn("Volviste a la compu", self.enviados[-1]["texto"])
        self.assertEqual(self.enviados[-1]["id"], 50)
        self.assertEqual(self.tomados, [])                   # y lo soltó
        self.inactivo = 900.0                                # te fuiste de nuevo: uno nuevo y borra el de antes
        self.ahora += 600
        self.hilo.vuelta()
        self.assertEqual(self.enviados[-1]["id"], None)
        self.assertEqual(self.enviados[-1]["anterior"], 50)

    def test_si_una_sesion_termina_se_edita_enseguida(self):
        self.hilo.vuelta()
        self.ahora += 5
        self.lector.foto = (self.ahora, [sesion(trabajando=False)])
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 2)
        self.assertIn("terminó", self.enviados[-1]["texto"])

    def test_nada_trabajando_no_crea_mensaje(self):
        self.lector.foto = (AHORA, [sesion(trabajando=False, ultima=AHORA - 3600)])
        self.hilo.vuelta()
        self.assertEqual(self.enviados, [])

    def test_en_la_compu_silenciado_o_apagado_no_manda(self):
        self.inactivo = 5.0
        self.hilo.vuelta()
        self.inactivo = 600.0
        self.config["silenciado_hasta"] = 9e12
        self.hilo.vuelta()
        self.config["silenciado_hasta"] = 0
        self.config["celular"]["en_vivo"] = False
        self.hilo.vuelta()
        self.assertEqual(self.enviados, [])

    def test_no_molestar_lo_deja_quieto_sin_decir_que_volviste(self):
        self.hilo.vuelta()
        self.config["silenciado_hasta"] = 9e12
        self.ahora += 600
        self.lector.foto = (self.ahora, [sesion(trabajando=False)])
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)
        self.assertEqual(self.hilo.id, 50)

    def test_sin_saber_la_actividad_cuenta_como_que_no_estas(self):
        self.inactivo = None
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)

    def test_apagarlo_lo_deja_en_pausa_y_suelta_el_lector(self):
        self.hilo.vuelta()
        self.config["celular"]["en_vivo"] = False
        self.hilo.vuelta()
        self.assertIn("En pausa", self.enviados[-1]["texto"])
        self.assertEqual(self.tomados, [])
        self.assertIsNone(self.hilo.id)
        self.assertEqual(self.hilo.anterior, 50)

    def test_apagar_telegram_entero_tambien_lo_deja_en_pausa(self):
        self.hilo.vuelta()
        self.config["celular"]["activo"] = False
        self.hilo.vuelta()
        self.assertIn("En pausa", self.enviados[-1]["texto"])
        self.assertEqual(self.hilo.anterior, 50)            # al volver a prenderlo, se desfija

    def test_desconectado_no_intenta_editar_ni_se_acuerda(self):
        self.hilo.vuelta()
        self.inactivo = 1.0
        self.hilo.vuelta()                                   # volviste: el 50 pasa a ser el anterior
        self.config["celular"]["conectado"] = False
        self.hilo.vuelta()
        self.assertEqual(self.hilo.anterior, 50)             # una vuelta sola puede ser una mala lectura
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 2)
        self.assertIsNone(self.hilo.id)
        self.assertIsNone(self.hilo.anterior)                # otro chat no tiene por qué borrar el 50
        self.assertFalse(envivo.ARCHIVO.exists())
        self.assertIsNone(envivo.EnVivo().anterior)

    def test_no_molestar_suelta_el_lector(self):
        self.hilo.vuelta()
        self.config["silenciado_hasta"] = 9e12
        self.hilo.vuelta()
        self.assertEqual(self.tomados, [])

    def test_comillas_no_se_escapan_de_mas(self):
        texto = envivo.texto([sesion(proyecto='"' * 30, titulo="'" * 40)], set(), AHORA)
        self.assertIn('"' * 30, texto)
        self.assertNotIn("&quot;", texto)

    def test_al_volver_en_pausa_por_429_no_se_manda(self):
        self.hilo.vuelta()
        self.hilo.pausa_hasta = self.ahora + 1000
        self.inactivo = 1.0
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)
        self.assertEqual(self.hilo.anterior, 50)            # igual se reemplaza la próxima vez

    def test_sin_solo_ausente_va_siempre(self):
        self.config["celular"]["solo_ausente"] = False
        self.inactivo = 1.0
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)

    def test_demasiado_seguido_espera_lo_que_dice_el_servidor(self):
        self.respuestas = [celular.ErrorCelular("muy seguido", 429, {"espera": 40})]
        self.hilo.vuelta()
        self.ahora += 20
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)              # todavía en pausa
        self.ahora += 25
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 2)

    def test_lo_terminado_no_se_edita_cada_minuto(self):
        self.hilo.vuelta()
        self.ahora += 5
        self.lector.foto = (self.ahora, [sesion(trabajando=False, ultima=self.ahora)])
        self.hilo.vuelta()
        cuantos = len(self.enviados)
        for _ in range(40):                                  # 40 minutos sin nada trabajando
            self.ahora += 60
            self.hilo.vuelta()
        self.assertEqual(len(self.enviados), cuantos)

    def test_si_el_lector_la_deja_de_listar_sigue_en_el_mensaje(self):
        self.hilo.vuelta()
        self.ahora += 5
        self.lector.foto = (self.ahora, [sesion(trabajando=False, ultima=self.ahora)])
        self.hilo.vuelta()
        cuantos = len(self.enviados)
        self.ahora += 31 * 60
        self.lector.foto = (self.ahora, [])                  # 30 min quieta: el Monitor ya no la lista
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), cuantos)        # nada de un mensaje vacío
        self.inactivo = 3.0
        self.hilo.vuelta()
        self.assertIn("Volviste a la compu", self.enviados[-1]["texto"])
        self.assertIn("wavemascot", self.enviados[-1]["texto"])
        self.assertEqual(self.hilo.mostradas, [])            # la próxima vez arranca de cero

    def test_un_servidor_sin_envivo_no_se_reintenta_cada_minuto(self):
        self.respuestas = [celular.ErrorCelular("HTTP 404", 404, {})]
        self.hilo.vuelta()
        self.ahora += 30 * 60
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 1)
        self.ahora += 31 * 60
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 2)

    def test_una_herramienta_larga_no_pasa_a_terminada(self):
        self.hilo.vuelta()                                   # trabajando con Bash
        cuantos = len(self.enviados)
        self.ahora += 31 * 60
        self.lector.foto = (self.ahora, [])                  # un build que no escribe nada: el Monitor la suelta
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), cuantos)        # ni "terminó" ni mensaje vacío

    def test_al_volver_a_vincular_no_queda_la_pausa(self):
        self.respuestas = [celular.ErrorCelular("el chat bloqueó al bot", 409, {"conectado": False})]
        self.hilo.vuelta()
        self.config["celular"]["conectado"] = False          # ajustes: registro nuevo
        self.config["celular"]["llave"] = "y" * 40
        self.ahora += 5
        self.hilo.vuelta()
        self.config["celular"]["conectado"] = True           # y lo vinculaste
        self.ahora += 60
        self.hilo.vuelta()
        self.assertEqual(len(self.enviados), 2)

    def test_una_mala_lectura_de_la_config_no_olvida_el_mensaje(self):
        self.hilo.vuelta()
        self.respuestas = [celular.ErrorCelular("muy seguido", 429, {"espera": 300})]
        self.ahora += 60
        self.lector.foto = (self.ahora, [sesion(transcurrido=1800)])
        self.hilo.vuelta()                                   # 429: pausa de 5 min
        real = self.config
        self.config = json.loads(json.dumps(m.CONFIG_DEFECTO))  # config.json no se pudo leer una vez
        self.hilo.vuelta()
        self.config = real
        self.assertEqual(self.hilo.id, 50)
        self.assertGreater(self.hilo.pausa_hasta, self.ahora)
        self.ahora += 301
        self.hilo.vuelta()
        self.assertEqual(self.enviados[-1]["id"], 50)        # sigue editando el mismo

    def test_se_acuerda_del_anterior_entre_reinicios(self):
        self.hilo.vuelta()
        self.assertEqual(envivo.EnVivo().anterior, 50)       # aunque sea viejo: desfijarlo se puede siempre


if __name__ == "__main__":
    unittest.main()


class LectorCompartido(unittest.TestCase):
    def test_uno_solo_y_se_para_cuando_nadie_lo_usa(self):
        import barra
        hechos = []

        class Falso:
            def __init__(self, monitor):
                self.parar = threading.Event()
                hechos.append(self)

            def start(self):
                pass

            def join(self, espera=None):
                self.esperado = espera

        with mock.patch.object(barra, "Lector", Falso), mock.patch.object(barra.seguimiento, "Monitor", lambda *a: None), \
                mock.patch.object(barra, "_compartido", None), mock.patch.object(barra, "_usos", 0), \
                mock.patch.object(barra, "_anterior", None):
            uno, otro = barra.tomar_lector(), barra.tomar_lector()
            self.assertIs(uno, otro)
            self.assertEqual(len(hechos), 1)
            barra.soltar_lector(uno)
            self.assertFalse(uno.parar.is_set())        # todavía lo usa el otro
            barra.soltar_lector(otro)
            self.assertTrue(uno.parar.is_set())
            barra.soltar_lector(uno)                    # soltarlo de más no rompe nada
            nuevo = barra.tomar_lector()
            self.assertIsNot(nuevo, uno)
            self.assertIs(nuevo.antes, uno)             # el nuevo arranca recién cuando el viejo termina
