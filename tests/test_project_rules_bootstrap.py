"""Bootstrap exercises isolated project files, never host configuration."""

import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/ai-kit-project-rules/scripts/bootstrap.py"


class BootstrapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, HOME=self.tmp.name, AI_KIT_REFUSE_REAL_HOME="1")

    def run_bootstrap(self, *args):
        return subprocess.run(
            ["python3", str(SCRIPT), "--project", str(self.root), *args],
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_consent_and_migration(self):
        (self.root / "CLAUDE.md").write_text("Shared rules\n")
        (self.root / "CLAUDE.local.md").write_text("Private notes\n")
        result = self.run_bootstrap()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(
            sorted(p.name for p in self.root.iterdir()), ["CLAUDE.local.md", "CLAUDE.md"]
        )
        result = self.run_bootstrap("--consent")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Shared rules", (self.root / "AGENTS.md").read_text())
        self.assertIn("@AGENTS.local.md", (self.root / "AGENTS.md").read_text())
        self.assertIn("unverified", result.stdout.lower())
        self.assertIn("Private notes\n", (self.root / "AGENTS.local.md").read_text())
        self.assertFalse((self.root / "CLAUDE.md").exists())
        self.assertIn("AGENTS.local.md", (self.root / ".gitignore").read_text())

    def test_runbook_drift_and_opencode_jsonc(self):
        config = self.root / "opencode.jsonc"
        config.write_text('{\n  // preserve me\n  "instructions": ["other.md"],\n  "x": 4,\n}\n')
        result = self.run_bootstrap("--consent", "--host", "opencode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("// preserve me", config.read_text())
        self.assertIn('"x": 4,', config.read_text())
        for name in ("other.md", "AGENTS.md", "AGENTS.local.md"):
            self.assertIn('"' + name + '"', config.read_text())
        book = self.root / "docs/run-book/instruction-files.md"
        text = book.read_text()
        before = config.read_bytes()
        self.assertEqual(self.run_bootstrap("--consent", "--host", "opencode").returncode, 0)
        self.assertEqual(book.read_text(), text)
        self.assertEqual(config.read_bytes(), before)
        book.write_text(text + "owner edit\n")
        result = self.run_bootstrap("--consent", "--host", "opencode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(book.read_text().endswith("owner edit\n"))
        self.assertIn("drift", result.stdout.lower())

    def test_owned_document_statuses_and_runbook_return(self):
        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(sys.path.remove, str(SCRIPT.parent))
        bootstrap = importlib.import_module("bootstrap")
        relative = "docs/run-book/example.md"
        document = self.root / relative
        self.assertEqual(
            bootstrap.owned_document(self.root, relative, "example", "one")[0], "insert"
        )
        self.assertFalse(document.exists())
        self.assertEqual(bootstrap.runbook_topic(self.root, "example", "one"), "written")
        self.assertEqual(
            bootstrap.owned_document(self.root, relative, "example", "one")[0], "unchanged"
        )
        self.assertEqual(
            bootstrap.owned_document(self.root, relative, "example", "two")[0], "update"
        )
        self.assertEqual(bootstrap.runbook_topic(self.root, "example", "two"), "written")
        document.write_text(document.read_text() + "owner edit\n")
        self.assertEqual(
            bootstrap.owned_document(self.root, relative, "example", "two")[0], "drift"
        )
        self.assertEqual(bootstrap.runbook_topic(self.root, "example", "two"), "drift")

    def test_reappearance_and_invalid_config(self):
        (self.root / "AGENTS.md").write_text("existing\n")
        (self.root / "CLAUDE.md").write_text("returned\n")
        result = self.run_bootstrap("--audit")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("critical", result.stdout.lower())
        config = self.root / "opencode.jsonc"
        config.write_text("{invalid")
        result = self.run_bootstrap("--consent", "--host", "opencode")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(config.read_text(), "{invalid")
        self.assertTrue((self.root / "CLAUDE.md").exists())

    def test_standalone_copy_and_detected_opencode_preserve_comments(self):
        import shutil

        installed = self.root / "installed" / "ai-kit-project-rules"
        shutil.copytree(SCRIPT.parents[3] / "dist/skills/ai-kit-project-rules", installed)
        scripts = installed / "scripts"
        project = self.root / "project"
        project.mkdir()
        config = project / "opencode.jsonc"
        config.write_text('{\n  "instructions": ["other.md", /* keep this */],\n}\n')
        result = subprocess.run(
            ["python3", str(scripts / "bootstrap.py"), "--project", str(project), "--consent"],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("/* keep this */", config.read_text())
        self.assertIn('"AGENTS.local.md"', config.read_text())

    def test_ambiguous_config_and_symlink_refused_before_writes(self):
        (self.root / "CLAUDE.md").write_text("shared")
        (self.root / "opencode.json").write_text("{}")
        (self.root / "opencode.jsonc").write_text("{}")
        result = self.run_bootstrap("--consent", "--host", "opencode")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "AGENTS.md").exists())
        (self.root / "opencode.json").unlink()
        (self.root / "CLAUDE.md").unlink()
        (self.root / "CLAUDE.md").symlink_to("opencode.jsonc")
        result = self.run_bootstrap("--consent", "--host", "opencode")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_retry_after_late_write_failure_does_not_duplicate(self):
        (self.root / "CLAUDE.md").write_text("shared unique\n")
        (self.root / "CLAUDE.local.md").write_text("private unique\n")
        (self.root / "opencode.jsonc").write_text("{}")
        code = """import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
import bootstrap
root = Path(sys.argv[2])
original = bootstrap.write
def fail(path, text):
    if path.name == "opencode.jsonc":
        raise OSError("injected write failure")
    return original(path, text)
with patch.object(bootstrap, "write", fail):
    try:
        bootstrap.bootstrap(root, ["opencode"])
    except OSError:
        pass
    else:
        raise AssertionError("failure not injected")
bootstrap.bootstrap(root, ["opencode"])
"""
        result = subprocess.run(
            ["python3", "-c", code, str(SCRIPT.parent), str(self.root)],
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "AGENTS.md").read_text().count("shared unique"), 1)
        self.assertEqual((self.root / "AGENTS.local.md").read_text().count("private unique"), 1)

    def test_tracked_migration_leaves_index_untouched(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, env=self.env)
        (self.root / "CLAUDE.md").write_text("shared\n")
        subprocess.run(["git", "-C", str(self.root), "add", "CLAUDE.md"], check=True, env=self.env)
        index = self.root / ".git/index"
        before = index.read_bytes()
        result = self.run_bootstrap("--consent")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(index.read_bytes(), before)
        self.assertFalse((self.root / "CLAUDE.md").exists())

    def test_real_linked_worktree_and_copy_drift(self):
        main = self.root / "main"
        main.mkdir()
        subprocess.run(["git", "init", "-q", str(main)], check=True, env=self.env)
        subprocess.run(
            [
                "git",
                "-C",
                str(main),
                "-c",
                "user.name=test",
                "-c",
                "user.email=test@example.test",
                "commit",
                "--allow-empty",
                "-qm",
                "init",
            ],
            check=True,
            env=self.env,
        )
        (main / "AGENTS.local.md").write_text("private\n")
        wt = self.root / "linked"
        subprocess.run(
            ["git", "-C", str(main), "worktree", "add", "-q", "-b", "work", str(wt)],
            check=True,
            env=self.env,
        )
        self.root = wt
        result = self.run_bootstrap("--consent")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((wt / "AGENTS.local.md").is_symlink())
        self.assertEqual((wt / "AGENTS.local.md").read_text(), "private\n")
        (wt / "AGENTS.local.md").unlink()
        (wt / ".planning").mkdir()
        (wt / ".planning/config.json").write_text(json.dumps({"claude_md_path": "AGENTS.local.md"}))
        result = self.run_bootstrap("--consent")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((wt / "AGENTS.local.md").is_symlink())
        (wt / "AGENTS.local.md").write_text("changed\n")
        result = self.run_bootstrap("--audit")
        self.assertIn("drift", result.stdout.lower())


if __name__ == "__main__":
    unittest.main()
