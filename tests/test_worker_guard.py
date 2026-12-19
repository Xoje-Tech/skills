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
import os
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


class RealVenvTest(GuardCase):
    def test_real_venv_python_pip_is_allowed(self) -> None:
        import sys
        bindir = self.wt / ".venv" / "bin"
        bindir.mkdir(parents=True)
        (bindir / "python").symlink_to(sys.executable)  # as python -m venv / uv venv create it
        (bindir / "pip").symlink_to(sys.executable)
        self.addCleanup(shutil.rmtree, self.wt / ".venv")
        for command in (".venv/bin/python -m pip install -e .", ".venv/bin/pip install -r requirements.txt"):
            with self.subTest(command=command):
                self.assert_allowed(command)


class NotCoveredTest(GuardCase):
    """The guard reads shell commands only; deletes from inside an interpreter pass."""

    def test_python_c_delete_is_not_covered(self) -> None:
        self.assert_allowed("python3 -c \"import shutil; shutil.rmtree('/x')\"")

    def test_node_e_delete_is_not_covered(self) -> None:
        self.assert_allowed("node -e \"require('fs').rmSync('/x', {recursive: true})\"")

    def test_shell_script_file_is_not_covered(self) -> None:
        self.assert_allowed("bash scripts/cleanup.sh")


class ShellSyntaxBypassTest(GuardCase):
    """Bypasses found in independent verification (risk item 2); each must block."""

    def test_compound_statements(self) -> None:
        for command in ("for d in /x; do rm -rf $d; done", "if true; then rm -rf /x; fi",
                        "{ rm -rf /x; }", "! rm -rf /x", "while true; do rm -rf /x; break; done",
                        "if true; then git worktree add ../x; fi", "function f { rm -rf /x; }"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_stdin_scripts_and_process_substitution(self) -> None:
        for command in ("echo 'rm -rf /x' | sh", "bash <<< 'rm -rf /x'",
                        "echo 'git worktree add ../x' | bash -s", "bash -c -- 'rm -rf /x'",
                        "source <(echo 'git worktree add ../x')", "cat <(rm -rf /x)",
                        "bash <<EOF\nrm -rf /x\nEOF"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_prefixes_and_runners_with_values(self) -> None:
        for command in ("nice -n 5 rm -rf /x", "timeout -s KILL 5 rm -rf /x", "stdbuf -o0 rm -rf /x",
                        "watch git worktree add ../x", "env -S 'rm -rf /x'",
                        "script -q /dev/null rm -rf /x", "doas rm -rf /x", "busybox rm -rf /x",
                        "find . -exec git worktree add ../x \\;",
                        "find /x -exec sh -c 'rm \"$1\"' _ {} \\;",
                        "ls | xargs -n 1 rm", "ls | xargs -P 4 rm -rf", "xargs -a list rm",
                        "echo add | xargs git worktree"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_functions_and_aliases(self) -> None:
        for command in ("f(){ rm -rf /x; }; f", "alias g=git; g worktree add ../x"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_git_aliases_and_unresolved_args(self) -> None:
        for command in ("git -c alias.wa='worktree add' wa ../x", "git -c alias.c=clone c x",
                        "git config alias.wa 'worktree add'", "git config --global alias.c clone",
                        "git $(echo clone) x", "git $'worktree' add ../x", "gh repo clone a/b"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_find_global_options_and_shell_expansions(self) -> None:
        for command in (f"find -P {self.other} -delete", f"find -H {self.other} -name y -delete",
                        f"find -L {self.other} -delete",
                        "rm -rf {/x,y}", "rm -rf {..,y}/z", "rm -rf ~root/x"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_install_aliases_and_env(self) -> None:
        # Installs are blocked only outside the worktree's own environment (S1): the npm
        # aliases run from another directory; inside the worktree they pass like npm ci.
        for command in (f"cd {self.other} && npm ic", f"cd {self.other} && npm clean-install",
                        f"cd {self.other} && npm install-clean", "python3 -mpip install x",
                        "uv pip install --target /x x", "uv pip install --prefix /x x",
                        "PIP_TARGET=/x .venv/bin/pip install x", "PIP_USER=1 .venv/bin/pip install x",
                        "UV_PROJECT=/x uv sync", "UV_PROJECT_ENVIRONMENT=/x uv sync",
                        "npm_config_prefix=/x npm ci"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)

    def test_rm_through_symlink_dir_is_blocked(self) -> None:
        lnk = self.wt / "lnk"
        if not lnk.is_symlink():
            os.symlink(self.other, lnk)
        for command in ("rm -rf lnk/", "rm -rf lnk/y", "shred lnk"):
            with self.subTest(command=command):
                self.assert_blocked(command, "fuera del worktree")

    def test_replacement_inside_a_script_is_unresolved(self) -> None:
        for command in ("ls | xargs -I{} sh -c 'rm -rf {}'", "find . -exec sh -c 'rm -rf {}' \\;"):
            with self.subTest(command=command):
                self.assert_blocked(command, "no se puede resolver")

    def test_fd_duplication_does_not_hide_next_command(self) -> None:
        self.assert_blocked("ls 2>&1; rm -rf /x", "fuera del worktree")

    def test_cd_in_subshell_or_pipeline_does_not_leak(self) -> None:
        # The real cwd stays the worktree, so ../x is its parent; a leaked cd would hide that.
        for command in ("(cd a/b) && rm -rf ../x", "cd a/b | true; rm -rf ../x",
                        "cd a/b & rm -rf ../x", "pushd a/b; popd; rm -rf ../x"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command)["block"], command)


class ShellSyntaxLegitimateTest(GuardCase):
    """Legitimate work that the shell-syntax handling must not block."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        # A symlink inside the worktree that points outside: removing the link is allowed.
        os.symlink(cls.other, cls.wt / "lnk")

    def test_compound_and_expansions_pass(self) -> None:
        for command in ("for f in *.txt; do echo $f; done", "if [ -f x ]; then rm x; fi",
                        "rm -rf $PWD/x", "rm -rf $(pwd)/x",
                        'rm -rf "$(git rev-parse --show-toplevel)/build"',
                        "find src -name '*.pyc' -delete", "cat file | xargs grep foo",
                        "git status 2>&1 | head", "cat <<'EOF' > notes.txt\nrm -rf /x\nyes\nEOF"):
            with self.subTest(command=command):
                self.assert_allowed(command)

    def test_npm_ci_aliases_inside_pass(self) -> None:
        for command in ("npm ci", "npm ic", "npm clean-install"):
            with self.subTest(command=command):
                self.assert_allowed(command)

    def test_removing_a_symlink_inside_passes(self) -> None:
        for command in ("rm lnk", "unlink lnk", "rm -f lnk"):
            with self.subTest(command=command):
                self.assert_allowed(command)


FAKE_GH = """#!/bin/sh
# Fake gh for the guard tests: the PR author and the logged-in user come from the env.
[ -n "$FAKE_GH_FAIL" ] && exit 1
case "$1 $2" in
  "pr view") echo "$FAKE_PR_AUTHOR" ;;
  "api user") echo "$FAKE_GH_USER" ;;
  *) exit 1 ;;
esac
"""


class MergeAuthorTest(GuardCase):
    """Merge rule (entrega.md): only a PR by a trusted author may be merged by an agent."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        bindir = cls.home / "bin"
        bindir.mkdir()
        (bindir / "gh").write_text(FAKE_GH)
        (bindir / "gh").chmod(0o755)
        cls.path = f"{bindir}{os.pathsep}{os.environ['PATH']}"

    def env(self, author: str, **extra: str) -> dict:
        return {"PATH": self.path, "FAKE_PR_AUTHOR": author, "FAKE_GH_USER": "owner", **extra}

    def test_trusted_author_can_be_merged(self) -> None:
        for author, extra in (("owner", {}), ("bot-propio", {"ORCA_TRUSTED_AUTHORS": "otro,bot-propio"})):
            with self.subTest(author=author):
                self.assert_allowed("gh pr merge 5 --squash", env=self.env(author, **extra))

    def test_external_author_is_blocked(self) -> None:
        for command in ("gh pr merge 5 --squash", "sh -c 'gh pr merge 5'", "alias m='gh pr merge'; m 5",
                        "gh -R acme/app pr merge https://github.com/acme/app/pull/5"):
            with self.subTest(command=command):
                self.assert_blocked(command, "autor", env=self.env("colaborador"))

    def test_release_bot_is_blocked(self) -> None:
        self.assert_blocked("gh pr merge 7", "autor", env=self.env("app/github-actions"))

    def test_author_that_cannot_be_read_is_blocked(self) -> None:
        self.assert_blocked("gh pr merge 5", "autor", env=self.env("owner", FAKE_GH_FAIL="1"))
        self.assert_blocked("gh pr merge $NO_SUCH_PR", "no se puede resolver", env=self.env("owner"))

    def test_merge_through_api_or_gh_alias_is_blocked(self) -> None:
        for command in ("gh api -X PUT repos/acme/app/pulls/5/merge",
                        "gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
                        "gh alias set m 'pr merge'", "gh m 5"):
            with self.subTest(command=command):
                self.assertTrue(self.decide(command, env=self.env("owner"))["block"], command)

    def test_gh_repo_env_does_not_hide_the_author(self) -> None:
        for command in ("GH_REPO=evil/x gh pr merge 5", "export GH_REPO=evil/x; gh pr merge 5",
                        "env GH_REPO=evil/x gh pr merge 5", "GH_HOST=evil.example gh pr merge 5"):
            with self.subTest(command=command):
                self.assert_blocked(command, "GH_", env=self.env("owner"))

    def test_other_gh_commands_pass(self) -> None:
        for command in ("gh pr view 5", "gh pr checks 5 --watch", "gh issue view 67 --comments",
                        "gh api repos/acme/app/pulls/5"):
            with self.subTest(command=command):
                self.assert_allowed(command, env=self.env("colaborador"))


class ProtectedPathsTest(GuardCase):
    """Acceptance tests, checks and CI decide what passes: no edits without authorization."""

    def edit(self, tool: str, path: str, **case) -> dict:
        return self.run_cases([{"tool": tool, "input": {"path": path, "content": "x"}, **case}])[0]

    def test_edit_and_write_tools_are_blocked(self) -> None:
        for tool, path in (("edit", "tests/acceptance/test_alta.py"), ("write", ".github/workflows/ci.yml"),
                           ("write", "scripts/check_links.py"), ("edit", "features/alta.feature")):
            with self.subTest(tool=tool, path=path):
                out = self.edit(tool, path)
                self.assertTrue(out["block"], path)
                self.assertIn("protegid", out["reason"])

    def test_shell_writes_are_blocked(self) -> None:
        for command in ("mv x.py tests/acceptance/test_alta.py", "cp x.yml .github/workflows/ci.yml",
                        "echo ok > tests/acceptance/test_alta.py", "cat x >> .github/workflows/ci.yml",
                        "sed -i '' s/a/b/ scripts/check_links.py", "echo x | tee features/alta.feature",
                        "rm tests/acceptance/test_alta.py", "mv tests/acceptance/test_alta.py /tmp/",
                        "ln -sf x .github/workflows/ci.yml", "truncate -s 0 scripts/check_links.py"):
            with self.subTest(command=command):
                self.assert_blocked(command, "protegid")

    def test_case_and_dot_segments_do_not_hide_the_path(self) -> None:
        for path in (".GitHub/Workflows/ci.yml", "Tests/Acceptance/test_alta.py", "./tests/acceptance/x.py",
                     "src/../.github/workflows/ci.yml", "tests/./acceptance/../acceptance/x.py",
                     f"{self.wt}/.github/workflows/ci.yml"):
            with self.subTest(path=path):
                self.assertTrue(self.edit("edit", path)["block"], path)
                self.assert_blocked(f"cp x {path}", "protegid")

    def test_at_prefix_and_noclobber_do_not_hide_the_path(self) -> None:
        # pi strips a leading @ from tool paths before writing.
        for path in ("@tests/acceptance/x.py", f"@{self.wt}/.github/workflows/ci.yml"):
            with self.subTest(path=path):
                self.assertTrue(self.edit("write", path)["block"], path)
        self.assert_blocked("echo x >| tests/acceptance/t.py", "protegid")

    def test_globs_block_only_when_they_reach_a_protected_path(self) -> None:
        for command in ("rm -f *.log", "rm -rf ./*.log", "mv *.bak old/", "rm -rf src/t*"):
            with self.subTest(command=command):
                self.assert_allowed(command)
        for command in ("rm -rf t*", "rm -rf .git*", "rm -rf tests/acc*", "rm -rf *"):
            with self.subTest(command=command):
                self.assert_blocked(command, "protegid")

    def test_handoff_authorization_allows_only_what_it_names(self) -> None:
        env = {"ORCA_PROTECTED_OK": ".github/workflows/ci.yml"}
        self.assertFalse(self.edit("edit", ".github/workflows/ci.yml", env=env)["block"])
        self.assert_allowed("echo x > .github/workflows/ci.yml", env=env)
        self.assert_blocked("echo x > tests/acceptance/x.py", "protegid", env=env)

    def test_protected_list_is_configurable(self) -> None:
        env = {"ORCA_PROTECTED_PATHS": "e2e/"}
        self.assert_blocked("echo x > E2E/login.spec.ts", "protegid", env=env)
        self.assert_allowed("echo x > tests/acceptance/x.py", env=env)

    def test_reading_and_other_files_pass(self) -> None:
        for command in ("cat .github/workflows/ci.yml", "cp tests/acceptance/x.py $TMPDIR/x.py",
                        "echo x > src/app.py", "python3 scripts/check_links.py > $TMPDIR/out.txt",
                        "grep -r merge .github 2>&1 | head"):
            with self.subTest(command=command):
                self.assert_allowed(command)
        self.assertFalse(self.edit("edit", "tests/test_unit.py")["block"])
        self.assertFalse(self.edit("read", ".github/workflows/ci.yml")["block"])


if __name__ == "__main__":
    unittest.main()
