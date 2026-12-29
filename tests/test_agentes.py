"""Codex y Cursor: lo que mandan sus hooks, sus sesiones en la isla y los hooks que se instalan en Codex.

Los ejemplos siguen la documentación de cada uno y, para los rollouts, el código de Codex (protocol.rs).
"""

import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

_CASA = tempfile.mkdtemp(prefix="wave-agentes-")
os.environ["USERPROFILE"] = os.environ["HOME"] = _CASA
for variable in ("CODEX_HOME", "CLAUDE_CONFIG_DIR"):
    os.environ.pop(variable, None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agentes  # noqa: E402
import idiomas  # noqa: E402
import instalador  # noqa: E402
import mascota as m  # noqa: E402
import pedidos  # noqa: E402
import seguimiento  # noqa: E402

CHAT, HIJO = "019a0000-0000-7000-8000-000000000001", "019a0000-0000-7000-8000-000000000002"


def linea(momento: float, tipo: str, **datos) -> str:
    hora = datetime.fromtimestamp(momento, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return json.dumps({"timestamp": hora, "type": tipo, "payload": datos}) + "\n"


def tokens(entrada, cache, salida):
    uso = {"input_tokens": entrada, "cached_input_tokens": cache, "output_tokens": salida,
           "reasoning_output_tokens": 0, "total_tokens": entrada + salida}
    return {"type": "token_count", "info": {"total_token_usage": uso, "last_token_usage": uso}, "rate_limits": None}


class Codex(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name).resolve()  # (en macOS la carpeta temporal es un enlace)
        self.ahora = time.time()

    def rollout(self, ident: str, lineas: list[str], dia: float | None = None, mtime: float | None = None) -> Path:
        carpeta = self.raiz / "sessions" / f"{datetime.fromtimestamp(dia or self.ahora):%Y/%m/%d}"
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / f"rollout-2026-12-28T10-00-00-{ident}.jsonl"
        ruta.write_text("".join(lineas), encoding="utf-8")
        if mtime:
            os.utime(ruta, (mtime, mtime))
        return ruta

    def chat(self, desde: float, *mas: str) -> list[str]:
        return [linea(desde, "session_meta", id=CHAT, session_id=CHAT, cwd="/proyectos/tienda", source="cli",
                      timestamp="", originator="codex_cli_rs", cli_version="1.0.0"),
                linea(desde, "event_msg", type="task_started", turn_id="t1"),
                linea(desde, "response_item", type="message", role="user",
                      content=[{"type": "input_text", "text": "<environment_context>…</environment_context>"}]),
                linea(desde, "event_msg", type="user_message", message="Arreglá el carrito"), *mas]

    def monitor(self):
        return seguimiento.Monitor(carpeta=self.raiz / "nada", codex=self.raiz)

    def test_un_turno_en_curso(self):
        a = self.ahora - 60
        self.rollout(CHAT, self.chat(
            a, linea(a + 5, "response_item", type="function_call", name="update_plan", call_id="1", arguments=json.dumps(
                {"plan": [{"step": "x", "status": "completed"}, {"step": "y", "status": "in_progress"}]})),
            linea(a + 5, "response_item", type="function_call_output", call_id="1", output="ok"),
            linea(a + 6, "event_msg", **tokens(1000, 400, 50)),
            linea(a + 8, "response_item", type="function_call", name="shell", call_id="2", arguments="{}")))
        s, = self.monitor().actualizar(self.ahora)
        self.assertEqual((s["id"], s["agente"], s["proyecto"], s["titulo"]), (CHAT, "codex", "tienda", "Arreglá el carrito"))
        self.assertTrue(s["trabajando"])
        self.assertAlmostEqual(s["transcurrido"], 60, delta=1)
        self.assertEqual((s["tokens"], s["cache"], s["contexto"]), (650, 400, 1000))
        self.assertEqual((s["plan"], s["herramienta"]), ((1, 2), "shell"))

    def test_terminado_o_cortado(self):
        a = self.ahora - 60
        for final in ("task_complete", "turn_aborted"):
            self.rollout(CHAT, self.chat(a, linea(a + 30, "event_msg", type=final, turn_id="t1")))
            monitor = self.monitor()
            s, = monitor.actualizar(self.ahora)
            self.assertFalse(s["trabajando"], final)
            self.assertEqual([round(x["dur"]) for x in monitor.estimador.turnos], [30])

    def test_los_subagentes_cuentan_en_su_chat(self):
        a = self.ahora - 60
        self.rollout(CHAT, self.chat(a, linea(a + 6, "event_msg", **tokens(100, 0, 10))))
        self.rollout(HIJO, [linea(a + 9, "session_meta", id=HIJO, session_id=CHAT, parent_thread_id=CHAT, cwd="/x",
                                  source={"subagent": {"thread_spawn": {"parent_thread_id": CHAT, "depth": 1}}}),
                            linea(a + 9, "event_msg", type="task_started", turn_id="h"),
                            linea(a + 10, "event_msg", **tokens(20, 0, 5))])
        s, = self.monitor().actualizar(self.ahora)
        self.assertEqual((s["id"], s["agentes"], s["tokens"]), (CHAT, 1, 135))

    def test_una_sesion_vieja_que_se_retoma(self):
        """Sigue escribiendo en la carpeta del día que empezó."""
        self.rollout(CHAT, self.chat(self.ahora - 20), dia=self.ahora - 9 * 86400)
        monitor = self.monitor()
        self.assertEqual(len(monitor.actualizar(self.ahora)), 1)
        self.assertEqual(len(monitor.actualizar(self.ahora + 2)), 1)  # sin volver a recorrer todas las carpetas

    def test_el_titulo_que_le_puso_codex(self):
        self.rollout(CHAT, self.chat(self.ahora - 20))
        (self.raiz / "session_index.jsonl").write_text(
            json.dumps({"id": CHAT, "thread_name": "Viejo"}) + "\nroto\n"
            + json.dumps({"id": CHAT, "thread_name": "Carrito", "updated_at": ""}) + "\n", encoding="utf-8")
        self.assertEqual(self.monitor().actualizar(self.ahora)[0]["titulo"], "Carrito")

    def test_lineas_raras(self):
        self.rollout(CHAT, ["no es json\n", "[]\n", '{"type": "event_msg", "payload": 3}\n',
                            linea(self.ahora, "event_msg", type="token_count", info=None),
                            linea(self.ahora, "response_item", type="function_call", name="update_plan", arguments="{"),
                            *self.chat(self.ahora - 5)])
        self.assertEqual(self.monitor().actualizar(self.ahora)[0]["id"], CHAT)

    def test_sin_codex(self):
        self.assertEqual(seguimiento.Monitor(carpeta=self.raiz / "nada", codex=self.raiz / "nada").actualizar(), [])


class Cursor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        parche = mock.patch.object(agentes, "CARPETA_CURSOR", self.carpeta / "cursor")
        parche.start()
        self.addCleanup(parche.stop)

    def evento(self, nombre: str, **mas) -> dict:
        return {"conversation_id": "c-1", "generation_id": "g", "hook_event_name": nombre, "cursor_version": "4.1.0",
                "workspace_roots": ["/c:/proyectos/tienda"], "user_email": "x@y.z", "transcript_path": None, **mas}

    def test_los_nombres_de_claude_code(self):
        for nombre, esperado in (("stop", "Stop"), ("Stop", "Stop"), ("beforeSubmitPrompt", "UserPromptSubmit"),
                                 ("subagentStop", "SubagentStop")):
            e = agentes.normalizar(self.evento(nombre))
            self.assertEqual((e["hook_event_name"], e["agente"], e["session_id"], e["cwd"]),
                             (esperado, "cursor", "c-1", "c:/proyectos/tienda"))
        self.assertEqual(agentes.normalizar(self.evento("stop", status="error"))["hook_event_name"], "StopFailure")
        e = agentes.normalizar(self.evento("subagentStop", subagent_type="explore", summary="Listo"))
        self.assertEqual((e["agent_type"], e["last_assistant_message"]), ("explore", "Listo"))

    def test_claude_code_y_codex_quedan_igual(self):
        e = {"hook_event_name": "Stop", "session_id": "s", "cwd": "/x"}
        self.assertEqual(agentes.normalizar(e), {**e, "agente": "claude"})
        self.assertEqual(agentes.normalizar(e, "codex"), {**e, "agente": "codex"})
        self.assertEqual(agentes.normalizar({}), {})

    def test_la_ultima_respuesta_del_transcript(self):
        ruta = self.carpeta / "t.jsonl"
        ruta.write_text("\n".join(json.dumps(x) for x in (
            {"role": "user", "message": {"content": [{"type": "text", "text": "Hola"}]}},
            {"role": "assistant", "message": {"content": [{"type": "text", "text": "Quedó"}]}},
            {"role": "user", "message": {"content": [{"type": "text", "text": "Otra"}]}})), encoding="utf-8")
        self.assertEqual(agentes.normalizar(self.evento("stop", transcript_path=str(ruta)))["last_assistant_message"], "Quedó")

    def test_la_isla_sabe_si_trabaja(self):
        ahora = time.time()
        monitor = seguimiento.Monitor(carpeta=self.carpeta / "nada", codex=self.carpeta / "nada", cursor=agentes.CARPETA_CURSOR)
        agentes.anotar_cursor(agentes.normalizar(self.evento("beforeSubmitPrompt", prompt="Arreglá el   carrito")), ahora - 30)
        s, = monitor.actualizar(ahora)
        self.assertEqual((s["agente"], s["titulo"], s["proyecto"], s["trabajando"]), ("cursor", "Arreglá el carrito", "tienda", True))
        self.assertAlmostEqual(s["transcurrido"], 30, delta=1)
        agentes.anotar_cursor(agentes.normalizar(self.evento("stop", status="completed")), ahora - 5)
        self.assertFalse(monitor.actualizar(ahora)[0]["trabajando"])
        self.assertEqual(monitor.actualizar(ahora + seguimiento.ACTIVA + 60), [])
        guardado = (agentes.CARPETA_CURSOR / "c-1.json").read_text(encoding="utf-8")
        self.assertNotIn("x@y.z", guardado)  # el correo que manda Cursor no se guarda


class ElHook(unittest.TestCase):
    """mascota.py con lo que manda cada uno."""

    def correr(self, evento: dict, *args, **config) -> tuple[mock.Mock, mock.Mock]:
        completa = {**json.loads(json.dumps(m.CONFIG_DEFECTO)), **config}
        with mock.patch.object(m, "leer_evento", return_value=evento), \
                mock.patch.object(m, "cargar_config", return_value=completa), \
                mock.patch.object(m, "lanzar_ventana"), mock.patch.object(m, "responder_permiso") as permiso, \
                mock.patch.object(m.ventanas, "ventana_anfitriona", return_value=0), \
                mock.patch.object(m.ventanas, "pantalla_completa", return_value=False), \
                mock.patch("pedidos.isla_viva", return_value=True), mock.patch("pedidos.anotar_aviso") as aviso, \
                mock.patch.object(m.sys, "argv", ["mascota.py", *args]):
            m.main()
        return aviso, permiso

    def test_codex_termina(self):
        aviso, _ = self.correr({"hook_event_name": "Stop", "session_id": CHAT, "cwd": "/proyectos/tienda",
                                "last_assistant_message": "Listo"}, "--estado", "listo", "--agente", "codex")
        self.assertEqual(aviso.call_args.args[1]["titulo"], "Codex · tienda")
        self.assertTrue(agentes.visto("codex"))

    def test_codex_pide_permiso(self):
        pedido = {"hook_event_name": "PermissionRequest", "session_id": CHAT, "cwd": "/x", "tool_name": "Bash",
                  "tool_input": {"command": "git push"}}
        aviso, permiso = self.correr(pedido, "--estado", "permiso", "--agente", "codex")
        self.assertEqual(permiso.call_args.args[2]["etiqueta"], "git push")
        aviso.assert_not_called()
        # Con los permisos apagados en la isla, por lo menos avisa (Codex no tiene Notification).
        sin = {**m.CONFIG_DEFECTO["barra"], "permisos": False}
        aviso, permiso = self.correr(pedido, "--estado", "permiso", "--agente", "codex", barra=sin)
        permiso.assert_not_called()
        self.assertEqual(aviso.call_args.args[1]["estado"], "permiso")
        aviso, _ = self.correr(pedido, "--estado", "permiso", barra=sin)  # Claude Code ya manda el suyo
        aviso.assert_not_called()

    def test_los_archivos_de_un_parche(self):
        idiomas.usar("es")
        self.addCleanup(idiomas.usar, idiomas.actual())
        parche = "*** Begin Patch\n*** Update File: src/barra.py\n@@\n-a\n+b\n*** End Patch"
        self.assertEqual(pedidos.etiqueta("apply_patch", {"command": parche}), "Editar barra.py")
        dos = parche.replace("*** End", "*** Delete File: x/viejo.py\n*** End")
        self.assertEqual(pedidos.etiqueta("apply_patch", {"command": dos}), "Editar barra.py …")
        self.assertEqual(pedidos.etiqueta("apply_patch", {"command": "raro"}), "apply_patch")

    def test_claude_code_con_la_mascota_apagada(self):
        """Lo que trae una instalación nueva: el permiso va a la isla igual."""
        self.assertFalse(m.CONFIG_DEFECTO["mascota"])
        _, permiso = self.correr({"hook_event_name": "PermissionRequest", "session_id": "s", "cwd": "/x",
                                  "tool_name": "Bash", "tool_input": {"command": "git push"}}, "--estado", "permiso")
        self.assertIsNone(permiso.call_args.args[0])  # sin cartel de la mascota
        self.assertEqual(permiso.call_args.args[2]["etiqueta"], "git push")

    def test_cursor(self):
        evento = {"conversation_id": "c-2", "hook_event_name": "stop", "cursor_version": "4", "workspace_roots": ["/x/tienda"],
                  "status": "completed"}
        self.assertEqual(self.correr(evento, "--estado", "listo")[0].call_args.args[1]["titulo"], "Cursor · tienda")
        self.correr({**evento, "status": "aborted"}, "--estado", "listo")[0].assert_not_called()
        self.assertEqual(self.correr({**evento, "status": "error"}, "--estado", "listo")[0].call_args.args[1]["estado"], "error")


class HooksDeCodex(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name).resolve()  # (en macOS la carpeta temporal es un enlace)
        self.destino = self.raiz / "WaveMascot"
        self.destino.mkdir()
        entorno = mock.patch.dict(os.environ, {"CODEX_HOME": str(self.raiz / "codex")})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.ruta = self.raiz / "codex" / "hooks.json"

    def test_sin_codex_no_se_crea_nada(self):
        self.assertEqual(instalador.conectar_codex("exe", self.destino), (None, ""))
        self.assertFalse(self.ruta.parent.exists())

    def test_poner_y_sacar(self):
        self.ruta.parent.mkdir()
        anotado, texto = instalador.conectar_codex("exe", self.destino)
        self.assertIn("/hooks", texto)
        hooks = json.loads(self.ruta.read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(hooks), set(instalador.HOOKS_CODEX))
        self.assertIn("--agente codex", hooks["Stop"][0]["hooks"][0]["command"])
        self.assertTrue(instalador.codex_conectado("exe", self.destino))
        antes = self.ruta.stat().st_mtime_ns
        self.assertEqual(instalador.conectar_codex("exe", self.destino, anotado)[0], anotado)
        self.assertEqual(self.ruta.stat().st_mtime_ns, antes)  # si cambiara, Codex pediría aprobarlos de nuevo
        instalador.sacar_del_archivo(self.ruta, anotado, self.destino)
        self.assertFalse(self.ruta.exists())  # lo había creado el instalador

    def test_los_hooks_ajenos_se_respetan(self):
        self.ruta.parent.mkdir()
        mio = {"description": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo hola"}]}]}}
        self.ruta.write_text(json.dumps(mio), encoding="utf-8")
        anotado, _ = instalador.conectar_codex("exe", self.destino)
        self.assertEqual(len(json.loads(self.ruta.read_text(encoding="utf-8"))["hooks"]["Stop"]), 2)
        instalador.sacar_del_archivo(self.ruta, anotado, self.destino)
        self.assertEqual(json.loads(self.ruta.read_text(encoding="utf-8")), mio)


class CursorRaro(unittest.TestCase):
    def test_mensaje_de_texto_y_medio_emoji(self):
        with tempfile.TemporaryDirectory() as carpeta, mock.patch.object(agentes, "CARPETA_CURSOR", Path(carpeta) / "c"):
            transcript = Path(carpeta) / "t.jsonl"
            transcript.write_text('{"role": "assistant", "message": "Quedó"}\n', encoding="utf-8")
            self.assertEqual(agentes.ultimo_texto(transcript), "Quedó")
            agentes.anotar_cursor({"agente": "cursor", "hook_event_name": "UserPromptSubmit", "session_id": "x",
                                   "prompt": "hola \ud83d"})
            self.assertTrue(agentes.leer_cursor("x")["titulo"].startswith("hola"))
            for raro in ("5", "true", '{"content": 5}'):
                transcript.write_text(f'{{"role": "assistant", "message": {raro}}}\n', encoding="utf-8")
                self.assertEqual(agentes.ultimo_texto(transcript), "")
        evento = agentes.normalizar({"hook_event_name": "stop", "cursor_version": "2", "prompt": "hola \ud83d", "b": "🙂"})
        self.assertEqual((evento["prompt"], evento["b"]), ("hola ?", "🙂"))


if __name__ == "__main__":
    unittest.main()
