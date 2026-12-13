"""CLI integration for the generated block. Synthetic repos, no host config."""

import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_gsd_adr_preview_apply_and_ownership(self):
        agents = self.root / "AGENTS.md"
        agents.write_bytes(b"# Owner\r\n")
        args = ("generate", "--project", str(self.root), "--facts", self._facts("pending", True))
        adr = self.root / "docs/adr/ai-kit-commit-fold.md"
        preview = self._run(*args, "--preview")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        proposed = json.loads(preview.stdout)
        self.assertEqual(proposed["adr"]["path"], "docs/adr/ai-kit-commit-fold.md")
        self.assertEqual(proposed["adr"]["status"], "insert")
        self.assertIn("## Folding policy", proposed["adr"]["text"])
        self.assertIn("ai-kit-commit-fold", proposed["adr"]["text"])
        self.assertIn("references/gsd-install.md", proposed["adr"]["text"])
        self.assertIn("when authorized and there is something to push", proposed["adr"]["text"])
        self.assertIn("MVP", proposed["adr"]["text"])
        self.assertIn("no PR", proposed["adr"]["text"])
        self.assertIn("no `ready`", proposed["adr"]["text"])
        self.assertFalse(adr.exists())
        self.assertEqual(agents.read_text(), "# Owner\n")
        applied = self._run(*args, "--consent")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(json.loads(applied.stdout)["status"], proposed["status"])
        self.assertEqual(agents.read_bytes(), proposed["text"].encode("utf-8"))
        text = adr.read_text(encoding="utf-8")
        policy = (SKILL / "references/folding-policy.md").read_text(encoding="utf-8")
        self.assertIn(policy[policy.index("- **FOLD-1**"):], text)
        self.assertNotIn("pinned by a doc-contract", text)
        self.assertIn("docs/adr/ai-kit-commit-fold.md", agents.read_text())
        self.assertEqual(self._run(*args, "--consent").returncode, 0)
        self.assertEqual(adr.read_text(), text)
        repeat_preview = self._run(*args, "--preview")
        self.assertEqual(repeat_preview.returncode, 0, repeat_preview.stderr)
        self.assertEqual(json.loads(repeat_preview.stdout)["adr"]["status"], "unchanged")
        adr.write_text(text + "owner edit\n", encoding="utf-8")
        prior_agents = agents.read_text()
        preview = self._run(*args, "--preview")
        self.assertEqual(json.loads(preview.stdout)["adr"]["status"], "drift")
        conflict = self._run(*args, "--consent")
        self.assertNotEqual(conflict.returncode, 0)
        self.assertEqual(agents.read_text(), prior_agents)
        self.assertEqual(adr.read_text(), text + "owner edit\n")

    def test_mixed_line_endings_preview_apply_and_audit_agree(self):
        agents = self.root / "AGENTS.md"
        agents.write_bytes(b"# Owner\r\n\n@AGENTS.local.md\r\n")
        args = ("generate", "--project", str(self.root), "--facts", self._facts("pending", True))
        preview = json.loads(self._run(*args, "--preview").stdout)
        applied = self._run(*args, "--consent")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(agents.read_bytes(), preview["text"].encode())
        original = agents.read_bytes()
        audit_args = ("audit-generated", "--project", str(self.root))
        self.assertEqual(json.loads(self._run(*audit_args).stdout)["block"], "unchanged")
        crlf = original.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        agents.write_bytes(crlf)
        self.assertEqual(json.loads(self._run(*args, "--preview").stdout)["status"], "unchanged")
        self.assertEqual(json.loads(self._run(*audit_args).stdout)["block"], "unchanged")
        self.assertEqual(json.loads(self._run(*args, "--consent").stdout)["status"], "unchanged")
        self.assertEqual(agents.read_bytes(), crlf)
        edited = crlf.replace(b"Simple is not", b"Owner edited", 1)
        agents.write_bytes(edited)
        self.assertEqual(json.loads(self._run(*args, "--preview").stdout)["status"], "conflict")
        self.assertEqual(json.loads(self._run(*audit_args).stdout)["block"], "conflict")
        applied = self._run(*args, "--consent")
        self.assertEqual(json.loads(applied.stdout)["status"], "conflict")
        self.assertEqual(agents.read_bytes(), edited)

    def test_gsd_adr_preflight_and_unconfirmed_facts(self):
        agents = self.root / "AGENTS.md"
        agents.write_text("# Owner\n", encoding="utf-8")
        for facts in (self._facts("pending", False), "{}"):
            run = self._run("generate", "--project", str(self.root), "--consent", "--facts", facts)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertNotIn("docs/adr/ai-kit-commit-fold.md", agents.read_text())
            self.assertFalse((self.root / "docs/adr/ai-kit-commit-fold.md").exists())
        with tempfile.TemporaryDirectory() as outside_dir:
            outside = Path(outside_dir)
            (self.root / "docs/adr").symlink_to(outside, target_is_directory=True)
            before = agents.read_text()
            run = self._run("generate", "--project", str(self.root), "--consent",
                            "--facts", self._facts("pending", True))
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(agents.read_text(), before)
            self.assertEqual(list(outside.iterdir()), [])

    def test_failed_adr_write_does_not_publish_link(self):
        agents = self.root / "AGENTS.md"
        agents.write_text("# Owner\n", encoding="utf-8")
        with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
            generator = importlib.import_module("generate_cmd")
            with (patch.object(generator.bootstrap, "write", side_effect=OSError("disk full")),
                  contextlib.redirect_stderr(io.StringIO())):
                status = generator.main(["generate", "--project", str(self.root),
                                         "--facts", self._facts("pending", True), "--consent"])
        self.assertEqual(status, 1)
        self.assertEqual(agents.read_text(), "# Owner\n")
        self.assertFalse((self.root / "docs/adr/ai-kit-commit-fold.md").exists())

    def test_refused_agents_never_creates_adr(self):
        agents = self.root / "AGENTS.md"
        agents.write_text("<!-- /ai-kit:generated -->\n", encoding="utf-8")
        run = self._run("generate", "--project", str(self.root), "--consent",
                        "--facts", self._facts("pending", True))
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse((self.root / "docs/adr/ai-kit-commit-fold.md").exists())
        self._run("generate", "--project", str(self.root), "--consent",
                  "--facts", self._facts("pending", False))
        agents.write_text("# Owner\n", encoding="utf-8")
        self._run("generate", "--project", str(self.root), "--consent",
                  "--facts", self._facts("pending", False))
        edited = agents.read_text().replace("Simple is not", "Owner edit")
        agents.write_text(edited, encoding="utf-8")
        run = self._run("generate", "--project", str(self.root), "--consent",
                        "--facts", self._facts("pending", True))
        self.assertEqual(json.loads(run.stdout)["status"], "conflict")
        self.assertFalse((self.root / "docs/adr/ai-kit-commit-fold.md").exists())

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
            ("crlf", healthy.replace("\n", "\r\n"), "unchanged"),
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
