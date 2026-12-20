"""Tests for the worker scripts in skills/tarea-en-worktree/scripts/.

They run each script against a fake `orca`, `gh` and `git` (and fake `ps`, `lsof`,
`sysctl`, `kill`) placed first in PATH. The fake `gh` answers with the real shapes of
`gh project item-list/field-list/view --format json`, `gh issue view --json` and
`gh pr list --json` (tests/fixtures/gh-*.json, captured read-only and anonymized). Each fake reads a JSON state file and logs its calls.
tests/fixtures/orca-terminal-list-sessions.json is a real `orca terminal list --json`
(anonymized) with four pi sessions: the orchestrator in a main clone, one worker launched
by lanzar-worker, a human session and an orphaned main clone. lanzar-worker's registry of
launched worktrees lives in WORKER_STATE_DIR, inside each test's temporary directory.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import select
import stat
import subprocess
import tempfile
import textwrap
import time
import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "skills" / "tarea-en-worktree" / "scripts"
LANZAR = SCRIPTS / "lanzar-worker"
VIGILAR = SCRIPTS / "vigilar-workers"
EXTENSION = SCRIPTS.parent / "extensions" / "orca-worker-rules.ts"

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
    # lanzar-worker counts workers with a plain `terminal list`; default: none running.
    if cmd == ["terminal", "list"] and "--worktree" not in args and "raw_all_terminals" in state:
        print(json.dumps(state["raw_all_terminals"])); sys.exit()
    if cmd == ["terminal", "list"] and "--worktree" not in args and "all_terminals" in state:
        out({"terminals": state.get("all_terminals", [])}); sys.exit()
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
    if args[-3:] == ["remote", "get-url", "origin"]:
        print(state.get("origin_url", "https://github.com/acme/app.git")); sys.exit()
    if "symbolic-ref" in args:
        head = state.get("origin_head", "origin/main")
        sys.exit(1) if not head else print(head)
    """
)

# Fake gh: real-shape fixtures, overridable from state.json (items, issue, prs[repo],
# gh_fail, item_edit_fail); logs every call, with stdin for `issue comment`.
FAKE_GH = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json, os, pathlib, sys
    base = pathlib.Path(os.environ["FAKE_DIR"])
    fixtures = pathlib.Path(os.environ["FAKE_FIXTURES"])
    state = json.loads((base / "state.json").read_text())
    args = sys.argv[1:]
    entry = ["gh"] + args
    if args[:2] == ["issue", "comment"]:
        entry.append("stdin=" + sys.stdin.read())
    with open(base / "calls.log", "a") as log:
        log.write(json.dumps(entry) + "\\n")
    if state.get("gh_fail"):
        print("gh: HTTP 401", file=sys.stderr); sys.exit(1)
    def fixture(name):
        return json.loads((fixtures / name).read_text())
    cmd = args[:2]
    if cmd == ["repo", "view"]:
        print(json.dumps({"nameWithOwner": "acme/app"}))
    elif cmd == ["issue", "view"]:
        print(json.dumps(state.get("issue", fixture("gh-issue-view.json"))))
    elif cmd == ["project", "item-list"]:
        print(json.dumps(state.get("items", fixture("gh-project-item-list.json"))))
    elif cmd == ["project", "field-list"]:
        print(json.dumps(fixture("gh-project-field-list.json")))
    elif cmd == ["project", "view"]:
        print(json.dumps(fixture("gh-project-view.json")))
    elif cmd == ["pr", "list"]:
        repo = args[args.index("-R") + 1]
        print(json.dumps(state.get("prs", {}).get(repo, fixture("gh-pr-list.json"))))
    elif cmd == ["project", "item-edit"] and state.get("item_edit_fail"):
        print("gh: HTTP 502", file=sys.stderr); sys.exit(1)
    elif cmd in (["project", "item-edit"], ["issue", "comment"]):
        pass
    else:
        print("fake gh: unknown " + " ".join(args), file=sys.stderr); sys.exit(9)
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
    # Fake ritmo-de-trabajo/scripts/ritmo: the block is FAKE_BLOQUE whatever the clock;
    # logs its arguments and the RITMO_AHORA it received.
    "fake-ritmo": """\
        #!/usr/bin/env python3
        import json, os, pathlib, sys
        with open(pathlib.Path(os.environ["FAKE_DIR"]) / "calls.log", "a") as log:
            log.write(json.dumps(["ritmo"] + sys.argv[1:]
                                 + ["RITMO_AHORA=" + os.environ.get("RITMO_AHORA", "")]) + "\\n")
        bloque = os.environ["FAKE_BLOQUE"]
        print(bloque if sys.argv[1:] == ["--bloque"] else f"Ahora (falso): {bloque}\\nSiguiente: otro")
        """,
}

WT = "/work/wt/42-demo"
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"

# pi screens (real layout): a fresh session that lost the handoff (no cost yet, waiting
# for input) and one that processed it (working, cost above zero).
PI_NO_TURNS = (
    "─ waiting for input ─────────────────────────\n"
    "›   type, or / for commands\n"
    " feat/42-demo     claude-opus-5-5 · low · claude │ ctx ▱▱▱▱▱▱▱▱ 0% (1000k to compact)"
    " │ $0.000 sub │ usage 5h ▰▱▱▱▱▱▱▱ 10%"
)
PI_WORKING = (
    "─ ❁ exploring… ──────────────────────────────\n"
    "›   type, or / for commands\n"
    " feat/42-demo     claude-opus-5-5 · low · claude │ ctx ▰▱▱▱▱▱▱▱ 2% (980k to compact)"
    " │ $0.041 sub │ usage 5h ▰▱▱▱▱▱▱▱ 10%"
)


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
        fakes = {"orca": FAKE_ORCA, "git": FAKE_GIT, "gh": FAKE_GH, **{k: textwrap.dedent(v) for k, v in FAKE_SYS.items()}}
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
        self.agent_dir = self.dir / "pi-agent"
        self.extension = self.agent_dir / "extensions" / "orca-worker-rules.ts"
        self.extension.parent.mkdir(parents=True)
        self.extension.write_bytes(EXTENSION.read_bytes())
        self.extension.chmod(0o444)
        self.pin = self.dir / "guardrails.sha256"
        self.write_pin()
        self.env = {
            **os.environ,
            "PATH": f"{bindir}:{os.environ['PATH']}",
            "FAKE_DIR": str(self.dir),
            "WORKER_POLL": "0.05",
            "WORKER_KILL": str(bindir / "fake-kill"),
            "VIGILAR_STATE": str(self.dir / "seen"),
            "WORKER_GUARDRAILS_PIN": str(self.pin),
            "FAKE_FIXTURES": str(FIXTURES),
            "WORKER_PROJECT_OWNER": "acme",
            "WORKER_PROJECT_NUMBER": "4",
            "WORKER_QUEUE_REPOS": "acme/app,acme/other",
            "RITMO_AHORA": "10:00",
            "RITMO_TEST": "1",
            "WORKER_STATE_DIR": str(self.dir / "lanzar-worker-state"),
            "PI_CODING_AGENT_DIR": str(self.agent_dir),
            "WORKER_TMP_ROOT": str(self.dir / "cache"),
            "CUPO_IA_FILE": str(self.dir / "cupo-ia.json"),
        }
        self.env.pop("WORKER_RITMO", None)
        self.ritmo = bindir / "fake-ritmo"

    def write_pin(self, *, extension: bool = True) -> None:
        if self.pin.exists():
            self.pin.chmod(0o644)
        lines = [f"{hashlib.sha256(self.config.read_bytes()).hexdigest()}  {self.config}"]
        if extension:
            lines.append(f"{hashlib.sha256(self.extension.read_bytes()).hexdigest()}  {self.extension}")
        self.pin.write_text("".join(line + "\n" for line in lines))
        self.pin.chmod(0o444)

    def worker_tmp(self, name: str = "42-demo") -> pathlib.Path:
        return self.dir / "cache" / name / "tmp"

    def pi_line(self, name: str = "42-demo") -> str:
        return (f"env TMPDIR={self.worker_tmp(name)} PYTHONDONTWRITEBYTECODE=1 UV_NO_SYNC=1 "
                f"pi @{self.handoff}")

    def register(self, *paths: str) -> None:
        """Write lanzar-worker's registry of launched worktrees."""
        registry = pathlib.Path(self.env["WORKER_STATE_DIR"]) / "workers"
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text("".join(p + "\n" for p in paths))

    def registered(self) -> list[str]:
        registry = pathlib.Path(self.env["WORKER_STATE_DIR"]) / "workers"
        return registry.read_text().splitlines() if registry.exists() else []

    def run(self, script: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
        state = json.loads((self.dir / "state.json").read_text())
        if script == LANZAR and "all_terminals" not in state:
            self.set_state(all_terminals=[])  # worker count: none running
        if script == LANZAR and "screens" not in state:
            self.set_state(screens={h: [PI_WORKING] for h in ("term_1", "term_new")})
        return subprocess.run(
            [str(script), *args], env=self.env, capture_output=True, text=True, timeout=30
        )

    def calls(self) -> list[list[str]]:
        lines = (self.dir / "calls.log").read_text().splitlines()
        return [json.loads(line) for line in lines if line]

    def sends(self) -> list[str]:
        return [c[c.index("--text") + 1] for c in self.calls() if c[:2] == ["terminal", "send"]]

    def write_cupo(self, pct: int, minutos: int) -> None:
        """Write the usage file the cupo-ia extension keeps (fresh, window not renewed): `pct`
        used, renewing `minutos` after RITMO_AHORA (the next real time with that HH:MM)."""
        h, m = map(int, self.env["RITMO_AHORA"].split(":"))
        total = (h * 60 + m + minutos) % (24 * 60)
        now = datetime.now(ZoneInfo("Europe/Madrid"))
        renueva = now.replace(hour=total // 60, minute=total % 60, second=0, microsecond=0)
        if renueva.timestamp() <= time.time() + 120:
            renueva += timedelta(days=1)
        pathlib.Path(self.env["CUPO_IA_FILE"]).write_text(json.dumps(
            {"usado": pct / 100, "renueva": renueva.timestamp(), "actualizado": time.time()}))

    def set_state(self, **changes) -> None:
        state = json.loads((self.dir / "state.json").read_text())
        state.update(changes)
        (self.dir / "state.json").write_text(json.dumps(state))


def lanzar_args(fake: FakeEnv) -> list[str]:
    return ["--repo", "/work/repo", "--name", "42-demo", "--branch", "feat/42-demo",
            "--handoff", str(fake.handoff), "--issue", "42", "--timeout", "3", "--quiet", "0"]


class LanzarWorkerTest(unittest.TestCase):
    def test_protected_paths_authorization_reaches_pi(self) -> None:
        shell = terminal("term_1", "~/o/w/42-demo")
        pi = terminal("term_1", "π - 42-demo")
        fake = FakeEnv(self, {
            "created": {"path": WT, "branch": "refs/heads/feat/42-demo"},
            "terminal_lists": [[shell], [shell], [pi]],
        })
        fake.env["ORCA_PROTECTED_OK"] = ".github/workflows/ci.yml"
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(fake.sends(), ["env ORCA_PROTECTED_OK=.github/workflows/ci.yml " + fake.pi_line()[4:]])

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
        self.assertEqual(fake.sends(), [fake.pi_line()])
        self.assertIn("pi arrancó", result.stdout)
        # Nothing was sent while the setup terminal was busy.
        calls = fake.calls()
        first_send = next(i for i, c in enumerate(calls) if c[:2] == ["terminal", "send"])
        lists_before = [c for c in calls[:first_send] if c[:2] == ["terminal", "list"]]
        self.assertGreaterEqual(len(lists_before), 3)

    def test_reuses_existing_worktree(self) -> None:
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],  # pre-check
                               [terminal("term_1", "~/o/w/42-demo")],
                               [terminal("term_1", "π - 42-demo")]],
        })
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse([c for c in fake.calls() if c[:2] == ["worktree", "create"]])
        self.assertEqual(fake.sends(), [fake.pi_line()])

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
        self.assertEqual(fake.sends(), [fake.pi_line()])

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

    def test_creates_a_terminal_once_when_none_serves(self) -> None:
        # Real `orca terminal list` shape: the only terminal left is the quiet setup one.
        listing = json.loads((FIXTURES / "orca-terminal-list.json").read_text())
        setup = {**listing["result"]["terminals"][0], "handle": "term_1",
                 "worktreePath": WT, "title": "Configuración", "lastOutputAt": 0}
        shell = terminal("term_new", "~/o/w/42-demo")
        pi = terminal("term_new", "π - 42-demo")
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[setup], [setup], [setup], [setup, shell], [setup, pi]],
        })
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        creates = [c for c in fake.calls() if c[:2] == ["terminal", "create"]]
        self.assertEqual(len(creates), 1)
        sends = [c for c in fake.calls() if c[:2] == ["terminal", "send"]]
        self.assertEqual([c[c.index("--terminal") + 1] for c in sends], ["term_new"])

    def test_fails_when_pi_does_not_process_the_handoff(self) -> None:
        shell = terminal("term_1", "~/o/w/42-demo")
        pi = terminal("term_1", "π - 42-demo")
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[shell], [shell], [pi]],
            "screens": {"term_1": [PI_NO_TURNS]},
        })
        result = fake.run(LANZAR, *lanzar_args(fake), "--confirm", "1")
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertIn("no procesó el traspaso", result.stderr)
        self.assertIn(f'orca terminal send --terminal term_1 --text "@{fake.handoff}" --enter',
                      result.stderr)
        self.assertEqual(fake.sends(), [fake.pi_line()])
        self.assertNotIn("traspaso procesado", result.stdout)

    def test_confirms_the_handoff_was_processed(self) -> None:
        shell = terminal("term_1", "~/o/w/42-demo")
        pi = terminal("term_1", "π - 42-demo")
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[shell], [shell], [pi]],
            "screens": {"term_1": [PI_NO_TURNS, PI_NO_TURNS, PI_WORKING]},
        })
        result = fake.run(LANZAR, *lanzar_args(fake), "--confirm", "3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("traspaso procesado", result.stdout)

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

    def test_base_defaults_to_the_remote_default_branch_even_with_develop(self) -> None:
        # Trunk-based: a leftover origin/develop is never the default base.
        fake = FakeEnv(self, self.new_worktree_state(refs=["origin/main", "origin/develop"]))
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.creates(fake)[0]
        self.assertEqual(create[create.index("--base-branch") + 1], "origin/main")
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


class LaunchRefusalsTest(unittest.TestCase):
    """Rhythm refusals: nothing is fetched, created, sent, moved or commented."""

    def fake(self, **extra) -> FakeEnv:
        return FakeEnv(self, {
            "created": {"path": WT, "branch": "refs/heads/feat/42-demo"},
            "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],
                               [terminal("term_1", "π - 42-demo")]],
            **extra,
        })

    def items_with_etapa(self, etapa: str) -> dict:
        items = json.loads((FIXTURES / "gh-project-item-list.json").read_text())
        items["items"][0]["etapa"] = etapa
        return items

    def assert_refused(self, fake: FakeEnv, code: int, message: str, *extra: str) -> None:
        result = fake.run(LANZAR, *lanzar_args(fake), *extra)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertIn("--forzar", result.stderr)
        mutating = (["worktree", "create"], ["terminal", "send"], ["terminal", "create"])
        mutations = [c for c in fake.calls() if c[:2] in mutating or "fetch" in c or c[:3] in (
            ["gh", "project", "item-edit"], ["gh", "issue", "comment"])]
        self.assertEqual(mutations, [])

    def test_ready_issue_launches_and_moves_item_to_en_curso(self) -> None:
        fake = self.fake()
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        edits = [c for c in fake.calls() if c[:3] == ["gh", "project", "item-edit"]]
        self.assertEqual(len(edits), 1)
        edit = edits[0]
        self.assertEqual(edit[edit.index("--id") + 1], "PVTI_acmeItem42")
        self.assertEqual(edit[edit.index("--project-id") + 1], "PVT_acmeProject4")
        self.assertEqual(edit[edit.index("--field-id") + 1], "PVTSSF_acmeField13")
        self.assertEqual(edit[edit.index("--single-select-option-id") + 1], "opt132")
        calls = fake.calls()
        self.assertLess(next(i for i, c in enumerate(calls) if c[:2] == ["terminal", "send"]),
                        calls.index(edit))
        self.assertIn("En curso", result.stdout)

    def test_refuses_issue_not_ready(self) -> None:
        for etapa in ["Borrador", "En curso", "Hecho"]:
            with self.subTest(etapa=etapa):
                fake = self.fake(items=self.items_with_etapa(etapa))
                self.assert_refused(fake, 7, f"Etapa = {etapa}")

    def test_refuses_issue_missing_from_project_or_closed(self) -> None:
        fake = self.fake(items={"items": [], "totalCount": 0})
        self.assert_refused(fake, 7, "no está en el proyecto acme/4")
        issue = json.loads((FIXTURES / "gh-issue-view.json").read_text())
        issue["state"] = "CLOSED"
        self.assert_refused(self.fake(issue=issue), 7, "está cerrado")

    def test_issue_is_required_even_when_forced(self) -> None:
        for extra in [[], ["--forzar", "mantenimiento de CI con el OK del humano"]]:
            with self.subTest(extra=extra):
                fake = self.fake()
                args = lanzar_args(fake)
                del args[args.index("--issue"):args.index("--issue") + 2]
                result = fake.run(LANZAR, *args, *extra)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("falta --issue", result.stderr)
                self.assertEqual(fake.calls(), [])
                self.assertEqual(fake.registered(), [])

    def test_refuses_outside_development_block(self) -> None:
        for ahora in ["09:44", "15:30", "17:00", "23:10"]:
            with self.subTest(ahora=ahora):
                fake = self.fake()
                fake.env["RITMO_AHORA"] = ahora
                self.assert_refused(fake, 8, "fuera del bloque de desarrollo")
        for ahora in ["09:45", "15:29"]:
            with self.subTest(ahora=ahora):
                fake = self.fake()
                fake.env["RITMO_AHORA"] = ahora
                self.assertEqual(fake.run(LANZAR, *lanzar_args(fake)).returncode, 0)

    def pr(self, n: int, draft: bool = False) -> dict:
        prs = json.loads((FIXTURES / "gh-pr-list.json").read_text())
        return {**prs[0], "number": n, "isDraft": draft}

    def test_refuses_when_review_queue_has_five_non_draft_prs(self) -> None:
        fake = self.fake(prs={"acme/app": [self.pr(1), self.pr(2), self.pr(3)],
                              "acme/other": [self.pr(4), self.pr(5)]})
        self.assert_refused(fake, 9, "5 PRs esperan revisión")
        repos = [c[c.index("-R") + 1] for c in fake.calls() if c[:3] == ["gh", "pr", "list"]]
        self.assertEqual(repos, ["acme/app", "acme/other"])

    def test_drafts_do_not_count_in_the_queue(self) -> None:
        fake = self.fake(prs={"acme/app": [self.pr(1), self.pr(2), self.pr(3, draft=True)],
                              "acme/other": [self.pr(4), self.pr(5, draft=True)]})
        self.assertEqual(fake.run(LANZAR, *lanzar_args(fake)).returncode, 0)

    def test_queue_repos_default_to_the_launch_repo(self) -> None:
        fake = self.fake()
        del fake.env["WORKER_QUEUE_REPOS"]
        self.assertEqual(fake.run(LANZAR, *lanzar_args(fake)).returncode, 0)
        repos = [c[c.index("-R") + 1] for c in fake.calls() if c[:3] == ["gh", "pr", "list"]]
        self.assertEqual(repos, ["acme/app"])

    def test_bot_prs_do_not_count_in_the_queue(self) -> None:
        prs = json.loads((FIXTURES / "gh-pr-list.json").read_text())
        bot = {**prs[1], "isDraft": False}
        fake = self.fake(prs={"acme/app": [self.pr(1), self.pr(2), {**bot, "number": 3}],
                              "acme/other": [self.pr(4), {**bot, "number": 5}]})
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_refuses_fourth_worker(self) -> None:
        pis = [terminal(f"term_{i}", f"π - w{i}", path=f"/work/wt/w{i}") for i in range(3)]
        fake = self.fake(all_terminals=pis + [terminal("term_9", "~/o/w/x")])
        fake.register(*(t["worktreePath"] for t in pis))
        self.assert_refused(fake, 10, "ya corren 3 workers")
        fake = self.fake(all_terminals=pis[:2])
        fake.register(*(t["worktreePath"] for t in pis))
        self.assertEqual(fake.run(LANZAR, *lanzar_args(fake)).returncode, 0)

    def sessions(self) -> dict:
        return json.loads((FIXTURES / "orca-terminal-list-sessions.json").read_text())

    def test_counts_only_workers_it_launched_in_real_sessions(self) -> None:
        listing = self.sessions()
        terms = listing["result"]["terminals"]
        self.assertEqual(sum("π" in t["title"] for t in terms), 4)
        worker = terms[1]["worktreePath"]
        orphaned = next(t["worktreePath"] for t in terms if t["orphaned"])
        fake = self.fake(raw_all_terminals=listing)
        fake.register(worker, orphaned)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("workers lanzados corriendo: 1 (máximo 3)", result.stdout)
        # Nothing registered: the orchestrator, the human and the orphan are not workers.
        fake = self.fake(raw_all_terminals=listing)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("workers lanzados corriendo: 0 (máximo 3)", result.stdout)

    def test_refuses_with_three_launched_workers_in_real_sessions(self) -> None:
        listing = self.sessions()
        worker = listing["result"]["terminals"][1]
        for i in (2, 3):
            listing["result"]["terminals"].append(
                {**worker, "handle": f"term_w{i}", "worktreePath": f"/work/wt/w{i}"})
        fake = self.fake(raw_all_terminals=listing)
        fake.register(worker["worktreePath"], "/work/wt/w2", "/work/wt/w3")
        self.assert_refused(fake, 10, "ya corren 3 workers")

    def test_launch_registers_the_worktree_once(self) -> None:
        fake = self.fake()
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(fake.registered(), [WT])
        fake = self.fake()
        fake.register("/work/wt/otro", WT)
        self.assertEqual(fake.run(LANZAR, *lanzar_args(fake)).returncode, 0)
        self.assertEqual(fake.registered(), ["/work/wt/otro", WT])

    def test_refusal_registers_nothing(self) -> None:
        fake = self.fake(items=self.items_with_etapa("Borrador"))
        self.assert_refused(fake, 7, "Etapa = Borrador")
        self.assertEqual(fake.registered(), [])

    def test_failing_to_move_the_card_only_warns(self) -> None:
        fake = self.fake(item_edit_fail=True)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("pi arrancó", result.stdout)
        self.assertIn("aviso: no se pudo mover PVTI_acmeItem42 a En curso", result.stderr)
        self.assertIn("a mano", result.stderr)
        self.assertEqual(fake.sends(), [fake.pi_line()])

    def test_block_comes_from_the_ritmo_script(self) -> None:
        fake = self.fake()
        fake.env.update(WORKER_RITMO=str(fake.ritmo), FAKE_BLOQUE="desarrollo", RITMO_AHORA="20:00")
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        ritmo_calls = [c for c in fake.calls() if c[:1] == ["ritmo"]]
        self.assertIn(["ritmo", "--bloque", "RITMO_AHORA=20:00"], ritmo_calls)

        fake = self.fake()
        fake.env.update(FAKE_BLOQUE="definir", RITMO_AHORA="10:00")
        fake.env["WORKER_RITMO"] = "/nonexistent/ritmo"
        self.assert_refused(fake, 8, "Ahora (falso): definir", "--ritmo", str(fake.ritmo))

    def test_missing_ritmo_stops_before_anything(self) -> None:
        for how in ["env", "option", "not executable"]:
            with self.subTest(how=how):
                fake = self.fake()
                args = lanzar_args(fake)
                if how == "env":
                    fake.env["WORKER_RITMO"] = str(fake.dir / "no-ritmo")
                elif how == "option":
                    args += ["--ritmo", str(fake.dir / "no-ritmo")]
                else:
                    fake.handoff.chmod(0o644)
                    fake.env["WORKER_RITMO"] = str(fake.handoff)
                result = fake.run(LANZAR, *args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("WORKER_RITMO", result.stderr)
                self.assertEqual(fake.calls(), [])
        fake = self.fake()
        fake.env["WORKER_RITMO"] = str(fake.dir / "no-ritmo")
        self.assertEqual(fake.run(LANZAR, "--check-guardrails").returncode, 0)

    def test_forzar_launches_and_comments_reason_on_issue(self) -> None:
        fake = self.fake(items=self.items_with_etapa("Borrador"))
        fake.env["RITMO_AHORA"] = "17:00"
        result = fake.run(LANZAR, *lanzar_args(fake), "--forzar", "el humano lo pidió hoy")
        self.assertEqual(result.returncode, 0, result.stderr)
        comments = [c for c in fake.calls() if c[:3] == ["gh", "issue", "comment"]]
        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0][3:6], ["42", "-R", "acme/app"])
        body = comments[0][-1]
        self.assertIn("el humano lo pidió hoy", body)
        self.assertIn("Etapa = Borrador", body)
        self.assertIn("fuera del bloque de desarrollo", body)
        calls = fake.calls()
        self.assertLess(calls.index(comments[0]),
                        next(i for i, c in enumerate(calls) if c[:2] == ["worktree", "create"]))

    def running(self, fake: FakeEnv, n: int) -> None:
        """Make `n` launched workers run (pi terminals in registered worktrees)."""
        pis = [terminal(f"term_{i}", f"π - w{i}", path=f"/work/wt/w{i}") for i in range(n)]
        fake.set_state(all_terminals=pis)
        fake.register(*(t["worktreePath"] for t in pis))

    def test_usage_sets_how_many_workers_may_run(self) -> None:
        # (pct used, minutes to the 5-hour reset, allowed workers)
        cases = [
            (40, 150, 3),  # projection 80%
            (50, 150, 3),  # projection exactly 100%
            (90, 10, 3),   # projection 93%: high but the reset is near
            (60, 300, 3),  # window just started: projection = pct
            (55, 150, 2),  # projection 110%
            (70, 150, 1),  # projection 140%
            (88, 135, 1),  # projection 160%: the formula gives 0, never less than 1
            (80, 200, 1),  # 80% no longer stops the launch
            (95, 30, 1),   # 95% with 30 minutes left still launches
        ]
        for pct, minutos, allowed in cases:
            with self.subTest(pct=pct, minutos=minutos):
                fake = self.fake()
                fake.write_cupo(pct, minutos)
                result = fake.run(LANZAR, *lanzar_args(fake))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"workers lanzados corriendo: 0 (máximo {allowed})\n", result.stdout)
                self.assertNotIn("cupo", result.stderr)

    def test_launches_while_fewer_workers_run_than_allowed(self) -> None:
        fake = self.fake()
        fake.write_cupo(55, 150)
        self.running(fake, 1)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("workers lanzados corriendo: 1 (máximo 2)\n", result.stdout)

    def test_refuses_when_running_workers_reach_the_allowed_count(self) -> None:
        cases = [
            (88, 135, 2, "cupo de IA 88% (proyección 160% a la renovación en 135 min): "
                         "máximo 1 worker en paralelo; corriendo 2"),
            (70, 150, 1, "cupo de IA 70% (proyección 140% a la renovación en 150 min): "
                         "máximo 1 worker en paralelo; corriendo 1"),
            (55, 150, 2, "cupo de IA 55% (proyección 110% a la renovación en 150 min): "
                         "máximo 2 workers en paralelo; corriendo 2"),
            (40, 150, 3, "cupo de IA 40% (proyección 80% a la renovación en 150 min): "
                         "máximo 3 workers en paralelo; corriendo 3"),
        ]
        for pct, minutos, n, message in cases:
            with self.subTest(pct=pct, running=n):
                fake = self.fake()
                fake.write_cupo(pct, minutos)
                self.running(fake, n)
                self.assert_refused(fake, 10, f"- {message}\n")
                self.assertEqual(fake.registered(), [f"/work/wt/w{i}" for i in range(n)])

    def test_stops_at_95_percent_with_more_than_30_minutes_left(self) -> None:
        for pct, minutos in [(95, 31), (99, 200)]:
            with self.subTest(pct=pct, minutos=minutos):
                fake = self.fake()
                fake.write_cupo(pct, minutos)
                self.assert_refused(
                    fake, 11, f"- cupo de IA al {pct}% de la ventana de 5 h y faltan {minutos} min "
                              "para renovarse (frena con 95% o más y más de 30 min)\n")
                self.assertEqual(fake.registered(), [])

    def test_unknown_usage_warns_and_allows_three(self) -> None:
        fake = self.fake()  # no usage file
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("aviso: cupo de IA desconocido", result.stderr)
        self.assertIn("workers lanzados corriendo: 0 (máximo 3)\n", result.stdout)
        fake = self.fake()
        self.running(fake, 2)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("workers lanzados corriendo: 2 (máximo 3)\n", result.stdout)

    def test_forzar_overrides_the_usage_refusals(self) -> None:
        fake = self.fake()
        fake.write_cupo(97, 120)
        result = fake.run(LANZAR, *lanzar_args(fake), "--forzar", "urgente, lo pidió el humano")
        self.assertEqual(result.returncode, 0, result.stderr)
        body = next(c for c in fake.calls() if c[:3] == ["gh", "issue", "comment"])[-1]
        self.assertIn("cupo de IA al 97%", body)
        fake = self.fake()
        fake.write_cupo(88, 135)
        self.running(fake, 1)
        result = fake.run(LANZAR, *lanzar_args(fake), "--forzar", "urgente, lo pidió el humano")
        self.assertEqual(result.returncode, 0, result.stderr)
        body = next(c for c in fake.calls() if c[:3] == ["gh", "issue", "comment"])[-1]
        self.assertIn("máximo 1 worker en paralelo; corriendo 1", body)

    def test_forzar_needs_a_reason(self) -> None:
        fake = self.fake()
        result = fake.run(LANZAR, *lanzar_args(fake), "--forzar", " ")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("motivo", result.stderr)
        self.assertEqual(fake.calls(), [])

    def test_missing_project_config_and_gh_failure(self) -> None:
        fake = self.fake()
        del fake.env["WORKER_PROJECT_NUMBER"]
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("WORKER_PROJECT_NUMBER", result.stderr)
        fake = self.fake(gh_fail=True)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertFalse([c for c in fake.calls() if c[:2] == ["worktree", "create"]])

    def test_check_guardrails_ignores_project_config(self) -> None:
        fake = self.fake()
        for k in ("WORKER_PROJECT_OWNER", "WORKER_PROJECT_NUMBER", "WORKER_QUEUE_REPOS"):
            del fake.env[k]
        fake.env["RITMO_AHORA"] = "23:00"
        result = fake.run(LANZAR, "--check-guardrails")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse([c for c in fake.calls() if c[:1] == ["gh"]])

    def test_guardrails_fail_before_any_gh_call(self) -> None:
        fake = self.fake(items=self.items_with_etapa("Borrador"))
        fake.pin.chmod(0o600)
        fake.pin.write_text("0" * 64 + "  /nonexistent\n")
        self.assertEqual(fake.run(LANZAR, *lanzar_args(fake)).returncode, 6)
        self.assertFalse([c for c in fake.calls() if c[:1] == ["gh"]])

    def test_first_refusal_code_wins_and_all_are_listed(self) -> None:
        pis = [terminal(f"t{i}", "π", path=f"/work/wt/w{i}") for i in range(3)]
        fake = self.fake(items=self.items_with_etapa("Borrador"), all_terminals=pis)
        fake.register(*(t["worktreePath"] for t in pis))
        fake.env["RITMO_AHORA"] = "20:00"
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 7, result.stderr)
        for reason in ["Etapa = Borrador", "fuera del bloque", "ya corren 3 workers"]:
            self.assertIn(reason, result.stderr)


class GuardrailsTest(unittest.TestCase):
    def assert_blocked(self, fake: FakeEnv, message: str) -> None:
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 6, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertEqual(fake.calls(), [])

    def fake(self) -> FakeEnv:
        return FakeEnv(self, {"worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
                              "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],
                                                 [terminal("term_1", "~/o/w/42-demo")],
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

    def test_launch_stops_when_extension_is_not_pinned(self) -> None:
        fake = self.fake()
        fake.write_pin(extension=False)
        self.assert_blocked(fake, "falta en el pin la extensión orca-worker-rules")

    def test_check_stops_when_extension_is_not_installed(self) -> None:
        fake = self.fake()
        fake.extension.chmod(0o644)
        fake.extension.unlink()
        result = fake.run(LANZAR, "--check-guardrails")
        self.assertEqual(result.returncode, 6, result.stderr)
        self.assertIn("no existe la extensión orca-worker-rules", result.stderr)
        self.assertNotIn("guardrails ok", result.stdout)

    def test_launch_stops_when_extension_was_changed(self) -> None:
        fake = self.fake()
        fake.extension.chmod(0o644)
        fake.extension.write_text("export default function () {}\n")
        fake.extension.chmod(0o444)
        self.assert_blocked(fake, "la extensión orca-worker-rules no coincide con el sha256")

    def test_launch_stops_when_extension_is_group_writable(self) -> None:
        fake = self.fake()
        fake.extension.chmod(0o664)
        self.assert_blocked(fake, "escribible por grupo u otros")

    def test_pin_from_option_overrides_env(self) -> None:
        fake = self.fake()
        fake.env["WORKER_GUARDRAILS_PIN"] = str(fake.dir / "otro.sha256")
        result = fake.run(LANZAR, *lanzar_args(fake), "--guardrails-pin", str(fake.pin))
        self.assertEqual(result.returncode, 0, result.stderr)


class WorkerEnvironmentTest(unittest.TestCase):
    def fake(self) -> FakeEnv:
        return GuardrailsTest.fake(self)  # type: ignore[arg-type]

    def test_pi_starts_with_its_own_tmpdir_and_no_implicit_syncs(self) -> None:
        fake = self.fake()
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(fake.sends(), [fake.pi_line()])
        self.assertTrue(fake.worker_tmp().is_dir())
        self.assertFalse(str(fake.worker_tmp()).startswith("/work/repo"))

    def test_name_that_escapes_the_tmp_root_is_refused(self) -> None:
        fake = self.fake()
        args = lanzar_args(fake)
        args[args.index("--name") + 1] = "../x"
        result = fake.run(LANZAR, *args)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("--name", result.stderr)
        self.assertEqual(fake.sends(), [])

    def test_tmp_root_with_shell_characters_is_refused(self) -> None:
        fake = self.fake()
        fake.env["WORKER_TMP_ROOT"] = str(fake.dir / "a b")
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("WORKER_TMP_ROOT", result.stderr)
        self.assertEqual(fake.sends(), [])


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

    def test_first_event_reaches_a_pipe_while_it_keeps_running(self) -> None:
        fake = FakeEnv(self, self.state("Allow guarded git push?\nenter select"))
        env = {k: v for k, v in fake.env.items() if k != "PYTHONUNBUFFERED"}
        proc = subprocess.Popen([str(VIGILAR), "--interval", "60"], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        ready, _, _ = select.select([proc.stdout], [], [], 10)
        self.assertTrue(ready, "no event reached the pipe in 10 s")
        self.assertIn("selector", proc.stdout.readline())
        self.assertIsNone(proc.poll())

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


class RelaunchAndClockTest(unittest.TestCase):
    def test_relaunch_of_a_running_worker_answers_3_before_the_hour(self) -> None:
        fake = FakeEnv(self, {
            "worktrees": [{"path": WT, "branch": "refs/heads/feat/42-demo"}],
            "terminal_lists": [[terminal("term_1", "π - 42-demo")]],
        })
        fake.env["RITMO_AHORA"] = "20:00"
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("pi ya corre", result.stderr)
        self.assertNotIn("fuera del bloque", result.stderr)
        self.assertEqual(fake.sends(), [])
        self.assertFalse([c for c in fake.calls() if c[:1] == ["gh"]])

    def test_ritmo_ahora_is_ignored_outside_tests(self) -> None:
        fake = FakeEnv(self, {
            "created": {"path": WT, "branch": "refs/heads/feat/42-demo"},
            "terminal_lists": [[terminal("term_1", "~/o/w/42-demo")],
                               [terminal("term_1", "π - 42-demo")]],
        })
        del fake.env["RITMO_TEST"]
        fake.env["RITMO_AHORA"] = "25:99"  # a read value would make ritmo fail (exit 5)
        result = fake.run(LANZAR, *lanzar_args(fake))
        self.assertIn(result.returncode, (0, 8), result.stderr)
        self.assertNotIn("RITMO_AHORA", result.stderr)


class HandoffRulesTest(unittest.TestCase):
    def test_handoff_and_skill_forbid_rm_outside_worktree(self) -> None:
        skill = SCRIPTS.parent
        for doc in [skill / "SKILL.md", skill / "references" / "traspaso.md"]:
            with self.subTest(doc=doc.name):
                text = doc.read_text()
                self.assertIn("ruta absoluta fuera", text)
                self.assertIn("mktemp -d", text)
                self.assertIn(":?}", text)

    def test_every_doc_states_the_two_lanes(self) -> None:
        # Lean retro 2026-12-15: small low-risk work needs no issue; every worker does.
        skills = SCRIPTS.parent.parent
        refs = skills / "estandar-proyecto" / "references"
        skill = " ".join((SCRIPTS.parent / "SKILL.md").read_text().split())
        for phrase in ["**Rápido**", "**Completo**", "En duda entre los dos, el completo.",
                       "**Sin issue no hay worker.**", "## Carril rápido", "**Lean primero.**"]:
            self.assertIn(phrase, skill)
        entrega = " ".join((refs / "entrega.md").read_text().split())
        self.assertIn("el PR del carril rápido (sin alto riesgo, cabe en una sesión) no necesita issue", entrega)
        self.assertNotIn("Todo PR tiene su issue", entrega)
        tarea = " ".join((refs / "tarea-desde-issue.md").read_text().split())
        self.assertIn("**Carril completo: sin issue no hay trabajo.**", tarea)
        ritmo = " ".join((skills / "ritmo-de-trabajo" / "SKILL.md").read_text().split())
        self.assertIn("## Objetivo de valor semanal", ritmo)
        self.assertIn("Vale para el carril completo", ritmo)

    def test_trunk_based_and_operations_runbooks(self) -> None:
        skills = SCRIPTS.parent.parent
        std = " ".join((skills / "estandar-proyecto" / "SKILL.md").read_text().split())
        self.assertIn("trunk-based, sin `develop` ni PRs de sincronización", std)
        self.assertIn("**Lo operativo vive en el repo.**", std)
        self.assertNotIn("--base develop", std)
        estructura = (skills / "estandar-proyecto" / "references" / "estructura.md").read_text()
        self.assertIn("| `docs/operacion/` |", estructura)
        self.assertNotIn("origin/develop", (SCRIPTS.parent / "SKILL.md").read_text())

    def test_question_lane_replaces_waiting_for_the_human(self) -> None:
        skill = SCRIPTS.parent
        for doc in [skill / "SKILL.md", skill / "references" / "traspaso.md"]:
            with self.subTest(doc=doc.name):
                text = doc.read_text()
                self.assertIn("duda-producto", text)
                self.assertIn("ritmo-de-trabajo", text)
                self.assertNotIn("pará esa parte y preguntame", text)
                self.assertNotIn("decisión que sólo el humano puede tomar", text)

    def test_skill_drops_per_merge_and_per_launch_approvals(self) -> None:
        text = (SCRIPTS.parent / "SKILL.md").read_text()
        for gone in ["Tres aprobaciones", "Segunda aprobación", "Tercera aprobación",
                     "Merge sólo con aprobación", "3 o 4 workers"]:
            self.assertNotIn(gone, text)
        self.assertIn("Como mucho 3 workers", text)
        self.assertIn("--forzar", text)

    def test_docs_require_an_issue_and_one_source_of_block_times(self) -> None:
        skills = SCRIPTS.parent.parent
        docs = [SCRIPTS.parent / "SKILL.md", skills / "ritmo-de-trabajo" / "SKILL.md",
                skills / "ritmo-de-trabajo" / "references" / "reporte-diario.md"]
        for doc in docs:
            with self.subTest(doc=str(doc.relative_to(skills))):
                text = doc.read_text()
                for gone in ["puede ir sin\n  issue", "puede ir sin issue", "sin issue)",
                             "Sin `--issue` no hay dónde", "sin issue, mantenimiento"]:
                    self.assertNotIn(gone, text)
        skill = (SCRIPTS.parent / "SKILL.md").read_text()
        self.assertIn("WORKER_RITMO", skill)
        self.assertIn("WORKER_STATE_DIR", skill)
        self.assertNotIn("09:45", LANZAR.read_text())


class RetroRulesTest(unittest.TestCase):
    """Rules from the 2026-12-11 retrospective (#38), each in one place."""

    SKILLS = SCRIPTS.parent.parent

    def flat(self, path: pathlib.Path) -> str:
        return " ".join(path.read_text().split())

    def test_main_is_the_default_branch_and_the_audit_checks_it(self) -> None:
        skill = self.flat(self.SKILLS / "estandar-proyecto" / "SKILL.md")
        self.assertIn("La rama por defecto de GitHub es `main` en todos los repos", skill)
        self.assertIn("`target-branch: main`", skill)
        self.assertIn("`--base`", skill)
        self.assertIn("Rama por defecto", skill)

    def test_approval_changes_walk_the_normal_flow_first(self) -> None:
        text = self.flat(self.SKILLS / "tarea-en-worktree" / "SKILL.md")
        self.assertIn("**Cambios en aprobaciones o firmas: primero el flujo normal.**", text)
        self.assertIn("aprobar, avanzar de fase, rechazar y rehacer", text)
        self.assertIn("con un ejemplo", text)

    def test_how_the_orchestrator_asks_the_owner(self) -> None:
        text = self.flat(self.SKILLS / "ritmo-de-trabajo" / "SKILL.md")
        self.assertIn("## Cómo preguntarle al owner", text)
        self.assertIn("Una decisión por mensaje", text)
        self.assertIn("ejemplo concreto", text)
        self.assertIn('"para" o "explicame"', text)
        self.assertIn("sin preguntar nada", text)

    def test_security_issues_carry_invariants_not_tests(self) -> None:
        text = self.flat(self.SKILLS / "ritmo-de-trabajo" / "references" / "checklist-ready.md")
        self.assertIn("**Invariantes** si toca seguridad", text)
        self.assertIn("No se escriben como tests", text)
        self.assertNotIn("Lista de ataques", text)

    def test_issues_are_one_value_outcome_within_an_appetite(self) -> None:
        text = self.flat(self.SKILLS / "ritmo-de-trabajo" / "references" / "partir-tareas.md")
        self.assertIn("**Un issue es un resultado de valor**", text)
        self.assertIn("**Apetito, no estimación:**", text)
        self.assertIn("Los tests no cuentan para partir.", text)
        self.assertNotIn("Dónde tocar", text)
        self.assertNotIn("Ataques como tests", text)

    def test_ready_issues_carry_a_priority_and_launch_without_asking(self) -> None:
        ritmo = self.SKILLS / "ritmo-de-trabajo"
        text = self.flat(ritmo / "SKILL.md")
        for rule in ["`Prioridad` (Alta, Media o Baja)", "lanza sin preguntar",
                     "Alta > Media > Baja", "dos issues que editan el mismo archivo",
                     "empate real", "no lo lanza hasta que la tenga"]:
            self.assertIn(rule, text)
        self.assertIn("**Prioridad:**", self.flat(ritmo / "references" / "checklist-ready.md"))

    def test_relaunch_for_corrections_forces_only_refusal_7(self) -> None:
        skill = self.flat(self.SKILLS / "tarea-en-worktree" / "SKILL.md")
        for rule in ['`--forzar "<motivo>"`', "sin volver a preguntar",
                     "ya aprobó la ruta de corrección de ese PR", "la única negativa es la 7"]:
            self.assertIn(rule, skill)
        handoff = self.flat(self.SKILLS / "tarea-en-worktree" / "references" / "traspaso.md")
        self.assertIn("## Traspaso de corrección", handoff)
        self.assertIn("copiados tal cual", handoff)
        self.assertIn("Tests de regresión que agregás", handoff)


if __name__ == "__main__":
    unittest.main()
