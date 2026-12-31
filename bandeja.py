#!/usr/bin/env python3
"""Ícono de la mascota junto al reloj (en macOS, en la barra de menús).

Click: abre los ajustes. Click derecho: probar un aviso, No molestar (silencia los avisos hasta que
lo apagues) o silenciarlos una hora, prender la barra de sesiones de arriba al centro (barra.py),
elegir si arranca con Windows o salir. Lo abre el acceso directo de la carpeta Inicio
de Windows. En macOS el click abre el menú (como todos los íconos de la barra), arranca
al iniciar sesión con un LaunchAgent y el menú suma "Desinstalar".

Uso:  pythonw bandeja.py
"""

from __future__ import annotations

import ctypes
import functools
import os
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR))
import idiomas  # noqa: E402
import mascota as m  # noqa: E402
import pedidos  # noqa: E402
import sprites  # noqa: E402
import ventanas  # noqa: E402
from idiomas import t  # noqa: E402

from PyQt6.QtCore import QFileSystemWatcher, QSize, QTimer, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QIcon, QPixmap  # noqa: E402
from PyQt6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon  # noqa: E402

ACCESO_INICIO = (Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu"
                 / "Programs" / "Startup" / "WaveMascot.lnk")
if os.name != "nt":  # macOS: un LaunchAgent que abre el ícono al iniciar sesión; Linux: un .desktop
    import instalador  # noqa: E402
    ACCESO_INICIO = instalador.acceso_inicio()
CANAL_BANDEJA = m.CANAL + "-bandeja"
INDEFINIDO = m.INDEFINIDO  # 1/1/2100: "hasta que lo reactive"


def inicio_automatico() -> bool:
    return ACCESO_INICIO.exists()


def activar_inicio_automatico(activar: bool) -> None:
    """Crea o borra el acceso directo de la carpeta Inicio que abre este ícono."""
    if not activar:
        ACCESO_INICIO.unlink(missing_ok=True)
        return
    if m.MAC:
        app = m.bundle_app()
        partes = ([str(app / "Contents" / "MacOS" / "WaveMascot"), "bandeja"] if app
                  else [sys.executable, str(DIR / "bandeja.py")])
        instalador.crear_agente_inicio(ACCESO_INICIO, partes)
        return
    if m.LINUX:
        tipo, destino = instalador.esta_instalacion()
        instalador.crear_desktop(ACCESO_INICIO, tipo, destino)
        return
    exe = Path(sys.executable).with_name("pythonw.exe")
    ACCESO_INICIO.parent.mkdir(parents=True, exist_ok=True)
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:ACCESO); "
              "$s.TargetPath = $env:OBJETIVO; $s.Arguments = $env:ARGUMENTOS; "
              "$s.WorkingDirectory = $env:CARPETA; $s.IconLocation = $env:ICONO; "
              "$s.Description = $env:DESCRIPCION; $s.Save()")
    if m.CONGELADO:  # instalada con el .exe: el ícono es "WaveMascot.exe bandeja"
        objetivo, argumentos, carpeta = sys.executable, "bandeja", str(Path(sys.executable).parent)
    else:
        objetivo, argumentos, carpeta = str(exe if exe.exists() else sys.executable), f'"{DIR / "bandeja.py"}"', str(DIR)
    entorno = {**os.environ, "ACCESO": str(ACCESO_INICIO),
               "OBJETIVO": objetivo, "ARGUMENTOS": argumentos, "CARPETA": carpeta,
               "ICONO": str(m.ASSETS / "icono.ico"), "DESCRIPCION": "WaveMascot (ícono junto al reloj)"}
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], env=entorno,
                   check=True, timeout=30, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


def lanzar() -> None:
    m.lanzar_desacoplado([str(DIR / "bandeja.py")])  # si ya hay una, la nueva se cierra sola


def abrir_compania() -> None:
    m.lanzar_desacoplado([str(DIR / "mascota.py"), "--compania"])  # si ya está abierta, no se duplica


@functools.lru_cache
def icono_menu(silenciada: bool = False) -> QIcon:
    """El de la barra de menús de macOS: de un solo color, que el sistema pone blanco o negro como a los demás.
    Silenciada, más tenue."""
    icono = QIcon()
    for escala in (1, 2, 3):
        pixmap = QPixmap()
        pixmap.loadFromData(png(sprites.icono_menu(escala, 0.45 if silenciada else 1.0)))
        icono.addPixmap(pixmap)
    icono.setIsMask(True)
    return icono


def icono_mascota(color: str, grande: bool = False) -> QIcon:
    """grande: también en tamaños de Dock (macOS), con el margen de los íconos de Mac."""
    icono = QIcon()
    for escala in (1, 2, 3) + ((8, 16, 32) if grande else ()):
        pixmap = QPixmap()
        imagen = sprites.icono_app(16 * escala, color) if grande and escala >= 8 else sprites.icono_bandeja(color, escala)
        pixmap.loadFromData(png(imagen))
        icono.addPixmap(pixmap)
    return icono


def png(imagen) -> bytes:
    from io import BytesIO

    salida = BytesIO()
    imagen.save(salida, "PNG")
    return salida.getvalue()


class Bandeja(QSystemTrayIcon):
    version_nueva = pyqtSignal(object)  # lo que encontró la búsqueda de actualizaciones (o None)
    semana_lista = pyqtSignal(object, object)

    def __init__(self, isla=None):
        super().__init__()
        menu = QMenu()
        self.accion_actualizar = menu.addAction("")
        self.accion_actualizar.triggered.connect(self.actualizar_app)
        self.accion_actualizar.setVisible(False)
        self.separador_actualizar = menu.addSeparator()
        self.separador_actualizar.setVisible(False)
        self.accion_ajustes = menu.addAction("")
        self.accion_ajustes.triggered.connect(self.abrir_ajustes)
        menu.setDefaultAction(self.accion_ajustes)
        self.accion_probar = menu.addAction("")
        self.accion_probar.triggered.connect(self.probar)
        menu.addSeparator()
        # No molestar: un interruptor que silencia los avisos (pantalla y sonido) hasta apagarlo.
        self.accion_no_molestar = menu.addAction("")
        self.accion_no_molestar.setCheckable(True)
        self.accion_no_molestar.toggled.connect(lambda activo: self.silenciar(INDEFINIDO if activo else 0))
        self.accion_hora = menu.addAction("")
        self.accion_hora.triggered.connect(lambda: self.silenciar(time.time() + 3600))
        self.accion_reactivar = menu.addAction("")
        self.accion_reactivar.triggered.connect(lambda: self.silenciar(0))
        menu.addSeparator()
        self.accion_barra = menu.addAction("")
        self.accion_barra.setCheckable(True)
        self.accion_barra.toggled.connect(self.cambiar_barra)
        self.accion_mascota = menu.addAction("")
        self.accion_mascota.setCheckable(True)
        self.accion_mascota.toggled.connect(self.cambiar_mascota)
        self.accion_inicio = menu.addAction("")
        self.accion_inicio.setCheckable(True)
        self.accion_inicio.toggled.connect(self.cambiar_inicio)
        menu.addSeparator()
        self.accion_desinstalar = None
        if os.name != "nt":  # en macOS no hay menú Inicio: se desinstala desde acá
            self.accion_desinstalar = menu.addAction("")
            self.accion_desinstalar.triggered.connect(self.desinstalar)
        self.accion_salir = menu.addAction("")
        self.accion_salir.triggered.connect(QApplication.quit)
        # Al salir, la isla suelta los permisos que estaba mostrando (y la terminal los vuelve a preguntar).
        QApplication.instance().aboutToQuit.connect(lambda: self.barra and self.barra.cerrar())
        menu.aboutToShow.connect(self.actualizar)
        self.menu = menu
        self.setContextMenu(menu)
        self.activated.connect(self.al_activar)
        self.messageClicked.connect(self.al_tocar_mensaje)
        self.mensaje_de_version = False  # el último mensaje del sistema ofrecía una versión nueva
        self.mensaje_de_semana = False   # ... o tu semana con Claude

        m.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.vigia = QFileSystemWatcher([str(m.CONFIG_DIR)])  # config.json se reemplaza al guardar
        self.vigia.directoryChanged.connect(lambda _: QTimer.singleShot(200, self.actualizar))
        self.reloj = QTimer(self, interval=30_000, timeout=self.actualizar)  # vence el silencio
        self.reloj.start()
        # Si se había agotado el límite de uso, avisa cuando se renueva (mira la hora: aguanta la suspensión).
        self.timer_renovacion = QTimer(self, interval=20_000, timeout=self.revisar_renovacion)
        self.timer_renovacion.start()
        self.color = None
        self.nueva = None
        self.barra = isla
        self.iniciada = False  # al abrir la app la isla se prende sola: ahí no se avisa nada
        self.actualizar()
        self.iniciada = True
        # Versiones nuevas: un rato después de arrancar (no compite con el inicio de Windows) y cada 3 horas.
        self.version_nueva.connect(self.al_encontrar_version)
        self.timer_version = QTimer(self, interval=3 * 3600 * 1000, timeout=self.buscar_version)
        self.timer_version.start()
        QTimer.singleShot(90_000, self.buscar_version)
        # Los lunes, "Tu semana con Claude" (wrapped.py): un aviso por semana, cuando estás en la compu.
        self.semana_lista.connect(self.al_contar_semana)
        self.contando_semana = False
        self.semana_vista = None      # por si no se pudo anotar en el disco: no repetirla
        self.semana_desde = 0.0       # si falló, hasta cuándo no insistir (time.monotonic)
        self.timer_semana = QTimer(self, interval=5 * 60_000, timeout=self.revisar_semana)
        self.timer_semana.start()
        QTimer.singleShot(120_000, self.revisar_semana)

    def revisar_semana(self) -> None:
        if self.contando_semana or time.monotonic() < self.semana_desde:
            return
        import wrapped
        lunes = wrapped.toca_avisar()
        if not lunes or lunes == self.semana_vista or not self.se_puede_avisar_semana(m.cargar_config()):
            return
        self.contando_semana = True

        def contar():
            datos = None
            try:
                datos = wrapped.leer(lunes)
            except Exception:
                m.log("[bandeja] error contando la semana:\n" + traceback.format_exc())
            try:
                self.semana_lista.emit(lunes, datos)
            except RuntimeError:
                pass
        threading.Thread(target=contar, daemon=True).start()

    @staticmethod
    def se_puede_avisar_semana(config: dict) -> bool:
        """Si no estás o no hay que molestar, se vuelve a mirar en un rato."""
        return bool(config["uso"]["avisar_semana"] and (ventanas.segundos_inactivo() or 0) <= 120
                    and not m.motivo_para_no_avisar(config, {"hook_event_name": "Semana"}, "semana", None, 0))

    def al_contar_semana(self, lunes, datos) -> None:
        import wrapped
        self.contando_semana = False
        if datos is None:  # falló (quedó en el registro)
            self.semana_desde = time.monotonic() + 3 * 3600
            return
        config = m.cargar_config()
        if not self.se_puede_avisar_semana(config):  # cambió mientras se leía
            return
        if not wrapped.anotar_avisada(lunes):
            self.semana_vista = lunes
        if not wrapped.alcanza(datos):
            m.log("[bandeja] semana con poco uso: no se avisa")
            return
        sonido = config["sonidos"].get("listo", "ninguno") if config["sonido"] else ""
        titulo, cuando = t("Tu semana con Claude"), wrapped.fechas(lunes, corta=True)
        if self.barra is not None and config["avisos_en"] != "mascota" and pedidos.isla_viva(m.AVISOS):
            self.barra.encolar_aviso({"estado": "semana", "titulo": titulo, "mensaje": t("Tocá para verla"),
                                      "detalle": cuando, "segundos": 12, "sonido": sonido, "abrir": "wrapped"})
            m.log("[bandeja] tu semana está lista: aviso a la Dynamic Island")
            return
        self.mensaje_de_version, self.mensaje_de_semana = False, True
        self.showMessage(titulo, f"{t('Tocá para verla')} · {cuando}", self.icono_normal, 12000)
        m.log("[bandeja] tu semana está lista: aviso del sistema")

    def buscar_version(self) -> None:
        def buscar():
            import actualizacion
            try:
                info = actualizacion.revisar_y_avisar()
            except actualizacion.ErrorActualizacion as e:
                m.log(f"[bandeja] {e}")
                info = self.nueva  # sin conexión: queda lo que ya se sabía
            try:
                self.version_nueva.emit(info)
            except RuntimeError:
                pass
        threading.Thread(target=buscar, daemon=True).start()

    def al_encontrar_version(self, info) -> None:
        self.nueva = info
        self.actualizar()
        if info and info.get("avisar"):  # la mascota está apagada: lo dice el ícono
            self.mensaje_de_version, self.mensaje_de_semana = True, False
            self.showMessage(t("¡Hay una versión nueva de WaveMascot!"),
                             t("Versión {version}", version=info["version"]) + " · "
                             + t("Tenés la {version}", version=m.__version__), self.icono_normal, 12000)

    def al_tocar_mensaje(self) -> None:
        if self.mensaje_de_version:
            self.actualizar_app()
        elif self.mensaje_de_semana:
            import wrapped
            wrapped.abrir()

    def actualizar_app(self) -> None:
        if os.name == "nt":
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
        m.lanzar_desacoplado([str(DIR / "ajustes.py"), "--actualizar"])

    def revisar_renovacion(self) -> None:
        if m.renovacion_vencida():
            try:
                config = m.cargar_config()
                idiomas.usar(config["idioma"])
                m.avisar_renovacion(config)
            except Exception:
                m.log("error al avisar la renovación:\n" + traceback.format_exc())

    def actualizar(self) -> None:
        config = m.cargar_config()
        idiomas.usar(config["idioma"])  # los textos siguen al idioma de los ajustes
        for accion, texto in ((self.accion_ajustes, "Abrir ajustes"), (self.accion_probar, "Probar aviso"),
                              (self.accion_no_molestar, "No molestar"),
                              (self.accion_hora, "Silenciar por 1 hora"),
                              (self.accion_mascota, "Mascota"),
                              (self.accion_barra, "Dynamic Island (barra de sesiones)"),
                              (self.accion_inicio, "Abrir al iniciar Windows"), (self.accion_salir, "Salir")):
            accion.setText(t(texto))
        if os.name != "nt":
            self.accion_inicio.setText(t("Abrir al iniciar sesión"))
            self.accion_desinstalar.setText(t("Desinstalar {nombre}…", nombre="WaveMascot"))
        hay_nueva = bool(self.nueva)
        self.accion_actualizar.setVisible(hay_nueva)
        self.separador_actualizar.setVisible(hay_nueva)
        if hay_nueva:
            self.accion_actualizar.setText(t("⬆ Actualizar a la versión {version}…", version=self.nueva["version"]))
        silenciada = m.silenciada(config)
        if config["aspecto"]["color"] != self.color:
            self.color = config["aspecto"]["color"]
            self.icono_normal = icono_mascota(self.color)
            self.icono_gris = QIcon(self.icono_normal.pixmap(QSize(32, 32), QIcon.Mode.Disabled))
        if m.MAC:
            self.setIcon(icono_menu(silenciada))
        else:
            self.setIcon(self.icono_gris if silenciada else self.icono_normal)
        no_molestar = m.no_molestar_ahora(config)
        if not silenciada:
            estado = t("avisos activos")
        elif no_molestar:
            estado = t("No molestar")
        else:
            estado = t("silenciada hasta las {hora}",
                       hora=f"{datetime.fromtimestamp(config['silenciado_hasta']):%H:%M}")
        self.setToolTip(f"WaveMascot: {estado}" + (f"\n{t('Hay una versión nueva')}" if hay_nueva else ""))
        self.accion_hora.setVisible(not silenciada)
        self.accion_reactivar.setVisible(silenciada and not no_molestar)  # silenciada por una hora
        self.accion_reactivar.setText(t("Reactivar avisos ({estado})", estado=estado))
        for accion, marcada in ((self.accion_inicio, inicio_automatico()),
                                (self.accion_mascota, config["mascota"]),
                                (self.accion_no_molestar, no_molestar),
                                (self.accion_barra, config["barra"]["activa"])):
            accion.blockSignals(True)
            accion.setChecked(marcada)
            accion.blockSignals(False)
        self.mostrar_barra(config["barra"]["activa"])

    def mostrar_barra(self, activa: bool) -> None:
        if activa and self.barra is None:
            import barra
            self.barra = barra.Barra()
            self.barra.mostrar()
            m.log("[bandeja] barra de sesiones abierta")
            if self.iniciada:  # la prendiste a mano (desde este menú o desde los ajustes)
                self.avisar_si_no_aparece(self.barra, time.monotonic())
        elif not activa and self.barra is not None:
            self.barra.apagar()
            self.barra.deleteLater()
            self.barra = None

    def avisar_si_no_aparece(self, barra, desde: float, repasada: bool = False) -> None:
        """La prendiste a mano pero no aparece porque no hay ningún chat activo y está "Esconderla si no hay
        ningún chat activo": se avisa, así no parece rota. Espera a que la isla repase la primera lectura de los
        chats (trabajaban deja de ser None en ese repaso; hasta entonces se cree sin chats), y un repaso más:
        ese primero pudo tomar la foto vacía justo antes de que el lector terminara (tic repasa cada 1 s)."""
        if barra is not self.barra:
            return  # se apagó (o se volvió a prender) mientras tanto
        if barra.trabajaban is None or not repasada:
            if time.monotonic() - desde < 15:
                listo = barra.trabajaban is not None
                QTimer.singleShot(1200 if listo else 300, lambda: self.avisar_si_no_aparece(barra, desde, listo))
            return
        if barra.hay_pantalla_completa() or not barra.debe_esconderse():
            return  # aparece (o se esconde por la pantalla completa, que es otra cosa)
        m.log("[bandeja] isla prendida sin chats activos: no aparece hasta que se mueva uno")
        self.mensaje_de_version = self.mensaje_de_semana = False
        self.showMessage("WaveMascot",
                         t("No tenés ningún chat activo y está activado \"{opcion}\", así que la Dynamic Island no "
                           "va a aparecer aunque la prendas. Vuelve sola apenas un chat se mueve.",
                           opcion=t("Esconderla si no hay ningún chat activo")),
                         self.icono_normal, 8000)

    def cambiar_barra(self, activa: bool) -> None:
        config = m.cargar_config()
        config["barra"]["activa"] = activa
        m.guardar_config(config)
        self.actualizar()

    def al_activar(self, motivo) -> None:
        if m.MAC:  # en la barra de menús el click ya abre el menú, que empieza con "Abrir ajustes"
            return
        if motivo in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.abrir_ajustes()

    def abrir_ajustes(self) -> None:
        if os.name == "nt":  # el click es nuestro: dejamos que la ventana de ajustes tome el foco
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
        m.lanzar_desacoplado([str(DIR / "ajustes.py")])

    def probar(self) -> None:
        m.lanzar_desacoplado([str(DIR / "mascota.py"), "--estado=listo", "--forzar",
                              "--detalle=" + t("Prueba desde el ícono")])

    def silenciar(self, hasta: float) -> None:
        config = m.cargar_config()
        config["silenciado_hasta"] = hasta
        m.guardar_config(config)
        m.log(f"[bandeja] silenciado_hasta={hasta:.0f}")
        self.actualizar()

    def cambiar_mascota(self, prendida: bool) -> None:
        """La compañera abierta se va sola al ver la mascota apagada en la config; al prenderla hay que abrirla."""
        config = m.cargar_config()
        m.prender_mascota(config, prendida)
        m.guardar_config(config)
        if prendida and config["modo"] == "compania":
            abrir_compania()
        self.actualizar()

    def cambiar_inicio(self, activar: bool) -> None:
        try:
            activar_inicio_automatico(activar)
        except (OSError, subprocess.SubprocessError) as e:
            m.log(f"[bandeja] no se pudo cambiar el inicio automático: {e}")
        self.actualizar()

    def desinstalar(self) -> None:
        """macOS y Linux: el desinstalador pregunta antes; si se confirma, cierra también este ícono."""
        lanzar_desinstalador()


def lanzar_desinstalador(*opciones: str) -> None:
    if m.CONGELADO:
        m.lanzar_desacoplado(["desinstalar", *opciones], suelto=True)
    else:
        m.lanzar_desacoplado([str(DIR / "instalador.py"), "desinstalar", "--dialogos", *opciones], suelto=True)


def main() -> int:
    # Un error se registra en el log; no cierra el ícono (PyQt6 aborta ante errores no atrapados).
    sys.excepthook = lambda tipo, valor, tb: m.log("[bandeja] error:\n" + "".join(
        traceback.format_exception(tipo, valor, tb)))
    if ventanas.sin_pantalla():  # por ssh: Qt cerraría el proceso de golpe
        m.log("[bandeja] no hay escritorio donde abrirse")
        return 0
    if m.MAC:  # solo el ícono de la barra de menús, sin ícono en el Dock
        os.environ["QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM"] = "1"
    app = QApplication(sys.argv[:1] + ventanas.argumentos_qt())
    app.setQuitOnLastWindowClosed(False)
    ventanas.app_de_fondo()
    if "--ajustes" in sys.argv[1:]:  # Linux: "WaveMascot" en el menú de aplicaciones
        m.lanzar_desacoplado([str(DIR / "ajustes.py")])
    s = QLocalSocket()
    s.connectToServer(CANAL_BANDEJA)
    if s.waitForConnected(300):
        return 0  # ya hay un ícono
    servidor = QLocalServer()
    m.escuchar(servidor, CANAL_BANDEJA)
    # macOS: abrir WaveMascot.app con el ícono ya corriendo le avisa a este proceso (se abren los ajustes).
    ventanas.al_reabrir(m.reabrir_app)
    isla = None
    if m.LINUX:
        config = m.cargar_config()
        idiomas.usar(config["idioma"])
        if config["barra"]["activa"]:  # la isla no espera a que haya lugar para el ícono (en GNOME puede no haber nunca)
            import barra
            isla = barra.Barra()
            isla.mostrar()
            m.log("[bandeja] barra de sesiones abierta")
        ventanas.preparar_icono(app.processEvents)
    for _ in range(30):  # al iniciar Windows la barra de tareas puede tardar en estar lista
        if m.LINUX or QSystemTrayIcon.isSystemTrayAvailable():
            break  # (en Linux ya se esperó)
        time.sleep(1)
    bandeja = Bandeja(isla)
    bandeja.show()
    m.log("[bandeja] ícono junto al reloj activo")
    config = m.cargar_config()
    if config["mascota"] and config["modo"] == "compania":  # al iniciar Windows, la compañera vuelve a su lugar
        abrir_compania()
    codigo = app.exec()
    ventanas.cerrar_icono()
    servidor.close()
    return codigo


if __name__ == "__main__":
    try:
        codigo = main()
    except Exception:
        m.log("[bandeja] error:\n" + traceback.format_exc())
        codigo = 1
    os._exit(codigo)
