# Changelog

All notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

### Added

- **WaveMascot in French**: pick it in Settings, under General.
- **Antigravity CLI (`agy`, not the Antigravity IDE)**: its sessions on the island, with tokens, time left and sub-agents, and an
  alert when it finishes, fails or waits for your permission. The installer connects it if you have it; if you install it later, **Settings → General → Connect**.
  Permissions are still answered in the terminal, and their alerts need the Dynamic Island on.
- **Your Antigravity limits, if you want them**: off by default, because `agy` asks Google for them. Turn them on in
  **Settings → General**, with the Dynamic Island on.

### Changed

- **The language picker takes one row**: it shows your language, and the rest open right below it.
- **A new look for the "new version" card**: what's new in short lines, a full-width button and a progress bar while it
  downloads.

### Fixed

- "Update now" no longer gets cut off on that card.
- **Updates on Windows are only installed if their checksum is there and matches**: a release without `SHA256SUMS.txt`, or
  without a line for the installer, used to be installed unchecked.
- On Windows, the island no longer disappears when something is full screen on another monitor, like a remote desktop
  ([#53](https://github.com/Marescaa/wavemascot/issues/53)).
- Token counts use a decimal comma in every language but English, as in your weekly recap.
- Titles in Projects no longer get cut off in a narrow window in Spanish, Turkish and French.
- **The log no longer keeps the text of your messages, the answers, commands or chat titles**: it says which tool asked
  for permission and how long each summary was.

## [1.5.1] - 2026-12-30

Your plan's limits on the island, a flat style if you don't want the glass, and, on Mac, clicks that go through around it.

### Added

- **Your plan's limits on the island and in Usage**: how much of the session and the week you've used and when they reset.
  For Claude and Codex, read from your computer: no requests, no tokens, nothing to turn on. For Claude, the installer adds
  a small plugin; it starts with your next session and needs a recent Claude Code. Without limits to show, the island keeps
  showing tokens. With help from [@rantagada](https://github.com/rantagada)
  ([#36](https://github.com/Marescaa/wavemascot/pull/36)).
- **A flat island**, asked for by [@Tharkis](https://github.com/Tharkis)
  ([#44](https://github.com/Marescaa/wavemascot/issues/44)): one solid color, without the glass, the shine or the light that
  follows the mouse. Five dark colors, and five light ones for the light theme.
- **Choose what the small island shows while Claude works**, by [@rantagada](https://github.com/rantagada)
  ([#39](https://github.com/Marescaa/wavemascot/pull/39)): the time left (as before), the time so far, the tasks done, the
  tool in use or the tokens spent on your request.
- **A preview of the small island in Settings**, at the top of the Dynamic Island section: it changes, with a short
  animation, as you pick what the pill shows.
- **"Report a bug" and "I have an idea" in Settings**, above General: the first opens a new issue on GitHub with your
  WaveMascot version filled in, the second the ideas discussion.
- **An uninstall button in Settings → General**: it asks first and lets you delete your settings and stats too.

### Changed

- **The usage graph at the bottom of the open island** is now a smooth curve, like the one in Usage, instead of bars.
  It is Claude's, so it hides while the footer shows Codex's limits.
- **The Dynamic Island settings** are now three short tabs: Look, What it shows and Behavior. Options that do nothing with
  what you picked are hidden. Hiding the island with no active chats is now a single slider, from 1 to 60 minutes or never.
- With **While working** on None, the small island shows no main text (it used to say "Working" or "Waiting"):
  the eyes or the dot already tell, and the pill shrinks to fit.
- **On Mac, the menu bar icon is now a single color**, like the rest of the menu bar, by
  [@rantagada](https://github.com/rantagada) ([#37](https://github.com/Marescaa/wavemascot/pull/37)).

### Fixed

- **On Mac, the empty space around the island no longer blocks your clicks**, and while you drag the island it stays under
  the mouse, also near the menu bar. Both by [@rantagada](https://github.com/rantagada)
  ([#35](https://github.com/Marescaa/wavemascot/pull/35)).
- **On Windows, the selected option in some settings** no longer looks like it's written twice.
- **On Windows, uninstalling** waits for WaveMascot to close before deleting its folder, so no files are left behind.

## [1.5.0] - 2026-12-29

WaveMascot now runs on Linux, follows Codex and Cursor too, and no longer sends anything outside your computer.

### Added

- **Linux**: a `.tar.gz` for Intel/AMD and ARM that installs without `sudo`, plus `install.sh` from source. It runs on X11
  and, on Wayland, through XWayland.
- **Wayland support by [Robin Madsen (@superrob)](https://github.com/superrob)**
  ([#33](https://github.com/Marescaa/wavemascot/pull/33)). Wayland doesn't let an app know which window has the focus or
  bring one to the front, and Robin found how to do it on each desktop: a small **GNOME extension** that the installer adds
  (log out and back in once so it loads), a KWin script on KDE Plasma, and the Sway and Hyprland sockets. So a click takes you
  to your terminal, there are no alerts for the one you're looking at, and nothing pops over full screen. Also Robin's: clicks go
  through the empty space around the island, bars like waybar are respected, chats inside tmux are found, and every change
  is tested on seven real desktops. Thank you, Robin!
- **Codex**: its sessions on the island (title, tokens, plan and time left), an alert when it finishes, and Allow / Deny.
  Open Codex once and approve WaveMascot's hooks with `/hooks`. It doesn't report errors or usage limits to other apps, so
  there are no alerts for those.
- **Cursor**: its sessions on the island and an alert when it finishes, with nothing to set up. Cursor doesn't let other
  apps answer its permission requests: those stay in Cursor.
- **Clicking a session, an alert or a permission takes you to that exact chat** in the Claude desktop app, and in VS Code on
  Windows (with a single VS Code window open). In a terminal it brings the window to the front, as before.
- **Your week with Claude**: eight full-screen stories with last week's hours, tokens, peak hour, model, projects and longest
  request. The Dynamic Island tells them, or the mascot if you have it on. The last one has an image to share, which leaves
  your project names out unless you turn them on: X, LinkedIn and WhatsApp open a post with the link and, on
  Windows, paste the image into it (on Mac and Linux it's copied and you paste it). You're always the one who posts. On
  Mondays WaveMascot tells you it's ready (you can turn that off); "See your week" in Settings → Usage opens it any time. It's all worked out on your
  computer from Claude Code's transcripts. A request counts for up to 3 hours, so one left waiting for you doesn't inflate it.
- **"Works with" in Settings → General**: what WaveMascot is connected to and what's missing, if anything.
- **A switch for the mascot** in Settings → Mascot. Turned off, everything goes through the Dynamic Island. It goes hand in
  hand with "Who alerts you": choosing only the Dynamic Island turns the mascot off, and the other two turn it on.
- **A switch for Projects**: turned off, it doesn't read your repositories or run `git fetch` on them.

### Changed

- **New installs start with just the Dynamic Island**, with the mascot turned off. If you already use WaveMascot, yours
  stays as you had it, unless your alerts went only to the island: then the mascot is now off, and it no longer steps in
  when the island isn't on screen. If you still saw it (as a companion or for permissions), it stays on and "Who alerts
  you" becomes Both.
- **The mascot takes one short section instead of two**: the switch, style, color and corner, with the rest under Advanced.
- **Permissions no longer have their own section**: allowing or denying from the island is in Dynamic Island, from the
  mascot's card in Mascot, and how long they wait in Alerts → Advanced. "Who alerts you" is always there, too.
- **The settings window has round corners on Windows**, and "Advanced" lights up as a whole when you hover it.
- **Settings and README say exactly what uses the internet**: asking GitHub for the latest version (you can turn it off) and
  a `git fetch` of your own repositories while the Projects section is open.

### Removed

- **Alerts and permissions on Telegram**, with the Phone section and the server's code. Updating deletes the key that linked
  your computer to the bot. To unlink the chat on the bot's side too, send it `/stop`. The code is still in the
  [`v1.4.13`](https://github.com/Marescaa/wavemascot/tree/v1.4.13) tag.
- **Mascot options almost nobody needs**: your own image, random look, take everything off, custom alert texts, what the
  card shows (only the summary can be turned off now), "a life of its own" and "the eyes follow the mouse" (both always on).

### Fixed

- **Turning off "Tell me when there's a new version" now really stops the check**: opening the settings still asked GitHub.

## [1.4.13] - 2026-12-10

### Added

- **Desktop shortcut on Windows**: the installer now puts a WaveMascot icon on the desktop that opens the tray icon,
  so it is easy to find when it is closed. If you delete it, updates don't bring it back; it is never written over a
  shortcut of another program with the same name, and uninstalling removes it.

## [1.4.12] - 2026-12-10

### Changed

- **All new sounds**: the 17 old alert sounds are replaced by 14 new ones made from scratch, clean and short (one or
  two notes of glass, marimba, electric piano or kalimba), at 44.1 kHz stereo with a light room and matched loudness,
  so a bubble and a singing bowl sound equally loud. New defaults: Shine (done), Call (permission), Tap (subagent),
  Pause (limit), Descent (error) and Sunrise (tokens back). If you had picked a sound, it moves to the closest new one.

## [1.4.11] - 2026-12-09

### Added

- **"Your tokens are back" alert**: after you hit the usage limit, WaveMascot tells you when it resets. It is one
  more row in Settings → Alerts, with its own on/off switch, sound and Telegram switch, a teal color, and it shows
  on the Dynamic Island, on the mascot and on Telegram like the others. It needs the tray icon running.

### Changed

- **README rebuilt around the Dynamic Island**, with new pictures of permission requests, the alert and the thin line.

## [1.4.10] - 2026-12-08

### Changed

- **New logo**: Wave peeking out with its spark, drawn smooth instead of pixel art. It is the tray icon (in your
  mascot's color), the shortcut and app icon, and the README logo.
- **Settings, reorganized and lighter**: the sidebar is grouped like the app. Alerts, Permissions and Phone sit at
  the top, then the Dynamic Island, Usage and Projects under "Tool", and Appearance and How it appears under
  "Mascot". Rarely used options moved into an "Advanced" fold at the end of each section, and with that fold closed
  you see about 35 options instead of 60.
  - **Permissions has its own section**: approve from the Dynamic Island, the mascot's card or Telegram, all in one
    place (they used to be in three sections), with both wait times under Advanced.
  - **One option where there were two**: "Quiet in full screen" now silences alerts and hides the island together,
    and "The eyes follow the mouse" covers both the mascot and the island. The volume slider doubles as the sound
    switch (0 = no sound). "A life of its own" turns the companion's idle animations, walks and waiting small on or
    off at once. "Who alerts you" picks Mascot, Dynamic Island or Both in one control.
  - **Three island options are gone**: clicking a session always brings its window to the front, and the liquid
    bounce and the color pulse follow Windows' "Show animations in Windows" setting.
  - **iOS-style segmented controls**: every option bar (who alerts you, mode, theme, language, the Appearance
    tabs, the island's and Usage's) picks with a flat pill that slides over a borderless track, with thin dividers
    between the options. As the pill covers an option its text fades to orange (on who alerts you, mode and theme;
    on the tab-like bars, to the regular text color) and thickens a little, without moving or growing, so there's
    no magnifying-glass effect as the pill passes. Clicking no longer draws an orange outline (it only shows when
    you get there with Tab). Each option is as wide as its text, so the Alerts page no longer gets cut off on the
    right. In a narrow window (half the screen, for example) the preview folds away so the options keep fitting.
  - Opening an "Advanced" fold no longer makes the page shake, and if it opens at the bottom the page scrolls along
    so you see what appeared (unless you scroll yourself).

## [1.4.9] - 2026-12-05

### Added

- **Alerts on the Dynamic Island** (Settings → Alerts → How it appears, off by default): the usual alerts (finished,
  needs something, error, limit) can show up on the island, so you get them even with the mascot turned off. Pick
  **Island only** or **Island and mascot**. The island grows to two lines with an icon for each state, and a click
  takes you to that session's terminal. If the island isn't there (off, or covered by a full-screen app), the mascot
  delivers the alert instead, so none gets lost.

### Changed

- **Turning the Dynamic Island on with no active chat now tells you why it doesn't show up**: if "Hide it when no
  chat is active" is on, a notification explains that the island comes back on its own as soon as a chat moves.

### Fixed

- **More invisible characters are shown as � in permission requests** (zero-width space, Arabic letter mark, word
  joiner, soft hyphen, Unicode tag characters and similar): on the mascot's card, in the Dynamic Island and on
  Telegram, so hidden text can't sneak into what you're approving.
- The README's Usage screenshot shows a full day again.

## [1.4.8] - 2026-11-29

### Added

- **Drag the Dynamic Island anywhere**: grab it with the mouse and drop it near any edge of any monitor. It snaps like
  a magnet to the corners and the middle of that edge, slides into place and remembers where you left it on each
  monitor (also after a resolution change). A short click still does what it always did. At the bottom it opens
  upwards. This replaces the Left / Center / Right setting.
- **Thin-line mode** (Settings → Dynamic Island, off by default): when there's nothing to see, the island shrinks to
  a thin line against its edge, so it no longer covers your browser tabs. It unfolds when you rest the mouse on it
  (not when you just pass by), when Claude asks for permission or when a session finishes, and shrinks back on its
  own. While Claude works, the line pulses in your mascot's color.

### Changed

- **The Dynamic Island no longer shows up when you open WaveMascot** if no Claude Code chat is active. It appears on
  its own as soon as a session starts or moves (with "Hide it when no chat is active" on, the default).

## [1.4.7] - 2026-11-26

### Changed

- **Liquid glass notifications**: the mascot's card is now frosted glass with real blur behind it on Windows (it
  follows the Dynamic Island's blur option), with the mascot standing on top. Long paths and tokens wrap inside the card.
- **Compact permission card**: Allow, Deny and a terminal button in a single row. When you answer, the border turns
  green or red over one second.
- **Dashboard and Usage are now one clean Usage section**: pick 5 h, Today, 7 days, 1 month or 6 months and get one
  big number with a smooth area chart, a donut of your models, three figures and your top projects.
- **Today** is the calendar day, hour by hour, compared with yesterday up to this same time.
- **Cleaner, smoother charts** on soft cards: the curve morphs into the next period, numbers count to their value,
  the donut redistributes itself, list rows glide to their new place and a dot follows the mouse along the curve.
- Ctrl+5 opens Usage, Ctrl+6 Projects and Ctrl+7 General.

### Removed

- The "Time estimate accuracy" card. Its background calculation was what made these pages stutter when opening.

### Fixed

- Permission cards show the command as it is: symbols such as `*`, `|` or `>` are no longer removed, and it is no
  longer cut at the first sentence.
- A click that misses the buttons no longer closes a permission card that is still waiting for your answer.
- Newly shown buttons ignore clicks for a moment, so a click meant for something else can't approve a request.

## [1.4.6] - 2026-11-20

### Added

- **Projects section in Settings**: every git repo you use Claude Code in, with its branches, folders (worktrees) and
  what is pushed to GitHub, at a glance.
  - Three numbers on top: commits not pushed, uncommitted files and branches you could clean up.
  - One card per project. Closed, it says whether everything is up to date; open, it draws the branches as a map
    (the main branch is the trunk) with each branch's folder, its uncommitted changes, how far it drifted from main
    and whether it is pushed, only on this computer or deleted on GitHub. Branches already in main fold into one row.
  - It updates live while you look at it, and a branch's dot pulses when something changes. GitHub is checked every
    five minutes (or when you click "GitHub checked…"); a click on a folder opens it, a click on a branch opens it
    on GitHub.
  - Read-only and careful with other sessions: it never takes git's index lock, never prunes or deletes anything
    and every git call has a time limit. Repos inside WSL are read with WSL's own git, and only if WSL is already
    running (opening Settings never starts it).
- Ctrl+7 now opens Projects; General moved to Ctrl+8.

## [1.4.5] - 2026-11-20

### Added

- **Approve permissions from the Dynamic Island**: when Claude Code asks for permission, the pill stretches with the
  request in one or two words (`git push`, `Edit barra.py`, `github.com`) and **Deny** / **Allow** buttons, so you
  don't have to find the terminal window. A thin line shows the time left; after that the terminal decides as usual.
  - The arrow next to Allow unfolds the full request: one chained command per line, with the program highlighted.
  - When you answer, the pill gets a green (allowed) or red (denied) border for a moment.
  - Several requests at once queue up behind a "+1". Clicking the label brings that session's window to the front.
  - If the island takes the request, the mascot's card is not shown (one pair of buttons). If the island is off,
    hidden in full screen or WaveMascot is closed, the card shows as before, with no delay.
  - New option in Settings → Dynamic Island → Permissions (on by default). It works even if approving from the mascot
    is turned off.

### Fixed

- **The island no longer flickers while it changes size**: Windows redraws the blur behind it with a delay when it is
  resized, so the background flashed sharp for a frame or two. The blur now follows what is drawn and the glass
  covers a bit more while it moves.

## [1.4.4] - 2026-11-20

### Fixed

- **WaveMascot shows up in Windows search**: the installer now adds a `WaveMascot` shortcut to the Start menu that
  opens the app (the tray icon). Before, only the settings and uninstall shortcuts were there, so searching for
  WaveMascot did not offer a way to start it.
- Reinstalling removes the Start menu shortcuts of a previous install that are no longer created (for example the
  English names after switching to Spanish).
- Installing or uninstalling a copy in a folder such as `WaveMascot` no longer touches the shortcuts of another copy
  whose folder starts with the same name (`WaveMascot2`).

## [1.4.3] - 2026-11-20

### Added

- **Remove waiting sessions from the Dynamic Island**: hover over a waiting session in the open island and a × fades
  in on its right; click it and the session leaves the list. It comes back on its own as soon as that chat moves
  again (a new message, it starts working or runs agents). Removed sessions are remembered until WaveMascot restarts.

## [1.4.2] - 2026-11-20

### Added

- **Dynamic Island hides when no chat is active**: if no Claude Code chat has moved for a while (or Claude is closed),
  the island goes away and comes back on its own as soon as a chat moves. On by default after 10 minutes; change it
  in Settings → Dynamic Island → General (1 minute to 2 hours, or turn it off).

## [1.4.1] - 2026-11-20

### Fixed

- **Maximized settings window on Windows**: with the glass effect, maximizing the settings window left the old,
  smaller picture in the top-left corner and only blur over the rest of the screen. It now fills the screen
  (on any monitor, also after minimizing and restoring).

## [1.4.0] - 2026-11-17

### Added

- **Dynamic Island**: a liquid-glass pill at the top of the screen that shows your Claude Code sessions. Small, it
  shows your mascot's eyes (awake while Claude works, calm while it waits, closed with no sessions), the estimated
  time left and how many sessions there are; on hover it stretches to list each session (elapsed time, tokens, task-list
  progress, agents), the usage of the last 5 hours and 7 days and a button that opens the settings. Clicking a session
  brings its window to the front. On Windows the glass really blurs what is behind it. It hides while something is
  full screen.
- **Settings → Dynamic Island**: 15 options (position, open on hover or click, eyes, what the pill shows, how many
  sessions, blur, opacity, bounce, pulse…), applied live.
- **Settings → Dashboard**: today's tokens with the last 14 days, sessions, time Claude worked, projects of the week
  and how accurate the time estimate has been.
- **Settings → Usage**: tokens for the last 5 hours, day, 7 days, month or 6 months, with input, output, cache hit rate,
  models and projects, updated live. Everything is computed from the Claude Code transcripts on your computer.
- **Burger style** (beta): a new mascot style next to Classic, Sakura, Ninja and Robot — a bun with sesame, cheese
  and lettuce, a toothpick flag for an antenna and its own colors for the settings window.
- **Do not disturb** quick button at the top of the settings sidebar (also in the tray menu and the companion's menu):
  mutes every notification until you turn it off.

### Changed

- The settings window is liquid glass on Windows: a floating glass sidebar, capsule controls and your mascot's eyes
  in the header. The scheduled "Do not disturb" section is now called "Automatic silence".
- The time-left estimate weighs past turns that look like the current one (same project and session, tools used so
  far, prompt length and task-list progress). Measured on ~1,500 real turns, estimates within 2× of the truth went
  from 34 % to 40 %.

### Fixed

- Opening the settings no longer flashes a dozen tiny windows before the main one appears.


## [1.3.1] - 2026-11-03

### Changed

- **Telegram is free for everyone again**: WaveMascot Pro is gone. Notifications and Allow/Deny from the phone work
  with no plan, trial or payment. Installations still on 1.3.0 get it too, without updating: the server now tells
  them everything is free, so the PRO badge and the padlocks disappear.
- The bot's `/pro`, `/paysupport` and `/terms` commands only say it's free now; the menu is back to `/help` and `/stop`.

### Removed

- The Pro guide, the plan card and the padlock on the Phone tab (`guia_pro.py`), and the server's payments.

## [1.3.0] - 2026-10-23

### Added

- **WaveMascot Pro**: Telegram notifications and Allow/Deny from the phone are now part of Pro, with a 7-day free
  trial that starts when you connect. Everything else stays free and open source.
  - A **PRO** badge on the Phone tab and a plan card at the top of it. Tapping either opens a guide: what Pro
    includes, what stays free, and three steps to unlock it (connect Telegram, pick a plan, pay with Telegram Stars).
    It detects the payment by itself and celebrates with confetti.
  - Plans: monthly (Telegram renews it; cancel anytime with `/pro`) or lifetime. One Pro covers every computer
    linked to the same Telegram account.
  - Without Pro, the mascot keeps notifying on screen and permission requests go back to the terminal; the bot
    explains it once and reminds you a day before the trial ends. The Phone tab's options show up locked, with a
    padlock card to try it free or unlock Pro.
  - New bot commands: `/pro`, `/paysupport`, `/terms`. The server decides who is Pro; `COBRAR = "no"` turns billing
    off.
- **Mascot styles (beta)**: Classic, Sakura, Ninja and Robot, in the **Mascot** tab. A style changes the mascot's
  face and how it shows up, celebrates and leaves; the settings window only takes its colors.
  - **Sakura**: big shiny eyes with lashes, a cherry blossom on the antenna, a heart-shaped shine and a flower clip.
    Floats in on a gust of petals and celebrates with hearts.
  - **Ninja**: mask with a red headband and determined brows, plus a skin tone of your choice. Rolls in hidden in a
    smoke cloud that bursts into a guard pose, and throws a shuriken when a task is done.
  - **Robot**: visor with light-up eyes, speaker mouth and bolts. Flies in on rocket boots, lands and boots up, and
    takes off when it leaves.
  - Every style still slides in from the edge; Classic looks and moves exactly as before.
  - Each style keeps its own color, and the outfit works with all of them. Five new colors (Shadow, Steel, Crimson,
    Forest, Night); the swatches are now sorted by hue, with the neutrals on their own row.
  - The settings preview now shows the whole notice: it slides in, shows the card for the chosen duration and leaves.

- **Notifications on your phone through Telegram**, with Wave animated (a GIF of each state), from the official bot
  **@WaveNotificationBot**. New **Phone** tab in the settings: tap **Connect Telegram**, Telegram opens with a one-time
  code and you tap **Start**. Nothing to create or paste.
  - By default it only sends when you're away from the computer (no mouse or keyboard for 3 minutes, adjustable), so
    you don't get everything twice. Mute and Do Not Disturb apply too.
  - Pick which notices go to the phone (done, needs something, sub-agent, usage limit, API error) and whether they
    include the GIF. A custom image is sent instead of the drawn mascot.
  - Sent from a separate process, so the network never slows down Claude Code; a permission request that arrives as
    two events is sent once. Send /stop to the bot or tap **Disconnect** to stop.
  - **Allow or deny permissions from Telegram**: when Claude asks for permission and you're away, the message shows
    the full command with **Allow** and **Deny** buttons, and your answer goes straight back to Claude Code. Whatever
    comes first wins (the phone, Wave's buttons or the terminal) and the other side updates itself. Waits up to
    9 minutes (adjustable); the permission hook timeout is now 600 s.
  - The bot's token lives only on a small Cloudflare Worker (`servidor/`); each installation gets its own key that can
    only message the chat it linked. Messages are relayed, not stored.

- **Update notice**: WaveMascot checks GitHub at most once a day. When there's a new version, Wave says so once
  (with **Update** and **Not now**), a small "⬇ version" pill appears next to the language flag in the settings and
  the tray menu offers **Update to version…**. On Windows, **Update** downloads the installer, checks it against
  `SHA256SUMS.txt` and installs it silently, keeping your settings; on macOS it opens the download page. Releases now
  include this version's CHANGELOG section, which the app shows as "what's new".

### Changed

- The settings window opens a little wider (980 px) so every tab fits with the PRO badge.
- On Windows, the settings window draws its own title bar in the app's colors, with minimize, maximize and close
  buttons that follow the theme. It still snaps to the edges, resizes from the borders and keeps its shadow.
- The Windows build keeps `libssl`/`libcrypto` (needed for HTTPS to Telegram and GitHub).

## [1.2.0] - 2026-10-19

### Added

- **macOS** (13 Ventura or newer, Apple Silicon and Intel). The same mascot, notices, companion mode, settings and
  languages as on Windows:
  - `WaveMascot-Mac-AppleSilicon.dmg` and `WaveMascot-Mac-Intel.dmg` in every release. Opening the app the first time
    installs it (and copies it to Applications if it was opened from the `.dmg`); opening it again shows the settings.
  - Wave's icon lives in the menu bar (with **Uninstall WaveMascot…**), opens at login with a LaunchAgent and has no
    Dock icon; the settings window does, like any window.
  - The notice shows up on the monitor of the Claude Code window, skips full-screen apps and the focused terminal
    (Terminal, iTerm2, VS Code, the Claude app…), and **Go to terminal** brings it to the front.
  - The mascot floats over every desktop (Space) without stealing focus from the terminal when you click it.
  - Text uses the macOS system font at the same pixel size as on Windows.
  - Hooks do nothing (instead of failing) if the app is dragged to the Trash without uninstalling.
  - `install.sh` / `uninstall.sh` to install from source (with its own Python virtual environment).
- `build-mac.sh` builds the app and the `.dmg`; the release workflow builds the Windows installer and both Mac `.dmg`
  files, with one `SHA256SUMS.txt` for all of them.
- Tests run on Windows and macOS on every push to `main` and on pull requests.

## [1.1.0] - 2026-10-18

### Added

- Languages: English, Spanish and Portuguese across the whole app (notices, buttons, settings, tray menu, installer).
  English is the default.
- Language flag at the top right of the settings window; switching rebuilds the window in place, on the same tab.
- Qt's own texts (Yes/No, Copy/Paste…) follow the chosen language.
- README in English, Spanish ([README.es.md](README.es.md)) and Portuguese ([README.pt.md](README.pt.md)).
- Test that fails if any visible text is missing a translation.

### Changed

- The default messages are now empty and use the automatic text in your language; the previous fixed Spanish
  default is migrated automatically.
- `install.ps1` / `uninstall.ps1` print in English and accept `-Destination`, `-NoStartup` and `-DeleteSettings`
  (the Spanish names still work).
- `TERCEROS.md` is now [THIRD_PARTY.md](THIRD_PARTY.md).

### Fixed

- Outfit names that don't fit on one line now wrap to a second line instead of being cut off.

## [1.0.0] - 2026-10-18

First public release of WaveMascot.

### Added

- Pixel-art mascot that replaces Claude Code's Windows notification: it slides in from the edge of the screen, shows
  the chat, project, duration and a summary of the answer, and leaves on its own or with a click.
- `done`, `permission`, `thinking`, `subagent`, `limit` and `error` states, each with its own animation and sound.
- Allow / Deny from the mascot with the `PermissionRequest` hook; button to focus the terminal.
- Companion mode: small on the taskbar, with walks, eyes that follow the cursor and a nap when you hit the usage limit.
- Settings window with a live preview, tray icon and the `/wavemascot` command.
- Outfits (colors, heads, clothes, accessories), your own image, sizes, dark / light / accent themes and a sound per
  event.
- Do not disturb by schedule, over full-screen apps and when the terminal has focus; minimum duration to notify.
- Several Claude Code sessions at once: each notice shows its project and notices from other sessions queue up.
- Multiple monitors: the notice shows up on the monitor of the Claude Code window.
- Works without `config.json` (defaults) and without an audio device; errors go to the log and never block Claude
  Code.
- `install.ps1` / `uninstall.ps1`: hook merge into `~/.claude/settings.json` with a backup first, without touching
  existing hooks; uninstalling leaves the file as it was.
- `WaveMascot-Setup.exe` installer (PyInstaller, no Python or administrator rights needed) and a GitHub Actions
  workflow that publishes it on every `v*` tag.

[1.4.13]: ../../releases/tag/v1.4.13
[1.4.12]: ../../releases/tag/v1.4.12
[1.4.11]: ../../releases/tag/v1.4.11
[1.4.10]: ../../releases/tag/v1.4.10
[1.4.9]: ../../releases/tag/v1.4.9
[1.4.8]: ../../releases/tag/v1.4.8
[1.4.7]: ../../releases/tag/v1.4.7
[1.4.4]: ../../releases/tag/v1.4.4
[1.4.3]: ../../releases/tag/v1.4.3
[1.4.2]: ../../releases/tag/v1.4.2
[1.4.1]: ../../releases/tag/v1.4.1
[1.4.0]: ../../releases/tag/v1.4.0
[1.3.1]: ../../releases/tag/v1.3.1
[1.3.0]: ../../releases/tag/v1.3.0
[1.2.0]: ../../releases/tag/v1.2.0
[1.1.0]: ../../releases/tag/v1.1.0
[1.0.0]: ../../releases/tag/v1.0.0
