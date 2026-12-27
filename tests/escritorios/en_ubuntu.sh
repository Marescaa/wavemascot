#!/bin/bash
# Prepara un Ubuntu recién bajado (un contenedor, como root) y prueba WaveMascot en un escritorio:
#   docker run --rm -v "$PWD:/wavemascot:ro" ubuntu:26.10 /wavemascot/tests/escritorios/en_ubuntu.sh sway
# Con -v "$PWD/capturas:/capturas" deja ahí las capturas y los registros.
set -euo pipefail
escritorio="$1"
aca="$(cd "$(dirname "$0")/../.." && pwd)"

case "$escritorio" in
    sway) paquetes="sway grim wtype" ;;
    labwc) paquetes="labwc grim wtype wlr-randr" ;;
    hyprland) paquetes="hyprland grim wtype seatd" ;;
    kwin) paquetes="kwin-wayland" ;;
    gnome) paquetes="gnome-shell" ;;
    cinnamon) paquetes="cinnamon xvfb xdotool imagemagick" ;;
    xfce) paquetes="xfwm4 xterm xvfb xdotool imagemagick" ;;
    *) echo "no conozco el escritorio $escritorio" >&2; exit 2 ;;
esac

export DEBIAN_FRONTEND=noninteractive
echo "::group::Paquetes"
apt-get update -qq
# (libpulse0 y las de Qt para X11 vienen con cualquier escritorio completo; acá van a mano)
# shellcheck disable=SC2086
apt-get install -y -qq --no-install-recommends $paquetes foot xwayland x11-utils dbus dbus-user-session procps \
    python3-venv ca-certificates fonts-dejavu-core libgl1-mesa-dri libegl1 libpulse0 libxcb-cursor0 libxcb-icccm4 \
    libxcb-keysyms1 libxcb-xkb1 libxkbcommon-x11-0 libglib2.0-bin libcap2-bin systemd > /dev/null
echo "::endgroup::"

# KWin pide un permiso (cap_sys_nice) que un contenedor no da, y sin él ni arranca
if [ "$escritorio" = kwin ]; then setcap -r "$(command -v kwin_wayland)"; fi

useradd -m prueba
for grupo in video render; do getent group "$grupo" > /dev/null && usermod -aG "$grupo" prueba; done
install -d -m 700 -o prueba /run/user/"$(id -u prueba)"
install -d -m 1777 /tmp/.X11-unix
install -d /run/dbus
dbus-daemon --system --fork 2> /dev/null
if [ "$escritorio" = hyprland ]; then  # quien le abre la placa de video, sin ser root
    SEATD_VTBOUND=0 seatd -g video > /tmp/seatd.log 2>&1 &
    sleep 1
    # (la virtual, no la de la máquina, que no dibuja)
    for placa in /sys/class/drm/card?; do
        if [[ "$(readlink -f "$placa")" == */vkms/* ]]; then AQ_DRM_DEVICES="/dev/dri/${placa##*/}"; fi
    done
    export AQ_DRM_DEVICES LIBSEAT_BACKEND=seatd
fi
rm -rf /run/systemd/seats  # sin logind: GNOME lo busca si está esta carpeta
cp -r "$aca" /tmp/codigo && chown -R prueba /tmp/codigo

nombre_xdg="$([ "$escritorio" = gnome ] && echo GNOME || echo "$escritorio")"
estado=0
runuser -u prueba -- env HOME=/home/prueba LANG=C.UTF-8 XDG_RUNTIME_DIR=/run/user/"$(id -u prueba)" \
    XDG_CURRENT_DESKTOP="$nombre_xdg" dbus-run-session bash -euc "
        cd /tmp/codigo
        ./install.sh --no-startup
        python3 tests/escritorios/probar.py $escritorio
    " || estado=$?
if [ "$estado" != 0 ]; then
    cp /run/user/*/hypr/*/hyprland.log /tmp/escritorio-"$escritorio"/ 2> /dev/null || true
    for registro in compositor hyprland bandeja mascota; do
        echo "::group::$registro.log"
        tail -n 80 "/tmp/escritorio-$escritorio/$registro.log" || true
        echo "::endgroup::"
    done
fi
[ -d /capturas ] && cp -r /tmp/escritorio-"$escritorio"/. /capturas/ && chmod -R a+rX /capturas
exit "$estado"
