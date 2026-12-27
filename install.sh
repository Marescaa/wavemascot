#!/bin/bash
# Installs WaveMascot from source on macOS and Linux (the same thing install.ps1 does on Windows).
#
# Copies the files to the install folder, creates a Python virtual environment there with PyQt6 and
# Pillow (your Python stays untouched), adds the hooks to ~/.claude/settings.json without touching the
# ones you already have (a backup is saved first), and creates the /wavemascot command and the menu bar
# (or tray) icon. To undo it: uninstall.sh.
#
#   ./install.sh
#   ./install.sh --python /opt/homebrew/bin/python3.13 --no-startup
#
# Options: --destination DIR, --claude-dir DIR, --python PATH, --no-startup (no icon at login),
#          --no-extension (GNOME: without the extension that reads the focus and full screen).
set -euo pipefail

origen="$(cd "$(dirname "$0")" && pwd)"
sistema="$(uname -s)"
if [ "$sistema" = Darwin ]; then
  destino="$HOME/Library/Application Support/WaveMascot"
else
  destino="${XDG_DATA_HOME:-$HOME/.local/share}/wavemascot"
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
archivos=(mascota.py ajustes.py bandeja.py sprites.py ventanas.py ventanas_linux.py ventana_ajustada.py instalador.py idiomas.py celular.py actualizacion.py marco.py animacion.py seguimiento.py barra.py aviso_isla.py estadisticas.py paneles.py ojos.py pedidos.py repos.py proyectos.py uninstall.sh
          requirements.txt LICENSE)

buscar_python() {
  if [ -n "$python" ]; then echo "$python"; return; fi
  for c in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
      command -v "$c"; return
    fi
  done
  echo "Python 3.10 or newer was not found. Install it from https://www.python.org (or 'brew install python', or your distribution's packages)" \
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
  [ "$sistema" = Linux ] && cp -R "$origen/gnome" "$destino/gnome"
  chmod +x "$destino/uninstall.sh" 2>/dev/null || true
  echo "  Files copied to $destino"
fi

# Dependencias en un entorno virtual propio: no se tocan otras instalaciones de Python.
if [ ! -x "$venv_py" ]; then
  "$py" -m venv "$destino/venv" || {
    rm -rf "$destino/venv"
    echo "Python could not create a virtual environment. On Debian and Ubuntu: sudo apt install python3-venv" >&2
    exit 1
  }
fi
if ! "$venv_py" -c 'import PyQt6.QtMultimedia, PIL' >/dev/null 2>&1; then
  echo "  Installing PyQt6 and Pillow..."
  "$venv_py" -m pip install --disable-pip-version-check -q -r "$destino/requirements.txt"
fi

# Linux: la isla y la mascota van por X11 (XWayland), y Qt necesita unas bibliotecas del sistema para eso.
if [ "$sistema" = Linux ]; then
  plugin="$("$venv_py" -c 'import PyQt6, pathlib; print(pathlib.Path(PyQt6.__file__).parent / "Qt6/plugins/platforms/libqxcb.so")')"
  faltan="$(ldd "$plugin" 2>/dev/null | awk '/not found/ {print $1}' | sort -u | tr '\n' ' ')"
  if [ -n "$faltan" ]; then
    echo
    echo "  Missing system libraries: $faltan"
    echo "  Without them the island and the mascot can't choose their place on the screen. Install them with:"
    echo "    Debian / Ubuntu:  sudo apt install libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 \\"
    echo "                        libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxkbcommon-x11-0"
    echo "    Fedora:           sudo dnf install xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms \\"
    echo "                        xcb-util-renderutil libxkbcommon-x11"
    echo "    Arch:             sudo pacman -S xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms \\"
    echo "                        xcb-util-renderutil libxkbcommon-x11"
    echo
  fi
  if [ -z "${DISPLAY:-}" ] && [ -n "${WAYLAND_DISPLAY:-}" ]; then
    echo "  XWayland is not running: install it (package xwayland or xorg-xwayland) and turn it on in your compositor."
  fi
fi

# Hooks (merge con backup), comando /wavemascot y el ícono al iniciar sesión.
"$venv_py" "$destino/instalador.py" configurar --tipo fuente --destino "$destino" --claude-dir "$claude_dir" $sin_inicio $sin_extension

if [ -z "$sin_inicio" ]; then
  (cd "$destino" && nohup "$venv_py" "$destino/bandeja.py" >/dev/null 2>&1 &)
fi

echo
echo "Done. Wave will show up the next time Claude Code finishes or needs something."
echo "Settings: the mascot icon in the $([ "$sistema" = Darwin ] && echo "menu bar" || echo "tray, the applications menu") or /wavemascot in Claude Code (the flag at the top changes the language)."
echo "Uninstall: \"$destino/uninstall.sh\""
