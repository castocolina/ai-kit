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
