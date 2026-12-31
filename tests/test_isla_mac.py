"""La isla abierta de verdad en una Mac. Las demás pruebas corren sin pantalla (offscreen) y ahí las llamadas a macOS no
se hacen: un error en una de ellas cierra la app de golpe, y en las Mac con Intel van por otro camino (ventanas._enviar)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# En otro proceso: el de las pruebas ya arrancó Qt sin pantalla y, si se cae, no se lleva puestas a las demás.
CODIGO = """
import ctypes, sys, tempfile, time
from pathlib import Path
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QApplication
import barra, seguimiento, ventanas

app = QApplication(sys.argv[:1])
assert QGuiApplication.platformName() == "cocoa", QGuiApplication.platformName()
b = barra.Barra(seguimiento.Monitor(None, Path(tempfile.mkdtemp())), leer=False, desenfocar=False)
b.aparecer()
fin = time.time() + 1
while time.time() < fin:
    app.processEvents()
    time.sleep(0.02)
b.aparecer()
b.move(100, 200)
app.processEvents()
techo = ventanas.techo_real(b)
assert techo is not None and abs(techo - b.y()) <= 1, f"la ventana está en {b.y()} y macOS dice {techo}"
nativa = ventanas._enviar(ctypes.c_void_p(int(b.winId())), "window")
for pasar in (True, False, True):
    ventanas.dejar_pasar_mouse(b, pasar)
    assert ventanas._enviar(nativa, "ignoresMouseEvents", tipo=ctypes.c_bool) is pasar, pasar
print("isla abierta", flush=True)
"""


@unittest.skipUnless(sys.platform == "darwin", "solo macOS")
class IslaEnMac(unittest.TestCase):
    def test_se_abre_y_macos_dice_donde_esta(self):
        with tempfile.TemporaryDirectory() as casa:
            entorno = {**os.environ, "QT_QPA_PLATFORM": "cocoa", "HOME": casa, "PYTHONPATH": str(RAIZ)}
            r = subprocess.run([sys.executable, "-c", CODIGO], cwd=RAIZ, env=entorno, capture_output=True, text=True,
                               timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("isla abierta", r.stdout)


if __name__ == "__main__":
    unittest.main()
