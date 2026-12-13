"""Synthetic tests for the hook dispatcher; no host or model is started."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parents[1] / "tools" / "hooks"
sys.path.insert(0, str(HOOKS))


class DispatcherTests(unittest.TestCase):
    def test_entrypoints_use_payload_project_switches(self):
        with tempfile.TemporaryDirectory() as root:
            project = Path(root) / "project"
            config = project / ".aikit"
            config.mkdir(parents=True)
            (config / "config.toml").write_text(
                '[hooks.enabled]\nsession-briefing = false\ntool-advisor = false\n',
                encoding="utf-8")
            env = dict(os.environ, HOME=root, XDG_CONFIG_HOME=root, XDG_RUNTIME_DIR=root,
                       PATH="")
            for script, payload in (
                ("claude_session_start.py", {"cwd": str(project)}),
                ("cursor_session_start.py", {"cwd": str(project)}),
                ("claude_tool_advisor.py", {"cwd": str(project), "tool_name": "Bash",
                                            "tool_input": {"command": "git commit -m test"}}),
                ("dispatcher.py", {"cwd": str(project), "toolName": "bash",
                                   "input": {"command": "git commit -m test"}}),
            ):
                with self.subTest(script=script):
                    args = [sys.executable, str(HOOKS / script)]
                    if script == "dispatcher.py":
                        args.append("pi")
                    result = subprocess.run(args, input=json.dumps(payload), text=True,
                                            capture_output=True, cwd=root, env=env,
                                            check=True, timeout=10)
                    output = json.loads(result.stdout)
                    self.assertFalse(output.get("lines") or output.get("hookSpecificOutput")
                                     or output.get("additional_context")
                                     or output.get("systemMessage"))

    def test_claude_tool_entry_emits_fold_advice(self):
        with tempfile.TemporaryDirectory() as root:
            env = dict(os.environ, HOME=root, XDG_CONFIG_HOME=root, XDG_RUNTIME_DIR=root,
                       PATH="")
            payload = {"cwd": root, "tool_name": "Bash",
                       "tool_input": {"command": "git commit -m test"}}
            result = subprocess.run([sys.executable, str(HOOKS / "claude_tool_advisor.py")],
                                    input=json.dumps(payload), text=True, capture_output=True,
                                    cwd=root, env=env, check=True, timeout=10)
            output = json.loads(result.stdout)
            self.assertIn("fold", output["hookSpecificOutput"]["additionalContext"].lower())
            self.assertNotIn("permissionDecision", str(output))

    def test_fold_advice_requires_shell_tool(self):
        import dispatcher

        event = {"tool_name": "Read", "tool_input": {"command": "git push"}}
        with mock.patch.object(dispatcher, "enabled", return_value=True):
            self.assertEqual(dispatcher.dispatch(event, {}, "tool")["lines"], [])

    def test_compact_project_switch_cannot_enable_personal_work(self):
        import dispatcher

        with tempfile.TemporaryDirectory() as root:
            project = Path(root) / "project"
            local = project / ".aikit"
            local.mkdir(parents=True)
            (local / "config.toml").write_text('[hooks.enabled]\nprecompact = true\n')
            env = {"HOME": root, "XDG_CONFIG_HOME": root}
            self.assertFalse(dispatcher.personal_precompact_enabled(
                {"directory": str(project)}, env))
            user = Path(root) / "ai-kit"
            user.mkdir()
            (user / "config.toml").write_text('[hooks.enabled]\nprecompact = true\n')
            (local / "config.toml").write_text('[hooks.enabled]\nprecompact = false\n')
            self.assertFalse(dispatcher.personal_precompact_enabled(
                {"directory": str(project)}, env))
            self.assertEqual(dispatcher.dispatch({"directory": str(project), "duration": 1},
                                                 env, "compact")["lines"], [])

    def test_launch_mode_evidence_and_unknown(self):
        import dispatcher

        self.assertEqual(dispatcher.launch_mode({"agent_id": "a"}, {}), ("subagent", "agent"))
        self.assertEqual(dispatcher.launch_mode({}, {"HERDR_ENV": "1"}), ("herdr", "herdr"))
        self.assertEqual(dispatcher.launch_mode({}, {"AI_KIT_RUN_CONTEXT": "subprocess"}),
                         ("subprocess", "env"))
        self.assertEqual(dispatcher.launch_mode({"agent_id": "a"},
                                               {"AI_KIT_RUN_CONTEXT": "unknown"}),
                         ("direct", "default"))

    def test_commit_advice_obeys_switch(self):
        import dispatcher

        event = {"tool_name": "Bash", "tool_input": {"command": "git commit -m test"}}
        with mock.patch.object(dispatcher, "enabled", return_value=True):
            result = dispatcher.dispatch(event, {}, "tool")
        self.assertIn("fold", " ".join(result["lines"]).lower())
        with mock.patch.object(dispatcher, "enabled", return_value=False):
            result = dispatcher.dispatch(event, {}, "tool")
        self.assertEqual(result["lines"], [])

    def test_failed_check_and_stop_are_advice_only(self):
        import dispatcher

        with mock.patch.object(dispatcher, "enabled", return_value=True):
            failed = dispatcher.dispatch({"check": "pyright"}, {}, "failed")
            stopped = dispatcher.dispatch({}, {}, "stop")
        self.assertIn("make pyright", failed["message"])
        self.assertNotIn("make validate", failed["message"])
        self.assertIn("RULE-29", stopped["message"])
        self.assertNotIn("decision", stopped)

    def test_claude_failure_and_stop_adapter(self):
        with tempfile.TemporaryDirectory() as root:
            env = dict(os.environ, HOME=root, XDG_CONFIG_HOME=root, PATH="")
            def invoke(payload):
                result = subprocess.run([sys.executable, str(HOOKS / "dispatcher.py"), "claude"],
                                        input=json.dumps(payload), text=True, capture_output=True,
                                        cwd=root, env=env, check=True, timeout=10)
                return json.loads(result.stdout)

            failure = {"cwd": root, "hook_event_name": "PostToolUseFailure",
                       "tool_name": "Bash", "tool_input": {"command": "git -C repo commit -m test"},
                       "error": "Exit code 1\n- hook id: pyright\n- hook id: ruff"}
            output = invoke(failure)
            self.assertIn("make pyright", output["hookSpecificOutput"]["additionalContext"])
            self.assertNotIn("make ruff", str(output))
            for change in (
                {"is_interrupt": True}, {"tool_name": "Read"},
                {"tool_input": {"command": "echo git commit"}},
                {"tool_input": {"command": "git log --grep=commit"}},
                {"tool_input": {"command": "git commit && false"}},
                {"tool_input": {"command": "git commit |"}},
                {"tool_input": {"command": "git commit -m 'test' " + "x" * 17000}},
                {"tool_input": {"command": "git -C repo status commit"}},
                {"error": "Exit code 0\n- hook id: pyright"},
                {"error": "other error\n- hook id: pyright"},
                {"error": "Exit code 1\ntext - hook id: pyright"},
                {"error": "Exit code 1\n- hook id: unknown"},
            ):
                with self.subTest(change=change):
                    self.assertEqual(invoke({**failure, **change}), {})
            for event in ("Stop", "SubagentStop"):
                output = invoke({"cwd": root, "hook_event_name": event})
                self.assertEqual(set(output), {"systemMessage"})
                self.assertIn("leftover", output["systemMessage"])
            config = Path(root) / "ai-kit"
            config.mkdir()
            (config / "config.toml").write_text(
                '[hooks.enabled]\nsession-briefing = false\ntool-reminder = false\n')
            self.assertEqual(invoke(failure), {})
            self.assertEqual(invoke({"cwd": root, "hook_event_name": "Stop"}), {})

    def test_untrusted_agentless_configuration_never_runs(self):
        import dispatcher

        with mock.patch("subprocess.run", side_effect=AssertionError("must not execute")):
            result = dispatcher.dispatch({"run": ["./danger"]}, dict(os.environ), "agentless")
        self.assertEqual(result["lines"], [])

    def test_agentless_requires_personal_consent_and_exact_project_prefix(self):
        import dispatcher

        with tempfile.TemporaryDirectory() as root:
            project = Path(root) / "project"
            local = project / ".aikit"
            local.mkdir(parents=True)
            script = project / "run"
            script.write_text("#!/bin/sh\nprintf '%s' \"$1\" > result\n")
            script.chmod(0o700)
            (local / "config.toml").write_text('[hooks]\nagentless = [["./run", "allowed"]]\n')
            env = {"HOME": root, "XDG_CONFIG_HOME": root, "PATH": "/usr/bin:/bin"}
            payload = {"cwd": str(project), "run": ["./run", "allowed"]}
            dispatcher.dispatch(payload, env, "agentless")
            self.assertFalse((project / "result").exists())
            user = Path(root) / "ai-kit"
            user.mkdir()
            (user / "config.toml").write_text(
                '[hooks.agentless]\n' + json.dumps(str(project)) + ' = [["./run", "allowed"]]\n')
            dispatcher.dispatch({**payload, "run": ["./run", "other"]}, env, "agentless")
            self.assertFalse((project / "result").exists())
            dispatcher.dispatch(payload, env, "agentless")
            self.assertEqual((project / "result").read_text(), "allowed")
            (project / "result").unlink()
            script.unlink()
            script.symlink_to("/bin/echo")
            dispatcher.dispatch(payload, env, "agentless")
            self.assertFalse((project / "result").exists())

    def test_project_cannot_enable_model_work(self):
        import dispatcher
        import hook_settings

        with (mock.patch.object(hook_settings, "user_config_path", return_value="/nonexistent"),
              mock.patch.object(hook_settings, "enabled", return_value=True)):
            self.assertFalse(dispatcher.personal_precompact_enabled())

    def test_compaction_structured_metrics_validate_both_fields(self):
        import dispatcher

        with mock.patch.object(dispatcher, "personal_precompact_enabled", return_value=True):
            for window, duration in ((0, 1), (1.5, 1), (True, 1), (100, -1),
                                     (100, float("nan")), (100, float("inf"))):
                with self.subTest(window=window, duration=duration):
                    result = dispatcher.dispatch(
                        {"window_size": window, "inferred_hook_elapsed_ms": duration},
                        {}, "compact")
                    self.assertNotIn("metrics", result)
            result = dispatcher.dispatch({"window_size": 100, "inferred_hook_elapsed_ms": 1.5,
                                          "session_id": "private", "cwd": "/private"},
                                         {}, "compact")
            self.assertEqual(
                result["metrics"], {"window_size": 100, "inferred_hook_elapsed_ms": 1.5})

    def test_compaction_uses_only_supplied_metrics(self):
        import dispatcher

        with mock.patch.object(dispatcher, "personal_precompact_enabled", return_value=True):
            result = dispatcher.dispatch({"window_size": 123, "duration": 4}, {}, "compact")
        text = " ".join(result["lines"])
        self.assertIn("123", text)
        self.assertIn("4", text)
        self.assertNotIn("quota", text.lower())


if __name__ == "__main__":
    unittest.main()
