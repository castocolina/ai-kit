"""Pure skill-role wiring and preservation; all inputs arrive through inventory."""
from typing import NamedTuple

from . import roles, skills

NO_AGENT_TEXT = "{name}: role {role} maps to no GSD agent; not assigned"
NO_SKILLS_TEXT = "no host skills found on {host}: no role assignment"
CLASSIFY_TEXT = ('unsorted skills are never assigned by guess: {names}; sort them with '
                 'classify-skills --cwd "<target>" (advisory proposals when jev is installed, '
                 "none without it; with jev it sends each unsorted skill's name and redacted "
                 "description to jev, so run it only after Step 0's yes, else sort them by hand)")
UNSCREENED_TEXT = ("{count} unsorted skills are not offered to classify-skills (a project skills "
                   "folder the shared skill table does not scan, or a name it does not show); "
                   "they are never assigned by guess")
UNCARRIED_TEXT = ("{agent}: {names} not added: agent_skills.{agent} holds an item a plan entry "
                  "cannot carry, so the list is kept as configured")
UNKNOWN_AGENT_TEXT = "{agent}: not a gsd-core agent on this host; {names} not proposed"
KEEP_WHY = "kept as configured: a wired skill is never removed"


class RoleInputs(NamedTuple):
    seed_order: list
    host: str
    classifiable: frozenset
    pickable: frozenset | None = None


class WiringResult(NamedTuple):
    adds: list
    kept: list
    notes: list
    classify: list


class MergeLimits(NamedTuple):
    agents_known: dict
    cap: int
    pickable: frozenset | None = None


class MergeResult(NamedTuple):
    lists: dict
    keeps: list
    notes: list
    whys: dict
    shown: frozenset | None = None


class _Lookup(NamedTuple):
    by_name: dict
    by_ref: dict
    seed_role: dict
    current: dict
    seed_order: list
    pickable: frozenset | None = None


class _MergeCtx(NamedTuple):
    by_ref: dict
    cap: int
    pickable: frozenset | None = None


def _note(key: str, text: str) -> dict:
    return {"kind": "skill_role_note", "key": key, "text": text}


def ref_name(ref: str) -> str:
    """Return the final skill name in a reference or path."""
    return ref.replace("/", ":").rsplit(":", 1)[-1]


def skill_items(value) -> list | None:
    """Read a skill list, marking non-string items that a plan cannot carry."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item if isinstance(item, str) else None for item in value]
    return None


def current_lists(agent_skills) -> dict:
    """Return readable agent skill lists, preserving their item order."""
    out = {}
    if isinstance(agent_skills, dict):
        for agent, value in agent_skills.items():
            items = skill_items(value)
            if isinstance(agent, str) and items is not None:
                out[agent] = items
    return out


def role_of(name: str, inv: dict) -> str:
    """Read the host or shared scan role, falling back to the seed."""
    scan = inv.get("skill_roles")
    scan = scan if isinstance(scan, dict) else {}
    for key in (inv.get("host"), "agents"):
        entry = scan.get(key)
        rows = entry.get("skills") if isinstance(entry, dict) else None
        for row in rows or []:
            if (isinstance(row, dict) and row.get("name") == name
                    and isinstance(row.get("role"), str)):
                return row["role"]
    for row in inv.get("skill_seed") or []:
        if isinstance(row, dict) and row.get("name") == name:
            return row.get("role") or "unsorted"
    return "unsorted"


def host_rows(inv: dict) -> list[dict]:
    """Return wireable host skills with their roles and references in name order."""
    names = sorted({row["name"] for row in inv.get("skills") or []
                    if isinstance(row, dict) and isinstance(row.get("name"), str)})
    out = []
    for name in names:
        row = skills.locate(name, inv)
        if row is None or skills.unwired_reason(name, inv) is not None:
            continue
        out.append({"name": name, "role": role_of(name, inv), "root_kind": row.get("root_kind"),
                    "ref": skills.reference_for(row)})
    return out


def _role(name: str, look: _Lookup) -> str:
    return (look.by_name[name]["role"] if name in look.by_name
            else look.seed_role.get(name) or "unsorted")


def _first_present(role: str, look: _Lookup) -> str | None:
    ordered = [row.get("name") for row in look.seed_order
               if isinstance(row, dict) and row.get("role") == role]
    ordered += sorted(name for name, row in look.by_name.items() if row["role"] == role)
    return next((name for name in ordered
                 if name in look.by_name and look.by_name[name]["role"] == role
                 and (look.pickable is None or name in look.pickable)), None)


def _held(agent: str, role: str, look: _Lookup) -> tuple[bool, dict | None]:
    for item in look.current.get(agent) or []:
        if item is None:
            continue
        name = look.by_ref[item]["name"] if item in look.by_ref else ref_name(item)
        if _role(name, look) == role:
            return True, look.by_ref.get(item)
    return False, None


def _wiring_row(agent: str, role: str, row: dict) -> dict:
    return {"agent": agent, "skill": row["name"], "role": role, "ref": row["ref"],
            "root_kind": row["root_kind"]}


def _sorting(rows: list, classifiable: frozenset) -> tuple[list, list]:
    notes, classify, unscreened = [], [], 0
    for row in rows:
        if row["name"].startswith("gsd-"):
            continue
        if row["role"] == "unsorted":
            if row["name"] in classifiable:
                classify.append(row["name"])
            else:
                unscreened += 1
        elif row["role"] not in roles.SKILL_ROLE_AGENTS:
            notes.append(_note(row["name"], NO_AGENT_TEXT.format(
                name=row["name"], role=row["role"])))
    if unscreened:
        notes.append(_note("skills", UNSCREENED_TEXT.format(count=unscreened)))
    return notes, sorted(classify)


def role_assignments(rows: list, agent_skills: dict, inputs: RoleInputs) -> WiringResult:
    """Propose first available role skills without replacing a held role."""
    if not rows:
        return WiringResult([], [], [_note("skills", NO_SKILLS_TEXT.format(host=inputs.host))], [])
    look = _Lookup({row["name"]: row for row in rows}, {row["ref"]: row for row in rows},
                   {row.get("name"): row.get("role") for row in inputs.seed_order
                    if isinstance(row, dict)}, current_lists(agent_skills), inputs.seed_order,
                   inputs.pickable)
    out = WiringResult([], [], *_sorting(rows, inputs.classifiable))
    for role, agents in roles.SKILL_ROLE_AGENTS.items():
        pick = _first_present(role, look)
        for agent in agents:
            held, row = _held(agent, role, look)
            if held:
                if row is not None:
                    out.kept.append(_wiring_row(agent, role, row))
                continue
            if pick is not None:
                out.adds.append(_wiring_row(agent, role, look.by_name[pick]))
    return out


def _adds_by_agent(wiring: WiringResult, agents_known: dict) -> tuple[dict, list]:
    groups, notes = {}, []
    for row in wiring.adds:
        groups.setdefault(row["agent"], []).append(row)
    for agent in list(groups):
        if agent not in agents_known:
            rows = groups.pop(agent)
            notes.append(_note(f"agent_skills.{agent}", UNKNOWN_AGENT_TEXT.format(
                agent=agent, names=", ".join(row["skill"] for row in rows))))
    return groups, notes


def _planned(role: list, items: list, family: list, mctx: _MergeCtx) -> list | None:
    """Combine role adds, current items and capped family adds, or keep unmappable lists."""
    if any(item not in mctx.by_ref for item in items):
        return None
    base = role + [mctx.by_ref[item] for item in items if mctx.by_ref[item] not in role]
    eligible = [name for name in family if name not in base
                and (mctx.pickable is None or name in mctx.pickable)]
    return base + eligible[:max(mctx.cap - len(base), 0)]


def _why(agent: str, adds: dict, kept: list) -> str:
    return "; ".join([f"role {row['role']}: {row['skill']}" for row in adds.get(agent, [])]
                     + [f"role {row['role']}: {row['skill']} (kept)"
                        for row in kept if row["agent"] == agent])


def merge_wiring(resolved: dict, wiring: WiringResult, agent_skills: dict, rows: list,
                 limits: MergeLimits) -> MergeResult:
    """Merge adds without removing current skills; keep lists that cannot be carried."""
    current = current_lists(agent_skills)
    adds, notes = _adds_by_agent(wiring, limits.agents_known)
    mctx = _MergeCtx({row["ref"]: row["name"] for row in rows}, limits.cap, limits.pickable)
    out = MergeResult({}, [], notes, {})
    for agent in sorted(set(resolved) | set(adds) | set(current)):
        role = [row["skill"] for row in adds.get(agent, [])]
        if agent not in resolved and not role:
            out.keeps.append(agent)
            continue
        planned = _planned(role, current.get(agent, []), resolved.get(agent, []), mctx)
        if planned is None:
            out.keeps.append(agent)
            if role:
                out.notes.append(_note(f"agent_skills.{agent}", UNCARRIED_TEXT.format(
                    agent=agent, names=", ".join(role))))
            continue
        if not planned:
            if agent in current:
                out.keeps.append(agent)
            continue
        out.lists[agent] = planned
        why = _why(agent, adds, wiring.kept)
        if why:
            out.whys[agent] = why
    return out


def shown_names(rows: list, inv: dict) -> frozenset | None:
    """Return safely screenable names, or None when there is no seed."""
    if not isinstance(inv.get("skill_seed"), list):
        return None
    screened = inv.get("skill_classifiable")
    offered = set(screened) if isinstance(screened, list) else set()
    return frozenset(row["name"] for row in rows
                     if row["role"] != "unsorted" or row["name"] in offered)


def classify_note(wiring: WiringResult) -> list[dict]:
    if not wiring.classify:
        return []
    shown = ", ".join(wiring.classify[:skills.PROPOSAL_CAP])
    if len(wiring.classify) > skills.PROPOSAL_CAP:
        shown += f" and {len(wiring.classify) - skills.PROPOSAL_CAP} more"
    return [{"kind": "classify_offer", "key": "classify-skills",
             "text": CLASSIFY_TEXT.format(names=shown)}]


LENS_ROLES = ("review_lens", "ui_lens")
UI_ONLY_SKILLS = ("impeccable",)
PLUGIN_TEXT = ("{name}: a plugin skill; not proposed: plugin skills load on {hosts} only "
               "(unverified on {runtime})")
NO_UI_TEXT = "{name}: a UI lens; not proposed: the project has no UI (frontend detection)"
KEPT_UI_TEXT = "{name} kept for {agent}: the project has no UI, and a wired lens is never removed"


class LensGate(NamedTuple):
    runtime: str
    frontend: bool


def _lens_note(key: str, text: str) -> dict:
    return {"kind": "lens_note", "key": key, "text": text}


def eligible_names(rows: list, gate: LensGate) -> tuple[frozenset, list]:
    """Return eligible new host skills and exclusion notes; current items are never filtered."""
    names, notes = [], []
    for row in rows:
        if row["root_kind"] == "plugin" and gate.runtime not in roles.PLUGIN_SKILL_HOSTS:
            notes.append(_lens_note(row["name"], PLUGIN_TEXT.format(
                name=row["name"], hosts=", ".join(roles.PLUGIN_SKILL_HOSTS), runtime=gate.runtime)))
        elif not gate.frontend and (row["role"] == "ui_lens" or row["name"] in UI_ONLY_SKILLS):
            notes.append(_lens_note(row["name"], NO_UI_TEXT.format(name=row["name"])))
        else:
            names.append(row["name"])
    return frozenset(names), notes


def lens_proposal(rows: list, base: WiringResult, gate: LensGate) -> WiringResult:
    """The review and UI lens slice of `base`; report kept UI lenses without a UI.

    `base` is `role_assignments` over `rows` with the pickable names `eligible_names` gives for
    `gate`."""
    _pickable, notes = eligible_names(rows, gate)
    kept = [row for row in base.kept if row["role"] in LENS_ROLES]
    if not gate.frontend:
        for row in kept:
            if row["role"] == "ui_lens":
                notes.append(_lens_note(f"agent_skills.{row['agent']}", KEPT_UI_TEXT.format(
                    name=row["skill"], agent=row["agent"])))
    return WiringResult([add for add in base.adds if add["role"] in LENS_ROLES], kept, notes, [])
