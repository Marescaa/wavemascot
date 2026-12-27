// Lo que GNOME no le cuenta a ninguna app: qué ventana tiene el foco, si está en pantalla completa, y traer una al
// frente. WaveMascot lo pide por D-Bus (ventanas_linux.py). No da títulos ni contenido de las ventanas.
import Gio from 'gi://Gio';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const RUTA = '/io/github/marescaa/wavemascot';
const INTERFAZ = `<node>
  <interface name="io.github.marescaa.wavemascot">
    <method name="Ventanas"><arg type="s" direction="out"/></method>
    <method name="Enfocar"><arg type="s" direction="in"/><arg type="b" direction="out"/></method>
  </interface>
</node>`;

const ventanas = () => global.display.list_all_windows().filter(v => !v.is_override_redirect() && !v.skip_taskbar);

export default class WaveMascot extends Extension {
    enable() {
        this._dbus = Gio.DBusExportedObject.wrapJSObject(INTERFAZ, this);
        this._dbus.export(Gio.DBus.session, RUTA);
    }

    disable() {
        this._dbus?.unexport();
        this._dbus = null;
    }

    Ventanas() {
        return JSON.stringify(ventanas().map(v => {
            const r = v.get_frame_rect();
            return {
                id: v.get_id(), pid: v.get_pid(), activa: v.has_focus(), completa: v.is_fullscreen(),
                centro: [Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2)],
            };
        }));
    }

    Enfocar(id) {
        const ventana = ventanas().find(v => String(v.get_id()) === id);
        if (!ventana)
            return false;
        Main.activateWindow(ventana);
        return true;
    }
}
