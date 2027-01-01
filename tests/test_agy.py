"""Antigravity (agy): lo que manda su hook, sus sesiones en la isla y el hook que se instala.

Los ejemplos tienen la forma de lo que escribe agy 1.6.6 de verdad (transcripts, índice y eventos).
"""

import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

_CASA = tempfile.mkdtemp(prefix="wave-agy-")
os.environ["USERPROFILE"] = os.environ["HOME"] = _CASA
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agentes  # noqa: E402
import instalador  # noqa: E402
import limites  # noqa: E402
import mascota as m  # noqa: E402
import otras_sesiones  # noqa: E402
import seguimiento  # noqa: E402

CHAT, HIJO, NIETO = "aaaa0000-0000-4000-8000-000000000001", "aaaa0000-0000-4000-8000-000000000002", "aaaa0000-0000-4000-8000-000000000003"


def linea(momento: float, tipo: str, origen: str = "MODEL", estado: str = "DONE", **datos) -> str:
    hora = datetime.fromtimestamp(momento, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return json.dumps({"step_index": 0, "source": origen, "type": tipo, "status": estado, "created_at": hora, **datos}) + "\n"


def pedido(momento: float, texto: str = "Arreglá el   carrito") -> str:
    return linea(momento, "USER_INPUT", "USER_EXPLICIT", content=f"<USER_REQUEST>\n{texto}\n</USER_REQUEST>\n"
                 "<ADDITIONAL_METADATA>\nx\n</ADDITIONAL_METADATA>")


def respuesta(momento: float, *herramientas, texto: str = "", entrada=1000, cache=400, salida=50) -> str:
    mas = {"tool_calls": [{"name": n, "args": a} for n, a in herramientas]} if herramientas else {"content": texto or "Quedó"}
    return linea(momento, "PLANNER_RESPONSE", model="g", input_tokens=entrada, cache_read_tokens=cache, output_tokens=salida, **mas)


class ConCarpeta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.casa = Path(self.tmp.name).resolve()
        entorno = mock.patch.dict(os.environ, {"USERPROFILE": str(self.casa), "HOME": str(self.casa)})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.raiz = self.casa / ".gemini" / "antigravity-cli"
        self.raiz.mkdir(parents=True)
        self.ahora = time.time()


class Sesiones(ConCarpeta):
    def transcript(self, ident: str, *lineas: str, mtime: float | None = None) -> Path:
        ruta = self.raiz / "brain" / ident / ".system_generated" / "logs" / "transcript.jsonl"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("".join(lineas), encoding="utf-8")
        mtime = mtime or self.ahora
        os.utime(ruta, (mtime, mtime))
        return ruta

    def indice(self, *filas: dict) -> None:
        conexion = sqlite3.connect(self.raiz / "conversation_summaries.db")
        conexion.execute("CREATE TABLE IF NOT EXISTS conversation_summaries (conversation_id text PRIMARY KEY, title text, "
                         "workspace_uris text, status text, last_modified_time datetime, parent_conversation_id text, has_waiting_steps numeric)")
        for f in filas:
            cuando = datetime.fromtimestamp(f.get("cuando", self.ahora), timezone.utc).strftime("%Y-%m-%d %H:%M:%S.8027437+00:00")
            conexion.execute("INSERT OR REPLACE INTO conversation_summaries VALUES (?,?,?,?,?,?,?)", (
                f.get("id", CHAT), f.get("titulo", ""), json.dumps(["file:///C:/mis%20proyectos/tienda"]),
                "CASCADE_RUN_STATUS_" + f.get("estado", "RUNNING"), cuando, f.get("padre", ""), f.get("espera", 0)))
        conexion.commit()
        conexion.close()

    def monitor(self):
        return seguimiento.Monitor(carpeta=self.casa / "nada", agy=self.raiz)

    def test_un_turno_en_curso(self):
        a = self.ahora - 60
        pasos = json.dumps([{"title": "x", "status": "done"}, {"title": "y", "status": "in_progress"}])
        self.transcript(CHAT, pedido(a), respuesta(a + 1, ("update_steps", {"steps": pasos})),
                        linea(a + 2, "GENERIC", content="ok"), respuesta(a + 8, ("run_command", {"CommandLine": "x"})),
                        linea(a + 9, "GENERIC", estado="RUNNING", content="…"))
        self.indice({"titulo": "Carrito", "cuando": a})
        s, = self.monitor().actualizar(self.ahora)
        self.assertEqual((s["id"], s["agente"], s["proyecto"], s["titulo"]), (CHAT, "agy", "tienda", "Carrito"))
        self.assertTrue(s["trabajando"])
        self.assertAlmostEqual(s["transcurrido"], 60, delta=1.1)
        self.assertEqual((s["tokens"], s["cache"], s["contexto"]), (2100, 800, 1400))
        self.assertEqual((s["plan"], s["herramienta"]), ((1, 2), "run_command"))

    def test_terminado(self):
        """La hora de cada línea es la del comienzo del paso: el final es cuando se escribió la última."""
        a = int(self.ahora) - 60
        self.transcript(CHAT, pedido(a), respuesta(a, texto="Quedó"), mtime=a + 30)
        monitor = self.monitor()
        s, = monitor.actualizar(self.ahora)
        self.assertFalse(s["trabajando"])
        self.assertEqual([round(x["dur"]) for x in monitor.estimador.turnos], [30])

    def test_cortado_a_mitad_de_camino(self):
        """Al cortarlo no queda nada en el transcript: lo dice el índice."""
        a = self.ahora - 60
        self.transcript(CHAT, pedido(a), respuesta(a + 1, ("run_command", {})))
        self.indice({"estado": "IDLE", "cuando": a - 500})  # el de antes de este mensaje: no cuenta
        monitor = self.monitor()
        self.assertTrue(monitor.actualizar(self.ahora)[0]["trabajando"])
        self.indice({"estado": "IDLE", "cuando": a + 20})
        self.assertFalse(monitor.actualizar(self.ahora)[0]["trabajando"])

    def test_un_aviso_interno_lo_pone_a_trabajar_de_nuevo(self):
        a = self.ahora - 60
        self.transcript(CHAT, pedido(a), respuesta(a + 1), linea(a + 20, "SYSTEM_MESSAGE", "SYSTEM", content="x"),
                        respuesta(a + 20, ("read_file", {})))
        s, = self.monitor().actualizar(self.ahora)
        self.assertTrue(s["trabajando"])
        self.assertAlmostEqual(s["transcurrido"], 40, delta=1.1)

    def test_los_subagentes_cuentan_en_su_chat(self):
        a = self.ahora - 60
        interno = linea(a, "SYSTEM_MESSAGE", "SYSTEM", content="x")
        self.transcript(CHAT, pedido(a), respuesta(a + 1, ("invoke_subagent", {})))
        self.transcript(HIJO, interno, respuesta(a + 2, ("read_file", {}), entrada=10, salida=1))
        self.transcript(NIETO, interno, respuesta(a + 2, ("read_file", {}), entrada=20, salida=2))
        self.indice({}, {"id": HIJO, "padre": CHAT}, {"id": NIETO, "padre": HIJO})
        s, = self.monitor().actualizar(self.ahora)
        self.assertEqual((s["id"], s["agentes"], s["tokens"]), (CHAT, 2, 1083))

    def test_sin_indice(self):
        a = self.ahora - 20
        self.transcript(CHAT, "no es json\n", "[]\n", pedido(a), linea(a, "PLANNER_RESPONSE", tool_calls=5))
        self.transcript(HIJO, linea(a, "SYSTEM_MESSAGE", "SYSTEM", content="x"), respuesta(a))  # un subagente
        for contenido in (None, b"esto no es sqlite"):
            if contenido:
                (self.raiz / "conversation_summaries.db").write_bytes(contenido)
            s, = self.monitor().actualizar(self.ahora)
            self.assertEqual((s["id"], s["titulo"], s["proyecto"]), (CHAT, "Arreglá el carrito", "Antigravity"))

    def test_una_vieja_que_se_retoma_y_una_nueva(self):
        ruta = self.transcript(CHAT, pedido(self.ahora - 9000), respuesta(self.ahora - 8999), mtime=self.ahora - 8990)
        monitor = self.monitor()
        self.assertEqual(monitor.actualizar(self.ahora), [])
        self.transcript(HIJO, pedido(self.ahora))
        self.assertEqual([s["id"] for s in monitor.actualizar(self.ahora + 1)], [HIJO])  # la nueva, enseguida
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(pedido(self.ahora + 60))
        os.utime(ruta, (self.ahora + 60, self.ahora + 60))
        self.assertEqual(len(monitor.actualizar(self.ahora + 70)), 2)

    def test_avisa_que_le_escribiste_y_que_espera_permiso(self):
        a = self.ahora - 60
        vieja = pedido(a), respuesta(a + 1, ("run_command", {"CommandLine": json.dumps("git  push")}))
        self.transcript(CHAT, *vieja)
        self.indice({})
        monitor, avisos = self.monitor(), otras_sesiones.AvisosAgy(self.ahora - 30)
        vuelta = lambda: avisos.nuevos(monitor.actualizar(self.ahora))
        self.assertEqual(vuelta(), [])  # le habías escrito antes de abrir la isla
        self.indice({"espera": 1})
        self.assertEqual(vuelta(), [])  # recién a la segunda: el índice va un poco atrasado
        aviso, = vuelta()
        self.assertEqual((aviso[1], aviso[-1]), ("permiso", "--detalle=git push"))
        self.assertEqual(vuelta(), [])  # una sola vez
        resultado = linea(a + 9, "GENERIC", content="ok")
        self.transcript(CHAT, *vieja, resultado)
        self.assertEqual(vuelta() + vuelta(), [])  # ya contestaste, aunque el índice no se haya enterado
        self.transcript(CHAT, *vieja, resultado, respuesta(a + 12, ("run_command", {"CommandLine": "-x"})))
        self.assertEqual(len(vuelta() + vuelta() + vuelta()), 1)  # otro permiso, otro aviso
        self.transcript(HIJO, pedido(self.ahora, "Hola"))
        aviso, = vuelta()
        self.assertEqual((aviso[1], json.loads(aviso[5])["lastUserInput"]), ("pensando", "Hola"))
        self.assertEqual(vuelta(), [])

    def test_sin_agy(self):
        self.assertEqual(seguimiento.Monitor(carpeta=self.casa / "nada", agy=self.casa / "nada").actualizar(), [])


class ElHook(ConCarpeta):
    def evento(self, **mas) -> dict:
        return {"conversationId": CHAT, "rootConversationId": CHAT, "hookEventName": "Stop", "cwd": "/proyectos/tienda",
                "workspacePaths": ["/proyectos/tienda"], "lastUserInput": "Hola", "terminationReason": "NO_TOOL_CALL",
                "error": "", "fullyIdle": True, "transcriptPath": str(self.casa / "t.jsonl"), **mas}

    def correr(self, evento: dict, *args) -> tuple[mock.Mock, dict]:
        (self.casa / "t.jsonl").write_text(pedido(self.ahora - 90) + respuesta(self.ahora - 5, texto="Quedó andando"),
                                           encoding="utf-8")
        with mock.patch.object(m, "leer_evento", return_value=evento), \
                mock.patch.object(m, "cargar_config", return_value=json.loads(json.dumps(m.CONFIG_DEFECTO))), \
                mock.patch.object(m, "lanzar_ventana"), mock.patch.object(m, "SESIONES", self.casa / "sesiones"), \
                mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=77), \
                mock.patch.object(m.ventanas, "tiene_el_foco", return_value=False), \
                mock.patch.object(m.ventanas, "pantalla_completa", return_value=False), \
                mock.patch.object(m.ventanas, "sin_pantalla", return_value=False), \
                mock.patch("pedidos.isla_viva", return_value=True), mock.patch("pedidos.anotar_aviso") as aviso, \
                mock.patch.object(m.sys, "argv", ["mascota.py", *(args or ("--estado", "listo", "--agente", "agy"))]), \
                mock.patch.object(m.sys, "stdout") as salida:
            m.main()
        escrito = "".join(c.args[0] for c in salida.write.call_args_list)
        return aviso, json.loads(escrito or "{}")

    def test_termina(self):
        aviso, salida = self.correr(self.evento())
        dato = aviso.call_args.args[1]
        self.assertEqual((dato["estado"], dato["titulo"], dato["sesion"]), ("listo", "Antigravity · tienda", CHAT))
        self.assertRegex(dato["detalle"], r"^1 min 3\d s")
        self.assertNotEqual(salida["decision"], "continue")  # eso lo haría seguir
        guardado = json.loads((self.casa / "sesiones" / f"{CHAT}.json").read_text(encoding="utf-8"))
        self.assertEqual(guardado["ventana"], 77)  # la isla puede saltar a su terminal
        self.assertTrue(agentes.visto("agy"))

    def test_lo_cortaste_vos(self):
        self.correr(self.evento(terminationReason="USER_CANCELED"))[0].assert_not_called()

    def test_error_y_subagente(self):
        aviso, _ = self.correr(self.evento(terminationReason="ERROR", error="model unreachable"))
        self.assertEqual(aviso.call_args.args[1]["estado"], "error")
        aviso, _ = self.correr(self.evento(conversationId=HIJO))
        self.assertEqual(aviso.call_args.args[1]["estado"], "subagente")

    def test_los_nombres_de_claude_code(self):
        self.correr(self.evento())
        e = agentes.normalizar(self.evento(), "agy")
        self.assertEqual((e["hook_event_name"], e["session_id"], e["agente"], e["last_assistant_message"]),
                         ("Stop", CHAT, "agy", "Quedó andando"))


    def test_los_que_arma_la_isla(self):
        evento = {"conversationId": CHAT, "cwd": "/proyectos/tienda", "ventana": 55, "hookEventName": "Notification",
                  "message": "needs your permission to use run_command"}
        aviso, salida = self.correr({}, "--estado", "permiso", "--agente", "agy", "--evento", json.dumps(evento),
                                    "--detalle=git push")
        dato = aviso.call_args.args[1]
        self.assertEqual((dato["estado"], dato["detalle"], dato["ventana"], salida), ("permiso", "git push", 55, {}))
        self.assertIn("run_command", dato["mensaje"])
        self.assertFalse((self.casa / "sesiones").exists())  # la sesión la anota el hook


class LosLimites(ConCarpeta):
    config = {"antigravity": {"limites": True}}
    GRUPOS = [{"buckets": [{"window": "weekly", "remaining_fraction": 1}, {"window": "5h", "remaining_fraction": 1}]},
              {"name": "Gemini", "buckets": [{"window": "weekly", "remaining_fraction": 0.89608413, "reset_time": "x"},
                                             {"window": "5h", "remaining_fraction": 0.25}, {"window": "raro"}]}]

    def setUp(self):
        super().setUp()
        for parche in (mock.patch.object(limites.m, "CONFIG_DIR", self.casa), mock.patch.object(limites.m, "log"),
                       mock.patch.object(limites, "programa_agy", return_value="agy"),
                       mock.patch.object(limites.m, "cargar_config", side_effect=lambda: self.config)):
            parche.start()
            self.addCleanup(parche.stop)

    def test_se_guardan_los_del_grupo_mas_usado(self):
        salida = json.dumps({"response": "x@y.z", "command": {"data": {"groups": self.GRUPOS}}}).encode()
        with mock.patch.object(limites, "correr_agy", return_value=salida):
            self.assertTrue(limites.preguntar_agy())
        self.assertEqual([(x["agente"], x["tipo"], x["usado"]) for x in limites.de_agy()],
                         [("agy", "sesion", 75.0), ("agy", "semana", 10.39)])
        self.assertNotIn("x@y.z", limites.archivo_agy().read_text(encoding="utf-8"))
        for rota in (b"", b"[]", b'{"command": null}', b'{"command": {"data": {"groups": []}}}'):
            with mock.patch.object(limites, "correr_agy", return_value=rota):
                self.assertFalse(limites.preguntar_agy())
        self.assertEqual(len(limites.de_agy()), 2)  # valen los de antes

    def test_no_pregunta_a_cada_rato(self):
        with mock.patch.object(limites, "_agy_pedido", [float("-inf")]), \
                mock.patch.object(limites, "preguntar_agy") as preguntar:
            self.assertEqual([limites.pedir_agy() for _ in range(3)], [True, False, False])
            with limites._agy_ocupado:
                pass  # terminó
        preguntar.assert_called_once()

    def test_apagado_no_pregunta_ni_muestra_los_de_antes(self):
        self.assertFalse(m.CONFIG_DEFECTO["antigravity"]["limites"])  # usa internet: viene apagado
        limites.archivo_agy().parent.mkdir(parents=True)
        limites.archivo_agy().write_text(json.dumps({"hora": self.ahora, "grupos": self.GRUPOS}), encoding="utf-8")
        self.assertEqual(len(limites.de_agy()), 2)
        with mock.patch.object(limites, "_agy_pedido", [float("-inf")]), \
                mock.patch.object(limites, "preguntar_agy") as preguntar:
            self.config = {"antigravity": {"limites": False}}
            self.assertFalse(limites.pedir_agy())
            preguntar.assert_not_called()
            self.assertEqual(limites.de_agy(), [])
            self.config = {"antigravity": {"limites": True}}
            self.assertTrue(limites.pedir_agy())  # al prenderlo pregunta enseguida
            with limites._agy_ocupado:
                pass

    def test_si_se_cuelga_se_corta_con_sus_hijos(self):
        hijo = self.casa / "hijo.py"
        hijo.write_text("import time; time.sleep(60)", encoding="utf-8")
        # Como en Windows, donde agy puede ser un .cmd: el que se cuelga es el de adentro, con la misma tubería.
        if os.name == "nt":
            programa = self.casa / "agy.cmd"
            programa.write_text(f'@"{sys.executable}" "{hijo}"\n', encoding="utf-8")
        else:
            programa = self.casa / "agy"
            programa.write_text(f'#!/bin/sh\n"{sys.executable}" "{hijo}"\nexit 0\n', encoding="utf-8")
            programa.chmod(0o755)
        antes = time.monotonic()
        with mock.patch.object(limites, "programa_agy", return_value=str(programa)), \
                mock.patch.object(limites, "TIEMPO_AGY", 1):
            self.assertFalse(limites.preguntar_agy())
        self.assertLess(time.monotonic() - antes, 20)


class Instalar(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.destino = self.casa / "Wave Mascot"
        self.destino.mkdir()
        self.ruta = self.casa / ".gemini" / "config" / "hooks.json"

    def test_sin_agy_no_se_crea_nada(self):
        self.raiz.rmdir()
        self.assertEqual(instalador.conectar_agy("exe", self.destino), (None, ""))
        self.assertFalse(self.ruta.exists())

    def test_poner_y_sacar(self):
        anotado, _ = instalador.conectar_agy("exe", self.destino)
        hook, = json.loads(self.ruta.read_text(encoding="utf-8"))["wavemascot"]["Stop"]
        self.assertIn("--agente agy", hook["command"])
        self.assertTrue(instalador.agy_conectado("exe", self.destino))
        self.assertEqual(instalador.conectar_agy("exe", self.destino, anotado)[0], anotado)
        self.assertEqual(instalador.sacar_de_agy(anotado, self.casa / "otra"), "")  # el de otra instalación no se toca
        instalador.sacar_de_agy(anotado, self.destino)
        self.assertFalse(self.ruta.exists())  # lo había creado el instalador

    def test_lo_ajeno_se_respeta(self):
        self.ruta.parent.mkdir()
        mio = {"lint": {"Stop": [{"command": "echo hola"}]}}
        self.ruta.write_text(json.dumps(mio), encoding="utf-8")
        anotado, _ = instalador.conectar_agy("exe", self.destino)
        con = json.loads(self.ruta.read_text(encoding="utf-8"))
        self.assertEqual(con["lint"], mio["lint"])
        con["wavemascot"]["enabled"] = False  # lo apagaste vos: al actualizar sigue apagado
        self.ruta.write_text(json.dumps(con), encoding="utf-8")
        instalador.conectar_agy("fuente", self.destino, anotado)
        self.assertIs(json.loads(self.ruta.read_text(encoding="utf-8"))["wavemascot"]["enabled"], False)
        instalador.sacar_de_agy(anotado, self.destino)
        self.assertEqual(json.loads(self.ruta.read_text(encoding="utf-8")), mio)

    def test_un_hooks_json_raro(self):
        self.ruta.parent.mkdir()
        for contenido in (b"[]", b"{", b'{"wavemascot": 5}', b'{"wavemascot": {"Stop": 5}}', '{"a": 1}'.encode("utf-16")):
            self.ruta.write_bytes(contenido)
            self.assertFalse(instalador.agy_conectado("exe", self.destino))


if __name__ == "__main__":
    unittest.main()
