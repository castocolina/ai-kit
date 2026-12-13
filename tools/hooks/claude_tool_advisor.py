#!/usr/bin/env python3
"""Claude Code PreToolUse advisor: advice only, never permission or input changes."""

import importlib
import json
import os
import sys


def _fail_open(*_exc_info):
    try:
        sys.stdout.write("{}")
        sys.stdout.flush()
    except OSError:
        pass
    os._exit(0)


sys.excepthook = _fail_open
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
_session_start = importlib.import_module("claude_session_start")
emit = _session_start.emit
read_stdin = _session_start.read_stdin


def main():
    """Read one event and emit context-only advice; failures exit successfully."""
    advisor_core = importlib.import_module("advisor_core")
    raw = read_stdin(advisor_core.MAX_STDIN_BYTES)
    message = None
    try:
        if len(raw) > advisor_core.MAX_STDIN_BYTES:
            raise ValueError("payload too large")
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("invalid payload")
        dispatcher = importlib.import_module("dispatcher")
        cwd = dispatcher.payload_cwd(payload)
        if dispatcher.enabled("tool-advisor", cwd=cwd, env=os.environ):
            message = advisor_core.run_claude(raw, "advisor", os.environ)
            advice = dispatcher.dispatch(payload, os.environ, "tool")["message"]
            message = "\n".join(filter(None, (message, advice)))
        settings = importlib.import_module("hook_settings")
        if settings.enabled("guard", default=False, cwd=cwd, env=os.environ):
            event = advisor_core.event_from_claude(payload, "advisor")
            if event.get("tool") == "bash":
                guard = importlib.import_module("guard")
                options = settings.layered_hooks(cwd, os.environ).get("guard", {})
                options = options if isinstance(options, dict) else {}
                _action, advice = guard.evaluate(
                    event.get("command"), action=options.get("action", "advise"),
                    segment_threshold=options.get("segment_threshold", 3))
                message = "\n".join(filter(None, (message, advice)))
    except (ImportError, ValueError, TypeError, AttributeError):
        pass
    emit(message, event="PreToolUse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
