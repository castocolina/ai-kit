"""Pure cross-AI execution target selection (18 D-09/D-10/D-15/D-28/D-39).

Imports only ``.presets`` and ``.roles``. Target ids and inventory runtimes are the
same runtime ids. The script artifact ``config`` is the sole copy of runner
settings (no parallel ``targets[]`` list).
"""
import re
from typing import NamedTuple

from . import presets, roles

CROSS_AI_COMMAND = "node .planning/scripts/cross-ai.mjs"
# Keys whose value gsd-core runs as a shell command or script (D-44, U-1). The mapped value is
# the only one plan-set admits without --force; None means ai-kit never sets the key.
COMMAND_KEYS = {
    "workflow.cross_ai_command": CROSS_AI_COMMAND,
    "workflow.plan_bounce_script": None,
    "workflow.code_review_command": None,
    "workflow.test_command": None,
    "workflow.build_command": None,
}


def forced_command_warning(key: str) -> str:
    return f"{key} is a forced command; gsd-core runs it with full permissions"


# Model ids reach CLI argv: no leading dash (read as an option), no shell or space characters
# (U-4). The runner's MODEL_ID regex mirrors this one.
MODEL_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/#@+-]*")


def is_model_key(key: str) -> bool:
    """Plan keys whose value gsd-review passes to a reviewer CLI as its model."""
    return key.startswith("review.models.") or (
        key.startswith("review.reviewer_instances.") and key.endswith(".model")
    )


def model_id_problem(label: str, value) -> str | None:
    if isinstance(value, str) and MODEL_ID_RE.fullmatch(value):
        return None
    return f"{label}: model id {value!r} must match {MODEL_ID_RE.pattern}"


# Config key prefixes whose values are model ids (key names, not model names).
ID_CHECKED_KEY_PREFIXES = (
    "dynamic_routing.tier_models.",
    "model_profile_overrides.",
    "model_overrides.",
)
CODEX_SLOT_PREFIX = "model_profile_overrides.codex."


def model_value_problem(key: str, value) -> str | None:
    """Refuse wrong model value types or shapes on model keys without echoing the value."""
    if not key.startswith(ID_CHECKED_KEY_PREFIXES):
        return None
    if isinstance(value, dict) and key.startswith(CODEX_SLOT_PREFIX):
        value = value.get("model")
    elif not isinstance(value, str):
        return f"{key}: model value must be a model id string"
    if model_id_problem(key, value) is None:
        return None
    return f"{key}: model id must match {MODEL_ID_RE.pattern}"


# The runner's MODEL_ID_FLOOR (37 D-06) without anchors: one optional trailing [k=v,...]
# bracket; pinned to the template by a test.
RUNNER_MODEL_FLOOR_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/#@+-]*(?:\[[A-Za-z0-9._=,-]+\])?")


def runner_floor_problem(label: str, value) -> str | None:
    if isinstance(value, str) and RUNNER_MODEL_FLOOR_RE.fullmatch(value):
        return None
    return (f"{label}: model id {value!r} must match the runner floor "
            f"{RUNNER_MODEL_FLOOR_RE.pattern}")


SCRIPT_PATH = ".planning/scripts/cross-ai.mjs"
TEMPLATE_NAME = "cross-ai.mjs"
TEMPLATE_VERSION = 14
MIN_TIMEOUT_S = 1800
DEFAULT_PREFER = ("pi", "cursor", "opencode")
RUNNER_IDS = ("pi", "cursor", "opencode", "codex")
EXEC_DEFAULT_HOSTS = ("claude", "codex")
EXEC_EFFORT_TARGET = "medium"
# 37 D-07: an effort level is a token of this shape, never a member of a set; it is the
# runner's LEVEL_RE without anchors, pinned to the template by a test.
EFFORT_LEVEL_RE = re.compile(r"[a-z][a-z0-9_-]{0,15}")
CROSS_AI_FLAG = "--cross-ai"
NO_TARGET_TEXT = "no installed cross-AI target (pi, cursor, opencode)"
_ROUTER_WHY = "user-curated router (declared purpose: execute)"
_ENUMERATION_TAIL = {"failed": " (listing failed)", "empty": " (listing empty)"}


class Target(NamedTuple):
    cli: str
    model: str | None
    source: str | None
    why: str
    router_backed: bool
    candidates: list
    effort: str | None = None


def _runtime_cands(inv: dict, runner_id: str) -> list:
    return [c for c in inv["candidates"] if c.get("runtime") == runner_id]


def _declared_routers(pool: list, purpose: str) -> list:
    """Confirmed routers whose name declares ``purpose``, sorted by model id."""
    return sorted(
        (
            c
            for c in pool
            if c.get("is_router")
            and c.get("router_confirmed")
            and c.get("name_declared_purpose") == purpose
        ),
        key=lambda c: c["model"],
    )


def exec_effort(candidate: dict) -> str | None:
    """The effort to pin for a catalog pick (WR-06, 37 D-07): the selection's target clamped
    to the model's reasoning modes, for every runner (the runner composes the runtime's form or
    reports it ignored). None when the model reports no modes, none of its modes is on the
    effort ladder (no order to clamp by; the runtime keeps its own default), or the id already
    names an effort variant."""
    modes = candidate.get("reasoning_modes") or []
    if not modes or roles.effort_token(candidate["model"]) is not None:
        return None
    effort = roles.clamp_effort(EXEC_EFFORT_TARGET, modes)
    return effort if effort in modes else None


def _pick_for_runner(runner_id: str, cands: list, rigor: str) -> Target:
    ceiling = roles.host_ceiling(cands, presets.PRICE_PERCENTILE[rigor])
    routers = _declared_routers(cands, "execute")
    if routers:
        model = routers[0]["model"]
        return Target(runner_id, model, "router-declared", _ROUTER_WHY, True, [])
    pick = roles.best_pick(cands, "execution", EXEC_EFFORT_TARGET, ceiling.value)
    if pick is not None:
        why = roles.pick_why(pick, "execution", EXEC_EFFORT_TARGET, ceiling)
        effort = exec_effort(pick.candidate)
        return Target(
            runner_id, pick.candidate["model"], "catalog-score", why, False, [], effort
        )
    fallback = roles.choice_candidates(cands, "execution", ceiling.value)
    return Target(
        runner_id,
        None,
        None,
        "no execution model within ceiling",
        False,
        fallback,
    )


def exec_targets(inv: dict, rigor: str, prefer=DEFAULT_PREFER) -> list[Target]:
    """Preference-ordered execution targets on installed non-host runtimes (18 D-10)."""
    host = inv["host"]
    installed = inv["installed_runtimes"]
    out: list[Target] = []
    for runner_id in prefer:
        if runner_id not in RUNNER_IDS:
            continue
        if runner_id == host:
            continue
        if runner_id not in installed:
            continue
        cands = _runtime_cands(inv, runner_id)
        target = _pick_for_runner(runner_id, cands, rigor)
        if not cands:
            # C-W12: an empty pool states its enumeration cause, never a ceiling outcome.
            status = (inv.get("runtime_enumeration") or {}).get(runner_id, "")
            tail = _ENUMERATION_TAIL.get(status, "")
            target = target._replace(why=f"no {runner_id} models enumerated{tail}")
        out.append(target)
    return out


def exec_default(host: str, targets: list) -> tuple[str, str]:
    """D-39 default for ``workflow.cross_ai_execution`` when the flag is omitted."""
    if host in EXEC_DEFAULT_HOSTS:
        if targets:
            names = ", ".join(t.cli for t in targets)
            return ("y", f"D-39: cross-AI execution defaults on {host} with target(s) {names}")
        return ("n", NO_TARGET_TEXT)
    return ("n", f"execution stays on the host for {host} (spec §6)")


def timeout_ok(value) -> bool:
    """The one runner-timeout rule (PT-07): an int, not a bool, at least MIN_TIMEOUT_S."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= MIN_TIMEOUT_S


def timeout_value(existing) -> int:
    return existing if timeout_ok(existing) else MIN_TIMEOUT_S


def timeout_problem(label: str, value) -> str | None:
    if timeout_ok(value):
        return None
    return f"{label} must be an integer >= {MIN_TIMEOUT_S} (got {value!r})"


def timeout_why(key: str, existing) -> str:
    """The timeout entry's reason; it names a current value that the plan replaces (38 R10)."""
    why = f"cross-AI outer timeout (18 D-12); minimum {MIN_TIMEOUT_S}s"
    if existing is None or timeout_ok(existing):
        return why
    if isinstance(existing, (bool, int, float)):
        return f"{why}; replaced by {MIN_TIMEOUT_S}: {timeout_problem(key, existing)}"
    # 38 R10: free text never repeats a string or container value; existing carries it.
    return (
        f"{why}; replaced by {MIN_TIMEOUT_S}: {key} holds a {type(existing).__name__}, "
        f"not an integer >= {MIN_TIMEOUT_S}"
    )


def manager_flags_value(existing) -> str:
    if isinstance(existing, str) and existing.strip():
        tokens = existing.split()
        if CROSS_AI_FLAG in tokens:
            return existing
        return existing.strip() + f" {CROSS_AI_FLAG}"
    return CROSS_AI_FLAG


REVIEW_COUNT = {"mvp": 1, "standard": 1, "rigorous": 2}
REVIEW_EFFORT_TARGET = "high"
OPENCODE_EFFORT_EFFECT = (
    "accepted by opencode v2.0.31 as the #<level> suffix of the model id (not rejected in the "
    "ai-kit Phase 20 effort suffix probe); other versions and whether the effort is applied "
    "are unverified"
)
CLAUDE_ALIAS_EFFECT = (
    "alias mapping inferred: Claude Code runs the alias's current model"
)
_REVIEW_ROUTER_WHY = "user-curated router (declared purpose: review)"


class Lane(NamedTuple):
    slug: str
    model_key: str
    effort_key: str | None
    effort: str | None
    model: str
    candidate: dict
    vendor: str | None
    source: str
    why: str


def eligible_lanes(inv: dict) -> list[dict]:
    """Registry lanes (gsd-core review_lanes, D-24) that can host a non-host reviewer."""
    host = inv["host"]
    installed = set(inv.get("installed_runtimes") or [])
    valid = inv["gsd_core"]["valid_keys"]
    accepted = set(valid.get("accepted") or [])
    rejected = set(valid.get("rejected") or [])
    lanes = inv["gsd_core"].get("review_lanes") or []
    out: list[dict] = []
    for lane in lanes:
        if not isinstance(lane, dict):
            continue
        slug = lane.get("slug")
        runtime = lane.get("runtime")
        model_key = lane.get("model_key")
        if not isinstance(slug, str) or slug in (host, "pi"):
            continue
        if not isinstance(runtime, str) or runtime not in installed:
            continue
        if not isinstance(model_key, str) or not model_key:
            continue
        if model_key not in accepted or model_key in rejected:
            continue
        if not any(
            c.get("runtime") == runtime and not c.get("is_host", False)
            for c in inv.get("candidates") or []
        ):
            continue
        out.append(lane)
    return out


def lane_pool(lane: dict, inv: dict) -> list[dict]:
    runtime = lane.get("runtime")
    pool = [
        c
        for c in inv.get("candidates") or []
        if c.get("runtime") == runtime and not c.get("is_host", False)
    ]
    if lane.get("slug") == "claude":
        return roles.claude_alias_rows(pool)
    return pool


def lane_value(lane: dict, candidate: dict) -> str:
    if lane.get("slug") == "claude":
        alias = roles.claude_alias_for(candidate["model"])
        if alias is not None:
            return alias
    return candidate["model"]


def lane_effort(lane: dict, rigor: str, candidate: dict) -> str | None:
    effort_key = lane.get("effort_key")
    if effort_key is None:
        return None
    modes = candidate.get("reasoning_modes") or []
    if rigor == "rigorous" and "xhigh" in modes:
        return "xhigh"
    return lane.get("default_effort")


def _vendor_keep(excluded: set[str | None]):
    def keep(c: dict) -> bool:
        vendor = c.get("vendor")
        return vendor is not None and vendor not in excluded

    return keep


def _lane_rank_key(lane: Lane) -> tuple:
    if lane.source == "router-declared":
        return (0, lane.slug)
    return (1, roles.tie_key(lane.candidate, "review"), lane.slug)


def _lane_row(lane: dict, cand: dict, rigor: str, source: str, why: str) -> Lane:
    return Lane(
        lane["slug"],
        lane["model_key"],
        lane.get("effort_key"),
        lane_effort(lane, rigor, cand),
        lane_value(lane, cand),
        cand,
        cand.get("vendor"),
        source,
        why,
    )


def _pick_lane(lane: dict, inv: dict, rigor: str, excluded: set[str | None]) -> Lane | None:
    pool = lane_pool(lane, inv)
    if not pool:
        return None
    routers = _declared_routers(pool, "review")
    if routers:
        why = f"{_REVIEW_ROUTER_WHY}; exempt from vendor-different rule (D-04)"
        return _lane_row(lane, routers[0], rigor, "router-declared", why)
    ceiling = roles.host_ceiling(pool, presets.PRICE_PERCENTILE[rigor])
    pick = roles.best_pick(
        pool,
        "review",
        REVIEW_EFFORT_TARGET,
        ceiling.value,
        keep=_vendor_keep(excluded),
    )
    if pick is None:
        return None
    cand = pick.candidate
    slug = lane["slug"]
    vendor = cand.get("vendor")
    tail = roles.pick_why(pick, "review", REVIEW_EFFORT_TARGET, ceiling)
    excl = sorted(v for v in excluded if v)
    why = (
        f"review lane {slug}: inferred vendor {vendor} differs from excluded "
        f"{excl} (SPEC R2); {tail}"
    )
    return _lane_row(lane, cand, rigor, "catalog-score", why)


def _ranked_lanes(
    eligible: list[dict], inv: dict, rigor: str, excluded: set[str | None],
) -> list[Lane]:
    picked = [_pick_lane(lane, inv, rigor, excluded) for lane in eligible]
    lanes = [lane for lane in picked if lane is not None]
    return sorted(lanes, key=_lane_rank_key)


def select_lanes(
    inv: dict, rigor: str, planner_vendor: str | None,
) -> tuple[list[Lane], list[dict]]:
    """Pick review lanes in registry order rules (D-01, SPEC R2). Routers rank first."""
    notes: list[dict] = []
    eligible = eligible_lanes(inv)
    want = REVIEW_COUNT.get(rigor, 1)
    excluded: set[str | None] = {planner_vendor} if planner_vendor else {None}
    ranked = _ranked_lanes(eligible, inv, rigor, excluded)
    if not ranked:
        return [], notes
    chosen = [ranked[0]]
    if want < 2:
        return chosen, notes
    reason = "only one eligible review lane"
    if len(eligible) > 1:
        first = chosen[0]
        excl = set(excluded)
        if first.vendor is not None:
            excl.add(first.vendor)
        rest = [lane for lane in eligible if lane["slug"] != first.slug]
        second_ranked = _ranked_lanes(rest, inv, rigor, excl)
        if second_ranked:
            chosen.append(second_ranked[0])
        reason = (
            "no other review lane has a candidate within the ceiling whose vendor differs "
            "from the planner's and the first reviewer's"
        )
    if len(chosen) < want:
        # SPEC R2: Rigorous otherwise gets 1 lane plus a note.
        notes.append({
            "kind": "review_lane",
            "key": "review.default_reviewers",
            "text": f"{reason}; {rigor} wanted {want}",
        })
    return chosen, notes


def script_artifact(targets: list[Target], timeout: int) -> dict:
    """One runtime per call (25.1 D-14): the first target in the menu order, with or
    without a model. The per-CLI maps stay the owner's menu."""
    if not targets:
        raise ValueError("script_artifact needs at least one target")
    runtime = targets[0].cli
    models = {t.cli: t.model for t in targets if t.model is not None}
    choices = {runtime: {"candidates": targets[0].candidates}} if targets[0].model is None else {}
    status = "needs_choice" if choices else "ok"
    why_tail = "; ".join(f"{t.cli}: {t.why}" for t in targets)
    config = {
        "runtime": runtime,
        "models": models,
        "outer_timeout_s": timeout,
        "router_backed": {t.cli: t.router_backed for t in targets if t.model is not None},
    }
    effort = {t.cli: t.effort for t in targets if t.model is not None and t.effort}
    if effort:
        config["effort"] = effort
    return {
        "kind": "cross-ai-script",
        "path": SCRIPT_PATH,
        "template": TEMPLATE_NAME,
        "version": TEMPLATE_VERSION,
        "config": config,
        "choices": choices,
        "status": status,
        "source": "preset",
        "why": f"cross-AI execution runner (18 D-09); {why_tail}",
    }
