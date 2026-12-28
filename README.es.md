<div align="center">

<img src="docs/logo.png" alt="Wave, la mascota de WaveMascot" width="104">

# WaveMascot

**La Dynamic Island para Claude Code.**<br>
Todas tus sesiones en una pastilla de vidrio arriba de la pantalla: cuánto falta, Permitir o Denegar, y el aviso de
que terminó. Con una mascota en pixel art que te sale a buscar.

[![Latest release](https://img.shields.io/github/v/release/Marescaa/wavemascot?style=flat-square&label=release&color=d97757)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Marescaa/wavemascot/total?style=flat-square&color=4c8bf5)](../../releases)
![Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-5b6470?style=flat-square)
[![License: MIT](https://img.shields.io/github/license/Marescaa/wavemascot?style=flat-square&color=5b6470)](LICENSE)

<a href="../../releases/latest/download/WaveMascot-Setup.exe"><img src="https://img.shields.io/badge/Descargar-Windows-0a66c2?style=for-the-badge" alt="Descargar para Windows"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Descargar-Mac%20(chip%20Apple)-1f1f1f?style=for-the-badge" alt="Descargar para Mac con chip Apple"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-Intel.dmg"><img src="https://img.shields.io/badge/Descargar-Mac%20(Intel)-1f1f1f?style=for-the-badge" alt="Descargar para Mac con Intel"></a>

<sub>Gratis y open source · Windows 10/11, macOS 13+ y Linux · [English](README.md) · **Español** · [Português](README.pt.md)</sub>

<br><br>

<img src="docs/capturas/es/isla.gif" alt="La Dynamic Island: se estira con tres sesiones de Claude Code, pide permiso, se toca Permitir y avisa que terminó" width="800">

<br>

[Dynamic Island](#dynamic-island) · [Permisos](#permitir-o-denegar-desde-la-isla) · [Avisos](#te-avisa-cuando-termina) ·
[La mascota](#la-mascota) · [Instalación](#instalación) · [Ajustes](#ajustes) · [Celular](#en-tu-celular) ·
[Galería](docs/README.es.md) · [Preguntas](#preguntas-frecuentes) · [Cambios](CHANGELOG.md)

</div>

> [!NOTE]
> **Nuevo:** contestá permisos desde la isla, recibí ahí los avisos y arrastrala a cualquier borde de cualquier monitor.
> [Ver todos los cambios →](CHANGELOG.md)

## Dynamic Island

Una pastillita de vidrio con **los ojos de tu mascota**: despiertos mientras Claude trabaja, tranquilos mientras
espera. Al lado, cuánto falta y cuántas sesiones hay abiertas. Le pasás el mouse y se estira, como un líquido.

<p align="center">
  <img src="docs/capturas/es/isla-chica.png" alt="La isla cerrada: los ojos, el tiempo que falta, las sesiones y los agentes" width="760"><br>
  <b>De un vistazo</b><br>
  <sub>Lo que le falta a la próxima sesión en terminar, cuántas sesiones y subagentes hay.</sub>
</p>

<p align="center">
  <img src="docs/capturas/es/isla-abierta.png" alt="La isla abierta: tres sesiones con barras de progreso y el uso" width="760"><br>
  <b>Cada sesión</b><br>
  <sub>Título, proyecto, tokens, avance de la lista de tareas, la herramienta en uso y una barra de progreso. Con un clic vas a su ventana.</sub>
</p>

Al pie, tus tokens de las últimas 5 horas y 7 días. El engranaje abre los ajustes. En Windows el vidrio desenfoca de
verdad lo que hay atrás.

## Permitir o denegar desde la isla

Cuando Claude Code pide permiso, la pastilla se estira en **Permitir** y **Denegar**. Sin buscar la terminal.
La flechita despliega antes el comando entero, un paso por renglón, para que leas lo que estás aprobando.

<p align="center">
  <img src="docs/capturas/es/isla-permiso.png" alt="La isla pidiendo permiso para npm install, con los botones Denegar y Permitir" width="760">
</p>

<p align="center">
  <img src="docs/capturas/es/isla-comando.png" alt="El pedido desplegado: la herramienta, el proyecto, el chat y el comando completo" width="760">
</p>

También podés contestar desde el cartel de la mascota o desde [tu celular](#en-tu-celular). Si la isla no está en pantalla, el pedido va a la mascota.

## Te avisa cuando termina

Terminó, te necesita, error o límite de uso: la isla crece a dos renglones con el nombre del chat, y con un clic vas
a su terminal. Viene apagado: elegí **Dynamic Island** o **Las dos** en **Ajustes → Avisos**.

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

## La mascota

Te presento a **Wave**. Cuando Claude termina, pide permiso o se queda sin uso, aparece desde el borde de la
pantalla, te dice de qué chat y proyecto se trata, y se va sola. Comparte el trabajo con la isla o lo hace sola:
elegís vos.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/capturas/es/aviso-listo.gif" alt="Aviso de listo" height="200"><br>
      <sub>Listo, con un resumen de una línea</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/capturas/es/aviso-permiso.gif" alt="Aviso de permiso" height="200"><br>
      <sub>Permitir o Denegar en el cartel</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/capturas/es/aviso-limite.gif" alt="Aviso de límite de uso" height="200"><br>
      <sub>Límite de uso y errores de la API</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/estilos.gif" alt="Cinco estilos (Clásico, Sakura, Ninja, Robot y Hamburguesa), colores, vestuario o tu propia imagen, y un modo compañera que vive en tu barra de tareas o Dock." width="720">
  <br>
  <sub>Cinco estilos (Clásico, Sakura, Ninja, Robot y Hamburguesa), colores, vestuario o tu propia imagen, y un modo compañera que vive en tu barra de tareas o Dock. <a href="docs/README.es.md#estilos">Miralos moverse →</a></sub>
</p>

Además: los avisos de varias sesiones hacen fila, nada aparece sobre pantalla completa ni si estás mirando la terminal,
**No molestar** se puede programar por horario, hay tema claro y oscuro y sonidos propios, y en Windows se actualiza
con un clic. Vale lo primero que contestes (isla, cartel o celular).

## Instalación

Necesitás [Claude Code](https://docs.claude.com/en/docs/claude-code): la CLI, la extensión del editor o la app de
escritorio.

**Windows 10 / 11**

1. Bajá [`WaveMascot-Setup.exe`](../../releases/latest/download/WaveMascot-Setup.exe).
2. Abrilo y hacé clic en **Sí**. No necesita permisos de administrador ni Python.

Si aparece SmartScreen, elegí **Más información → Ejecutar de todas formas**.

**macOS 13 o superior**

1. Bajá el `.dmg` de tu Mac: [chip Apple](../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg) ·
   [Intel](../../releases/latest/download/WaveMascot-Mac-Intel.dmg).
2. Arrastrá WaveMascot a Aplicaciones y abrilo.

La primera vez macOS te pide confirmar porque la app no está notarizada: [así se hace](docs/install.es.md#mac).

**Linux (Wayland)**

Necesitás Python 3.10 o más nuevo y XWayland.

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

Anda en GNOME, KDE Plasma, Sway, Hyprland y más: [detalles y límites](docs/install.es.md#linux).

Listo: la próxima vez que Claude Code termine, aparece Wave. No hace falta reiniciar nada. La
[guía de instalación](docs/install.es.md) explica cómo instalar desde el código, qué cambia el instalador, cómo
desinstalar y los problemas frecuentes.

## Ajustes

Hacé clic en el **ícono de Wave** (junto al reloj en Windows, en la barra de menús en Mac), en el engranaje de la
isla, o escribí **`/wavemascot`** en Claude Code. Todo se guarda solo.

<p align="center">
  <img src="docs/capturas/es/ajustes-4-isla.png" alt="Ajustes de la Dynamic Island con sus opciones" width="820"><br>
  <b>Dynamic Island</b>
</p>

<p align="center">
  <img src="docs/capturas/es/ajustes-5-uso.png" alt="Sección Uso: curva de tokens, modelos, sesiones, tiempo trabajado, caché y proyectos" width="820"><br>
  <b>Uso</b>
</p>

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/capturas/es/ajustes-1-avisos.png" alt="Sección Avisos: la tabla de eventos con sonido y celular por evento"><br><b>Avisos</b></td>
    <td width="50%" align="center"><img src="docs/capturas/es/ajustes-7-mascota.png" alt="Sección Apariencia con los cinco estilos"><br><b>Apariencia</b></td>
  </tr>
</table>

<details>
<summary><b>Qué tiene cada sección</b></summary>

<br>

| Sección | Qué cambiás |
|---|---|
| **No molestar** | Silencia todos los avisos hasta que lo apagues |
| Avisos | Quién avisa (mascota, isla o las dos), volumen, y por evento: pantalla, sonido y celular |
| Permisos | Aprobar desde la isla, el cartel de la mascota o Telegram |
| Celular | Conectar Telegram y cuándo mandar |
| Dynamic Island | Mostrarla, rayita, abrir con el mouse o con clic, ojos, tiempo, sesiones, uso y el vidrio |
| Uso | Tokens de 5 horas a 6 meses: curva, modelos, proyectos, tiempo trabajado y caché |
| Proyectos | Tus repositorios: ramas, worktrees y lo que falta subir |
| Apariencia · Cómo aparece | Estilo, color, vestuario, tamaño, modo, esquina y tiempo en pantalla |
| General | Idioma, tema, abrir al iniciar, actualizaciones |

Todo se guarda en `~/.wavemascot/config.json`. Hay más pantallas en la [galería](docs/README.es.md#ajustes).

</details>

## En tu celular

Cuando no estás en la compu, Wave te escribe por Telegram desde
[@WaveNotificationBot](https://t.me/WaveNotificationBot), y los pedidos de permiso traen los botones **Permitir** y
**Denegar**, que le contestan a Claude Code al instante. Es gratis, como todo WaveMascot.

<p align="center">
  <img src="docs/capturas/es/portada.gif" alt="Wave pidiendo permiso en la compu, y el mismo pedido aprobado desde Telegram" width="720">
</p>

Abrí **Celular** en los ajustes, tocá **Conectar con Telegram** y después **Iniciar** en el bot. No hay nada que crear
ni pegar. Por defecto solo te escribe si no tocaste el mouse ni el teclado en unos minutos.

## Privacidad

Todo corre en tu compu. El resumen, la Dynamic Island y Uso se leen localmente de los transcripts que
Claude Code ya guarda en tu disco; son cuentas hechas con esos archivos, no los límites oficiales de tu cuenta.
WaveMascot solo se conecta a internet para buscar en GitHub si hay una versión nueva (una vez por día como mucho) y,
si lo conectás, para mandar los avisos a Telegram. Las dos cosas se pueden apagar.

<details>
<summary><b>Cómo funciona Telegram</b></summary>

<br>

La clave del bot vive solo en un pequeño [Worker de Cloudflare](servidor/) que pasa cada mensaje sin guardarlo, y cada
instalación tiene su propia llave, que solo puede escribirle al chat que vinculó. Se manda lo que muestra el aviso
(mensaje, resumen, proyecto, título del chat, comando a aprobar). Mandale `/stop` al bot o tocá **Desconectar** para
cortar.

</details>

## Preguntas frecuentes

<details>
<summary><b>¿Cómo sabe qué está haciendo Claude Code?</b></summary>

<br>

Con los [hooks](https://docs.claude.com/en/docs/claude-code/hooks) de Claude Code. El instalador agrega unas líneas a
`~/.claude/settings.json` (con una copia de respaldo antes, y sin tocar las tuyas), y Claude Code llama a Wave cuando
termina, necesita algo, termina un subagente o llega a un límite. Al desinstalar se borran solo esas líneas. La
Dynamic Island además lee los transcripts de las sesiones en `~/.claude/projects`.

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

</details>

<details>
<summary><b>Wave no apareció</b></summary>

<br>

Mirá `~/.wavemascot/mascota.log`: cada evento dice si avisó o por qué no (pantalla completa, no molestar, terminal
enfocada, evento apagado…). Con el ícono de Wave → **Probar aviso** se fuerza uno. Más en
[problemas frecuentes](docs/install.es.md#problemas-frecuentes).

</details>

## Contribuir

Las preguntas e ideas van a [Discussions](../../discussions) y los errores a [Issues](../../issues/new/choose). Los
pull requests son bienvenidos, en español, inglés o portugués: mirá [CONTRIBUTING.md](CONTRIBUTING.md). Las imágenes
del README las dibuja la app misma con [`tools/capturas.py`](tools/capturas.py), con sesiones inventadas en vez de las
tuyas.

## Licencia

[MIT](LICENSE). Los instaladores incluyen PyQt6 (GPL v3) y otras bibliotecas; mirá [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>WaveMascot es un proyecto no oficial: no lo hace, respalda ni mantiene Anthropic. La mascota, el ícono y los
sonidos son originales y están generados por código.</sub>
