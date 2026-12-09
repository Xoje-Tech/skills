#!/usr/bin/env python3
"""Fail when the repository holds something that must not be public.

This repository is public, so every tracked file and every commit identity is
published. The check looks for:

- secrets: private keys, GitHub/AWS/Slack/Google tokens, long password or token
  assignments;
- personal data: email addresses other than GitHub noreply (and GitHub's web-flow committer) and the agent
  co-author address; in file content, also the exact non-personal addresses that
  third-party skills ship (vendor support and agent tool co-author identities);
- machine paths: absolute home directories (/Users/<name>, /home/<name>, C:\\Users).

It scans tracked files (``git ls-files``) and, with ``--history``, the author and
committer emails of every commit.

Usage: python3 scripts/check_public.py [--root <dir>] [--history]
Exit codes: 0 clean, 1 findings.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

SECRETS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "secret assignment": re.compile(
        r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\b\s*[:=]\s*['\"][^'\"\s]{16,}['\"]"
    ),
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAIL = re.compile(r"(?i)(@users\.noreply\.github\.com|^noreply@anthropic\.com)$")
# Exact, non-personal addresses that may appear in file content but never as a
# commit identity: vendor support and agent tool co-author addresses shipped by
# third-party skills (see apm.yml).
CONTENT_ONLY_EMAILS = frozenset(
    {
        "support@codely.com",
        "cursoragent@cursor.com",
        "copilot@github.com",
        "codex@openai.com",
        # Placeholder identities in the vendored tailscale skill's docs.
        "alice@example.com",
        "bob@example.com",
        "carol@example.com",
        "security-team@example.com",
        "pass@prod-db.example.ts.net",
    }
)
HOME_PATH = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\)[A-Za-z0-9._-]+")
ALLOWED_PATH = re.compile(r"(?:/Users/|/home/)(?:<[^>]*>|name|user|username)\b")


def git(root: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout


# GitHub commits web merges and edits as this committer; it is never a person.
GITHUB_WEB_FLOW = "noreply" + "@" + "github.com"


def allowed_identity(email: str, committer: bool = False) -> bool:
    if committer and email.lower() == GITHUB_WEB_FLOW:
        return True
    return bool(ALLOWED_EMAIL.search(email))


def allowed_in_content(email: str) -> bool:
    return allowed_identity(email) or email.lower() in CONTENT_ONLY_EMAILS


def scan_text(text: str) -> list[str]:
    found: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for name, pattern in SECRETS.items():
            if pattern.search(line):
                found.append(f"{line_no}: {name}")
        for email in EMAIL.findall(line):
            if not allowed_in_content(email):
                found.append(f"{line_no}: email {email}")
        for match in HOME_PATH.finditer(line):
            if not ALLOWED_PATH.match(match.group(0)):
                found.append(f"{line_no}: ruta absoluta {match.group(0)}")
    return found


def scan_files(root: pathlib.Path) -> list[str]:
    findings: list[str] = []
    for rel in git(root, "ls-files", "-z").split("\0"):
        if not rel:
            continue
        path = root / rel
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        findings.extend(f"{rel}:{hit}" for hit in scan_text(text))
    return findings


def scan_history(root: pathlib.Path) -> list[str]:
    findings: list[str] = []
    log = git(root, "log", "--all", "--format=%h %ae %ce")
    for line in log.splitlines():
        sha, author, committer = line.split()
        if not allowed_identity(author):
            findings.append(f"commit {sha}: email {author}")
        if committer != author and not allowed_identity(committer, committer=True):
            findings.append(f"commit {sha}: email {committer}")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    parser.add_argument("--history", action="store_true", help="también revisa los emails de los commits")
    args = parser.parse_args()

    findings = scan_files(args.root)
    if args.history:
        findings += scan_history(args.root)
    for finding in findings:
        print(finding)
    print(f"{len(findings)} hallazgos.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
