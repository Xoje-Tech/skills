"""estandar-proyecto: AGENTS.md is a map of pointers; docs follow references/documentacion.md.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import pathlib
import unittest

STD = pathlib.Path(__file__).resolve().parent.parent / "skills" / "estandar-proyecto"


def flat(path: pathlib.Path) -> str:
    return " ".join(path.read_text().split())


class DocumentationAsSystemTest(unittest.TestCase):
    def test_agents_md_is_a_map_not_a_folder_tree(self) -> None:
        estructura = flat(STD / "references" / "estructura.md")
        self.assertNotIn("árbol de carpetas", estructura)
        self.assertNotIn("no está acá, no existe", estructura)
        self.assertIn("mapa de punteros", estructura)
        self.assertIn("`docs/adr/log.md`", estructura)
        self.assertIn("documentacion.md", estructura)

    def test_documentation_reference_is_linked_and_complete(self) -> None:
        self.assertIn("(references/documentacion.md)", flat(STD / "SKILL.md"))
        doc = flat(STD / "references" / "documentacion.md")
        for tipo in ["`tutorial`", "`how-to`", "`referencia`", "`explicacion`", "`adr`",
                     "`spec`", "`plan`", "`runbook`", "`review`"]:
            self.assertIn(tipo, doc)
        for phrase in ["`estado`", "`borrador | vigente | reemplazado`", "`not_for`",
                       "`docs/README.md`", "## Plantilla de test", "condiciones de pausa",
                       "destructivo", "no se versiona"]:
            self.assertIn(phrase, doc)
        self.assertNotIn("last_verified:", doc)

    def test_user_verification_reference_is_linked_and_complete(self) -> None:
        self.assertIn("(references/verificacion-usuario.md)", flat(STD / "SKILL.md"))
        worktree = STD.parent / "tarea-en-worktree" / "SKILL.md"
        self.assertIn("(../estandar-proyecto/references/verificacion-usuario.md)", flat(worktree))
        doc = flat(STD / "references" / "verificacion-usuario.md")
        for phrase in ["clon limpio", "datos de prueba", "camino", "evidencia",
                       "`docs/verificacion.md`", "tipo: how-to"]:
            self.assertIn(phrase, doc)
        self.assertNotIn(".claude/", doc)


class ReviewAndPullRequestTemplateTest(unittest.TestCase):
    def test_review_md_template_is_linked_and_complete(self) -> None:
        self.assertIn("(references/review.md)", flat(STD / "SKILL.md"))
        review = flat(STD / "references" / "review.md")
        for phrase in ["tipo: review", "estado: vigente", "rama base", "archivo:línea",
                       "5 nits", "Por qué:", "`CODING_STANDARDS.md`"]:
            self.assertIn(phrase, review)

    def test_pull_request_template_has_risk_and_how_to_revert(self) -> None:
        entrega = (STD / "references" / "entrega.md").read_text()
        self.assertIn("`.github/pull_request_template.md`", entrega)
        self.assertIn("## Risk", entrega)
        self.assertIn("## How to revert", entrega)

    def test_no_own_skill_points_to_coding_standards(self) -> None:
        # retro is third-party (apm.lock.yaml) and copied unchanged; review.md names the
        # old file only to say REVIEW.md replaces it.
        allowed = {STD.parent / "retro", STD / "references" / "review.md"}
        for path in STD.parent.rglob("*.md"):
            if path in allowed or any(p in allowed for p in path.parents):
                continue
            with self.subTest(doc=str(path)):
                self.assertNotIn("CODING_STANDARDS", path.read_text())


if __name__ == "__main__":
    unittest.main()
