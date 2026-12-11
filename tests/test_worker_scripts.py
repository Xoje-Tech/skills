"""Tests for the worker scripts in skills/tarea-en-worktree/scripts/.

They run each script against a fake `orca` (and fake `ps`, `lsof`, `sysctl`, `kill`)
placed first in PATH. Each fake reads a JSON state file and logs its calls.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import stat
import subprocess
import tempfile
import textwrap
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "skills" / "tarea-en-worktree" / "scripts"
LANZAR = SCRIPTS / "lanzar-worker"
VIGILAR = SCRIPTS / "vigilar-workers"

# Fake orca: answers from state.json; `terminal list` advances through `terminal_lists`
# (sticking at the last one) and every call is appended to calls.log.
FAKE_ORCA = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json, os, pathlib, sys
    base = pathlib.Path(os.environ["FAKE_DIR"])
    state = json.loads((base / "state.json").read_text())
    args = sys.argv[1:]
    with open(base / "calls.log", "a") as log:
        log.write(json.dumps(args) + "\\n")
    def out(result):
        print(json.dumps({"ok": True, "result": result}))
    cmd = args[:2]
    if cmd == ["terminal", "list"] and "raw_list" in state:
        print(json.dumps(state["raw_list"])); sys.exit()
    if cmd == ["terminal", "read"] and "raw_read" in state:
        print(json.dumps(state["raw_read"])); sys.exit()
    if cmd == ["worktree", "list"]:
        out({"worktrees": state.get("worktrees", [])})
    elif cmd == ["worktree", "create"]:
        state["worktrees"] = state.get("worktrees", []) + [state["created"]]
        (base / "state.json").write_text(json.dumps(state))
        out({"worktree": state["created"]})
    elif cmd == ["terminal", "list"]:
        lists = state.get("terminal_lists", [[]])
        i = min(state.get("list_calls", 0), len(lists) - 1)
        state["list_calls"] = state.get("list_calls", 0) + 1
        (base / "state.json").write_text(json.dumps(state))
        out({"terminals": lists[i]})
    elif cmd == ["terminal", "read"]:
        handle = args[args.index("--terminal") + 1]
        screens = state.get("screens", {}).get(handle, [""])
        key = "read_" + handle
        i = min(state.get(key, 0), len(screens) - 1)
        state[key] = state.get(key, 0) + 1
        (base / "state.json").write_text(json.dumps(state))
        out({"terminal": {"handle": handle, "status": "running",
                          "tail": screens[i].split("\\n"), "truncated": False,
                          "nextCursor": None}})
    elif cmd == ["terminal", "send"]:
        out({"accepted": True})
    elif cmd == ["terminal", "create"]:
        out({"terminal": {"handle": "term_new"}})
    else:
        print("fake orca: unknown " + " ".join(args), file=sys.stderr)
        sys.exit(9)
    """
)

# Fake git: logs; `rev-parse --verify` succeeds for refs in state["refs"];
# `symbolic-ref` prints state["origin_head"].
FAKE_GIT = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json, os, pathlib, sys
    base = pathlib.Path(os.environ["FAKE_DIR"])
    state = json.loads((base / "state.json").read_text())
    args = sys.argv[1:]
    with open(base / "calls.log", "a") as log:
        log.write(json.dumps(["git"] + args) + "\\n")
    if "rev-parse" in args:
        ref = args[-1].replace("^{commit}", "").replace("refs/remotes/", "")
        sys.exit(0 if ref in state.get("refs", ["origin/main"]) else 1)
    if "symbolic-ref" in args:
        head = state.get("origin_head", "origin/main")
        sys.exit(1) if not head else print(head)
    """
)

# Fake ps/lsof/sysctl/kill: answers from state.json, logs to calls.log.
FAKE_SYS = {
    "ps": """\
        #!/usr/bin/env python3
        import json, os, pathlib
        state = json.loads((pathlib.Path(os.environ["FAKE_DIR"]) / "state.json").read_text())
        for p in state.get("procs", []):
            print(f"{p['pid']} {p['command']}")
        """,
    "lsof": """\
        #!/usr/bin/env python3
        import json, os, pathlib, sys
        state = json.loads((pathlib.Path(os.environ["FAKE_DIR"]) / "state.json").read_text())
        pid = sys.argv[sys.argv.index("-p") + 1]
        for p in state.get("procs", []):
            if str(p["pid"]) == pid:
                print(f"p{pid}\\nfcwd\\nn{p['cwd']}")
        """,
    "sysctl": """\
        #!/usr/bin/env python3
        import json, os, pathlib
        state = json.loads((pathlib.Path(os.environ["FAKE_DIR"]) / "state.json").read_text())
        print("{ %s }" % " ".join(str(x) for x in state.get("load", [1, 1, 1])))
        """,
    "fake-kill": """\
        #!/usr/bin/env python3
        import json, os, pathlib, sys
        with open(pathlib.Path(os.environ["FAKE_DIR"]) / "calls.log", "a") as log:
            log.write(json.dumps(["kill"] + sys.argv[1:]) + "\\n")
        """,
}

WT = "/work/wt/42-demo"
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


def terminal(handle: str, title: str, path: str = WT, quiet: bool = True) -> dict:
    return {
        "handle": handle,
        "worktreePath": path,
        "title": title,
        "lastOutputAt": 0 if quiet else 10**13,
    }


class FakeEnv:
    def __init__(self, test: unittest.TestCase, state: dict) -> None:
        tmp = tempfile.TemporaryDirectory()
        test.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        bindir = self.dir / "bin"
        bindir.mkdir()
        fakes = {"orca": FAKE_ORCA, "git": FAKE_GIT, **{k: textwrap.dedent(v) for k, v in FAKE_SYS.items()}}
        for name, body in fakes.items():
            path = bindir / name
            path.write_text(body)
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        (self.dir / "state.json").write_text(json.dumps(state))
        (self.dir / "calls.log").write_text("")
        self.handoff = self.dir / "traspaso.md"
        self.handoff.write_text("Sos el worker.\n")
        self.config = self.dir / "guardrails.json"
        self.config.write_text('{"push": "ask"}\n')
        self.config.chmod(0o444)
        self.pin = self.dir / "guardrails.sha256"
        digest = hashlib.sha256(self.config.read_bytes()).hexdigest()
        self.pin.write_text(f"{digest}  {self.config}\n")
        self.pin.chmod(0o444)
        self.env = {
            **os.environ,
            "PATH": f"{bindir}:{os.environ['PATH']}",
            "FAKE_DIR": str(self.dir),
            "WORKER_POLL": "0.05",
            "WORKER_KILL": str(bindir / "fake-kill"),
            "VIGILAR_STATE": str(self.dir / "seen"),
            "WORKER_GUARDRAILS_PIN": str(self.pin),
        }

    def run(self, script: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(script), *args], env=self.env, capture_output=True, text=True, timeout=30
        )

    def calls(self) -> list[list[str]]:
        lines = (self.dir / "calls.log").read_text().splitlines()
        return [json.loads(line) for line in lines if line]

    def sends(self) -> list[str]:
        return [c[c.index("--text") + 1] for c in self.calls() if c[:2] == ["terminal", "send"]]

    def set_state(self, **changes) -> None:
        state = json.loads((self.dir / "state.json").read_text())
        state.update(changes)
        (self.dir / "state.json").write_text(json.dumps(state))


def lanzar_args(fake: FakeEnv) -> list[str]:
    return ["--repo", "/work/repo", "--name", "42-demo", "--branch", "feat/42-demo",
            "--handoff", str(fake.handoff), "--issue", "42", "--timeout", "3", "--quiet", "0"]


class LanzarWorkerTest(unittest.TestCase):
    def test_creates_worktree_waits_for_setup_and_starts_pi_once(self) -> None:
        setup = terminal("term_1", "bash scripts/setup-worktree.sh", quiet=False)
        shell = terminal("term_1", "~/o/w/42-demo")
        pi = terminal("term_1", "π - 42-demo")
        fake = FakeEnv(self, {
            "created": {"path": WT, "branch": "refs/heads/feat/42-demo"},
            "terminal_lists": [[setup], [setup], [shell], [shell], [pi]],
        })
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        creates = [c for c in fake.calls() if c[:2] == ["worktree", "create"]]
        self.assertEqual(len(creates), 1)
        self.assertIn("--issue", creates[0])
        self.assertEqual(fake.sends(), [f"pi @{fake.handoff}"])
        self.assertIn("pi arrancó", result.stdout)
        # Nothing was sent while the setup terminal was busy.
        calls = fake.calls()
        first_send = next(i for i, c in enumerate(calls) if c[:2] == ["terminal", "send"])
        lists_before = [c for c in calls[:first_send] if c[:2] == ["terminal", "list"]]
        self.assertGreaterEqual(len(lists_before), 3)

    def test_reuses_existing_worktree(self) -> None:
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],
                               [terminal("term_1", "π - 42-demo")]],
        })
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse([c for c in fake.calls() if c[:2] == ["worktree", "create"]])
        self.assertEqual(fake.sends(), [f"pi @{fake.handoff}"])

    def test_fails_without_sending_when_pi_already_runs(self) -> None:
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[terminal("term_1", "π - 42-demo")]],
        })
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 3)
        self.assertIn("pi ya corre", result.stderr)
        self.assertEqual(fake.sends(), [])

    def test_fails_when_pi_does_not_start(self) -> None:
        shell = terminal("term_1", "~/o/w/42-demo")
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[shell]],
            "screens": {"term_1": ["fish: Unknown command: pi"]},
        })
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 4)
        self.assertIn("pi no arrancó", result.stderr)
        self.assertIn("Unknown command", result.stderr)
        self.assertEqual(fake.sends(), [f"pi @{fake.handoff}"])

    def test_fails_when_shell_never_gets_ready(self) -> None:
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[terminal("term_1", "bash setup", quiet=False)]],
        })
        args = lanzar_args(fake)
        args[args.index("--timeout") + 1] = "1"
        result = fake.run(LANZAR, *args)
        self.assertEqual(result.returncode, 4)
        self.assertIn("shell no quedó listo", result.stderr)
        self.assertEqual(fake.sends(), [])

    def test_rejects_missing_handoff(self) -> None:
        fake = FakeEnv(self, {})
        args = lanzar_args(fake)
        args[args.index("--handoff") + 1] = str(fake.dir / "no-existe.md")
        result = fake.run(LANZAR, *args)
        self.assertEqual(result.returncode, 2)
        self.assertIn("traspaso", result.stderr)
        self.assertEqual(fake.calls(), [])


    def creates(self, fake: FakeEnv) -> list[list[str]]:
        return [c for c in fake.calls() if c[:2] == ["worktree", "create"]]

    def new_worktree_state(self, **extra) -> dict:
        return {
            "created": {"path": WT, "branch": "refs/heads/feat/42-demo"},
            "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],
                               [terminal("term_1", "π - 42-demo")]],
            **extra,
        }

    def test_base_defaults_to_origin_develop_after_fetch(self) -> None:
        fake = FakeEnv(self, self.new_worktree_state(refs=["origin/main", "origin/develop"]))
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.creates(fake)[0]
        self.assertEqual(create[create.index("--base-branch") + 1], "origin/develop")
        calls = fake.calls()
        fetch = calls.index(["git", "-C", "/work/repo", "fetch", "-q", "origin"])
        self.assertLess(fetch, calls.index(create))

    def test_base_falls_back_to_remote_default_branch(self) -> None:
        fake = FakeEnv(self, self.new_worktree_state(refs=["origin/main"]))
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.creates(fake)[0]
        self.assertEqual(create[create.index("--base-branch") + 1], "origin/main")

    def test_explicit_base_is_passed_and_unknown_base_stops(self) -> None:
        fake = FakeEnv(self, self.new_worktree_state(refs=["origin/main", "origin/release"]))
        result = fake.run(LANZAR, *lanzar_args(fake), "--base", "origin/release")
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.creates(fake)[0]
        self.assertEqual(create[create.index("--base-branch") + 1], "origin/release")

        fake = FakeEnv(self, self.new_worktree_state())
        result = fake.run(LANZAR, *lanzar_args(fake), "--base", "origin/nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("la base no existe", result.stderr)
        self.assertEqual(self.creates(fake), [])


class GuardrailsTest(unittest.TestCase):
    def assert_blocked(self, fake: FakeEnv, message: str) -> None:
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 6, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertEqual(fake.calls(), [])

    def fake(self) -> FakeEnv:
        return FakeEnv(self, {"worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
                              "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],
                                                 [terminal("term_1", "π - 42-demo")]]})

    def test_check_alone_passes_with_pinned_read_only_config(self) -> None:
        fake = self.fake()
        result = fake.run(LANZAR, "--check-guardrails")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("guardrails ok", result.stdout)
        self.assertEqual(fake.calls(), [])
        self.assertNotIn(str(fake.config), " ".join(["--check-guardrails"]))

    def test_launch_stops_without_pin(self) -> None:
        fake = self.fake()
        del fake.env["WORKER_GUARDRAILS_PIN"]
        self.assert_blocked(fake, "falta el archivo de pin")

    def test_launch_stops_when_config_is_missing(self) -> None:
        fake = self.fake()
        fake.config.chmod(0o644)
        fake.config.unlink()
        self.assert_blocked(fake, "no existe la config")

    def test_launch_stops_when_config_is_group_writable(self) -> None:
        fake = self.fake()
        fake.config.chmod(0o664)
        self.assert_blocked(fake, "escribible por grupo u otros")

    def test_launch_stops_when_pin_file_is_writable_by_others(self) -> None:
        fake = self.fake()
        fake.pin.chmod(0o646)
        self.assert_blocked(fake, "escribible por grupo u otros")

    def test_launch_stops_on_sha256_mismatch(self) -> None:
        fake = self.fake()
        fake.config.chmod(0o644)
        fake.config.write_text('{"push": "allow"}\n')
        fake.config.chmod(0o444)
        self.assert_blocked(fake, "no coincide con el sha256")

    def test_pin_from_option_overrides_env(self) -> None:
        fake = self.fake()
        fake.env["WORKER_GUARDRAILS_PIN"] = str(fake.dir / "otro.sha256")
        result = fake.run(LANZAR, *lanzar_args(fake), "--guardrails-pin", str(fake.pin))
        self.assertEqual(result.returncode, 0, result.stderr)


class VigilarWorkersTest(unittest.TestCase):
    def state(self, screen: str, **extra) -> dict:
        return {
            "terminal_lists": [[terminal("term_1", "π - 42-demo"),
                                terminal("term_2", "~/o/w/otro", path="/work/wt/otro")]],
            "screens": {"term_1": [screen]},
            **extra,
        }

    def once(self, fake: FakeEnv) -> list[str]:
        result = fake.run(VIGILAR, "--once")
        self.assertEqual(result.returncode, 0, result.stderr)
        return [line for line in result.stdout.splitlines() if line]

    def test_reports_selector_once(self) -> None:
        for marker in ["↑↓ navigate", "enter select", "Type something."]:
            with self.subTest(marker=marker):
                fake = FakeEnv(self, self.state(f"Allow guarded git push?\n{marker}"))
                first = self.once(fake)
                self.assertEqual(len(first), 1, first)
                self.assertIn("selector", first[0])
                self.assertIn("term_1", first[0])
                self.assertIn("42-demo", first[0])
                self.assertEqual(self.once(fake), [])

    def real_state(self, selector: bool) -> dict:
        """Real `orca terminal list/read --json` shapes (tests/fixtures), paths anonymized."""
        listing = json.loads((FIXTURES / "orca-terminal-list.json").read_text())
        read = json.loads((FIXTURES / "orca-terminal-read.json").read_text())
        if selector:
            read["result"]["terminal"]["tail"][-4:-2] = [
                " Allow guarded git push?",
                " → Allow once",
                "   Deny",
            ]
        return {"raw_list": listing, "raw_read": read}

    def test_real_shapes_with_root_equal_to_worktree_path(self) -> None:
        state = self.real_state(selector=True)
        path = state["raw_list"]["result"]["terminals"][0]["worktreePath"]
        for root in [path, path + "/", os.path.dirname(path)]:
            with self.subTest(root=root):
                fake = FakeEnv(self, state)
                result = fake.run(VIGILAR, "--once", "--root", root)
                self.assertEqual(result.returncode, 0, result.stderr)
                events = result.stdout.splitlines()
                self.assertEqual(len(events), 1, events)
                self.assertIn("selector", events[0])
                self.assertIn("139-docs", events[0])
                self.assertIn("Allow guarded git push?", events[0])

    def test_real_shapes_without_selector_and_other_root(self) -> None:
        fake = FakeEnv(self, self.real_state(selector=False))
        self.assertEqual(fake.run(VIGILAR, "--once").stdout, "")
        fake = FakeEnv(self, self.real_state(selector=True))
        path = json.loads((FIXTURES / "orca-terminal-list.json").read_text())[
            "result"]["terminals"][0]["worktreePath"]
        self.assertEqual(fake.run(VIGILAR, "--once", "--root", path + "-otro").stdout, "")

    def test_ignores_plain_shell_terminals(self) -> None:
        fake = FakeEnv(self, self.state("trabajando…"))
        fake.set_state(screens={"term_1": ["trabajando…"], "term_2": ["enter select"]})
        self.assertEqual(self.once(fake), [])

    def test_reports_idle_worker_after_repeated_waiting(self) -> None:
        fake = FakeEnv(self, self.state("waiting for input"))
        fake.env["VIGILAR_IDLE_ROUNDS"] = "2"
        self.assertEqual(self.once(fake), [])
        second = self.once(fake)
        self.assertEqual(len(second), 1, second)
        self.assertIn("quieto", second[0])
        self.assertEqual(self.once(fake), [])

    def test_reports_high_load_once(self) -> None:
        fake = FakeEnv(self, self.state("trabajando…", load=[40, 35, 31.5]))
        events = self.once(fake)
        self.assertEqual(len(events), 1, events)
        self.assertIn("load15 31.5", events[0])
        self.assertEqual(self.once(fake), [])
        fake.set_state(load=[1, 1, 2])
        self.assertEqual(self.once(fake), [])
        fake.set_state(load=[40, 40, 33])
        self.assertEqual(len(self.once(fake)), 1)

    def test_kills_stress_process_of_a_worker_and_only_warns_otherwise(self) -> None:
        fake = FakeEnv(self, self.state("trabajando…", procs=[
            {"pid": 101, "command": "yes", "cwd": WT + "/src"},
            {"pid": 102, "command": "stress-ng --cpu 8", "cwd": "/srv/otro"},
            {"pid": 103, "command": "python3 app.py", "cwd": WT},
        ]))
        events = self.once(fake)
        self.assertEqual(len(events), 2, events)
        killed = [e for e in events if "101" in e]
        warned = [e for e in events if "102" in e]
        self.assertIn("matado", killed[0])
        self.assertIn("ajeno", warned[0])
        kills = [c for c in fake.calls() if c[0] == "kill"]
        self.assertEqual(kills, [["kill", "101"]])
        self.assertEqual([e for e in self.once(fake) if "102" in e], [])


class HandoffRulesTest(unittest.TestCase):
    def test_handoff_and_skill_forbid_rm_outside_worktree(self) -> None:
        skill = SCRIPTS.parent
        for doc in [skill / "SKILL.md", skill / "references" / "traspaso.md"]:
            with self.subTest(doc=doc.name):
                text = doc.read_text()
                self.assertIn("ruta absoluta fuera", text)
                self.assertIn("mktemp -d", text)
                self.assertIn(":?}", text)


if __name__ == "__main__":
    unittest.main()
