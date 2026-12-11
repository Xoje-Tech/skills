"""Tests for the consumer templates in skills/gestionar-skills-apm/assets/.

bump.sh and session.sh run in a throwaway consumer repo against a fake `apm` placed
first in PATH and a local git repo standing in for Xoje-Tech/skills (SKILLS_REMOTE).
The fake `apm install` deploys one SKILL.md per apm.yml dependency, holding its pin.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import os
import pathlib
import shutil
import stat
import subprocess
import tempfile
import textwrap
import unittest

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "skills" / "gestionar-skills-apm" / "assets"

FAKE_APM = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import os, pathlib, re, sys, time
    log = pathlib.Path(os.environ["FAKE_DIR"]) / "apm.log"
    with open(log, "a") as f:
        f.write(" ".join(sys.argv[1:]) + "\\n")
    if os.environ.get("FAKE_APM_SLEEP"):
        time.sleep(float(os.environ["FAKE_APM_SLEEP"]))
    if sys.argv[1] == "install":
        deps = re.findall(r"^\\s*-\\s*(\\S+)#([0-9a-f]{40})", pathlib.Path("apm.yml").read_text(), re.M)
        for dep, sha in deps:
            d = pathlib.Path(".agents/skills") / dep.rsplit("/", 1)[1]
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_text(dep + "@" + sha + "\\n")
        pathlib.Path("apm.lock.yaml").write_text("".join(f"- {d}#{s}\\n" for d, s in deps))
    sys.exit(int(os.environ.get("FAKE_APM_RC", "0")))
    """
)

OLD = "1" * 40


def git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout.strip()


class ConsumerRepo:
    def __init__(self, root: pathlib.Path) -> None:
        self.root = root
        self.fake = root / "fake"
        self.fake.mkdir()
        apm = self.fake / "apm"
        apm.write_text(FAKE_APM)
        apm.chmod(apm.stat().st_mode | stat.S_IEXEC)
        # Stand-in for Xoje-Tech/skills with one commit on main.
        self.upstream = root / "upstream"
        self.upstream.mkdir()
        git(self.upstream, "init", "-q", "-b", "main")
        git(self.upstream, "commit", "-q", "--allow-empty", "-m", "tip")
        self.tip = git(self.upstream, "rev-parse", "HEAD")
        # Consumer with two pinned org skills and one third-party skill.
        self.repo = root / "consumer"
        (self.repo / "scripts" / "skills").mkdir(parents=True)
        for name in ("bump.sh", "session.sh", "install.sh", "check.sh"):
            shutil.copy(ASSETS / name, self.repo / "scripts" / "skills" / name)
        self.write_manifest(OLD)
        subprocess.run([str(apm), "install"], cwd=self.repo, check=True, env=self.env())
        git(self.repo, "init", "-q")
        git(self.repo, "remote", "add", "origin", "https://example.invalid/consumer.git")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")

    def write_manifest(self, sha: str) -> None:
        (self.repo / "apm.yml").write_text(
            "name: c\ndependencies:\n  apm:\n"
            f"    - Xoje-Tech/skills/skills/retro#{sha}\n"
            f"    - Xoje-Tech/skills/skills/git-commit#{sha}\n"
            f"    - other/vendor/skills/third#{'2' * 40}\n"
        )

    def env(self, **extra: str) -> dict[str, str]:
        env = dict(os.environ, PATH=f"{self.fake}{os.pathsep}{os.environ['PATH']}",
                   FAKE_DIR=str(self.fake), SKILLS_REMOTE=str(self.upstream))
        env.pop("GITHUB_OUTPUT", None)
        env.update(extra)
        return env

    def run(self, script: str, **extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["sh", f"scripts/skills/{script}"], cwd=self.repo,
                              capture_output=True, text=True, env=self.env(**extra), timeout=60)

    def skill(self, name: str) -> str:
        return (self.repo / ".agents" / "skills" / name / "SKILL.md").read_text()


class BumpTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.c = ConsumerRepo(pathlib.Path(self.tmp.name))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_bumps_org_pins_and_leaves_third_party_untouched(self) -> None:
        third = self.c.skill("third")
        out = pathlib.Path(self.tmp.name) / "gho"
        r = self.c.run("bump.sh", GITHUB_OUTPUT=str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines()[-1], f"skills-bump: {OLD} -> {self.c.tip}")
        self.assertEqual(out.read_text(), f"bumped=true\nfrom={OLD}\nto={self.c.tip}\n")
        manifest = (self.c.repo / "apm.yml").read_text()
        self.assertEqual(manifest.count(self.c.tip), 2)
        self.assertIn("other/vendor/skills/third#" + "2" * 40, manifest)
        self.assertIn(self.c.tip, (self.c.repo / "apm.lock.yaml").read_text())
        self.assertIn(self.c.tip, self.c.skill("retro"))
        self.assertEqual(self.c.skill("third"), third)
        log = (self.c.fake / "apm.log").read_text().splitlines()
        self.assertEqual(log[-2:], ["install --no-trust-bin", "audit --ci"])

    def test_up_to_date_writes_nothing(self) -> None:
        self.c.write_manifest(self.c.tip)
        git(self.c.repo, "commit", "-qam", "current")
        out = pathlib.Path(self.tmp.name) / "gho"
        r = self.c.run("bump.sh", GITHUB_OUTPUT=str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), f"skills-bump: up to date ({self.c.tip})")
        self.assertEqual(out.read_text(), "bumped=false\n")
        self.assertEqual(git(self.c.repo, "status", "--porcelain"), "")

    def test_failed_install_leaves_checkout_unchanged(self) -> None:
        r = self.c.run("bump.sh", FAKE_APM_RC="1")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(git(self.c.repo, "status", "--porcelain"), "")

    def test_unreachable_remote_fails(self) -> None:
        r = self.c.run("bump.sh", SKILLS_REMOTE=str(pathlib.Path(self.tmp.name) / "missing"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("skills-bump: cannot resolve Xoje-Tech/skills main", r.stderr)
        self.assertEqual(git(self.c.repo, "status", "--porcelain"), "")


class SessionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.c = ConsumerRepo(pathlib.Path(self.tmp.name))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_installs_missing_skills_and_warns_when_pin_is_behind(self) -> None:
        shutil.rmtree(self.c.repo / ".agents")
        r = self.c.run("session.sh")
        self.assertEqual(r.returncode, 0)
        self.assertIn(OLD, self.c.skill("retro"))
        self.assertIn("install --frozen --no-trust-bin", (self.c.fake / "apm.log").read_text())
        self.assertIn("skills-session: skills installed and audited", r.stdout)
        self.assertIn(
            f"skills-session: warning: Xoje-Tech/skills pin is behind main (1111111 -> {self.c.tip[:7]})",
            r.stderr,
        )

    def test_present_skills_are_audited_and_current_pin_reported(self) -> None:
        self.c.write_manifest(self.c.tip)
        git(self.c.repo, "commit", "-qam", "current")
        r = self.c.run("session.sh")
        self.assertEqual(r.returncode, 0)
        self.assertEqual((self.c.fake / "apm.log").read_text().splitlines()[-1], "audit --ci")
        self.assertIn("skills-session: Xoje-Tech/skills pin is current", r.stdout)
        self.assertNotIn("warning", r.stderr)

    def test_failures_only_warn(self) -> None:
        r = self.c.run("session.sh", FAKE_APM_RC="3",
                       SKILLS_REMOTE=str(pathlib.Path(self.tmp.name) / "missing"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("skills-session: warning: install/audit failed", r.stderr)
        self.assertIn("skills-session: warning: cannot reach Xoje-Tech/skills; pin freshness not checked", r.stderr)

    def test_timeout_only_warns(self) -> None:
        r = self.c.run("session.sh", FAKE_APM_SLEEP="5", SKILLS_SESSION_TIMEOUT="1")
        self.assertEqual(r.returncode, 0)
        self.assertIn("skills-session: warning: install/audit timed out after 1s", r.stderr)

    def test_missing_apm_only_warns(self) -> None:
        (self.c.fake / "apm").unlink()
        env = self.c.env(PATH=f"{self.c.fake}{os.pathsep}/usr/bin{os.pathsep}/bin")
        r = subprocess.run(["sh", "scripts/skills/session.sh"], cwd=self.c.repo,
                           capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, 0)
        self.assertIn("skills-session: warning: apm not on PATH", r.stderr)


if __name__ == "__main__":
    unittest.main()
