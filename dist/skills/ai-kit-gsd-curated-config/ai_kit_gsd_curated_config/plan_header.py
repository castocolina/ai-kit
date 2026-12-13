"""Header edits for plan-set: plan:rigor, plan:profile, plan:cross-ai.review and
plan:cross-ai.exec rebuild the plan from the same inventory and re-apply the user's own
plan-set and plan-unset decisions through the edit functions, so every refusal still runs.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from typing import NamedTuple

from . import plan_edit, presets, recommend

HEADER_PREFIX = "plan:"
ANSWER_VALUES = ("y", "n", "default")
# Each header key: the RecommendOpts field it sets, its values (None: the model profiles) and
# the plan entries it decides; a header edit replaces an older decision on those entries.
HEADER_TABLE = {
    "plan:rigor": ("rigor", presets.RIGORS, ()),
    "plan:profile": ("profile", None, ("model_profile",)),
    "plan:cross-ai.review": ("cross_ai_review", ANSWER_VALUES,
                             ("workflow.plan_review_convergence",)),
    "plan:cross-ai.exec": ("cross_ai_exec", ANSWER_VALUES, ("workflow.cross_ai_execution",)),
}
HEADER_KEYS = tuple(HEADER_TABLE)


class HeaderEdit(NamedTuple):
    plan: dict
    inv: dict
    affinity: dict | None
    encode: Callable[[str, object], str]


def _answer(plan: dict, name: str) -> str | None:
    """An explicit cross-AI answer of the old plan, or None when it was derived."""
    row = (plan.get("cross_ai") or {}).get(name) or {}
    return None if row.get("defaulted", True) else row.get("answer")


def _check_cross_ai(plan: dict) -> None:
    """Refuse a hand-edited cross_ai header before any of it is read."""
    cross_ai = plan.get("cross_ai")
    rows = [cross_ai.get(n) for n in ("review", "exec")] if isinstance(cross_ai, dict) else [None]
    if not all(isinstance(row, dict) and row.get("answer") in ("y", "n")
               and isinstance(row.get("defaulted"), bool) for row in rows):
        raise plan_edit.PlanEditError("the plan's cross_ai header is malformed; re-run recommend")


def _header_opts(edit: HeaderEdit) -> recommend.RecommendOpts:
    _check_cross_ai(edit.plan)
    return recommend.RecommendOpts(
        profile=edit.plan["profile"], rigor=edit.plan["rigor"],
        cross_ai_review=_answer(edit.plan, "review"),
        cross_ai_exec=_answer(edit.plan, "exec"), affinity=edit.affinity,
    )


def _changed_opts(opts: recommend.RecommendOpts, key: str, raw: str,
                  profiles: tuple[str, ...]) -> recommend.RecommendOpts:
    if key not in HEADER_TABLE:
        raise plan_edit.PlanEditError(
            f"{key} is not a header key; header keys: {', '.join(HEADER_KEYS)}")
    field, values, _governed = HEADER_TABLE[key]
    allowed = profiles if values is None else values
    if raw not in allowed:
        raise plan_edit.PlanEditError(
            f"{key}: expected one of {', '.join(allowed)} (got {raw!r})")
    return opts._replace(**{field: None if raw == "default" else raw})


def _raw_text(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value)


def _carry_decisions(edit: HeaderEdit, plan: dict, key: str, raw: str) -> tuple[dict, list[str]]:
    """Re-apply old decisions in entry order; the header replaces its governed decision."""
    warnings: list[str] = []
    governed = HEADER_TABLE[key][2]
    for old in edit.plan.get("entries") or []:
        old_key = old.get("key")
        why = old.get("why")
        if why not in (plan_edit.USER_WHY, plan_edit.UNSET_WHY):
            continue
        if old_key in governed:
            warnings.append(f"replaced your decision for {old_key}: {key} {raw} decides it now")
            continue
        if why == plan_edit.UNSET_WHY and old_key not in {e["key"] for e in plan["entries"]}:
            warnings.append(f"dropped your decision for {old_key}: "
                            "the rebuilt plan has no such key")
            continue
        call = plan_edit.EditCall(plan, edit.inv, False, edit.encode)
        try:
            if why == plan_edit.USER_WHY:
                plan, extra = plan_edit.plan_set(call, old_key, _raw_text(old.get("value")))
            else:
                plan, extra = plan_edit.plan_unset(call, old_key)
        except plan_edit.PlanEditError as exc:
            warnings.append(f"dropped your decision for {old_key}: {exc}")
            continue
        warnings.extend(extra)
        warnings.append(f"kept your decision for {old_key}")
    return plan, warnings


def _artifact_config(plan: dict) -> tuple[str | None, dict]:
    """(source, config) of the plan's runner artifact; (None, {}) without one."""
    artifacts = plan.get("artifacts") or []
    if not artifacts or not isinstance(artifacts[0], dict):
        return None, {}
    return artifacts[0].get("source"), artifacts[0].get("config") or {}


def _reopened_choices(old_plan: dict, new_plan: dict) -> list[str]:
    """Runner choices the rebuilt artifact does not hold; the artifact is never carried."""
    source, old = _artifact_config(old_plan)
    new_source, new = _artifact_config(new_plan)
    if source != "user" or new_source is None:  # no runner artifact: nothing can be picked again
        return []
    old_models = old.get("models") or {}
    new_models = new.get("models") or {}
    out = [f"reopened {plan_edit.SCRIPT_MODEL_PREFIX}{runner} (was {model}); pick it again"
           for runner, model in sorted(old_models.items()) if new_models.get(runner) != model]
    out.extend(f"reopened {plan_edit.SCRIPT_MODEL_PREFIX}{runner} "
               "(not in your edited runner menu); "
               "plan-unset it again to remove it"
               for runner in sorted(new_models) if runner not in old_models)
    if old.get("runtime") and old.get("runtime") != new.get("runtime"):
        out.append(f"reopened {plan_edit.SCRIPT_RUNTIME_KEY} (was {old['runtime']}); pick it again")
    return out


def _strip_when_execution_off(plan: dict, warnings: list[str]) -> list[str]:
    """Drop replayed execution settings when execution is off and name replacements."""
    if plan["cross_ai"]["exec"]["answer"] != "n":
        return warnings
    before = [entry["key"] for entry in plan["entries"]]
    plan_edit.strip_execution_deps(plan)
    left = {entry["key"] for entry in plan["entries"]}
    stripped = [k for k in before if k not in left]
    kept_lines = {f"kept your decision for {k}" for k in stripped}
    return ([w for w in warnings if w not in kept_lines]
            + [f"replaced your decision for {k}: plan:cross-ai.exec n decides it now"
               for k in stripped])


def rebuild(
    edit: HeaderEdit, key: str, raw: str, profiles: tuple[str, ...],
) -> tuple[dict, list[str]]:
    """Rebuild with one header changed and user decisions re-applied; refuse on error."""
    opts = _changed_opts(_header_opts(edit), key, raw, profiles)
    rebuilt = recommend.build_plan(edit.inv, opts)
    plan, warnings = _carry_decisions(edit, rebuilt, key, raw)
    warnings = _strip_when_execution_off(plan, warnings)
    warnings.extend(_reopened_choices(edit.plan, rebuilt))
    return plan, warnings
