"""Standalone wake notice and platform refusal; no scheduling or quota policy.

Integration: arm calls platform_refusal before resolving or writing scheduler
state, for every cause. fire.give_up passes build_notice a callback that checks
store and session separately and returns StoreCheck, then passes the resulting
body to send_notice. Map reasons to the closed codes below, never raw messages.
Print its diagnostic; notification failure must not change resume or cleanup
results. Preserve Phase 50's quota guard and generic non-quota wakes. Synthetic
Darwin tests are not live Mac verification; no launchd support is claimed.
"""

import os
import shlex
import shutil
import subprocess
from collections.abc import Callable, Mapping
from enum import Enum

from .state import SESSION_ID_RE


class StoreCheck(Enum):
    """Result of checking the store and, only if available, the exact session."""

    FOUND = "session found"
    SESSION_MISSING = "session not found"
    STORE_MISSING = "session store not found at <redacted path>"
    UNAVAILABLE = "session check unavailable"


_REASONS = {
    "cap": "wake attempt limit reached",
    "session_missing": "session not found",
    "resume_failed": "resume failed",
    "network": "network recovery stopped",
    "generic": "wake stopped",
}
_HOSTS = frozenset({"claude", "codex", "pi", "opencode", "cursor"})


def platform_refusal(platform: str) -> str | None:
    """Return a refusal before any arm effects on macOS; Linux still probes capabilities."""
    if platform.lower() == "darwin":
        return "unsupported: macOS session wake is not implemented (unverified on a Mac)"
    return None


def build_notice(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    platform: str,
    backend: str,
    host: str,
    session_id: str,
    reason: str,
    check_store: Callable[[], StoreCheck],
) -> str:
    """Compose only from validated identity and closed, non-sensitive check results."""
    if (
        host not in _HOSTS
        or not isinstance(session_id, str)
        or not SESSION_ID_RE.fullmatch(session_id)
    ):
        raise ValueError("invalid wake identity")
    try:
        checked = check_store()
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, subprocess.SubprocessError):
        # A failed diagnostic must not break wake cleanup.
        checked = StoreCheck.UNAVAILABLE
    if not isinstance(checked, StoreCheck):
        checked = StoreCheck.UNAVAILABLE
    why = (
        _REASONS.get(reason, "reason unavailable")
        if isinstance(reason, str)
        else "reason unavailable"
    )
    if platform.lower() == "linux" and backend == "systemd":
        unit = f"ai-kit-session-wake-{host}-{session_id}.service"
        log = f"log: {shlex.join(['journalctl', '--user', '-u', unit])}"
    else:
        log = "log route unavailable"
    return f"{host} {session_id[:8]}: {why}; {checked.value}; {log}"


def send_notice(  # pylint: disable=too-many-arguments
    platform: str,
    body: str,
    env: Mapping[str, str],
    *,
    which: Callable = shutil.which,
    run: Callable = subprocess.run,
    exists: Callable = os.path.exists,
) -> str:
    """Request a bounded Linux desktop notification; display is never confirmed."""
    if platform.lower() != "linux":
        return "notification unsupported; not delivered"
    try:
        executable = which("notify-send", path=env.get("PATH", ""))
        if not executable:
            return "notification unavailable (notify-send missing); not delivered"
        runtime_dir = env.get("XDG_RUNTIME_DIR", "")
        if not env.get("DBUS_SESSION_BUS_ADDRESS") and not (
            runtime_dir and exists(os.path.join(runtime_dir, "bus"))
        ):
            return "notification unavailable (session bus missing); not delivered"
        result = run(
            [executable, "--expire-time=30000", "ai-kit session wake gave up", body],
            capture_output=True,
            env=dict(env),
            timeout=5,
            check=False,
        )
        if result.returncode != 0:
            return "notification request failed; not delivered"
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, subprocess.SubprocessError):
        # Desktop failures and probe errors must never prevent cleanup.
        return "notification request failed or timed out; not delivered"
    return "notification requested; display unconfirmed (desktop may override expiration)"
