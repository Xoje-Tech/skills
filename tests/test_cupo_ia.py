"""Tests for skills/ritmo-de-trabajo/extensions/cupo-ia.ts.

Each case feeds response headers to the extension's after_provider_response handler in Node
(tests/fixtures/cupo_harness.mjs) and reads the file it writes, then checks that `ritmo`
reads that same file.

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXTENSION = ROOT / "skills" / "ritmo-de-trabajo" / "extensions" / "cupo-ia.ts"
HARNESS = ROOT / "tests" / "fixtures" / "cupo_harness.mjs"
RITMO = ROOT / "skills" / "ritmo-de-trabajo" / "scripts" / "ritmo"
PREFIX = "anthropic-ratelimit-unified-5h-"


class CupoIaExtensionTest(unittest.TestCase):
    def setUp(self) -> None:
        # No skip without node: a missing runner must fail, not hide these tests.
        assert shutil.which("node"), "los tests de cupo-ia necesitan node (22.18+ o 23.6+)"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = pathlib.Path(tmp.name) / "sub" / "cupo-ia.json"
        self.env = {**os.environ, "CUPO_IA_FILE": str(self.file)}

    def feed(self, *headers: dict) -> None:
        cases = [{"headers": h} for h in headers]
        result = subprocess.run(["node", str(HARNESS)], input=json.dumps({"extension": str(EXTENSION), "cases": cases}),
                                env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_writes_usage_from_the_headers(self) -> None:
        reset = int(time.time()) + 3600
        before = int(time.time())
        self.feed({f"{PREFIX}utilization": "0.42", f"{PREFIX}reset": str(reset), "x-other": "1"})
        data = json.loads(self.file.read_text())
        self.assertEqual(data["usado"], 0.42)
        self.assertEqual(data["renueva"], reset)
        self.assertGreaterEqual(data["actualizado"], before)
        self.assertEqual(sorted(data), ["actualizado", "renueva", "usado"])
        ritmo = subprocess.run([str(RITMO), "--cupo"], env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(ritmo.stdout, "42\n")

    def test_response_without_usage_keeps_the_last_value(self) -> None:
        reset = int(time.time()) + 3600
        self.feed({f"{PREFIX}utilization": "0.5", f"{PREFIX}reset": str(reset)},
                  {"content-type": "text/event-stream"},
                  {f"{PREFIX}utilization": "nada", f"{PREFIX}reset": str(reset)})
        self.assertEqual(json.loads(self.file.read_text())["usado"], 0.5)

    def test_no_headers_writes_nothing(self) -> None:
        self.feed({})
        self.assertFalse(self.file.exists())


if __name__ == "__main__":
    unittest.main()
