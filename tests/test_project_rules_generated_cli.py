"""CLI integration for the generated block. Synthetic repos, no host config."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ai-kit-project-rules"
CLI = SKILL / "ai-kit-project-rules.py"


class GeneratedCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(
            os.environ,
            HOME=self.tmp.name,
            AI_KIT_REFUSE_REAL_HOME="1",
            PYTHONPATH=str(SKILL),
        )

    def _git(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / "README.md").write_text("# Fixture\n", encoding="utf-8")

    def _run(self, *args):
        return subprocess.run(
            ["python3", str(CLI), *args],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )

    def _facts(self, kind, gsd):
        return json.dumps({
            "kind": kind,
            "language": "English",
            "gsd": gsd,
            "tools": ["codebase-memory-mcp"],
        })

    def test_gsd_and_nongsd_consent_and_idempotence(self):
        self._git()
        agents = self.root / "AGENTS.md"
        agents.write_text("# Owner\n\nKeep this.\n\n@AGENTS.local.md\n", encoding="utf-8")
        (self.root / ".planning").mkdir()
        refused = self._run(
            "generate", "--project", str(self.root), "--facts", self._facts("multi-user", True)
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertNotIn("ai-kit:generated", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        ok = self._run(
            "generate", "--project", str(self.root), "--consent",
            "--facts", self._facts("multi-user", True),
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Owner\n\nKeep this.\n"))
        self.assertIn("config-set", text)
        self.assertIn("concurrency tests on shared state are required", text)
        self.assertTrue((self.root / "docs/run-book/vertical-slices.md").is_file())
        self.assertTrue((self.root / "docs/run-book/decisions.md").is_file())
        again = self._run(
            "generate", "--project", str(self.root), "--consent",
            "--facts", self._facts("multi-user", True),
        )
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual((self.root / "AGENTS.md").read_text(encoding="utf-8"), text)
        other = self.root / "other"
        other.mkdir()
        (other / "AGENTS.md").write_text("# Owner\n\n@AGENTS.local.md\n", encoding="utf-8")
        plain = self._run(
            "generate", "--project", str(other), "--consent",
            "--facts", self._facts("single-user", False),
        )
        self.assertEqual(plain.returncode, 0, plain.stderr)
        plain_text = (other / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("gsd-tools", plain_text)
        self.assertNotIn("config-set", plain_text)
        self.assertIn("concurrency tests on shared state are optional", plain_text)
        self.assertFalse((other / ".planning").exists())

    def test_audit_generated_block_integrity_is_read_only(self):
        self._git()
        path = self.root / "AGENTS.md"
        path.write_text("# Owner\n", encoding="utf-8")
        generated = self._run(
            "generate", "--project", str(self.root), "--consent",
            "--facts", self._facts("pending", False),
        )
        self.assertEqual(generated.returncode, 0, generated.stderr)
        healthy = path.read_text(encoding="utf-8")
        self.assertIn("Simple is not", healthy)
        cases = (
            ("healthy", healthy, "unchanged"),
            ("absent", "# Owner\n", "absent"),
            ("malformed", "# Owner\n<!-- /ai-kit:generated -->\n", "refused"),
            ("duplicate", healthy + healthy, "refused"),
        )
        for name, text, expected in cases:
            with self.subTest(name=name):
                path.write_text(text, encoding="utf-8")
                before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                          if p.is_file()}
                audit = self._run("audit-generated", "--project", str(self.root))
                self.assertEqual(audit.returncode, 0, audit.stderr)
                self.assertEqual(json.loads(audit.stdout)["block"], expected)
                after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                         if p.is_file()}
                self.assertEqual(after, before)

    def test_audit_reports_drift_conflict_and_plain_titles(self):
        self._git()
        (self.root / "AGENTS.md").write_text("# Owner\n\n@AGENTS.local.md\n", encoding="utf-8")
        self._run(
            "generate", "--project", str(self.root), "--consent",
            "--facts", self._facts("pending", False),
        )
        path = self.root / "AGENTS.md"
        edited = path.read_text(encoding="utf-8").replace("Simple is not", "Simple was", 1)
        path.write_text(edited, encoding="utf-8")
        audit = self._run("audit-generated", "--project", str(self.root))
        self.assertEqual(audit.returncode, 0, audit.stderr)
        report = json.loads(audit.stdout)
        self.assertEqual(report["block"], "conflict")
        self.assertTrue(report["findings"])
        self.assertEqual(report["findings"][0]["title"], "Generated block was edited")
        self.assertFalse(report["lines"][0].startswith("RULE-"))
        self.assertEqual(path.read_text(encoding="utf-8"), edited)

    def test_preview_with_unverified_gsd_reports_pending(self):
        (self.root / "AGENTS.md").write_text("# Owner\n", encoding="utf-8")
        preview = self._run("generate", "--project", str(self.root), "--preview", "--facts", "{}")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("GSD status is unverified", preview.stdout)
        self.assertNotIn("This project is not GSD", preview.stdout)
        self.assertNotIn("config-set", preview.stdout)
        self.assertNotIn("effort sync --apply", preview.stdout)

    def test_preview_writes_nothing_and_low_advice_is_not_a_gate(self):
        (self.root / "AGENTS.md").write_text("# Owner\n\n@AGENTS.local.md\n", encoding="utf-8")
        before = (self.root / "AGENTS.md").read_bytes()
        preview = self._run(
            "generate", "--project", str(self.root), "--preview",
            "--facts", self._facts("pending", False),
        )
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("project kind is pending", preview.stdout)
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), before)
        advised = self._run(
            "generate", "--project", str(self.root), "--preview",
            "--facts", self._facts("pending", False),
            "--advice", json.dumps({"confidence": "low", "choice": "skip"}),
        )
        payload = json.loads(advised.stdout)
        self.assertEqual(payload["advice"]["decision"], "verify-and-record")
        self.assertFalse(payload["advice"]["gate"])


if __name__ == "__main__":
    unittest.main()
