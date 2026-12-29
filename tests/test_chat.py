"""Ir al chat exacto: qué enlace sale de cada sesión, que nada raro se abra y a dónde llevan los clics de la isla."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mascota as m  # noqa: E402
import ventanas  # noqa: E402

LOCAL = "local_02ff5061-c57d-4bcf-a695-25f933e1f050"
UUID = "1659015c-9722-4ee6-a332-66392f4211a2"


class Enlaces(unittest.TestCase):
    def test_enlaces(self):
        self.assertEqual(ventanas.enlace_de_chat(f"claude:{LOCAL}"), f"claude://claude.ai/epitaxy/{LOCAL}")
        self.assertEqual(ventanas.enlace_de_chat(f"vscode:{UUID}"),
                         f"vscode://anthropic.claude-code/open?session={UUID}")
        for raro in ("", None, 7, "claude:", LOCAL, "claude:local_a/../../new?q=x", "claude:local_a b", f"claude:{LOCAL}\n",
                     "vscode:x", "file:C:/x.exe", f"otro:{UUID}"):
            self.assertEqual(ventanas.enlace_de_chat(raro), "", raro)

    def test_de_donde_sale(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_HOST_SESSION_ID": LOCAL}):
            self.assertEqual(ventanas.chat_anfitrion(UUID), f"claude:{LOCAL}")
        limpio = {c: v for c, v in os.environ.items() if not c.startswith("CLAUDE_CODE")}
        with mock.patch.dict(os.environ, limpio, clear=True):
            self.assertEqual(ventanas.chat_anfitrion(UUID), "")  # una terminal
            os.environ["CLAUDE_CODE_ENTRYPOINT"] = "claude-vscode"
            for programa, chat in (("code.exe", f"vscode:{UUID}"), ("cursor.exe", "")):
                with mock.patch.object(ventanas, "ES_WINDOWS", True), \
                        mock.patch.object(ventanas, "ancestros", lambda: [5]), \
                        mock.patch.object(ventanas, "procesos", lambda p=programa: {5: (1, p)}):
                    self.assertEqual(ventanas.chat_anfitrion(UUID), chat)


class Ir(unittest.TestCase):
    def ir(self, ventana, chat, trajo=True, abiertas=1):
        abiertos = []
        with mock.patch.object(ventanas, "enfocar", lambda h: bool(h) and trajo), \
                mock.patch.object(ventanas, "_abrir_enlace", abiertos.append), \
                mock.patch.object(ventanas, "pid_de_ventana", lambda h: 9), \
                mock.patch.object(ventanas, "ventanas_principales", lambda: [(i, 9) for i in range(abiertas)]), \
                mock.patch.object(ventanas.threading, "Thread", HiloYa):
            return ventanas.ir_al_chat(ventana, chat), abiertos

    def test_ir(self):
        claude, vscode = f"claude:{LOCAL}", f"vscode:{UUID}"
        enlace = [ventanas.enlace_de_chat(claude)]
        self.assertEqual(self.ir(1, claude), (True, enlace))
        self.assertEqual(self.ir(0, claude), (True, enlace))  # la app con la ventana cerrada
        self.assertEqual(self.ir(1, ""), (True, []))  # una terminal: solo la ventana
        self.assertEqual(self.ir(0, ""), (False, []))
        self.assertEqual(self.ir(1, vscode), (True, [ventanas.enlace_de_chat(vscode)]))
        self.assertEqual(self.ir(1, vscode, abiertas=2), (True, []))  # no se sabe a cuál caería
        self.assertEqual(self.ir(1, vscode, trajo=False), (False, []))


class HiloYa:
    def __init__(self, target, args, daemon):
        self.start = lambda: target(*args)


class Anotado(unittest.TestCase):
    def setUp(self):
        self.original, m.SESIONES = m.SESIONES, Path(tempfile.mkdtemp())
        self.addCleanup(lambda: setattr(m, "SESIONES", self.original))

    def test_se_anota_y_se_lee(self):
        import barra
        m.registrar_inicio({"session_id": UUID}, 0, f"claude:{LOCAL}")
        self.assertEqual(barra.chat_de(UUID), f"claude:{LOCAL}")
        archivo = m.SESIONES / "vieja.json"
        archivo.write_text(json.dumps({"inicio": 5.0, "ventana": 3}), encoding="utf-8")
        self.assertEqual(barra.chat_de("vieja"), "")
        m.anotar_chat({"session_id": "vieja"}, f"claude:{LOCAL}")
        self.assertEqual(json.loads(archivo.read_text(encoding="utf-8")),
                         {"inicio": 5.0, "ventana": 3, "chat": f"claude:{LOCAL}"})
        for nombre, texto in (("rota", "{"), ("lista", "[]"), ("rara", '{"chat": "file:x"}'), ("num", '{"chat": 4}')):
            (m.SESIONES / f"{nombre}.json").write_text(texto, encoding="utf-8")
            m.anotar_chat({"session_id": nombre}, "")
            self.assertEqual(barra.chat_de(nombre), "", nombre)
        self.assertEqual(barra.chat_de("no-existe"), "")


class Clics(unittest.TestCase):
    """Los clics de la isla, con la isla de verdad (sin pantalla)."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_sesion_y_aviso(self):
        import barra
        import seguimiento
        from PyQt6.QtCore import QPointF
        isla = barra.Barra(seguimiento.Monitor(None, Path(tempfile.mkdtemp())), leer=False, desenfocar=False)
        self.addCleanup(isla.close)
        idos = []
        with mock.patch.object(barra.ventanas, "ir_al_chat", lambda v, c="": idos.append((v, c)) or True):
            isla.sesiones = [{"id": "a", "ventana": 0, "chat_abierto": f"claude:{LOCAL}", "trabajando": False, "agentes": 0},
                             {"id": "b", "ventana": 4, "chat_abierto": "", "trabajando": False, "agentes": 0},
                             {"id": "c", "ventana": 0, "chat_abierto": "", "trabajando": False, "agentes": 0}]
            for cual in "abc":
                isla.abierta = True
                isla.clic(("sesion", cual), QPointF(5, 5))
            self.assertEqual(idos, [(0, f"claude:{LOCAL}"), (4, "")])
            idos.clear()
            isla.encolar_aviso({"estado": "listo", "ventana": 8, "chat_abierto": f"claude:{LOCAL}", "sesion": "a"})
            isla.mostrar_aviso(isla.avisos_cola.pop())
            isla.clic(("aviso", isla.aviso["_clave"]), QPointF(5, 5))
            self.assertEqual(idos, [(8, f"claude:{LOCAL}")])


if __name__ == "__main__":
    unittest.main()
