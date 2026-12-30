"""Los límites del plan (limites.py), de archivos de ejemplo: python -m unittest discover tests"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import limites  # noqa: E402

AHORA = datetime(2026, 12, 30, 13, 31, tzinfo=timezone.utc).timestamp()
HORA = 3600


def iso(momento: float) -> str:
    return datetime.fromtimestamp(momento, timezone.utc).isoformat().replace("+00:00", "Z")


def codex(momento: float, rate_limits, info=None) -> str:
    return json.dumps({"timestamp": iso(momento), "type": "event_msg",
                       "payload": {"type": "token_count", "info": info, "rate_limits": rate_limits}})


def ventana(usado, minutos, renueva) -> dict:
    return {"used_percent": usado, "window_minutes": minutos, "resets_at": renueva}


class Limites(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        limites._claude = (), []
        limites._codex.clear()
        for parche in (mock.patch.object(limites.m, "CONFIG_DIR", self.raiz),
                       mock.patch.object(limites.agentes, "carpeta_codex", return_value=self.raiz / "codex")):
            parche.start()
            self.addCleanup(parche.stop)
        limites.archivo_claude().parent.mkdir()

    def claude(self, texto: str) -> None:
        limites.archivo_claude().write_text(texto, encoding="utf-8")

    def rollout(self, nombre: str, momento: float, *lineas: str) -> Path:
        ruta = self.raiz / "codex" / "sessions" / f"{datetime.fromtimestamp(momento):%Y/%m/%d}" / f"rollout-{nombre}.jsonl"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        os.utime(ruta, (momento, momento))
        return ruta

    @staticmethod
    def corto(datos: list[dict]) -> list[tuple]:
        return [(x["agente"], x["tipo"], x["usado"], x["renueva"]) for x in datos]

    def test_claude(self):
        self.assertEqual(limites.leer(AHORA), [])
        self.claude(json.dumps({"hora": AHORA * 1000, "limites": [
            {"kind": "five_hour", "percentUsed": 55.5, "resetsAt": iso(AHORA + HORA)},
            {"kind": "seven_day", "percentUsed": 24, "resetsAt": "2027-01-04T14:00:00.000Z"},
            {"kind": "spend_limit", "percentUsed": 130}]}))
        semana = datetime(2027, 1, 4, 14, tzinfo=timezone.utc).timestamp()
        self.assertEqual(self.corto(limites.leer(AHORA + 60)),
                         [("claude", "sesion", 55.5, AHORA + HORA), ("claude", "semana", 24.0, semana)])
        # La sesión se renovó y todavía no hubo otra respuesta: de cero. La semana sigue.
        self.assertEqual(self.corto(limites.leer(AHORA + 2 * HORA)),
                         [("claude", "sesion", 0.0, None), ("claude", "semana", 24.0, semana)])
        self.assertEqual(limites.leer(AHORA + limites.SEMANA), [])

    def test_a_medio_escribir_vale_lo_de_antes(self):
        self.claude(json.dumps({"hora": AHORA * 1000, "limites": [{"kind": "five_hour", "percentUsed": 5}]}))
        antes = limites.leer(AHORA)
        self.assertEqual(len(antes), 1)
        for roto in ("", '{"hora": 17986', "null", "[]", '{"hora": null, "limites": [{"kind": "five_hour"}]}',
                     '{"hora": 1, "limites": [3]}'):
            self.claude(roto)
            self.assertEqual(limites.leer(AHORA), antes, roto)
        limites.archivo_claude().unlink()
        self.assertEqual(limites.leer(AHORA), [])

    def test_codex(self):
        self.assertEqual(limites.leer(AHORA), [])
        self.rollout("a", AHORA - HORA,
                     codex(AHORA - 2 * HORA, {"primary": ventana(1, 300, AHORA + 9), "secondary": None}),
                     codex(AHORA - HORA, {"limit_id": "codex", "primary": ventana(42.0, 300, AHORA + HORA),
                                          "secondary": ventana(101.0, 10080, AHORA + 90 * HORA)}),
                     codex(AHORA - HORA, {"limit_id": "codex_otro", "primary": ventana(77, 300, AHORA + HORA)}),
                     codex(AHORA - HORA, None, {"total_token_usage": {}}))
        self.assertEqual(self.corto(limites.leer(AHORA)),
                         [("codex", "sesion", 42.0, AHORA + HORA), ("codex", "semana", 100.0, AHORA + 90 * HORA)])
        self.assertEqual(limites.leer(AHORA)[0]["hora"], AHORA - HORA)
        # Uno más nuevo, todavía sin límites, no los tapa; cuando los trae, vale ese. Y la semana puede venir primero.
        b = self.rollout("b", AHORA - 60, "{}")
        self.assertEqual(limites.leer(AHORA)[0]["usado"], 42.0)
        self.rollout("b", AHORA - 30, codex(AHORA - 30, {"primary": ventana(7, 10080, AHORA + HORA)}))
        self.assertTrue(b.exists())
        self.assertEqual(self.corto(limites.leer(AHORA)), [("codex", "semana", 7.0, AHORA + HORA)])

    def test_codex_con_una_salida_enorme_al_final(self):
        self.rollout("a", AHORA, codex(AHORA, {"primary": ventana(9, 300, AHORA + HORA)}),
                     json.dumps({"type": "response_item", "payload": {"output": "x" * 600_000}}))
        self.assertEqual(limites.leer(AHORA)[0]["usado"], 9.0)

    def test_sin_cambios_no_se_vuelve_a_leer(self):
        self.claude(json.dumps({"hora": AHORA * 1000, "limites": [{"kind": "five_hour", "percentUsed": 5}]}))
        self.rollout("a", AHORA, codex(AHORA, {"primary": ventana(9, 300, AHORA + HORA)}))
        antes = limites.leer(AHORA)
        with mock.patch.object(limites, "interpretar_claude") as claude, \
                mock.patch.object(limites, "_cola_codex") as cola:
            self.assertEqual(limites.leer(AHORA), antes)
            claude.assert_not_called()
            cola.assert_not_called()

    def test_textos(self):
        self.assertEqual(limites.falta(AHORA + 4 * 3600 + 39 * 60, AHORA), "4 h 39")
        self.assertEqual(limites.falta(AHORA + 94 * 3600, AHORA), "3 d 22 h")
        self.assertEqual(limites.falta(AHORA + 720, AHORA), "12 min")
        hoy = datetime(2026, 12, 30, 9).timestamp()
        self.assertEqual(limites.hora(datetime(2026, 12, 30, 20, 10).timestamp(), hoy), "20:10")
        self.assertEqual(limites.hora(datetime(2027, 1, 3, 14).timestamp(), hoy), "03/01 14:00")


if __name__ == "__main__":
    unittest.main()
