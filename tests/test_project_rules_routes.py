"""Exercise the public project-rules entry against real scripts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parents[1] / "skills/ai-kit-project-rules/ai-kit-project-rules.py"


class ProjectRulesRoutes(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ENTRY), *map(str, args)],
            capture_output=True, text=True, check=False,
        )

    def test_audit_and_migration_project_match_positional_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Synthetic project\n\n## Getting started\n")
            (root / "CLAUDE.md").write_text("# Project instructions\n")
            for command in ("audit", "migration"):
                with self.subTest(command=command):
                    flagged = self.run_cli(command, "--project", root)
                    positional = self.run_cli(command, root)
                    self.assertEqual(flagged.returncode, 0, flagged.stderr)
                    self.assertEqual(positional.returncode, 0, positional.stderr)
                    report = json.loads(flagged.stdout)
                    self.assertEqual(report, json.loads(positional.stdout))
                    if command == "audit":
                        self.assertEqual(report["readme"]["status"], "present")
                        self.assertTrue(report["readme"]["has_title"])
                        self.assertEqual(report["readme"]["headings"], ["Getting started"])
                    else:
                        self.assertTrue(report["needs_migration"])
                        self.assertEqual(report["files"], ["CLAUDE.md"])
            self.assertEqual({path.name for path in root.iterdir()}, {"README.md", "CLAUDE.md"})

    def test_audit_and_migration_reject_invalid_project_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cases = (
                ("--project",),
                ("--project", root / "missing"),
                ("--project", root, "extra"),
                (root, "extra"),
                (root, "--project", root),
                ("--project", root, "--project", root),
                ("--project", root, "--unknown"),
            )
            for command in ("audit", "migration"):
                for args in cases:
                    with self.subTest(command=command, args=args):
                        result = self.run_cli(command, *args)
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertIn("error:", result.stderr)
                        self.assertEqual(result.stdout, "")

    def test_areas_preview_and_hook_consent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = self.run_cli("areas", "--project", root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("proposals", json.loads(result.stdout))
            self.assertEqual(list(root.iterdir()), [])
            denied = self.run_cli("areas", "--project", root, "--install-hooks")
            self.assertEqual(denied.returncode, 1)
            self.assertIn("requires --consent", denied.stderr)

    def test_playbook_routes_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = [
                (("list",), 0, "session-start"),
                (("show", "missing"), 1, "unknown event"),
                (("propose", "--root", root), 0, '"proposals"'),
                (("hook-target", "ruff"), 0, "make ruff"),
                (("redacted-search", "--source", root / "missing"), 1, "evidence unreadable"),
                (("inventory", root, root / "missing"), 1, "lifecycle check unresolved"),
                (("scan", root, "bad", "bad"), 1, '"clear": false'),
                (("nonsense",), 2, "unknown"),
            ]
            for args, code, text in tests:
                with self.subTest(args=args):
                    result = self.run_cli("playbooks", *args)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertIn(text, result.stdout + result.stderr)
            self.assertEqual(list(root.iterdir()), [])

    def test_playbook_markers_route(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "markers.jsonl"
            source.write_text(
                '{"kind":"intake","id":"item-1","status":"deferred","consent":true}\n',
                encoding="utf-8",
            )
            result = self.run_cli("playbooks", "markers", "--source", source)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {
                "schema_version": 1,
                "markers": [{"kind": "intake", "id": "item-1", "status": "deferred"}],
            })

    def test_delegated_rejects_symlink_escape(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            (root / "link").symlink_to(outside, target_is_directory=True)
            result = self.run_cli(
                "mode", "delegated", root, "--mutate", "--assign", "agents=link/file"
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("assignment leaves repository", result.stderr)


if __name__ == "__main__":
    unittest.main()
