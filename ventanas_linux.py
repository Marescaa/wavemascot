"""Lo de ventanas.py en Linux: de qué ventana viene un hook, si tiene el foco, pantalla completa y traerla al frente.

Wayland no deja que una app común elija dónde va su ventana, la deje siempre arriba ni mire las ventanas de las
demás. Por eso:

- La isla y la mascota se dibujan por XWayland como ventanas "override-redirect" (argumentos_qt y
  sin_gestor): X11 sí deja ubicarlas, y los compositores las muestran arriba de todo. Los ajustes son una ventana
  común y van por Wayland nativo.
- Las ventanas ajenas se le preguntan a cada escritorio por su propio canal: Sway (su socket IPC), Hyprland (el
  suyo), KDE Plasma (un script de KWin que carga el ícono y avisa por D-Bus) y GNOME (una extensión chica, la
  carpeta gnome/, que pone el instalador). En los demás solo se ven las que corren por X11: de una terminal nativa de
  Wayland no se sabe si tiene el foco ni se la puede traer.

Una ventana es un número: el id que le da el escritorio (Sway, Hyprland, X11) o el pid de su app (KDE). 0: no se sabe.
"""

from __future__ import annotations

import ctypes
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from functools import lru_cache
from pathlib import Path

ESPERA = 0.6  # segundos: un hook no puede quedar esperando a un compositor trabado


# --- sesión y Qt -------------------------------------------------------------------

def en_wayland() -> bool:
    return bool(os.environ.get("WAYLAND_DISPLAY")) or os.environ.get("XDG_SESSION_TYPE") == "wayland"


def _qt_sin_pantalla() -> bool:
    return os.environ.get("QT_QPA_PLATFORM", "").split(":")[0] in ("offscreen", "minimal", "vnc")


def sin_pantalla() -> bool:
    """Una sesión sin escritorio (ssh, un contenedor): Qt cerraría el proceso de golpe."""
    return not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY") or _qt_sin_pantalla())


def argumentos_qt() -> list[str]:
    """Para QApplication: la isla y la mascota van por X11 (XWayland). Le gana a QT_QPA_PLATFORM, que mucha gente
    deja en "wayland" para todo; si X11 no está, Qt sigue con Wayland (la ventana sale donde quiera el escritorio)."""
    return [] if _qt_sin_pantalla() else ["-platform", "xcb;wayland"]


# --- procesos ----------------------------------------------------------------------

def procesos() -> dict[int, tuple[int, str]]:
    """pid -> (pid del padre, nombre), leído de /proc."""
    tabla = {}
    for carpeta in os.listdir("/proc"):
        if carpeta.isdigit():
            try:
                texto = Path("/proc", carpeta, "stat").read_text(errors="replace")
                # "123 (un nombre (raro)) S 1 ...": el nombre puede tener paréntesis y espacios
                nombre, resto = texto[texto.index("(") + 1:].rsplit(")", 1)
                tabla[int(carpeta)] = (int(resto.split()[1]), nombre.lower())
            except (OSError, ValueError, IndexError):
                continue
    return tabla


def cadena(tabla: dict, pid: int) -> list[int]:
    """Los padres de un proceso, del más cercano al más lejano."""
    padres = []
    while pid in tabla and len(padres) < 40:
        pid = tabla[pid][0]
        if not pid or pid in padres or pid not in tabla:
            break
        padres.append(pid)
    return padres


def ancestros_con_tmux() -> list[int]:
    """Los padres de este proceso. Adentro de tmux la cadena termina en su servidor, que no es hijo de la terminal:
    se sigue por el cliente de tmux que está mirando la sesión."""
    tabla = procesos()
    padres = cadena(tabla, os.getpid())
    if os.environ.get("TMUX"):
        try:
            r = subprocess.run(["tmux", "display-message", "-p", "#{client_pid}"], capture_output=True, text=True,
                               timeout=ESPERA)
            cliente = int(r.stdout.strip() or 0)
        except (OSError, ValueError, subprocess.SubprocessError):
            cliente = 0
        if cliente:
            padres += [cliente, *cadena(tabla, cliente)]
    return padres


# --- los escritorios ----------------------------------------------------------------
# Cada uno da la lista de ventanas: {"id", "pid", "activa", "completa", "monitor"}, y en GNOME y KDE también "centro".

def _runtime() -> Path:
    return Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")


def _conectar(ruta: str) -> socket.socket:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(ESPERA)
    try:
        s.connect(ruta)
    except OSError:
        s.close()
        raise
    return s


class Sway:
    """Sway (e i3) por su socket IPC."""

    def __init__(self, ruta: str):
        self.ruta = ruta

    def pedir(self, tipo: int, texto: str = ""):
        datos = texto.encode()
        with _conectar(self.ruta) as s:
            s.sendall(b"i3-ipc" + struct.pack("=II", len(datos), tipo) + datos)
            cabecera = self._leer(s, 14)
            return json.loads(self._leer(s, struct.unpack("=II", cabecera[6:])[0]))

    @staticmethod
    def _leer(s, cuanto: int) -> bytes:
        datos = b""
        while len(datos) < cuanto:
            trozo = s.recv(cuanto - len(datos))
            if not trozo:
                raise OSError("Sway cortó la conexión")
            datos += trozo
        return datos

    def ventanas(self) -> list[dict]:
        return self.leer_arbol(self.pedir(4))

    @staticmethod
    def leer_arbol(arbol: dict) -> list[dict]:
        lista = []

        def recorrer(nodo: dict, monitor: str, completa: bool) -> None:
            if nodo.get("type") == "output":
                monitor = nodo.get("name") or ""
            # (un contenedor entero puede estar en pantalla completa, con la ventana adentro; el fullscreen_mode
            # de los espacios de trabajo siempre es 1 y no quiere decir nada)
            if nodo.get("type") in ("con", "floating_con"):
                completa = completa or bool(nodo.get("fullscreen_mode"))
            if nodo.get("pid"):
                lista.append({"id": nodo["id"], "pid": nodo["pid"], "activa": bool(nodo.get("focused")),
                              "completa": completa, "monitor": monitor})
            for hijo in (nodo.get("nodes") or []) + (nodo.get("floating_nodes") or []):
                recorrer(hijo, monitor, completa)

        recorrer(arbol, "", False)
        return lista

    def enfocar(self, ventana: int) -> bool:
        return any(r.get("success") for r in self.pedir(0, f"[con_id={int(ventana)}] focus"))

    def margenes(self) -> dict[str, tuple]:
        """Por monitor: (ancho, alto, izquierda, arriba, derecha, abajo) que ocupan las barras (swaybar, waybar)."""
        salida = {}
        espacios = {w["output"]: w["rect"] for w in self.pedir(1) if w.get("visible")}
        for o in self.pedir(3):
            if o.get("active") and o["name"] in espacios:
                r, w = o["rect"], espacios[o["name"]]
                salida[o["name"]] = (r["width"], r["height"], w["x"] - r["x"], w["y"] - r["y"],
                                     r["x"] + r["width"] - w["x"] - w["width"],
                                     r["y"] + r["height"] - w["y"] - w["height"])
        return salida


class Hyprland:
    """Hyprland por su socket (lo mismo que usa hyprctl)."""

    def __init__(self, ruta: str):
        self.ruta = ruta

    def pedir(self, texto: str) -> str:
        with _conectar(self.ruta) as s:
            s.sendall(texto.encode())
            datos = b""
            while trozo := s.recv(65536):
                datos += trozo
        return datos.decode("utf-8", "replace")

    def ventanas(self) -> list[dict]:
        activa = json.loads(self.pedir("j/activewindow") or "{}")
        return self.leer_clientes(json.loads(self.pedir("j/clients")), activa, json.loads(self.pedir("j/monitors")))

    @staticmethod
    def leer_clientes(clientes: list, activa: dict, monitores: list) -> list[dict]:
        nombres = {m.get("id"): m.get("name") or "" for m in monitores}
        lista = []
        for c in clientes:
            if c.get("mapped", True) and c.get("pid", -1) > 0:
                completa = c.get("fullscreen")  # antes un booleano; ahora 0 nada, 1 maximizada, 2 pantalla completa
                lista.append({"id": int(c["address"], 16), "pid": c["pid"],
                              "activa": c["address"] == activa.get("address"),
                              "completa": completa if isinstance(completa, bool) else (completa or 0) >= 2,
                              "monitor": nombres.get(c.get("monitor"), "")})
        return lista

    def enfocar(self, ventana: int) -> bool:
        cual = f"address:{int(ventana):#x}"
        if self.pedir(f"/dispatch focuswindow {cual}").strip() == "ok":
            return True
        # Con la configuración en Lua (0.55 o más nuevo) los pedidos también son Lua.
        return self.pedir(f'/dispatch hl.dsp.focus({{ window = "{cual}" }})').strip() == "ok"

    def margenes(self) -> dict[str, tuple]:
        salida = {}
        for m in json.loads(self.pedir("j/monitors")):
            escala = m.get("scale") or 1
            ancho, alto = m["width"] / escala, m["height"] / escala
            if m.get("transform", 0) % 2:  # girado
                ancho, alto = alto, ancho
            salida[m["name"]] = (ancho, alto, *(m.get("reserved") or (0, 0, 0, 0)))
        return salida


KWIN_SERVICIO, KWIN_RUTA = "io.github.marescaa.wavemascot", "/ventanas"
# Corre adentro de KWin: cada vez que cambia algo, manda la lista de ventanas. Sirve en Plasma 5 y 6.
KWIN_SCRIPT = """
function lista() { return workspace.windowList ? workspace.windowList() : workspace.clientList(); }
function activa() { return workspace.activeWindow !== undefined ? workspace.activeWindow : workspace.activeClient; }
function centro(v) {
    var g = v.frameGeometry;
    return [Math.round(g.x + g.width / 2), Math.round(g.y + g.height / 2)];
}
function contar() {
    var frente = activa(), todas = lista(), salida = [];
    for (var i = 0; i < todas.length; i++) {
        var v = todas[i];
        if (v.normalWindow && v.pid > 0)
            salida.push({pid: v.pid, activa: v === frente, completa: v.fullScreen, centro: centro(v)});
    }
    callDBus("%(servicio)s", "%(ruta)s", "", "recibir", JSON.stringify(salida));
}
function vigilar(v) { if (v && v.fullScreenChanged) v.fullScreenChanged.connect(contar); }
(workspace.windowActivated || workspace.clientActivated).connect(contar);
(workspace.windowAdded || workspace.clientAdded).connect(function (v) { vigilar(v); contar(); });
(workspace.windowRemoved || workspace.clientRemoved).connect(contar);
lista().forEach(vigilar);
contar();
""" % {"servicio": KWIN_SERVICIO, "ruta": KWIN_RUTA}
KWIN_ENFOCAR = """
var todas = workspace.windowList ? workspace.windowList() : workspace.clientList();
for (var i = todas.length - 1; i >= 0; i--) {
    if (todas[i].pid === %d && todas[i].normalWindow) {
        todas[i].minimized = false;
        if (workspace.activeWindow !== undefined) workspace.activeWindow = todas[i];
        else workspace.activeClient = todas[i];
        break;
    }
}
"""


def _busctl(*args: str) -> list[str]:
    """Una llamada a KWin por D-Bus. busctl viene con systemd: no hace falta ninguna biblioteca. Devuelve lo que
    contestó, separado por espacios ("i 3" -> ["i", "3"])."""
    r = subprocess.run(["busctl", "--user", f"--timeout={ESPERA * 3}", "call", "org.kde.KWin", *args],
                       capture_output=True, text=True, timeout=ESPERA * 4)
    if r.returncode:
        raise OSError(r.stderr.strip() or "KWin no contestó")
    return r.stdout.split()


def _cargar_en_kwin(script: str, nombre: str) -> None:
    """Carga y corre un script en KWin (si ya había uno con ese nombre, lo reemplaza)."""
    with tempfile.NamedTemporaryFile("w", suffix=".js", prefix="wavemascot-", dir=_runtime(), delete=False) as f:
        f.write(script)
    try:
        _busctl("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", nombre)
        numero = _busctl("/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", f.name, nombre)[1]
        if int(numero) < 0:
            raise OSError("KWin no aceptó el script")
        for ruta in (f"/Scripting/Script{numero}", f"/{numero}"):  # Plasma 6, y Plasma 5
            try:
                _busctl(ruta, "org.kde.kwin.Script", "run")
                return
            except OSError:
                continue
        raise OSError("KWin no corrió el script")
    finally:
        os.unlink(f.name)


class KWin:
    """KDE Plasma. KWin no contesta preguntas: el ícono le deja un script (vigilar_kwin) que manda la lista por
    D-Bus con cada cambio, y queda en un archivo para que la lean los hooks. Sin el ícono abierto, no se sabe."""

    @staticmethod
    def archivo() -> Path:
        return _runtime() / "wavemascot-ventanas.json"

    def ventanas(self) -> list[dict]:
        try:
            datos = json.loads(self.archivo().read_text(encoding="utf-8"))
            os.kill(int(datos["proceso"]), 0)  # el ícono que lo escribió sigue abierto
        except (OSError, ValueError, KeyError, TypeError):
            return []
        return [{**v, "id": v["pid"], "monitor": ""} for v in datos["ventanas"]]

    def enfocar(self, ventana: int) -> bool:
        if not any(v["id"] == ventana for v in self.ventanas()):
            return False
        nombre = "wavemascot-enfocar"
        _cargar_en_kwin(KWIN_ENFOCAR % int(ventana), nombre)
        _busctl("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", nombre)
        return True

    def margenes(self) -> dict[str, tuple]:
        return {}  # KWin ya le dice a X11 qué lugar ocupan los paneles


class X11:
    """Una sesión X11, o las ventanas que corren por XWayland en los escritorios que no cuentan las demás (GNOME)."""

    def __init__(self):
        x = self.x = ctypes.CDLL("libX11.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = (ctypes.c_char_p,)
        x.XDefaultRootWindow.restype = ctypes.c_ulong
        x.XDefaultRootWindow.argtypes = x.XFlush.argtypes = (ctypes.c_void_p,)
        x.XInternAtom.restype = ctypes.c_ulong
        x.XInternAtom.argtypes = (ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int)
        x.XGetWindowProperty.argtypes = (
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_long, ctypes.c_int,
            ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p))
        x.XFree.argtypes = (ctypes.c_void_p,)
        x.XSendEvent.argtypes = (ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.c_void_p)
        entero, natural = ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint)
        x.XGetGeometry.argtypes = (ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), entero, entero,
                                   natural, natural, natural, natural)
        x.XTranslateCoordinates.argtypes = (ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                            entero, entero, ctypes.POINTER(ctypes.c_ulong))
        x.XGetSelectionOwner.restype = ctypes.c_ulong
        x.XGetSelectionOwner.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        # Una ventana se puede cerrar justo cuando se la mira: el manejador de Xlib cerraría el proceso.
        self.manejador = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(lambda *_: 0)
        x.XSetErrorHandler(self.manejador)
        self.d = x.XOpenDisplay(None)
        if not self.d:
            raise OSError("no hay X11")
        self.raiz = x.XDefaultRootWindow(self.d)
        self.candado = threading.RLock()  # lo usan la isla y sus hilos, y Xlib sola no se cuida

    def atomo(self, nombre: str) -> int:
        with self.candado:
            return self.x.XInternAtom(self.d, nombre.encode(), 0)

    def propiedad(self, ventana: int, nombre: str) -> list[int]:
        """Una propiedad de números de 32 bits (vacía si la ventana no la tiene)."""
        tipo, formato, cuantos, faltan, datos = (ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong(),
                                                 ctypes.c_void_p())
        with self.candado:
            if self.x.XGetWindowProperty(self.d, ventana, self.atomo(nombre), 0, 4096, 0, 0, ctypes.byref(tipo),
                                         ctypes.byref(formato), ctypes.byref(cuantos), ctypes.byref(faltan),
                                         ctypes.byref(datos)) or not datos:
                return []
        try:
            if formato.value != 32:
                return []
            return list(ctypes.cast(datos, ctypes.POINTER(ctypes.c_ulong))[:cuantos.value])  # Xlib los da como long
        finally:
            self.x.XFree(datos)

    def ventanas(self) -> list[dict]:
        activa = (self.propiedad(self.raiz, "_NET_ACTIVE_WINDOW") or [0])[0]
        completa = self.atomo("_NET_WM_STATE_FULLSCREEN")
        return [{"id": v, "pid": (self.propiedad(v, "_NET_WM_PID") or [0])[0], "activa": v == activa,
                 "completa": completa in self.propiedad(v, "_NET_WM_STATE"), "monitor": ""}
                for v in self.propiedad(self.raiz, "_NET_CLIENT_LIST")]

    def enfocar(self, ventana: int) -> bool:
        if ventana not in self.propiedad(self.raiz, "_NET_CLIENT_LIST"):
            return False

        class Mensaje(ctypes.Structure):
            _fields_ = [("tipo", ctypes.c_int), ("serie", ctypes.c_ulong), ("enviado", ctypes.c_int),
                        ("d", ctypes.c_void_p), ("ventana", ctypes.c_ulong), ("mensaje", ctypes.c_ulong),
                        ("formato", ctypes.c_int), ("datos", ctypes.c_long * 5), ("_resto", ctypes.c_long * 24)]

        m = Mensaje(tipo=33, ventana=ventana, mensaje=self.atomo("_NET_ACTIVE_WINDOW"), formato=32)  # ClientMessage
        m.datos[0] = 2  # lo pidió una persona
        with self.candado:
            ok = self.x.XSendEvent(self.d, self.raiz, 0, (1 << 19) | (1 << 20), ctypes.byref(m))
            self.x.XFlush(self.d)
        return bool(ok)

    def centro(self, ventana: int) -> tuple[int, int] | None:
        x, y, ancho, alto, borde, bits = (ctypes.c_int(), ctypes.c_int(), *(ctypes.c_uint() for _ in range(4)))
        raiz, hija, ref = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.byref
        with self.candado:
            if not self.x.XGetGeometry(self.d, ventana, ref(raiz), ref(x), ref(y), ref(ancho), ref(alto), ref(borde),
                                       ref(bits)):
                return None
            if not self.x.XTranslateCoordinates(self.d, ventana, self.raiz, ancho.value // 2, alto.value // 2, ref(x),
                                                ref(y), ref(hija)):
                return None
        return x.value, y.value

    def sin_compositor(self) -> bool:
        with self.candado:
            return not self.x.XGetSelectionOwner(self.d, self.atomo("_NET_WM_CM_S0"))

    def margenes(self) -> dict[str, tuple]:
        return {}  # Qt ya los lee de X11


class Gnome:
    """GNOME, por la extensión de la carpeta gnome/. Sin ella (recién instalada se carga al volver a entrar a la
    sesión), solo se ven las ventanas X11."""

    RUTA, INTERFAZ = "/io/github/marescaa/wavemascot", "io.github.marescaa.wavemascot"

    def pedir(self, metodo: str, *args: str):
        """Con Qt andando (la isla pregunta cada segundo) va por QtDBus; en un hook, por busctl, sin cargar Qt."""
        qt = sys.modules.get("PyQt6.QtCore")
        if qt and qt.QCoreApplication.instance():
            from PyQt6.QtDBus import QDBus, QDBusConnection, QDBusMessage

            mensaje = QDBusMessage.createMethodCall("org.gnome.Shell", self.RUTA, self.INTERFAZ, metodo)
            mensaje.setArguments(list(args))
            r = QDBusConnection.sessionBus().call(mensaje, QDBus.CallMode.Block, int(ESPERA * 1000))
            if r.type() != QDBusMessage.MessageType.ReplyMessage:
                raise OSError(r.errorMessage())
            return r.arguments()[0]
        r = subprocess.run(["busctl", "--user", "--json=short", f"--timeout={ESPERA}", "call", "org.gnome.Shell",
                            self.RUTA, self.INTERFAZ, metodo, *(("s", *args) if args else ())],
                           capture_output=True, text=True, timeout=ESPERA * 2)
        if r.returncode:
            raise OSError(r.stderr.strip())
        return json.loads(r.stdout)["data"][0]

    def ventanas(self) -> list[dict]:
        try:
            return [{**v, "monitor": ""} for v in json.loads(self.pedir("Ventanas"))]
        except OSError:
            return _x11().ventanas()

    def enfocar(self, ventana: int) -> bool:
        try:
            return bool(self.pedir("Enfocar", str(ventana)))
        except OSError:
            return _x11().enfocar(ventana)

    def margenes(self) -> dict[str, tuple]:
        return {}  # GNOME ya le dice a X11 qué lugar ocupa la barra


@lru_cache(maxsize=1)
def _x11() -> X11:
    return X11()


def _socket_de(variable: str, patron: str) -> str:
    """El socket que dice la variable de entorno. Adentro de un tmux viejo puede ser de una sesión que ya se cerró:
    entonces, el que haya."""
    ruta = os.environ.get(variable) or ""
    if ruta and Path(ruta).is_socket():
        return ruta
    return next((str(p) for p in sorted(_runtime().glob(patron)) if p.is_socket()), "") if ruta else ""


@lru_cache(maxsize=1)
def escritorio():
    """Con quién se habla de ventanas en esta sesión (None si con nadie)."""
    if ruta := _socket_de("SWAYSOCK", "sway-ipc.*.sock"):
        return Sway(ruta)
    if firma := os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        ruta = _runtime() / "hypr" / firma / ".socket.sock"
        if ruta.is_socket():
            return Hyprland(str(ruta))
    if en_wayland() and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":"):
        return KWin()
    if en_wayland() and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":"):
        return Gnome()
    if os.environ.get("DISPLAY"):
        try:
            return _x11()
        except (OSError, AttributeError):
            pass
    return None


# --- lo que usa ventanas.py ----------------------------------------------------------

def _lista() -> list[dict]:
    e = escritorio()
    return e.ventanas() if e else []


def anfitriona() -> int:
    """La ventana de la terminal, el editor o la app de la que viene este proceso. Las terminales que abren todas
    sus ventanas desde un solo proceso (GNOME Terminal, Ghostty, foot --server) comparten el pid: ahí se elige la
    que tiene el foco, que al mandar un mensaje es la del chat."""
    lista = _lista()
    # En X11, xterm, Konsole y kitty dejan dicho en qué ventana corre cada chat.
    propia = os.environ.get("WINDOWID", "")
    if propia.isdigit() and not os.environ.get("TMUX") and isinstance(escritorio(), X11) \
            and any(v["id"] == int(propia) for v in lista):
        return int(propia)
    for pid in ancestros_con_tmux() if lista else ():
        suyas = [v for v in lista if v["pid"] == pid]
        if suyas:
            return next((v for v in suyas if v["activa"]), suyas[0])["id"]
    return 0


def tiene_el_foco(ventana: int) -> bool:
    """¿Esa ventana (u otra de su mismo proceso) es la activa?"""
    lista = _lista()
    pid = next((v["pid"] for v in lista if v["id"] == ventana), 0)
    return any(v["activa"] and (v["id"] == ventana or (pid and v["pid"] == pid)) for v in lista)


def pantalla_completa() -> bool:
    return any(v["activa"] and v["completa"] for v in _lista())


def monitor_de(ventana: int) -> str:
    return next((v["monitor"] for v in _lista() if v["id"] == ventana), "")


def centro_de(ventana: int) -> tuple[int, int] | None:
    e = escritorio()
    if isinstance(e, X11):
        return e.centro(ventana)
    centro = next((v.get("centro") for v in _lista() if v["id"] == ventana), None)
    return tuple(centro) if centro else None


def enfocar(ventana: int) -> bool:
    e = escritorio()
    return bool(e) and e.enfocar(ventana)


def traer_esta_app() -> bool:
    """Wayland no deja que una ventana ya abierta se ponga sola adelante: se lo pide al escritorio."""
    propia = next((v["id"] for v in _lista() if v["pid"] == os.getpid() and not v["activa"]), 0) if en_wayland() else 0
    return bool(propia) and enfocar(propia)


def sin_compositor() -> bool:
    """Una sesión X11 pelada (i3, openbox): no hay transparencias. En Wayland siempre las hay."""
    return not en_wayland() and _x11().sin_compositor()


def margenes(monitor: str) -> tuple | None:
    """(ancho, alto, izquierda, arriba, derecha, abajo): el tamaño de ese monitor y lo que ocupan sus barras."""
    e = escritorio()
    return e.margenes().get(monitor) if e else None


def segundos_inactivo() -> float | None:
    """Solo GNOME lo cuenta. En los demás no se sabe."""
    if "GNOME" not in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":"):
        return None
    r = subprocess.run(["busctl", "--user", f"--timeout={ESPERA}", "call", "org.gnome.Mutter.IdleMonitor",
                        "/org/gnome/Mutter/IdleMonitor/Core", "org.gnome.Mutter.IdleMonitor", "GetIdletime"],
                       capture_output=True, text=True, timeout=ESPERA * 2)
    return int(r.stdout.split()[1]) / 1000 if r.returncode == 0 else None


# --- el ícono en KDE ------------------------------------------------------------------

_vivos: list = []  # lo que tiene que durar lo que dura el proceso


def vigilar_kwin() -> bool:
    """El ícono (que está siempre abierto) recibe de KWin la lista de ventanas y la deja en KWin.archivo()."""
    if not isinstance(escritorio(), KWin):
        return False
    from PyQt6.QtCore import QObject, pyqtSlot
    from PyQt6.QtDBus import QDBusConnection

    class Receptor(QObject):
        @pyqtSlot(str)
        def recibir(self, texto: str) -> None:
            try:
                ventanas = [{"pid": int(v["pid"]), "activa": bool(v["activa"]), "completa": bool(v["completa"]),
                             "centro": [int(n) for n in v["centro"]]} for v in json.loads(texto)]
            except (ValueError, KeyError, TypeError):
                return
            archivo = KWin.archivo()
            temporal = archivo.with_suffix(f".{os.getpid()}.tmp")
            temporal.write_text(json.dumps({"proceso": os.getpid(), "ventanas": ventanas}), encoding="utf-8")
            os.replace(temporal, archivo)

    receptor, bus = Receptor(), QDBusConnection.sessionBus()
    _vivos.append(receptor)
    if not (bus.registerObject(KWIN_RUTA, receptor, QDBusConnection.RegisterOption.ExportAllSlots)
            and bus.registerService(KWIN_SERVICIO)):
        return False
    _cargar_en_kwin(KWIN_SCRIPT, "wavemascot")
    return True


def soltar_kwin() -> None:
    if isinstance(escritorio(), KWin):
        KWin.archivo().unlink(missing_ok=True)
        _busctl("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", "wavemascot")


def esperar_bandeja(atender, segundos: float = 8) -> None:
    """Al iniciar sesión, el lugar de los íconos puede tardar en aparecer. Qt lo mira una sola vez y se acuerda, así
    que se espera antes de preguntarle, y mientras tanto atender() mueve la isla. GNOME sin la extensión de íconos no lo tiene
    nunca: se sigue sin ícono."""
    from PyQt6.QtDBus import QDBusConnection

    bus = QDBusConnection.sessionBus()
    fin = time.monotonic() + segundos
    while bus.isConnected() and time.monotonic() < fin:
        if bus.interface().isServiceRegistered("org.kde.StatusNotifierWatcher").value():
            return
        pausa = time.monotonic() + 0.25
        while time.monotonic() < pausa:
            atender()
            time.sleep(0.01)


# --- la zona que recibe el mouse -------------------------------------------------------

class _Rect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int16), ("y", ctypes.c_int16), ("ancho", ctypes.c_uint16), ("alto", ctypes.c_uint16)]


@lru_cache(maxsize=1)
def _forma():
    """(libxcb-shape, conexión): la biblioteca ya la necesita Qt para X11."""
    xcb, forma = ctypes.CDLL("libxcb.so.1"), ctypes.CDLL("libxcb-shape.so.0")
    xcb.xcb_connect.restype = ctypes.c_void_p
    xcb.xcb_connect.argtypes = (ctypes.c_char_p, ctypes.c_void_p)
    xcb.xcb_connection_has_error.argtypes = xcb.xcb_flush.argtypes = (ctypes.c_void_p,)
    forma.xcb_shape_rectangles.argtypes = (ctypes.c_void_p, ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint8,
                                           ctypes.c_uint32, ctypes.c_int16, ctypes.c_int16, ctypes.c_uint32,
                                           ctypes.POINTER(_Rect))
    forma.xcb_shape_rectangles.restype = ctypes.c_uint32  # (una estructura con un solo uint32)
    conexion = xcb.xcb_connect(None, None)
    if xcb.xcb_connection_has_error(conexion):
        raise OSError("no hay X11")
    return xcb, forma, conexion


def respeta_la_zona_del_mouse() -> bool:
    """¿El escritorio usa la zona de recibir_mouse_en? Los que no manejan X11 por su cuenta (wlroots, Hyprland) ven la
    ventana de XWayland como un rectángulo entero (ver ventana_ajustada.py)."""
    escritorios = os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")
    return not en_wayland() or "GNOME" in escritorios or "KDE" in escritorios


def ignora_las_herramientas() -> bool:
    """¿El escritorio le pasa los clics a la ventana de atrás? Hyprland lo hace con las que no maneja y dicen ser
    herramientas, menús o avisos (Qt.Tool): ahí la isla tiene que ser una ventana común."""
    return isinstance(escritorio(), Hyprland)


def recibir_mouse_en(winid: int, cajas: list[tuple[int, int, int, int]]) -> None:
    """Solo esas cajas (x, y, ancho, alto, en píxeles de la ventana) reciben el mouse; en el resto, el clic sigue de
    largo. Windows y macOS lo hacen solos con lo transparente; X11 no."""
    xcb, forma, conexion = _forma()
    rects = (_Rect * max(1, len(cajas)))(*(_Rect(*c) for c in cajas))
    # SHAPE_SO_SET, SHAPE_SK_INPUT, sin orden
    forma.xcb_shape_rectangles(conexion, 0, 2, 0, winid, 0, 0, len(cajas), rects)
    xcb.xcb_flush(conexion)
