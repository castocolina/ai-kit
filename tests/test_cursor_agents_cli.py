import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "tools" / "setup.py"


class CursorAgentsCLI(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.project = self.base / "project"
        self.project.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), AI_KIT_DIR=str(ROOT))

    def run_cli(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(SETUP), *args],
            cwd=cwd or self.project,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_install_reconfigure_uninstall_and_dry_run(self):
        agent = self.project / ".cursor/agents/composer-worker.md"
        args = ("install", "--headless", "--cursor-agents", "composer-worker")
        self.assertEqual(self.run_cli(*args, "--dry-run").returncode, 0)
        self.assertFalse(agent.parent.exists())
        self.assertEqual(self.run_cli(*args).returncode, 0)
        self.assertEqual(agent.resolve(), ROOT / "cursor-agents/composer-worker.md")
        self.assertEqual(
            self.run_cli("reconfigure", "--headless", "--cursor-agents", "all").returncode, 0
        )
        self.assertEqual(
            self.run_cli("uninstall", "--cursor-agents", "composer-worker", "--dry-run").returncode,
            0,
        )
        self.assertTrue(agent.is_symlink())
        self.assertEqual(
            self.run_cli("uninstall", "--cursor-agents", "composer-worker").returncode, 0
        )
        self.assertFalse(agent.is_symlink())
        self.assertTrue((agent.parent / "grok-worker.md").is_symlink())
        self.assertFalse((self.home / ".cursor").exists())

    def test_unknown_before_mutation(self):
        result = self.run_cli("install", "--headless", "--cursor-agents", "composer-worker,nope")
        self.assertEqual(result.returncode, 1)
        self.assertIn("nope", result.stderr)
        self.assertFalse((self.project / ".cursor").exists())

    def test_preserves_conflicts_and_foreign_links(self):
        dest = self.project / ".cursor/agents"
        dest.mkdir(parents=True)
        (dest / "composer-worker.md").write_text("mine")
        (dest / "grok-worker.md").symlink_to(self.base / "missing")
        self.run_cli("install", "--headless", "--cursor-agents", "all")
        self.run_cli("uninstall", "--cursor-agents", "all")
        self.assertEqual((dest / "composer-worker.md").read_text(), "mine")
        self.assertTrue((dest / "grok-worker.md").is_symlink())

    def test_refuses_symlinked_directories_and_home(self):
        outside = self.base / "outside"
        outside.mkdir()
        (self.project / ".cursor").symlink_to(outside, target_is_directory=True)
        self.assertNotEqual(
            self.run_cli("install", "--headless", "--cursor-agents", "all").returncode, 0
        )
        self.assertEqual(list(outside.iterdir()), [])
        self.assertNotEqual(
            self.run_cli(
                "install", "--headless", "--cursor-agents", "all", cwd=self.home
            ).returncode,
            0,
        )

    def test_agents_directory_symlink_and_other_checkout_link(self):
        cursor = self.project / ".cursor"
        cursor.mkdir()
        outside = self.base / "outside"
        outside.mkdir()
        agents = cursor / "agents"
        agents.symlink_to(outside, target_is_directory=True)
        self.assertNotEqual(self.run_cli("uninstall", "--cursor-agents", "all").returncode, 0)
        self.assertNotEqual(
            self.run_cli("install", "--headless", "--cursor-agents", "all").returncode, 0
        )
        agents.unlink()
        agents.mkdir()
        foreign = agents / "composer-worker.md"
        foreign.symlink_to(self.base / "other-checkout/cursor-agents/composer-worker.md")
        self.assertEqual(self.run_cli("uninstall", "--cursor-agents", "all").returncode, 0)
        self.assertTrue(foreign.is_symlink())

    def test_uninstall_preserves_relative_and_lexically_matching_links(self):
        dest = self.project / ".cursor/agents"
        dest.mkdir(parents=True)
        link = dest / "composer-worker.md"
        target = ROOT / "cursor-agents/composer-worker.md"
        values = (os.path.relpath(target, dest), str(target.parent / "alias/../composer-worker.md"))
        for value in values:
            with self.subTest(value=value):
                link.symlink_to(value)
                result = self.run_cli("uninstall", "--cursor-agents", "composer-worker")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(link.is_symlink())
                link.unlink()

    def test_directory_conflicts_fail_without_traceback_even_in_dry_run(self):
        for relative in (".cursor", ".cursor/agents"):
            with self.subTest(relative=relative):
                path = self.project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("foreign")
                try:
                    for dry in ((), ("--dry-run",)):
                        result = self.run_cli(
                            "install", "--headless", "--cursor-agents", "all", *dry
                        )
                        self.assertNotEqual(result.returncode, 0)
                        self.assertNotIn("Traceback", result.stderr)
                finally:
                    path.unlink()

    def test_mixed_statusline_rejected_before_host_detection(self):
        result = self.run_cli("install", "--headless", "--cursor-agents", "all",
                              "--with-statusline=not-a-host")
        self.assertIn("dedicated operation", result.stderr)

    def test_local_install_script_forwards_selector(self):
        result = subprocess.run(
            [
                "bash",
                str(ROOT / "tools/install.sh"),
                "install",
                "--headless",
                "--cursor-agents",
                "composer-worker",
            ],
            cwd=self.project,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.project / ".cursor/agents/composer-worker.md").is_symlink())
        self.assertFalse((self.home / ".claude").exists())

    def test_no_global_actions_mixed(self):
        result = self.run_cli("install", "--headless", "--cursor-agents", "all", "--skills", "all")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.project / ".cursor").exists())
        self.assertFalse((self.home / ".claude").exists())
