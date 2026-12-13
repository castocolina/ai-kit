"""Black-box tests for the fail-open decision-probe SessionStart hook."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "tools" / "hooks"
SCRIPT = HOOKS / "claude_decision_probe.py"
STUB = ROOT / "tests" / "fixtures" / "precompact" / "stub_client.py"


class DecisionProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.bin = self.base / "bin"
        self.bin.mkdir()
        for executable in ("python3",):
            os.symlink(sys.executable, self.bin / executable)
        self.env = {"PATH": str(self.bin), "HOME": str(self.base / "home"),
                    "XDG_CONFIG_HOME": str(self.base / "config"),
                    "XDG_CACHE_HOME": str(self.base / "cache"),
                    "XDG_RUNTIME_DIR": str(self.base / "runtime"),
                    "AI_KIT_PRECOMPACT_CLIENT": str(STUB)}
        for key in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR"):
            Path(self.env[key]).mkdir(parents=True)
        os.chmod(self.env["XDG_RUNTIME_DIR"], 0o700)

    def _enable_personally(self):
        config = Path(self.env["XDG_CONFIG_HOME"]) / "ai-kit" / "config.toml"
        config.parent.mkdir(exist_ok=True)
        config.write_text("[hooks.enabled]\ndecision-probe = true\n", encoding="utf-8")

    def run_probe(self, mode="up", script=SCRIPT, payload=None):
        env = dict(self.env)
        env["STUB_PROBE"] = mode
        return subprocess.run([sys.executable, "-S", str(script)], input=json.dumps(
            payload or {"hook_event_name": "SessionStart", "source": "startup"}),
            # A scratch cwd, never the repo's own .aikit/config.toml (WR-502).
            text=True, capture_output=True, env=env, timeout=8, check=False, cwd=self.base)

    def test_probe_tracer_names_laya(self):
        self._enable_personally()
        proc = self.run_probe()
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))
        output = json.loads(proc.stdout)
        self.assertEqual(set(output), {"systemMessage", "hookSpecificOutput"})
        self.assertEqual(set(output["hookSpecificOutput"]), {"hookEventName", "additionalContext"})
        self.assertEqual(output["hookSpecificOutput"]["hookEventName"], "SessionStart")
        user = output["systemMessage"]
        context = output["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(user.isascii() and "\n" not in user and len(user) <= 200)
        for text in (user, context):
            for name in ("classifier", "laya", "typesafe"):
                self.assertIn(name, text)
            self.assertNotIn("127.0.0.1", text)
            self.assertNotIn("api.example", text)

    def test_probe_nothing_usable_gives_empty(self):
        self._enable_personally()
        for mode in ("down", "pinned_down", "consent_needed"):
            with self.subTest(mode=mode):
                proc = self.run_probe(mode)
                self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "{}", ""))

    def test_probe_timeout_gives_empty_within_bound(self):
        self._enable_personally()
        started = time.monotonic()
        proc = self.run_probe("hang")
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "{}", ""))
        self.assertLess(time.monotonic() - started, 3.5)

    def test_probe_missing_client_gives_empty(self):
        install_hooks = self.base / "install" / "tools" / "hooks"
        install_hooks.mkdir(parents=True)
        for source in HOOKS.glob("*.py"):
            shutil.copy(source, install_hooks / source.name)
        env = dict(self.env)
        env.pop("AI_KIT_PRECOMPACT_CLIENT")
        proc = subprocess.run([sys.executable, "-S", str(install_hooks / SCRIPT.name)],
                              input='{"source":"startup"}', text=True, capture_output=True,
                              env=env, timeout=5, check=False, cwd=self.base)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "{}", ""))

    def copy_probe_away(self):
        """The probe, its session-start import and the core copied outside the checkout."""
        install = self.base / "elsewhere" / "tools" / "hooks"
        install.mkdir(parents=True)
        for name in ("claude_decision_probe.py", "claude_session_start.py", "precompact_core.py",
                     "hook_settings.py"):
            shutil.copy(HOOKS / name, install / name)
        return install / SCRIPT.name

    def run_copied(self, script, env):
        return subprocess.run([sys.executable, "-S", str(script)], input="", text=True,
                              capture_output=True, env=env, timeout=8, check=False,
                              cwd=self.base)

    def test_copied_probe_jev_absent_everywhere_gives_empty(self):
        script = self.copy_probe_away()
        env = dict(self.env)
        env.pop("AI_KIT_PRECOMPACT_CLIENT")
        proc = self.run_copied(script, env)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "{}", ""))

    def test_personal_opt_out_prevents_probe(self):
        config = Path(self.env["XDG_CONFIG_HOME"]) / "ai-kit" / "config.toml"
        config.parent.mkdir()
        config.write_text("[hooks.enabled]\ndecision-probe = false\n", encoding="utf-8")
        self.assertEqual(self.run_probe().stdout, "{}")

    def test_project_opt_out_overrides_personal_opt_in(self):
        self._enable_personally()
        project = self.base / ".aikit" / "config.toml"
        project.parent.mkdir()
        project.write_text("[hooks.enabled]\ndecision-probe = false\n", encoding="utf-8")
        proc = self.run_probe(payload={"cwd": str(self.base)})
        self.assertEqual(proc.stdout, "{}")

    def test_project_opt_in_does_not_override_personal_default(self):
        project = self.base / ".aikit" / "config.toml"
        project.parent.mkdir()
        project.write_text("[hooks.enabled]\ndecision-probe = true\n", encoding="utf-8")
        proc = subprocess.run([sys.executable, "-S", str(SCRIPT)], input='{"cwd":"' +
                               str(self.base) + '"}', text=True, capture_output=True,
                               env=self.env, timeout=8, check=False, cwd=self.base)
        self.assertEqual(proc.stdout, "{}")

    def test_copied_probe_finds_installed_copy_control(self):
        """Non-vacuity control: the same copy with a stub installed in HOME's skills dir
        reports the backends, so the empty result above is absence, not a broken hook."""
        script = self.copy_probe_away()
        self._enable_personally()
        env = dict(self.env)
        env.pop("AI_KIT_PRECOMPACT_CLIENT")
        scripts = self.base / "home" / ".claude" / "skills" / "jev-fast-decision" / "scripts"
        scripts.mkdir(parents=True)
        shutil.copy(STUB, scripts / "jev_review.py")
        proc = self.run_copied(script, env)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("hookSpecificOutput", json.loads(proc.stdout))


if __name__ == "__main__":
    unittest.main()
