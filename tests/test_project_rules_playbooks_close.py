"""Close helpers stay read-only: fresh counts and an explicit owned ledger."""

import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

MODULE = (
    Path(__file__).resolve().parents[1]
    / "skills/ai-kit-project-rules/scripts/playbooks_close.py"
)
spec = importlib.util.spec_from_file_location("playbooks_close", MODULE)
assert spec is not None and spec.loader is not None
close = importlib.util.module_from_spec(spec)
spec.loader.exec_module(close)


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


class ReviewRegressionTests(unittest.TestCase):
    def test_same_total_different_status_is_unresolved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            verdict, summary = root / "v", root / "s"
            _write(verdict, 'counts: {"total": 1, "passed": 1, "failed": 0}\n')
            _write(summary, 'counts: {"total": 1, "passed": 0, "failed": 1}\n')
            self.assertTrue(close.fresh_counts(verdict, summary)["unresolved"])

    def test_unverified_and_negative_pid_are_never_actionable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start, end, ledger = root / "start", root / "end", root / "ledger"
            _write(start, '{}')
            _write(end, json.dumps({"process": [{"id": "-1"}, {"id": "12"}]}))
            _write(ledger, json.dumps({"trusted": True, "owned": [
                {"kind": "process", "id": "-1"}, {"kind": "process", "id": "12"},
            ]}))
            rows = close.compare_snapshots(start, end, ledger)["leftovers"]
            self.assertTrue(all(not row["owned"] and row["removal"] is None for row in rows))

    def test_malformed_snapshot_rows_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start, end = root / "start", root / "end"
            _write(start, '{}')
            _write(end, '{"process": [null]}')
            self.assertTrue(close.compare_snapshots(start, end)["unresolved"])


class FreshCountTests(unittest.TestCase):
    def test_real_verdict_and_declared_close_are_compared(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            verdict, summary, draft = root / 'verdict', root / 'summary', root / 'draft'
            _write(verdict, '---\nstatus: passed\nscore: 8/8 must-haves verified\n---\n')
            _write(summary, '---\nstatus: passed\nscore: 8/8 must-haves verified\n---\n')
            _write(draft, '---\nstatus: failed\nscore: 7/8 must-haves verified\n---\n')
            result = close.fresh_counts(verdict, summary, draft)
            self.assertEqual(result['verdicts']['verdict'], 'passed')
            self.assertTrue(any(
                'verdict' in item and 'differ' in item for item in result['unresolved']
            ))
            self.assertTrue(any('counts differ' in item for item in result['unresolved']))

    def test_matching_counts_do_not_hide_different_verdicts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            verdict, summary = root / 'verdict', root / 'summary'
            _write(verdict, 'status: passed\ncounts: {"total": 1}\n')
            _write(summary, 'status: failed\ncounts: {"total": 1}\n')
            result = close.fresh_counts(verdict, summary)
            self.assertTrue(any('verdicts differ' in item for item in result['unresolved']))

    def test_stale_memory_disagrees_with_fresh_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            verdict = root / "verdict.md"
            summary = root / "summary.md"
            _write(verdict, "counts: {\"total\": 2, \"passed\": 2}\n")
            _write(summary, "counts: {\"total\": 1, \"passed\": 1}\n")
            result = close.fresh_counts(verdict, summary)
            self.assertEqual(result["counts"]["verdict.total"], 2)
            self.assertTrue(any("counts differ" in item for item in result["unresolved"]))

    def test_missing_file_is_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = close.fresh_counts(root / "nope.md", root / "also.md")
            self.assertEqual(result["counts"], {})
            self.assertEqual(len(result["unresolved"]), 2)

    def test_reread_sees_a_changed_verdict(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            verdict = root / "verdict.md"
            summary = root / "summary.md"
            _write(verdict, "status: passed\ncounts: {\"total\": 1}\n")
            _write(summary, "status: passed\ncounts: {\"total\": 1}\n")
            first = close.fresh_counts(verdict, summary)
            _write(verdict, "counts: {\"total\": 4}\n")
            second = close.fresh_counts(verdict, summary)
            self.assertEqual(first["unresolved"], [])
            self.assertEqual(second["counts"]["verdict.total"], 4)
            self.assertNotEqual(first["counts"]["verdict.total"], second["counts"]["verdict.total"])


class SnapshotTests(unittest.TestCase):
    def test_untracked_scratch_is_reported_without_touching_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            scratch = root / 'scratch.log'
            scratch.write_text('keep', encoding='utf-8')
            result = close.untracked_files(root)
            self.assertIn('scratch.log', result['untracked'])
            self.assertEqual(scratch.read_text(encoding='utf-8'), 'keep')

    def test_pre_existing_and_unlisted_are_not_owned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start = root / "start.json"
            end = root / "end.json"
            ledger = root / "ledger.json"
            _write(start, json.dumps({"process": [{"id": "old"}], "untracked": []}))
            _write(end, json.dumps({
                "process": [
                    {"id": "old"}, {"id": "12", "fingerprint": "start:123"}, {"id": "reused"},
                ],
                "untracked": [{"id": "scratch.log"}],
                "temp": [
                    {"id": "/tmp/run-1", "fingerprint": "dev:1:ino:2", "bytes": 4, "inodes": 1},
                ],
            }))
            _write(ledger, json.dumps({
                "trusted": True,
                "owned": [
                    {"kind": "process", "id": "12", "fingerprint": "start:123"},
                    {"kind": "process", "id": "old"},
                    {"kind": "temp", "id": "/tmp/run-1", "fingerprint": "dev:1:ino:2",
                     "action": "move-under-tmp"},
                ],
            }))
            before = _snapshot(root)
            result = close.compare_snapshots(start, end, ledger)
            self.assertEqual(_snapshot(root), before)
            by_id = {item["id"]: item for item in result["leftovers"]}
            self.assertFalse(by_id["old"]["owned"])
            self.assertTrue(by_id["old"]["pre_existing"])
            self.assertTrue(by_id["12"]["owned"])
            self.assertIn("kill -- 12", by_id["12"]["removal"])
            self.assertFalse(by_id["reused"]["owned"])
            self.assertIsNone(by_id["reused"]["removal"])
            self.assertFalse(by_id["scratch.log"]["owned"])
            self.assertIn("mv -- /tmp/run-1 tmp/", by_id["/tmp/run-1"]["removal"])

    def test_untrusted_ledger_owns_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start = root / "start.json"
            end = root / "end.json"
            ledger = root / "ledger.json"
            _write(start, json.dumps({"process": []}))
            _write(end, json.dumps({"process": [{"id": "9"}]}))
            _write(ledger, json.dumps({
                "trusted": False, "owned": [{"kind": "process", "id": "9"}],
            }))
            result = close.compare_snapshots(start, end, ledger)
            self.assertFalse(result["leftovers"][0]["owned"])
            self.assertTrue(any("not marked trusted" in item for item in result["unresolved"]))

    def test_no_ledger_reports_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start = root / "start.json"
            end = root / "end.json"
            _write(start, "{}")
            _write(end, json.dumps({"lock": [{"id": "lock-a"}]}))
            result = close.compare_snapshots(start, end, None)
            self.assertFalse(result["leftovers"][0]["owned"])
            self.assertIsNone(result["leftovers"][0]["removal"])


class HookTargetTests(unittest.TestCase):
    def test_adapter_calls_close_playbook_at_plan_end(self):
        root = Path(__file__).resolve().parents[1]
        fold = root / 'skills/ai-kit-spec-execute-superpowers/references/fold-step.md'
        text = fold.read_text(encoding='utf-8')
        self.assertIn('playbooks_close.py', text)
        self.assertIn('end-of-unit.md', text)
        self.assertIn('folding-policy.md', text)
        self.assertNotIn('reset --hard', text.lower())

    def test_failed_hook_names_its_target(self):
        self.assertEqual(close.hook_target("unittest"), "make test-unit")
        self.assertEqual(close.hook_target("pyright"), "make pyright")
        self.assertIsNone(close.hook_target("validate"))

    def test_helper_does_not_spawn_or_write(self):
        with tempfile.TemporaryDirectory() as directory:
            before = set(Path(directory).iterdir())
            with redirect_stdout(io.StringIO()):
                code = close.main(["hook-target", "unittest"])
            self.assertEqual(code, 0)
            self.assertEqual(set(Path(directory).iterdir()), before)


def _snapshot(root: Path) -> dict:
    return {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}


if __name__ == "__main__":
    unittest.main()
