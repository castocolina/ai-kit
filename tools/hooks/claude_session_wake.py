#!/usr/bin/env python3
"""Refresh an existing generic Claude wake on a valid StopFailure event.

Event text is never passed to a subprocess and the hook cannot create an arm.
"""

import contextlib
import importlib
import json
import os
import re
import signal
import subprocess
import sys
import time

from wake_shared import eligible, matches_event, quota_evidence

# Kept below the registered timeout for compatibility with the hook registry.
HOOK_DEADLINE_S = 8.0
HOOK_MIN_CHILD_S = 1.0


def enabled(raw, hook_id="session-wake"):
    """Read the layered switch from the payload's absolute cwd, failing closed when unreadable."""
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return False
    settings = importlib.import_module("hook_settings")
    if not settings.personal_enabled(hook_id, os.environ):
        return False
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        return True
    return settings.enabled(hook_id, default=False, cwd=cwd, env=os.environ)


def main(argv=None):
    """Refresh only an existing exact-session generic wake, never passing event text."""
    started = time.monotonic()
    try:
        args = sys.argv[1:] if argv is None else argv
        if (
            len(args) != 2
            or args[0] != "--shim"
            or not os.path.isabs(args[1])
            or not os.path.isfile(args[1])
            or not os.access(args[1], os.R_OK)
        ):
            return 0
        shim = args[1]
        start = importlib.import_module("claude_session_start")
        raw = start.read_stdin(1024 * 1024)
        if not enabled(raw):
            return 0
        event = json.loads(raw)
        sid = event.get("session_id")
        if (
            not isinstance(sid, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", sid)
            or sid != os.environ.get("CLAUDE_CODE_SESSION_ID")
        ):
            return 0
        evidence = quota_evidence("claude", sid, os.environ, int(time.time()))
        if (
            not isinstance(evidence, dict)
            or not eligible(evidence, int(time.time()))
            or not matches_event(event, evidence)
        ):
            return 0
        remaining = HOOK_DEADLINE_S - (time.monotonic() - started)
        if remaining < HOOK_MIN_CHILD_S or not os.path.isfile(shim):
            return 0
        with subprocess.Popen(
            [
                sys.executable,
                shim,
                "quota-refresh",
                "--session-id",
                sid,
                "--reset-at",
                str(evidence["reset_at"]),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        ) as proc:
            try:
                proc.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(OSError):
                    os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
    except (OSError, ValueError, TypeError, AttributeError, RuntimeError, ImportError):
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
