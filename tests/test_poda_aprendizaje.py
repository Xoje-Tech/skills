"""Poda y aprendizaje: the ritual lives once in ritmo-de-trabajo; other skills link to it.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import pathlib
import unittest

SKILLS = pathlib.Path(__file__).resolve().parent.parent / "skills"
RITMO = SKILLS / "ritmo-de-trabajo" / "SKILL.md"
ANCHOR = "#poda-y-aprendizaje"


def flat(path: pathlib.Path) -> str:
    return " ".join(path.read_text().split())


class PodaYAprendizajeTest(unittest.TestCase):
    def test_ritual_is_defined_in_ritmo_de_trabajo(self) -> None:
        ritmo = flat(RITMO)
        self.assertIn("## Poda y aprendizaje", RITMO.read_text())
        for phrase in ["cambio de modelo", "`AGENTS.md`", "`REVIEW.md`",
                       "2 o más PRs", "test, lint o línea de `REVIEW.md`",
                       "enlace a los PRs", "`deuda-tecnica`"]:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, ritmo)

    def test_other_skills_link_without_repeating(self) -> None:
        linked = {
            "retrospectiva-epica/SKILL.md": "../ritmo-de-trabajo/SKILL.md" + ANCHOR,
            "trabajo-lean/SKILL.md": "../ritmo-de-trabajo/SKILL.md" + ANCHOR,
            "estandar-proyecto/SKILL.md": "../ritmo-de-trabajo/SKILL.md" + ANCHOR,
        }
        for rel, link in linked.items():
            with self.subTest(skill=rel):
                text = flat(SKILLS / rel)
                self.assertIn(f"({link})", text)
                self.assertNotIn("2 o más PRs", text)
                self.assertNotIn("cambio de modelo", text)

    def test_lean_names_excess_documentation_as_inventory(self) -> None:
        self.assertIn("documentación de más", flat(SKILLS / "trabajo-lean" / "SKILL.md"))


if __name__ == "__main__":
    unittest.main()
