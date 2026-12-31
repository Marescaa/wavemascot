"""Pruebas del merge de hooks del instalador: python -m unittest discover tests"""

from __future__ import annotations

import json
import os
import plistlib
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import instalador  # noqa: E402

AJENOS = {
    "model": "opus",
    "permissions": {"allow": ["Bash(git status)"]},
    "hooks": {
        "Stop": [{"hooks": [{"type": "command", "command": "echo listo >> ~/log.txt"}]}],
        "Notification": [{"matcher": "permission_prompt",
                          "hooks": [{"type": "command", "command": "notify-send hola", "timeout": 5}]}],
        "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python ~/guardia.py"}]}],
    },
}
# Los hooks de una instalación anterior de la mascota (a mano, en otra carpeta).
VIEJA = '"C:/Python314/pythonw.exe" "C:/Users/x/.claude/mascota/mascota.py" --estado listo'


def hooks_planos(settings: dict) -> list:
    """Cada hook como (evento, matcher, hook), sin importar cómo estén agrupados."""
    return sorted(json.dumps([evento, grupo.get("matcher"), hook], sort_keys=True)
                  for evento, grupos in (settings.get("hooks") or {}).items()
                  for grupo in grupos for hook in grupo.get("hooks", []))


class Instalador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        raiz = Path(self.tmp.name).resolve()  # (en macOS la carpeta temporal es un enlace)
        self.claude = raiz / ".claude"
        self.destino = raiz / "Programs" / "WaveMascot"
        self.destino.mkdir(parents=True)
        (self.destino / "mascota.py").write_text("")
        entorno = {"APPDATA": str(raiz / "AppData"), "USERPROFILE": str(raiz), "HOME": str(raiz)}
        self.entorno = mock.patch.dict(os.environ, entorno)
        self.entorno.start()
        for variable in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "CODEX_HOME"):  # nunca las carpetas de verdad
            os.environ.pop(variable, None)
        self.escritorio = raiz / "Desktop"  # nunca el escritorio de verdad
        self.falso_escritorio = mock.patch.object(instalador, "escritorio", lambda: self.escritorio)
        self.falso_escritorio.start()
        self.sin_procesos = mock.patch.object(instalador, "detener_procesos", lambda destino: None)
        self.sin_procesos.start()
        self.cwd = os.getcwd()

    def tearDown(self):
        os.chdir(self.cwd)
        self.sin_procesos.stop()
        self.falso_escritorio.stop()
        self.entorno.stop()
        self.tmp.cleanup()

    @property
    def settings(self) -> Path:
        return self.claude / "settings.json"

    def escribir(self, datos) -> None:
        self.claude.mkdir(parents=True, exist_ok=True)
        texto = datos if isinstance(datos, str) else json.dumps(datos, indent=2)
        self.settings.write_text(texto, encoding="utf-8")

    def leer(self) -> dict:
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def test_actualizar_no_cambia_la_mascota_de_quien_nunca_toco_los_ajustes(self):
        """Sin config.json valían los valores de antes (la mascota avisa); los nuevos son solo para los nuevos."""
        config = Path(self.tmp.name) / ".wavemascot" / "config.json"
        instalador.conservar_mascota({})  # instalación nueva
        instalador.conservar_mascota({"version": "1.5.0"})
        self.assertFalse(config.exists())
        instalador.conservar_mascota({"version": "1.4.13"})
        self.assertEqual(json.loads(config.read_text(encoding="utf-8")), {"mascota": True, "avisos_en": "mascota"})
        config.write_text('{"tema": "claro"}', encoding="utf-8")  # ya tenía la suya: no se toca
        instalador.conservar_mascota({"version": "1.4.13"})
        self.assertEqual(config.read_text(encoding="utf-8"), '{"tema": "claro"}')

    def test_un_hooks_json_raro_de_codex_no_rompe_nada(self):
        codex = Path(self.tmp.name) / ".codex"
        codex.mkdir(exist_ok=True)
        for contenido in ('{"hooks": {}}'.encode("utf-16"), b'{"hooks": {"Stop": [{"hooks": 5}]}}', b"[]", b"{"):
            (codex / "hooks.json").write_bytes(contenido)
            self.assertFalse(instalador.codex_conectado("fuente", self.destino))
        (codex / "hooks.json").write_text('{"description": "x \\ud83d", "hooks": {}}', encoding="utf-8")
        instalador.conectar_codex("fuente", self.destino)
        self.assertTrue(instalador.codex_conectado("fuente", self.destino))
        (codex / "hooks.json").write_bytes('{"hooks": {}}'.encode("utf-16"))
        self.instalar()  # avisa en el informe y sigue
        self.assertTrue(instalador.ruta_manifiesto(self.destino).exists())
        self.assertEqual((codex / "hooks.json").read_bytes(), '{"hooks": {}}'.encode("utf-16"))

    def test_rutas_con_caracteres_de_la_terminal(self):
        for nombre in ("a(b)", "ana's", "a $HOME b", "Ana Perez"):
            destino = Path(self.tmp.name) / nombre / "WaveMascot"
            for sistema in ("LINUX", "WINDOWS"):
                with mock.patch.object(instalador, "MAC", False), mock.patch.object(instalador, "LINUX", sistema == "LINUX"):
                    comando = instalador.comando_hook("exe", destino, "listo", "codex")
                    self.assertTrue(instalador.es_hook_nuestro({"command": comando}), comando)
                    self.assertIn(f"/{nombre}/".lower(), instalador.comando_normalizado({"command": comando}))
                    if sistema == "WINDOWS":
                        self.assertTrue(comando.startswith("cmd /c call \""), comando)

    def test_actualizar_borra_la_llave_de_telegram(self):
        carpeta = Path(self.tmp.name) / ".wavemascot"
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "config.json").write_text(json.dumps({"tema": "claro", "celular": {"llave": "secreta"}}), encoding="utf-8")
        self.instalar()
        self.assertEqual(json.loads((carpeta / "config.json").read_text(encoding="utf-8")), {"tema": "claro"})
        self.assertFalse([a for a in carpeta.rglob("*") if a.is_file() and "secreta" in a.read_text("utf-8", "ignore")])

    def instalar(self):
        return instalador.configurar("fuente", self.destino, self.claude, sin_inicio=True)

    def desinstalar(self):
        return instalador.desinstalar(self.destino, self.claude)

    def backups(self) -> list[Path]:
        return sorted(self.claude.glob("settings.json.bak-*"))

    def nuestros(self, settings: dict, evento: str) -> list:
        return [h for g in settings["hooks"].get(evento, []) for h in g["hooks"] if instalador.es_hook_nuestro(h)]

    # -----------------------------------------------------------------------------------

    def test_conserva_hooks_existentes_y_hace_backup(self):
        self.escribir(AJENOS)
        self.instalar()
        nuevo = self.leer()
        for evento, grupos in AJENOS["hooks"].items():  # lo tuyo queda primero y sin cambios
            self.assertEqual(nuevo["hooks"][evento][:len(grupos)], grupos)
        self.assertEqual(nuevo["model"], "opus")
        self.assertEqual(nuevo["permissions"], AJENOS["permissions"])
        for evento in instalador.HOOKS:
            self.assertEqual(len(self.nuestros(nuevo, evento)), 1, evento)
        self.assertTrue(self.nuestros(nuevo, "UserPromptSubmit")[0]["async"])
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual(json.loads(self.backups()[0].read_text(encoding="utf-8")), AJENOS)

    def test_desinstalar_deja_todo_como_estaba(self):
        self.escribir(AJENOS)
        self.instalar()
        self.desinstalar()
        self.assertEqual(self.leer(), AJENOS)
        self.assertFalse(self.destino.exists())

    def test_desde_los_ajustes_espera_y_no_vuelve_a_preguntar(self):
        orden = []
        with mock.patch.object(instalador, "mensaje", lambda *a, pregunta=False, **k: orden.append(
                "pregunta" if pregunta else "listo") or True), \
                mock.patch.object(instalador, "esperar_proceso", lambda pid: orden.append(pid)), \
                mock.patch.object(instalador, "desinstalar", lambda *a: orden.append(a[2]) or ["ok"]):
            instalador.main(["desinstalar", "--dialogos", "--destino", str(self.destino), "--confirmado",
                             "--despues-de", "1234", "--borrar-config"])
        self.assertEqual(orden, [1234, True, "listo"])

    def test_esperar_proceso(self):
        with subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1)"]) as p:
            antes = time.monotonic()
            instalador.esperar_proceso(p.pid, 0.2)  # sigue vivo: no espera más que eso
            self.assertLess(time.monotonic() - antes, 0.9)
            if os.name == "nt":  # (en los demás, un hijo sin recoger sigue figurando)
                instalador.esperar_proceso(p.pid)
                self.assertIsNotNone(p.poll())
        antes = time.monotonic()
        instalador.esperar_proceso(p.pid)  # ya no existe: sigue de largo
        self.assertLess(time.monotonic() - antes, 1)

    def test_respeta_saltos_de_linea_y_formato(self):
        for salto in ("\n", "\r\n"):
            with self.subTest(salto=repr(salto)):
                original = (json.dumps(AJENOS, indent=2) + "\n").replace("\n", salto).encode()
                self.claude.mkdir(parents=True, exist_ok=True)
                self.settings.write_bytes(original)
                self.destino.mkdir(parents=True, exist_ok=True)
                (self.destino / "mascota.py").write_text("")
                self.instalar()
                self.assertEqual(b"\r\n" in self.settings.read_bytes(), salto == "\r\n")
                self.desinstalar()
                self.assertEqual(self.settings.read_bytes(), original)

    def test_reinstalar_no_duplica(self):
        self.escribir(AJENOS)
        self.instalar()
        self.instalar()
        for evento in instalador.HOOKS:
            self.assertEqual(len(self.nuestros(self.leer(), evento)), 1, evento)
        self.desinstalar()
        self.assertEqual(self.leer(), AJENOS)

    def test_sin_settings_lo_crea_y_lo_borra(self):
        self.instalar()
        self.assertEqual(set(self.leer()["hooks"]), set(instalador.HOOKS))
        self.assertEqual(self.backups(), [])
        self.desinstalar()
        self.assertFalse(self.settings.exists())

    def test_settings_creado_y_despues_editado_se_conserva(self):
        self.instalar()
        datos = self.leer()
        datos["model"] = "sonnet"
        self.escribir(datos)
        self.desinstalar()
        self.assertEqual(self.leer(), {"model": "sonnet"})

    def test_hooks_vacios_previos_se_respetan(self):
        self.escribir({"hooks": {"Stop": []}})
        self.instalar()
        self.desinstalar()
        self.assertEqual(self.leer(), {"hooks": {"Stop": []}})

    def test_json_invalido_no_se_toca(self):
        self.escribir('{"hooks": {"Stop": [ }')
        antes = self.settings.read_bytes()
        with self.assertRaises(instalador.ErrorInstalacion):
            self.instalar()
        self.assertEqual(self.settings.read_bytes(), antes)
        self.assertEqual(self.backups(), [])

    def test_reemplaza_una_version_anterior_y_la_repone(self):
        original = json.loads(json.dumps(AJENOS))
        original["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": VIEJA, "timeout": 10}]})
        original["hooks"]["Notification"][0]["hooks"].append(  # mezclado con un hook tuyo
            {"type": "command", "command": VIEJA.replace("listo", "permiso")})
        self.escribir(original)
        self.instalar()
        nuevo = self.leer()
        self.assertNotIn(VIEJA, json.dumps(nuevo))  # una sola mascota por evento
        self.assertEqual(len(self.nuestros(nuevo, "Stop")), 1)
        self.assertIn("notify-send hola", json.dumps(nuevo))
        self.desinstalar()
        self.assertEqual(hooks_planos(self.leer()), hooks_planos(original))

    def test_comando_mascota(self):
        self.escribir(AJENOS)
        self.instalar()
        comando = self.claude / "commands" / "wavemascot.md"
        texto = comando.read_text(encoding="utf-8")
        self.assertIn(instalador.MARCA, texto)
        self.assertIn("ajustes.py", texto)
        self.desinstalar()
        self.assertFalse(comando.exists())

    def test_complemento_de_los_limites(self):
        self.escribir(AJENOS)
        ajena = self.claude / "skills" / "mia" / "SKILL.md"
        ajena.parent.mkdir(parents=True)
        ajena.write_text("hola", encoding="utf-8")
        self.instalar()
        self.instalar()  # actualizar
        carpeta = self.claude / "skills" / instalador.COMPLEMENTO
        self.assertEqual({x.relative_to(carpeta).as_posix() for x in carpeta.rglob("*") if x.is_file()},
                         {".claude-plugin/plugin.json", "hooks/hooks.json", "hooks/register.js"})
        self.assertEqual(json.loads((carpeta / ".claude-plugin" / "plugin.json").read_text())["name"], carpeta.name)
        codigo = (carpeta / "hooks" / "register.js").read_text(encoding="utf-8")
        self.assertIn(json.dumps((Path.home() / ".wavemascot" / "cache" / "limites-claude.json").as_posix()), codigo)
        self.desinstalar()
        self.assertFalse(carpeta.exists())
        self.assertTrue(ajena.exists())

    def test_complemento_cortado_se_repara(self):
        carpeta = self.claude / "skills" / instalador.COMPLEMENTO
        for falta in ("hooks/register.js", ".claude-plugin/plugin.json"):
            self.instalar()
            entero = (carpeta / falta).read_text(encoding="utf-8")
            (carpeta / falta).write_text("", encoding="utf-8")
            self.instalar()
            self.assertEqual((carpeta / falta).read_text(encoding="utf-8"), entero)
            (carpeta / falta).unlink()
            self.desinstalar()
            self.assertFalse(carpeta.exists())
            self.destino.mkdir(parents=True, exist_ok=True)

    def test_no_toca_carpetas_ajenas_que_se_parecen(self):
        carpeta = self.claude / "skills" / instalador.COMPLEMENTO
        casos = ({"hooks/hooks.json": '{"hooks": {"Stop": []}}'},
                 {".claude-plugin/plugin.json": '{"description": "for WaveMascot"}', "SKILL.md": "mia"},
                 {".claude-plugin/plugin.json": '{"name": "WaveMascot-Limits"}', "SKILL.md": "mia"},
                 {"hooks/register.js": "// lee ~/.wavemascot"})
        for caso in casos:
            for nombre, texto in caso.items():
                (carpeta / nombre).parent.mkdir(parents=True, exist_ok=True)
                (carpeta / nombre).write_text(texto, encoding="utf-8")
            instalador.crear_complemento(self.claude)
            instalador.quitar_complemento(self.claude)
            quedan = {x.relative_to(carpeta).as_posix(): x.read_text(encoding="utf-8")
                      for x in carpeta.rglob("*") if x.is_file()}
            self.assertEqual(quedan, caso)
            shutil.rmtree(carpeta)

    def test_complemento_escrito_por_la_mitad_se_repara(self):
        archivos = instalador.archivos_complemento(self.claude)
        for ruta, entero in archivos.items():
            instalador.crear_complemento(self.claude)
            ruta.write_text(entero[:12], encoding="utf-8")
            instalador.crear_complemento(self.claude)
            self.assertEqual(ruta.read_text(encoding="utf-8"), entero)
        instalador.quitar_complemento(self.claude)
        self.assertFalse((self.claude / "skills").exists())

    def test_desinstalar_no_borra_un_enlace_a_las_skills(self):
        otras = self.claude.parent / "mis-skills"
        (otras / "mia").mkdir(parents=True)
        self.claude.mkdir(exist_ok=True)
        enlace = self.claude / "skills"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(enlace), str(otras)], check=True, capture_output=True)
        else:
            enlace.symlink_to(otras, target_is_directory=True)
        instalador.crear_complemento(self.claude)
        self.assertTrue((otras / instalador.COMPLEMENTO).is_dir())
        instalador.quitar_complemento(self.claude)
        self.assertEqual([x.name for x in enlace.iterdir()], ["mia"])
        (otras / "mia").rmdir()  # y aunque del otro lado no quede nada, el enlace es del usuario
        instalador.crear_complemento(self.claude)
        instalador.quitar_complemento(self.claude)
        self.assertTrue(enlace.is_dir())

    def test_no_pisa_un_complemento_ajeno_con_ese_nombre(self):
        otro = self.claude / "skills" / instalador.COMPLEMENTO / "hooks" / "register.js"
        otro.parent.mkdir(parents=True)
        otro.write_text("// de otra persona", encoding="utf-8")
        self.instalar()
        self.desinstalar()
        self.assertEqual(otro.read_text(encoding="utf-8"), "// de otra persona")

    def test_no_pisa_un_comando_mascota_propio(self):
        comando = self.claude / "commands" / "wavemascot.md"
        comando.parent.mkdir(parents=True)
        comando.write_text("mi comando", encoding="utf-8")
        self.instalar()
        self.desinstalar()
        self.assertEqual(comando.read_text(encoding="utf-8"), "mi comando")

    @unittest.skipUnless(os.name == "nt", "rutas de Windows")
    def test_comando_con_espacios_lleva_comillas(self):
        texto = instalador.linea_de_comando([r"C:\Program Files\Python\pythonw.exe", r"C:\x\mascota.py"],
                                            "--estado", "listo")
        self.assertEqual(texto, '"C:/Program Files/Python/pythonw.exe" "C:/x/mascota.py" --estado listo')

    def test_no_borra_carpetas_que_no_creo(self):
        repo = Path(self.tmp.name) / "repo"
        (repo / ".git").mkdir(parents=True)
        instalador.configurar("fuente", repo, self.claude, sin_inicio=True)
        instalador.desinstalar(repo, self.claude)
        self.assertTrue(repo.exists())

    @unittest.skipUnless(sys.platform == "win32", "accesos del menú Inicio: solo Windows")
    def test_menu_inicio_abre_la_app_y_limpia_los_de_otro_idioma(self):
        if instalador.MAC or instalador.LINUX:
            self.skipTest("en macOS la app está en Aplicaciones")

        def falso(lnk, partes, icono, descripcion):  # un .lnk de mentira que apunta_a reconoce
            lnk.parent.mkdir(parents=True, exist_ok=True)
            lnk.write_bytes(" ".join(partes).encode("utf-16-le"))

        menu = instalador.carpeta_menu()
        viejo = menu / "Ajustes viejos.lnk"  # de una instalación anterior en otro idioma
        with mock.patch.object(instalador, "crear_acceso", falso):
            instalador.configurar("exe", self.destino, self.claude)
            manifiesto = instalador.ruta_manifiesto(self.destino.resolve())
            datos = json.loads(manifiesto.read_text(encoding="utf-8"))
            datos["accesos"].append(str(viejo))
            manifiesto.write_text(json.dumps(datos), encoding="utf-8")
            falso(viejo, [str(self.destino.resolve() / instalador.EXE), "ajustes"], None, "")
            ajeno = menu / "Otra cosa.lnk"
            falso(ajeno, [r"C:\Otra\otra.exe"], None, "")
            instalador.configurar("exe", self.destino, self.claude)
        principal = menu / f"{instalador.NOMBRE}.lnk"
        self.assertEqual(principal.read_bytes().decode("utf-16-le").split(), [
            str(self.destino.resolve() / instalador.EXE), "bandeja"])
        self.assertIn(str(principal), json.loads(manifiesto.read_text(encoding="utf-8"))["accesos"])
        self.assertFalse(viejo.exists())
        self.assertTrue(ajeno.exists())  # nunca uno que no es nuestro
        ajeno.unlink()
        self.desinstalar()
        self.assertFalse(menu.exists())

    @unittest.skipUnless(sys.platform == "win32", "acceso del escritorio: solo Windows")
    def test_acceso_en_el_escritorio(self):
        if instalador.MAC or instalador.LINUX:
            self.skipTest("en macOS la app está en Aplicaciones")

        def falso(lnk, partes, icono, descripcion):
            lnk.parent.mkdir(parents=True, exist_ok=True)
            lnk.write_bytes(" ".join(partes).encode("utf-16-le"))

        lnk = self.escritorio / f"{instalador.NOMBRE}.lnk"
        exe = str(self.destino.resolve() / instalador.EXE)
        with mock.patch.object(instalador, "crear_acceso", falso):
            instalador.configurar("exe", self.destino, self.claude)
            self.assertEqual(lnk.read_bytes().decode("utf-16-le").split(), [exe, "bandeja"])
            lnk.unlink()  # el usuario lo borra: actualizar no lo vuelve a poner
            instalador.configurar("exe", self.destino, self.claude)
            instalador.configurar("exe", self.destino, self.claude)
            self.assertFalse(lnk.exists())
            self.desinstalar()
            falso(lnk, [r"C:\Otra\otra.exe"], None, "")  # uno de otro programa con el mismo nombre
            instalador.configurar("exe", self.destino, self.claude)
            self.assertEqual(lnk.read_bytes().decode("utf-16-le").split(), [r"C:\Otra\otra.exe"])
            lnk.unlink()
            self.desinstalar()
            instalador.configurar("exe", self.destino, self.claude, sin_inicio=True)
            self.assertFalse(lnk.exists())  # --sin-inicio: sin accesos, tampoco en el escritorio
            self.desinstalar()
            instalador.configurar("exe", self.destino, self.claude)  # instalación nueva: vuelve a estar
        self.assertTrue(lnk.exists())
        self.desinstalar()
        self.assertFalse(lnk.exists())

        def protegido(lnk, partes, icono, descripcion):  # el escritorio no deja escribir
            if lnk.parent == self.escritorio:
                raise subprocess.CalledProcessError(1, "powershell")
            falso(lnk, partes, icono, descripcion)

        with mock.patch.object(instalador, "crear_acceso", protegido):
            instalador.configurar("exe", self.destino, self.claude)  # igual termina
        self.assertFalse(lnk.exists())
        self.assertTrue(instalador.ruta_manifiesto(self.destino.resolve()).exists())
        self.desinstalar()

        # Actualizar con el escritorio protegido (ni escribir ni borrar) no rompe ni borra el que estaba.
        with mock.patch.object(instalador, "crear_acceso", falso):
            instalador.configurar("exe", self.destino, self.claude)
        borrar = Path.unlink

        def sin_borrar(p, missing_ok=False):
            if p.parent == self.escritorio:
                raise PermissionError(13, "acceso denegado", str(p))
            borrar(p, missing_ok=missing_ok)

        with mock.patch.object(instalador, "crear_acceso", protegido), \
                mock.patch.object(Path, "unlink", sin_borrar):
            instalador.configurar("exe", self.destino, self.claude)
        self.assertTrue(lnk.exists())
        datos = json.loads(instalador.ruta_manifiesto(self.destino.resolve()).read_text(encoding="utf-8"))
        self.assertIn(str(lnk), datos["accesos"])

        # --sin-inicio no crea, no borra y no olvida el del escritorio.
        with mock.patch.object(instalador, "crear_acceso", falso):
            instalador.configurar("exe", self.destino, self.claude, sin_inicio=True)
            self.assertTrue(lnk.exists())
            lnk.unlink()
            instalador.configurar("exe", self.destino, self.claude, sin_inicio=True)
            instalador.configurar("exe", self.destino, self.claude)
        self.assertFalse(lnk.exists())  # lo había borrado el usuario
        self.desinstalar()

    @unittest.skipUnless(sys.platform == "win32", "rutas de Windows")
    def test_no_confunde_una_carpeta_con_otra_que_empieza_igual(self):
        if instalador.MAC or instalador.LINUX:
            self.skipTest("rutas de Windows")
        lnk = Path(self.tmp.name) / "otra.lnk"
        lnk.write_bytes(str(self.destino.with_name("WaveMascot2") / instalador.EXE).encode("utf-16-le"))
        self.assertFalse(instalador.apunta_a(lnk, self.destino))
        lnk.write_bytes(str(self.destino / instalador.EXE).encode("utf-16-le"))
        self.assertTrue(instalador.apunta_a(lnk, self.destino))



class InstaladorMac(Instalador):
    """Lo mismo para WaveMascot.app (macOS). Corre en cualquier sistema: solo cambian rutas y archivos."""

    def setUp(self):
        super().setUp()
        self.mac = mock.patch.multiple(instalador, MAC=True, LINUX=False)
        self.mac.start()
        self.app = Path(self.tmp.name) / "Applications" / "WaveMascot.app"
        self.crear_app(self.app)

    def tearDown(self):
        self.mac.stop()
        super().tearDown()

    @staticmethod
    def crear_app(app: Path) -> None:
        (app / "Contents" / "MacOS").mkdir(parents=True)
        (app / "Contents" / "MacOS" / "WaveMascot").write_text("")

    def instalar_app(self, app=None, sin_inicio=False):
        return instalador.configurar("exe", app or self.app, self.claude, sin_inicio=sin_inicio)

    def test_hooks_de_la_app_no_fallan_si_la_borran(self):
        self.escribir(AJENOS)
        self.instalar_app()
        hooks = self.nuestros(self.leer(), "Stop")
        self.assertEqual(len(hooks), 1)
        comando = hooks[0]["command"]
        exe = (self.app.resolve() / "Contents" / "MacOS" / "WaveMascot").as_posix()
        self.assertTrue(comando.startswith(f"[ -e {shlex.quote(exe)} ] && "), comando)
        self.assertTrue(comando.endswith("--estado listo || true"), comando)

    def test_agente_de_inicio_manifiesto_y_desinstalar(self):
        self.escribir(AJENOS)
        self.instalar_app()
        agente = Path(self.tmp.name) / "Library" / "LaunchAgents" / f"{instalador.BUNDLE_ID}.plist"
        datos = plistlib.loads(agente.read_bytes())
        self.assertEqual(datos["Label"], instalador.BUNDLE_ID)
        self.assertEqual(datos["ProgramArguments"][1:], ["bandeja"])
        self.assertEqual(Path(datos["ProgramArguments"][0]), self.app.resolve() / "Contents" / "MacOS" / "WaveMascot")
        manifiesto = Path(self.tmp.name) / ".wavemascot" / "instalacion.json"
        self.assertTrue(manifiesto.exists())  # fuera de la app: modificarla por dentro rompería su firma
        self.assertEqual(list(self.app.rglob("instalacion.json")), [])
        with mock.patch.object(instalador.subprocess, "run") as correr:
            instalador.desinstalar(self.app, self.claude)
        self.assertEqual(self.leer(), AJENOS)
        self.assertFalse(agente.exists())
        self.assertFalse(manifiesto.exists())
        self.assertFalse(self.app.exists())
        self.assertIn("launchctl", " ".join(correr.call_args[0][0]))

    def test_app_movida_de_lugar_no_repone_sus_hooks_viejos(self):
        self.escribir(AJENOS)
        self.instalar_app()
        nueva = Path(self.tmp.name) / "Users" / "x" / "Applications" / "WaveMascot.app"
        self.crear_app(nueva)
        self.instalar_app(nueva)
        texto = json.dumps(self.leer())
        self.assertNotIn(self.app.resolve().as_posix(), texto)
        self.assertEqual(len(self.nuestros(self.leer(), "Stop")), 1)
        with mock.patch.object(instalador.subprocess, "run"):
            instalador.desinstalar(nueva, self.claude)
        self.assertEqual(self.leer(), AJENOS)  # sin hooks que apunten a la app que ya no está

    def test_no_borra_una_app_que_no_instalo(self):
        otra = Path(self.tmp.name) / "Otra" / "WaveMascot.app"
        self.crear_app(otra)
        self.instalar_app()  # el manifiesto de ~/.wavemascot es de self.app
        with mock.patch.object(instalador.subprocess, "run"):
            informe = instalador.desinstalar(otra, self.claude)
        self.assertTrue(otra.exists())
        self.assertTrue(any("no la creó" in linea or "didn't create" in linea for linea in informe))

    @unittest.skipIf(os.name == "nt", "usa sh")
    def test_hook_con_espacios_corre_en_sh(self):
        app = Path(self.tmp.name) / "Con espacios" / "WaveMascot.app"
        self.crear_app(app)
        exe = app / "Contents" / "MacOS" / "WaveMascot"
        exe.write_text('#!/bin/sh\necho "corrio $*"\n')
        exe.chmod(0o755)
        comando = instalador.comando_hook("exe", app, "listo")
        r = subprocess.run(["/bin/sh", "-c", comando], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "corrio --estado listo"))
        exe.unlink()  # la app ya no está: el hook no hace nada y no falla
        r = subprocess.run(["/bin/sh", "-c", comando], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))


class InstaladorLinux(Instalador):
    """Lo mismo para Linux. También corre en cualquier sistema."""

    def setUp(self):
        super().setUp()
        self.linux = mock.patch.multiple(instalador, MAC=False, LINUX=True)
        self.linux.start()
        self.raiz = Path(self.tmp.name).resolve()
        self.menu = self.raiz / ".local" / "share" / "applications" / "wavemascot.desktop"
        self.inicio = self.raiz / ".config" / "autostart" / "wavemascot.desktop"

    def tearDown(self):
        self.linux.stop()
        super().tearDown()

    def paquete(self, nombre: str = "Descargas", contenido: str = "nuevo") -> Path:
        carpeta = self.raiz / nombre / "WaveMascot"
        (carpeta / "_internal").mkdir(parents=True)
        (carpeta / "WaveMascot").write_text(contenido)
        (carpeta / "_internal" / "lib.so").write_text(contenido)
        return carpeta

    def test_el_paquete_se_instala_se_actualiza_y_se_va(self):
        self.escribir(AJENOS)
        destino = (self.raiz / ".local" / "share" / "WaveMascot").resolve()
        with mock.patch.object(instalador.subprocess, "Popen") as abrir:
            instalador.instalar_linux(self.paquete(contenido="viejo"), self.claude, False)
            self.assertEqual(abrir.call_args.args[0], [str(destino / "WaveMascot"), "bandeja"])
            instalador.instalar_linux(self.paquete("Otra"), self.claude, False)
        self.assertEqual((destino / "_internal" / "lib.so").read_text(), "nuevo")
        self.assertEqual([p.name for p in destino.parent.iterdir() if "nuevo" in p.name], [])
        self.assertEqual(len(self.nuestros(self.leer(), "Stop")), 1)
        self.assertIn("X-GNOME-Autostart-enabled=true", self.inicio.read_text(encoding="utf-8"))
        menu = self.menu.read_text(encoding="utf-8")
        self.assertIn("bandeja --ajustes", menu)
        self.assertIn("[Desktop Action desinstalar]", menu)
        instalador.desinstalar(destino, self.claude)
        self.assertEqual(self.leer(), AJENOS)
        self.assertFalse(self.menu.exists() or self.inicio.exists() or destino.exists())
        self.assertTrue(self.menu.parent.is_dir())  # la carpeta es de todas las aplicaciones: no se toca

    def test_cancelar_no_toca_nada(self):
        self.assertIsNone(instalador.instalar_linux(self.paquete(), self.claude, False, lambda destino: False))
        self.assertFalse(self.settings.exists() or self.menu.exists())

    def test_el_menu_aguanta_rutas_raras(self):
        destino = self.raiz / "con espacio $x 100%"
        instalador.crear_desktop(self.menu, "exe", destino)
        linea = next(x for x in self.menu.read_text(encoding="utf-8").splitlines() if x.startswith("Exec="))
        self.assertIn("100%%", linea)
        self.assertIn(r"\\$x", linea)
        self.assertTrue(linea.endswith('" bandeja --ajustes'), linea)

    def test_el_hook_no_falla_si_borran_la_carpeta(self):
        comando = instalador.comando_hook("exe", self.destino, "listo")
        self.assertTrue(comando.startswith("[ -e ") and comando.endswith("--estado listo || true"), comando)
        self.assertTrue(instalador.es_hook_nuestro({"command": comando}))
        self.assertTrue(instalador.de_esta_instalacion(self.destino)({"command": comando}))
        self.assertFalse(instalador.es_hook_nuestro({"command": "/usr/bin/wavemascot-otro --estado listo"}))


if __name__ == "__main__":
    unittest.main()
