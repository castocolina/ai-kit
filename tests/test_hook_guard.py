"""Synthetic tests for the opt-in complex-command guard."""

import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "hooks"))
guard = importlib.import_module("guard")


class GuardTests(unittest.TestCase):
    def test_complex_shapes_and_controls(self):
        for command in ("cat <<EOF\ntext\nEOF", "(echo hi)", "echo $(pwd)",
                        "cd src", "a && b && c", "a | b | c", "a; b; c",
                        "a || b || c", "a >> out && b"):
            with self.subTest(command=command):
                self.assertTrue(guard.reason(command))
        for command in ("cmd | head", "a && b", "echo 'cd x'", "echo '$(pwd)'",
                        "echo 'a | b | c'", "echo hi >> out"):
            with self.subTest(command=command):
                self.assertIsNone(guard.reason(command))

    def test_reason_preserves_token_and_command_precedence(self):
        self.assertEqual(guard.reason('echo "$(pwd)"; cd src'), "changes directory")
        self.assertEqual(guard.reason("echo '$(pwd)' && cat <<EOF"), "uses a heredoc")
        self.assertEqual(guard.reason('echo "$(pwd)" && (echo hi)'),
                         "uses command substitution")
        self.assertEqual(guard.reason("a >> out && b && c"), "appends output in a chain")
        self.assertEqual(guard.reason("a && b && c", True), "chains multiple commands")

    def test_actions_require_proven_adapter_and_separate_trust(self):
        for action in ("deny", "ask"):
            with self.subTest(action=action):
                self.assertEqual(guard.evaluate("cd src", action, "claude", {"claude"})[0],
                                 "advise")
                result, message = guard.evaluate("cd src", action, "claude", {"claude"},
                                                 trusted=True)
                self.assertEqual(result, action)
                for option in ("drop the cd", "absolute paths", "tmp/", "split"):
                    self.assertIn(option, message.lower())
                self.assertEqual(guard.evaluate("cd src", action, "pi", {"claude"},
                                                trusted=True)[0], "advise")
        self.assertEqual(guard.evaluate("a && b", "deny", "claude", {"claude"},
                                        trusted=True), ("none", ""))

    def test_claude_guard_opt_in_advises_without_project_authority(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root) / "project"
            config = project / ".aikit"
            config.mkdir(parents=True)
            (config / "config.toml").write_text(
                '[hooks.enabled]\nguard = true\n[hooks.guard]\naction = "deny"\n',
                encoding="utf-8")
            env = dict(os.environ, HOME=root, XDG_CONFIG_HOME=root, XDG_RUNTIME_DIR=root,
                       PATH="")
            script = Path(__file__).resolve().parents[1] / "tools/hooks/claude_tool_advisor.py"
            payload = {"cwd": str(project), "tool_name": "Bash",
                       "tool_input": {"command": "cd src"}}
            result = subprocess.run([sys.executable, str(script)], input=json.dumps(payload),
                                    text=True, capture_output=True, cwd=project, env=env,
                                    check=True, timeout=10)
            output = json.loads(result.stdout)["hookSpecificOutput"]
            self.assertIn("guard", output["additionalContext"])
            self.assertNotIn("permissionDecision", output)

    def test_claude_default_is_silent_and_threshold_is_respected(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root) / "project"
            config = project / ".aikit"
            config.mkdir(parents=True)
            env = dict(os.environ, HOME=root, XDG_CONFIG_HOME=root, XDG_RUNTIME_DIR=root,
                       PATH="")
            script = Path(__file__).resolve().parents[1] / "tools/hooks/claude_tool_advisor.py"
            payload = json.dumps({"cwd": str(project), "tool_name": "Bash",
                                  "tool_input": {"command": "a && b && c"}})
            def run():
                result = subprocess.run([sys.executable, str(script)], input=payload, text=True,
                                        capture_output=True, cwd=project, env=env, check=True,
                                        timeout=10)
                return json.loads(result.stdout)
            self.assertEqual(run(), {})
            (config / "config.toml").write_text(
                '[hooks.enabled]\nguard = true\n[hooks.guard]\nsegment_threshold = 4\n',
                encoding="utf-8")
            self.assertEqual(run(), {})

    def test_pi_guard_respects_payload_project_switch(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root) / "project"
            config = project / ".aikit"
            config.mkdir(parents=True)
            settings = config / "config.toml"
            settings.write_text('[hooks.enabled]\nguard = true\ntool-advisor = false\n')
            env = dict(os.environ, HOME=root, XDG_CONFIG_HOME=root, XDG_RUNTIME_DIR=root,
                       PATH="")
            script = Path(__file__).resolve().parents[1] / "tools/hooks/dispatcher.py"
            payload = {"cwd": str(project), "toolName": "bash", "input": {"command": "cd src"}}
            def run():
                result = subprocess.run([sys.executable, str(script), "pi"],
                                        input=json.dumps(payload), text=True, capture_output=True,
                                        cwd=root, env=env, check=True, timeout=10)
                return json.loads(result.stdout)
            self.assertIn("guard", " ".join(run()["lines"]))
            settings.write_text('[hooks.enabled]\nguard = false\ntool-advisor = false\n')
            self.assertEqual(run()["lines"], [])

    def test_encoders_use_documented_fields(self):
        for action in ("deny", "ask"):
            self.assertEqual(guard.encode(action, "reason", "claude"), {
                "hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": action,
                                       "permissionDecisionReason": "reason"}})
            self.assertEqual(guard.encode(action, "reason", "cursor"),
                             {"permission": action, "agent_message": "reason"})
        self.assertNotIn("permissionDecision", str(guard.encode("advise", "reason", "claude")))

    def test_segment_threshold(self):
        self.assertEqual(guard.evaluate("a && b && c", segment_threshold=4), ("none", ""))
        self.assertEqual(guard.evaluate("a && b && c && d", segment_threshold=4)[0], "advise")


if __name__ == "__main__":
    unittest.main()
