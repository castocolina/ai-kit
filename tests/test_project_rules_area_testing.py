"""Area-testing proposals: smart selection, pyramid runner, check-testing.

Each test names the production break it catches. Fixtures are synthetic; nothing
here runs a target project's own commands or touches host config.
"""

import ast
import hashlib
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/ai-kit-project-rules/scripts"
sys.path.insert(0, str(SCRIPTS))

import area_testing


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class AreaTestingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ai-kit-area-testing-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, HOME=self.tmp.name, AI_KIT_REFUSE_REAL_HOME="1")

    def _py(self, rel: str, body: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body).lstrip("\n"), encoding="utf-8")

    def _js(self, rel: str, body: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body).lstrip("\n"), encoding="utf-8")

    def _python_app(self) -> None:
        self._py("src/a.py", "VALUE = 1\n")
        self._py("src/b.py", "VALUE = 2\n")
        self._py("src/dep.py", "import src.a\nVALUE = 3\n")
        self._py("tests/test_a.py", "import src.a\n")
        self._py("tests/test_b.py", "import src.b\n")
        self._py("tests/test_dep.py", "import src.dep\n")
        self._py("docs/guide.md", "# guide\n")

    def _propose(self, **kwargs):
        before = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in self.root.rglob("*") if path.is_file()
        }
        result = area_testing.propose(self.root, **kwargs)
        after = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in self.root.rglob("*") if path.is_file()
        }
        self.assertEqual(before, after, "propose mutated the tree")
        self.assertIsInstance(result["proposals"], list)
        self.assertIsInstance(result["checks"], list)
        self.assertIsInstance(result["unresolved"], list)
        return result

    def _by_path(self, result):
        return {item["path"]: item for item in result["proposals"]}

    def _proposal_content(self, result, suffix: str) -> str:
        matches = [item for item in result["proposals"] if item["path"].endswith(suffix)]
        self.assertEqual(len(matches), 1, [item["path"] for item in result["proposals"]])
        return matches[0]["content"]

    def _write_proposals(self, result) -> dict[str, Path]:
        written = {}
        for item in result["proposals"]:
            path = self.root / item["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(item["content"], encoding="utf-8")
            written[item["path"]] = path
        return written

    def _git(self, *args: str) -> None:
        proc = subprocess.run(
            ["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True, check=False
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def _init_git(self) -> None:
        self._git("init", "-q")
        self._git("config", "maintenance.auto", "false")
        self._git("config", "gc.auto", "0")
        self._git("config", "user.email", "test@example.com")
        self._git("config", "user.name", "Test")

    def test_changed_component_selects_own_tests_and_dependents_not_unrelated(self):
        """Dropping the reverse edge would select only test_a for a change to src/a.py."""
        self._python_app()
        result = self._propose(kind="cli", changed=["src/a.py"])
        self.assertEqual(result["selection"]["mode"], "subset")
        self.assertEqual(
            result["selection"]["tests"],
            ["tests/test_a.py", "tests/test_dep.py"],
        )
        self.assertNotIn("tests/test_b.py", result["selection"]["tests"])

    def test_staged_and_pushed_range_select_the_changed_component(self):
        """Reading the worktree instead of the index or range would select the wrong tests."""
        self._python_app()
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        base = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout.strip()
        (self.root / "src/a.py").write_text("VALUE = 9\n", encoding="utf-8")
        self._git("add", "src/a.py")
        staged = self._propose(kind="cli", scope="staged")
        self.assertEqual(staged["selection"]["tests"], ["tests/test_a.py", "tests/test_dep.py"])
        self._git("commit", "-q", "-m", "change a")
        tip = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout.strip()
        (self.root / "src/b.py").write_text("VALUE = 8\n", encoding="utf-8")
        pushed = self._propose(kind="cli", scope="push", push_range=(base, tip))
        self.assertEqual(pushed["selection"]["mode"], "full")
        self.assertIn("tests/test_b.py", pushed["selection"]["tests"])

    def test_docs_only_selects_no_tests_and_keeps_doc_checks(self):
        """Treating markdown as a component would schedule tests and hide doc checks."""
        self._python_app()
        result = self._propose(kind="cli", changed=["docs/guide.md"])
        self.assertEqual(result["selection"]["mode"], "docs")
        self.assertEqual(result["selection"]["tests"], [])
        self.assertTrue(result["checks"])
        self.assertTrue(any("doc" in check.lower() for check in result["checks"]))

    def test_conservative_full_suite_reasons(self):
        """Any of these falling through to a subset would hide an unmapped or broken graph."""
        self._python_app()
        self._py("shared/util.py", "VALUE = 1\n")
        self._py("src/dyn.py", "mod = __import__('src.a')\n")
        cases = {
            "shared": (["shared/util.py"], "shared"),
            "unmapped": (["src/orphan.py"], "unmapped"),
            "stale": (["src/a.py"], "stale"),
            "rename": (["src/a.py"], "rename"),
            "dynamic": (["src/dyn.py"], "dynamic"),
        }
        for name, (changed, needle) in cases.items():
            extra = {}
            if name == "stale":
                extra["fingerprint_stale"] = True
            if name == "rename":
                extra["unresolved_renames"] = ["src/a.py"]
            result = self._propose(kind="cli", changed=changed, **extra)
            self.assertEqual(result["selection"]["mode"], "full", name)
            self.assertIn("tests/test_b.py", result["selection"]["tests"], name)
            self.assertIn(needle, result["selection"]["reason"].lower(), name)
        self._py("src/other.py", "import mystery\n")
        other = self._propose(kind="cli", changed=["src/other.py"])
        self.assertEqual(other["selection"]["mode"], "full")
        self.assertIn("unresolved", other["selection"]["reason"].lower())

    def test_graph_error_ambiguous_push_and_failed_diff_run_the_full_suite(self):
        """Swallowing a git or graph failure as an empty selection would run zero tests."""
        self._python_app()
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        graph = self._propose(kind="cli", changed=["src/a.py"], graph_error="boom")
        self.assertEqual(graph["selection"]["mode"], "full")
        self.assertIn("graph", graph["selection"]["reason"].lower())
        self.assertTrue(graph["selection"]["tests"])
        ambiguous = self._propose(kind="cli", scope="push", push_refs=["main", "topic"])
        self.assertEqual(ambiguous["selection"]["mode"], "full")
        self.assertIn("ambiguous", ambiguous["selection"]["reason"].lower())
        failed = self._propose(kind="cli", scope="staged", git_status=128)
        self.assertEqual(failed["selection"]["mode"], "full")
        self.assertIn("git", failed["selection"]["reason"].lower())
        self.assertTrue(failed["selection"]["tests"])

    def test_empty_change_is_not_a_failed_git_command(self):
        """A clean diff and a failed git call must not collapse into one result."""
        self._python_app()
        empty = self._propose(kind="cli", changed=[])
        self.assertEqual(empty["selection"]["mode"], "empty")
        self.assertEqual(empty["selection"]["tests"], [])
        self.assertNotEqual(empty["selection"]["reason"], "git")
        failed = self._propose(kind="cli", changed=[], git_status=1)
        self.assertEqual(failed["selection"]["mode"], "full")
        self.assertTrue(failed["selection"]["tests"])

    def test_js_static_edges_and_unsupported_stack_fallback(self):
        """A missed JS edge drops dependents; a Go file treated as mapped looks complete."""
        self._js("src/a.js", "module.exports = 1\n")
        self._js("src/b.js", "export function b() { return 2 }\n")
        self._js("src/dep.ts", "import './a.js'\nexport const n = 1\n")
        self._js("tests/a.test.js", "require('../src/a.js')\n")
        self._js("tests/dep.test.ts", "import '../src/dep'\n")
        self._js("tests/b.test.js", "require('../src/b.js')\n")
        result = self._propose(kind="cli", changed=["src/a.js"])
        self.assertEqual(result["selection"]["mode"], "subset")
        self.assertEqual(result["selection"]["tests"], ["tests/a.test.js", "tests/dep.test.ts"])
        (self.root / "main.go").write_text("package main\n", encoding="utf-8")
        go = self._propose(kind="cli", changed=["main.go"])
        self.assertEqual(go["selection"]["mode"], "full")
        joined = " ".join(go["unresolved"]).lower()
        self.assertTrue("go" in joined or "unsupported" in joined)

    def test_escaping_js_import_finishes_and_runs_full_suite(self):
        self._js("src/a.js", "export const a = 1\n")
        self._js("tests/a.test.js", "import '../../external'\n")
        self._js("tests/b.test.js", "export const b = 1\n")
        files = self._write_proposals(self._propose(kind="cli"))
        proc = subprocess.run(
            [sys.executable, str(files[".aikit/testing/check-tests"]),
             "--changed", "src/a.js", "--dry-modules"],
            cwd=self.root, env=self.env, capture_output=True, text=True, timeout=3, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("tests/a.test.js", proc.stdout)
        self.assertIn("tests/b.test.js", proc.stdout)

    def test_js_hidden_local_path_and_node_builtin(self):
        self._js("src/.hidden.js", "export const value = 1\n")
        self._js("tests/a.test.js", "import 'node:assert/strict'\nimport '../src/.hidden.js'\n")
        self._js("tests/b.test.js", "import 'node:fs'\n")
        result = self._propose(kind="cli", changed=["src/.hidden.js"])["selection"]
        self.assertEqual(result["mode"], "subset")
        self.assertEqual(result["tests"], ["tests/a.test.js"])

    def test_js_commented_multiline_imports_do_not_lose_dependents(self):
        self._js("src/a.js", "export const a = 1\n")
        self._js("tests/plain.test.js", "import '../src/a.js'\n")
        self._js("tests/import.test.js", "import /* comment */ {\n  a\n} from '../src/a.js'\n")
        self._js("tests/export.test.js", "export { a } /* comment */\nfrom '../src/a.js'\n")
        result = self._propose(kind="cli", changed=["src/a.js"])["selection"]
        self.assertEqual(result["mode"], "full")
        self.assertEqual(result["tests"], [
            "tests/export.test.js", "tests/import.test.js", "tests/plain.test.js",
        ])

    def test_js_unknown_edges_force_full_suite(self):
        for expression in ("require(name)", "import(name)", "require.resolve('./a')",
                           "require('./a' + name)", "export * from 'unknown-package'",
                           "require /* comment */ ('../src/a.js')",
                           "import /* comment */ '../src/a.js'",
                           "export { a } /* comment */ from '../src/a.js'"):
            with self.subTest(expression=expression):
                self._js("src/a.js", "export const a = 1\n")
                self._js("tests/a.test.js", f"{expression}\n")
                result = self._propose(kind="cli", changed=["src/a.js"])["selection"]
                self.assertEqual(result["mode"], "full")

    def test_each_changed_source_requires_a_dependent_test(self):
        self._python_app()
        self._py("src/orphan.py", "VALUE = 4\n")
        for changes in (["src/orphan.py"], ["src/a.py", "src/orphan.py"]):
            with self.subTest(changes=changes):
                result = self._propose(kind="cli", changed=changes)["selection"]
                self.assertEqual(result["mode"], "full")
                self.assertEqual(len(result["tests"]), 3)

    def test_python_multiple_imports_select_every_dependency(self):
        self._py("src/a.py", "VALUE = 1\n")
        self._py("src/b.py", "VALUE = 2\n")
        self._py("tests/test_both.py", "import src.a, src.b\n")
        for path in ("src/a.py", "src/b.py"):
            with self.subTest(path=path):
                result = self._propose(kind="cli", changed=[path])["selection"]
                self.assertEqual(result["tests"], ["tests/test_both.py"])
                self.assertEqual(result["mode"], "subset")

    def test_counts_duration_and_saved_time(self):
        """A saved time without a baseline, or a hidden failed exit, would mislead the hook."""
        self._python_app()
        result = self._propose(kind="cli", changed=["src/a.py"])
        self.assertEqual(result["selection"]["selected"], 2)
        self.assertEqual(result["selection"]["total"], 3)
        self.assertEqual(result["selection"]["saved"], "unknown")
        measured = self._propose(
            kind="cli", changed=["src/a.py"], baseline_seconds=10.0, elapsed_seconds=4.0
        )
        self.assertEqual(measured["selection"]["saved"], "6.0s")
        self.assertEqual(measured["selection"]["duration"], "4.0s")
        failed = self._propose(kind="cli", changed=["src/a.py"], test_exit=1)
        self.assertEqual(failed["selection"]["exit_code"], 1)

    def test_proposals_are_owned_or_absent_and_do_not_clobber(self):
        """Rewriting an edited Makefile, or omitting ownership, would clobber the owner."""
        self._python_app()
        makefile = "test:\n\t@echo owner\n"
        (self.root / "Makefile").write_text(makefile, encoding="utf-8")
        result = self._propose(kind="cli")
        paths = self._by_path(result)
        self.assertNotIn("Makefile", paths)
        include = paths[".aikit/testing.mk"]
        self.assertTrue(include["owned"])
        self.assertIsNone(include["original_sha256"])
        self.assertIn("check-testing", include["content"])
        runner = self._proposal_content(result, "check-tests")
        self.assertIn("def main", runner)
        again = self._propose(kind="cli")
        owned = self._by_path(again)[".aikit/testing.mk"]
        self.assertIsNone(owned["original_sha256"])
        (self.root / ".aikit").mkdir()
        (self.root / ".aikit/testing.mk").write_text(include["content"], encoding="utf-8")
        refreshed = self._by_path(self._propose(kind="cli"))[".aikit/testing.mk"]
        self.assertEqual(refreshed["original_sha256"], _sha(include["content"]))
        self.assertTrue(refreshed["owned"])
        (self.root / ".aikit/testing.mk").write_text("# owner edit\n", encoding="utf-8")
        kept = self._by_path(self._propose(kind="cli"))[".aikit/testing.mk"]
        self.assertFalse(kept["owned"])
        self.assertEqual(kept["content"].encode(), include["content"].encode())
        self.assertEqual(kept["original_sha256"], _sha("# owner edit\n"))
        self.assertEqual((self.root / ".aikit/testing.mk").read_bytes(), b"# owner edit\n")

    def test_generated_runner_parallel_serial_and_share(self):
        """A share that can rise, a serial file running with the pool, or a non-overlapping pair
        forced onto one worker would break the pyramid contract."""
        self._python_app()
        import runpy

        for number in range(2):
            self._py(f"tests/test_pool_{number}.py", f"""
                import os
                import time
                import unittest
                from pathlib import Path

                class T(unittest.TestCase):
                    def test_overlap(self):
                        root = Path(os.environ["AREA_MARK_DIR"])
                        (root / "start_{number}").touch()
                        deadline = time.monotonic() + 15
                        while not (root / "start_{number ^ 1}").exists():
                            if time.monotonic() >= deadline:
                                self.fail("partner did not start")
                            time.sleep(0.01)
                        (root / "done_{number}").touch()
            """)
        self._py("tests/test_serial.py", """
            import os
            import unittest
            from pathlib import Path

            class T(unittest.TestCase):
                def test_after_pool(self):
                    root = Path(os.environ["AREA_MARK_DIR"])
                    self.assertTrue((root / "done_0").exists())
                    self.assertTrue((root / "done_1").exists())
                    (root / "done_serial").touch()
        """)
        result = self._propose(kind="cli", serial=["tests/test_serial.py"])
        files = self._write_proposals(result)
        runner = files[next(name for name in files if name.endswith("check-tests"))]
        env = dict(self.env, AREA_TEST_CPU_SHARE="1")
        high = subprocess.run(
            [sys.executable, str(runner), "--share-only"],
            cwd=self.root, env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(high.returncode, 0, high.stderr)
        self.assertEqual(high.stdout.strip(), "0.4")
        env["AREA_TEST_CPU_SHARE"] = "0.1"
        low = subprocess.run(
            [sys.executable, str(runner), "--share-only"],
            cwd=self.root, env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(low.returncode, 0, low.stderr)
        self.assertEqual(low.stdout.strip(), "0.1")
        env.pop("AREA_TEST_CPU_SHARE")
        proc = subprocess.run(
            [sys.executable, str(runner), "--changed", "src/a.py", "--dry-modules"],
            cwd=self.root, env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("tests/test_a.py", proc.stdout)
        self.assertNotIn("tests/test_b.py", proc.stdout)
        # Override only CPU discovery in the generated fixture, not the source template.
        source = runner.read_text(encoding="utf-8")
        source = source.replace("def cpus():", "def cpus():\n    return 10\n\ndef real_cpus():", 1)
        runner.write_text(source, encoding="utf-8")
        with mock.patch.object(sys, "path", [str(runner.parent), *sys.path]):
            loaded = runpy.run_path(str(runner))
        workers = loaded["workers"]
        with mock.patch.dict(os.environ, {"AREA_TEST_CPU_SHARE": "1"}):
            self.assertEqual(workers(10), 4)
        with mock.patch.dict(os.environ, {"AREA_TEST_CPU_SHARE": "0.1"}):
            self.assertEqual(workers(10), 1)
        with (mock.patch.dict(workers.__globals__, {"cpus": lambda: 1}),
              mock.patch.dict(os.environ, {"AREA_TEST_CPU_SHARE": "1"})):
            self.assertEqual(workers(10), 1)

        env.update(AREA_TEST_CPU_SHARE="1", AREA_MARK_DIR=str(self.root))
        parallel = subprocess.run(
            [sys.executable, str(runner), "--modules", "tests/test_serial.py",
             "tests/test_pool_0.py", "tests/test_pool_1.py"],
            cwd=self.root, env=env, capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(parallel.returncode, 0, parallel.stdout + parallel.stderr)
        for number in range(2):
            self.assertTrue((self.root / f"done_{number}").exists())
        self.assertTrue((self.root / "done_serial").exists())

    def test_generated_concurrency_template_skips_with_kind_specific_reason(self):
        """A placeholder must never appear as a passing shared-state test."""
        for kind, status, reason in (
            ("api", "PENDING", "required"),
            ("service", "PENDING", "required"),
            ("multi-user", "PENDING", "required"),
            ("cli", "OPTIONAL", "optional"),
            ("desktop", "OPTIONAL", "optional"),
            ("pending", "PENDING", "pending"),
        ):
            with self.subTest(kind=kind):
                root = self.root / kind
                root.mkdir()
                result = area_testing.propose(root, kind=kind)
                saved = self.root
                self.root = root
                try:
                    files = self._write_proposals(result)
                finally:
                    self.root = saved
                template = files[".aikit/testing/test_concurrency.py"]
                self.assertIn(status, template.read_text(encoding="utf-8"))
                proc = subprocess.run(
                    [sys.executable, "-m", "unittest", "discover", "-v", "-s",
                     str(template.parent), "-p", template.name],
                    cwd=root, env=self.env, capture_output=True, text=True, check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("skipped=1", proc.stderr)
                self.assertIn(reason, proc.stderr.lower())
                self.assertIn("shared-state", proc.stderr.lower())

    def test_check_testing_rejects_pending_and_falsely_relabeled_skipped_templates(self):
        """A required template that never runs would let a multi-user project look compliant."""
        self._python_app()
        pending = self._propose(kind="api")
        files = self._write_proposals(pending)
        checker = files[next(name for name in files if name.endswith("check-testing"))]
        mk = (self.root / ".aikit/testing.mk").read_text(encoding="utf-8")
        self.assertIn("check-testing", mk)
        self.assertIn("validate", mk)
        bad = subprocess.run(
            [sys.executable, str(checker)],
            cwd=self.root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("pending", bad.stdout.lower())
        template = next(
            path for path in files if "concurrency" in path and path.endswith(".py")
        )
        text = files[template].read_text(encoding="utf-8")
        self.assertIn("PENDING", text)
        files[template].write_text(text.replace("PENDING", "IMPLEMENTED"), encoding="utf-8")
        files[".aikit/testing/project-kind"].write_text("api\n", encoding="utf-8")
        relabeled = subprocess.run(
            [sys.executable, str(checker)],
            cwd=self.root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(relabeled.returncode, 0, relabeled.stdout + relabeled.stderr)
        cli_root = Path(self.tmp.name) / "cli"
        cli_root.mkdir()
        saved = self.root
        self.root = cli_root
        self._python_app()
        cli = self._propose(kind="cli")
        cli_files = self._write_proposals(cli)
        cli_checker = cli_files[next(
            name for name in cli_files if name.endswith("check-testing")
        )]
        self.root = saved
        optional = subprocess.run(
            [sys.executable, str(cli_checker)],
            cwd=cli_root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(optional.returncode, 0, optional.stdout + optional.stderr)
        self.assertIn("optional", optional.stdout.lower())
        pending_root = Path(self.tmp.name) / "pending-kind"
        pending_root.mkdir()
        self.root = pending_root
        self._python_app()
        unknown = self._propose(kind="pending")
        self.assertTrue(unknown["unresolved"])
        pending_files = self._write_proposals(unknown)
        pending_checker = pending_files[next(
            name for name in pending_files if name.endswith("check-testing")
        )]
        self.root = saved
        pending_kind = subprocess.run(
            [sys.executable, str(pending_checker)],
            cwd=pending_root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(pending_kind.returncode, 0)

    def test_generated_runner_executes_staged_graph_and_tiers(self):
        self._python_app()
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        self._py("src/a.py", "VALUE = 9\n")
        self._git("add", "src/a.py")
        files = self._write_proposals(self._propose(kind="cli"))
        runner = files[".aikit/testing/check-tests"]
        proc = subprocess.run(
            [sys.executable, str(runner), "--staged", "--dry-modules"],
            cwd=self.root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("tests/test_dep.py", proc.stdout)
        self.assertNotIn("tests/test_b.py", proc.stdout)
        self._py("tests/integration/test_fail.py", "raise SystemExit(7)\n")
        tier = subprocess.run(
            [sys.executable, str(runner), "--tier", "integration"],
            cwd=self.root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(tier.returncode, 0)

    def test_generated_push_docs_and_failed_diff(self):
        self._python_app()
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        base = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.root, text=True
        ).strip()
        self._py("src/a.py", "VALUE = 3\n")
        self._git("add", "src/a.py")
        self._git("commit", "-q", "-m", "a")
        files = self._write_proposals(self._propose())
        runner = files[".aikit/testing/check-tests"]
        def run(*args):
            return subprocess.run([sys.executable, str(runner), *args, "--dry-modules"],
                                  cwd=self.root, env=self.env, capture_output=True, text=True,
                                  check=False)
        pushed = run("--push", base, "HEAD")
        self.assertIn("tests/test_dep.py", pushed.stdout)
        self.assertNotIn("tests/test_b.py", pushed.stdout)
        self._py("docs/guide.md", "# changed\n")
        self._git("add", "docs/guide.md")
        self.assertEqual(run("--staged").stdout.strip(), "")
        self.assertIn("tests/test_b.py", run("--push", "invalid-ref", "HEAD").stdout)

    def test_generated_cli_proves_git_tree_and_runs_selected_unittest(self):
        self._py("src/a.py", "VALUE = 1\n")
        self._py("src/b.py", "VALUE = 2\n")
        self._py("tests/test_a.py", (
            "import src.a\nimport unittest\nclass T(unittest.TestCase):\n"
            "    def test_fail(self): self.fail('selected failure')\n"
        ))
        self._py("tests/test_b.py", (
            "import src.b\nimport unittest\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): pass\n"
        ))
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        base = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.root, text=True
        ).strip()
        files = self._write_proposals(self._propose())
        runner = files[".aikit/testing/check-tests"]
        def run(*args):
            return subprocess.run([sys.executable, str(runner), *args], cwd=self.root,
                                  env=self.env, capture_output=True, text=True, check=False)
        self._py("src/a.py", "VALUE = 3\n")
        self._git("add", "src/a.py")
        staged = run("--staged", "--dry-modules")
        self.assertEqual(staged.stdout.splitlines(), ["tests/test_a.py"])
        changed = run("--changed", "src/a.py")
        self.assertNotEqual(changed.returncode, 0)
        self.assertIn("selected failure", changed.stderr)
        self._py("tests/test_a.py", "import src.b\n")
        mismatch = run("--staged")
        self.assertIn("selected 2/2", mismatch.stdout)
        self.assertIn("worktree", mismatch.stdout.lower())
        self._git("checkout", "--", "tests/test_a.py")
        self._git("commit", "-q", "-m", "change a")
        tip = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.root, text=True
        ).strip()
        self.assertEqual(run("--push", base, tip, "--dry-modules").stdout.splitlines(),
                         ["tests/test_a.py"])
        self._py("src/b.py", "VALUE = 4\n")
        dirty = run("--push", base, tip)
        self.assertIn("selected 2/2", dirty.stdout)
        self.assertIn("worktree", dirty.stdout.lower())
        self._git("checkout", "--", "src/b.py")
        self._py("src/new.py", "VALUE = 9\n")
        self.assertIn("selected 2/2", run("--push", base, tip).stdout)
        (self.root / "src/new.py").unlink()
        self._git("commit", "--allow-empty", "-q", "-m", "advance")
        wrong_tip = run("--push", base, tip)
        self.assertIn("selected 2/2", wrong_tip.stdout)
        self.assertIn("tip", wrong_tip.stdout.lower())
        self._git("mv", "src/a.py", "src/renamed.py")
        renamed = run("--staged")
        self.assertIn("selected 2/2", renamed.stdout)
        self.assertIn("deletion", renamed.stdout.lower())

    def test_generated_runner_inventory_and_git_guards(self):
        self._js("src/a.mjs", "export const a = 1\n")
        self._js("tests/a.test.mjs", "import '../src/a.mjs'\nthrow new Error('node failure')\n")
        self._js("tests/b.spec.cjs", "// unrelated\n")
        self._py("pkg/__init__.py", "VALUE = 1\n")
        self._py("tests/test_init.py", (
            "import unittest\nclass T(unittest.TestCase):\n"
            "    def test_failure(self): self.fail('init failure')\n"
        ))
        self._py("vendor/node_modules/tracked.py", "VALUE = 1\n")
        self._py(".gitignore", "ignored/\n")
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        base = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.root, text=True
        ).strip()
        self._py("nested/.venv/lib/test_noise.py", "import unknown_dependency\n")
        self._js("nested/node_modules/pkg/noise.js", "import 'missing-package'\n")
        inventory = {p.relative_to(self.root).as_posix()
                     for p in area_testing._selector.project_files(self.root)}
        self.assertIn("vendor/node_modules/tracked.py", inventory)
        self.assertNotIn("nested/.venv/lib/test_noise.py", inventory)
        self.assertNotIn("nested/node_modules/pkg/noise.js", inventory)
        files = self._write_proposals(self._propose())
        runner = files[".aikit/testing/check-tests"]
        def run(*args):
            return subprocess.run([sys.executable, str(runner), *args], cwd=self.root,
                                  env=self.env, capture_output=True, text=True, check=False)
        self._js("src/a.mjs", "export const a = 2\n")
        self._git("add", "src/a.mjs")
        staged = run("--staged", "--dry-modules")
        self.assertEqual(staged.stdout.splitlines(), ["tests/a.test.mjs"])
        self.assertNotEqual(run("--staged").returncode, 0)
        self._git("commit", "-q", "-m", "change")
        pushed = run("--push", base, "HEAD", "--dry-modules")
        self.assertEqual(pushed.stdout.splitlines(), ["tests/a.test.mjs"])
        self._py("ignored/hidden.py", "VALUE = 1\n")
        guarded = run("--push", base, "HEAD")
        self.assertIn("ignored worktree source", guarded.stdout)
        self.assertIn("tests/test_init.py", run("--push", base, "HEAD", "--dry-modules").stdout)
        (self.root / "ignored/hidden.py").unlink()
        self._py("pkg/__init__.py", "VALUE = 2\n")
        self._git("add", "pkg/__init__.py")
        init = run("--staged")
        self.assertNotEqual(init.returncode, 0)
        self.assertIn("init failure", init.stderr)
        self.assertIn("selected 3/3", init.stdout)

    def test_git_inventory_prunes_at_source_and_preserves_tracked_paths(self):
        self._init_git()
        self._py(".gitignore", "ignored/\n")
        self._py("vendor/node_modules/tracked.py", "VALUE = 1\n")
        external = Path(self.tmp.name).parent / (Path(self.tmp.name).name + "-external")
        external.write_text("VALUE = 1\n", encoding="utf-8")
        self.addCleanup(external.unlink)
        (self.root / "linked.py").symlink_to(external)
        self._git("add", "-A")
        for name in ("venv", ".venv", "node_modules", "__pycache__", ".pytest_cache"):
            for prefix in ("", "nested/", "ignored/", "ignored/nested/"):
                self._py(f"{prefix}{name}/noise.py", "VALUE = 1\n")
        self._py("ignored/first_party.py", "VALUE = 1\n")
        self._py("src/ordinary.py", "VALUE = 1\n")
        raw = os.fsencode(self.root) + b"/src/invalid-\xff.py"
        with open(raw, "wb") as handle:
            handle.write(b"VALUE = 1\n")
        selector = area_testing._selector
        original = subprocess.run
        outputs = []

        def capture(args, **kwargs):
            result = original(args, **kwargs)
            if args[:2] == ["git", "ls-files"] and "--others" in args:
                outputs.append(result.stdout)
            return result

        with mock.patch.object(selector.subprocess, "run", side_effect=capture):
            inventory = [p.relative_to(self.root).as_posix()
                         for p in selector.project_files(self.root)]
            reason = selector._tree_mismatch(self.root, {"scope": "staged"})
            (self.root / "src/ordinary.py").unlink()
            os.unlink(raw)
            ignored_reason = selector._tree_mismatch(self.root, {"scope": "staged"})
        self.assertEqual(inventory, sorted(inventory))
        self.assertIn("vendor/node_modules/tracked.py", inventory)
        self.assertIn(os.fsdecode(b"src/invalid-\xff.py"), inventory)
        self.assertNotIn("linked.py", inventory)
        self.assertEqual(reason, "untracked worktree files")
        self.assertTrue(outputs)
        self.assertTrue(all(b"noise.py" not in output for output in outputs))
        self.assertEqual(ignored_reason, "ignored worktree source files")

    def test_git_inventory_failure_does_not_fall_back_to_pruned_walk(self):
        self._init_git()
        self._py("vendor/node_modules/tracked.py", "VALUE = 1\n")
        self._git("add", "-A")
        selector = area_testing._selector
        original = subprocess.run

        def fail_ls_files(args, **kwargs):
            if args[:2] == ["git", "ls-files"]:
                return subprocess.CompletedProcess(args, 128, b"", b"index failure")
            return original(args, **kwargs)

        with (mock.patch.object(selector.subprocess, "run", side_effect=fail_ls_files),
              self.assertRaisesRegex(OSError, "git.*inventory")):
            list(selector.project_files(self.root))

    def test_non_git_inventory_prunes_nested_dependencies_and_symlinks(self):
        self._python_app()
        self._py("nested/.venv/lib/test_noise.py", "import unknown_dependency\n")
        self._js("nested/node_modules/pkg/noise.js", "import 'missing-package'\n")
        (self.root / "linked.py").symlink_to(self.root / "src/a.py")
        result = self._propose(kind="cli", changed=["src/a.py"])["selection"]
        self.assertEqual(result["mode"], "subset")
        self.assertEqual(result["tests"], ["tests/test_a.py", "tests/test_dep.py"])

    def test_delegation_brief_carries_the_acceptance_fxtures(self):
        """A brief missing A, shared, unmapped or docs would send the wrong contract."""
        self._python_app()
        result = self._propose(kind="api")
        brief = self._proposal_content(result, "DELEGATION.md")
        for needle in (
            "component A", "shared", "unmapped", "docs-only", "dependents",
            "existing runner", "pre-commit", "pre-push", "staged index", "base-to-tip range",
            "Python import graph", "JavaScript/TypeScript module graph", "full suite",
            "architecture tests", "end-to-end", "CI jobs", "selected and total",
            "measured duration", "comparable measured full-suite baseline", "unknown",
            "shared-state concurrency test", "simultaneous", "optional",
        ):
            self.assertIn(needle, brief)
        tree = ast.parse(self._proposal_content(result, "check-tests"))
        self.assertTrue(any(isinstance(node, ast.FunctionDef) for node in tree.body))

    def test_tier_entry_points_exist_and_failure_propagates(self):
        """A missing tier, or exit 0 after a failing module, would hide a red suite."""
        self._python_app()
        self._py(
            "tests/test_fail.py",
            """
            import unittest
            class T(unittest.TestCase):
                def test_no(self):
                    self.fail("nope")
            if __name__ == "__main__":
                unittest.main()
            """,
        )
        result = self._propose(kind="cli")
        mk = self._proposal_content(result, "testing.mk")
        for name in ("test-unit", "test-integration", "test-e2e", "test-arch", "test"):
            self.assertIn(name + ":", mk)
        files = self._write_proposals(result)
        runner = files[next(name for name in files if name.endswith("check-tests"))]
        proc = subprocess.run(
            [sys.executable, str(runner), "--modules", "tests/test_fail.py"],
            cwd=self.root, env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(proc.returncode, 0)


    def test_docs_checks_use_the_selected_git_snapshot_and_skip_tests(self):
        self._py("tests/test_fail.py", "raise RuntimeError('tests must not run')\n")
        self._py("docs/guide.md", "clean\n")
        self._init_git()
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "base")
        base = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.root, text=True
        ).strip()
        runner = self._write_proposals(self._propose())[".aikit/testing/check-tests"]

        def run(*args):
            return subprocess.run([sys.executable, str(runner), *args], cwd=self.root,
                                  env=self.env, capture_output=True, text=True, check=False)

        self._py("docs/guide.md", "bad whitespace  \n")
        self._git("add", "docs/guide.md")
        staged = run("--staged")
        self.assertNotEqual(staged.returncode, 0)
        self.assertIn("trailing whitespace", staged.stdout + staged.stderr)
        self.assertNotIn("tests must not run", staged.stderr)
        self._git("commit", "-q", "-m", "bad docs")
        pushed = run("--push", base, "HEAD")
        self.assertNotEqual(pushed.returncode, 0)
        self.assertIn("trailing whitespace", pushed.stdout + pushed.stderr)
        changed = run("--changed", "docs/guide.md")
        self.assertNotEqual(changed.returncode, 0)
        self.assertIn("trailing whitespace", changed.stdout + changed.stderr)
        self.assertEqual(run("--staged").returncode, 0)
        self._py("docs/guide.md", "clean again\n")
        self.assertEqual(run("--changed", "docs/guide.md").returncode, 0)

    def test_full_fallback_without_discovered_tests_fails_except_dry_run_and_empty_tier(self):
        self._py("src/a.py", "VALUE = 1\n")
        runner = self._write_proposals(self._propose())[".aikit/testing/check-tests"]

        def run(*args):
            return subprocess.run([sys.executable, str(runner), *args], cwd=self.root,
                                  env=self.env, capture_output=True, text=True, check=False)

        failed = run("--changed", "src/a.py")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("no", failed.stderr.lower())
        self.assertIn("test", failed.stderr.lower())
        self.assertEqual(run("--changed", "src/a.py", "--dry-modules").returncode, 0)
        self.assertEqual(run("--tier", "integration").returncode, 0)
        self.assertEqual(run().returncode, 0)



if __name__ == "__main__":
    unittest.main()
