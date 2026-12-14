#!/usr/bin/env python3
"""SessionStart startup probe of decisions-classifier through one bounded child process.

Never sends question content and prints backend names only. Any failure emits ``{}`` and exits 0.
"""

import importlib
import json
import os
import re
import sys


def _fail_open(*_exc_info):
    """Emit an empty successful response even when a sibling import fails."""
    try:
        sys.stdout.write("{}")
        sys.stdout.flush()
    except OSError:
        pass
    os._exit(0)


sys.excepthook = _fail_open
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
_session_start = importlib.import_module("claude_session_start")
read_stdin = _session_start.read_stdin
emit = _session_start.emit

PROBE_TIMEOUT_SECONDS = 3.0
_BACKEND_NAME = re.compile(r"^[a-z0-9_-]{1,32}$")


def compose_probe(report):
    """Return the user-visible and model-context lines for selectable backends only."""
    if not isinstance(report, dict) or report.get("status") != "ok":
        return "", ""
    candidates = report.get("candidates")
    if not isinstance(candidates, list):
        return "", ""
    names = [name for name in candidates
             if isinstance(name, str) and _BACKEND_NAME.fullmatch(name)]
    if not names:
        return "", ""
    backends = ", ".join(names)
    user_line = f"ai-kit: decision classifier is ready (backends: {backends})."
    context = (f"The decisions-classifier client can classify typed yes/no, choice and score "
               f"questions through these backends: {backends}. For agent decisions follow "
               "decisions-advisor; it can reason independently without the classifier.")
    return user_line, context


def _personally_enabled(raw):
    """A project file cannot turn on this model-sensitive probe by itself."""
    settings = importlib.import_module("hook_settings")
    personal = settings.personal_enabled("decision-probe", os.environ)
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        payload = {}
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        return personal
    return personal and settings.enabled("decision-probe", default=False, cwd=cwd, env=os.environ)


def main():
    """Drain the host payload, run the shared bounded probe, then emit or fail open."""
    if not _personally_enabled(read_stdin()):
        emit(None)
        return 0
    core = importlib.import_module("precompact_core")
    # Parent env: client_env resolves the jev knob here and forwards only an off switch.
    client = core.find_client(os.environ)
    if client is None:
        emit(None)
        return 0
    env = core.client_env(os.environ, None, PROBE_TIMEOUT_SECONDS,
                          os.path.join(os.path.dirname(os.path.realpath(__file__)),
                                       ".never-created-config"))
    report = core.run_probe(client, env, PROBE_TIMEOUT_SECONDS)
    user_line, context = compose_probe(report)
    emit(context, user_line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
