"""Tests for skills/ritmo-de-trabajo/scripts/ritmo.

The clock is fixed with RITMO_AHORA (HH:MM, Europe/Madrid) so each block is reachable.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import os
import pathlib
import json
import subprocess
import tempfile
import time
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

RITMO = pathlib.Path(__file__).resolve().parent.parent / "skills" / "ritmo-de-trabajo" / "scripts" / "ritmo"


SIN_DATO = "Cupo IA: sin dato reciente\n"


def ritmo(ahora: str | None, *args: str, cupo: str = "/nonexistent/cupo-ia.json") -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "RITMO_AHORA"}
    env["CUPO_IA_FILE"] = cupo
    if ahora is not None:
        env.update(RITMO_AHORA=ahora, RITMO_TEST="1")
    return subprocess.run([str(RITMO), *args], env=env, capture_output=True, text=True, timeout=10)


class RitmoTest(unittest.TestCase):
    def test_prints_current_and_next_block(self) -> None:
        cases = {
            "09:00": ("daily 09:00–09:15", "ventana de merge 09:15–09:45"),
            "09:30": ("ventana de merge 09:15–09:45", "desarrollo 09:45–15:30"),
            "12:00": ("desarrollo 09:45–15:30", "ventana de merge 15:30–16:00"),
            "15:45": ("ventana de merge 15:30–16:00", "definir 16:00–19:00"),
            "18:59": ("definir 16:00–19:00", "daily 09:00–09:15 (mañana)"),
        }
        for ahora, (actual, siguiente) in cases.items():
            with self.subTest(ahora=ahora):
                result = ritmo(ahora)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout,
                    f"Ahora ({ahora} Europe/Madrid): {actual}\nSiguiente: {siguiente}\n{SIN_DATO}",
                )

    def test_outside_working_hours(self) -> None:
        for ahora, siguiente in {"07:10": "daily 09:00–09:15", "19:00": "daily 09:00–09:15 (mañana)"}.items():
            with self.subTest(ahora=ahora):
                result = ritmo(ahora)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout,
                    f"Ahora ({ahora} Europe/Madrid): fuera de horario\nSiguiente: {siguiente}\n{SIN_DATO}",
                )

    def test_bloque_prints_only_the_key(self) -> None:
        self.assertEqual(ritmo("10:00", "--bloque").stdout, "desarrollo\n")
        self.assertEqual(ritmo("20:00", "--bloque").stdout, "fuera\n")

    def test_real_clock_and_bad_input(self) -> None:
        result = ritmo(None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("Ahora ("), result.stdout)
        result = ritmo("25:99")
        self.assertEqual(result.returncode, 2)
        self.assertIn("RITMO_AHORA", result.stderr)


    def test_ritmo_ahora_is_ignored_outside_tests(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "RITMO_TEST"}
        env["RITMO_AHORA"] = "25:99"  # would be exit 2 if it were read
        result = subprocess.run([str(RITMO)], env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("25:99", result.stdout)


class CupoTest(unittest.TestCase):
    """Usage of the Claude 5-hour window, read from the file the cupo-ia extension writes."""

    def cupo_file(self, **data: object) -> str:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = pathlib.Path(tmp.name) / "cupo-ia.json"
        path.write_text(json.dumps(data))
        return str(path)

    def test_shows_percent_and_reset_time(self) -> None:
        now = time.time()
        reset = now + 3600
        path = self.cupo_file(usado=0.623, renueva=reset, actualizado=now - 60)
        hora = datetime.fromtimestamp(reset, ZoneInfo("Europe/Madrid")).strftime("%H:%M")
        result = ritmo("12:00", cupo=path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            result.stdout.endswith(f"Cupo IA: 62% de la ventana de 5 h (se renueva {hora})\n"), result.stdout
        )
        self.assertEqual(ritmo("12:00", "--cupo", cupo=path).stdout, "62\n")

    def test_missing_stale_or_broken_file_is_unknown(self) -> None:
        now = time.time()
        cases = {
            "missing": "/nonexistent/cupo-ia.json",
            "stale": self.cupo_file(usado=0.5, renueva=now + 3600, actualizado=now - 11 * 60),
            "broken": self.cupo_file(usado="mucho"),
        }
        for name, path in cases.items():
            with self.subTest(name):
                result = ritmo("12:00", cupo=path)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.endswith(SIN_DATO), result.stdout)
                self.assertEqual(ritmo("12:00", "--cupo", cupo=path).stdout, "desconocido\n")

    def test_window_already_renewed_counts_as_zero(self) -> None:
        now = time.time()
        path = self.cupo_file(usado=0.95, renueva=now - 60, actualizado=now - 2 * 3600)
        self.assertTrue(ritmo("12:00", cupo=path).stdout.endswith("Cupo IA: 0% (la ventana de 5 h se renovó)\n"))
        self.assertEqual(ritmo("12:00", "--cupo", cupo=path).stdout, "0\n")

    def test_bloque_and_cupo_are_exclusive(self) -> None:
        self.assertEqual(ritmo("12:00", "--bloque", "--cupo").returncode, 2)


if __name__ == "__main__":
    unittest.main()
