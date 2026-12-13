"""Host-neutral quota evidence contract; parent integrates the shared Phase 47 policy.

No real host adapter is verified yet. Callers must obtain evidence from a trusted
adapter, not from a reset message or an arbitrary host event.
"""


def matches(evidence: object, binding: object, now: int) -> bool:
    """Revalidate the current adapter evidence against the scheduled window."""
    return (
        eligible(evidence, now)
        and isinstance(evidence, dict)
        and isinstance(binding, dict)
        and all(
            binding.get(key) == evidence.get(key) for key in ("source", "account_id", "window_id")
        )
    )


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
