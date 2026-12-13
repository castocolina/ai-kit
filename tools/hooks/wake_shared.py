"""Shared, host-neutral wake evidence and state paths."""

import os
from collections.abc import Mapping


def quota_evidence() -> object:
    """No real host adapter is verified yet."""
    return None


def state_dir(env: Mapping[str, str]) -> str:
    """`${XDG_STATE_HOME:-$HOME/.local/state}/ai-kit/session-wake` (D-05)."""
    base = env.get("XDG_STATE_HOME") or os.path.join(env.get("HOME", ""), ".local", "state")
    return os.path.join(base, "ai-kit", "session-wake")


def eligible(evidence: object, now: int) -> bool:
    """Accept only a fresh, verified personal account and its matching window."""
    if not isinstance(evidence, dict) or not isinstance(now, int) or isinstance(now, bool):
        return False
    observed = evidence.get("observed_at")
    expires = evidence.get("expires_at")
    account = evidence.get("account_id")
    return (
        evidence.get("verified") is True
        and evidence.get("account_type") == "personal"
        and evidence.get("window_type") == "personal"
        and all(
            isinstance(evidence.get(k), str) and bool(evidence[k].strip())
            for k in ("source", "account_id", "window_id")
        )
        and evidence.get("window_account_id") == account
        and isinstance(observed, int)
        and not isinstance(observed, bool)
        and isinstance(expires, int)
        and not isinstance(expires, bool)
        and 0 <= now - observed <= 300
        and now <= expires
    )
