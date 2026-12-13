#!/usr/bin/env python3
"""Claude StopFailure wake hook: fail closed while trusted quota evidence is unavailable.

Event text is never passed to a subprocess. The separately armed generic wake
is left unchanged; this hook cannot arm or re-enable a wake.
"""

import importlib
import json
import os
from pathlib import Path

# Kept below the registered timeout for compatibility with the hook registry.
HOOK_DEADLINE_S = 8.0
HOOK_MIN_CHILD_S = 1.0


def wake_skill_dir():
    """Locate the wake skill relative to this hook."""
    return Path(__file__).resolve().parents[2] / "skills" / "ai-kit-session-wake"


def wake_module(name):
    """Import a module from the wake skill."""
    return importlib.import_module(f"ai_kit_session_wake.{name}")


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


def main():
    """Leave armed wakes untouched while trusted refresh evidence is unavailable."""
    try:
        start = importlib.import_module("claude_session_start")
        if not enabled(start.read_stdin(1024 * 1024)):
            return 0
    except (OSError, ValueError, TypeError, AttributeError, RuntimeError, ImportError):
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
