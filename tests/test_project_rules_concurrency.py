"""Exercise generated concurrency gates against fresh synthetic projects."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skills/ai-kit-project-rules/scripts"))
import area_testing


class ConcurrencyGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="concurrency-gate-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(
            os.environ, HOME=self.tmp.name, AI_KIT_REFUSE_REAL_HOME="1", PYTHONDONTWRITEBYTECODE="1"
        )

    def generate(self, kind="api"):
        for item in area_testing.propose(self.root, kind=kind)["proposals"]:
            path = self.root / item["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(item["content"], encoding="utf-8")
        (self.root / "Makefile").write_text("include .aikit/testing.mk\n", encoding="utf-8")

    def template(self, body):
        (self.root / ".aikit/testing/test_concurrency.py").write_text(
            "# IMPLEMENTED\n" + body, encoding="utf-8"
        )

    def check_both(self, success):
        for command in (
            [sys.executable, ".aikit/testing/check-testing"],
            ["make", "test-integration"],
        ):
            with self.subTest(command=command):
                result = subprocess.run(
                    command,
                    cwd=self.root,
                    env=self.env,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_implemented_but_skipped_empty_failing_or_expected_failure_is_rejected(self):
        self.generate()
        for body in (
            "import unittest\nclass T(unittest.TestCase):\n"
            " def test_x(self): self.skipTest('skip')\n",
            "import unittest\n",
            "import unittest\nclass T(unittest.TestCase):\n def test_x(self): self.fail()\n",
            "import unittest\nclass T(unittest.TestCase):\n @unittest.expectedFailure\n"
            " def test_x(self): self.fail()\n",
            "import unittest\nclass T(unittest.TestCase):\n def test_ok(self): pass\n"
            " def test_skip(self): self.skipTest('skip')\n",
            "raise SystemExit(0)\n",
            "import unittest\nclass T(unittest.TestCase):\n"
            " def test_x(self): raise SystemExit(0)\n",
            "import unittest\nclass T(unittest.TestCase):\n"
            " def test_x(self): raise RuntimeError()\n",
        ):
            with self.subTest(body=body):
                self.template(body)
                self.check_both(False)

    def test_real_concurrent_sqlite_updates_and_broken_operation(self):
        self.generate()
        body = """import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

class SharedState(unittest.TestCase):
    def test_updates(self):
        with tempfile.TemporaryDirectory() as folder:
            db = str(Path(folder) / "counter.db")
            with sqlite3.connect(db) as connection:
                connection.execute("create table counter (value integer)")
                connection.execute("insert into counter values (0)")
            barrier = threading.Barrier(2, timeout=5)
            errors = []
            def increment():
                try:
                    with sqlite3.connect(db, timeout=5) as connection:
                        barrier.wait()
                        connection.execute("update counter set value = value + INCREMENT")
                except Exception as exc:
                    errors.append(exc)
            threads = [threading.Thread(target=increment), threading.Thread(target=increment)]
            for thread in threads: thread.start()
            for thread in threads: thread.join()
            self.assertEqual(errors, [])
            with sqlite3.connect(db) as connection:
                value = connection.execute("select value from counter").fetchone()[0]
                self.assertEqual(value, 2)
"""
        self.template(body.replace("INCREMENT", "1"))
        self.check_both(True)
        self.template(body.replace("INCREMENT", "0"))
        self.check_both(False)

    def test_kind_and_requirement_must_agree(self):
        self.generate("cli")
        kind = self.root / ".aikit/testing/project-kind"
        checker = [sys.executable, ".aikit/testing/check-testing"]
        for value in (None, "unknown\n", "pending\n", "api\n"):
            with self.subTest(value=value):
                if value is None:
                    kind.unlink()
                else:
                    kind.write_text(value, encoding="utf-8")
                result = subprocess.run(
                    checker, cwd=self.root, env=self.env, capture_output=True, check=False
                )
                self.assertNotEqual(result.returncode, 0)
        kind.write_text("desktop\n", encoding="utf-8")
        self.check_both(True)
        mk = self.root / ".aikit/testing.mk"
        mk.write_text(
            mk.read_text(encoding="utf-8").replace(
                "# concurrency: optional", "# concurrency: required"
            ),
            encoding="utf-8",
        )
        result = subprocess.run(
            checker, cwd=self.root, env=self.env, capture_output=True, check=False
        )
        self.assertNotEqual(result.returncode, 0)

    def test_preview_does_not_execute_existing_template(self):
        self.generate()
        self.template("from pathlib import Path\nPath('executed').write_text('bad')\n")
        area_testing.propose(self.root, kind="api")
        self.assertFalse((self.root / "executed").exists())

    def test_required_pending_template_is_rejected(self):
        self.generate()
        self.check_both(False)

    def test_optional_and_pending_kinds(self):
        self.generate("cli")
        self.check_both(True)
        # A fresh unknown-kind project remains pending rather than optional.
        with tempfile.TemporaryDirectory() as folder:
            self.root = Path(folder)
            self.generate("unknown")
            result = subprocess.run(
                [sys.executable, ".aikit/testing/check-testing"],
                cwd=self.root,
                env=self.env,
                check=False,
                capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0)
            result = subprocess.run(
                ["make", "test-integration"],
                cwd=self.root,
                env=self.env,
                check=False,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0)
