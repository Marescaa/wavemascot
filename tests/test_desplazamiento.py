"""El desplazamiento suave de los ajustes cede ante la persona sin comerse lo que pidió."""
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from PyQt6.QtWidgets import QAbstractSlider, QApplication, QWidget
except ImportError:  # sin PyQt6 no hay nada que probar
    QApplication = None


@unittest.skipIf(QApplication is None, "falta PyQt6")
class Desplazamiento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ajustes
        import animacion
        cls.ajustes, cls.animacion = ajustes, animacion
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.animacion._reducir = False
        pagina = QWidget()
        pagina.setMinimumHeight(3000)
        self.area = self.ajustes.ScrollSuave(pagina)
        self.area.resize(400, 400)
        self.area.show()
        self.app.processEvents()

    def tearDown(self):
        self.area.rueda.fijar(self.area.rueda.x)
        self.area.close()
        self.area.deleteLater()
        self.animacion._reducir = None

    def test_una_accion_de_la_barra_en_pleno_movimiento_igual_mueve(self):
        barra = self.area.verticalScrollBar()
        for accion, signo in ((QAbstractSlider.SliderAction.SliderPageStepAdd, 1),
                              (QAbstractSlider.SliderAction.SliderSingleStepSub, -1)):
            barra.setValue(1000)
            self.area.rueda.x = 1000.0
            self.area.rueda.ir_a(1500.0)
            paso = barra.pageStep() if signo > 0 else barra.singleStep()
            barra.triggerAction(accion)
            self.assertFalse(self.area.rueda.moviendose)
            self.assertEqual(barra.value(), 1000 + signo * paso)


if __name__ == "__main__":
    unittest.main()
