"""Every SKILL.md frontmatter must be valid YAML, or APM refuses to install the skill.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = re.compile(r"^([A-Za-z_-]+):[ \t]*(.*)$")


def plain_scalar_errors(text: str) -> list[str]:
    """Top-level plain (unquoted, single-line) values that YAML cannot parse."""
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        return ["missing frontmatter"]
    errors = []
    for line in lines[1:]:
        if line == "---":
            return errors
        match = KEY.match(line)
        if not match:
            continue
        key, value = match.groups()
        if not value or value[0] in "\"'|>[{":
            continue
        if ": " in value or value.endswith(":") or " #" in value:
            errors.append(f"{key}: plain value has ': ' or ' #'; quote it")
    return ["unterminated frontmatter"]


class FrontmatterTest(unittest.TestCase):
    def test_detects_colon_in_plain_value(self):
        text = "---\nname: x\ndescription: antes de escribir código: cada épica\n---\n"
        self.assertEqual(
            plain_scalar_errors(text),
            ["description: plain value has ': ' or ' #'; quote it"],
        )

    def test_accepts_quoted_value(self):
        text = "---\nname: x\ndescription: \"código: cada épica\"\n---\n"
        self.assertEqual(plain_scalar_errors(text), [])

    def test_every_skill_frontmatter_is_valid(self):
        for skill in sorted(ROOT.glob("skills/*/SKILL.md")):
            with self.subTest(skill=skill.parent.name):
                self.assertEqual(plain_scalar_errors(skill.read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
