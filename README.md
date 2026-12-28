<div align="center">

<img src="docs/logo.png" alt="Wave, the WaveMascot mascot" width="104">

# WaveMascot

**The Dynamic Island for Claude Code.**<br>
All your sessions in a glass pill at the top of your screen: how long is left, Allow or Deny, and a heads-up when
it's done. With a pixel-art mascot that goes looking for you.

[![Latest release](https://img.shields.io/github/v/release/Marescaa/wavemascot?style=flat-square&label=release&color=d97757)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Marescaa/wavemascot/total?style=flat-square&color=4c8bf5)](../../releases)
![Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-5b6470?style=flat-square)
[![License: MIT](https://img.shields.io/github/license/Marescaa/wavemascot?style=flat-square&color=5b6470)](LICENSE)

<a href="../../releases/latest/download/WaveMascot-Setup.exe"><img src="https://img.shields.io/badge/Download-Windows-0a66c2?style=for-the-badge" alt="Download for Windows"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Download-Mac%20(Apple%20chip)-1f1f1f?style=for-the-badge" alt="Download for Mac with Apple chip"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-Intel.dmg"><img src="https://img.shields.io/badge/Download-Mac%20(Intel)-1f1f1f?style=for-the-badge" alt="Download for Mac with Intel"></a>

<sub>Free and open source · Windows 10/11, macOS 13+ and Linux · **English** · [Español](README.es.md) · [Português](README.pt.md)</sub>

<br><br>

<img src="docs/capturas/en/isla.gif" alt="The Dynamic Island: it stretches open with three Claude Code sessions, asks for permission, gets Allow clicked and says the task is done" width="800">

<br>

[Dynamic Island](#dynamic-island) · [Permissions](#allow-or-deny-from-the-island) · [Alerts](#it-tells-you-when-its-done) ·
[The mascot](#the-mascot) · [Install](#install) · [Settings](#settings) · [Phone](#on-your-phone) ·
[Gallery](docs/README.md) · [FAQ](#faq) · [Changelog](CHANGELOG.md)

</div>

> [!NOTE]
> **New:** answer permissions on the island, get your alerts there, and drag it to any edge of any monitor.
> [See everything that changed →](CHANGELOG.md)

## Dynamic Island

A small glass pill with **your mascot's eyes**: awake while Claude works, calm while it waits. Next to them, the
estimated time left and how many sessions are open. Hover it and it stretches open, like a liquid.

<p align="center">
  <img src="docs/capturas/en/isla-chica.png" alt="The island closed: eyes, time left, sessions and agents" width="760"><br>
  <b>At a glance</b><br>
  <sub>Time left for the next session to finish, sessions and sub-agents running.</sub>
</p>

<p align="center">
  <img src="docs/capturas/en/isla-abierta.png" alt="The island open: three sessions with progress bars and usage" width="760"><br>
  <b>Every session</b><br>
  <sub>Title, project, tokens, task-list progress, the tool in use and a progress bar. Click one to jump to its window.</sub>
</p>

At the bottom, your tokens for the last 5 hours and 7 days. The gear opens the settings. On Windows the glass really
blurs what's behind it.

## Allow or deny from the island

When Claude Code asks for permission, the pill stretches into **Allow** and **Deny**. No hunting for the terminal.
The arrow unfolds the whole command first, one step per line, so you read what you're approving.

<p align="center">
  <img src="docs/capturas/en/isla-permiso.png" alt="The island asking for permission for npm install, with Deny and Allow buttons" width="760">
</p>

<p align="center">
  <img src="docs/capturas/en/isla-comando.png" alt="The request unfolded: the tool, project, chat and the full command" width="760">
</p>

You can also answer from the mascot's card or from [your phone](#on-your-phone). If the island isn't on screen, the request goes to the mascot.

## It tells you when it's done

Finished, needs you, error or usage limit: the island grows to two lines with the chat's name, and one click takes
you to its terminal. It's off by default: pick **Dynamic Island** or **Both** in **Settings → Alerts**.

<p align="center">
  <img src="docs/capturas/en/isla-aviso.png" alt="The island saying a chat is done, with its duration and project" width="760">
</p>

## There when you need it

- **Drag it anywhere**: any edge of any monitor. It snaps to the corners and the middle, and remembers the spot.
- **Thin line**: optionally it shrinks to a sliver when there's nothing to look at (below).
- **Hides by itself** when something is full screen, or when no chat has moved for a while.
- **Clean list**: remove waiting sessions with the ×.

<p align="center">
  <img src="docs/capturas/en/isla-raya.png" alt="The island shrunk to a thin line at the top of the screen" width="760">
</p>

## The mascot

Meet **Wave**. When Claude finishes, asks for permission or runs out of usage, it slides in from the edge of the
screen, tells you which chat and project it's about, and leaves on its own. It shares the work with the island or
does it alone: your call.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/capturas/en/aviso-listo.gif" alt="Done notice" height="200"><br>
      <sub>Done, with a one-line summary</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/capturas/en/aviso-permiso.gif" alt="Permission notice" height="200"><br>
      <sub>Allow or Deny on the card</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/capturas/en/aviso-limite.gif" alt="Usage limit notice" height="200"><br>
      <sub>Usage limit and API errors</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/estilos.gif" alt="Five styles (Classic, Sakura, Ninja, Robot and Burger), colors, outfits or your own image, plus a companion mode that lives on your taskbar or Dock." width="720">
  <br>
  <sub>Five styles (Classic, Sakura, Ninja, Robot and Burger), colors, outfits or your own image, plus a companion mode that lives on your taskbar or Dock. <a href="docs/README.md#styles">See them move →</a></sub>
</p>

Also: alerts from several sessions queue up, nothing pops over full-screen apps or while you're looking at the terminal,
**Do not disturb** can run on a schedule, there are light and dark themes and your own sounds, and on Windows updates
install in one click. Whichever you answer first (island, card or phone) wins.

## Install

Requires [Claude Code](https://docs.claude.com/en/docs/claude-code): the CLI, the IDE extension or the desktop app.

**Windows 10 / 11**

1. Download [`WaveMascot-Setup.exe`](../../releases/latest/download/WaveMascot-Setup.exe).
2. Open it and click **Yes**. No administrator rights or Python needed.

If SmartScreen shows up, choose **More info → Run anyway**.

**macOS 13 or newer**

1. Download the `.dmg` for your Mac: [Apple chip](../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg) ·
   [Intel](../../releases/latest/download/WaveMascot-Mac-Intel.dmg).
2. Drag WaveMascot to Applications and open it.

The first time, macOS asks you to confirm because the app isn't notarized: [here's how](docs/install.md#mac).

**Linux (Wayland)**

You need Python 3.10 or newer and XWayland.

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

Works on GNOME, KDE Plasma, Sway, Hyprland and more: [details and limits](docs/install.md#linux).

That's it: the next time Claude Code finishes, Wave shows up. No restart needed. The
[installation guide](docs/install.md) covers installing from source, what the installer changes, uninstalling and
troubleshooting.

## Settings

Click **Wave's icon** (next to the clock on Windows, in the menu bar on Mac, in the tray on Linux), the gear on the island, or type
**`/wavemascot`** in Claude Code. Everything saves on its own.

<p align="center">
  <img src="docs/capturas/en/ajustes-4-isla.png" alt="Dynamic Island settings with their options" width="820"><br>
  <b>Dynamic Island</b>
</p>

<p align="center">
  <img src="docs/capturas/en/ajustes-5-uso.png" alt="Usage section: token curve, models, sessions, time worked, cache and projects" width="820"><br>
  <b>Usage</b>
</p>

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/capturas/en/ajustes-1-avisos.png" alt="Alerts section: the events table with sound and phone per event"><br><b>Alerts</b></td>
    <td width="50%" align="center"><img src="docs/capturas/en/ajustes-7-mascota.png" alt="Appearance section with the five styles"><br><b>Appearance</b></td>
  </tr>
</table>

<details>
<summary><b>What each section does</b></summary>

<br>

| Section | What you can change |
|---|---|
| **Do not disturb** | Mutes every notice until you turn it off |
| Alerts | Who alerts you (mascot, island or both), volume, and per event: screen, sound and phone |
| Permissions | Approve from the island, the mascot's card or Telegram |
| Phone | Connect Telegram and when to send |
| Dynamic Island | Show it, thin line, open on hover or click, eyes, time left, sessions, usage and the glass |
| Usage | Tokens from 5 hours to 6 months: curve, models, projects, time worked and cache |
| Projects | Your repositories: branches, worktrees and what's still to be pushed |
| Appearance · How it appears | Style, color, outfit, size, mode, corner and time on screen |
| General | Language, theme, open at startup, updates |

Everything is stored in `~/.wavemascot/config.json`. More screens in the [gallery](docs/README.md#settings).

</details>

## On your phone

When you're away from the computer, Wave messages you on Telegram from
[@WaveNotificationBot](https://t.me/WaveNotificationBot), and permission requests come with **Allow** and **Deny**
buttons that answer Claude Code right away. It's free, like the rest of WaveMascot.

<p align="center">
  <img src="docs/capturas/en/portada.gif" alt="Wave asking for permission on the desktop, and the same request approved from Telegram" width="720">
</p>

Open **Phone** in the settings, tap **Connect Telegram** and then **Start** in the bot. Nothing to create or paste. By
default it only messages you when there's been no mouse or keyboard activity for a few minutes.

## Privacy

Everything runs on your computer. The summary, the Dynamic Island and Usage are read locally from the
transcripts Claude Code already keeps on your disk; they're estimates from those files, not your account's official
limits. WaveMascot only goes online to check GitHub for a new version (at most once a day) and, if you connect it, to
send notices to Telegram. Both can be turned off.

<details>
<summary><b>How Telegram works</b></summary>

<br>

The bot's token lives only on a small [Cloudflare Worker](servidor/) that relays each message without storing it, and
each installation gets its own key that can only message the chat it linked. What gets sent is what the notice shows
(message, summary, project, chat title, command to approve). Send `/stop` to the bot or tap **Disconnect** to stop.

</details>

## FAQ

<details>
<summary><b>How does it know what Claude Code is doing?</b></summary>

<br>

Through Claude Code's [hooks](https://docs.claude.com/en/docs/claude-code/hooks). The installer adds a few entries to
`~/.claude/settings.json` (with a backup first, and without touching yours), and Claude Code calls Wave when it
finishes, needs something, a sub-agent ends or it hits a limit. Uninstalling removes only those entries. The Dynamic
Island also reads the session transcripts in `~/.claude/projects`.

</details>

<details>
<summary><b>How does it know how much time is left?</b></summary>

<br>

It can't know for sure, so it estimates: it looks at your past turns that resemble the current one (same project and
session, tools used so far, how long your message was, how far along Claude's task list is) and takes what they had
left. The more you use it, the better it gets.

</details>

<details>
<summary><b>I get two notifications every time</b></summary>

<br>

Turn off Claude Code's own notifications (or your terminal's, on Mac in **System Settings → Notifications**), so only
Wave tells you.

</details>

<details>
<summary><b>Does it work with the VS Code extension or the desktop app?</b></summary>

<br>

Yes: the hooks are the same for the CLI, the IDE extensions and the desktop app. In the desktop app its own
permission dialog still appears too; whichever answer comes first wins.

</details>

<details>
<summary><b>Wave didn't show up</b></summary>

<br>

Check `~/.wavemascot/mascota.log`: each event says whether it notified or why not (full screen, do not disturb,
focused terminal, event turned off…). Wave's icon → **Test notice** forces one. More in
[troubleshooting](docs/install.md#troubleshooting).

</details>

## Contributing

Questions and ideas go to [Discussions](../../discussions), bugs to [Issues](../../issues/new/choose). Pull requests
are welcome, in English, Spanish or Portuguese: see [CONTRIBUTING.md](CONTRIBUTING.md). The README images are drawn
by the app itself with [`tools/capturas.py`](tools/capturas.py), using made-up sessions instead of yours.

## License

[MIT](LICENSE). The installers bundle PyQt6 (GPL v3) and other libraries; see [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>WaveMascot is an unofficial project, not made, endorsed or maintained by Anthropic. The mascot, icon and sounds
are original and generated in code.</sub>
