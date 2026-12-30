#!/bin/bash
# Installs WaveMascot from source on macOS and Linux (the same thing install.ps1 does on Windows).
#
# Copies the files to the install folder, creates a Python virtual environment there with PyQt6 and
# Pillow (your Python stays untouched), adds the hooks to ~/.claude/settings.json without touching the
# ones you already have (a backup is saved first), and creates the /wavemascot command and the menu bar
# icon (on Linux, the entry in the applications menu). To undo it: uninstall.sh.
#
#   ./install.sh
#   ./install.sh --python /opt/homebrew/bin/python3.13 --no-startup
#
# Options: --destination DIR, --claude-dir DIR, --python PATH, --no-startup (don't open it at login),
#          --no-extension (GNOME: without the extension that reads the focus and full screen).
set -euo pipefail

origen="$(cd "$(dirname "$0")" && pwd)"
linux=""
[ "$(uname -s)" = Linux ] && linux=1
if [ -n "$linux" ]; then
  destino="${XDG_DATA_HOME:-$HOME/.local/share}/WaveMascot"
else
  destino="$HOME/Library/Application Support/WaveMascot"
fi
claude_dir="$HOME/.claude"
python=""
sin_inicio=""
sin_extension=""
while [ $# -gt 0 ]; do
  case "$1" in
    --destination|--destino) destino="$2"; shift 2 ;;
    --claude-dir) claude_dir="$2"; shift 2 ;;
    --python) python="$2"; shift 2 ;;
    --no-startup|--sin-inicio) sin_inicio="--sin-inicio"; shift ;;
    --no-extension|--sin-extension) sin_extension="--sin-extension"; shift ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done
archivos=(mascota.py ajustes.py bandeja.py sprites.py ventanas.py ventanas_linux.py ventana_ajustada.py instalador.py idiomas.py actualizacion.py marco.py animacion.py seguimiento.py agentes.py otras_sesiones.py barra.py estadisticas.py limites.py paneles.py ojos.py pedidos.py aviso_isla.py repos.py proyectos.py wrapped.py uninstall.sh
          requirements.txt LICENSE)

buscar_python() {
  if [ -n "$python" ]; then echo "$python"; return; fi
  for c in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
      command -v "$c"; return
    fi
  done
  echo "Python 3.10 or newer was not found. Install it from https://www.python.org (or with your package manager)" \
       "or pass --python <path>." >&2
  exit 1
}

echo "WaveMascot: installing from source"
py="$(buscar_python)"
"$py" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "Python 3.10 or newer is required ($py)." >&2; exit 1; }
echo "  Python $("$py" -c 'import sys; print(sys.version.split()[0])') ($py)"

# Copia de archivos (si se reinstala, primero se cierran la mascota y el ícono que estén abiertos).
mkdir -p "$destino"
venv_py="$destino/venv/bin/python"
if [ "$(cd "$destino" && pwd)" != "$origen" ]; then
  if [ -f "$destino/instalador.py" ] && [ -x "$venv_py" ]; then
    "$venv_py" "$destino/instalador.py" detener --destino "$destino" >/dev/null 2>&1 || true
  fi
  for a in "${archivos[@]}"; do
    [ -f "$origen/$a" ] && cp -f "$origen/$a" "$destino/"
  done
  rm -rf "$destino/assets"
  cp -R "$origen/assets" "$destino/assets"
  rm -rf "$destino/gnome"
  if [ -n "$linux" ]; then cp -R "$origen/gnome" "$destino/gnome"; fi
  chmod +x "$destino/uninstall.sh" 2>/dev/null || true
  echo "  Files copied to $destino"
fi

# Dependencias en un entorno virtual propio: no se tocan otras instalaciones de Python.
if [ ! -x "$venv_py" ]; then
  if ! "$py" -m venv "$destino/venv"; then
    rm -rf "$destino/venv"
    echo "Python could not create a virtual environment. On Debian and Ubuntu: sudo apt install python3-venv" >&2
    exit 1
  fi
fi
if ! "$venv_py" -c 'import PIL, importlib.util as u; assert u.find_spec("PyQt6.QtMultimedia")' >/dev/null 2>&1; then
  echo "  Installing PyQt6 and Pillow..."
  "$venv_py" -m pip install --disable-pip-version-check -q -r "$destino/requirements.txt"
fi
if [ -n "$linux" ] && [ -n "${DISPLAY:-}" ]; then
  # Qt trae casi todo adentro; estas pocas bibliotecas son del sistema y en algunas distribuciones faltan.
  if ! QT_QPA_PLATFORM=xcb "$venv_py" -c 'from PyQt6.QtWidgets import QApplication; QApplication([])' >/dev/null 2>&1; then
    echo "Qt could not open a window: some system libraries are missing. Install them and run this again:" >&2
    echo "  Debian, Ubuntu, Mint:  sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 libxcb-keysyms1 libxcb-image0 libxcb-render-util0 libxcb-xinerama0 libegl1" >&2
    echo "  Fedora:                sudo dnf install xcb-util-cursor xcb-util-wm xcb-util-keysyms xcb-util-image xcb-util-renderutil libxkbcommon-x11" >&2
    echo "  Arch, Manjaro:         sudo pacman -S xcb-util-cursor xcb-util-wm xcb-util-keysyms xcb-util-image xcb-util-renderutil libxkbcommon-x11" >&2
    exit 1
  fi
fi

# Hooks (merge con backup), comando /wavemascot y el ícono al iniciar sesión.
"$venv_py" "$destino/instalador.py" configurar --tipo fuente --destino "$destino" --claude-dir "$claude_dir" $sin_inicio $sin_extension

if [ -z "$sin_inicio" ]; then
  (cd "$destino" && nohup "$venv_py" "$destino/bandeja.py" >/dev/null 2>&1 &)
fi

echo
echo "Done. The Dynamic Island shows your Claude Code, Codex and Cursor sessions, and tells you when they finish or need you."
if [ -n "$linux" ]; then
  echo "Settings: WaveMascot in your applications menu, the gear on the island, or /wavemascot in Claude Code."
else
  echo "Settings: the mascot icon in the menu bar, the gear on the island, or /wavemascot in Claude Code."
fi
echo "Uninstall: \"$destino/uninstall.sh\""
