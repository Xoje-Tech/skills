"""Tests for skills/ritmo-de-trabajo/scripts/ritmo.

The clock is fixed with RITMO_AHORA (HH:MM, Europe/Madrid) so each block is reachable.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import unittest

RITMO = pathlib.Path(__file__).resolve().parent.parent / "skills" / "ritmo-de-trabajo" / "scripts" / "ritmo"


def ritmo(ahora: str | None, *args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "RITMO_AHORA"}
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
                    f"Ahora ({ahora} Europe/Madrid): {actual}\nSiguiente: {siguiente}\n",
                )

    def test_outside_working_hours(self) -> None:
        for ahora, siguiente in {"07:10": "daily 09:00–09:15", "19:00": "daily 09:00–09:15 (mañana)"}.items():
            with self.subTest(ahora=ahora):
                result = ritmo(ahora)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout,
                    f"Ahora ({ahora} Europe/Madrid): fuera de horario\nSiguiente: {siguiente}\n",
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


if __name__ == "__main__":
    unittest.main()
