<div align="center">

<img src="docs/logo.png" alt="Wave, the WaveMascot mascot" width="104">

# WaveMascot

**The Dynamic Island for Claude Code, Codex and Cursor.**<br>
All your sessions in a glass pill at the top of your screen: how long is left, Allow or Deny, and a heads-up when
it's done. Nothing leaves your computer.

[![Latest release](https://img.shields.io/github/v/release/Marescaa/wavemascot?style=flat-square&label=release&color=d97757)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Marescaa/wavemascot/total?style=flat-square&color=4c8bf5)](../../releases)
![Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-5b6470?style=flat-square)
[![License: MIT](https://img.shields.io/github/license/Marescaa/wavemascot?style=flat-square&color=5b6470)](LICENSE)

<a href="../../releases/latest/download/WaveMascot-Setup.exe"><img src="https://img.shields.io/badge/Download-Windows-0a66c2?style=for-the-badge" alt="Download for Windows"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Download-Mac%20(Apple%20chip)-1f1f1f?style=for-the-badge" alt="Download for Mac with Apple chip"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-Intel.dmg"><img src="https://img.shields.io/badge/Download-Mac%20(Intel)-1f1f1f?style=for-the-badge" alt="Download for Mac with Intel"></a>
<a href="../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz"><img src="https://img.shields.io/badge/Download-Linux-e95420?style=for-the-badge" alt="Download for Linux"></a>

<sub>Free and open source · Windows 10/11, macOS 13+ and Linux · **English** · [Español](README.es.md) · [Português](README.pt.md)</sub>

<br><br>

<img src="docs/capturas/en/isla.gif" alt="The Dynamic Island: it stretches open with Claude Code, Codex and Cursor sessions, asks for permission, gets Allow clicked and says the task is done" width="800">

<br>

[Dynamic Island](#dynamic-island) · [Permissions](#allow-or-deny-from-the-island) · [Alerts](#it-tells-you-when-its-done) ·
[Works with](#works-with) · [Your week](#your-week-with-claude) · [Install](#install) · [Settings](#settings) · [Privacy](#privacy) ·
[Gallery](docs/README.md) · [FAQ](#faq) · [Changelog](CHANGELOG.md)

</div>

> [!NOTE]
> **New in 1.5.1:** your plan's limits on the island, a flat style with ten colors, you choose what the pill shows while
> Claude works, and on Mac your clicks go through around the island.
> [See everything that changed →](CHANGELOG.md)

## Dynamic Island

A small glass pill with **Wave's eyes**: awake while there's work going on, calm while it waits. Next to them, the
estimated time left and how many sessions are open. Hover it and it stretches open, like a liquid.

<p align="center">
  <img src="docs/capturas/en/isla-chica.png" alt="The island closed: eyes, time left, sessions and agents" width="760"><br>
  <b>At a glance</b><br>
  <sub>Time left for the next session to finish, sessions and sub-agents running.</sub>
</p>

<p align="center">
  <img src="docs/capturas/en/isla-abierta.png" alt="The island open: four sessions, from Claude Code, Codex and Cursor, with progress bars and the plan's limits" width="760"><br>
  <b>Every session</b><br>
  <sub>Title, project, tokens, task-list progress, the tool in use and a progress bar. Click one to jump to that chat.</sub>
</p>

**Your plan's limits are at the bottom**: how much of the session and the week you've used, and when they reset. They are
the official figures, from Claude or Codex, read on your computer. If there are none to show, you get your tokens for the last
5 hours and 7 days. The gear opens the settings.

## Allow or deny from the island

When Claude Code or Codex asks for permission, the pill stretches into **Allow** and **Deny**. No hunting for the terminal.
The arrow unfolds the whole command first, one step per line, so you read what you're approving.

<p align="center">
  <img src="docs/capturas/en/isla-permiso.png" alt="The island asking for permission for npm install, with Deny and Allow buttons" width="760">
</p>

<p align="center">
  <img src="docs/capturas/en/isla-comando.png" alt="The request unfolded: the tool, project, chat and the full command" width="760">
</p>

If nobody answers in time, the terminal asks as usual.

## It tells you when it's done

Finished, needs you, error or usage limit: the island grows to two lines with the chat's name, and one click takes
you to its terminal. Each event has its own switch and sound in **Settings → Alerts**.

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

## Make it yours

- **Glass or flat**: glass that really blurs what's behind it on Windows, or one solid color with no shine. There are five dark
  colors, and five light ones for the light theme.
- **What the pill shows while Claude works**: the time left, the time so far, the tasks done, the tool in use or the tokens. Or
  nothing, just the eyes.

<p align="center">
  <img src="docs/capturas/en/isla-lisa.png" alt="The flat island in its ten colors: five for the dark theme and five for the light one" width="640">
</p>

You pick it all in **Settings → Dynamic Island**, with a preview that changes as you go.

## Your week with Claude

Every Monday, eight full-screen stories about the week before: hours, tokens, peak hour, model, projects and your longest
request. The Dynamic Island tells them. Open them any time with **Settings → Usage → See your week**.

<p align="center">
  <img src="docs/capturas/en/semana.gif" alt="Your week with Claude: the island tells the hours, tokens, peak hour, model, projects and longest request, and ends with an image to share" width="640">
</p>

The last one has an image to share on **X, LinkedIn or WhatsApp**. It leaves your project names out unless you turn them on,
and you're always the one who posts.

<p align="center">
  <img src="docs/capturas/en/semana-imagen.png" alt="The image to share: my week with Claude, with hours, tokens, requests, chats, peak hour and the longest request" width="300">
</p>

<sub>On Windows the image is pasted into the post for you: for up to 90 seconds WaveMascot checks whether the field you're in is
that post, without saving what it reads. On Mac and Linux it's copied, and you paste it.</sub>

## Works with

| | Sessions on the island | "It's done" alert | Allow / Deny | Tokens and time left | Plan limits | Error and limit alerts |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Claude Code** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **Codex** | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| **Cursor** | ✓ | ✓ | in Cursor | – | – | errors only |
| **Antigravity CLI** (`agy`) | ✓ | ✓ | alerts you; answer in the terminal | ✓ | ✓ | errors only |

The gaps are things those programs don't tell other apps. Codex asks you to approve WaveMascot once, with `/hooks`; 
Cursor runs Claude Code's hooks on its own, so there's nothing to set up. For Antigravity it's the CLI
(`agy`), not the Antigravity IDE, and its permission alerts need the Dynamic Island on. In Usage, the tokens are Claude Code's only.

## Install

You need [Claude Code](https://docs.claude.com/en/docs/claude-code) (the CLI, the IDE extension or the desktop app),
Codex or Cursor: whichever you use.

**Windows 10 / 11**

1. Download [`WaveMascot-Setup.exe`](../../releases/latest/download/WaveMascot-Setup.exe).
2. Open it and click **Yes**. No administrator rights or Python needed.

If SmartScreen shows up, choose **More info → Run anyway**.

**macOS 13 or newer**

1. Download the `.dmg` for your Mac: [Apple chip](../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg) ·
   [Intel](../../releases/latest/download/WaveMascot-Mac-Intel.dmg).
2. Drag WaveMascot to Applications and open it.

The first time, macOS asks you to confirm because the app isn't notarized: [here's how](docs/install.md#mac).

**Linux**

1. Download the `.tar.gz`: [Intel or AMD](../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz) · [ARM](../../releases/latest/download/WaveMascot-Linux-arm64.tar.gz).
2. In that folder, extract it and install it. No `sudo` or Python needed:

   ```bash
   tar xzf WaveMascot-Linux-*.tar.gz && ./WaveMascot/WaveMascot instalar
   ```

It needs a 2022 or newer distribution (Ubuntu 22.04, Debian 12, Fedora 36…; on ARM, 2024 or newer). It works on X11 and on
Wayland, with GNOME, KDE Plasma, Sway and Hyprland. On GNOME it installs a small extension: log out and back in once so it
loads. [What each desktop can do](docs/install.md#x11-and-wayland).

**If you use Codex**, there's one more step: open it, type `/hooks` and approve WaveMascot's.

That's it: the next time a chat finishes, the island tells you. No restart needed. The
[installation guide](docs/install.md) covers installing from source, what the installer changes, uninstalling and
troubleshooting.

## Settings

Click **Wave's icon** (next to the clock on Windows and Linux, in the menu bar on Mac), the gear on the island, or
type **`/wavemascot`** in Claude Code. Everything saves on its own.

<p align="center">
  <img src="docs/capturas/en/ajustes-isla.png" alt="Dynamic Island settings, with a preview and three tabs: Look, What it shows and Behavior" width="820"><br>
  <b>Dynamic Island</b>
</p>

<p align="center">
  <img src="docs/capturas/en/ajustes-uso.png" alt="Usage section: the plan's limits, token curve, models, sessions, time worked, cache and projects" width="820"><br>
  <b>Usage</b>
</p>

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/capturas/en/ajustes-avisos.png" alt="Alerts section: the events table with screen and sound per event"><br><b>Alerts</b></td>
    <td width="50%" align="center"><img src="docs/capturas/en/ajustes-proyectos.png" alt="Projects section: repositories with their branches, worktrees and what's still to be pushed"><br><b>Projects</b></td>
  </tr>
</table>

<details>
<summary><b>What each section does</b></summary>

<br>

| Section | What you can change |
|---|---|
| **Do not disturb** | Mutes every notice until you turn it off |
| Alerts | Who alerts you (mascot, island or both), volume, and per event: screen and sound. In Advanced, how long a permission waits |
| Dynamic Island | Show it and, in three tabs: how it looks (glass or flat, with five colors per theme), what it shows, and how it behaves |
| Usage | Your Claude, Codex and Antigravity plans' session and weekly limits. Tokens from 5 hours to 6 months: curve, models, projects, time worked and cache |
| Projects | Your repositories: branches, worktrees and what's still to be pushed. Can be turned off |
| Mascot | Show it or not, its style, color and corner |
| General | Language, theme, open at startup, what it's connected to, updates, uninstall |

Everything is stored in `~/.wavemascot/config.json`. More screens in the [gallery](docs/README.md#settings).

</details>

### The mascot

**Wave**, the owner of those eyes, can also pop up from the edge of the screen with each alert. It's optional and comes turned
off: **Settings → Mascot**. [See it →](docs/README.md#the-mascot)

<p align="center"><img src="docs/estilos.gif" alt="Wave's five styles: Classic, Sakura, Ninja, Robot and Burger" width="360"></p>

## Privacy

**WaveMascot never sends your data anywhere.** There's no account, no server and no telemetry. The island, the summaries
and Usage are read on your computer from the files Claude Code, Codex and Cursor already keep on your disk. The token
counts are estimates from those files. Your plan's limits are the official ones, as Claude Code and Codex last received
them: a small plugin the installer adds (`~/.claude/skills/wavemascot-limits`) saves Claude Code's, with no requests and no
tokens. It needs a recent Claude Code; Antigravity's are off by default: if you turn
them on, WaveMascot runs `agy usage` every 5 minutes while you use it, and it spends no tokens. Cursor doesn't keep its limits
on your computer.

It uses the internet for just these things:

- **Asking GitHub for the latest version**, about once a day. Turn it off in **Settings → General**.
- **`git fetch` on your own repositories**, with your git, only while you have the **Projects** section open. Turned off right there.
- **Your Antigravity limits**, only if you turn them on in **Settings → General** and while you use the Antigravity CLI:
  WaveMascot runs `agy usage`, and `agy` asks Google.

The code is all here if you want to check.

## FAQ

<details>
<summary><b>How does it know what my agents are doing?</b></summary>

<br>

Through its [hooks](https://docs.claude.com/en/docs/claude-code/hooks). The installer adds a few entries to
`~/.claude/settings.json` and, if you use Codex, to `~/.codex/hooks.json`, or, if you use the Antigravity CLI, to `~/.gemini/config/hooks.json` (with a backup first, and without touching
yours), and they call WaveMascot when a chat finishes, needs something, a sub-agent ends or it hits a limit. Uninstalling
removes only those entries and the small plugin that saves your plan's limits. The Dynamic Island also reads the session files in `~/.claude/projects` and
`~/.codex/sessions`, and Antigravity's in `~/.gemini/antigravity-cli`.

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

The exception is Claude Code running on a different system than WaveMascot: Remote-SSH, Dev Containers, Codespaces or
WSL. There the hooks and the sessions stay on that side, so Wave doesn't hear about them. We're working on it
([#47](../../issues/47)); meanwhile, you can [send it the notices yourself](docs/install.md#notices-from-another-program).

</details>

<details>
<summary><b>Wave didn't show up</b></summary>

<br>

Check `~/.wavemascot/mascota.log`: each event says whether it notified or why not (full screen, do not disturb,
focused terminal, event turned off…). Wave's icon → **Test notice** forces one. More in
[troubleshooting](docs/install.md#troubleshooting).

</details>

<details>
<summary><b>I don't see my plan's limits</b></summary>

<br>

They show up after Claude's first response in a **new** chat: the ones you had open when you installed or updated don't count.
You also need a recent Claude Code. For Codex, they come from your chats of the last week. Antigravity's are off by
default: turn them on in **Settings → General**, with the island on. Cursor doesn't keep them on your computer.

</details>

<details>
<summary><b>How do I uninstall it?</b></summary>

<br>

**Settings → General → Uninstall**, at the bottom. It removes the app and its own hooks, leaves yours as they were, and asks
whether to delete your settings and stats too. [Other ways →](docs/install.md#uninstall)

</details>

## Contributing

**Got an idea?** Tell me in [What should WaveMascot do next?](../../discussions/40), and upvote the ones you like.
**Found a bug?** [Open an issue](../../issues/new/choose). The settings have a shortcut to each, above General. Questions go to [Discussions](../../discussions). Pull requests
are welcome, in English, Spanish or Portuguese: see [CONTRIBUTING.md](CONTRIBUTING.md). The README images are drawn
by the app itself with [`tools/capturas.py`](tools/capturas.py), using made-up sessions instead of yours.

## Thanks to

The people who have helped so far:

- [@superrob](https://github.com/superrob): Wayland support on GNOME, KDE Plasma, Sway and Hyprland, and the tests on seven desktops ([#33](https://github.com/Marescaa/wavemascot/pull/33)).
- [@rantagada](https://github.com/rantagada): on Mac, the clicks around the island, dragging it and the menu bar icon; choosing what the pill shows; and the first version of the plan limits ([#35](https://github.com/Marescaa/wavemascot/pull/35), [#36](https://github.com/Marescaa/wavemascot/pull/36), [#37](https://github.com/Marescaa/wavemascot/pull/37), [#39](https://github.com/Marescaa/wavemascot/pull/39)).
- [@Tharkis](https://github.com/Tharkis): the idea of the flat island ([#44](https://github.com/Marescaa/wavemascot/issues/44)).

## License

[MIT](LICENSE). The installers bundle PyQt6 (GPL v3) and other libraries; see [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>WaveMascot is an unofficial project, not made, endorsed or maintained by Anthropic. The mascot, icon and sounds
are original and generated in code.</sub>
