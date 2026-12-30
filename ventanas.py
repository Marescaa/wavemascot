"""Utilidades de Windows, macOS y Linux para la mascota: de qué ventana viene un hook, si tiene el foco,
si hay algo en pantalla completa y cómo traer una ventana al frente.

La ventana "anfitriona" es la de la terminal, el editor o la app donde corre Claude Code:
se encuentra subiendo por los procesos padre del hook (bash -> Claude Code -> terminal).
En Windows es su HWND; en macOS, el pid de la app dueña de la ventana; en Linux depende del escritorio
(ver ventanas_linux.py).
"""

from __future__ import annotations

import ctypes
import math
import os
import platform
import re
import subprocess
import sys
import threading
from ctypes import wintypes

ES_WINDOWS = os.name == "nt"
ES_MAC = sys.platform == "darwin"
ES_LINUX = sys.platform.startswith("linux")
if ES_LINUX:
    import ventanas_linux as linux
if ES_WINDOWS:
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32.GetForegroundWindow.restype = u32.GetClipboardOwner.restype = wintypes.HWND
    u32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    u32.GetWindowThreadProcessId.restype = wintypes.DWORD
    u32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
    u32.GetAncestor.restype = wintypes.HWND
    u32.GetWindow.argtypes = (wintypes.HWND, wintypes.UINT)
    u32.GetWindow.restype = wintypes.HWND
    u32.IsWindowVisible.argtypes = u32.IsIconic.argtypes = u32.IsWindow.argtypes = (wintypes.HWND,)
    u32.SetForegroundWindow.argtypes = u32.BringWindowToTop.argtypes = (wintypes.HWND,)
    u32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
    u32.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
    u32.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    u32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    u32.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
    u32.MonitorFromWindow.restype = wintypes.HMONITOR
    u32.IsZoomed.argtypes = (wintypes.HWND,)
    u32.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, wintypes.UINT)
    k32.GetConsoleWindow.restype = wintypes.HWND
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

TH32CS_SNAPPROCESS = 0x2
GA_ROOTOWNER = 3
GW_OWNER = 4


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD)]


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", ctypes.c_wchar * 32)]


def procesos() -> dict[int, tuple[int, str]]:
    """pid -> (pid del padre, ejecutable) de todos los procesos."""
    tabla: dict[int, tuple[int, str]] = {}
    if ES_MAC:
        return _procesos_mac()
    if ES_LINUX:
        return linux.procesos()
    if not ES_WINDOWS:
        return tabla
    foto = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not foto or foto == wintypes.HANDLE(-1).value:
        return tabla
    entrada = PROCESSENTRY32W()
    entrada.dwSize = ctypes.sizeof(entrada)
    ok = k32.Process32FirstW(foto, ctypes.byref(entrada))
    while ok:
        tabla[entrada.th32ProcessID] = (entrada.th32ParentProcessID, entrada.szExeFile.lower())
        ok = k32.Process32NextW(foto, ctypes.byref(entrada))
    k32.CloseHandle(foto)
    return tabla


def ancestros(pid: int | None = None) -> list[int]:
    """Los procesos padre, del más cercano al más lejano (sin el propio)."""
    tabla = procesos()
    actual, cadena = pid or os.getpid(), []
    while actual in tabla and len(cadena) < 40:
        padre = tabla[actual][0]
        if not padre or padre in cadena or padre == actual or padre not in tabla:
            break
        cadena.append(padre)
        actual = padre
    return cadena


def pid_de_ventana(hwnd) -> int:
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def ventanas_principales() -> list[tuple[int, int]]:
    """(hwnd, pid) de las ventanas visibles de primer nivel, sin dueño y con título."""
    encontradas: list[tuple[int, int]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cada(hwnd, _):
        if u32.IsWindowVisible(hwnd) and not u32.GetWindow(hwnd, GW_OWNER) and u32.GetWindowTextLengthW(hwnd):
            encontradas.append((hwnd, pid_de_ventana(hwnd)))
        return True

    u32.EnumWindows(cada, 0)
    return encontradas


def ventana_anfitriona() -> int:
    """La ventana de la terminal, editor o app desde la que corre este proceso (0 si no se sabe)."""
    if ES_MAC:
        return _seguro(_anfitriona_mac, 0)
    if ES_LINUX:
        return _seguro(linux.anfitriona, 0)
    if not ES_WINDOWS:
        return 0
    cadena = ancestros()
    por_pid: dict[int, int] = {}
    for hwnd, pid in ventanas_principales():
        por_pid.setdefault(pid, hwnd)
    for pid in cadena:  # el ancestro más cercano con ventana propia
        if pid in por_pid:
            return por_pid[pid]
    for pid in cadena:  # consola clásica: la ventana es de conhost, que no es ancestro
        if k32.AttachConsole(pid):
            hwnd = k32.GetConsoleWindow()
            k32.FreeConsole()
            if hwnd and u32.IsWindowVisible(hwnd):
                return hwnd
    return 0


def ventana_activa() -> int:
    return u32.GetForegroundWindow() if ES_WINDOWS else 0


def tiene_el_foco(hwnd: int) -> bool:
    """¿La ventana (o algo de su mismo proceso) es la que está en primer plano?"""
    if ES_MAC:
        return bool(hwnd) and _seguro(_pid_al_frente, 0) == hwnd
    if ES_LINUX:
        return bool(hwnd) and _seguro(lambda: linux.tiene_el_foco(hwnd), False)
    if not ES_WINDOWS or not hwnd:
        return False
    activa = ventana_activa()
    if not activa:
        return False
    raiz = u32.GetAncestor(activa, GA_ROOTOWNER) or activa
    return raiz == hwnd or activa == hwnd or pid_de_ventana(raiz) == pid_de_ventana(hwnd)


def pantalla_completa(maximizada_no_cuenta: bool = False) -> bool:
    """Hay un juego, video o presentación en pantalla completa (o Windows pide silencio).

    maximizada_no_cuenta: con la barra de tareas escondida, una ventana maximizada también tapa el monitor
    entero. Para la barra de sesiones eso no es pantalla completa: se la distingue porque la maximizada se
    pasa unos píxeles del monitor (su marco invisible) y la de pantalla completa calza justo."""
    if ES_MAC:
        return _seguro(_pantalla_completa_mac, False)
    if ES_LINUX:
        return _seguro(linux.pantalla_completa, False)
    if not ES_WINDOWS:
        return False
    estado = ctypes.c_int(0)
    # QUNS_BUSY, QUNS_RUNNING_D3D_FULL_SCREEN, QUNS_PRESENTATION_MODE, QUNS_APP
    if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(estado)) == 0 and estado.value in (2, 3, 4, 7):
        return True
    activa = ventana_activa()
    if not activa:
        return False
    clase = ctypes.create_unicode_buffer(64)
    u32.GetClassNameW(activa, clase, 64)
    if clase.value in ("Progman", "WorkerW", "Shell_TrayWnd"):  # el escritorio no cuenta
        return False
    ventana, info = wintypes.RECT(), MONITORINFO()
    info.cbSize = ctypes.sizeof(info)
    u32.GetWindowRect(activa, ctypes.byref(ventana))
    u32.GetMonitorInfoW(u32.MonitorFromWindow(activa, 2), ctypes.byref(info))
    m = info.rcMonitor
    if maximizada_no_cuenta and u32.IsZoomed(activa) and (ventana.left < m.left or ventana.top < m.top):
        return False
    return (ventana.left <= m.left and ventana.top <= m.top and ventana.right >= m.right
            and ventana.bottom >= m.bottom)


class _ACENTO(ctypes.Structure):
    _fields_ = [("estado", ctypes.c_int), ("banderas", ctypes.c_int), ("color", ctypes.c_uint),
                ("animacion", ctypes.c_int)]


class _ATRIBUTO(ctypes.Structure):
    _fields_ = [("atributo", ctypes.c_int), ("datos", ctypes.c_void_p), ("tamano", ctypes.c_size_t)]


def desenfocar_detras(hwnd: int) -> bool:
    """Windows 10 y 11: la ventana desenfoca lo que tiene detrás, donde ella es transparente.

    El desenfoque ocupa siempre el rectángulo entero de la ventana (no respeta SetWindowRgn ni formas
    redondeadas): quien lo usa tiene que darle a la ventana el tamaño justo. False si no se pudo."""
    if not ES_WINDOWS or not hwnd:
        return False
    try:
        acento = _ACENTO(3, 0, 0, 0)  # ACCENT_ENABLE_BLURBEHIND
        datos = _ATRIBUTO(19, ctypes.cast(ctypes.byref(acento), ctypes.c_void_p), ctypes.sizeof(acento))
        u32.SetWindowCompositionAttribute.argtypes = (wintypes.HWND, ctypes.POINTER(_ATRIBUTO))
        u32.SetWindowCompositionAttribute.restype = wintypes.BOOL
        return bool(u32.SetWindowCompositionAttribute(hwnd, ctypes.byref(datos)))  # WCA_ACCENT_POLICY
    except (AttributeError, OSError):
        return False


def poner_debajo(hwnd: int, encima: int, x: int, y: int, ancho: int, alto: int) -> None:
    """Mueve la ventana (en píxeles de pantalla) y la deja justo debajo de otra, sin darle el foco."""
    if ES_WINDOWS and hwnd and encima:
        u32.SetWindowPos(hwnd, encima, x, y, ancho, alto, 0x0010)  # SWP_NOACTIVATE


def esquina_de_ventana(hwnd: int) -> tuple[int, int] | None:
    """Dónde está la esquina de arriba a la izquierda de la ventana, en píxeles de pantalla (None si no se
    sabe). Con monitores de distinta escala, la posición de Qt multiplicada por la escala no da esto."""
    if not ES_WINDOWS or not hwnd:
        return None
    caja = wintypes.RECT()
    if u32.GetWindowRect(hwnd, ctypes.byref(caja)):
        return caja.left, caja.top
    return None


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def segundos_inactivo() -> float | None:
    """Cuántos segundos pasaron desde que tocaste el mouse o el teclado, o None si no se sabe."""
    if ES_MAC:
        def mac():
            cg = _bibliotecas()["cg"]
            cg.CGEventSourceSecondsSinceLastEventType.restype = ctypes.c_double
            cg.CGEventSourceSecondsSinceLastEventType.argtypes = (ctypes.c_int32, ctypes.c_uint32)
            return float(cg.CGEventSourceSecondsSinceLastEventType(0, 0xFFFFFFFF))  # sesión, cualquier evento
        return _seguro(mac, None)
    if ES_LINUX:
        return _seguro(linux.segundos_inactivo, None)
    if not ES_WINDOWS:
        return None
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not u32.GetLastInputInfo(ctypes.byref(info)):
        return None
    k32.GetTickCount.restype = wintypes.DWORD
    return ((k32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000  # el contador da la vuelta cada 49 días


# Pegar la imagen de tu semana en la publicación que se acaba de abrir (solo Windows)

def _guid(texto: str):
    import uuid
    return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(texto).bytes_le)


def _com(objeto, lugar: int, *args) -> int:
    """Llama al método número `lugar` de un objeto COM. Los argumentos ya vienen como tipos de ctypes."""
    tabla = ctypes.cast(objeto, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *[type(a) for a in args])(tabla[lugar])(objeto, *args)


class _VARIANT(ctypes.Structure):
    _fields_ = [("tipo", ctypes.c_ushort), ("_r", ctypes.c_ushort * 3), ("valor", ctypes.c_void_p),
                ("_r2", ctypes.c_void_p)]


def _valor(campo) -> str:
    """Lo escrito en un elemento de la pantalla, según la accesibilidad de Windows. Lo suelta al terminar."""
    texto, valor = "", _VARIANT()
    if _com(campo, 10, ctypes.c_int(30045), ctypes.pointer(valor)) == 0:  # GetCurrentPropertyValue(Value.Value)
        if valor.tipo == 8 and valor.valor:
            texto = ctypes.wstring_at(valor.valor)
        ctypes.windll.oleaut32.VariantClear(ctypes.byref(valor))
    patron, tramo, leido = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    if not texto and _com(campo, 16, ctypes.c_int(10014), ctypes.pointer(patron)) == 0 and patron:  # TextPattern
        if _com(patron, 7, ctypes.pointer(tramo)) == 0 and tramo:  # DocumentRange
            if _com(tramo, 12, ctypes.c_int(2000), ctypes.pointer(leido)) == 0 and leido:  # GetText
                texto = ctypes.wstring_at(leido.value)
                ctypes.windll.oleaut32.SysFreeString(leido)
            _com(tramo, 2)
        _com(patron, 2)
    _com(campo, 2)  # Release
    return texto


def _texto_con_el_foco(uia) -> str:
    """Lo escrito en el campo que tiene el foco ("" si no es un campo de texto)."""
    campo = ctypes.c_void_p()
    if _com(uia, 8, ctypes.pointer(campo)) == 0 and campo:  # GetFocusedElement
        texto = _valor(campo)
        if texto:
            return texto
    # Hay ventanas que contestan ellas en lugar del campo: se busca adentro de la que está al frente.
    ventana, condicion, campo = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    al_frente = ventana_activa()
    if not al_frente or _com(uia, 6, ctypes.c_void_p(al_frente), ctypes.pointer(ventana)) or not ventana:
        return ""
    con_foco = _VARIANT(tipo=11, valor=0xFFFF)  # HasKeyboardFocus = sí
    if _com(uia, 23, ctypes.c_int(30008), ctypes.pointer(con_foco), ctypes.pointer(condicion)) == 0 and condicion:
        _com(ventana, 5, ctypes.c_int(4), condicion, ctypes.pointer(campo))  # FindFirst
        _com(condicion, 2)
    _com(ventana, 2)
    return _valor(campo) if campo else ""


def es_la_publicacion(escrito: str, frase: str) -> bool:
    """Si lo escrito en un campo es la publicación que abrimos, y no la barra de direcciones u otra cosa."""
    junto = " ".join(escrito.split())
    return " ".join(frase.split()) in junto and "text=" not in junto


def _lo_copie_yo() -> bool:
    return pid_de_ventana(u32.GetClipboardOwner()) == os.getpid()


def _ctrl_v() -> None:
    for tecla, suelta in ((0x11, 0), (0x56, 0), (0x56, 2), (0x11, 2)):
        u32.keybd_event(tecla, 0, suelta, 0)


def pegar_cuando_se_abra(frase: str, cancelar: threading.Event, espera: float = 90) -> bool:
    """Espera a que el cursor esté en un campo que ya tiene escrita `frase` (la publicación que abrimos) y pega ahí lo
    copiado, una sola vez. No publica ni guarda nada de lo que lee. Bloquea: va en un hilo."""
    if not ES_WINDOWS:
        return False
    import time
    ole = ctypes.windll.ole32
    if ole.CoInitializeEx(None, 0) < 0:
        return False
    uia = ctypes.c_void_p()
    try:
        if ole.CoCreateInstance(_guid("ff48dba4-60ef-4201-aa87-54103eef594e"), None, 1,
                                _guid("30cbe57d-d9d0-452a-ab13-7ac5ac4825ee"), ctypes.byref(uia)) or not uia:
            return False
        hasta, seguidas = time.monotonic() + espera, 0
        while time.monotonic() < hasta and not cancelar.wait(0.4):
            seguidas = seguidas + 1 if es_la_publicacion(_texto_con_el_foco(uia), frase) else 0
            if seguidas < 2:  # que el editor termine de cargar
                continue
            if not _lo_copie_yo():  # copiaste otra cosa mientras tanto
                return False
            if any(u32.GetAsyncKeyState(tecla) & 0x8000 for tecla in (0x10, 0x11, 0x12, 0x5B, 0x5C)):
                continue
            _ctrl_v()
            return True
        return False
    finally:
        if uia:
            _com(uia, 2)
        ole.CoUninitialize()


def abre_enlaces(protocolo: str) -> bool:
    """Si hay un programa instalado para ese tipo de enlace (whatsapp:...)."""
    if not ES_WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, protocolo) as clave:
            winreg.QueryValueEx(clave, "URL Protocol")
        return True
    except OSError:
        return False


def monitor_de_ventana(hwnd: int) -> str:
    """Nombre del monitor (p. ej. \\\\.\\DISPLAY2) donde está la ventana, o "" si no se sabe."""
    if ES_LINUX:
        return _seguro(lambda: linux.monitor_de(hwnd), "") if hwnd else ""
    if not ES_WINDOWS or not hwnd or not u32.IsWindow(hwnd):
        return ""
    info = MONITORINFOEXW()
    info.cbSize = ctypes.sizeof(info)
    if u32.GetMonitorInfoW(u32.MonitorFromWindow(hwnd, 2), ctypes.byref(info)):  # 2 = el más cercano
        return info.szDevice
    return ""


def enfocar(hwnd: int) -> bool:
    """Trae la ventana al frente (la restaura si estaba minimizada)."""
    if ES_MAC:
        return bool(hwnd) and _seguro(lambda: _enfocar_mac(hwnd), False)
    if ES_LINUX:
        return bool(hwnd) and _seguro(lambda: linux.enfocar(hwnd), False)
    if not ES_WINDOWS or not hwnd or not u32.IsWindow(hwnd):
        return False
    if u32.IsIconic(hwnd):
        u32.ShowWindow(hwnd, 9)  # SW_RESTORE
    hilo_frente = u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), None)
    hilo = k32.GetCurrentThreadId()
    # Windows solo deja tomar el foco a quien ya lo tiene: nos "pegamos" un instante a ese hilo.
    pegado = hilo_frente and hilo_frente != hilo and u32.AttachThreadInput(hilo, hilo_frente, True)
    u32.SetForegroundWindow(hwnd)
    u32.BringWindowToTop(hwnd)
    if pegado:
        u32.AttachThreadInput(hilo, hilo_frente, False)
    return u32.GetForegroundWindow() == hwnd


# El enlace que abre cada chat, por programa. El de la app de Claude es el que ella misma da para abrir un chat
# desde afuera; el de VS Code está en su documentación (si el chat ya está abierto, muestra esa pestaña).
ENLACES = {"claude": (re.compile(r"local_[A-Za-z0-9-]{1,64}"), "claude://claude.ai/epitaxy/"),
           "vscode": (re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}"),
                      "vscode://anthropic.claude-code/open?session=")}


def chat_anfitrion(sesion: str) -> str:
    """El chat desde el que corre este proceso ("programa:id"), o "" si no hay enlace para ir a él (una terminal)."""
    chat = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID") or ""  # lo pone la app de Claude
    if enlace_de_chat(f"claude:{chat}"):
        return f"claude:{chat}"
    if ES_WINDOWS and os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "claude-vscode" and enlace_de_chat(f"vscode:{sesion}"):
        tabla = procesos()  # Cursor y otros editores usan la misma extensión, pero no ese enlace
        if any(tabla.get(pid, (0, ""))[1] == "code.exe" for pid in ancestros()):
            return f"vscode:{sesion}"
    return ""


def enlace_de_chat(chat) -> str:
    """El enlace de un "programa:id", o "" si no tiene la forma esperada (viene de un archivo: no se abre otra cosa)."""
    programa, _, ident = chat.partition(":") if isinstance(chat, str) else ("", "", "")
    forma, enlace = ENLACES.get(programa, (None, ""))
    return enlace + ident if forma and forma.fullmatch(ident) else ""


def se_puede_ir(d: dict) -> bool:
    """¿Se puede ir a esta sesión, aviso o permiso? (la app de Claude abre su chat aunque su ventana esté cerrada)"""
    return bool(d.get("ventana") or d.get("abrir") or enlace_de_chat(d.get("chat_abierto")).startswith("claude:"))


def ir_al_chat(ventana: int, chat: str = "") -> bool:
    """Trae la ventana al frente y, si se puede, abre en ella ese chat."""
    trajo = enfocar(ventana)
    enlace = enlace_de_chat(chat)
    if enlace.startswith("vscode:"):
        # El enlace va a la ventana de VS Code que está adelante: con varias abiertas podría caer en otra carpeta
        # (y empezar ahí un chat nuevo).
        pid = pid_de_ventana(ventana) if trajo else 0
        if not pid or sum(p == pid for _, p in ventanas_principales()) != 1:
            return trajo
    if not enlace:
        return trajo
    threading.Thread(target=_seguro, args=(lambda: _abrir_enlace(enlace), None), daemon=True).start()
    return True


def _abrir_enlace(enlace: str) -> None:
    if ES_WINDOWS:
        u32.AllowSetForegroundWindow(-1)  # quien lo abra puede ponerse adelante
        os.startfile(enlace)
        return
    entorno = {c: v for c, v in os.environ.items() if c != "LD_LIBRARY_PATH"}  # (la de esta app no le sirve a otra)
    subprocess.run(["open" if ES_MAC else "xdg-open", enlace], env=entorno, timeout=20,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def centro_de_ventana(ventana: int) -> tuple[int, int] | None:
    """macOS y Linux: centro (en coordenadas de pantalla) de la ventana de adelante de esa app, o None.
    En Windows el monitor se busca por nombre (monitor_de_ventana)."""
    if ES_LINUX and ventana:
        return _seguro(lambda: linux.centro_de(ventana), None)
    if not ES_MAC or not ventana:
        return None
    return _seguro(lambda: _centro_mac(ventana), None)


def _seguro(funcion, si_falla):
    """Lo de macOS y Linux depende del sistema: si algo no está (otra versión, otro escritorio), se sigue sin eso."""
    try:
        return funcion()
    except (OSError, AttributeError, ValueError, TypeError, LookupError, subprocess.SubprocessError):
        return si_falla


# --- las ventanas de la isla y la mascota -------------------------------------------------

def argumentos_qt() -> list[str]:
    """Lo que se le agrega a QApplication en los procesos de la isla y la mascota (Linux: que vayan por X11)."""
    return linux.argumentos_qt() if ES_LINUX else []


def sin_pantalla() -> bool:
    return ES_LINUX and linux.sin_pantalla()


def _en_x11() -> bool:
    from PyQt6.QtGui import QGuiApplication

    return ES_LINUX and QGuiApplication.platformName() == "xcb"


def sin_gestor(ventana) -> None:
    """Linux: la ventana (VentanaAjustada) no la maneja el escritorio, así queda donde se la pone, arriba de todo y
    en todos los espacios de trabajo. Va antes de mostrarla, con su tamaño ya puesto."""
    if _en_x11():
        from PyQt6.QtCore import Qt

        ventana.setWindowFlag(Qt.WindowType.BypassWindowManagerHint, True)
        if linux.ignora_las_herramientas():
            otras = ventana.windowFlags() & ~Qt.WindowType.WindowType_Mask
            ventana.setWindowFlags(otras | Qt.WindowType.Window)
        if not linux.respeta_la_zona_del_mouse():
            ventana.activar_recorte()


def recibir_mouse_en(ventana, cajas: list) -> None:
    """Linux: solo esas cajas (QRectF, en coordenadas de la ventana) reciben el mouse; lo transparente lo deja
    pasar. En Windows ya es así; en macOS lo hace dejar_pasar_mouse."""
    if not _en_x11() or ventana.recorte() is not None:
        # La que se achica no necesita zona, y no se pueden mezclar: XWayland (desde la 24.1) sí se la pasa a Sway,
        # y mientras la ventana cambia de tamaño queda corrida y el mouse "se va" con el puntero encima.
        return
    k, desfase = ventana.devicePixelRatioF(), ventana.desfase()
    fisicas = []
    for caja in (c.translated(-desfase) for c in cajas):
        x, y = max(0, round(caja.left() * k)), max(0, round(caja.top() * k))
        ancho, alto = round(caja.right() * k) - x, round(caja.bottom() * k) - y
        if ancho > 0 and alto > 0:
            fisicas.append((x, y, ancho, alto))
    clave = (int(ventana.winId()), tuple(fisicas))
    if getattr(ventana, "_zona_del_mouse", None) != clave:
        ventana._zona_del_mouse = clave
        _seguro(lambda: linux.recibir_mouse_en(clave[0], fisicas), None)


def dejar_pasar_mouse(ventana, pasar: bool) -> None:
    """macOS: con pasar=True los clics van a lo que hay detrás de la ventana. Ahí lo transparente también recibe el
    mouse, así que la isla lo prende cuando el puntero no está sobre su cuerpo."""
    if not ES_MAC:
        return
    from PyQt6.QtGui import QGuiApplication

    if QGuiApplication.platformName() != "cocoa":  # (en las pruebas winId no es una vista de macOS)
        return
    clave = (int(ventana.winId()), pasar)
    if getattr(ventana, "_deja_pasar_mouse", None) == clave:
        return

    def ajustar():
        with _Pileta():
            nativa = _enviar(ctypes.c_void_p(clave[0]), "window")
            if nativa:
                _enviar(nativa, "setIgnoresMouseEvents:", pasar, tipo=None, tipos=(ctypes.c_bool,))
                ventana._deja_pasar_mouse = clave

    _seguro(ajustar, None)


def techo_real(ventana) -> int | None:
    """macOS: dónde quedó de verdad el borde de arriba de la ventana (en las coordenadas de Qt). No la deja pasar por
    encima de la barra de menús, y Qt puede creer que sí se movió. None en los demás sistemas."""
    if not ES_MAC:
        return None
    from PyQt6.QtGui import QGuiApplication

    if QGuiApplication.platformName() != "cocoa":
        return None

    def medir():
        with _Pileta():
            nativa = _enviar(ctypes.c_void_p(int(ventana.winId())), "window")
            if not nativa:
                return None
            r = _enviar(nativa, "frame", tipo=_CGRect)
            return round(QGuiApplication.primaryScreen().geometry().height() - r.origin.y - r.size.height)

    return _seguro(medir, None)


def muesca(pantalla):
    """La muesca de la cámara de esa pantalla (QRectF, en las coordenadas de Qt), o None si no tiene."""
    if not ES_MAC or not pantalla:
        return None
    from PyQt6.QtCore import QRectF
    from PyQt6.QtGui import QGuiApplication

    if QGuiApplication.platformName() != "cocoa":
        return None
    todo, alto_principal = pantalla.geometry(), QGuiApplication.primaryScreen().geometry().height()

    def medir():
        with _Pileta():
            pantallas = _enviar(_clase("NSScreen"), "screens")
            for i in range(_enviar(pantallas, "count", tipo=ctypes.c_ulong)):
                s = _enviar(pantallas, "objectAtIndex:", i, tipos=(ctypes.c_ulong,))
                r = _enviar(s, "frame", tipo=_CGRect)
                suya = (r.origin.x, alto_principal - r.origin.y - r.size.height, r.size.width, r.size.height)
                if any(abs(a - b) > 1 for a, b in zip(suya, (todo.x(), todo.y(), todo.width(), todo.height()))):
                    continue
                if not _enviar(s, "respondsToSelector:", _selector("auxiliaryTopLeftArea"), tipo=ctypes.c_bool,
                               tipos=(ctypes.c_void_p,)):
                    return None  # antes de macOS 12
                alto = _enviar(s, "safeAreaInsets", tipo=_NSEdgeInsets).top
                izquierda = _enviar(s, "auxiliaryTopLeftArea", tipo=_CGRect).size.width
                derecha = _enviar(s, "auxiliaryTopRightArea", tipo=_CGRect).size.width
                if alto <= 0 or izquierda <= 0 or derecha <= 0:
                    return None
                # (el ancho, exacto: chica tiene que coincidir con ella; el alto, el de la barra de menús)
                return QRectF(todo.x() + izquierda, todo.y(), todo.width() - derecha - izquierda, math.ceil(alto))
        return None

    return _seguro(medir, None)


def alguna_muesca():
    """La de la primera pantalla que tenga, o None."""
    if not ES_MAC:
        return None
    from PyQt6.QtGui import QGuiApplication

    return next((n for n in map(muesca, QGuiApplication.screens()) if n is not None), None)


def sobre_la_barra_de_menus(ventana, encima: bool) -> None:
    """macOS: con encima=True la ventana se dibuja sobre la barra de menús (y así puede llegar al borde de arriba de
    la pantalla, al lado de la muesca); con False vuelve a su nivel de siempre."""
    if not ES_MAC:
        return
    from PyQt6.QtGui import QGuiApplication

    if QGuiApplication.platformName() != "cocoa" or not (encima or hasattr(ventana, "_nivel_normal")):
        return

    def ajustar():
        with _Pileta():
            nativa = _enviar(ctypes.c_void_p(int(ventana.winId())), "window")
            if not nativa:
                return
            actual = _enviar(nativa, "level", tipo=ctypes.c_long)
            if actual != NIVEL_MUESCA:
                ventana._nivel_normal = actual
            nivel = NIVEL_MUESCA if encima else ventana._nivel_normal
            if actual != nivel:
                _enviar(nativa, "setLevel:", nivel, tipo=None, tipos=(ctypes.c_long,))

    _seguro(ajustar, None)


def preparar_icono(atender) -> None:
    """Linux: lo que hace el ícono al arrancar: en KDE, vigilar las ventanas; y esperar su lugar en la barra."""
    _seguro(linux.vigilar_kwin, False)
    _seguro(lambda: linux.esperar_bandeja(atender), None)


def cerrar_icono() -> None:
    if ES_LINUX:
        _seguro(linux.soltar_kwin, None)


def ve_el_mouse_afuera() -> bool:
    """¿Se sabe dónde está el mouse cuando no está sobre una ventana nuestra? En Wayland no: queda la última
    posición conocida."""
    return not (ES_LINUX and linux.en_wayland())


def seguir_mouse(ventana, al_cambiar) -> None:
    """Wayland: llama a al_cambiar(adentro) cuando el mouse entra o sale de la ventana (ya creada).

    Con enterEvent no alcanza: al mostrar la ventana, Qt y XWayland avisan que entró si la última posición conocida
    del mouse cae adentro, y acá esa posición puede ser vieja. Que está adentro lo dice que se mueva."""
    from PyQt6.QtCore import QEvent, QObject

    if ve_el_mouse_afuera() or getattr(ventana, "_filtro_mouse", None) or not ventana.windowHandle():
        return

    class Filtro(QObject):
        def eventFilter(self, _objeto, evento) -> bool:
            if evento.type() in (QEvent.Type.MouseMove, QEvent.Type.Leave):
                al_cambiar(evento.type() == QEvent.Type.MouseMove)
            return False

    ventana._filtro_mouse = Filtro(ventana)
    ventana.windowHandle().installEventFilter(ventana._filtro_mouse)


def area_libre(pantalla):
    """El lugar de una pantalla sin la barra de tareas (QRect). Sway y Hyprland no le cuentan a X11 lo que ocupan
    sus barras (waybar): se les pregunta a ellos."""
    libre = pantalla.availableGeometry()
    datos = _seguro(lambda: linux.margenes(pantalla.name()), None) if _en_x11() else None
    if not datos or not datos[0]:
        return libre
    ancho, _alto, izquierda, arriba, derecha, abajo = datos
    todo = pantalla.geometry()
    k = todo.width() / ancho  # el escritorio puede medir en otra escala que X11
    return todo.adjusted(round(izquierda * k), round(arriba * k), -round(derecha * k), -round(abajo * k))


def sin_transparencia() -> bool:
    """Linux sin compositor (i3, openbox...): lo transparente se ve negro y hay que recortar la ventana."""
    return ES_LINUX and _seguro(linux.sin_compositor, False)


# --- macOS -------------------------------------------------------------------------
# Sin dependencias extra: CoreGraphics, CoreFoundation y el runtime de Objective-C, por ctypes.
# Ninguna de estas llamadas pide permisos (no se leen títulos ni contenido de ventanas ajenas).

BUNDLE_ID = "io.github.marescaa.wavemascot"
NIVEL_MUESCA = 25  # NSStatusWindowLevel: justo encima de la barra de menús
_mac: dict = {}


class _CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class _CGSize(ctypes.Structure):
    _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]


class _CGRect(ctypes.Structure):
    _fields_ = [("origin", _CGPoint), ("size", _CGSize)]


class _NSEdgeInsets(ctypes.Structure):
    _fields_ = [("top", ctypes.c_double), ("left", ctypes.c_double), ("bottom", ctypes.c_double),
                ("right", ctypes.c_double)]


def _bibliotecas() -> dict:
    """Carga una sola vez lo que se usa de macOS."""
    if _mac:
        return _mac
    vacio, entero = ctypes.c_void_p, ctypes.c_long
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
    ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")  # NSWorkspace, NSApplication...
    cf.CFArrayGetCount.restype, cf.CFArrayGetCount.argtypes = entero, (vacio,)
    cf.CFArrayGetValueAtIndex.restype, cf.CFArrayGetValueAtIndex.argtypes = vacio, (vacio, entero)
    cf.CFDictionaryGetValue.restype, cf.CFDictionaryGetValue.argtypes = vacio, (vacio, vacio)
    cf.CFNumberGetValue.restype, cf.CFNumberGetValue.argtypes = ctypes.c_bool, (vacio, entero, vacio)
    cf.CFRelease.argtypes = (vacio,)
    cg.CGWindowListCopyWindowInfo.restype = vacio
    cg.CGWindowListCopyWindowInfo.argtypes = (ctypes.c_uint32, ctypes.c_uint32)
    cg.CGRectMakeWithDictionaryRepresentation.restype = ctypes.c_bool
    cg.CGRectMakeWithDictionaryRepresentation.argtypes = (vacio, ctypes.POINTER(_CGRect))
    cg.CGGetActiveDisplayList.argtypes = (ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32),
                                          ctypes.POINTER(ctypes.c_uint32))
    cg.CGDisplayBounds.restype, cg.CGDisplayBounds.argtypes = _CGRect, (ctypes.c_uint32,)
    objc.objc_getClass.restype, objc.objc_getClass.argtypes = vacio, (ctypes.c_char_p,)
    objc.sel_registerName.restype, objc.sel_registerName.argtypes = vacio, (ctypes.c_char_p,)
    objc.objc_autoreleasePoolPush.restype = vacio
    objc.objc_autoreleasePoolPop.argtypes = (vacio,)
    objc.objc_allocateClassPair.restype = vacio
    objc.objc_allocateClassPair.argtypes = (vacio, ctypes.c_char_p, ctypes.c_size_t)
    objc.class_addMethod.restype = ctypes.c_bool
    objc.class_addMethod.argtypes = (vacio, vacio, vacio, ctypes.c_char_p)
    objc.objc_registerClassPair.argtypes = (vacio,)
    claves = {nombre: vacio.in_dll(cg, nombre).value
              for nombre in ("kCGWindowOwnerPID", "kCGWindowLayer", "kCGWindowBounds", "kCGWindowAlpha")}
    _mac.update(cf=cf, cg=cg, objc=objc, claves=claves, firmas={}, vivos=[])
    return _mac


def _clase(nombre: str):
    return _bibliotecas()["objc"].objc_getClass(nombre.encode())


def _selector(nombre: str):
    return _bibliotecas()["objc"].sel_registerName(nombre.encode())


def _enviar(objeto, selector: str, *args, tipo=ctypes.c_void_p, tipos=()):
    """objc_msgSend con los tipos de cada llamada (hace falta declararlos para que ande en Apple Silicon)."""
    b = _bibliotecas()
    clave = (tipo, tipos)
    if clave not in b["firmas"]:
        prototipo = ctypes.CFUNCTYPE(tipo, ctypes.c_void_p, ctypes.c_void_p, *tipos)
        # En las Mac con Intel, lo que devuelve una estructura grande (un CGRect) va por otra función.
        grande = isinstance(tipo, type) and issubclass(tipo, ctypes.Structure) and ctypes.sizeof(tipo) > 16
        funcion = "objc_msgSend_stret" if grande and platform.machine() == "x86_64" else "objc_msgSend"
        b["firmas"][clave] = prototipo((funcion, b["objc"]))
    return b["firmas"][clave](objeto, _selector(selector), *args)


class _Pileta:
    """Autorelease pool: los objetos que devuelve AppKit se liberan al salir del bloque."""

    def __enter__(self):
        self.pileta = _bibliotecas()["objc"].objc_autoreleasePoolPush()

    def __exit__(self, *_):
        _bibliotecas()["objc"].objc_autoreleasePoolPop(self.pileta)


def _nsapp():
    return _enviar(_clase("NSApplication"), "sharedApplication")


def _procesos_mac() -> dict[int, tuple[int, str]]:
    salida = subprocess.run(["/bin/ps", "-axo", "pid=,ppid=,comm="], capture_output=True, text=True,
                            timeout=10).stdout
    tabla: dict[int, tuple[int, str]] = {}
    for linea in salida.splitlines():
        partes = linea.split(None, 2)
        if len(partes) >= 2 and partes[0].isdigit() and partes[1].isdigit():
            tabla[int(partes[0])] = (int(partes[1]), (partes[2] if len(partes) > 2 else "").lower())
    return tabla


def _ventanas_mac(todas: bool = False) -> list[tuple[int, int, float, float, float, float]]:
    """(pid, capa, x, y, ancho, alto) de cada ventana, de la de adelante a la de atrás.
    todas=False: solo las que están en pantalla (no las minimizadas ni las de otros escritorios)."""
    b = _bibliotecas()
    cf, cg, k = b["cf"], b["cg"], b["claves"]
    # kCGWindowListOptionAll, o OnScreenOnly | ExcludeDesktopElements
    lista = cg.CGWindowListCopyWindowInfo(0 if todas else 1 | 16, 0)
    if not lista:
        return []
    encontradas = []
    try:
        for i in range(cf.CFArrayGetCount(lista)):
            d = cf.CFArrayGetValueAtIndex(lista, i)
            pid, capa, alfa, caja = ctypes.c_int64(), ctypes.c_int64(), ctypes.c_double(1.0), _CGRect()
            numeros = [cf.CFDictionaryGetValue(d, k[c])
                       for c in ("kCGWindowOwnerPID", "kCGWindowLayer", "kCGWindowAlpha")]
            limites = cf.CFDictionaryGetValue(d, k["kCGWindowBounds"])
            if not (numeros[0] and numeros[1] and limites):
                continue
            cf.CFNumberGetValue(numeros[0], 4, ctypes.byref(pid))  # kCFNumberSInt64Type
            cf.CFNumberGetValue(numeros[1], 4, ctypes.byref(capa))
            if numeros[2]:
                cf.CFNumberGetValue(numeros[2], 13, ctypes.byref(alfa))  # kCFNumberDoubleType
            if alfa.value > 0 and cg.CGRectMakeWithDictionaryRepresentation(limites, ctypes.byref(caja)):
                encontradas.append((pid.value, capa.value, caja.origin.x, caja.origin.y,
                                    caja.size.width, caja.size.height))
    finally:
        cf.CFRelease(lista)
    return encontradas


def _ventana_normal(capa: int, ancho: float, alto: float) -> bool:
    """Una ventana de documento o terminal (no un menú, un ícono de la barra ni un panelcito)."""
    return capa == 0 and ancho >= 100 and alto >= 60


def _pantallas_mac() -> list[tuple[float, float, float, float]]:
    cg = _bibliotecas()["cg"]
    ids, cuantas = (ctypes.c_uint32 * 16)(), ctypes.c_uint32()
    if cg.CGGetActiveDisplayList(16, ids, ctypes.byref(cuantas)) != 0:
        return []
    cajas = [cg.CGDisplayBounds(ids[i]) for i in range(cuantas.value)]
    return [(c.origin.x, c.origin.y, c.size.width, c.size.height) for c in cajas]


def _pid_al_frente() -> int:
    with _Pileta():
        app = _enviar(_enviar(_clase("NSWorkspace"), "sharedWorkspace"), "frontmostApplication")
        return _enviar(app, "processIdentifier", tipo=ctypes.c_int) if app else 0


def _pids_de_bundle(bundle: str) -> list[int]:
    with _Pileta():
        texto = _enviar(_clase("NSString"), "stringWithUTF8String:", bundle.encode(), tipos=(ctypes.c_char_p,))
        apps = _enviar(_clase("NSRunningApplication"), "runningApplicationsWithBundleIdentifier:", texto,
                       tipos=(ctypes.c_void_p,))
        cuantas = _enviar(apps, "count", tipo=ctypes.c_ulong) if apps else 0
        return [_enviar(_enviar(apps, "objectAtIndex:", i, tipos=(ctypes.c_ulong,)), "processIdentifier",
                        tipo=ctypes.c_int) for i in range(cuantas)]


def _anfitriona_mac() -> int:
    """El pid de la app (Terminal, iTerm2, VS Code, Claude...) de la que viene este proceso, o 0."""
    con_ventanas = {pid for pid, capa, _, _, w, h in _ventanas_mac(todas=True) if _ventana_normal(capa, w, h)}
    con_ventanas.discard(os.getpid())
    for pid in ancestros():
        if pid in con_ventanas:
            return pid
    # iTerm2 y otras terminales corren las sesiones en un proceso aparte que no es hijo de la app;
    # macOS deja en el entorno el bundle de la app desde la que se abrió la terminal.
    bundle = os.environ.get("__CFBundleIdentifier") or ""
    if bundle and bundle != BUNDLE_ID:
        for pid in _pids_de_bundle(bundle):
            if pid in con_ventanas:
                return pid
    return 0


def _pantalla_completa_mac() -> bool:
    """La app de adelante tiene una ventana que tapa un monitor entero (video, juego, presentación
    o una app en pantalla completa). Las ventanas maximizadas no cuentan: dejan ver la barra de menús."""
    frente = _pid_al_frente()
    if not frente or frente == os.getpid():
        return False
    pantallas = _pantallas_mac()
    for pid, capa, x, y, w, h in _ventanas_mac():
        if pid != frente or capa < 0:
            continue
        for px, py, pw, ph in pantallas:
            if x <= px + 1 and y <= py + 1 and x + w >= px + pw - 1 and y + h >= py + ph - 1:
                return True
    return False


def _centro_mac(pid: int) -> tuple[int, int] | None:
    for duena, capa, x, y, w, h in _ventanas_mac():
        if duena == pid and _ventana_normal(capa, w, h):
            return int(x + w / 2), int(y + h / 2)
    return None


def _app_de_pid(pid: int):
    return _enviar(_clase("NSRunningApplication"), "runningApplicationWithProcessIdentifier:", pid,
                   tipos=(ctypes.c_int,))


def _enfocar_mac(pid: int) -> bool:
    with _Pileta():
        app = _app_de_pid(pid)
        if not app:
            return False
        url = _enviar(app, "bundleURL")
        ruta = _enviar(_enviar(url, "path"), "UTF8String", tipo=ctypes.c_char_p) if url else None
    if ruta:  # por LaunchServices: macOS lo respeta aunque la mascota no sea la app activa
        if subprocess.run(["/usr/bin/open", "-a", ruta.decode()], capture_output=True, timeout=10).returncode == 0:
            return True
    with _Pileta():
        app = _app_de_pid(pid)
        # NSApplicationActivateAllWindows | NSApplicationActivateIgnoringOtherApps
        return bool(app) and bool(_enviar(app, "activateWithOptions:", 3, tipo=ctypes.c_bool,
                                          tipos=(ctypes.c_ulong,)))


# --- macOS: cómo se comporta cada proceso de la app ------------------------------------------

def app_de_fondo() -> None:
    """Mascota e ícono: sin ícono en el Dock ni menú propio (como una app de la barra de menús)."""
    if ES_MAC:
        _seguro(lambda: _enviar(_nsapp(), "setActivationPolicy:", 1, tipo=ctypes.c_bool,
                                tipos=(ctypes.c_long,)), None)


def app_con_ventana() -> None:
    """Ajustes: con ícono en el Dock y su menú, como cualquier ventana (en Windows, la barra de tareas)."""
    if ES_MAC:
        _seguro(lambda: _enviar(_nsapp(), "setActivationPolicy:", 0, tipo=ctypes.c_bool,
                                tipos=(ctypes.c_long,)), None)


def activar_esta_app() -> None:
    if ES_LINUX:
        _seguro(linux.traer_esta_app, None)
    if ES_MAC:
        _seguro(lambda: _enviar(_nsapp(), "activateIgnoringOtherApps:", True, tipo=None,
                                tipos=(ctypes.c_bool,)), None)


def ventana_flotante(winid: int) -> None:
    """La mascota en macOS: visible en todos los escritorios aunque la app no esté activa, y sin
    robarle el foco a la terminal al hacerle click (lo mismo que hace Windows con estas ventanas)."""
    if not ES_MAC or not winid:
        return

    def ajustar():
        with _Pileta():
            ventana = _enviar(ctypes.c_void_p(int(winid)), "window")
            if not ventana:
                return
            entero = ctypes.c_ulong
            actual = _enviar(ventana, "collectionBehavior", tipo=entero)
            # Fuera MoveToActiveSpace, Managed, Transient, ParticipatesInCycle, FullScreenPrimary y
            # FullScreenNone (algunas combinaciones tiran una excepción); se suman CanJoinAllSpaces,
            # Stationary, IgnoresCycle y FullScreenAuxiliary.
            nuevo = (actual & ~(2 | 4 | 8 | 32 | 128 | 512)) | 1 | 16 | 64 | 256
            _enviar(ventana, "setCollectionBehavior:", nuevo, tipo=None, tipos=(entero,))
            _enviar(ventana, "setHidesOnDeactivate:", False, tipo=None, tipos=(ctypes.c_bool,))
            mascara = _enviar(ventana, "styleMask", tipo=entero)
            _enviar(ventana, "setStyleMask:", mascara | 128, tipo=None, tipos=(entero,))  # NonactivatingPanel
            if _enviar(ventana, "respondsToSelector:", _selector("_setPreventsActivation:"), tipo=ctypes.c_bool,
                       tipos=(ctypes.c_void_p,)):
                _enviar(ventana, "_setPreventsActivation:", True, tipo=None, tipos=(ctypes.c_bool,))

    _seguro(ajustar, None)


def al_reabrir(funcion) -> None:
    """Llama a funcion cuando abren la app de nuevo estando ya abierta (Finder, Launchpad, Spotlight).

    macOS no lanza otro proceso: le avisa al que ya corre (la mascota o el ícono) con el evento
    "reopen". Se instala después de que arranque el loop de Qt, así reemplaza al de AppKit."""
    if not ES_MAC:
        return

    def instalar():
        b = _bibliotecas()
        objc = b["objc"]

        def recibir(_yo, _sel, _evento, _respuesta):
            try:
                funcion()
            except Exception:  # un error acá no puede tirar abajo la app
                pass

        imp = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(recibir)
        nombre = f"WaveMascotReabrir{os.getpid()}_{len(b['vivos'])}".encode()
        clase = objc.objc_allocateClassPair(_clase("NSObject"), nombre, 0)
        if not clase:
            return
        objc.class_addMethod(clase, _selector("reabrir:respuesta:"), ctypes.cast(imp, ctypes.c_void_p), b"v@:@@")
        objc.objc_registerClassPair(clase)
        oyente = _enviar(_enviar(clase, "alloc"), "init")
        gestor = _enviar(_clase("NSAppleEventManager"), "sharedAppleEventManager")
        _enviar(gestor, "setEventHandler:andSelector:forEventClass:andEventID:", oyente,
                _selector("reabrir:respuesta:"), int.from_bytes(b"aevt", "big"), int.from_bytes(b"rapp", "big"),
                tipo=None, tipos=(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32))
        b["vivos"].append((imp, oyente))  # que el callback no se libere mientras viva la app

    from PyQt6.QtCore import QTimer
    QTimer.singleShot(400, lambda: _seguro(instalar, None))
