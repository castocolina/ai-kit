"""Role selection helpers for spec §4 (D-03, D-06, D-16, D-25, D-27).

Pure functions only: no I/O, clock, or environment. `EFFORT_LADDER` mirrors the
module-internal ladder in gsd-core `model-catalog.cjs` (not exported from node).
"""
from __future__ import annotations

import math
from typing import NamedTuple

from . import presets

TIER_PURPOSE = {"opus": "planning", "sonnet": "general", "haiku": "mechanical"}
TIER_EFFORT_BAND = {"opus": "heavy", "sonnet": "standard", "haiku": "light"}
EFFORT_LADDER = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")
# The installed gsd-core's allowed effort values: bin/lib/model-resolver.cjs VALID_EFFORTS (:957)
# plus 'inherit' (EFFORT_SET, :963); a drift test reads that file.
GSD_EFFORTS = ("minimal", "low", "medium", "high", "xhigh", "max", "inherit")
# Levels gsd-core renders differently per host (bin/lib/model-catalog.cjs EFFORT_ARGV clamp:
# claude :228 and codex :246 map minimal to low; opencode :235 and pi :254 pass every level).
HOST_EFFORT_CLAMP = {"claude": {"minimal": "low"}, "codex": {"minimal": "low"}}
CLAUDE_ALIASES = ("fable", "opus", "sonnet", "haiku")
# The GSD agents each skill role serves; a role absent here serves no agent.
SKILL_ROLE_AGENTS = {
    "review_lens": ("gsd-code-reviewer",),
    "edit_lens": ("gsd-planner", "gsd-plan-checker"),
    "ui_lens": ("gsd-ui-researcher", "gsd-ui-checker", "gsd-ui-auditor"),
}
# The skill scan reads plugin skills for claude only; loading them on other runtimes is unverified.
PLUGIN_SKILL_HOSTS = ("claude",)


def pi_session_ids(inv: dict) -> list[str]:
    """Return bare ids only: gsd-core writes the value into every request verbatim,
    and a provider/model string would break the session."""
    session = inv.get("pi_session")
    provider = session.get("provider") if isinstance(session, dict) else None
    if not isinstance(provider, str) or not provider:
        return []
    prefix = provider + "/"
    ids = {
        model[len(prefix):]
        for row in inv.get("candidates", [])
        if isinstance(row, dict)
        and row.get("runtime") == "pi"
        and isinstance((model := row.get("model")), str)
        and model.startswith(prefix)
        and model[len(prefix):]
    }
    return sorted(ids)


def claude_alias_for(model: str) -> str | None:
    for alias in CLAUDE_ALIASES:
        if model.startswith(f"claude-{alias}-"):
            return alias
    return None


def _version_key(model: str) -> tuple:
    return tuple(int(p) for p in model.split("-") if p.isdigit()), model


def claude_alias_rows(cands: list) -> list:
    """Claude Code lists several ids per alias but runs the alias's current model, so
    rank one row per alias: its highest-version non-fast id (inferred representative,
    not a verified alias -> id map). Ids without an alias are dropped."""
    best: dict[str, dict] = {}
    for c in cands:
        alias = claude_alias_for(c["model"])
        if alias is None or c["fast_twin_of"] is not None:
            continue
        held = best.get(alias)
        if held is None or _version_key(c["model"]) > _version_key(held["model"]):
            best[alias] = c
    return [best[alias] for alias in sorted(best)]


def _ladder_index(token: str | None) -> int:
    return EFFORT_LADDER.index(token) if token in EFFORT_LADDER else -1


def _nearest_effort(target: str, tokens) -> tuple[str, str] | None:
    """`(token, rule)`: exact, else the nearest lower ladder step, else the nearest
    higher (D-27); `None` when `target` is off the ladder or nothing is on it."""
    if target in tokens:
        return target, "exact"
    t_idx = _ladder_index(target)
    if t_idx < 0:
        return None
    lower = [t for t in tokens if 0 <= _ladder_index(t) < t_idx]
    if lower:
        return max(lower, key=_ladder_index), "nearest lower"
    higher = [t for t in tokens if _ladder_index(t) > t_idx]
    if higher:
        return min(higher, key=_ladder_index), "nearest higher"
    return None


class Ceiling(NamedTuple):
    """Rigor price cap over eligible host families."""

    value: float | None
    q: float | None
    families: int


class Pick(NamedTuple):
    """One scored family variant chosen for a slot."""

    candidate: dict
    rule: str
    capped: bool


def effort_token(model: str) -> str | None:
    parts = model.split("-")
    if parts and parts[-1] == "fast":
        parts = parts[:-1]
    if parts and parts[-1] in EFFORT_LADDER:
        return parts[-1]
    return None


def clamp_effort(target: str, modes: list) -> str:
    hit = _nearest_effort(target, modes)
    return hit[0] if hit is not None else target


def effort_problem(key: str, value) -> str | None:
    """The refusal for an effort.* value outside GSD_EFFORTS, else None; never echo it."""
    if not key.startswith("effort.") or value in GSD_EFFORTS:
        return None
    return f"{key}: effort must be one of {', '.join(GSD_EFFORTS)}"


def effort_clamp_note(key: str, value, host: str) -> str | None:
    """A note when gsd-core renders this effort value as another level on host, else None."""
    clamped = (HOST_EFFORT_CLAMP.get(host, {}).get(value)
               if key.startswith("effort.") and isinstance(value, str) else None)
    if clamped is None:
        return None
    return f"{key}: gsd-core renders {value} as {clamped} on {host}"


def tie_key(c: dict, purpose: str) -> tuple:
    score = c["purpose_scores"][purpose]
    price = c["price"]
    price_key = math.inf if price is None else price
    return (-score, price_key, c["model"])


def price_ceiling(prices: list, q: float | None) -> float | None:
    if q is None or not prices:
        return None
    ordered = sorted(prices)
    n = len(ordered)
    return ordered[max(0, math.ceil(q * n) - 1)]


def host_ceiling(cands: list, q: float | None) -> Ceiling:
    family_prices: dict[str, float] = {}
    for c in cands:
        if c["score_axes"] <= 0 or c["fast_twin_of"] is not None or c["is_router"]:
            continue
        if c["price"] is None:
            continue
        fam = c["family"]
        price = c["price"]
        if fam not in family_prices or price < family_prices[fam]:
            family_prices[fam] = price
    val = price_ceiling(list(family_prices.values()), q)
    return Ceiling(val, q, len(family_prices))


def ceiling_text(c: Ceiling) -> str:
    if c.q is None:
        return "no ceiling"
    if c.value is None:
        return "no priced family"
    pct = int(c.q * 100)
    return f"<= {c.value:g}/1M, {pct}th pct of {c.families} families"


def _variant_groups(members: list) -> dict[str | None, list]:
    tokens = [effort_token(m["model"]) for m in members]
    suffixed = sum(token is not None for token in tokens)
    groups: dict[str | None, list] = {}
    for m, token in zip(members, tokens, strict=True):
        # shortcut: a lone -max (gpt-5.1-codex-max beside gpt-5.1-codex) is read as a
        # product name, -max with another ladder-suffixed sibling as an effort step;
        # upgrade when a host reports real effort variants.
        if token == "max" and suffixed < 2:
            token = None
        groups.setdefault(token, []).append(m)
    return groups


def pick_variant(members: list, purpose: str, target: str) -> tuple[dict, str]:
    # shortcut: the family grouping (vendor._MODEL_TIER_SUFFIXES) does not strip
    # minimal/ultra, so such ids form their own family; upgrade when a host lists them.
    groups = _variant_groups(members)

    def best(token: str | None) -> dict:
        return min(groups[token], key=lambda c: tie_key(c, purpose))

    hit = _nearest_effort(target, groups)
    if hit is not None:
        return best(hit[0]), hit[1]
    if None in groups:
        return best(None), "bare"
    # Only an off-ladder target gets here: pick independent of input order (R7).
    return best(min(groups, key=_ladder_index)), "lowest available"


def _eligible_pool(cands: list, purpose: str, keep) -> list:
    pool = [
        c
        for c in cands
        if purpose in c["purpose_scores"]
        and c["fast_twin_of"] is None
        and not c["is_router"]
    ]
    if keep is not None:
        pool = [c for c in pool if keep(c)]
    return pool


def _family_variants(pool: list, purpose: str, target: str) -> list[tuple[dict, str]]:
    by_family: dict[str, list] = {}
    for c in pool:
        by_family.setdefault(c["family"], []).append(c)
    return [pick_variant(members, purpose, target) for members in by_family.values()]


def within_ceiling(c: dict, ceiling_value: float | None) -> bool:
    if ceiling_value is None:
        return True
    if c["price"] is None:
        return True
    return c["price"] <= ceiling_value


def best_pick(
    cands: list,
    purpose: str,
    target: str,
    ceiling_value: float | None,
    keep=None,
) -> Pick | None:
    pool = _eligible_pool(cands, purpose, keep)
    if not pool:
        return None
    chosen = _family_variants(pool, purpose, target)
    variants = [c for c, _rule in chosen]
    in_cap = [c for c in variants if within_ceiling(c, ceiling_value)]
    if in_cap:
        best = min(in_cap, key=lambda c: tie_key(c, purpose))
        rule = next(r for c, r in chosen if c is best)
        return Pick(best, rule, False)
    def _cap_key(item: tuple[dict, str]) -> tuple:
        c, _rule = item
        price = c["price"]
        assert price is not None
        return (price, tie_key(c, purpose))

    best_c, best_rule = min(chosen, key=_cap_key)
    return Pick(best_c, best_rule, True)


def pick_why(pick: Pick, purpose: str, target: str, ceiling: Ceiling) -> str:
    c = pick.candidate
    ct = ceiling_text(ceiling)
    if pick.capped:
        head = f"no family within ceiling ({ct}); cheapest eligible used"
    else:
        head = f"best {purpose} score within ceiling ({ct})"
    token = None if pick.rule == "bare" else effort_token(c["model"])
    token_label = token if token is not None else "bare"
    tail = (
        f"; effort variant {token_label} of inferred family {c['family']} "
        f"for target {target} ({pick.rule})"
    )
    if c["price"] is None:
        tail += "; price unknown"
    return head + tail


def choice_candidates(
    cands: list, purpose: str, ceiling_value: float | None, limit: int = 3
) -> list[dict]:
    """Price-ordered fallback rows for a `needs_choice` slot. Only reached after
    `best_pick` found no eligible `purpose`-scored candidate, so no row has a score."""
    pool = [c for c in cands if c["fast_twin_of"] is None and not c["is_router"]]

    def _price_order(c: dict) -> tuple:
        p = c["price"]
        return (p is None, p if p is not None else 0, c["model"])

    within = [c for c in pool if within_ceiling(c, ceiling_value)]
    rest = [c for c in pool if c not in within]
    ordered = sorted(within, key=_price_order) + sorted(rest, key=_price_order)
    out = []
    for c in ordered[:limit]:
        if c["score_axes"] <= 0:
            why = "no scores; ordered by price, not quality"
        else:
            why = f"no {purpose} score; ordered by price, not quality"
        out.append({
            "model": c["model"],
            "runtime": c["runtime"],
            "score": None,
            "price": c["price"],
            "why": why,
        })
    return out


def agent_tier(agent: str, gsd_core: dict, profile: str, shifts: dict) -> str | None:
    """`model_profiles` is profile -> {agent: tier} (normalized by the inventory). A
    missing profile cell reads the balanced one, like gsd-core's computeProfileTier."""
    phase = gsd_core["agent_to_phase_type"].get(agent)
    if phase is not None and phase in shifts:
        tier = shifts[phase]
    else:
        profiles = gsd_core["model_profiles"]
        tier = profiles.get(profile, {}).get(agent) or profiles.get("balanced", {}).get(agent)
    if tier not in presets.TIERS:
        return None
    return tier


def used_tiers(gsd_core: dict, profile: str, shifts: dict) -> tuple[str, ...]:
    agents = {a for column in gsd_core["model_profiles"].values() for a in column}
    seen = {agent_tier(a, gsd_core, profile, shifts) for a in agents}
    return tuple(t for t in presets.TIERS if t in seen)
