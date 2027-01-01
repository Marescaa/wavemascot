# Installation guide

[← Back to the README](../README.md) · **English** · [Español](install.es.md) · [Português](install.pt.md)

You need [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI, extension or desktop app), Codex or Cursor,
and Windows 10 or 11, macOS 13 (Ventura) or newer, or [Linux](#linux).

**With Codex** there's one extra step after installing: open Codex, type `/hooks` and approve WaveMascot's. If you install
Codex later, click **Connect** in **Settings → General**.

**With the Antigravity CLI** (`agy`, not the Antigravity IDE) there's nothing else to do: the installer adds one entry to
`~/.gemini/config/hooks.json`. If you install it later, click **Connect** in the same place.
Keep the Dynamic Island on: it's what notices when `agy` is waiting for your permission.
Your plan's limits are off by default, because `agy` asks Google for them: turn them on right below.

## Windows

### Option A: installer (recommended, no Python needed)

1. **[Download `WaveMascot-Setup.exe`](../../../releases/latest/download/WaveMascot-Setup.exe)** (always the latest
   version; it's also in [Releases](../../../releases/latest)).
2. Open it and click **Yes**. It installs into `%LOCALAPPDATA%\Programs\WaveMascot`, no administrator rights needed.
3. Done: the next time a chat finishes, the island tells you. If Claude Code was already open, there's no need to
   restart it.

> Windows SmartScreen may show "Windows protected your PC". Choose **More info → Run anyway**, or use option B if you'd
> rather install from source. You can verify the file with the release's `SHA256SUMS.txt`.

### Option B: from source (Python 3.10 or newer)

1. Get the code: [ZIP](../../../archive/refs/heads/main.zip) (unzip it) or
   `git clone https://github.com/Marescaa/wavemascot.git`.
2. Open PowerShell in that folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

`install.ps1` installs PyQt6 and Pillow only if they're missing. Options: `-Python <path to python.exe>`,
`-Destination <folder>`, `-NoStartup` (no tray icon when Windows starts).

## Mac

### Option A: the app (recommended, no Python needed)

You need macOS 13 (Ventura) or newer, on any Mac.

1. **Download the file for your Mac.** To know which one: Apple menu → **About This Mac**.
   - It says **Chip: Apple M1, M2, M3, M4…** → **[`WaveMascot-Mac-AppleSilicon.dmg`](../../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg)**
   - It says **Processor: Intel** → **[`WaveMascot-Mac-Intel.dmg`](../../../releases/latest/download/WaveMascot-Mac-Intel.dmg)**
2. **Open the `.dmg`** (double-click it in Downloads). A window shows WaveMascot and the Applications folder:
   **drag WaveMascot onto Applications**. You can then eject the WaveMascot disk in the Finder sidebar.
3. **Open WaveMascot** from Applications (or with Spotlight: <kbd>⌘</kbd> <kbd>Space</kbd>, type *WaveMascot*).
   The first time, macOS blocks it because the app isn't notarized by Apple (that needs a paid developer account):
   - **macOS 15 (Sequoia) or newer**: a window says *"Apple could not verify 'WaveMascot' is free of malware…"*.
     Click **Done**, open **System Settings → Privacy & Security**, scroll down to **Security** and click
     **Open Anyway** next to *"WaveMascot was blocked…"*. Confirm with **Open Anyway** and your password or Touch ID.
   - **macOS 13 or 14**: right-click (or <kbd>Control</kbd>-click) WaveMascot in Applications → **Open**, and
     **Open** again.

   It's only needed once; updates and the hooks don't ask again.
4. WaveMascot asks **"Install WaveMascot?"**: click **Yes**. It connects to Claude Code and tells you what it did.
5. Done: Wave's icon appears in the **menu bar** (top right). Click it → **Test notice** to see it. From now on it shows
   up whenever Claude Code finishes or needs something, in the terminal, VS Code or the Claude app. If Claude Code was
   already open, there's no need to restart it. To see it in Spanish or Portuguese, open the settings and pick the
   flag.

Good to know:

- **It doesn't ask for any permission** (no Accessibility, no Screen Recording, no notifications).
- If you open it straight from the `.dmg` without dragging it, it copies itself to Applications.
- **Settings**: menu bar icon → **Open settings**, `/wavemascot` in Claude Code, or open WaveMascot again from
  Applications.
- **Update**: download the new `.dmg`, drag WaveMascot onto Applications (**Replace**) and open it once.
- macOS shows *"Background Items Added"* the first time: that's the menu bar icon opening at login. You can turn it
  off in WaveMascot's settings or in **System Settings → General → Login Items**.
- To check the download: `shasum -a 256 ~/Downloads/WaveMascot-Mac-*.dmg` must match the release's
  `SHA256SUMS.txt`.

### Option B: from source (Python 3.10 or newer)

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

`install.sh` creates its own Python environment with PyQt6 and Pillow (your Python stays untouched). Options:
`--python <path to python3>`, `--destination <folder>`, `--no-startup` (no menu bar icon at login).

## Linux

On Intel and AMD it works on 64-bit distributions from 2022 on (glibc 2.35: Ubuntu 22.04, Debian 12, Fedora 36, Arch…). On
ARM, from 2024 on (glibc 2.39: Ubuntu 24.04, Debian 13, Fedora 40…).

### Option A: the package (recommended, no Python needed)

1. Download the file for your computer: **[`WaveMascot-Linux-x86_64.tar.gz`](../../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz)**
   (Intel or AMD, almost every PC) or **[`WaveMascot-Linux-arm64.tar.gz`](../../../releases/latest/download/WaveMascot-Linux-arm64.tar.gz)** (ARM).
2. In the folder where you downloaded it:

   ```bash
   tar xzf WaveMascot-Linux-*.tar.gz
   ./WaveMascot/WaveMascot instalar
   ```

   It installs into `~/.local/share/WaveMascot`, without `sudo`, and you can delete what you extracted. Opening
   `WaveMascot` with a double click also works: it asks before installing.
3. Done: the island opens when a chat is active. The settings are in the applications menu, under **WaveMascot**.

To update, do the same with the new file.

### Option B: from source (Python 3.10 or newer)

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

It needs Python's `venv` module (on Debian and Ubuntu, `sudo apt install python3-venv`) and Qt's X11 libraries (on
Debian and Ubuntu, `sudo apt install libxcb-cursor0`; the package from option A already includes them).

### X11 and Wayland

The island has to choose its place on the screen and Wayland doesn't let windows do that, so there it runs through XWayland,
which most desktops include. Wayland doesn't let an app know which window has the focus either, or bring one to the front.
WaveMascot does it in a different way on each desktop:

| Desktop on Wayland | How | Focus, full screen and "take me to that chat" |
|---|---|:---:|
| **GNOME** 45 or newer | a small extension that the installer adds | ✓ |
| **KDE Plasma** | a KWin script, loaded while the tray icon runs | ✓ |
| **Sway**, **Hyprland** | their own socket | ✓ |
| Others (labwc, older GNOME…) | – | only with X11 windows |

On X11 (Xfce, for example) all of it works, with nothing extra.

**On GNOME, log out and back in after installing**, so it loads the extension. It only tells WaveMascot which windows are open,
which one has the focus and whether it's in full screen, and brings one to the front when you click a chat; nothing leaves your
computer. To install without it: `./install.sh --no-extension`, or `./WaveMascot/WaveMascot instalar --sin-extension`. You can turn it off
in the Extensions app, and uninstalling removes it. Updates
remember that you left it out: to add it later, uninstall and install again.

GNOME doesn't show tray icons without another extension (AppIndicator, which Ubuntu includes): open the settings from the
applications menu, the gear on the island or `/wavemascot`.

## What the installer does on your computer

- **Copies the program** to `%LOCALAPPDATA%\Programs\WaveMascot` (Windows) or leaves the app in **Applications** (Mac;
  if you open it straight from the `.dmg`, it copies itself there). On Linux, `~/.local/share/WaveMascot`.
- **Connects Wave to Claude Code**: it adds a few lines (the *hooks*) to `~/.claude/settings.json` so Claude Code calls
  it when it finishes or needs something. If you have Codex, it does the same in `~/.codex/hooks.json`. What you already
  had in those files is left alone, and a backup is saved before changing them.
- **Creates the `/wavemascot` command**, which opens the settings from Claude Code.
- **Adds a small Claude Code plugin** in `~/.claude/skills/wavemascot-limits`: it saves your plan's limits, which Claude
  Code already has, for the island to show. It makes no requests and uses no tokens.
- **Puts Wave's icon next to the clock** (Windows, Linux) or **in the menu bar** (Mac, as a login item) every time
  you turn on your computer.

It doesn't need administrator rights, and if you uninstall it, everything goes back to how it was.

## Notices from another program

Any program on your computer can make Wave show a notice: run WaveMascot with `--estado` and pass it a JSON through
stdin, in UTF-8. On Windows:

```powershell
'{"hook_event_name":"Stop","last_assistant_message":"Build finished","cwd":"/home/me/shop"}' |
  & "$env:LOCALAPPDATA\Programs\WaveMascot\WaveMascot.exe" --estado listo
```

| `--estado` | `hook_event_name` | The text goes in |
|---|---|---|
| `listo` (done) | `Stop` | `last_assistant_message` |
| `permiso` (needs you) | `Notification` | `message` |
| `error` | `StopFailure` | `last_assistant_message`, and the type of error in `error` |

Two optional fields work with all three: `session_title` (the chat's name) and `cwd` (the project's folder; only its name
is shown). Your settings still apply, such as do not disturb. Anything not listed here can change without notice.

## Uninstall

- **Any system**: Settings → General → **Uninstall**, at the bottom. It lets you delete your settings too.
- **Windows, installed with the `.exe`**: Start menu → *WaveMascot* → **Uninstall WaveMascot**.
- **Windows, installed with `install.ps1`** (or either way):

  ```powershell
  powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
  ```

- **Mac**: Wave's icon in the menu bar → **Uninstall WaveMascot…** (or `./uninstall.sh`, either way). If you just drag
  the app to the Trash, Claude Code keeps working normally: its hooks do nothing while the app isn't there.

- **Linux**: applications menu → right-click *WaveMascot* → **Uninstall WaveMascot**, or
  `~/.local/share/WaveMascot/WaveMascot desinstalar`. From source: `./uninstall.sh`.

Uninstalling closes the mascot, removes **only its hooks** from `~/.claude/settings.json` and `~/.codex/hooks.json` (with
a backup first; yours stay exactly as they were), and deletes `/wavemascot`, the limits plugin, the shortcuts and the program. Your settings in `~/.wavemascot`
are kept; to delete them too: `uninstall.ps1 -DeleteSettings` or `uninstall.sh --delete-settings`.

## Troubleshooting

- **It doesn't show up**: check `~/.wavemascot/mascota.log`; each event says whether it notified or why not (full
  screen, do not disturb, focused terminal, event turned off...). Wave's icon → *Test notice* forces one.
- **The hooks don't run**: check with `/hooks` in Claude Code that the mascot's hooks are there.
- **Allow/Deny**: in the desktop app its own dialog still appears; the first answer wins.
- **Mac: "WaveMascot can't be opened" or "Apple could not verify…"**: see step 3 of [Install → Mac](#mac).
- **Mac: I don't see the icon in the menu bar**: on Macs with a notch, icons that don't fit are hidden; close a few
  other menu bar apps or open the settings with `/wavemascot`. If you quit it, open WaveMascot from Applications.
- **Mac: two notices**: turn off the notifications of your terminal or of the Claude app in **System Settings →
  Notifications**, so only Wave tells you.
- **Codex: nothing arrives**: open Codex, type `/hooks` and approve WaveMascot's. **Settings → General** says whether it's
  connected. Codex doesn't tell other apps about errors or usage limits, so there are no alerts for those.
- **Cursor: nothing arrives**: it runs Claude Code's hooks only if **Include Third-Party Plugins, Skills, and Other Configs**
  is on in its settings, under Agents (it is by default).
- **Cursor: it doesn't ask for permission on the island**: Cursor doesn't let other apps answer; allow or deny there.
- **Cursor on Windows, with a space in your user name**: Cursor can't run Claude Code's hooks then, so its chats don't show.
- **Linux: the island doesn't open**: run `~/.local/share/WaveMascot/WaveMascot bandeja` in a terminal to see the error. On
  Wayland, check that XWayland is installed (`echo $DISPLAY` must print something).
- **Linux: jagged edges**: your desktop has no compositor, so windows can't be translucent. It works the same.
