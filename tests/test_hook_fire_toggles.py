"""Fire-time settings gates for reminder and pi compaction hooks."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "tools" / "hooks"
REMINDER = HOOKS / "claude_tool_reminder.py"
PI_REMINDER = HOOKS / "pi" / "ai-kit-tool-reminder.ts"
PI_ADVISOR = HOOKS / "pi" / "ai-kit-tool-advisor.ts"
TOOL_FIXTURE = ROOT / "tests" / "fixtures" / "advisor" / "pi_tool_result_bash.json"
PI_PRECOMPACT = HOOKS / "pi" / "ai-kit-precompact.ts"
HARNESS = ROOT / "tests" / "fixtures" / "precompact" / "run_shim.mjs"
FIXTURE = ROOT / "tests" / "fixtures" / "precompact" / "pi_preparation.json"


def _node():
    node = shutil.which("node")
    if node is None:
        return None
    proc = subprocess.run([node, "-e", "process.stdout.write(process.execPath)"],
                          capture_output=True, text=True, timeout=30, check=False)
    return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else node


def _scratch_env(base):
    paths = {key: os.path.join(base, key.lower()) for key in (
        "HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR")}
    for path in paths.values():
        os.makedirs(path)
    os.chmod(paths["XDG_RUNTIME_DIR"], 0o700)
    return {"PATH": "/usr/bin:/bin", "AI_KIT_PYTHON": sys.executable, **paths}


class FireToggleTests(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="ai-kit-fire-toggle-")
        self.addCleanup(shutil.rmtree, self.base, True)
        self.env = _scratch_env(self.base)
        self.project = os.path.join(self.base, "project")
        os.makedirs(self.project)

    def _config(self, personal, text):
        path = os.path.join(self.env["XDG_CONFIG_HOME"] if personal else self.project,
                            "" if personal else ".aikit", "ai-kit" if personal else "",
                            "config.toml")
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_reminder_off_emits_no_advice(self):
        self._config(True, "[hooks.enabled]\ntool-reminder = false\n")
        proc = subprocess.run([sys.executable, "-S", str(REMINDER)], input=json.dumps({
            "cwd": self.project, "tool_name": "Bash", "tool_input": {"command": "grep x y"},
            "tool_response": {"stdout": "hit\n" * 80}}), text=True, capture_output=True,
            env=self.env, cwd=self.base, timeout=8, check=False)
        self.assertEqual((0, "{}"), (proc.returncode, proc.stdout))

    def test_pi_reminder_off_returns_nothing(self):
        node = _node()
        if node is None:
            self.skipTest("node is not installed")
        self._config(True, "[hooks.enabled]\ntool-reminder = false\n")
        fixture = json.loads(TOOL_FIXTURE.read_text(encoding="utf-8"))
        fixture["ctx"]["cwd"] = self.project
        fixture_path = os.path.join(self.base, "tool.json")
        with open(fixture_path, "w", encoding="utf-8") as handle:
            json.dump(fixture, handle)
        proc = subprocess.run([node, str(HARNESS), "pi-tool", str(PI_REMINDER), fixture_path],
                              capture_output=True, text=True, env=self.env, cwd=self.base,
                              timeout=20, check=False)
        self.assertEqual((0, "null"), (proc.returncode, proc.stdout.strip()), proc.stderr)

    def test_pi_advisor_forwards_search_and_source_edits(self):
        node = _node()
        if node is None:
            self.skipTest("node is not installed")
        binary = Path(self.base) / "bin"
        binary.mkdir()
        fake = binary / "ast-grep"
        fake.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        fake.chmod(0o755)
        self.env["PATH"] = str(binary) + os.pathsep + self.env["PATH"]
        source = Path(self.project) / "app.py"
        source.write_text("def example():\n    pass\n", encoding="utf-8")
        content = [{"type": "text", "text": "original result\n"},
                   {"type": "image", "data": "unchanged", "mimeType": "image/png"}]
        for tool, tool_input in (("grep", {"pattern": "def example", "glob": "*.py"}),
                                 ("edit", {"path": "app.py", "oldText": "pass",
                                           "newText": "return 1"}),
                                 ("write", {"path": "app.py", "content": "pass\n"})):
            with self.subTest(tool=tool):
                fixture = {"event": {"toolName": tool, "toolCallId": tool,
                                     "input": tool_input, "content": content,
                                     "structuredContent": {"original": True},
                                     "details": {}, "isError": False},
                           "ctx": {"sessionId": "pi-" + tool, "cwd": self.project}}
                fixture_path = Path(self.base) / (tool + ".json")
                fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
                proc = subprocess.run([node, str(HARNESS), "pi-tool", str(PI_ADVISOR),
                                       str(fixture_path)], capture_output=True, text=True,
                                      env=self.env, cwd=self.base, timeout=20, check=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                result = json.loads(proc.stdout)
                self.assertIsNotNone(result)
                self.assertEqual(result["content"][:-1], content)
                advice = result["content"][-1]["text"]
                self.assertIn("ast-grep", advice)
                self.assertIn("syntax-aware searches" if tool == "grep" else
                              "structural source rewrites", advice)
                self.assertEqual(result["structuredContent"], {"original": True})

    def test_pi_advisor_fails_open_when_core_cannot_start(self):
        node = _node()
        if node is None:
            self.skipTest("node is not installed")
        self.env["AI_KIT_PYTHON"] = os.path.join(self.base, "missing-python")
        fixture = {"event": {"toolName": "edit", "toolCallId": "broken",
                             "input": {"path": "app.py"},
                             "content": [{"type": "text", "text": "unchanged"}]},
                   "ctx": {"sessionId": "pi-broken", "cwd": self.project}}
        fixture_path = Path(self.base) / "broken.json"
        fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
        proc = subprocess.run([node, str(HARNESS), "pi-tool", str(PI_ADVISOR),
                               str(fixture_path)], capture_output=True, text=True,
                              env=self.env, cwd=self.base, timeout=20, check=False)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "null"), proc.stderr)

    def test_pi_precompact_requires_personal_opt_in(self):
        node = _node()
        if node is None:
            self.skipTest("node is not installed")
        self._config(False, "[hooks.enabled]\nprecompact = true\n")
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        fixture["ctx"]["cwd"] = self.project
        fixture_path = os.path.join(self.base, "fixture.json")
        with open(fixture_path, "w", encoding="utf-8") as handle:
            json.dump(fixture, handle)
        proc = subprocess.run([node, str(HARNESS), "pi", str(PI_PRECOMPACT), fixture_path],
                              capture_output=True, text=True, env=self.env, cwd=self.base,
                              timeout=20, check=False)
        self.assertEqual((0, "null"), (proc.returncode, proc.stdout.strip()), proc.stderr)


if __name__ == "__main__":
    unittest.main()
