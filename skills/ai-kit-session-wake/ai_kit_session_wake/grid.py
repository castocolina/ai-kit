"""Pure timing helpers; these functions do not verify or schedule quota actions.

Integration contract: before *each* quota calculation and again before scheduling
or firing, the caller must require quota_policy.eligible(evidence, now), using
Unix seconds, and bind the supplied anchor and deadline to that same evidence.
Persist the first verified window anchor immutably per account/window; never
replace it on refresh. The caller owns locking, durable slot membership, job
scheduling, per-session liveness checks, and independent generic wakes.
"""

import math

WINDOW_S = 5 * 60 * 60
HORIZON_S = 7 * 24 * 60 * 60
DEADLINE_MARGIN_S = 60
DEADLINE_MAX_AGE_S = 5 * 60


def _valid_time(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def slots(anchor, now):
    """Return grid instants >= now through anchor + seven days, inclusive.

    Both arguments are finite Unix seconds. A clock earlier than the immutable
    anchor starts at the anchor; invalid inputs raise ValueError. This is only
    arithmetic: the caller must enforce the module's evidence contract.
    """
    if not _valid_time(anchor) or not _valid_time(now):
        raise ValueError("anchor and now must be finite Unix seconds")
    first = max(0, math.ceil((now - anchor) / WINDOW_S))
    last = HORIZON_S // WINDOW_S
    return tuple(anchor + index * WINDOW_S for index in range(first, last + 1))


def pre_expiry_wake(deadline, now, observed_at):
    """Return deadline minus 60 seconds, or None for unusable evidence.

    All arguments are Unix seconds; the verified session-specific deadline must
    have been observed within five minutes, not in the future, and be no more
    than seven days ahead. The caller verifies evidence, freshness and session
    binding, and must not derive the deadline from a usage percentage.
    """
    if not all(_valid_time(value) for value in (deadline, now, observed_at)):
        return None
    if not 0 <= now - observed_at <= DEADLINE_MAX_AGE_S:
        return None
    if not DEADLINE_MARGIN_S < deadline - now <= HORIZON_S:
        return None
    return deadline - DEADLINE_MARGIN_S
