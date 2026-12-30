#!/bin/bash
# Construye dist/WaveMascot-Linux-<chip>.tar.gz con PyInstaller (Linux).
#
#   ./build-linux.sh
#   PYTHON=python3.14 ./build-linux.sh
#
# Igual que build-mac.sh: entorno virtual propio en build/venv-linux con las versiones fijas de
# requirements-build.txt, un solo ejecutable que hace de hook, isla, ajustes e instalador, y las licencias.
# El resultado anda en distribuciones con la misma glibc que esta o más nueva: el release se arma en Ubuntu 22.04 (24.04 en ARM).
set -euo pipefail

raiz="$(cd "$(dirname "$0")" && pwd)"
build="$raiz/build"
dist="$raiz/dist"
version="$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$raiz/mascota.py")"
[ -n "$version" ] || { echo "No encontré __version__ en mascota.py" >&2; exit 1; }
case "$(uname -m)" in
  aarch64|arm64) chip="arm64" ;;
  x86_64) chip="x86_64" ;;
  *) echo "Chip desconocido: $(uname -m)" >&2; exit 1 ;;
esac

echo "Construyendo WaveMascot $version para Linux ($chip)"
venv="$build/venv-linux"
py="$venv/bin/python"
[ -x "$py" ] || "${PYTHON:-python3}" -m venv "$venv"
"$py" -m pip install --disable-pip-version-check -q -r "$raiz/requirements-build.txt"

rm -rf "$build/dist-linux" "$build/work-linux" "$dist"
mkdir -p "$dist"

"$py" -m PyInstaller --noconfirm --clean \
  --name WaveMascot --distpath "$build/dist-linux" --workpath "$build/work-linux" --specpath "$build" \
  --add-data "$raiz/assets:assets" --add-data "$raiz/gnome:gnome" \
  --hidden-import ajustes --hidden-import ventanas_linux --hidden-import ventana_ajustada --hidden-import PyQt6.QtDBus --hidden-import wrapped --hidden-import bandeja --hidden-import instalador --hidden-import idiomas --hidden-import actualizacion --hidden-import marco --hidden-import animacion --hidden-import seguimiento --hidden-import agentes --hidden-import otras_sesiones --hidden-import barra --hidden-import estadisticas --hidden-import limites --hidden-import paneles --hidden-import ojos --hidden-import pedidos --hidden-import aviso_isla --hidden-import repos --hidden-import proyectos \
  --exclude-module tkinter \
  "$raiz/principal.py"
app="$build/dist-linux/WaveMascot"

# Lo que PyInstaller suma por las dudas y la app nunca usa (lo mismo que saca build.ps1, y GTK). libstdc++ y las de
# dibujo del sistema no van: las de la placa de video piden las suyas, casi siempre más nuevas.
find "$app/_internal" \( -name 'libQt6Pdf.so*' -o -name 'libqpdf.so' -o -path '*/PyQt6/Qt6/plugins/tls' \
  -o -path '*/PyQt6/Qt6/plugins/networkinformation' -o -name '_avif*' -o -name '_imagingft*' \
  -o -name 'libstdc++.so*' -o -name 'libgcc_s.so*' -o -name 'libGL*.so*' -o -name 'libEGL*.so*' \
  -o -name 'libdrm.so*' -o -name 'libgbm.so*' -o -name 'libqgtk3.so' -o -name 'libgtk-3.so*' -o -name 'libgdk*.so*' \
  -o -name 'libatk*.so*' -o -name 'libatspi.so*' -o -name 'libcairo*.so*' -o -name 'libpango*.so*' \) -prune -exec rm -rf {} +
find "$app" -type l ! -exec test -e {} \; -delete  # los accesos que apuntaban a lo borrado

# Licencias: la del proyecto, las atribuciones y los textos de las bibliotecas incluidas (PyQt6 es GPL v3).
cp "$raiz/LICENSE" "$raiz/THIRD_PARTY.md" "$app/"
sitio="$("$py" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
for info in "$sitio"/*.dist-info; do
  nombre="$(basename "$info" | tr '[:upper:]' '[:lower:]' | sed -E 's/-[^-]+\.dist-info$//')"
  case "$nombre" in pyqt6|pyqt6_qt6|pyqt6_sip|pillow|pyinstaller) ;; *) continue ;; esac
  find "$info" -type f \( -iname 'LICEN[CS]E*' -o -iname 'COPYING*' \) | while read -r archivo; do
    mkdir -p "$app/licencias/$nombre"
    cp "$archivo" "$app/licencias/$nombre/"
  done
done
base_python="$("$py" -c 'import sys; print(sys.base_prefix)')"
for licencia in "$base_python/LICENSE.txt" "$base_python"/lib/python3*/LICENSE.txt; do
  if [ -f "$licencia" ]; then
    mkdir -p "$app/licencias/python"
    cp "$licencia" "$app/licencias/python/LICENSE.txt"
    break
  fi
done
printf '%s\n' "WaveMascot $version" "" "Install:    ./WaveMascot instalar" \
  "Uninstall:  right-click WaveMascot in your applications menu, or" \
  "            ~/.local/share/WaveMascot/WaveMascot desinstalar" "" \
  "https://github.com/Marescaa/wavemascot" > "$app/README.txt"

archivo="$dist/WaveMascot-Linux-$chip.tar.gz"  # sin versión: el link "releases/latest/download" no cambia
tar -C "$build/dist-linux" --owner=0 --group=0 -czf "$archivo" WaveMascot
echo
echo "Listo: $archivo ($(du -h "$archivo" | cut -f1))"
echo "SHA256: $(sha256sum "$archivo" | cut -d' ' -f1)"
