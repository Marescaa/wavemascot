"""Prueba WaveMascot en un escritorio de Linux de verdad, sin pantalla: abre el compositor, dos terminales y la isla, y
la usa con el mouse. No es parte de `unittest discover`: necesita el escritorio instalado y WaveMascot instalado con
install.sh. Lo corre .github/workflows/linux.yml, y a mano:

    python3 tests/escritorios/probar.py sway

Escritorios: sway, labwc, hyprland, kwin, gnome, cinnamon, xfce (X11). Las capturas y los registros quedan en
/tmp/escritorio-NOMBRE. Quién tiene el foco lo dicen las terminales, no WaveMascot: así una lista de ventanas mal leída
no se tapa a sí misma.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

ANCHO, ALTO = 1280, 800
APP = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "WaveMascot"
PYTHON = APP / "venv" / "bin" / "python"
DATOS = Path.home() / ".wavemascot"
# Los que le cuentan a WaveMascot qué ventana tiene el foco. En los demás solo tiene que andar lo que no depende de eso.
SABEN_EL_FOCO = ("sway", "hyprland", "kwin", "gnome", "xfce")
XDG = {"sway": "sway", "labwc": "labwc:wlroots", "hyprland": "Hyprland", "kwin": "KDE", "gnome": "GNOME",
       "cinnamon": "X-Cinnamon", "xfce": "XFCE"}


def esperar(que, segundos: float = 10, cada: float = 0.1):
    """Lo que devuelva que() en cuanto sea verdadero, o lo último que devolvió."""
    fin = time.monotonic() + segundos
    while not (valor := que()) and time.monotonic() < fin:
        time.sleep(cada)
    return valor


# --- el mouse --------------------------------------------------------------------------

class Mouse:
    """Como uno de verdad: llega deslizándose y frena. (Si a una ventana de XWayland le llega un solo movimiento antes
    del clic, X11 aprieta el botón en una posición vieja.)"""

    x, y = 0.0, 0.0

    def mover(self, x: float, y: float) -> None:
        raise NotImplementedError

    def boton(self, apretado: bool) -> None:
        raise NotImplementedError

    def ir(self, x: float, y: float, pasos: int = 30) -> None:
        x0, y0 = self.x, self.y
        for i in range(1, pasos + 1):
            k = 1 - (1 - i / pasos) ** 2
            self.x, self.y = x0 + (x - x0) * k, y0 + (y - y0) * k
            self.mover(self.x, self.y)
            time.sleep(0.01)
        time.sleep(0.25)
        # Una mano nunca está del todo quieta. Importa: si la isla cambia de tamaño justo con el último movimiento,
        # Sway cree por un instante que el mouse salió, y recién se corrige cuando se vuelve a mover.
        for dx in (1, 0):
            self.mover(x + dx, y)
            time.sleep(0.03)

    def clic(self, x: float, y: float) -> None:
        self.ir(x, y)
        self.boton(True)
        time.sleep(0.08)
        self.boton(False)
        time.sleep(0.5)

    def arrastrar(self, x: float, y: float) -> None:
        self.boton(True)
        time.sleep(0.15)
        self.ir(x, y, 50)
        self.boton(False)
        time.sleep(1)


class MouseWayland(Mouse):
    """Por el protocolo de Wayland, sin bibliotecas: el mouse virtual de wlroots o el de KWin."""

    def __init__(self, kwin: bool = False):
        self.kwin = kwin
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"]))
        self.pedir(1, 1, struct.pack("<I", 2))  # wl_display.get_registry
        self.pedir(1, 0, struct.pack("<I", 3))  # wl_display.sync
        globales, datos, listo = {}, b"", False
        while not listo:
            datos += self.s.recv(65536)
            while len(datos) >= 8:
                objeto, largo = struct.unpack("<II", datos[:8])
                largo >>= 16
                if len(datos) < largo:
                    break
                cuerpo, datos = datos[8:largo], datos[largo:]
                if objeto == 2:
                    nombre, n = struct.unpack("<II", cuerpo[:8])
                    globales[cuerpo[8:8 + n - 1].decode()] = nombre
                listo = listo or objeto == 3
        interfaz, version = ("org_kde_kwin_fake_input", 4) if kwin else ("zwlr_virtual_pointer_manager_v1", 1)
        self.pedir(2, 0, struct.pack("<I", globales[interfaz]) + self.texto(interfaz) + struct.pack("<II", version, 4))
        if kwin:
            self.pedir(4, 0, self.texto("prueba") + self.texto("prueba"))  # authenticate
        else:
            self.pedir(4, 0, struct.pack("<II", 0, 5))  # create_virtual_pointer

    @staticmethod
    def texto(t: str) -> bytes:
        datos = t.encode() + b"\0"
        return struct.pack("<I", len(datos)) + datos + b"\0" * (-len(datos) % 4)

    def pedir(self, objeto: int, cual: int, datos: bytes = b"") -> None:
        self.s.sendall(struct.pack("<II", objeto, (8 + len(datos)) << 16 | cual) + datos)

    @staticmethod
    def hora() -> int:
        return int(time.monotonic() * 1000) & 0xffffffff

    def mover(self, x: float, y: float) -> None:
        if self.kwin:
            self.pedir(4, 9, struct.pack("<ii", int(x * 256), int(y * 256)))  # pointer_motion_absolute
        else:
            self.pedir(5, 1, struct.pack("<IIIII", self.hora(), int(x), int(y), ANCHO, ALTO))
            self.pedir(5, 4)

    def boton(self, apretado: bool) -> None:
        if self.kwin:
            self.pedir(4, 2, struct.pack("<II", 0x110, apretado))
        else:
            self.pedir(5, 2, struct.pack("<III", self.hora(), 0x110, apretado))
            self.pedir(5, 4)


class MouseGnome(Mouse):
    """Con un dispositivo virtual adentro de GNOME Shell (--unsafe-mode deja usar Eval)."""

    def ir(self, x: float, y: float, pasos: int = 12) -> None:
        super().ir(x, y, min(pasos, 20))  # (cada paso es una llamada por D-Bus)

    def js(self, codigo: str) -> str:
        return subprocess.run(
            ["gdbus", "call", "--session", "-d", "org.gnome.Shell", "-o", "/org/gnome/Shell", "-m",
             "org.gnome.Shell.Eval",
             "globalThis._asiento ??= (global.stage.get_context?.().get_backend() ?? "
             "imports.gi.Clutter.get_default_backend()).get_default_seat();"
             "globalThis._raton ??= _asiento.create_virtual_device(imports.gi.Clutter.InputDeviceType.POINTER_DEVICE);"
             # sin un teclado, las terminales no se enteran del foco
             "globalThis._teclado ??= _asiento.create_virtual_device(imports.gi.Clutter.InputDeviceType.KEYBOARD_DEVICE);"
             f"const ahora = imports.gi.GLib.get_monotonic_time(); {codigo}"],
            capture_output=True, text=True, timeout=10).stdout

    def mover(self, x: float, y: float) -> None:
        self.js(f"_raton.notify_absolute_motion(ahora, {x}, {y})")

    def boton(self, apretado: bool) -> None:
        self.js(f"_raton.notify_button(ahora, 1, {int(apretado)})")


class MouseX11(Mouse):
    def __init__(self, pantalla: str):
        self.entorno = {**os.environ, "DISPLAY": pantalla}

    def xdotool(self, *args) -> None:
        subprocess.run(["xdotool", *map(str, args)], env=self.entorno, check=True)

    def mover(self, x: float, y: float) -> None:
        self.xdotool("mousemove", int(x), int(y))

    def boton(self, apretado: bool) -> None:
        self.xdotool("mousedown" if apretado else "mouseup", 1)


# --- la prueba -------------------------------------------------------------------------

class Prueba:
    def __init__(self, nombre: str):
        self.nombre = nombre
        self.carpeta = Path("/tmp") / f"escritorio-{nombre}"
        shutil.rmtree(self.carpeta, ignore_errors=True)
        self.carpeta.mkdir(parents=True)
        self.abiertos: list[subprocess.Popen] = []
        self.fallas: list[str] = []

    def abrir(self, args: list, registro: str, **entorno) -> subprocess.Popen:
        p = subprocess.Popen([str(a) for a in args], env={**os.environ, **entorno}, stdin=subprocess.DEVNULL,
                             stdout=open(self.carpeta / f"{registro}.log", "ab"), stderr=subprocess.STDOUT)
        self.abiertos.append(p)
        return p

    def cerrar(self) -> None:
        for p in reversed(self.abiertos):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(4)
                except subprocess.TimeoutExpired:
                    p.kill()

    def revisar(self, que: str, bien, detalle="") -> None:
        print(f"  {'ok   ' if bien else 'FALLA'} {que}" + (f"  ({detalle})" if detalle and not bien else ""), flush=True)
        if not bien:
            self.fallas.append(que)

    # --- el escritorio ---

    def compositor(self) -> None:
        """Lo abre y deja en os.environ lo que hereda una app de esa sesión."""
        propio = self.carpeta / "config"
        base = {"XDG_CURRENT_DESKTOP": XDG[self.nombre],
                "XDG_SESSION_TYPE": "x11" if self.nombre == "xfce" else "wayland"}
        for variable in ("DISPLAY", "WAYLAND_DISPLAY", "SWAYSOCK", "HYPRLAND_INSTANCE_SIGNATURE", "QT_QPA_PLATFORM"):
            os.environ.pop(variable, None)
        os.environ.update(base)
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        desde = time.time() - 1

        def nuevos(carpeta: Path, patron: str) -> list[Path]:
            """Los sockets de este compositor, no los que dejó uno anterior."""
            return sorted(s for s in carpeta.glob(patron) if s.suffix != ".lock" and s.name != "X77"
                          and s.stat().st_ctime > desde)

        wlroots = {"WLR_BACKENDS": "headless", "WLR_LIBINPUT_NO_DEVICES": "1", "WLR_RENDERER": "pixman"}
        if self.nombre == "sway":
            # (sin que el foco siga al mouse: si no, pasar por arriba de la terminal alcanzaría para traerla)
            propio.write_text(f"xwayland force\nfocus_follows_mouse no\noutput HEADLESS-1 resolution {ANCHO}x{ALTO} position 0 0\n"
                              "bar {\n position top\n height 30\n}\n")
            p = self.abrir(["sway", "-c", propio], "compositor", **wlroots)
        elif self.nombre == "labwc":
            propio.mkdir()
            (propio / "rc.xml").write_text("<labwc_config/>\n")
            p = self.abrir(["labwc", "-C", propio], "compositor", **wlroots)
        elif self.nombre == "hyprland":
            propio.write_text(f"monitor=,{ANCHO}x{ALTO}@60,0x0,1\nanimations {{\n enabled=false\n}}\n"
                              "input {\n follow_mouse=0\n}\ndebug {\n disable_logs=false\n}\n")
            p = self.abrir(["Hyprland", "-c", propio], "compositor")
        elif self.nombre == "kwin":
            p = self.abrir(["kwin_wayland", "--virtual", "--xwayland", "--width", ANCHO, "--height", ALTO],
                           "compositor", KWIN_COMPOSE="Q", KWIN_WAYLAND_NO_PERMISSION_CHECKS="1")
        elif self.nombre == "gnome":
            subprocess.run(["gsettings", "set", "org.gnome.shell", "welcome-dialog-last-shown-version", "999"])
            # El mouse arranca en 0,0: sin esto, a veces abre la vista general, que tapa todo.
            subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "enable-hot-corners", "false"])
            p = self.abrir(["gnome-shell", "--headless", "--unsafe-mode", "--virtual-monitor", f"{ANCHO}x{ALTO}"],
                           "compositor")
        else:  # cinnamon va adentro de un X11 invisible; xfce es X11
            self.abrir(["Xvfb", ":77", "-screen", "0", f"{ANCHO}x{ALTO}x24"], "xvfb")
            esperar(Path("/tmp/.X11-unix/X77").exists)
            if self.nombre == "xfce":
                self.abrir(["xfwm4", "--compositor=on"], "compositor", DISPLAY=":77")
                time.sleep(2)
                os.environ["DISPLAY"] = ":77"
                self.mouse = MouseX11(":77")
                return
            p = self.abrir(["cinnamon", "--wayland", "--nested"], "compositor", DISPLAY=":77",
                           MUFFIN_DEBUG_DUMMY_MODE_SPECS=f"{ANCHO}x{ALTO}")

        nuevo = esperar(lambda: nuevos(runtime, "wayland-*"), 30)
        x = esperar(lambda: nuevos(Path("/tmp/.X11-unix"), "X*"), 20)
        if not nuevo or not x or p.poll() is not None:
            sys.exit(f"{self.nombre} no abrió: mirá {self.carpeta}/compositor.log")
        os.environ["WAYLAND_DISPLAY"] = nuevo[0].name
        os.environ["DISPLAY"] = f":{x[0].name[1:]}"
        for permiso in nuevos(runtime, ".mutter-Xwaylandauth*") + nuevos(runtime, "xauth_*"):  # GNOME, KWin
            os.environ["XAUTHORITY"] = str(permiso)
        if self.nombre == "sway":
            os.environ["SWAYSOCK"] = str(esperar(lambda: next(runtime.glob(f"sway-ipc.*.{p.pid}.sock"), None)))
        elif self.nombre == "hyprland":
            os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = esperar(
                lambda: next((s.parent.name for s in nuevos(runtime, "hypr/*/.socket.sock")), None))
        time.sleep(4)
        if self.nombre == "gnome":
            self.mouse = MouseGnome()
            if not esperar(lambda: self.mouse.js("!Main.layoutManager._startingUp").startswith("(true, 'true'"), 30):
                sys.exit("GNOME no terminó de arrancar")
            self.mouse.js("Main.overview.hide(); _teclado.notify_keyval(ahora, 0xffe1, 1); "
                          "_teclado.notify_keyval(ahora, 0xffe1, 0); 1")  # Shift: el teclado aparece al usarlo
            time.sleep(1)
        elif self.nombre == "cinnamon":
            self.mouse = MouseX11(":77")
            self.mouse.clic(1100, 600)  # adentro de otro X11, el primer contacto le llega en una posición vieja
        else:
            if self.nombre == "labwc":  # arranca en 1280x720
                subprocess.run(["wlr-randr", "--output", "HEADLESS-1", "--custom-mode", f"{ANCHO}x{ALTO}"], check=True)
            self.mouse = MouseWayland(kwin=self.nombre == "kwin")
            if self.nombre != "kwin":  # sin un teclado, wlroots no le da el foco a nadie: uno virtual, que no escribe nada
                self.abrir(["wtype", "-s", 3_600_000, ""], "teclado")
                time.sleep(0.5)

    def captura(self, nombre: str) -> None:
        archivo = self.carpeta / f"{nombre}.png"
        if self.nombre in ("sway", "labwc", "hyprland"):
            orden = ["grim", archivo]
        elif self.nombre == "gnome":
            orden = ["gdbus", "call", "--session", "-d", "org.gnome.Shell.Screenshot", "-o",
                     "/org/gnome/Shell/Screenshot", "-m", "org.gnome.Shell.Screenshot.Screenshot", "true", "false",
                     archivo]
        elif self.nombre in ("cinnamon", "xfce"):
            orden = ["import", "-display", ":77", "-window", "root", archivo]
        else:
            return
        subprocess.run([str(o) for o in orden], capture_output=True, timeout=15)

    # --- las ventanas ---

    def terminal(self, nombre: str, *opciones: str, antes: str = "") -> subprocess.Popen:
        """Una terminal que anota cuándo gana y pierde el foco (ESC [ I y ESC [ O) y los clics (ESC [ M)."""
        anota = self.carpeta / f"foco-{nombre}"
        guion = f"stty raw -echo; printf '\\033[?1004h\\033[?1000h'; {antes} cat > {anota}"
        if self.nombre == "xfce":
            return self.abrir(["xterm", "-T", nombre, *opciones, "-e", "bash", "-c", guion], nombre)
        return self.abrir(["foot", "-T", nombre, *opciones, "bash", "-c", guion], nombre)

    def con_foco(self, nombre: str) -> bool:
        if self.nombre == "xfce":  # xterm puede recibir el foco antes de empezar a anotarlo: se le pregunta a X11
            r = subprocess.run(["xdotool", "getwindowfocus", "getwindowname"], capture_output=True, text=True)
            return r.stdout.strip() == nombre
        try:
            visto = re.findall(rb"\x1b\[([IO])", (self.carpeta / f"foco-{nombre}").read_bytes())
        except OSError:
            return False
        return bool(visto) and visto[-1] == b"I"

    def isla(self) -> dict | None:
        """Dónde está la ventana de la isla en X11, y si se ve."""
        r = subprocess.run(["xwininfo", "-name", "WaveMascot"], capture_output=True, text=True)
        if r.returncode:
            return None
        numero = {c: int(re.search(rf"{c}:\s+(-?\d+)", r.stdout)[1])
                  for c in ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")}
        x, y, ancho, alto = numero.values()
        return {"x": x, "y": y, "ancho": ancho, "alto": alto, "se_ve": "IsViewable" in r.stdout}

    def registro(self) -> str:
        try:
            return (DATOS / "mascota.log").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    def hook(self, estado: str, evento: dict, salida: str = "/dev/null") -> str:
        datos = self.carpeta / f"{estado}.json"
        datos.write_text(json.dumps({"session_id": "prueba", "cwd": "/tmp/demo", **evento}))
        return f"{PYTHON} {APP / 'mascota.py'} --estado {estado} < {datos} > {salida} 2>&1;"

    # --- qué se prueba ---

    def correr(self) -> int:
        print(f"{self.nombre}:", flush=True)
        self.compositor()
        sabe = self.nombre in SABEN_EL_FOCO
        shutil.rmtree(DATOS / "sesiones", ignore_errors=True)
        (DATOS / "mascota.log").unlink(missing_ok=True)
        DATOS.mkdir(exist_ok=True)
        (DATOS / "config.json").write_text(json.dumps({"barra": {"esconder_sin_chats": False}, "idioma": "en",
                                                       "actualizaciones": {"buscar": False}}))
        icono = self.abrir([PYTHON, APP / "bandeja.py"], "bandeja")
        isla = esperar(lambda: (i := self.isla()) and i["se_ve"] and i, 25)
        self.revisar("la isla aparece por X11", isla, "no hay una ventana WaveMascot")
        if not isla:
            return 1
        time.sleep(1.5)
        isla = self.isla()
        medio = isla["x"] + isla["ancho"] / 2
        self.revisar("la isla está arriba y al medio", abs(medio - ANCHO / 2) <= 2 and isla["y"] < 60, isla)
        arriba = isla["y"] + 22

        decision = self.carpeta / "decision"
        permiso = self.hook("permiso", {"hook_event_name": "PermissionRequest", "tool_name": "Bash",
                                        "tool_input": {"command": "npm install && npm test"}}, str(decision))
        pensando = self.hook("pensando", {"hook_event_name": "UserPromptSubmit"})
        self.terminal("claude", antes=f"( {pensando} sleep 3; {permiso} ) &")
        esperar(lambda: self.con_foco("claude"), 8)
        self.revisar("la terminal de Claude tiene el foco", self.con_foco("claude"))
        time.sleep(1.5)
        self.terminal("otra")
        esperar(lambda: self.con_foco("otra"), 8)
        self.revisar("otra terminal toma el foco", self.con_foco("otra") and not self.con_foco("claude"))
        esperar(lambda: "permiso: lo muestra la Dynamic Island" in self.registro(), 12)
        time.sleep(1)
        self.captura("1-permiso")
        self.revisar("el pedido de permiso sale en la isla",
                     "permiso: lo muestra la Dynamic Island" in self.registro(), self.registro()[-400:])
        self.mouse.ir(medio, 600)  # (de entrada está en la esquina, que en algunos escritorios hace cosas)
        if sabe:
            self.mouse.ir(medio - 90, arriba)
            self.mouse.clic(medio - 80, arriba)
            esperar(lambda: self.con_foco("claude"), 3)
            self.revisar("tocar el pedido trae la terminal de Claude", self.con_foco("claude"))
        self.mouse.clic(medio + 100, arriba)
        esperar(lambda: decision.exists() and decision.read_text().strip(), 5)
        dicho = decision.read_text() if decision.exists() else ""
        self.revisar("Allow vuelve a Claude Code", '"allow"' in dicho, dicho or "sin respuesta")
        self.captura("2-allow")

        # La isla tiene que correrse con el mouse y pegarse al borde.
        self.mouse.ir(medio, 600)
        time.sleep(2.5)
        self.mouse.ir(medio, arriba)
        self.mouse.arrastrar(ANCHO - 20, 420)
        self.revisar("arrastrarla la pega al otro borde", "soltada: derecha" in self.registro())
        self.captura("3-derecha")
        i = self.isla()  # (un panel abajo corre el medio del borde)
        self.mouse.ir(ANCHO - 90, i["y"] + i["alto"] / 2)
        self.mouse.arrastrar(ANCHO / 2, 20)
        self.revisar("y vuelve arriba", re.search(r"soltada: arriba [^\n]*\n(?!.*soltada)", self.registro() + "\n", re.S))
        self.mouse.ir(300, 650)
        time.sleep(2)

        # Lo vacío de abajo de la isla no se come el clic: le llega a la ventana de atrás.
        tapa = self.terminal("tapa", *(["-geometry", "200x55+0+20"] if self.nombre == "xfce" else ["--maximized"]))
        esperar(lambda: self.con_foco("tapa"), 8)
        if self.nombre == "hyprland":  # (acomoda las ventanas en mosaico, aunque pidan abrirse maximizadas)
            subprocess.run(["hyprctl", "dispatch", "fullscreen", "1"], check=True)
        time.sleep(1)
        self.captura("4-tapa")
        anotado = self.carpeta / "foco-tapa"
        antes = anotado.read_bytes().count(b"\x1b[M")
        self.mouse.clic(medio, arriba + 150)
        self.revisar("el clic pasa por lo vacío de la isla", anotado.read_bytes().count(b"\x1b[M") > antes)
        se_ve = (self.isla() or {}).get("se_ve")
        tapa.terminate()
        tapa.wait(5)
        self.revisar("una ventana maximizada no esconde la isla", se_ve)

        completa = self.terminal("completa", *(["-fullscreen"] if self.nombre == "xfce" else ["--fullscreen"]))
        esperar(lambda: self.con_foco("completa"), 8)
        if sabe:
            oculta = esperar(lambda: not (self.isla() or {}).get("se_ve"), 6)
            self.revisar("se esconde con una app en pantalla completa", oculta)
        self.captura("5-completa")
        completa.terminate()
        completa.wait(5)
        self.revisar("y después está", esperar(lambda: (self.isla() or {}).get("se_ve"), 6))
        time.sleep(1.5)
        i = self.isla() or {}
        self.revisar("vuelve cerrada", self.nombre in ("kwin", "gnome", "xfce") or i.get("ancho", 999) < 320, i)

        # El cartel de la mascota, y los ajustes (que van por Wayland).
        aviso = self.hook("listo", {"hook_event_name": "Stop", "last_assistant_message": "All tests pass now."})
        subprocess.run(["bash", "-c", aviso.replace("--estado listo", "--estado listo --forzar --duracion 3")], timeout=20)
        self.abrir([PYTHON, APP / "ajustes.py"], "ajustes")
        time.sleep(5)
        self.captura("6-ajustes")
        self.revisar("los ajustes quedan abiertos", "[ajustes] ventana abierta" in self.registro())
        self.revisar("el ícono sigue andando", icono.poll() is None, icono.returncode)
        errores = [linea for linea in self.registro().splitlines() if "Traceback" in linea or "Error" in linea]
        for archivo in ("bandeja", "ajustes"):
            errores += re.findall(r"^\w*Error: .*$", (self.carpeta / f"{archivo}.log").read_text(errors="replace"), re.M)
        self.revisar("sin errores en los registros", not errores, errores[:3])
        shutil.copy(DATOS / "mascota.log", self.carpeta / "mascota.log")
        return len(self.fallas)


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in XDG:
        sys.exit(f"uso: probar.py {'|'.join(XDG)}")
    if "WAVEMASCOT_BUS" not in os.environ:  # con su propio bus: no se mezcla con la sesión de quien lo corre
        os.environ["WAVEMASCOT_BUS"] = "1"
        os.execvp("dbus-run-session", ["dbus-run-session", "--", sys.executable, *sys.argv])
    prueba = Prueba(sys.argv[1])
    try:
        fallas = prueba.correr()
    finally:
        prueba.cerrar()
    print(f"{prueba.nombre}: {'todo bien' if not fallas else f'{fallas} fallas'}", flush=True)
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
