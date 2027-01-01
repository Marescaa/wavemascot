<div align="center">

<img src="docs/logo.png" alt="Wave, la mascota de WaveMascot" width="104">

# WaveMascot

**La Dynamic Island para Claude Code, Codex y Cursor.**<br>
Todas tus sesiones en una pastilla de vidrio arriba de la pantalla: cuánto falta, Permitir o Denegar, y el aviso de
que terminó. Nada sale de tu compu.

[![Latest release](https://img.shields.io/github/v/release/Marescaa/wavemascot?style=flat-square&label=release&color=d97757)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Marescaa/wavemascot/total?style=flat-square&color=4c8bf5)](../../releases)
![Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-5b6470?style=flat-square)
[![License: MIT](https://img.shields.io/github/license/Marescaa/wavemascot?style=flat-square&color=5b6470)](LICENSE)

<a href="../../releases/latest/download/WaveMascot-Setup.exe"><img src="https://img.shields.io/badge/Descargar-Windows-0a66c2?style=for-the-badge" alt="Descargar para Windows"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Descargar-Mac%20(chip%20Apple)-1f1f1f?style=for-the-badge" alt="Descargar para Mac con chip Apple"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-Intel.dmg"><img src="https://img.shields.io/badge/Descargar-Mac%20(Intel)-1f1f1f?style=for-the-badge" alt="Descargar para Mac con Intel"></a>
<a href="../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz"><img src="https://img.shields.io/badge/Descargar-Linux-e95420?style=for-the-badge" alt="Descargar para Linux"></a>

<sub>Gratis y open source · Windows 10/11, macOS 13+ y Linux · [English](README.md) · **Español** · [Português](README.pt.md)</sub>

<br><br>

<img src="docs/capturas/es/isla.gif" alt="La Dynamic Island: se estira con sesiones de Claude Code, Codex y Cursor, pide permiso, se toca Permitir y avisa que terminó" width="800">

<br>

[Dynamic Island](#dynamic-island) · [Permisos](#permitir-o-denegar-desde-la-isla) · [Avisos](#te-avisa-cuando-termina) ·
[Con qué anda](#con-qué-anda) · [Tu semana](#tu-semana-con-claude) · [Instalación](#instalación) · [Ajustes](#ajustes) · [Privacidad](#privacidad) ·
[Galería](docs/README.es.md) · [Preguntas](#preguntas-frecuentes) · [Cambios](CHANGELOG.md)

</div>

> [!NOTE]
> **Nuevo en la 1.5.1:** los límites de tu plan en la isla, un estilo liso con diez colores, elegís qué muestra la pastilla
> mientras Claude trabaja, y en Mac los clics pasan alrededor de la isla.
> [Ver todos los cambios →](CHANGELOG.md)

## Dynamic Island

Una pastillita de vidrio con **los ojos de Wave**: despiertos mientras hay trabajo en curso, tranquilos mientras
espera. Al lado, cuánto falta y cuántas sesiones hay abiertas. Le pasás el mouse y se estira, como un líquido.

<p align="center">
  <img src="docs/capturas/es/isla-chica.png" alt="La isla cerrada: los ojos, el tiempo que falta, las sesiones y los agentes" width="760"><br>
  <b>De un vistazo</b><br>
  <sub>Lo que le falta a la próxima sesión en terminar, cuántas sesiones y subagentes hay.</sub>
</p>

<p align="center">
  <img src="docs/capturas/es/isla-abierta.png" alt="La isla abierta: cuatro sesiones, de Claude Code, Codex y Cursor, con barras de progreso y los límites del plan" width="760"><br>
  <b>Cada sesión</b><br>
  <sub>Título, proyecto, tokens, avance de la lista de tareas, la herramienta en uso y una barra de progreso. Con un clic vas a ese chat.</sub>
</p>

**Al pie están los límites de tu plan**: cuánto usaste de la sesión y de la semana, y cuándo se renuevan. Son los números
oficiales, de Claude o de Codex, leídos en tu compu. Si no hay límites para mostrar, ves tus tokens de las últimas 5 horas y
7 días. El engranaje abre los ajustes.

## Permitir o denegar desde la isla

Cuando Claude Code o Codex piden permiso, la pastilla se estira en **Permitir** y **Denegar**. Sin buscar la terminal.
La flechita despliega antes el comando entero, un paso por renglón, para que leas lo que estás aprobando.

<p align="center">
  <img src="docs/capturas/es/isla-permiso.png" alt="La isla pidiendo permiso para npm install, con los botones Denegar y Permitir" width="760">
</p>

<p align="center">
  <img src="docs/capturas/es/isla-comando.png" alt="El pedido desplegado: la herramienta, el proyecto, el chat y el comando completo" width="760">
</p>

Si no contestás a tiempo, pregunta la terminal, como siempre.

## Te avisa cuando termina

Terminó, te necesita, error o límite de uso: la isla crece a dos renglones con el nombre del chat, y con un clic vas
a su terminal. Cada evento tiene su interruptor y su sonido en **Ajustes → Avisos**.

<p align="center">
  <img src="docs/capturas/es/isla-aviso.png" alt="La isla avisando que un chat terminó, con cuánto tardó y el proyecto" width="760">
</p>

## Está cuando la necesitás

- **Arrastrala a donde quieras**: cualquier borde de cualquier monitor. Se pega a las esquinas y al medio, y se acuerda.
- **Rayita**: si querés, se achica a una línea finita cuando no hay nada que mirar (abajo).
- **Se esconde sola** cuando hay algo en pantalla completa, o cuando hace rato que ningún chat se mueve.
- **Lista limpia**: sacá con la × las sesiones en espera.

<p align="center">
  <img src="docs/capturas/es/isla-raya.png" alt="La isla achicada a una rayita arriba de la pantalla" width="760">
</p>

## Hacela tuya

- **De vidrio o lisa**: un vidrio que en Windows desenfoca de verdad lo que hay atrás, o un color parejo, sin brillos. Hay cinco
  colores oscuros, y cinco claros para el tema claro.
- **Qué muestra la pastilla mientras Claude trabaja**: lo que falta, lo que lleva, las tareas hechas, la herramienta en uso o los
  tokens. O nada, solo los ojos.

<p align="center">
  <img src="docs/capturas/es/isla-lisa.png" alt="La isla lisa en sus diez colores: cinco para el tema oscuro y cinco para el claro" width="640">
</p>

Todo se elige en **Ajustes → Dynamic Island**, con una vista previa que cambia en el momento.

## Tu semana con Claude

Todos los lunes, ocho historias a pantalla completa sobre la semana que pasó: horas, tokens, hora pico, modelo, proyectos y
tu pedido más largo. Las cuenta la Dynamic Island. Las abrís cuando quieras desde **Ajustes → Uso → Ver tu semana**.

<p align="center">
  <img src="docs/capturas/es/semana.gif" alt="Tu semana con Claude: la isla cuenta las horas, los tokens, la hora pico, el modelo, los proyectos y el pedido más largo, y termina con una imagen para compartir" width="640">
</p>

La última trae una imagen para compartir en **X, LinkedIn o WhatsApp**. No dice en qué trabajaste, salvo que lo prendas, y
publicar, publicás vos.

<p align="center">
  <img src="docs/capturas/es/semana-imagen.png" alt="La imagen para compartir: mi semana con Claude, con las horas, los tokens, los pedidos, los chats, la hora pico y el pedido más largo" width="300">
</p>

<sub>En Windows la imagen se pega sola en la publicación: por hasta 90 segundos WaveMascot mira si el campo donde estás es esa
publicación, sin guardar lo que lee. En Mac y Linux queda copiada y la pegás vos.</sub>

## Con qué anda

| | Sesiones en la isla | Aviso de que terminó | Permitir / Denegar | Tokens y cuánto falta | Límites del plan | Avisos de error y límite |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Claude Code** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **Codex** | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| **Cursor** | ✓ | ✓ | en Cursor | – | – | solo errores |
| **Antigravity CLI** (`agy`) | ✓ | ✓ | te avisa; se contesta en la terminal | ✓ | ✓ | solo errores |

Lo que falta es lo que esos programas no le cuentan a otras apps. Codex te pide aprobar a WaveMascot una vez, con
`/hooks`; Cursor corre solo los hooks de Claude Code, así que no hay que configurar nada. De Antigravity anda el CLI
(`agy`), no el IDE, y sus avisos de permiso necesitan la Dynamic Island prendida. En Uso, los tokens son solo
los de Claude Code.

## Instalación

Necesitás [Claude Code](https://docs.claude.com/en/docs/claude-code) (la CLI, la extensión del editor o la app de
escritorio), Codex o Cursor: el que uses.

**Windows 10 / 11**

1. Bajá [`WaveMascot-Setup.exe`](../../releases/latest/download/WaveMascot-Setup.exe).
2. Abrilo y hacé clic en **Sí**. No necesita permisos de administrador ni Python.

Si aparece SmartScreen, elegí **Más información → Ejecutar de todas formas**.

**macOS 13 o superior**

1. Bajá el `.dmg` de tu Mac: [chip Apple](../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg) ·
   [Intel](../../releases/latest/download/WaveMascot-Mac-Intel.dmg).
2. Arrastrá WaveMascot a Aplicaciones y abrilo.

La primera vez macOS te pide confirmar porque la app no está notarizada: [así se hace](docs/install.es.md#mac).

**Linux**

1. Bajá el `.tar.gz`: [Intel o AMD](../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz) · [ARM](../../releases/latest/download/WaveMascot-Linux-arm64.tar.gz).
2. En esa carpeta, descomprimilo e instalalo. No necesita `sudo` ni Python:

   ```bash
   tar xzf WaveMascot-Linux-*.tar.gz && ./WaveMascot/WaveMascot instalar
   ```

Necesita una distribución de 2022 o más nueva (Ubuntu 22.04, Debian 12, Fedora 36…; en ARM, de 2024). Anda en X11 y en
Wayland, con GNOME, KDE Plasma, Sway y Hyprland. En GNOME instala una extensión chica: cerrá la sesión y volvé a entrar una vez
para que se cargue. [Qué puede hacer en cada escritorio](docs/install.es.md#x11-y-wayland).

**Si usás Codex** falta un paso: abrilo, escribí `/hooks` y aprobá los de WaveMascot.

Listo: la próxima vez que un chat termine, te avisa la isla. No hace falta reiniciar nada. La
[guía de instalación](docs/install.es.md) explica cómo instalar desde el código, qué cambia el instalador, cómo
desinstalar y los problemas frecuentes.

## Ajustes

Hacé clic en el **ícono de Wave** (junto al reloj en Windows y Linux, en la barra de menús en Mac), en el
engranaje de la isla, o escribí **`/wavemascot`** en Claude Code. Todo se guarda solo.

<p align="center">
  <img src="docs/capturas/es/ajustes-isla.png" alt="Ajustes de la Dynamic Island, con la vista previa y tres pestañas: Aspecto, Qué muestra y Comportamiento" width="820"><br>
  <b>Dynamic Island</b>
</p>

<p align="center">
  <img src="docs/capturas/es/ajustes-uso.png" alt="Sección Uso: los límites del plan, curva de tokens, modelos, sesiones, tiempo trabajado, caché y proyectos" width="820"><br>
  <b>Uso</b>
</p>

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/capturas/es/ajustes-avisos.png" alt="Sección Avisos: la tabla de eventos con pantalla y sonido por evento"><br><b>Avisos</b></td>
    <td width="50%" align="center"><img src="docs/capturas/es/ajustes-proyectos.png" alt="Sección Proyectos: los repositorios con sus ramas, worktrees y lo que falta subir"><br><b>Proyectos</b></td>
  </tr>
</table>

<details>
<summary><b>Qué tiene cada sección</b></summary>

<br>

| Sección | Qué cambiás |
|---|---|
| **No molestar** | Silencia todos los avisos hasta que lo apagues |
| Avisos | Quién avisa (mascota, isla o las dos), volumen, y por evento: pantalla y sonido. En Avanzado, cuánto espera un permiso |
| Dynamic Island | Mostrarla y, en tres pestañas, cómo se ve (vidrio o lisa, con cinco colores por tema), qué muestra y cómo se comporta |
| Uso | Los límites de sesión y de semana de tus planes de Claude, Codex y Antigravity. Tokens de 5 horas a 6 meses: curva, modelos, proyectos, tiempo trabajado y caché |
| Proyectos | Tus repositorios: ramas, worktrees y lo que falta subir. Se puede apagar |
| Mascota | Mostrarla o no, su estilo, color y esquina |
| General | Idioma, tema, abrir al iniciar, con qué está conectada, actualizaciones, desinstalar |

Todo se guarda en `~/.wavemascot/config.json`. Hay más pantallas en la [galería](docs/README.es.md#ajustes).

</details>

### La mascota

**Wave**, el dueño de esos ojos, también puede asomarse por el borde de la pantalla con cada aviso. Es opcional y viene apagado:
**Ajustes → Mascota**. [Miralo →](docs/README.es.md#la-mascota)

<p align="center"><img src="docs/estilos.gif" alt="Los cinco estilos de Wave: Clásico, Sakura, Ninja, Robot y Hamburguesa" width="360"></p>

## Privacidad

**WaveMascot no manda nada tuyo a ningún lado.** No hay cuenta, ni servidor, ni telemetría. La isla, los resúmenes y Uso
se leen en tu compu de los archivos que Claude Code, Codex y Cursor ya guardan en tu disco. Los tokens son
cuentas hechas con esos archivos. Los límites de tu plan son los oficiales, como los recibieron por última vez Claude
Code y Codex: los de Claude Code los anota un complemento chiquito que pone el instalador
(`~/.claude/skills/wavemascot-limits`), sin pedidos y sin gastar tokens. Hace falta un Claude Code reciente; Cursor no deja
sus límites en tu compu.

Usa internet solo para estas cosas:

- **Preguntarle a GitHub cuál es la última versión**, más o menos una vez por día. Se apaga en **Ajustes → General**.
- **Un `git fetch` de tus propios repos**, con tu git, solo mientras tenés abierta la sección **Proyectos**. Se apaga ahí mismo.
- **Tus límites de Antigravity**, solo si los prendés en **Ajustes → General** y mientras usás el CLI: WaveMascot corre
  `agy usage`, y `agy` se los pregunta a Google.

El código está todo acá por si lo querés revisar.

## Preguntas frecuentes

<details>
<summary><b>¿Cómo sabe qué están haciendo mis agentes?</b></summary>

<br>

Con sus [hooks](https://docs.claude.com/en/docs/claude-code/hooks). El instalador agrega unas líneas a
`~/.claude/settings.json` y, si usás Codex, a `~/.codex/hooks.json` (con una copia de respaldo antes, y sin tocar las
tuyas), y ellos llaman a WaveMascot cuando un chat termina, necesita algo, termina un subagente o llega a un límite. Al
desinstalar se borran solo esas líneas y el complemento que anota los límites de tu plan. La Dynamic Island además lee los archivos de las sesiones en
`~/.claude/projects` y `~/.codex/sessions`. Si usás el CLI de Antigravity, el aviso se agrega a `~/.gemini/config/hooks.json` y
las sesiones se leen de `~/.gemini/antigravity-cli`.

</details>

<details>
<summary><b>¿Cómo sabe cuánto falta?</b></summary>

<br>

No hay forma de saberlo de verdad, así que lo estima: mira tus turnos anteriores que se parecen al de ahora (mismo
proyecto y sesión, herramientas usadas hasta el momento, qué tan largo fue tu mensaje, por dónde va la lista de tareas
de Claude) y toma lo que les faltaba. Cuanto más lo usás, mejor le sale.

</details>

<details>
<summary><b>Me llegan dos avisos cada vez</b></summary>

<br>

Apagá las notificaciones propias de Claude Code (o las de tu terminal; en Mac, en **Ajustes del Sistema →
Notificaciones**), así te avisa solo Wave.

</details>

<details>
<summary><b>¿Funciona con la extensión de VS Code o la app de escritorio?</b></summary>

<br>

Sí: los hooks son los mismos en la CLI, las extensiones de los editores y la app de escritorio. En la app de escritorio
también sigue apareciendo su propio diálogo de permiso; vale la primera respuesta.

La excepción es cuando Claude Code corre en un sistema distinto al de WaveMascot: Remote-SSH, Dev Containers, Codespaces
o WSL. Ahí los hooks y las sesiones quedan de ese lado, y Wave no se entera. Estamos trabajando en eso
([#47](../../issues/47)); mientras tanto, podés [mandarle los avisos vos](docs/install.es.md#avisos-desde-otro-programa).

</details>

<details>
<summary><b>Wave no apareció</b></summary>

<br>

Mirá `~/.wavemascot/mascota.log`: cada evento dice si avisó o por qué no (pantalla completa, no molestar, terminal
enfocada, evento apagado…). Con el ícono de Wave → **Probar aviso** se fuerza uno. Más en
[problemas frecuentes](docs/install.es.md#problemas-frecuentes).

</details>

<details>
<summary><b>No veo los límites de mi plan</b></summary>

<br>

Aparecen después de la primera respuesta de Claude en un chat **nuevo**: los que ya tenías abiertos al instalar o actualizar no
cuentan. También hace falta un Claude Code reciente. Los de Codex salen de tus chats de la última semana. Los de Antigravity
vienen apagados: se prenden en **Ajustes → General**, con la isla prendida. Cursor no los deja en tu compu.

</details>

<details>
<summary><b>¿Cómo la desinstalo?</b></summary>

<br>

**Ajustes → General → Desinstalar**, abajo de todo. Saca la app y solo sus hooks, deja los tuyos como estaban y te pregunta si
también borrás tus ajustes y estadísticas. [Otras formas →](docs/install.es.md#desinstalación)

</details>

## Contribuir

**¿Tenés una idea?** Contámela en [What should WaveMascot do next?](../../discussions/40) (podés escribir en español) y
votá las que te gusten. **¿Encontraste un error?** [Abrí un issue](../../issues/new/choose). En los ajustes hay un acceso a cada cosa, arriba de General. Las preguntas van a
[Discussions](../../discussions). Los
pull requests son bienvenidos, en español, inglés o portugués: mirá [CONTRIBUTING.md](CONTRIBUTING.md). Las imágenes
del README las dibuja la app misma con [`tools/capturas.py`](tools/capturas.py), con sesiones inventadas en vez de las
tuyas.

## Gracias a

Quienes ayudaron hasta ahora:

- [@superrob](https://github.com/superrob): que ande en Wayland, con GNOME, KDE Plasma, Sway y Hyprland, y las pruebas en siete escritorios ([#33](https://github.com/Marescaa/wavemascot/pull/33)).
- [@rantagada](https://github.com/rantagada): en Mac, los clics alrededor de la isla, arrastrarla y el ícono de la barra de menús; elegir qué muestra la pastilla; y la primera versión de los límites del plan ([#35](https://github.com/Marescaa/wavemascot/pull/35), [#36](https://github.com/Marescaa/wavemascot/pull/36), [#37](https://github.com/Marescaa/wavemascot/pull/37), [#39](https://github.com/Marescaa/wavemascot/pull/39)).
- [@Tharkis](https://github.com/Tharkis): la idea de la isla lisa ([#44](https://github.com/Marescaa/wavemascot/issues/44)).

## Licencia

[MIT](LICENSE). Los instaladores incluyen PyQt6 (GPL v3) y otras bibliotecas; mirá [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>WaveMascot es un proyecto no oficial: no lo hace, respalda ni mantiene Anthropic. La mascota, el ícono y los
sonidos son originales y están generados por código.</sub>
