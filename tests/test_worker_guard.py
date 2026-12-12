"""Tests for the guard extension skills/tarea-en-worktree/extensions/orca-worker-rules.ts.

Each case runs the extension's tool_call handler in Node (tests/fixtures/guard_harness.mjs),
the same entry point pi calls for a model tool call, a call nested in codemode and a call
inside a subagent (subagents load the same user extensions). The guard is not a sandbox:
the cases in NotCoveredTest pin what it deliberately does not see.

Requires Node with TypeScript type stripping (22.18+ or 23.6+).
Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXTENSION = ROOT / "skills" / "tarea-en-worktree" / "extensions" / "orca-worker-rules.ts"
HARNESS = ROOT / "tests" / "fixtures" / "guard_harness.mjs"


class GuardCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # No skip without node: a missing runner must fail, not hide the guard's tests.
        assert shutil.which("node"), "los tests del guard necesitan node (22.18+ o 23.6+)"
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        base = pathlib.Path(tmp.name).resolve()
        cls.root = base / "ws"
        cls.wt = cls.root / "repo" / "42-demo"
        cls.tmpdir = base / "t"
        cls.home = base / "home"
        for d in (cls.wt, cls.tmpdir, cls.home, base / "other"):
            d.mkdir(parents=True)
        cls.other = base / "other"

    def run_cases(self, cases: list[dict]) -> list[dict]:
        for c in cases:
            c.setdefault("cwd", str(self.wt))
            c["env"] = {"ORCA_WORKSPACES_ROOT": str(self.root), "TMPDIR": str(self.tmpdir),
                        "HOME": str(self.home), **c.get("env", {})}
        result = subprocess.run(
            ["node", str(HARNESS)], input=json.dumps({"extension": str(EXTENSION), "cases": cases}),
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def decide(self, command: str, **case) -> dict:
        return self.run_cases([{"command": command, **case}])[0]

    def assert_blocked(self, command: str, why: str, **case) -> None:
        out = self.decide(command, **case)
        self.assertTrue(out["block"], f"no bloqueó: {command}")
        self.assertIn("orca-worker-rules", out["reason"])
        self.assertIn(why, out["reason"])

    def assert_allowed(self, command: str, **case) -> None:
        out = self.decide(command, **case)
        self.assertFalse(out["block"], f"bloqueó: {command}: {out['reason']}")


class WorktreeAndCloneTest(GuardCase):
    def test_git_worktree_add_is_blocked(self) -> None:
        self.assert_blocked("git worktree add ../x", "git worktree add")

    def test_wrapped_in_bash_c(self) -> None:
        self.assert_blocked('bash -c "git worktree add ../x"', "git worktree add")

    def test_wrapped_in_sh_c(self) -> None:
        self.assert_blocked("sh -c 'git worktree add ../x'", "git worktree add")

    def test_wrapped_in_eval(self) -> None:
        self.assert_blocked('eval "git worktree add ../x"', "git worktree add")

    def test_git_dash_c_other_repo(self) -> None:
        self.assert_blocked(f"git -C {self.other} worktree add /tmp/y", "git worktree add")

    def test_after_another_command(self) -> None:
        self.assert_blocked("git status && git worktree add ../x", "git worktree add")

    def test_quoted_or_escaped_command_names(self) -> None:
        for command in ('\\git worktree add ../x', '"git" worktree add ../x', "g''it worktree 'add' ../x",
                        "command git worktree add ../x"):
            with self.subTest(command=command):
                self.assert_blocked(command, "git worktree add")

    def test_unresolvable_command_name_is_blocked(self) -> None:
        self.assert_blocked("$NO_SUCH_CMD worktree add ../x", "no se puede resolver el comando")

    def test_git_clone_is_blocked(self) -> None:
        self.assert_blocked("git clone https://github.com/acme/app", "git clone")

    def test_git_worktree_list_is_allowed(self) -> None:
        self.assert_allowed("git worktree list")


class CpuStressTest(GuardCase):
    def test_yes_is_blocked(self) -> None:
        self.assert_blocked("yes > /dev/null", "estrés de CPU")

    def test_stress_is_blocked(self) -> None:
        self.assert_blocked("stress --cpu 8 --timeout 60", "estrés de CPU")

    def test_stress_ng_is_blocked(self) -> None:
        self.assert_blocked("stress-ng --cpu 4", "estrés de CPU")


class RmTest(GuardCase):
    def test_cd_root_then_relative_rm(self) -> None:
        self.assert_blocked("cd / && rm -rf tmp/x", "fuera del worktree")

    def test_rm_under_home(self) -> None:
        self.assert_blocked('rm -rf "$HOME/x"', "fuera del worktree")

    def test_rm_variable_assigned_outside(self) -> None:
        self.assert_blocked(f'D={self.other}/x; rm -rf "$D"', "fuera del worktree")

    def test_rm_exported_variable_outside(self) -> None:
        self.assert_blocked(f'export D={self.other}/x && rm -rf "$D"', "fuera del worktree")

    def test_rm_variable_from_environment_outside(self) -> None:
        self.assert_blocked('rm -rf "$D"', "fuera del worktree", env={"D": str(self.other)})

    def test_rm_unknown_variable_is_blocked(self) -> None:
        self.assert_blocked('rm -rf "$NO_SUCH_VAR/x"', "no se puede resolver")

    def test_rm_sibling(self) -> None:
        self.assert_blocked("rm -rf ../sibling", "fuera del worktree")

    def test_rm_dev_null(self) -> None:
        self.assert_blocked("rm -f /dev/null", "fuera del worktree")

    def test_rm_the_worktree_itself(self) -> None:
        self.assert_blocked("rm -rf .", "fuera del worktree")

    def test_find_delete_outside(self) -> None:
        self.assert_blocked(f"find {self.other} -name '*.pyc' -delete", "fuera del worktree")

    def test_find_exec_rm_outside(self) -> None:
        self.assert_blocked("find / -name x -exec rm {} \\;", "fuera del worktree")

    def test_rm_behind_sudo_env_and_subshell(self) -> None:
        for command in ("sudo rm -rf /x", "env A=1 rm -rf /x", "echo $(rm -rf /x)", "(cd / && rm -rf x)"):
            with self.subTest(command=command):
                self.assert_blocked(command, "fuera del worktree")

    def test_rmdir_unlink_outside(self) -> None:
        for command in ("rmdir /x", "unlink /x"):
            with self.subTest(command=command):
                self.assert_blocked(command, "fuera del worktree")

    def test_rm_inside_worktree_is_allowed(self) -> None:
        for command in ("rm -rf build", "rm -f ./notes.txt", f"rm -rf {self.wt}/dist", "cd src && rm -f x.py"):
            with self.subTest(command=command):
                self.assert_allowed(command)

    def test_rm_under_tmpdir_is_allowed(self) -> None:
        for command in ('rm -rf "$TMPDIR/x"', f"rm -rf {self.tmpdir}/y", 'd=$(mktemp -d); rm -rf "$d"'):
            with self.subTest(command=command):
                self.assert_allowed(command)

    def test_find_delete_inside_is_allowed(self) -> None:
        self.assert_allowed("find . -name '*.pyc' -delete")


class InstallTest(GuardCase):
    def test_uv_run_is_allowed(self) -> None:
        self.assert_allowed("uv run pytest")

    def test_uv_sync_inside_worktree_is_allowed(self) -> None:
        self.assert_allowed("uv sync")

    def test_uv_sync_other_project(self) -> None:
        self.assert_blocked(f"uv sync --project {self.other}", "uv sync")

    def test_uv_sync_after_cd_outside(self) -> None:
        self.assert_blocked(f"cd {self.other} && uv sync", "uv sync")

    def test_npm_ci_inside_is_allowed(self) -> None:
        self.assert_allowed("npm ci")

    def test_npm_ci_outside(self) -> None:
        for command in (f"cd {self.other} && npm ci", f"npm ci --prefix {self.other}"):
            with self.subTest(command=command):
                self.assert_blocked(command, "npm ci")

    def test_pip_install_outside_own_env(self) -> None:
        for command in ("pip install requests", "pip3 install --user requests",
                        "python3 -m pip install requests"):
            with self.subTest(command=command):
                self.assert_blocked(command, "pip install")

    def test_pip_install_into_worktree_env_is_allowed(self) -> None:
        for command in (".venv/bin/pip install requests", ".venv/bin/python -m pip install requests",
                        "uv pip install requests"):
            with self.subTest(command=command):
                self.assert_allowed(command)


class LegitimateWorkTest(GuardCase):
    def test_everyday_commands_pass(self) -> None:
        for command in ("mktemp -d", 'echo hi > "$TMPDIR/a.txt"', "git status", "ls /",
                        "cat /etc/hosts", "uv run pytest -q"):
            with self.subTest(command=command):
                self.assert_allowed(command)

    def test_non_command_tools_pass(self) -> None:
        out = self.run_cases([{"tool": "read", "input": {"path": "/etc/hosts"}}])[0]
        self.assertFalse(out["block"])

    def test_inactive_outside_workspaces_root(self) -> None:
        self.assert_allowed("git clone https://github.com/acme/app", cwd=str(self.other))


class EntryPointsTest(GuardCase):
    def test_nested_codemode_call_is_blocked(self) -> None:
        self.assert_blocked("git worktree add ../x", "git worktree add", toolCallId="call_1/1")

    def test_background_and_monitor_tools_are_checked(self) -> None:
        for tool in ("bash_background", "monitor"):
            with self.subTest(tool=tool):
                self.assert_blocked("rm -rf /x", "fuera del worktree", tool=tool)

    def test_guard_error_blocks(self) -> None:
        out = self.run_cases([{"throwing": True}])[0]
        self.assertTrue(out["block"])
        self.assertIn("error interno del guard", out["reason"])


class NotCoveredTest(GuardCase):
    """The guard reads shell commands only; deletes from inside an interpreter pass."""

    def test_python_c_delete_is_not_covered(self) -> None:
        self.assert_allowed("python3 -c \"import shutil; shutil.rmtree('/x')\"")

    def test_node_e_delete_is_not_covered(self) -> None:
        self.assert_allowed("node -e \"require('fs').rmSync('/x', {recursive: true})\"")


if __name__ == "__main__":
    unittest.main()
