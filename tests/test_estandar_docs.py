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


if __name__ == "__main__":
    unittest.main()
