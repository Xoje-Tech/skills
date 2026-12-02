#!/usr/bin/env python3
"""Fail when a skill links to a path that does not exist inside this repo.

A skill belongs to this repository only if it is self-contained: every relative
link has to resolve inside the repo. Skills that point at a project's own files
(`../../../asignaturas/...`) live with that project instead.

Usage: python3 scripts/check_links.py [--root <dir>]
Exit codes: 0 all links resolve, 1 broken links found.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
from urllib.parse import unquote

LINK = re.compile(r"\]\(([^)\s]+?)(?:#[^)]*)?\)")


def relative_links(markdown: pathlib.Path) -> list[str]:
    found = LINK.findall(markdown.read_text(encoding="utf-8"))
    return [
        unquote(target)
        for target in found
        if not target.startswith(("http://", "https://", "mailto:", "#"))
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args()

    root = pathlib.Path(args.root).resolve()
    broken: list[str] = []
    checked = 0
    for markdown in sorted(root.glob("skills/**/*.md")):
        for target in relative_links(markdown):
            checked += 1
            if not (markdown.parent / target).resolve().exists():
                broken.append(f"{markdown.relative_to(root)} -> {target}")

    for entry in broken:
        print(f"BROKEN {entry}")
    print(f"{checked} enlaces relativos comprobados, {len(broken)} rotos.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
