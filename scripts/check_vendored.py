#!/usr/bin/env python3
"""Fail when a third-party skill copied into skills/ differs from its pinned upstream.

Third-party skills are resolved by APM (`apm.yml`, `apm.lock.yaml`) and copied
unchanged into `skills/<name>/` so this repository can distribute them. The
lockfile records the sha256 of every file APM deployed under `.agents/skills/`;
this check compares `skills/<name>/` against those hashes, file by file, and
reports modified, missing and extra files, and any symlink (a vendored skill
may only hold regular files and directories).

Usage: python3 scripts/check_vendored.py [--root <dir>]
Exit codes: 0 copies match the lockfile, 1 differences found.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import sys

LOCKFILE = "apm.lock.yaml"
DEPLOY_PREFIX = ".agents/skills/"
HASH_ENTRY = re.compile(
    r"^\s+" + re.escape(DEPLOY_PREFIX) + r"(?P<path>[^:\s]+):\s+sha256:(?P<sha>[0-9a-f]{64})\s*$"
)


def locked_hashes(root: pathlib.Path) -> dict[str, str]:
    """Map `skills/<name>/<file>` to the sha256 recorded in the lockfile."""
    lockfile = root / LOCKFILE
    if not lockfile.exists():
        return {}
    hashes: dict[str, str] = {}
    for line in lockfile.read_text(encoding="utf-8").splitlines():
        match = HASH_ENTRY.match(line)
        if match:
            hashes[f"skills/{match['path']}"] = match["sha"]
    return hashes


def vendored_skills(root: pathlib.Path) -> set[str]:
    """Names of the skills under skills/ that come from a third party."""
    return {path.split("/")[1] for path in locked_hashes(root)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args()

    root = pathlib.Path(args.root).resolve()
    expected = locked_hashes(root)
    problems: list[str] = []
    for rel, sha in sorted(expected.items()):
        path = root / rel
        if path.is_symlink():
            problems.append(f"SYMLINK {rel}")
        elif not path.is_file():
            problems.append(f"MISSING {rel}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            problems.append(f"MODIFIED {rel}")

    skills = vendored_skills(root)
    for name in sorted(skills):
        for path in sorted((root / "skills" / name).rglob("*")):
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                if rel not in expected:
                    problems.append(f"SYMLINK {rel}")
            elif not path.is_dir() and rel not in expected:
                problems.append(f"EXTRA {rel}")

    for problem in problems:
        print(problem)
    print(
        f"{len(skills)} skills de terceros, {len(expected)} archivos comprobados, "
        f"{len(problems)} diferencias."
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
