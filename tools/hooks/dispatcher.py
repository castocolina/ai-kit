"""Fail-open, advisory-only dispatcher for existing hook adapters."""

import json
import math
import os
import re
import subprocess
import sys

import advisor_core
import session_advice
from hook_settings import enabled

CHECK_TARGETS = {
    "staged-tests": "test-unit", "unittest": "test-unit", "unittest-wizard": "test-integration",
    "pyright": "pyright", "vulture": "vulture", "ruff": "ruff", "pylint": "pylint",
    "shellcheck": "shellcheck", "py-compile": "py-compile", "check-dogfood": "check-dogfood",
    "deferred-e2e": "e2e-test",
}


def payload_cwd(payload):
    """Use only an absolute host-provided working directory for project settings."""
    cwd = payload.get("cwd", payload.get("directory")) if isinstance(payload, dict) else None
    return cwd if isinstance(cwd, str) and os.path.isabs(cwd) else os.devnull


def personal_precompact_enabled(payload=None, env=None):
    """Require personal opt-in; an untrusted project cannot activate model calls."""
    try:
        import hook_settings  # pylint: disable=import-outside-toplevel
        env = os.environ if env is None else env
        return (hook_settings.personal_enabled("precompact", env)
                and hook_settings.enabled("precompact", default=False,
                                          cwd=payload_cwd(payload), env=env))
    except (ImportError, OSError, ValueError):
        return False


def launch_mode(payload, env):
    """Classify only from the launcher's explicit evidence."""
    if "AI_KIT_RUN_CONTEXT" in env:
        value = env["AI_KIT_RUN_CONTEXT"]
        return (value, "env") if value in ("direct", "herdr", "subagent", "subprocess") else (
            "direct", "default")
    if env.get("HERDR_ENV") == "1":
        return "herdr", "herdr"
    if any(isinstance(payload.get(key), str) and payload[key].strip()
           for key in ("agent_id", "agent_type")):
        return "subagent", "agent"
    return "direct", "default"


def run_agentless(payload, env, cwd):
    """Run only a checkout command explicitly approved in both settings layers."""
    try:
        import hook_settings  # pylint: disable=import-outside-toplevel
        root = os.path.realpath(cwd)
        project_path = hook_settings.project_config_path(root)
        if not os.path.isdir(root) or not hook_settings.project_config_trusted(project_path):
            return
        user = hook_settings.personal_hooks(env)
        project = hook_settings.project_hooks(root)
        approvals = user.get("agentless", {})
        approvals = approvals.get(root, []) if isinstance(approvals, dict) else []
        prefixes = project.get("agentless", [])
        command = payload.get("run")
        if not isinstance(command, list) or not command or not all(
                isinstance(part, str) and part and "\0" not in part for part in command):
            return
        if not isinstance(prefixes, list) or not isinstance(approvals, list):
            return
        if not any(isinstance(prefix, list) and prefix and prefix in approvals
                   and command[:len(prefix)] == prefix for prefix in prefixes):
            return
        executable = os.path.realpath(os.path.join(root, command[0]))
        if os.path.commonpath((root, executable)) != root or executable == root:
            return
        subprocess.run([executable, *command[1:]], cwd=root, env=env, timeout=5,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)
    except (ImportError, OSError, ValueError, subprocess.SubprocessError):
        pass


def fold_advice(payload):
    """Find commit or push commands using the shared bounded lexer."""
    tool_input = payload.get("tool_input", payload.get("input", {}))
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    tool = payload.get("tool_name", payload.get("toolName"))
    if not isinstance(tool, str) or tool.lower() != "bash" or not isinstance(command, str):
        return None
    # The shared lexer is intentionally reused; its public API exposes only advice.
    tokens = advisor_core._command_tokens(command)  # pylint: disable=protected-access
    for name, args in advisor_core._command_words(tokens):  # pylint: disable=protected-access
        if name == "git" and any(advisor_core.unquote(arg) in ("commit", "push") for arg in args):
            return "ai-kit: fold without asking; load the Phase 47 end-of-unit playbook."
    return None


def compact_metrics(payload, lines):
    """Add existing advice and return validated numeric-only Pi metrics."""
    metrics = [f"{key}: {payload[key]}" for key in ("window_size", "duration")
               if isinstance(payload.get(key), (int, float))
               and not isinstance(payload[key], bool)]
    if metrics:
        lines.append("ai-kit compaction: " + ", ".join(metrics))
    window, elapsed = payload.get("window_size"), payload.get("inferred_hook_elapsed_ms")
    if not isinstance(window, int) or isinstance(window, bool) or window <= 0:
        return {}
    if (not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool)
            or not math.isfinite(elapsed) or elapsed < 0):
        return {}
    return {"metrics": {"window_size": window, "inferred_hook_elapsed_ms": elapsed}}


def dispatch(payload, env, event):
    """Return advice and run personally approved agentless commands only."""
    payload = payload if isinstance(payload, dict) else {}
    mode, source = launch_mode(payload, env)
    lines = []
    cwd = payload_cwd(payload)
    if event == "agentless":
        run_agentless(payload, env, cwd)
    if event == "session" and enabled("session-briefing", cwd=cwd, env=env):
        lines.append(f"ai-kit: launch mode {mode}" +
                     (" (unverified)." if source == "default" else "."))
        line = session_advice.index_line(cwd, env)
        if line:
            lines.append(line)
        line = session_advice.doc_line()
        if line:
            lines.append(line)
    if event == "tool" and enabled("tool-advisor", cwd=cwd, env=env):
        advice = fold_advice(payload)
        if advice:
            lines.append(advice)
    if event == "failed" and enabled("tool-reminder", cwd=cwd, env=env):
        check = payload.get("check")
        target = CHECK_TARGETS.get(check) if isinstance(check, str) else None
        if target:
            lines.append(f"ai-kit: rerun this check with make {target} (RULE-28).")
    if event == "stop" and enabled("session-briefing", cwd=cwd, env=env):
        lines.append("ai-kit: load the Phase 47 end-of-unit leftover cleanup playbook (RULE-29).")
    structured = (compact_metrics(payload, lines)
                  if event == "compact" and personal_precompact_enabled(payload, env) else {})
    return {"mode": mode, "mode_source": source, "lines": lines,
            "action": "advise" if lines else "none", "message": "\n".join(lines), **structured}


def claude_failed_check(payload):
    """Return one known hook id only when a single git command failed."""
    error = payload.get("error")
    if not isinstance(error, str) or not re.match(r"\AExit code [1-9][0-9]*\r?(?:\n|\Z)", error):
        return None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if (payload.get("tool_name") != "Bash" or not isinstance(command, str)
            or len(command) > advisor_core.MAX_COMMAND_CHARS or "<<" in command):
        return None
    tokens = advisor_core._command_tokens(command)  # pylint: disable=protected-access
    words = list(advisor_core._command_words(tokens))  # pylint: disable=protected-access
    # A chain can fail in a different command; do not attribute its exit to git.
    if (any(advisor_core._separator(token) for token in tokens)  # pylint: disable=protected-access
            or len(words) != 1 or not fold_advice(payload)):
        return None
    name, args = words[0]
    args = [advisor_core.unquote(arg) for arg in args]
    while args and args[0] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace"):
        if len(args) < 2:
            return None
        args = args[2:]
    if name != "git" or not args or args[0] not in ("commit", "push"):
        return None
    return next((match.group(1) for match in re.finditer(
        r"(?m)^- hook id: ([a-z0-9][a-z0-9-]*)\r?$", error)
        if match.group(1) in CHECK_TARGETS), None)


def claude_event(payload, env):
    """Translate documented Claude failure and stop events into advisory output."""
    if not isinstance(payload, dict):
        return {}
    event = payload.get("hook_event_name")
    if event in ("Stop", "SubagentStop"):
        message = dispatch(payload, env, "stop")["message"]
        return {"systemMessage": message} if message else {}
    if event == "PostToolUseFailure" and payload.get("is_interrupt", False) is False:
        check = claude_failed_check(payload)
        if check:
            message = dispatch({**payload, "check": check}, env, "failed")["message"]
            if message:
                return {"hookSpecificOutput": {"hookEventName": event,
                                               "additionalContext": message}}
    return {}


def main():
    """Read one bounded shim payload; errors produce an empty object."""
    try:
        raw = sys.stdin.buffer.read(advisor_core.MAX_STDIN_BYTES + 1)
        if len(raw) > advisor_core.MAX_STDIN_BYTES:
            raise ValueError("payload too large")
        payload = json.loads(raw)
        entry = sys.argv[1] if len(sys.argv) > 1 else ""
        print(json.dumps(claude_event(payload, os.environ) if entry in ("", "claude")
                         else shim_event(payload, entry)))
    except Exception:  # pylint: disable=broad-exception-caught
        # Hook boundary: unexpected failures must not affect the host.
        print("{}")
    return 0


def shim_event(payload, entry):
    """Preserve existing pi and opencode shim behavior."""
    reminder = entry == "pi" and isinstance(payload, dict) and payload.get("kind") == "reminder"
    result = dispatch(payload, os.environ, "reminder" if reminder else
                      "tool" if entry == "pi" else "compact")
    if entry == "opencode":
        result["enabled"] = personal_precompact_enabled(payload, os.environ)
    if reminder:
        cwd = payload_cwd(payload)
        if enabled("tool-reminder", cwd=cwd, env=os.environ):
            advice = advisor_core.advise(advisor_core.event_from_pi(payload), os.environ)
            if advice:
                result["text"] = advice
    elif entry == "pi":
        cwd = payload_cwd(payload)
        event = advisor_core.event_from_pi(payload)
        if enabled("tool-advisor", cwd=cwd, env=os.environ):
            advice = advisor_core.advise(event, os.environ)
            if advice:
                result["lines"].insert(0, advice)
        if enabled("guard", default=False, cwd=cwd, env=os.environ) and event:
            import guard  # pylint: disable=import-outside-toplevel
            import hook_settings  # pylint: disable=import-outside-toplevel
            options = hook_settings.layered_hooks(cwd, os.environ).get("guard", {})
            options = options if isinstance(options, dict) else {}
            if event.get("tool") == "bash":
                _, advice = guard.evaluate(
                    event.get("command"), segment_threshold=options.get("segment_threshold", 3))
                if advice:
                    result["lines"].append(advice)
        result["message"] = "\n".join(result["lines"])
        result["action"] = "advise" if result["lines"] else "none"
    return result


if __name__ == "__main__":
    raise SystemExit(main())
