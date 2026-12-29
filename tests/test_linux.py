"""Pruebas de lo de Linux (ventanas_linux.py, ventana_ajustada.py y los .desktop): python -m unittest discover tests"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import instalador  # noqa: E402

LINUX = sys.platform.startswith("linux")
if LINUX:
    import ventanas  # noqa: E402
    import ventanas_linux as linux  # noqa: E402

ARBOL = {"id": 1, "type": "root", "nodes": [{"id": 2, "type": "output", "name": "eDP-1", "nodes": [
    {"id": 3, "type": "workspace", "fullscreen_mode": 1, "floating_nodes": [
        {"id": 7, "type": "floating_con", "pid": 70, "focused": False, "fullscreen_mode": 0}], "nodes": [
        {"id": 5, "type": "con", "pid": 50, "focused": True, "fullscreen_mode": 0},
        {"id": 6, "type": "con", "fullscreen_mode": 1, "nodes": [{"id": 8, "type": "con", "pid": 80}]}]}]}]}


class Servidor:
    """Un socket que contesta como un compositor: contestar(lo que llegó) -> bytes."""

    def __init__(self, ruta: str, contestar):
        self.pedidos = []
        self.s = socket.socket(socket.AF_UNIX)
        self.s.bind(ruta)
        self.s.listen()

        def atender():
            while True:
                try:
                    c, _ = self.s.accept()
                except OSError:
                    return
                with c:
                    pedido = c.recv(4096)
                    self.pedidos.append(pedido)
                    c.sendall(contestar(pedido))
        threading.Thread(target=atender, daemon=True).start()


@unittest.skipUnless(LINUX, "solo Linux")
class Escritorios(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)
        self.ruta = str(Path(self.carpeta.name) / "s")

    def servidor(self, contestar):
        s = Servidor(self.ruta, contestar)
        self.addCleanup(s.s.close)
        return s

    def test_sway(self):
        respuestas = {4: ARBOL, 0: [{"success": True}],
                      1: [{"output": "eDP-1", "visible": True, "rect": {"x": 0, "y": 30, "width": 1280, "height": 770}}],
                      3: [{"name": "eDP-1", "active": True, "rect": {"x": 0, "y": 0, "width": 1280, "height": 800}}]}

        def contestar(pedido):
            tipo = struct.unpack("=I", pedido[10:14])[0]
            datos = json.dumps(respuestas[tipo]).encode()
            return b"i3-ipc" + struct.pack("=II", len(datos), tipo) + datos
        s = self.servidor(contestar)
        sway = linux.Sway(self.ruta)
        lista = {v["id"]: v for v in sway.ventanas()}
        self.assertEqual(set(lista), {5, 7, 8})
        self.assertTrue(lista[5]["activa"])
        self.assertFalse(lista[5]["completa"])  # el fullscreen_mode del espacio de trabajo no cuenta
        self.assertTrue(lista[8]["completa"])   # el del contenedor de arriba, sí
        self.assertEqual(lista[7]["monitor"], "eDP-1")
        self.assertEqual(sway.margenes(), {"eDP-1": (1280, 800, 0, 30, 0, 0)})
        self.assertTrue(sway.enfocar(5))
        self.assertIn(b"[con_id=5] focus", s.pedidos[-1])

    def test_hyprland(self):
        clientes = [{"address": "0x5a10", "mapped": True, "pid": 50, "fullscreen": 1, "monitor": 0},
                    {"address": "0x5a20", "mapped": True, "pid": 60, "fullscreen": 2, "monitor": 0},
                    {"address": "0x5a30", "mapped": True, "pid": 70, "fullscreen": True, "monitor": 0},  # las viejas
                    {"address": "0x5a40", "mapped": False, "pid": 80, "fullscreen": 0, "monitor": 0}]
        monitores = [{"id": 0, "name": "DP-1", "width": 2560, "height": 1440, "scale": 2, "reserved": [0, 30, 0, 0]}]
        respuestas = {b"j/clients": clientes, b"j/monitors": monitores, b"j/activewindow": clientes[1]}
        en_lua = []

        def contestar(pedido):
            if pedido in respuestas:
                return json.dumps(respuestas[pedido]).encode()
            return b"ok" if (b"hl.dsp" in pedido) == bool(en_lua) else b"error"
        s = self.servidor(contestar)
        h = linux.Hyprland(self.ruta)
        lista = h.ventanas()
        self.assertEqual([(v["id"], v["activa"], v["completa"]) for v in lista],
                         [(0x5a10, False, False), (0x5a20, True, True), (0x5a30, False, True)])
        self.assertEqual(h.margenes(), {"DP-1": (1280, 720, 0, 30, 0, 0)})
        self.assertTrue(h.enfocar(0x5a10))
        self.assertEqual(s.pedidos[-1], b"/dispatch focuswindow address:0x5a10")
        en_lua.append(True)
        self.assertTrue(h.enfocar(0x5a10))
        self.assertIn(b"hl.dsp.focus", s.pedidos[-1])

    def test_kde_sin_el_icono_no_se_sabe_nada(self):
        with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": self.carpeta.name}):
            k = linux.KWin()
            self.assertEqual(k.ventanas(), [])
            ventana = {"pid": 5, "activa": True, "completa": False, "centro": [10, 20]}
            k.archivo().write_text(json.dumps({"proceso": os.getpid(), "ventanas": [ventana]}))
            self.assertEqual(k.ventanas(), [{**ventana, "id": 5, "monitor": ""}])
            muerto = subprocess.Popen(["true"])
            muerto.wait()
            k.archivo().write_text(json.dumps({"proceso": muerto.pid, "ventanas": [ventana]}))
            self.assertEqual(k.ventanas(), [])

    def test_anfitriona_elige_la_que_tiene_el_foco(self):
        """Una terminal con un solo proceso y varias ventanas: la activa; y el foco vale para todo el proceso."""
        lista = [{"id": 1, "pid": 50, "activa": False, "completa": False, "monitor": ""},
                 {"id": 2, "pid": 50, "activa": True, "completa": True, "monitor": ""},
                 {"id": 3, "pid": 60, "activa": False, "completa": False, "monitor": ""}]
        with mock.patch.object(linux, "_lista", lambda: lista), \
                mock.patch.object(linux, "ancestros_con_tmux", lambda: [99, 50, 60]):
            self.assertEqual(linux.anfitriona(), 2)
            self.assertTrue(linux.tiene_el_foco(1))
            self.assertFalse(linux.tiene_el_foco(3))
            self.assertTrue(linux.pantalla_completa())

    def test_un_compositor_trabado_no_frena_el_hook(self):
        with mock.patch.object(linux, "_lista", side_effect=TimeoutError()):
            self.assertEqual(ventanas.ventana_anfitriona(), 0)
            self.assertFalse(ventanas.pantalla_completa())

    def test_procesos(self):
        tabla = linux.procesos()
        self.assertEqual(tabla[os.getpid()][0], os.getppid())
        self.assertEqual(linux.cadena({5: (4, "a"), 4: (3, "b"), 3: (0, "c")}, 5), [4, 3])

    def test_qt_por_x11_aunque_el_entorno_diga_wayland(self):
        with mock.patch.dict(os.environ, {"QT_QPA_PLATFORM": "wayland"}):
            self.assertEqual(linux.argumentos_qt(), ["-platform", "xcb;wayland"])
        with mock.patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            self.assertEqual(linux.argumentos_qt(), [])
        with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": "", "QT_QPA_PLATFORM": ""}):
            self.assertTrue(linux.sin_pantalla())


@unittest.skipUnless(LINUX, "solo Linux")
class Instalacion(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())  # desinstalar se cambia de carpeta

    def test_desktop_con_caracteres_raros(self):
        """Lo que entiende GLib del .desktop tiene que ser la ruta tal cual."""
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "autostart" / "x.desktop"
            partes = ["/tmp/con espacio/50%/$HOME/py", '/tmp/co"milla/bandeja.py']
            with mock.patch.object(instalador, "lanzador", lambda *_: partes):
                instalador.crear_desktop(ruta, "fuente", Path("/tmp/con espacio"))
            linea = re.search(r"^Exec=(.*)$", ruta.read_text(), re.M).group(1)
            valor = linea.replace("\\\\", "\\")  # 1.º las barras del archivo; 2.º las comillas de Exec; 3.º los %%
            leidas = [re.sub(r"\\(.)", r"\1", p).replace("%%", "%") for p in re.findall(r'"((?:\\.|[^"\\])*)"', valor)]
            self.assertEqual(leidas, partes)
            self.assertTrue(instalador.apunta_a(ruta, Path("/tmp/con espacio")))
            self.assertFalse(instalador.apunta_a(ruta, Path("/tmp/con")))

    def test_configurar_y_desinstalar(self):
        with tempfile.TemporaryDirectory() as carpeta:
            casa = Path(carpeta)
            entorno = {"HOME": carpeta, "XDG_CONFIG_HOME": "", "XDG_DATA_HOME": "", "XDG_CURRENT_DESKTOP": "sway"}
            with mock.patch.dict(os.environ, entorno):
                destino = casa / "programa"
                destino.mkdir()
                instalador.configurar("fuente", destino, casa / ".claude")
                accesos = [casa / ".config/autostart/wavemascot.desktop",
                           casa / ".local/share/applications/wavemascot.desktop"]
                self.assertTrue(all(a.exists() for a in accesos))
                instalador.desinstalar(destino, casa / ".claude")
                self.assertFalse(any(a.exists() for a in accesos))
                self.assertFalse(destino.exists())

    def test_sin_extension_se_recuerda(self):
        with tempfile.TemporaryDirectory() as carpeta:
            casa = Path(carpeta)
            entorno = {"HOME": carpeta, "XDG_CONFIG_HOME": "", "XDG_DATA_HOME": "", "XDG_CURRENT_DESKTOP": "ubuntu:GNOME"}
            with mock.patch.dict(os.environ, entorno), mock.patch.object(instalador, "activar_extension", lambda _: True):
                destino = casa / "programa"
                shutil.copytree(Path(instalador.__file__).parent / "gnome", destino / "gnome")
                instalador.configurar("fuente", destino, casa / ".claude")
                self.assertTrue(instalador.extension_gnome().exists())
                instalador.configurar("fuente", destino, casa / ".claude", sin_extension=True)
                self.assertFalse(instalador.extension_gnome().exists())
                instalador.configurar("fuente", destino, casa / ".claude")  # actualizar no la vuelve a poner
                self.assertFalse(instalador.extension_gnome().exists())

    def test_la_extension_no_toca_las_otras(self):
        guardado = ["['otra@x', 'mas@y']"]

        def gsettings(cmd, **_):
            if cmd[1] == "set":
                guardado.append(cmd[-1])
            return mock.Mock(stdout=guardado[-1])
        with mock.patch.object(instalador.subprocess, "run", gsettings):
            self.assertTrue(instalador.activar_extension(True))
            self.assertEqual(json.loads(guardado[-1]), ["otra@x", "mas@y", instalador.EXTENSION])
            self.assertTrue(instalador.activar_extension(False))
            self.assertEqual(json.loads(guardado[-1]), ["otra@x", "mas@y"])
            guardado.append("@as []")
            self.assertTrue(instalador.activar_extension(True))
            self.assertEqual(json.loads(guardado[-1]), [instalador.EXTENSION])

    def test_se_instalan_todos_los_modulos(self):
        """Un módulo que falta en las listas deja rota la instalación desde el código."""
        raiz = Path(__file__).resolve().parent.parent
        modulos = {p.name for p in raiz.glob("*.py")} - {"principal.py"}
        self.assertEqual(modulos - set(instalador.ARCHIVOS_FUENTE), set())
        for archivo, de_mas in (("install.sh", set()), ("install.ps1", {"ventanas_linux.py"})):
            texto = (raiz / archivo).read_text(encoding="utf-8-sig")
            self.assertEqual({x for x in modulos if not re.search(rf"\b{re.escape(x)}", texto)} - de_mas, set(), archivo)


class Ajustada(unittest.TestCase):
    def test_las_coordenadas_siguen_siendo_las_de_la_ventana_grande(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF
        from PyQt6.QtWidgets import QApplication, QWidget

        from ventana_ajustada import VentanaAjustada

        class Ventana(VentanaAjustada, QWidget):
            pass
        app = QApplication.instance() or QApplication([])
        v = Ventana()
        v.setGeometry(100, 50, 500, 600)
        v.recortar(QRectF(1, 1, 5, 5))  # sin activar no hace nada
        self.assertEqual(QWidget.geometry(v), QRect(100, 50, 500, 600))
        v.activar_recorte()
        v.recortar(QRectF(200, 0, 100, 40))
        self.assertEqual(QWidget.geometry(v), QRect(300, 50, 100, 40))
        self.assertEqual((v.x(), v.y(), v.width(), v.height()), (100, 50, 500, 600))
        self.assertEqual(v.desfase(), QPointF(200, 0))
        self.assertEqual(v.mapFromGlobal(QPoint(310, 60)), QPoint(210, 10))
        self.assertEqual(v.mapToGlobal(QPointF(210, 10)), QPointF(310, 60))
        v.move(QPoint(0, 0))
        self.assertEqual(QWidget.geometry(v), QRect(200, 0, 100, 40))
        v.recortar(None)
        self.assertEqual(QWidget.geometry(v), QRect(0, 0, 500, 600))
        v.deleteLater()
        del app


if __name__ == "__main__":
    unittest.main()
