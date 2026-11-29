"""Asks jev for advisory per-agent effort choices from short purpose summaries."""

import copy
import subprocess

from . import changelog, gsd_catalog, presets

NOTE_KIND = "effort_jev_note"
NOTE_KEY = "effort.agent_overrides"
DECIDED_JEV = "jev"
DECIDED_DEFAULT = "default"
DECIDED_MIXED = "mixed"
BANDS = ("light", "standard", "heavy")
OVERRIDE_PREFIX = "effort.agent_overrides."
TIER_PREFIX = "effort.routing_tier_defaults."
JEV_WHY = "effort chosen by jev from the agent's purpose (a confident advisory answer)"
EFFORT_QUESTION = ("Which reasoning effort fits the work of this GSD agent best? Higher effort "
                   "costs more time and tokens; choose the lowest level that still does the work "
                   "well.")
# ai-kit seed: one sentence per agent the presets override; an agent without a row keeps its preset.
AGENT_PURPOSE = {
    "gsd-executor": ("Writes the code and tests that a plan's tasks describe, task by task, "
                     "and commits each one."),
    "gsd-code-fixer": ("Applies the fixes a code review found to the changed files and runs "
                       "their checks again."),
    "gsd-code-reviewer": ("Reviews the source files a phase changed for bugs, security problems "
                          "and code quality."),
}


def _criteria(rigor) -> dict:
    table = presets.PRESETS.get(rigor) if isinstance(rigor, str) else None
    if table is None:
        return {}
    grouped: dict[str, list[str]] = {}
    for band in BANDS:
        value = table.get(TIER_PREFIX + band)
        if isinstance(value, str):
            grouped.setdefault(value, []).append(band)
    if len(grouped) < 2:
        return {}
    return {value: "the effort GSD gives its " + " and ".join(bands)
            + (" tiers" if len(bands) > 1 else " tier") for value, bands in grouped.items()}


def _rows(entries: list) -> list[tuple[int, str]]:
    return [(i, row["key"][len(OVERRIDE_PREFIX):]) for i, row in enumerate(entries)
            if row.get("key", "").startswith(OVERRIDE_PREFIX) and row.get("op") == "set"
            and row.get("source") == "preset"
            and row["key"][len(OVERRIDE_PREFIX):] in AGENT_PURPOSE]


def _item(index: int, agent: str, criteria: dict) -> dict:
    return {"id": f"e{index}", "type": "choice", "instructions": EFFORT_QUESTION,
            "context": f"GSD agent {agent}: {AGENT_PURPOSE[agent]}", "criteria": dict(criteria)}


def _kept_answers(rows: list, answers: dict, criteria: dict, floor) -> dict[int, str]:
    """The confident answers, keyed by plan entry index."""
    kept: dict[int, str] = {}
    for i, row in enumerate(rows):
        choice, top, reason = answers.get(f"e{i}", (None, None, "no answer"))
        if reason == "" and choice in criteria and isinstance(top, (int, float)) and top >= floor:
            kept[row[0]] = choice
    return kept


def _confident(rows: list, criteria: dict, env: dict, run_fn) -> dict[int, str]:
    if not rows or not criteria:
        return {}
    jev = gsd_catalog.load_ai_kit_spec_module("jev_names")
    entry_path = jev.find_jev(env) if jev is not None else None
    if jev is None or entry_path is None:
        return {}
    items = [_item(i, agent, criteria) for i, (_idx, agent) in enumerate(rows)]
    floor = getattr(gsd_catalog.load_ai_kit_spec_module("lane_order"), "STABLE_TOP",
                    changelog.STABLE_TOP_FALLBACK)
    detection = gsd_catalog.load_ai_kit_spec_module("detection")
    if detection is not None:
        run_fn = detection.bounded_run(run_fn)
    answers = jev.ask_items(entry_path, items, env,
                            changelog.budgeted(run_fn, changelog.JEV_BUDGET_SECONDS), strict=True)
    return _kept_answers(rows, answers, criteria, floor)


def advise_effort(plan: dict, env: dict, run_fn=subprocess.run, offline: bool = False) -> dict:
    """Copy plan, apply confident advice and note its source; offline asks nothing."""
    out = copy.deepcopy(plan)
    entries = out.get("entries") or []
    rows = _rows(entries)
    chosen = {} if offline else _confident(rows, _criteria(out.get("rigor")), env, run_fn)
    for idx, choice in chosen.items():
        entries[idx].update(value=choice, source="jev", why=JEV_WHY)
    decided = (DECIDED_DEFAULT if not chosen else DECIDED_JEV if len(chosen) == len(rows)
               else DECIDED_MIXED)
    notes = [n for n in out.get("notes") or [] if n.get("kind") != NOTE_KIND]
    notes.append({"kind": NOTE_KIND, "key": NOTE_KEY, "text": f"effort decided by: {decided}"})
    out["notes"] = sorted(notes, key=lambda note: (note["kind"], note.get("key") or "",
                                                   note["text"]))
    return out
