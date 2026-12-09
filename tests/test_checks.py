"""Tests for the repository checks in scripts/.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_links = load("check_links")
check_public = load("check_public")
check_vendored = load("check_vendored")

SKILL = "---\nname: vendor-skill\n---\n\nSee [ref](references/ref.md) and [example](link).\n"
REF = "# Ref\n"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def make_repo(root: pathlib.Path) -> None:
    """Repo with one own skill and one vendored skill recorded in apm.lock.yaml."""
    own = root / "skills" / "own-skill"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text("---\nname: own-skill\n---\n\nSee [ok](SKILL.md).\n")
    vendor = root / "skills" / "vendor-skill"
    (vendor / "references").mkdir(parents=True)
    (vendor / "SKILL.md").write_text(SKILL)
    (vendor / "references" / "ref.md").write_text(REF)
    (root / "apm.lock.yaml").write_text(
        "lockfile_version: '1'\n"
        "dependencies:\n"
        "- name: vendor-skill\n"
        "  deployed_file_hashes:\n"
        f"    .agents/skills/vendor-skill/SKILL.md: sha256:{sha(SKILL)}\n"
        f"    .agents/skills/vendor-skill/references/ref.md: sha256:{sha(REF)}\n"
        f"  content_hash: sha256:{'0' * 64}\n"
    )


def run(module, *argv: str) -> tuple[int, str]:
    out = io.StringIO()
    old_argv = sys.argv
    sys.argv = [module.__name__, *argv]
    try:
        with contextlib.redirect_stdout(out):
            code = module.main()
    finally:
        sys.argv = old_argv
    return code, out.getvalue()


class CheckVendoredTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        make_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_identical_copies_pass(self) -> None:
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("1 skills de terceros, 2 archivos comprobados, 0 diferencias.", out)

    def test_modified_file_fails(self) -> None:
        (self.root / "skills/vendor-skill/SKILL.md").write_text(SKILL + "edit\n")
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("MODIFIED skills/vendor-skill/SKILL.md", out)

    def test_missing_file_fails(self) -> None:
        (self.root / "skills/vendor-skill/references/ref.md").unlink()
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("MISSING skills/vendor-skill/references/ref.md", out)

    def test_extra_file_fails(self) -> None:
        (self.root / "skills/vendor-skill/extra.md").write_text("x\n")
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("EXTRA skills/vendor-skill/extra.md", out)

    def test_hidden_extra_file_fails(self) -> None:
        (self.root / "skills/vendor-skill/.hidden").write_text("x")
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("EXTRA skills/vendor-skill/.hidden", out)

    def test_locked_file_replaced_by_symlink_fails(self) -> None:
        outside = self.root / "outside.md"
        outside.write_text(REF)
        ref = self.root / "skills/vendor-skill/references/ref.md"
        ref.unlink()
        ref.symlink_to(outside)
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("SYMLINK skills/vendor-skill/references/ref.md", out)

    def test_directory_symlink_fails(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "x.md").write_text("x\n")
        (self.root / "skills/vendor-skill/linkdir").symlink_to(outside)
        code, out = run(check_vendored, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("SYMLINK skills/vendor-skill/linkdir", out)

    def test_no_lockfile_means_no_vendored_skills(self) -> None:
        (self.root / "apm.lock.yaml").unlink()
        self.assertEqual(check_vendored.vendored_skills(self.root), set())


class CheckLinksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        make_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_vendored_skills_are_skipped(self) -> None:
        code, out = run(check_links, "--root", str(self.root))
        self.assertEqual(code, 0)
        self.assertNotIn("vendor-skill", out)
        self.assertIn("1 enlaces relativos comprobados, 0 rotos.", out)

    def test_own_skills_still_fail_on_broken_links(self) -> None:
        (self.root / "skills/own-skill/SKILL.md").write_text("[x](missing.md)\n")
        code, out = run(check_links, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("BROKEN skills/own-skill/SKILL.md -> missing.md", out)

    def test_lock_traversal_does_not_exempt_own_skill(self) -> None:
        (self.root / "skills/own-skill/SKILL.md").write_text("[b](broken.md)\n")
        with open(self.root / "apm.lock.yaml", "a", encoding="utf-8") as lock:
            lock.write(f"    .agents/skills/x/../own-skill/SKILL.md: sha256:{'0' * 64}\n")
        code, out = run(check_links, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("BROKEN skills/own-skill/SKILL.md -> broken.md", out)

    def test_unlisted_skill_with_broken_link_fails(self) -> None:
        (self.root / "apm.lock.yaml").unlink()
        code, out = run(check_links, "--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("BROKEN skills/vendor-skill/SKILL.md -> link", out)


class CheckPublicTest(unittest.TestCase):
    def test_vendor_and_tool_addresses_allowed_in_files(self) -> None:
        for email in (
            "support@codely.com",
            "cursoragent@cursor.com",
            "copilot@github.com",
            "codex@openai.com",
            "noreply@anthropic.com",
            "alice@example.com",
            "pass@prod-db.example.ts.net",
        ):
            self.assertEqual(check_public.scan_text(f"contact {email}"), [], email)

    # Flagged addresses are assembled at runtime so this file passes check_public.py.
    def test_personal_email_still_flagged_in_files(self) -> None:
        email = "a" + "@" + "example.com"
        self.assertEqual(check_public.scan_text(email), [f"1: email {email}"])

    def test_lookalike_address_still_flagged(self) -> None:
        email = "xsupport" + "@" + "codely.com"
        self.assertEqual(check_public.scan_text(email), [f"1: email {email}"])

    def test_lookalikes_of_content_only_emails_flagged(self) -> None:
        domain = "@" + "codely.com"
        for email in (
            "support" + domain + ".evil.io",
            "x.support" + domain,
            "support@" + "codely.co",
            "copilot@" + "github.com.io",
        ):
            self.assertTrue(check_public.scan_text(email), email)
        self.assertEqual(check_public.scan_text("<Support@Codely.COM>"), [])

    def test_no_content_only_email_is_a_commit_identity(self) -> None:
        for email in check_public.CONTENT_ONLY_EMAILS:
            self.assertFalse(check_public.allowed_identity(email), email)

    def test_vendor_addresses_not_allowed_as_commit_identity(self) -> None:
        self.assertFalse(check_public.allowed_identity("copilot@github.com"))
        self.assertFalse(check_public.allowed_identity("support@codely.com"))
        self.assertTrue(check_public.allowed_identity("1+me@users.noreply.github.com"))
        self.assertTrue(check_public.allowed_identity("noreply@anthropic.com"))

    def test_github_web_flow_is_allowed_only_as_committer(self) -> None:
        self.assertTrue(check_public.allowed_identity("noreply@github.com", committer=True))
        self.assertFalse(check_public.allowed_identity("noreply@github.com"))
        self.assertFalse(check_public.allowed_identity("me@gmail.com", committer=True))

    def test_history_flags_personal_author_but_not_web_flow_committer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            def commit(author: str, committer: str) -> None:
                env = {
                    **os.environ,
                    "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": author,
                    "GIT_COMMITTER_NAME": "c", "GIT_COMMITTER_EMAIL": committer,
                }
                subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "x"], cwd=root, check=True, env=env)
            commit("1+me@users.noreply.github.com", "noreply@github.com")
            self.assertEqual(check_public.scan_history(root), [])
            commit("me@gmail.com", "noreply@github.com")
            findings = check_public.scan_history(root)
            self.assertEqual(len(findings), 1)
            self.assertIn("me@gmail.com", findings[0])
            commit("noreply@github.com", "1+me@users.noreply.github.com")
            self.assertIn("noreply@github.com", check_public.scan_history(root)[0])


if __name__ == "__main__":
    unittest.main()
