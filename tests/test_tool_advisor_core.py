"""SPEC R3/R4 tests for D-06..D-08 advisor parsing, output safety and read reports."""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_HOOKS = os.path.join(_ROOT, "tools", "hooks")
_STUB = os.path.join(_ROOT, "tests", "fixtures", "precompact", "stub_client.py")
sys.path.insert(0, _HOOKS)


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(_HOOKS, filename))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = _load("advisor_core_test", "advisor_core.py")
session = _load("session_start_test", "claude_session_start.py")
TOOLS = {"rg", "bat", "fd", "sd"}

COMMANDS = [
    ("grep -rn TODO .", ["grep"]), ("cat f | grep x", ["cat", "grep"]),
    ('echo "cat"', []), ("git grep x", []), ("rg x", []),
    ("find . -name '*.py'", ["find"]), ("sed -n '5,9p' f", ["sed-range"]),
    ("sed -i 's/a/b/' f", ["sed-edit"]), ("sed 's/a/b/g' f", ["sed-edit"]),
    ("sed '/^#/d' f", []), ("ls && grep -l x f", ["grep"]),
    ("make || grep err log", ["grep"]), ("echo a; cat f", ["cat"]),
    ("echo a\ngrep b f", ["grep"]), ("man grep", []),
    ("./bin/grep x f", ["grep"]), ("sudo grep x f", ["grep"]),
    ("FOO=1 grep x f", ["grep"]),
    ("if grep -q x f; then cat f; fi", ["grep", "cat"]),
    ("(cd d && find . -type f)", ["find"]), ("echo $(grep x f)", ["grep"]),
    ("grep x <<EOF\ncat\nEOF", ["grep"]), ("xargs -0 grep x", ["grep"]),
    ("time find .", ["find"]), ("cat a | cat b", ["cat"]),
    ("grep x f 2>&1 | head", ["grep"]), ("fd -e py | xargs bat", []),
    ("echo \"it's", []), ('""', []), ('"   "', []), ('echo "|" grep x', []),
    ("echo a # note | grep y\ncat f", ["cat"]), ("echo a#b ; grep x f", ["grep"]),
    ("'grep' x f", ["grep"]), ("echo '# x' && cat f", ["cat"]),
    ("sudo -u root grep x f", []), (r"echo \| grep x", []),
    ("sed '/x/d' f | echo 's/a/b/'", []),
    ("sed '/x/d' f; echo -n '5,9p'", []),
    ("env FOO=1 grep x f", ["grep"]),
    ("sudo env FOO=1 grep x f", ["grep"]),
    ("FOO='x y' grep x f", ["grep"]),
    ("sed s" + "/" * 16000 + "! f", ["sed-edit"]),
    ("grep x \\ncat f", ["grep"]), ('echo x" | grep "y', []),
    ("echo '\\'; grep x f", ["grep"]),
]


class AdvisorCoreTests(unittest.TestCase):
    def test_syntax_advice_scoped_and_literal_searches(self):
        installed = {"ast-grep"}
        cases = (
            ({"tool": "bash", "command": "rg 'def foo' -t py"}, True),
            ({"tool": "bash", "command": "grep 'class Foo' --include='*.py' src"}, True),
            ({"tool": "bash", "command": "rg foo src/app.py"}, True),
            ({"tool": "grep", "glob": "*.ts", "pattern": "class Foo"}, True),
            ({"tool": "grep", "type": "py", "pattern": "def foo"}, True),
            ({"tool": "bash", "command": "rg -F foo src/app.py"}, False),
            ({"tool": "bash", "command": "rg foo --glob '*.md'"}, False),
            ({"tool": "bash", "command": "rg foo src/app.py --glob '*.md'"}, False),
            ({"tool": "grep", "search_path": "app.py", "glob": "*.md"}, False),
            ({"tool": "bash", "command": "rg foo ."}, False),
            ({"tool": "grep", "glob": "*.md", "pattern": "foo"}, False),
        )
        for event, expected in cases:
            with self.subTest(event=event):
                lines = core._candidate_advice(event, installed, {})
                self.assertEqual(any(key == "syntax-search" for key, _ in lines), expected)
        self.assertFalse(core._candidate_advice(cases[0][0], {"sg"}, {}))

    def test_syntax_examples_are_safe_and_language_matched(self):
        cases = (("py", "python"), ("java", "java"), ("js", "javascript"),
                 ("sh", "bash"), ("go", "go"), ("rs", "python"))
        with tempfile.TemporaryDirectory() as root:
            for suffix, language in cases:
                with self.subTest(suffix=suffix):
                    path = os.path.join(root, f"private.{suffix}")
                    with open(path, "w", encoding="utf-8") as handle:
                        handle.write("original\n")
                    search = dict(core._candidate_advice(
                        {"tool": "grep", "search_path": path}, {"ast-grep"}, {}))["syntax-search"]
                    edit = dict(core._candidate_advice(
                        {"tool": "edit", "path": path}, {"ast-grep"}, {}))["syntax-edit"]
                    for advice in (search, edit):
                        self.assertIn(f"-l {language}", advice)
                        self.assertIn("ast-grep run", advice)
                        self.assertNotIn(path, advice)
                        self.assertNotIn("--update-all", advice)
                        self.assertLess(len(advice), 500)
                    self.assertIn("literal", search)
                    self.assertIn("rg", search)
                    self.assertIn(" -r ", edit)
                    self.assertIn("preview", edit.lower())
                    if suffix == "sh":
                        self.assertIn(r'''-r 'printf "%s\n" $VALUE' ''', edit)
                    with open(path, encoding="utf-8") as handle:
                        self.assertEqual(handle.read(), "original\n")

    def test_complex_advice_explains_nested_scripts_and_trust(self):
        advice = dict(core._candidate_advice(
            {"tool": "bash", "command": "bash -c 'echo ok'"}, set(), {}))["complex-command"]
        self.assertIn("nested scripts", advice)
        self.assertIn("untrusted", advice)
        self.assertIn("inline shell", advice)

    def test_syntax_edits_and_complex_commands(self):
        with tempfile.TemporaryDirectory() as root:
            source = os.path.join(root, "app.py")
            with open(source, "w", encoding="utf-8") as handle:
                handle.write("pass\n")
            for tool, path, expected in (("edit", source, True), ("write", source, True),
                                         ("write", os.path.join(root, "new.py"), False),
                                         ("edit", os.path.join(root, "notes.md"), False)):
                event = {"tool": tool, "path": path}
                with self.subTest(event=event):
                    result = core._candidate_advice(event, {"ast-grep"}, {})
                    self.assertEqual(any(key == "syntax-edit" for key, _ in result), expected)
            event = {"tool": "edit", "path": "app.py", "cwd": root}
            self.assertIn("syntax-edit", dict(core._candidate_advice(event, {"ast-grep"}, {})))
            for command, expected in (("python3 - <<'PY'\nprint(1)\nPY", True),
                                      ("bash -c 'echo ok'", True),
                                      ("python3 -c 'print(1)'", True),
                                      ("node -e 'console.log(1)'", True),
                                      ("ruby -e 'puts 1'", True),
                                      ("perl -e 'print 1'", True),
                                      ("bash -e script.sh", False),
                                      ("python3 script.py", False),
                                      ("node script.js -e", False),
                                      ("echo '<< EOF'", False)):
                event = {"tool": "bash", "command": command}
                with self.subTest(command=command):
                    result = core._candidate_advice(event, set(), {})
                    self.assertEqual(any(key == "complex-command" for key, _ in result), expected)

    def test_complex_command_boundaries(self):
        cases = (
            ("echo ok\ncat <<EOF\ngrep x\nEOF", True),
            ("echo ok # <<EOF\nnode -e x", True),
            ("echo '<<EOF'\nnode -e x", True),
            ("echo ok # <<EOF\necho done", False),
            ("echo '<<EOF'\necho done", False),
            ("sh -lc 'echo ok'", True),
            ("bash -lc 'echo ok'", True),
            ("python3 -Ic 'print(1)'", True),
            ("node --eval=code", True),
            ("bash --config file", False),
            ("python3 --check", False),
            ("bash -o -c script.sh", False),
            ("python3 -X -c script.py", False),
            ("node --require -e script.js", False),
            ("node --evaluate=code", False),
            ("bash script.sh -lc", False),
            ("python3 -- -Ic", False),
            ("node script.js --eval=code", False),
            ("node -- --eval=code", False),
            ("echo <<EOF\nnode -e x\nEOF", True),
            ("echo <<<text", False),
            ("<<EOF cat\nunmatched ' body\nEOF", True),
            ("<<-EOF cat\nunmatched ' body\nEOF", True),
            ("echo <<<text\nnode -e x", True),
            ("echo 'unterminated", False),
        )
        for command, expected in cases:
            with self.subTest(command=command):
                event = {"tool": "bash", "command": command}
                self.assertEqual(bool(core._complex_command_advice(event)), expected)
        self.assertEqual(core.bash_advice("echo ok\ncat <<EOF\ngrep x\nEOF", TOOLS),
                         [("cat", core._cat_line(["<<", "EOF"]))])
        self.assertEqual([name for name, _ in core.bash_advice(
            "echo ok # <<EOF\ncat file", TOOLS)], ["cat"])
        self.assertEqual(core._command_tokens("echo 'unterminated"), [])
        self.assertFalse(core._complex_command_advice(
            {"tool": "bash", "command": " " * core.MAX_COMMAND_CHARS + "bash -c x"}))

    def test_bash_advice_table(self):
        self.assertGreaterEqual(len(COMMANDS), 20)
        for command, expected in COMMANDS:
            with self.subTest(command=command):
                actual = [identity for identity, _line in core.bash_advice(command, TOOLS)]
                self.assertEqual(actual, expected)

    def test_bash_advice_lines_carry_flags(self):
        lines = dict(core.bash_advice("grep x f; cat f.py; sed -n '5,9p' f; "
                                      "sed -i 's/a/b/' f; find .", TOOLS))
        self.assertIn("rg -n", lines["grep"])
        self.assertIn("rg -l", lines["grep"])
        self.assertIn("--glob", lines["grep"])
        cat_line = dict(core.bash_advice("cat f.py", TOOLS))["cat"]
        self.assertIn("bat --plain --paging=never -l py", cat_line)
        for command in ("cat notes.backup2024", "cat Makefile"):
            self.assertNotIn("-l", dict(core.bash_advice(command, TOOLS))["cat"])
        self.assertIn("-r 5:9", lines["sed-range"])
        self.assertIn("offset", lines["sed-range"])
        self.assertIn("sd -p", lines["sed-edit"])
        self.assertIn("fd --type f --glob", lines["find"])
        self.assertTrue(all(line.startswith("ai-kit advice: ") for line in lines.values()))
        self.assertNotIn("f.py", " ".join(lines.values()))

    def test_bash_advice_uninstalled_tools_silent(self):
        detect = _load("detect_uninstalled_test", "detect.py")
        _load("reminder_uninstalled_test", "claude_tool_reminder.py")
        subsets = ((set(), set()), ({"fd"}, {"fd"}), ({"bat", "sd"}, {"bat", "sd"}))
        command = "grep x f | cat f; sed -n '1,2p' f; sed -i 's/a/b/' f; find ."
        for installed, _expected in subsets:
            with self.subTest(installed=installed):
                self.assertEqual([item[0] for item in core.bash_advice(
                    "cat f | grep x", installed)],
                    [name for name in ("cat", "grep") if
                     (name == "cat" and "bat" in installed) or
                     (name == "grep" and "rg" in installed)])
                bin_path = self._bin_with(installed)
                path_env = {"PATH": bin_path}
                for _identity, line in core.bash_advice(command, installed):
                    for modern in {"rg", "bat", "fd", "sd", "eza"} - installed:
                        self.assertNotRegex(line, rf"\\b{modern}\\b")
                found = detect.detect_substitutions(bin_path)
                briefing = detect.compose_message(found)
                for text in briefing:
                    for modern in {"rg", "bat", "fd", "sd", "eza"} - installed:
                        self.assertNotRegex(text, rf"\\b{modern}\\b")
                event = {"hook_event_name": "PostToolUse", "session_id": uuid.uuid4().hex,
                         "tool_name": "Bash", "tool_input": {"command": command},
                         "tool_response": {"stdout": "\\n".join(["x"] * 500)}}
                message = core.run_claude(json.dumps(event).encode("utf-8"), "reminder", path_env)
                if installed:
                    self.assertIsNotNone(message)
                    for modern in {"rg", "bat", "fd", "sd", "eza"} - installed:
                        self.assertNotRegex(message, rf"\\b{modern}\\b")
                else:
                    self.assertIsNone(message)

    def _bin_with(self, installed):
        path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, path, ignore_errors=True)
        for tool in installed:
            executable = os.path.join(path, tool)
            with open(executable, "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\\nexit 0\\n")
            os.chmod(executable, 0o700)
        return path

    def test_emit_allows_only_context_keys(self):
        for message in (None, "", "m"):
            for system_message in (None, "", "s"):
                for event in ("SessionStart", "PreToolUse", "PostToolUse"):
                    output = io.StringIO()
                    with contextlib.redirect_stdout(output):
                        session.emit(message, system_message, event)
                    payload = json.loads(output.getvalue())
                    self.assertLessEqual(set(payload), {"systemMessage", "hookSpecificOutput"})
                    if payload.get("hookSpecificOutput"):
                        self.assertEqual(set(payload["hookSpecificOutput"]),
                                         {"hookEventName", "additionalContext"})
                    if not message and not system_message:
                        self.assertEqual(payload, {})

    def _sandbox(self):
        root = tempfile.mkdtemp(prefix="advisor-test-")
        runtime = os.path.join(root, "runtime")
        os.mkdir(runtime, 0o700)
        env = {"HOME": os.path.join(root, "home"),
               "XDG_CONFIG_HOME": os.path.join(root, "config"),
               "XDG_CACHE_HOME": os.path.join(root, "cache"),
               "XDG_STATE_HOME": os.path.join(root, "state"),
               "XDG_RUNTIME_DIR": runtime, "PATH": os.environ.get("PATH", "")}
        os.makedirs(env["HOME"])
        return root, env

    def _read_event(self, path, offset=None, limit=None):
        event = {"tool": "read", "path": path, "offset": offset, "limit": limit}
        return core.advise(event, {"PATH": ""})

    def test_read_report_thresholds(self):
        root = tempfile.mkdtemp(prefix="read-threshold-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        exact_lines = (b"x" * 19 + b"\n") * 2000
        below_lines = b"x\n" * 1999 + b"x" * (39000 - 3998)
        cases = (("three-thousand", b"x\n" * 3000, True),
                 ("below", below_lines, False),
                 ("two-thousand", exact_lines, False),
                 ("over-lines", b"x\n" * 2001, True),
                 ("over-bytes", b"x" * 40001, True), ("empty", b"", False))
        for name, content, expected in cases:
            with self.subTest(name=name):
                path = os.path.join(root, name)
                with open(path, "wb") as handle:
                    handle.write(content)
                report = self._read_event(path)
                self.assertEqual(report is not None, expected)
                if name == "three-thousand":
                    self.assertIn("3000 lines", report)

    def test_read_report_ranged_silent(self):
        root = tempfile.mkdtemp(prefix="read-ranged-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        path = os.path.join(root, "large.txt")
        with open(path, "wb") as handle:
            handle.write(b"x\n" * 3000)
        for offset, limit in ((1, None), (None, 20), (1, 20)):
            with self.subTest(offset=offset, limit=limit):
                self.assertIsNone(self._read_event(path, offset, limit))

    def test_read_report_bad_paths_give_nothing(self):
        root = tempfile.mkdtemp(prefix="read-bad-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        directory = os.path.join(root, "directory")
        os.mkdir(directory)
        fifo = os.path.join(root, "pipe")
        os.mkfifo(fifo)
        started = __import__("time").monotonic()
        for path in (os.path.join(root, "missing"), directory, fifo, "relative.txt", None):
            with self.subTest(path=path):
                self.assertIsNone(self._read_event(path))
        self.assertLess(__import__("time").monotonic() - started, 1.0)

    def test_read_report_sparse_file_bounded(self):
        root = tempfile.mkdtemp(prefix="read-sparse-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        path = os.path.join(root, "sparse.bin")
        with open(path, "wb"):
            os.truncate(path, 100 * 1024 * 1024)
        started = __import__("time").monotonic()
        report = self._read_event(path)
        self.assertLess(__import__("time").monotonic() - started, 1.0)
        self.assertIn("≥", report)

    def test_read_report_text_shape(self):
        root = tempfile.mkdtemp(prefix="read-shape-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        path = os.path.join(root, "private-name.txt")
        content = b"secret content " + b"z" * 41000
        with open(path, "wb") as handle:
            handle.write(content)
        report = self._read_event(path)
        self.assertIn(str(len(content)), report)
        self.assertIn("≈", report)
        self.assertIn(str((len(content) + 3) // 4), report)
        self.assertIn("next", report)
        self.assertIn("offset", report)
        self.assertNotIn("private-name", report)
        self.assertNotIn("secret content", report)
        binary = os.path.join(root, "binary")
        with open(binary, "wb") as handle:
            handle.write(bytes(range(256)) * 200)
        self.assertIsNotNone(self._read_event(binary))

    def test_advisor_hook_budgets(self):
        scripts = (
            ("claude_session_start.py", {"hook_event_name": "SessionStart", "source": "startup"}),
            ("claude_tool_advisor.py", {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                         "tool_input": {"command": "grep x f"}}),
            ("claude_tool_reminder.py", {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                                          "tool_input": {"command": "grep x f"},
                                          "tool_response": {"stdout": "\\n".join(["x"] * 300)}}),
        )
        root, env = self._sandbox()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        bin_dir = os.path.join(root, "bin")
        os.mkdir(bin_dir)
        for tool in TOOLS:
            path = os.path.join(bin_dir, tool)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\\nexit 0\\n")
            os.chmod(path, 0o700)
        env["PATH"] = bin_dir
        for script, payload in scripts:
            elapsed = []
            with self.subTest(script=script):
                for _ in range(20):
                    event = dict(payload, session_id=uuid.uuid4().hex)
                    started = time.monotonic()
                    proc = subprocess.run([sys.executable, "-S", os.path.join(_HOOKS, script)],
                                          input=json.dumps(event), text=True, capture_output=True,
                                          env=env, timeout=3, check=False)
                    elapsed.append(time.monotonic() - started)
                    self.assertEqual((proc.returncode, proc.stderr), (0, ""))
                median, maximum = statistics.median(elapsed), max(elapsed)
                self.assertLess(median, 0.3, f"median={median:.3f}s max={maximum:.3f}s")
                self.assertLess(maximum, 1.0, f"median={median:.3f}s max={maximum:.3f}s")

    def test_forced_exception_gives_empty(self):
        for entry, core_name, script_name in (
                ("claude_tool_advisor.py", "advisor_core.py", "claude_tool_advisor.py"),
                ("claude_tool_reminder.py", "advisor_core.py", "claude_tool_reminder.py"),
                ("claude_decision_probe.py", "precompact_core.py", "claude_decision_probe.py"),
                ("cursor_session_start.py", "detect.py", "cursor_session_start.py")):
            with self.subTest(entry=entry):
                root, env = self._sandbox()
                self.addCleanup(shutil.rmtree, root, ignore_errors=True)
                install = os.path.join(root, "install", "tools", "hooks")
                os.makedirs(install)
                for source in os.listdir(_HOOKS):
                    if source.endswith(".py"):
                        shutil.copy(os.path.join(_HOOKS, source), install)
                if core_name == "claude_session_start.py":
                    os.unlink(os.path.join(install, core_name))
                else:
                    with open(os.path.join(install, core_name), "w", encoding="utf-8") as handle:
                        handle.write('raise RuntimeError("x")\\n')
                env["AI_KIT_PRECOMPACT_CLIENT"] = _STUB
                payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                           "tool_input": {"command": "grep x f"}, "session_id": uuid.uuid4().hex}
                proc = subprocess.run([sys.executable, "-S", os.path.join(install, script_name)],
                                      input=json.dumps(payload), text=True, capture_output=True,
                                      env=env, timeout=5, check=False)
                self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "{}", ""))

    def test_advisor_script_outputs_only_context(self):
        root, env = self._sandbox()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        install = os.path.join(root, "install with space", "tools", "hooks")
        os.makedirs(install)
        filenames = ("claude_tool_advisor.py", "claude_session_start.py",
                     "advisor_core.py", "detect.py")
        for filename in filenames:
            shutil.copy(os.path.join(_HOOKS, filename), install)
        bin_dir = os.path.join(root, "bin")
        os.mkdir(bin_dir)
        for tool in TOOLS:
            toolpath = os.path.join(bin_dir, tool)
            with open(toolpath, "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\nexit 0\n")
            os.chmod(toolpath, 0o700)
        os.symlink(sys.executable, os.path.join(bin_dir, "python3"))
        env["PATH"] = bin_dir
        script = os.path.join(install, "claude_tool_advisor.py")
        for command, _expected in COMMANDS:
            payload = {"hook_event_name": "PreToolUse", "session_id": uuid.uuid4().hex,
                       "tool_name": "Bash", "tool_input": {"command": command},
                       "tool_use_id": uuid.uuid4().hex}
            proc = subprocess.run([sys.executable, "-S", script], input=json.dumps(payload),
                                  text=True, capture_output=True, env=env, timeout=10)
            self.assertEqual((proc.returncode, proc.stderr), (0, ""))
            result = json.loads(proc.stdout)
            self.assertLessEqual(set(result), {"hookSpecificOutput"})
            if result:
                self.assertEqual(set(result["hookSpecificOutput"]),
                                 {"hookEventName", "additionalContext"})
                self.assertEqual(result["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        proc = subprocess.run([sys.executable, "-S", script], input="", text=True,
                              capture_output=True, env=env, timeout=10)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "{}", ""))


# Frozen copies of the phase-21.3 live evidence and its checker (SPEC R9): the live project is
# never read; the checker is a .py.txt, so it loads through an explicit SourceFileLoader.
_LIVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "archived",
                         "21.3")
_LIVE_MD = os.path.join(_LIVE_DIR, "21.3-LIVE.md")


def _load_live_checker():
    path = os.path.join(_LIVE_DIR, "live", "check_live.py.txt")
    loader = importlib.machinery.SourceFileLoader("check_live_test", path)
    spec = importlib.util.spec_from_file_location("check_live_test", path, loader=loader)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LiveEvidenceCheckerTests(unittest.TestCase):
    """Phase 21.3 live gate: check_live.py must reject unobserved evidence (SPEC R10)."""

    @classmethod
    def setUpClass(cls):
        cls.checker = _load_live_checker()
        with open(_LIVE_MD, encoding="utf-8") as handle:
            cls.template = handle.read()

    def _write(self, text):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        path = os.path.join(root, "21.3-LIVE.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def _all_pass(self, sign_off="pass", launch="opencode --standalone"):
        out = []
        for line in self.template.splitlines():
            if line.startswith("| L-"):
                line = re.sub(r"not run \([^|]*\) \|$", "pass |", line)
            elif line.startswith("Result:"):
                line = f"Result: {sign_off}"
            elif line.startswith("Launched with:"):
                line = f"Launched with: {launch}"
            out.append(line)
        return "\n".join(out) + "\n"

    def test_checked_in_live_evidence_is_rejected(self):
        failures = self.checker.check(_LIVE_MD)
        self.assertIn("L-C1: Result is 'not run (needs an interactive host login "
                      "in the scratch HOME; owner)', expected 'pass'", failures)
        self.assertTrue(any(f.startswith("S-OC: unresolved Result 'not run") for f in failures))
        self.assertIn("S-OC: Launched with must contain --standalone", failures)
        self.assertEqual(len(failures), 12 + 2)

    def test_all_rows_pass_clears_matrix_failures(self):
        failures = self.checker.check(self._write(self._all_pass(sign_off="fail (no append)")))
        self.assertEqual(failures, [])

    def test_pass_on_s_oc_needs_adapter_plan(self):
        failures = self.checker.check(self._write(self._all_pass()))
        self.assertEqual(len(failures), 1)
        self.assertIn("pass requires a later adapter plan", failures[0])

    def test_missing_row_and_missing_standalone_are_rejected(self):
        text = self._all_pass(sign_off="fail (no append)", launch="opencode")
        text = "\n".join(l for l in text.splitlines() if not l.startswith("| L-P4 ")) + "\n"
        failures = self.checker.check(self._write(text))
        self.assertIn("L-P4: expected exactly one row, found 0", failures)
        self.assertIn("S-OC: Launched with must contain --standalone", failures)

    def test_usage_error_exits_2(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.checker.main(["a", "b"]), 2)


class TestCbmSearchAdvice(unittest.TestCase):
    """Code searches in a checkout with a codebase-memory-mcp index get one advice line."""

    def setUp(self):
        self.cache = tempfile.mkdtemp(prefix="cbm-cache-")
        self.addCleanup(shutil.rmtree, self.cache, ignore_errors=True)
        self.env = {"CBM_CACHE_DIR": self.cache, "HOME": self.cache, "PATH": ""}

    def _checkout(self, indexed=True):
        root = tempfile.mkdtemp(prefix="cbm-advice-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        os.makedirs(os.path.join(root, "tools"))
        os.mkdir(os.path.join(root, ".git"))
        if indexed:
            # the tool's name rule written out here, not taken from core: root "/a/b" -> "a-b.db"
            name = os.path.realpath(root).lstrip("/").replace("/", "-") + ".db"
            with open(os.path.join(self.cache, name), "w", encoding="utf-8"):
                pass
        return root

    def test_database_name_follows_the_tools_rule_for_fixed_paths(self):
        # the real tool names the database of /home/u/repo home-u-repo.db (read from its cache;
        # reverse-engineered rule)
        for root, name in (("/a/b/c", "a-b-c.db"), ("/x", "x.db")):
            self.assertEqual(core._cbm_db_path(root, self.env), os.path.join(self.cache, name))

    def _sandbox(self):
        root = tempfile.mkdtemp(prefix="cbm-sandbox-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        runtime = os.path.join(root, "runtime")
        os.mkdir(runtime, 0o700)
        env = {"HOME": os.path.join(root, "home"),
               "XDG_CONFIG_HOME": os.path.join(root, "config"),
               "XDG_CACHE_HOME": os.path.join(root, "cache"),
               "XDG_STATE_HOME": os.path.join(root, "state"),
               "XDG_RUNTIME_DIR": runtime, "AI_KIT_REFUSE_REAL_HOME": "1",
               "CBM_CACHE_DIR": self.cache}
        os.makedirs(env["HOME"])
        bin_dir = os.path.join(root, "bin")
        os.mkdir(bin_dir)
        executable = os.path.join(bin_dir, "codebase-memory-mcp")
        with open(executable, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\nexit 0\n")
        os.chmod(executable, 0o700)
        env["PATH"] = bin_dir
        return root, env

    def test_search_shapes_in_indexed_checkout(self):
        checkout = self._checkout()
        cases = (
            ({"tool": "bash", "command": "rg -n foo ."}, True),
            ({"tool": "bash", "command": "grep -rn foo tools"}, True),
            ({"tool": "bash", "command": "find . -name '*.py'"}, True),
            ({"tool": "bash", "command": "rg foo"}, True),
            ({"tool": "bash", "command": "rg foo docs --glob '*.md'"}, False),
            ({"tool": "bash", "command": "rg -t md foo"}, False),
            ({"tool": "bash", "command": "grep -rn foo tools --include '*.md'"}, False),
            ({"tool": "bash", "command": "rg foo --glob '!*.md'"}, True),
            ({"tool": "bash", "command": "grep -rn foo --include=*.md ."}, False),
            ({"tool": "bash", "command": "rg -n foo --glob=*.md"}, False),
            ({"tool": "bash", "command": "rg -n foo --glob=*.py"}, True),
            ({"tool": "bash", "command": "rg foo docs/x.md src"}, True),
            ({"tool": "grep", "search_path": "tools", "glob": "*.md"}, False),
            ({"tool": "grep", "search_path": "tools"}, True),
            ({"tool": "grep"}, True),
            ({"tool": "glob", "pattern": "**/*.md"}, False),
            ({"tool": "glob", "pattern": "**/*.py"}, True),
            ({"tool": "read", "path": "x.py"}, False),
        )
        for fields, expected in cases:
            with self.subTest(fields=fields):
                event = dict(fields, kind="advisor", cwd=checkout)
                advice = core.cbm_advice(event, {"codebase-memory-mcp"}, self.env)
                self.assertEqual(bool(advice), expected)
                if advice:
                    self.assertEqual(advice[0][0], "cbm-search")
                    self.assertLessEqual(len(advice[0][1]), 160)
                    self.assertIn("search_graph", advice[0][1])
                    self.assertIn("codebase-memory-mcp cli", advice[0][1])

    def test_pi_grep_glob_decides_markdown_only(self):
        checkout = self._checkout()
        for tool_input, expected in (({"pattern": "foo", "glob": "*.md"}, False),
                                     ({"pattern": "foo", "path": "tools"}, True)):
            with self.subTest(tool_input=tool_input):
                event = core.event_from_pi({"toolName": "grep", "input": tool_input,
                                            "cwd": checkout})
                advice = core.cbm_advice(event, {"codebase-memory-mcp"}, self.env)
                self.assertEqual(bool(advice), expected)

    def test_advice_tokens_match_the_code_exploration_rule(self):
        rules = _load("code_exploration", os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "skills", "ai-kit-project-rules", "ai_kit_rules_common", "code_exploration.py"))
        self.assertLessEqual(len(core.CBM_LINE), 160)
        for token in ("search_graph", "codebase-memory-mcp cli"):
            self.assertIn(token, core.CBM_LINE)
            self.assertIn(token, rules.RULE_CLAUSES[0])

    def test_no_advice_without_index_or_cli_or_on_reminder(self):
        unindexed = self._checkout(indexed=False)
        indexed = self._checkout()
        installed = {"codebase-memory-mcp"}
        event = {"tool": "grep", "search_path": "tools", "kind": "advisor"}
        self.assertEqual(core.cbm_advice(dict(event, cwd=unindexed), installed, self.env), [])
        self.assertEqual(core.cbm_advice(dict(event, cwd=indexed), set(), self.env), [])
        reminder = {"tool": "bash", "command": "rg x", "kind": "reminder", "cwd": indexed}
        self.assertEqual(core.cbm_advice(reminder, installed, self.env), [])

    def test_checkout_without_cache_file_gets_no_advice_with_the_binary(self):
        checkout = self._checkout(indexed=False)
        event = {"tool": "grep", "search_path": "tools", "kind": "advisor", "cwd": checkout}
        self.assertEqual(core.cbm_advice(event, {"codebase-memory-mcp"}, self.env), [])

    def test_nested_unindexed_worktree_gets_no_advice(self):
        indexed = self._checkout()
        nested = os.path.join(indexed, ".claude", "worktrees", "w")
        os.makedirs(os.path.join(nested, "tools"))
        with open(os.path.join(nested, ".git"), "w", encoding="utf-8") as handle:
            handle.write("gitdir: somewhere\n")
        installed = {"codebase-memory-mcp"}
        event = {"tool": "grep", "search_path": "tools", "kind": "advisor"}
        self.assertEqual(core.cbm_advice(dict(event, cwd=nested), installed, self.env), [])
        subdir = os.path.join(indexed, "tools")
        self.assertEqual(core.cbm_advice(dict(event, cwd=subdir), installed, self.env),
                         [("cbm-search", core.CBM_LINE)])

    def test_frequency_and_dedupe_through_advise(self):
        _root, env = self._sandbox()
        checkout = self._checkout()
        shown = []
        session_id = uuid.uuid4().hex
        for index in range(1, 22):
            event = {"kind": "advisor", "tool": "grep", "search_path": "tools", "cwd": checkout,
                     "session_id": session_id, "call_id": f"call-{index}"}
            if core.advise(event, env) is not None:
                shown.append(index)
        self.assertEqual(shown, [1, 11, 21])
        once = {"kind": "advisor", "tool": "grep", "search_path": "tools", "cwd": checkout,
                "session_id": uuid.uuid4().hex, "call_id": "same-call"}
        self.assertIsNotNone(core.advise(once, env))
        self.assertIsNone(core.advise(once, env))

    def test_two_threads_share_the_frequency_count(self):
        _root, env = self._sandbox()
        checkout = self._checkout()

        def make_event(session_id, call_id):
            return {"kind": "advisor", "tool": "grep", "search_path": "tools", "cwd": checkout,
                    "session_id": session_id, "call_id": call_id}

        sequential_session = uuid.uuid4().hex
        sequential = sum(
            1 for index in range(40)
            if core.advise(make_event(sequential_session, f"seq-{index}"), env) is not None)
        self.assertEqual(sequential, 4)

        threaded_session = uuid.uuid4().hex
        shown = []
        shown_lock = threading.Lock()

        def worker(start):
            for index in range(start, start + 20):
                event = make_event(threaded_session, f"thread-{index}")
                if core.advise(event, env) is not None:
                    with shown_lock:
                        shown.append(index)

        threads = [threading.Thread(target=worker, args=(start,)) for start in (0, 20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(shown), sequential)

    def test_claude_grep_through_hook_process(self):
        checkout = self._checkout()
        _root, env = self._sandbox()
        payload = {"tool_name": "Grep", "tool_input": {"pattern": "def x", "path": "tools"},
                   "cwd": checkout, "session_id": uuid.uuid4().hex, "tool_use_id": "t1"}
        completed = subprocess.run(
            [sys.executable, os.path.join(_HOOKS, "claude_tool_advisor.py")],
            input=json.dumps(payload).encode("utf-8"), env=env, capture_output=True,
            check=False, timeout=30)
        self.assertEqual(completed.returncode, 0)
        self.assertIn("search_graph", completed.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
