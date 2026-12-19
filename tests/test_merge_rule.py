"""The merge rule has one definition: skills/estandar-proyecto/references/entrega.md.

Other skills link to it; a copy of its risk table anywhere else would drift, so it fails here.
Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULE = ROOT / "skills" / "estandar-proyecto" / "references" / "entrega.md"
ROW = re.compile(r"^\|\s*(Bajo|Medio|Alto)\s*\|", re.MULTILINE)
LINK = "estandar-proyecto/references/entrega.md#regla-de-merge"


class MergeRuleTest(unittest.TestCase):
    def test_risk_table_is_defined_once(self) -> None:
        copies = [str(p.relative_to(ROOT)) for p in (ROOT / "skills").rglob("*.md")
                  if p != RULE and ROW.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(copies, [], "la tabla de merge por riesgo sólo vive en entrega.md; enlazala")
        self.assertEqual(sorted(ROW.findall(RULE.read_text(encoding="utf-8"))), ["Alto", "Bajo", "Medio"])

    def test_rule_covers_author_and_release(self) -> None:
        text = RULE.read_text(encoding="utf-8").lower()
        self.assertIn("## regla de merge", text)
        for phrase in ("autor de confianza", "mergea siempre el dueño", "release"):
            self.assertIn(phrase, text)

    def test_skills_link_to_the_rule(self) -> None:
        for skill in ("ritmo-de-trabajo", "tarea-en-worktree"):
            with self.subTest(skill=skill):
                text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(LINK, text)
                self.assertNotIn("SKILL.md#merge-por-riesgo", text)
