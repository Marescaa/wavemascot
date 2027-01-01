# Guía de instalación

[← Volver al README](../README.es.md) · [English](install.md) · **Español** · [Português](install.pt.md)

Necesitás [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI, extensión o app de escritorio), Codex o
Cursor, y Windows 10 u 11, macOS 13 (Ventura) o superior, o [Linux](#linux).

**Con Codex** hay un paso más después de instalar: abrí Codex, escribí `/hooks` y aprobá los de WaveMascot. Si instalás
Codex más adelante, tocá **Conectar** en **Ajustes → General**.

**Con el CLI de Antigravity** (`agy`, no el IDE) no hay que hacer nada más: el instalador agrega una entrada a
`~/.gemini/config/hooks.json`. Si lo instalás más adelante, tocá **Conectar** en el mismo lugar. Dejá la Dynamic Island
prendida: es la que se da cuenta de que `agy` espera tu permiso. Los límites de tu plan vienen apagados, porque `agy` se los
pregunta a Google: se prenden justo abajo.

## Windows

### Opción A: instalador (recomendada, no necesita Python)

1. **[Descargá `WaveMascot-Setup.exe`](../../../releases/latest/download/WaveMascot-Setup.exe)** (siempre la
   última versión; también está en [Releases](../../../releases/latest)).
2. Abrilo y tocá **Sí**. Se instala en `%LOCALAPPDATA%\Programs\WaveMascot`, sin permisos de administrador.
3. Listo: la próxima vez que un chat termine, te avisa la isla. Si ya tenías Claude Code abierto, no hace falta
   reiniciarlo. Para verla en español, abrí los ajustes y elegí la banderita.

> Windows SmartScreen puede mostrar «Windows protegió su PC». Elegí **Más información → Ejecutar de todas formas**,
> o usá la opción B si preferís instalar desde el código. Podés verificar el archivo con el `SHA256SUMS.txt` del
> release.

### Opción B: desde el código fuente (Python 3.10 o superior)

1. Descargá el código: [ZIP](../../../archive/refs/heads/main.zip) (descomprimilo) o
   `git clone https://github.com/Marescaa/wavemascot.git`.
2. Abrí PowerShell en esa carpeta y corré:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

`install.ps1` instala PyQt6 y Pillow solo si faltan. Opciones: `-Python <ruta a python.exe>`, `-Destino <carpeta>`,
`-SinInicio` (sin ícono al iniciar Windows).

## Mac

### Opción A: la app (recomendada, no necesita Python)

Necesitás macOS 13 (Ventura) o más nuevo, en cualquier Mac.

1. **Descargá el archivo de tu Mac.** Para saber cuál: menú Apple → **Acerca de esta Mac**.
   - Dice **Chip: Apple M1, M2, M3, M4…** → **[`WaveMascot-Mac-AppleSilicon.dmg`](../../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg)**
   - Dice **Procesador: Intel** → **[`WaveMascot-Mac-Intel.dmg`](../../../releases/latest/download/WaveMascot-Mac-Intel.dmg)**
2. **Abrí el `.dmg`** (doble click en Descargas). Se abre una ventana con WaveMascot y la carpeta Aplicaciones:
   **arrastrá WaveMascot sobre Aplicaciones**. Después podés expulsar el disco WaveMascot desde el costado del Finder.
3. **Abrí WaveMascot** desde Aplicaciones (o con Spotlight: <kbd>⌘</kbd> <kbd>Espacio</kbd> y escribí *WaveMascot*).
   La primera vez macOS la bloquea porque la app no está notarizada por Apple (eso requiere una cuenta paga de
   desarrollador):
   - **macOS 15 (Sequoia) o más nuevo**: aparece *«Apple no pudo verificar que "WaveMascot" esté libre de malware…»*.
     Tocá **OK**, abrí **Ajustes del Sistema → Privacidad y seguridad**, bajá hasta **Seguridad** y tocá
     **Abrir de todos modos** al lado de *«Se bloqueó "WaveMascot"…»*. Confirmá con **Abrir de todos modos** y tu
     contraseña o Touch ID.
   - **macOS 13 o 14**: click derecho (o <kbd>Control</kbd> + click) en WaveMascot dentro de Aplicaciones → **Abrir**,
     y otra vez **Abrir**.

   Hace falta una sola vez; las actualizaciones y los hooks no lo vuelven a pedir.
4. WaveMascot pregunta **«¿Instalar WaveMascot?»**: tocá **Sí**. Se conecta con Claude Code y te cuenta qué hizo.
5. Listo: el ícono de Wave aparece en la **barra de menús** (arriba a la derecha). Tocalo → **Probar aviso** para
   verla. Desde ahora aparece cada vez que Claude Code termina o necesita algo, en la terminal, en VS Code o en la app
   de Claude. Si ya tenías Claude Code abierto, no hace falta reiniciarlo. Para verla en español, abrí los ajustes y
   elegí la banderita.

<p align="center">
  <img src="mac-instalar.es.png" alt="WaveMascot en macOS: el cuadro «¿Instalar WaveMascot 1.2.0?» y el menú del ícono en la barra de menús" width="760">
</p>

Bueno saber:

- **No pide ningún permiso** (ni Accesibilidad, ni Grabación de pantalla, ni notificaciones).
- Si la abrís directo desde el `.dmg` sin arrastrarla, se copia sola a Aplicaciones.
- **Ajustes**: ícono de la barra de menús → **Abrir ajustes**, `/wavemascot` en Claude Code, o abriendo WaveMascot
  otra vez desde Aplicaciones.
- **Actualizar**: descargá el `.dmg` nuevo, arrastrá WaveMascot sobre Aplicaciones (**Reemplazar**) y abrila una vez.
- La primera vez macOS muestra *«Ítems en segundo plano añadidos»*: es el ícono de la barra de menús que se abre al
  iniciar sesión. Se apaga en los ajustes de WaveMascot o en **Ajustes del Sistema → General → Ítems de inicio**.
- Para verificar la descarga: `shasum -a 256 ~/Downloads/WaveMascot-Mac-*.dmg` tiene que coincidir con el
  `SHA256SUMS.txt` del release.

### Opción B: desde el código fuente (Python 3.10 o superior)

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

`install.sh` crea su propio entorno de Python con PyQt6 y Pillow (tu Python no se toca). Opciones:
`--python <ruta a python3>`, `--destination <carpeta>`, `--no-startup` (sin ícono en la barra de menús al iniciar
sesión).

## Linux

En Intel y AMD anda en distribuciones de 64 bits de 2022 en adelante (glibc 2.35: Ubuntu 22.04, Debian 12, Fedora 36,
Arch…). En ARM, de 2024 en adelante (glibc 2.39: Ubuntu 24.04, Debian 13, Fedora 40…).

### Opción A: el paquete (recomendada, no necesita Python)

1. Bajá el archivo de tu compu: **[`WaveMascot-Linux-x86_64.tar.gz`](../../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz)** (Intel o AMD,
   casi todas las PC) o **[`WaveMascot-Linux-arm64.tar.gz`](../../../releases/latest/download/WaveMascot-Linux-arm64.tar.gz)** (ARM).
2. En la carpeta donde lo bajaste:

   ```bash
   tar xzf WaveMascot-Linux-*.tar.gz
   ./WaveMascot/WaveMascot instalar
   ```

   Se instala en `~/.local/share/WaveMascot`, sin `sudo`, y lo que descomprimiste se puede borrar. También podés abrir
   `WaveMascot` con doble clic: pregunta antes de instalar.
3. Listo: la isla se abre cuando hay un chat activo. Los ajustes están en el menú de aplicaciones, en **WaveMascot**.

Para actualizar, hacé lo mismo con el archivo nuevo.

### Opción B: desde el código fuente (Python 3.10 o superior)

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

Necesita el módulo `venv` de Python (en Debian y Ubuntu, `sudo apt install python3-venv`) y las bibliotecas de Qt para X11
(en Debian y Ubuntu, `sudo apt install libxcb-cursor0`; el paquete de la opción A ya las trae).

### X11 y Wayland

La isla tiene que elegir su lugar en la pantalla y Wayland no se lo permite a las ventanas, así que ahí corre a través de
XWayland, que casi todos los escritorios traen. Wayland tampoco deja que una app sepa qué ventana tiene el foco, ni que traiga una
al frente. WaveMascot lo resuelve distinto en cada escritorio:

| Escritorio en Wayland | Cómo | Foco, pantalla completa e "ir a ese chat" |
|---|---|:---:|
| **GNOME** 45 o más nuevo | una extensión chica que suma el instalador | ✓ |
| **KDE Plasma** | un script de KWin, cargado mientras corre el ícono | ✓ |
| **Sway**, **Hyprland** | su propio socket | ✓ |
| Otros (labwc, GNOME más viejo…) | – | solo con ventanas de X11 |

En X11 (Xfce, por ejemplo) anda todo, sin nada extra.

**En GNOME, cerrá la sesión y volvé a entrar después de instalar**, para que cargue la extensión. Solo le cuenta a WaveMascot qué
ventanas hay, cuál tiene el foco y si está en pantalla completa, y trae una al frente cuando tocás un chat; nada sale de tu compu.
Para instalar sin ella: `./install.sh --no-extension`, o `./WaveMascot/WaveMascot instalar --sin-extension`. Se apaga desde la
app Extensiones, y al desinstalar se borra. Al actualizar se acuerda de que no la quisiste: para sumarla después,
desinstalá y volvé a instalar.

GNOME no muestra íconos junto al reloj sin otra extensión (AppIndicator, que Ubuntu ya trae): abrí los ajustes desde el menú de
aplicaciones, el engranaje de la isla o `/wavemascot`.

## Qué hace el instalador en tu compu

- **Copia el programa** a `%LOCALAPPDATA%\Programs\WaveMascot` (Windows) o deja la app en **Aplicaciones** (Mac; si
  la abrís directo desde el `.dmg`, se copia sola ahí). En Linux, `~/.local/share/WaveMascot`.
- **Conecta a Wave con Claude Code**: agrega unas líneas (los *hooks*) a `~/.claude/settings.json` para que Claude
  Code la llame cuando termina o necesita algo. Si tenés Codex, hace lo mismo en `~/.codex/hooks.json`. Lo que ya tenías
  en esos archivos no se toca, y antes de cambiarlos se guarda una copia de seguridad.
- **Crea el comando `/wavemascot`**, que abre los ajustes desde Claude Code.
- **Agrega un complemento chiquito de Claude Code** en `~/.claude/skills/wavemascot-limits`: anota los límites de tu plan,
  que Claude Code ya tiene, para que la isla los muestre. No hace pedidos ni gasta tokens.
- **Pone el ícono de Wave junto al reloj** (Windows, Linux) o **en la barra de menús** (Mac, como ítem de inicio)
  cada vez que prendés la compu.

No pide permisos de administrador, y si la desinstalás, todo vuelve a quedar como estaba.

## Avisos desde otro programa

Cualquier programa de tu compu puede hacer que Wave muestre un aviso: corré WaveMascot con `--estado` y pasale un JSON por
stdin, en UTF-8. En Windows:

```powershell
'{"hook_event_name":"Stop","last_assistant_message":"Build finished","cwd":"/home/me/shop"}' |
  & "$env:LOCALAPPDATA\Programs\WaveMascot\WaveMascot.exe" --estado listo
```

| `--estado` | `hook_event_name` | El texto va en |
|---|---|---|
| `listo` | `Stop` | `last_assistant_message` |
| `permiso` (te necesita) | `Notification` | `message` |
| `error` | `StopFailure` | `last_assistant_message`, y el tipo de error en `error` |

Hay dos datos opcionales que sirven con los tres: `session_title` (el nombre del chat) y `cwd` (la carpeta del proyecto;
se muestra solo su nombre). Tus ajustes se respetan, como No molestar. Lo que no figura acá puede cambiar sin aviso.

## Desinstalación

- **En cualquier sistema**: Ajustes → General → **Desinstalar**, abajo de todo. Ahí también podés borrar tus ajustes.
- **Windows, instalada con el `.exe`**: menú Inicio → *WaveMascot* → **Desinstalar WaveMascot**.
- **Windows, instalada con `install.ps1`** (o cualquiera de las dos):

  ```powershell
  powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
  ```

- **Mac**: ícono de Wave en la barra de menús → **Desinstalar WaveMascot…** (o `./uninstall.sh`, de cualquiera de las
  dos formas). Si solo arrastrás la app a la papelera, Claude Code sigue andando normal: sus hooks no hacen nada
  mientras la app no esté.

- **Linux**: menú de aplicaciones → clic derecho en *WaveMascot* → **Desinstalar WaveMascot**, o
  `~/.local/share/WaveMascot/WaveMascot desinstalar`. Desde el código: `./uninstall.sh`.

La desinstalación cierra la mascota, quita **solo sus hooks** de `~/.claude/settings.json` y `~/.codex/hooks.json` (con
backup previo; los tuyos quedan exactamente como estaban), borra `/wavemascot`, el complemento de los límites, los accesos directos y el programa. Tu configuración en
`~/.wavemascot` se conserva; para borrarla también: `uninstall.ps1 -BorrarConfig` o `uninstall.sh --delete-settings`.

## Problemas frecuentes

- **No aparece**: mirá `~/.wavemascot/mascota.log`; cada evento dice si se avisó o por qué no (pantalla completa,
  no molestar, terminal enfocada, evento apagado...). Con el ícono de Wave → *Probar aviso* se fuerza uno.
- **Los hooks no corren**: revisá en Claude Code con `/hooks` que estén los de la mascota.
- **Permitir/Denegar**: en la app de escritorio el diálogo propio sigue apareciendo; vale la primera respuesta.
- **Mac: «No se puede abrir WaveMascot» o «Apple no pudo verificar…»**: mirá el paso 3 de
  [Instalación → Mac](#mac).
- **Mac: no veo el ícono en la barra de menús**: en las Mac con notch, los íconos que no entran se esconden; cerrá
  alguna otra app de la barra o abrí los ajustes con `/wavemascot`. Si lo cerraste, abrí WaveMascot desde Aplicaciones.
- **Mac: me llegan dos avisos**: apagá las notificaciones de tu terminal o de la app de Claude en **Ajustes del
  Sistema → Notificaciones**, así te avisa solo Wave.
- **Codex: no llega nada**: abrí Codex, escribí `/hooks` y aprobá los de WaveMascot. En **Ajustes → General** dice si está
  conectado. Codex no les cuenta a otras apps los errores ni los límites de uso, así que de eso no hay avisos.
- **Cursor: no llega nada**: corre los hooks de Claude Code solo si está prendido **Include Third-Party Plugins, Skills, and Other Configs**
  en sus ajustes, en Agents (viene prendido).
- **Cursor: no pide permiso en la isla**: Cursor no deja que otra app conteste; permití o denegá ahí.
- **Cursor en Windows, con un espacio en tu nombre de usuario**: ahí Cursor no puede correr los hooks de Claude Code, así que
  sus chats no aparecen.
- **Linux: la isla no se abre**: corré `~/.local/share/WaveMascot/WaveMascot bandeja` en una terminal para ver el error. En
  Wayland, fijate que esté XWayland (`echo $DISPLAY` tiene que mostrar algo).
- **Linux: bordes dentados**: tu escritorio no tiene compositor, y sin eso no hay transparencias. Anda igual.
