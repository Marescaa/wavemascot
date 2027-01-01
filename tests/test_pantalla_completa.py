"""En Windows, la isla solo se esconde por lo que está a pantalla completa en su monitor (con un Windows de mentira:
corre en cualquier sistema)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ventanas  # noqa: E402

IZQUIERDO, DERECHO = (0, 0, 1920, 1080), (1920, 0, 3840, 1080)
ISLA = 1


class Usuario32:
    """Las ventanas: {hwnd: (clase, caja, maximizada)}. El monitor de cada una es el de su centro."""

    def __init__(self, ventanas_: dict):
        self.v = {ISLA: ("Qt", (800, 0, 1100, 60), False), **ventanas_}

    def GetClassNameW(self, hwnd, texto, _):
        texto.value = self.v[hwnd][0]

    @staticmethod
    def llenar(caja, valores):
        caja.left, caja.top, caja.right, caja.bottom = valores

    def GetWindowRect(self, hwnd, ref):
        self.llenar(ref._obj, self.v[hwnd][1])

    def MonitorFromWindow(self, hwnd, _):
        caja = self.v[hwnd][1]
        return 1 if (caja[0] + caja[2]) / 2 < 1920 else 2

    def GetMonitorInfoW(self, monitor, ref):
        self.llenar(ref._obj.rcMonitor, IZQUIERDO if monitor == 1 else DERECHO)

    def IsZoomed(self, hwnd):
        return self.v[hwnd][2]


class PantallaCompleta(unittest.TestCase):
    def probar(self, abiertas: dict, activa: int, estado: int = 5, capas=(), isla: bool = True) -> bool:
        """estado: lo que dice Windows (5 = se puede avisar, 2 = ocupado, 3 = un juego, 4 = presentación)."""
        def consultar(ref):
            ref._obj.value = estado
            return 0

        windll = mock.Mock()
        windll.shell32.SHQueryUserNotificationState.side_effect = consultar
        with mock.patch.multiple(ventanas, ES_WINDOWS=True, ES_MAC=False, ES_LINUX=False), \
                mock.patch.object(ventanas, "u32", Usuario32(abiertas), create=True), \
                mock.patch.object(ventanas.ctypes, "windll", windll, create=True), \
                mock.patch.object(ventanas, "ventana_activa", lambda: activa), \
                mock.patch.object(ventanas, "ventanas_principales", lambda: [(h, 0) for h in abiertas]), \
                mock.patch.object(ventanas, "_es_capa", lambda h: h in capas):
            return ventanas.pantalla_completa(True, donde_esta=ISLA) if isla else ventanas.pantalla_completa()

    def test_escritorio_remoto_en_otro_monitor(self):
        rdp = {5: ("TscShellContainerClass", DERECHO, False)}
        for estado in (2, 3, 5, 7):
            self.assertFalse(self.probar(rdp, 5, estado), estado)
            self.assertTrue(self.probar(rdp, 5, estado, isla=False), estado)  # los avisos siguen en silencio

    def test_en_el_monitor_de_la_isla_se_esconde(self):
        for estado in (2, 3, 5, 7):
            self.assertTrue(self.probar({5: ("TscShellContainerClass", IZQUIERDO, False)}, 5, estado), estado)

    def test_escritorio_remoto_en_todos_los_monitores(self):
        self.assertTrue(self.probar({5: ("TscShellContainerClass", (0, 0, 3840, 1080), False)}, 5, 2))

    def test_la_de_pantalla_completa_no_es_la_activa(self):
        editor = {6: ("Chrome_WidgetWin_1", (100, 100, 900, 700), False)}
        self.assertFalse(self.probar({5: ("X", DERECHO, False), **editor}, 6, 2))
        self.assertTrue(self.probar({5: ("X", IZQUIERDO, False), **editor}, 6, 2))

    def test_el_escritorio_las_capas_y_las_maximizadas_no_cuentan(self):
        abiertas = {5: ("X", DERECHO, False), 6: ("Progman", (0, 0, 3840, 1080), False),
                    7: ("Capa", IZQUIERDO, False), 8: ("Editor", (-8, -8, 1928, 1088), True)}
        self.assertFalse(self.probar(abiertas, 5, 2, capas=(7,)))

    def test_si_no_se_sabe_cual_es_se_le_cree_a_windows(self):
        self.assertTrue(self.probar({}, 0, 2))
        self.assertTrue(self.probar({5: ("X", DERECHO, False)}, 5, 4))  # modo presentación
        self.assertFalse(self.probar({}, 0, 5))


if __name__ == "__main__":
    unittest.main()
