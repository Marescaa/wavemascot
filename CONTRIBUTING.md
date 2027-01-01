# Contributing to WaveMascot

Thanks for helping! English, Spanish and Portuguese are all welcome, in issues, discussions and pull requests.

## Questions, ideas and reports

- **Got a question or an idea?** Post it in [Discussions](../../discussions): chat, propose new outfits or states and
  share your setups.
- **Something doesn't work?** Open an [issue](../../issues/new/choose) with the bug template (add the last lines of
  the log, without private data).
- **Want to propose something specific?** Use the idea template in [issues](../../issues/new/choose).

English, Spanish and Portuguese are all welcome. Pull requests too: before sending one, run the tests
(`python -m unittest discover tests`), described below.

## Development

```powershell
python -m unittest discover tests          # installer, translations, styles, agents and update tests
powershell -ExecutionPolicy Bypass -File .\build.ps1   # builds dist\WaveMascot-Setup.exe (on Windows)
./build-mac.sh                             # builds dist/WaveMascot-Mac-<chip>.dmg (on a Mac)
./build-linux.sh                           # builds dist/WaveMascot-Linux-<arch>.tar.gz (on Linux)
python tools/capturas.py                   # redraws the screenshots and GIFs in docs/ from the real app
```

Pushing a `v*` tag (for example `v1.2.0`) makes GitHub Actions build the Windows installer, both Mac `.dmg` files
and both Linux `.tar.gz` files and attach them to the release, with that version's CHANGELOG section as the notes.
Every push to `main` runs the tests on Windows, macOS and Linux.

| File | What it is |
|---|---|
| `mascota.py` | The hook and the mascot window |
| `ajustes.py` | The settings window |
| `bandeja.py` | The tray / menu bar icon |
| `sprites.py` | The pixel art, the styles, the icons and the sounds (all generated in code) |
| `barra.py`, `aviso_isla.py`, `pedidos.py` | The Dynamic Island, its alerts and its permission requests |
| `seguimiento.py` | The sessions and how long is left, from Claude Code's transcripts |
| `limites.py` | The plan's session and weekly limits, from what Claude Code and Codex leave on disk and, if turned on, from `agy usage` |
| `agentes.py`, `otras_sesiones.py` | Codex, Cursor and Antigravity: what their hooks send and their sessions |
| `actualizacion.py` | Checks GitHub for a new version, downloads it and installs it |
| `idiomas.py` | The texts in English, Spanish, Portuguese, Turkish and French |
| `ventanas.py` | Windows, macOS and Linux windows: host terminal, focus, full screen, monitors |
| `ventanas_linux.py`, `gnome/` | The same on each Linux desktop: X11, Sway, Hyprland, KDE Plasma and the GNOME extension |
| `ventana_ajustada.py` | A window that shrinks to what's drawn, for desktops that don't let clicks through |
| `tests/escritorios/` | Runs WaveMascot on seven real Linux desktops, in containers |
| `instalador.py` | Install / uninstall (hook merge with backup); also the `.exe` installer and the Mac app's first run |
| `principal.py` | Entry point of `WaveMascot.exe`, `WaveMascot.app` and the Linux binary |
| `tools/capturas.py` | Makes the images in `docs/` (offscreen, without touching your settings) |

**Adding a language**: add it to `IDIOMAS` in `idiomas.py` and one translation per text; `tests/test_idiomas.py` tells
you if any is missing. Draw its flag in `bandera()` in `ajustes.py`.
