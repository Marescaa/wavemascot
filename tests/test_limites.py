"""Los límites del plan (limites.py), sin llamar a Claude Code: python -m unittest discover tests"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import limites  # noqa: E402

def limite(kind: str, percent, resets_at, modelo: str = "") -> dict:
    return {"kind": kind, "percent": percent, "resets_at": resets_at,
            "scope": {"model": {"display_name": modelo}, "surface": None} if modelo else None}


def salida(*limites_) -> str:
    informe = {"session": {}, "rate_limits": {"limits": list(limites_)}}
    return "\n".join(json.dumps(x) for x in ({"type": "system"}, {"type": "assistant", "usage_report": informe},
                                             {"type": "result", "result": "Current session: 2% used"}))


SALIDA = salida(limite("session", 2, "2026-12-30T18:10:00+00:00"), limite("weekly_all", 13, "2027-01-03T12:00:00Z"),
                limite("weekly_scoped", 0, "2027-01-03T12:00:00+00:00", "Fable"), limite("otro", 50, None))
AHORA = datetime(2026, 12, 30, 13, 31, tzinfo=timezone.utc).timestamp()


class Limites(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        parche = mock.patch.object(limites, "archivo", return_value=Path(carpeta.name) / "cache" / "limites.json")
        parche.start()
        self.addCleanup(parche.stop)
        self.config = {"uso": {"limites": True}}
        config = mock.patch.object(limites.m, "cargar_config", side_effect=lambda: self.config)
        config.start()
        self.addCleanup(config.stop)

    def test_interpretar(self):
        semana = datetime(2027, 1, 3, 12, tzinfo=timezone.utc).timestamp()
        self.assertEqual(limites.interpretar(SALIDA), [
            {"tipo": "sesion", "nombre": "", "usado": 2, "renueva": AHORA + 4 * 3600 + 39 * 60},
            {"tipo": "semana", "nombre": "", "usado": 13, "renueva": semana},
            {"tipo": "modelo", "nombre": "Fable", "usado": 0, "renueva": semana}])
        self.assertIsNone(limites.interpretar(salida(limite("session", 0, None)))[0]["renueva"])
        for sin_limites in ("", salida(), json.dumps({"type": "result", "result": "API key"}),
                            json.dumps({"usage_report": {"rate_limits": None}})):
            self.assertEqual(limites.interpretar(sin_limites), [])

    def test_leer_descarta_lo_viejo_y_lo_renovado(self):
        ruta = limites.archivo()
        self.assertEqual(limites.leer(AHORA), [])
        ruta.parent.mkdir()
        ruta.write_text(json.dumps({"hora": AHORA, "limites": limites.interpretar(SALIDA)}), encoding="utf-8")
        self.assertEqual(len(limites.leer(AHORA + 60)), 3)
        self.assertEqual(limites.leer(AHORA + limites.VIEJO), [])
        ruta.write_text(json.dumps({"hora": AHORA + 17000, "limites": limites.interpretar(SALIDA)}),
                        encoding="utf-8")
        self.assertEqual([x["tipo"] for x in limites.leer(AHORA + 17000)], ["semana", "modelo"])
        ruta.write_text("[]", encoding="utf-8")
        self.assertEqual(limites.leer(AHORA), [])

    def test_si_falla_queda_lo_ultimo_y_no_insiste(self):
        with mock.patch.object(limites.threading, "Thread") as hilo, mock.patch.object(limites.m, "log"):
            hilo.side_effect = lambda target, daemon: mock.Mock(start=target)
            with mock.patch.object(limites, "preguntar", return_value=[{"tipo": "sesion", "nombre": "", "usado": 5.0,
                                                                        "renueva": None}]):
                self.assertTrue(limites.pedir())
            with mock.patch.object(limites, "preguntar", side_effect=OSError) as preguntar:
                self.assertFalse(limites.pedir())  # recién se preguntó
                self.assertTrue(limites.pedir(0))
                preguntar.assert_called_once()
        self.assertEqual(limites.leer()[0]["usado"], 5)

    def test_si_contesta_sin_los_limites_pregunta_otra_vez(self):
        vacia = json.dumps({"type": "assistant", "usage_report": {"rate_limits": {"limits": None}}})
        with mock.patch.object(limites.time, "sleep"), mock.patch.object(limites, "_correr") as correr:
            correr.side_effect = [vacia, SALIDA]
            self.assertEqual(len(limites.preguntar()), 3)
            correr.side_effect = [vacia, vacia]
            self.assertEqual(limites.preguntar(), [])
            correr.reset_mock(side_effect=True)
            correr.return_value = json.dumps({"type": "result", "result": "API key"})
            self.assertEqual(limites.preguntar(), [])
            correr.assert_called_once()

    def test_reintenta_antes_si_dejo_de_contestar(self):
        ruta, ahora = limites.archivo(), limites.time.time()
        ruta.parent.mkdir()
        for datos, pregunta in (({"intento": ahora - 90, "hora": ahora - 88}, False),   # contestó
                                ({"intento": ahora - 90, "hora": ahora - 400}, True),   # la última vez no
                                ({"intento": ahora - 90}, False)):                      # nunca
            ruta.write_text(json.dumps(datos), encoding="utf-8")
            with mock.patch.object(limites.threading, "Thread"):
                self.assertEqual(limites.pedir(), pregunta, datos)
            if pregunta:
                limites._preguntando.release()

    def test_apagados_no_se_pregunta_ni_se_muestra(self):
        ruta = limites.archivo()
        ruta.parent.mkdir()
        ruta.write_text(json.dumps({"hora": AHORA, "limites": limites.interpretar(SALIDA)}), encoding="utf-8")
        self.config["uso"]["limites"] = False
        with mock.patch.object(limites.threading, "Thread") as hilo:
            self.assertFalse(limites.pedir(0))
            hilo.assert_not_called()
        self.assertEqual(limites.leer(AHORA), [])

    def test_textos(self):
        self.assertEqual(limites.falta(AHORA + 4 * 3600 + 39 * 60, AHORA), "4 h 39")
        self.assertEqual(limites.falta(AHORA + 94 * 3600, AHORA), "3 d 22 h")
        self.assertEqual(limites.falta(AHORA + 720, AHORA), "12 min")
        hoy = datetime(2026, 12, 30, 9).timestamp()
        self.assertEqual(limites.hora(datetime(2026, 12, 30, 20, 10).timestamp(), hoy), "20:10")
        self.assertEqual(limites.hora(datetime(2027, 1, 3, 14).timestamp(), hoy), "03/01 14:00")


if __name__ == "__main__":
    unittest.main()
