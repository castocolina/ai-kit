"""Stack reconciliation, cascade, conflict resolution and hotfix (plans 29.1-01 and 29.1-03).

`sync` runs first in `checkpoint`, `ready`, `hotfix` and `restack`; `start`, `guard`, `show`,
`boundary`, `merge-chain`, `consent` and `settings` never sync. With consent it fetches and
records externally merged units as merged. When the remote trunk carries non-merge commits that
the bottom unmerged unit does not hold, it cascades the stack onto the trunk. Before that, when a
unit's parent branch moved past the parent tip recorded for it (a plain commit on a lower unit,
or a lower unit folded or amended over its pushed tip), it restacks that unit and the units above
it onto the new tip, keeping every unit's own commits; such a sync pushes nothing, the trunk
cascade included. A stop restores every branch and the record as they were when the command
started.

`cascade` restacks the unmerged units above a moved point with one `git rebase --update-refs
--onto <new> <old> <top>`. A rebase stop pauses it: the conflicting paths and the stage-0 index
are saved to the restack file, and nothing else is written. `restack --continue` checks the
agent's resolution (no conflict markers, only the conflicting paths changed), continues the
rebase, runs the adapter gates and then the project's own gates with the top unit checked out,
and only then pushes atomically, leased on the recorded `pushed` shas. Without project gates the
resolved stack stays local and unpushed (`no_gates`). Any refused step restores every branch,
except `bad_resolution`, which keeps the rebase paused so the agent can fix it and re-run.
The gh-stack backend and the merge chain are not built here (plan 29.1-03 Task 3).
"""

import json
import os
import re
import shlex
import subprocess

import flow_git
from flow_git import primary_remote, run_git
from flow_record import (
    FlowError,
    _atomic_write_json,
    common_dir,
    consented,
    find_entry,
    read_record,
    read_settings,
    render,
    write_record,
)

RESTACK_NAME = "ai-kit-restack.json"
_HOTFIX_NAME = re.compile(r"[A-Za-z0-9._-]{1,64}")
_MARKERS = ("<<<<<<<", ">>>>>>>")


class _GateFailure(FlowError):
    """A refusal after the rebase finished: `lines` carries the report's gates line."""

    def __init__(self, reason, detail, lines):
        super().__init__(reason, detail)
        self.lines = lines


def _restack_path(repo):
    return common_dir(repo) / RESTACK_NAME


def _load_state(repo):
    path = _restack_path(repo)
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def restack_pending(repo):
    """True while a restack is paused or resolved and not yet published or aborted."""
    return _load_state(repo) is not None


def _save_state(repo, state):
    _atomic_write_json(_restack_path(repo), state)


def _clear_state(repo):
    _restack_path(repo).unlink(missing_ok=True)


def _toplevel(repo):
    return os.path.realpath(run_git(repo, "rev-parse", "--show-toplevel").strip())


def _dirty(repo):
    return bool(run_git(repo, "status", "--porcelain", "--untracked-files=no").strip())


def _rebase_in_progress(repo):
    for name in ("rebase-merge", "rebase-apply"):
        path = run_git(repo, "rev-parse", "--path-format=absolute", "--git-path", name)
        if os.path.isdir(path.strip()):
            return True
    return False


def _worktrees(repo):
    """(path, branch) for every worktree that has a branch checked out."""
    pairs, path = [], None
    for line in run_git(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line.startswith("branch refs/heads/") and path is not None:
            pairs.append((path, line[len("branch refs/heads/"):]))
    return pairs


def restore(repo, state):
    """Put every saved branch back at its starting tip and HEAD on branch_before.

    Detaches first so no checked-out branch blocks update-ref, then switches back, so HEAD,
    index and tracked files all match the saved tip. Never uses reset, clean or checkout paths.
    """
    if _dirty(repo):
        raise FlowError("dirty_tree", "changes appeared during the restack; restore stopped")
    run_git(repo, "switch", "--detach")
    for branch, saved in state["tips"].items():
        current = flow_git.rev(repo, f"refs/heads/{branch}")
        if current is not None and current != saved:
            run_git(repo, "update-ref", f"refs/heads/{branch}", saved, current)
    run_git(repo, "switch", state["branch_before"])
    _clear_state(repo)


def _abort_and_restore(repo, state):
    if _rebase_in_progress(repo):
        run_git(repo, "rebase", "--abort")
    if state.get("entry_record") is not None:
        write_record(repo, state["entry_record"])
    restore(repo, state)


def _unmerged_above(record, moved_unit):
    """The unmerged stacked units above the moved unit, or all of them when none moved."""
    units = record["units"]
    start = 0
    if moved_unit is not None:
        start = next(i for i, entry in enumerate(units) if entry["id"] == moved_unit) + 1
    return [entry for entry in units[start:]
            if entry["kind"] == "stacked" and entry["state"] != "merged"]


def _range_branches(repo, old, top):
    return {ref.removeprefix("refs/heads/") for ref in run_git(
        repo, "for-each-ref", "--format=%(refname)", f"--merged=refs/heads/{top}",
        f"--no-merged={old}", "refs/heads").splitlines()}


def _preflight(repo, record, branches, old, top):
    """Refuse before any write: a branch checked out elsewhere, or a local branch outside the
    record that would move with --update-refs."""
    current = _toplevel(repo)
    for path, branch in _worktrees(repo):
        if branch in branches and os.path.realpath(path) != current:
            raise FlowError("branch_in_worktree", f"{branch} is checked out in {path}")
    recorded = {entry["branch"] for entry in record["units"]}
    in_range = _range_branches(repo, old, top)
    for name in sorted(in_range - recorded):
        raise FlowError("unrecorded_branch",
                        f"local branch {name} is not a recorded unit and sits in the range")
    return in_range


def _boundary(repo, settings, above, moved_entry, old_tip):
    """(new tip, old boundary) of one cascade: the remote trunk for a trunk move (old = the
    bottom unit's recorded parent_tip), else the moved branch (old = the checkpoint's old_tip)."""
    if moved_entry is None:
        remote = primary_remote(repo, settings)
        new_ref = f"refs/remotes/{remote}/{above[0]['target']}"
        old = above[0]["parent_tip"]
    else:
        new_ref = f"refs/heads/{moved_entry['branch']}"
        old = old_tip
    new = flow_git.rev(repo, new_ref)
    if new is None:
        raise FlowError("no_trunk", f"{new_ref} does not resolve")
    return new, old


def _tips(repo, branches):
    return {name: flow_git.rev(repo, f"refs/heads/{name}") for name in sorted(branches)}


def _conflicting(repo):
    out = run_git(repo, "diff", "--name-only", "--diff-filter=U", "-z")
    return [path for path in out.split("\0") if path]


def _stage_zero(repo):
    """path -> "<mode> <blob>" for every stage-0 index entry (NUL-separated, exact names)."""
    snapshot = {}
    for entry in run_git(repo, "ls-files", "-s", "-z").split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        mode, blob, stage = meta.split()
        if stage == "0":
            snapshot[path] = f"{mode} {blob}"
    return snapshot


def _pause(repo, state):
    """Keep the rebase paused: save the conflicting paths and the index snapshot, then refuse."""
    conflicts = _conflicting(repo)
    state.update(paused=True, conflicts=conflicts, index=_stage_zero(repo))
    state.setdefault("notes", {})
    _save_state(repo, state)
    raise FlowError("conflict", "paths: " + ", ".join(conflicts)
                    + "; then fold.py restack --continue or fold.py restack --abort")


def _rebase_units(repo, state, top, new, old):
    """git rebase --update-refs over old..top; a conflict pauses, any other stop restores."""
    try:
        run_git(repo, "switch", top)
        # a lower-unit pass keeps a unit's own commit even when the new lower tip already
        # holds its patch
        run_git(repo, "rebase", "--update-refs",
                *(("--reapply-cherry-picks", "--empty=keep") if state.get("keep") else ()),
                "--onto", new, old, top)
    except FlowError as exc:
        if _rebase_in_progress(repo):
            _pause(repo, state)
        _abort_and_restore(repo, state)
        raise FlowError("rebase_conflict", f"{exc.detail}; every branch restored") from exc


def _rebased(repo, above, new, old):
    """(entry, new tip, new parent tip) for each restacked unit, bottom-up.

    --update-refs leaves a unit with no commits of its own at `old`; move it to `new`."""
    out, parent = [], new
    for entry in above:
        tip = flow_git.rev(repo, f"refs/heads/{entry['branch']}")
        if tip == old:
            run_git(repo, "update-ref", f"refs/heads/{entry['branch']}", new, old)
            tip = new
        out.append((entry, tip, parent))
        parent = tip
    return out


def _push_refs(repo, rebased, moved_entry):
    """Leased refs for the one atomic push: each pushed unit, and the moved unit when pushed."""
    refs = []
    for entry, tip, _parent in rebased:
        if entry["pushed"] is not None and tip != entry["pushed"]:
            refs.append((entry["branch"], entry["pushed"], None))
    if moved_entry is not None and moved_entry["pushed"] is not None:
        moved_tip = flow_git.rev(repo, f"refs/heads/{moved_entry['branch']}")
        if moved_tip != moved_entry["pushed"]:
            refs.append((moved_entry["branch"], moved_entry["pushed"], None))
    return refs


def _record_rebase(repo, rebased, pushed_now, moved_entry, first_push=True):
    """Each restacked unit's parent_tip; pushed or pending tips. Pending is a sha to push later.
    With first_push False (a sync pass that does not publish) a unit with neither a pushed nor a
    pending sha gets no pending tip: a restack never makes a unit's first push."""
    for entry, tip, parent in rebased:
        entry["parent_tip"] = parent
        if entry["branch"] in pushed_now:
            entry["pushed"], entry["pending"] = tip, None
        elif tip != entry["pushed"] and (first_push or entry["pushed"] is not None
                                         or entry.get("pending") is not None):
            entry["pending"] = tip
    if moved_entry is not None and moved_entry["branch"] in pushed_now:
        moved_entry["pushed"] = flow_git.rev(repo, f"refs/heads/{moved_entry['branch']}")
        moved_entry["pending"] = None


def _push_or_restore(repo, settings, record, state, refs):
    if not refs:
        return
    try:
        flow_git.push(repo, settings, record, refs)
    except FlowError:
        _abort_and_restore(repo, state)
        raise


def _publish(repo, settings, record, state):
    """After the rebase finished: leased push (with consent), record update, switch back.

    Units come from the saved state, so a resumed restack publishes the same set as the first.
    """
    above = [find_entry(record, unit_id) for unit_id in state["units"]]
    moved_entry = find_entry(record, state["moved_unit"]) if state["moved_unit"] else None
    rebased = _rebased(repo, above, state["new"], state["old"])
    push = consented(repo) and state.get("publish", True)
    refs = _push_refs(repo, rebased, moved_entry) if push else []
    _push_or_restore(repo, settings, record, state, refs)
    _record_rebase(repo, rebased, {branch for branch, _expected, _src in refs}, moved_entry,
                   state.get("publish", True))
    write_record(repo, record)
    run_git(repo, "switch", state["branch_before"])
    _clear_state(repo)
    return [entry["id"] for entry, _tip, _parent in rebased]


def cascade(repo, settings, record, moved_unit=None, old_tip=None):
    """Restack the unmerged units above a moved point; returns the restacked unit ids.

    Trunk case (moved_unit None): onto the remote trunk. Lower-unit case: onto the moved unit's
    branch, with old_tip (the checkpoint's old boundary). A clean rebase pushes every restacked
    unit that was pushed, plus the moved unit when pushed, in one atomic push leased on the
    recorded `pushed` shas. A rebase stop pauses (see `_pause`). Without consent nothing is
    pushed and each unit's new tip is kept as pending. settings may carry "restack":
    {"publish": bool, "keep": bool, "entry": _command_entry(...)}: publish False pushes nothing
    (also after restack --continue) and keeps the new tip of each unit with a pushed or pending
    sha as pending, never a first push; keep replays every own commit; the entry tips and
    record are what a stop restores.
    """
    if _dirty(repo):
        raise FlowError("dirty_tree", "commit or discard the working tree changes first")
    head = flow_git.head_branch(repo)
    if not head:
        raise FlowError("detached_head", "check out a unit branch before restacking")
    above = _unmerged_above(record, moved_unit)
    if not above:
        return []
    moved_entry = find_entry(record, moved_unit) if moved_unit is not None else None
    new, old = _boundary(repo, settings, above, moved_entry, old_tip)
    if new == old:
        return []
    branches = {entry["branch"] for entry in above} | {head}
    if moved_entry is not None:
        branches.add(moved_entry["branch"])
    top = above[-1]["branch"]
    in_range = _preflight(repo, record, branches, old, top)
    flow_git.guard_branches(repo, settings, record,
                            in_range | {entry["branch"] for entry in above})
    opts = settings.get("restack") or {}
    state = {"schema": 1, "branch_before": head,
             "tips": {**_tips(repo, branches), **opts.get("entry", {}).get("tips", {})},
             "old": old, "new": new, "moved_unit": moved_unit, "units": [e["id"] for e in above],
             "top": top, "paused": False, "resolved": False,
             "publish": opts.get("publish", True),
             "keep": opts.get("keep", False),
             "entry_record": opts.get("entry", {}).get("entry_record")}
    _save_state(repo, state)
    _rebase_units(repo, state, top, new, old)
    return _publish(repo, settings, record, state)


def _moved_lower(repo, record):
    """(parent unit id, old boundary) of the highest open unit whose parent unit's branch moved
    past the recorded parent tip, or None; _check_stack refuses a unit that left its boundary."""
    open_units = [e for e in record["units"] if e["kind"] == "stacked" and e["state"] != "merged"]
    by_branch = {e["branch"]: e for e in open_units}
    for entry in reversed(open_units):
        lower = by_branch.get(entry["parent"])
        if lower is None:
            continue
        tip = flow_git.rev(repo, f"refs/heads/{lower['branch']}")
        if tip is None or tip == entry["parent_tip"]:
            continue
        return lower["id"], entry["parent_tip"]
    return None


def _check_stack(repo, record):
    """Refuse before any lower-unit pass when an open unit's branch is gone (branch_missing) or
    does not hold its recorded parent tip (wrong_parent): a pass would move refs git cannot
    place."""
    for entry in record["units"]:
        if entry["kind"] != "stacked" or entry["state"] == "merged":
            continue
        ref = f"refs/heads/{entry['branch']}"
        if flow_git.rev(repo, ref) is None:
            raise FlowError(
                "branch_missing",
                f"unit {entry['id']} branch {entry['branch']} does not exist; start of that "
                "unit recreates it at its recorded tip; nothing was restacked")
        if not flow_git.is_ancestor(repo, entry["parent_tip"], ref):
            raise FlowError(
                "wrong_parent",
                f"unit {entry['id']} branch {entry['branch']} does not hold its recorded "
                f"parent tip {entry['parent_tip'][:12]}; nothing was restacked")


def _command_entry(repo, record):
    """The rollback state of one syncing command, taken once before its first pass: every open
    unit's tip, HEAD's branch and the record."""
    branches = {e["branch"] for e in record["units"]
                if e["kind"] == "stacked" and e["state"] != "merged"}
    head = flow_git.head_branch(repo)
    if head:
        branches.add(head)
    return {"schema": 1, "branch_before": head,
            "tips": {b: t for b, t in _tips(repo, branches).items() if t is not None},
            "entry_record": json.loads(json.dumps(record)), "paused": False, "conflicts": []}


def _keep_entry(repo, saved, reason):
    """After a stop: leave the command-entry state for restack --abort when a branch or the
    record moved since entry, clear it when nothing moved; a paused pass keeps its own state,
    which carries the same entry tips and record."""
    if reason == "conflict":
        return
    now = {b: t for b, t in _tips(repo, saved["tips"]).items() if t is not None}
    if now != saved["tips"] or read_record(repo) != saved["entry_record"]:
        # parsed content: publish and write_record lay the JSON out differently
        _save_state(repo, saved)
    else:
        _clear_state(repo)


def _trunk_has_new_commits(repo, remote, bottom):
    """True when the remote trunk has non-merge commits the bottom unmerged unit lacks."""
    proc = subprocess.run(
        ["git", "-C", str(repo), "rev-list", "--no-merges", "--count",
         f"refs/remotes/{remote}/{bottom['target']}", f"^refs/heads/{bottom['branch']}"],
        capture_output=True, check=False)
    if proc.returncode != 0:
        return False
    return proc.stdout.decode("utf-8").strip() not in ("", "0")


def _restack_lower(repo, settings, record):
    """The lower-unit passes of one sync, highest first; the command-entry state is re-saved
    after each pass; returns the restacked ids."""
    restacked = []
    for _ in range(len(record["units"])):
        moved = _moved_lower(repo, record)
        if moved is None:
            break
        ids = cascade(repo, settings, record, moved_unit=moved[0], old_tip=moved[1])
        _save_state(repo, settings["restack"]["entry"])
        if not ids:
            break
        restacked += [i for i in ids if i not in restacked]
    return restacked


def _sync_restacked(repo, settings, record):
    """Fetch with consent, reconcile merges, restack the units above each moved lower unit
    (highest first), then cascade a moved trunk; a sync that restacked a lower unit pushes
    nothing; returns the restacked ids."""
    if _load_state(repo) is not None:
        raise FlowError("restack_pending", "fold.py restack --continue or fold.py restack --abort")
    remote = primary_remote(repo, settings)
    if consented(repo):
        run_git(repo, "fetch", "--prune", "-q", remote)
    changed = False
    for entry in record["units"]:
        if entry["state"] != "merged" and flow_git.merged_on_remote(repo, settings, entry):
            entry["state"] = "merged"
            changed = True
    if changed:
        write_record(repo, record)
    bottom = next((entry for entry in record["units"]
                   if entry["kind"] == "stacked" and entry["state"] != "merged"), None)
    lower = _moved_lower(repo, record) is not None
    trunk = bottom is not None and _trunk_has_new_commits(repo, remote, bottom)
    if not (lower or trunk):
        return []
    if lower:
        _check_stack(repo, record)
    saved = _command_entry(repo, record)
    _save_state(repo, saved)
    try:
        restacked = _restack_lower(
            repo, dict(settings, restack={"publish": False, "keep": True, "entry": saved}),
            record) if lower else []
        if trunk:
            restacked += [i for i in cascade(
                repo, dict(settings, restack={"publish": not lower, "entry": saved}), record)
                          if i not in restacked]
    except FlowError as exc:
        _keep_entry(repo, saved, exc.reason)
        raise
    _clear_state(repo)
    return restacked


def sync(repo, settings, record):
    """Fetch with consent, reconcile merges, restack moved lower units and cascade a moved trunk
    (flow_unit reads no value)."""
    _sync_restacked(repo, settings, record)


def _parse_notes(items):
    notes = {}
    for item in items or []:
        path, _sep, how = item.partition("=")
        notes[path] = how
    return notes


def _has_marker(path):
    """A `<<<<<<<` or `>>>>>>>` line, or a `=======` line after a `<<<<<<<` (not a heading)."""
    opened = False
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            stripped = line.rstrip("\r\n")
            opened = opened or stripped.startswith("<<<<<<<")
            if stripped.startswith(_MARKERS) or (opened and stripped == "======="):
                return True
    return False


def _check_resolution(repo, state, notes):
    """Refuse a resolution with a conflict marker, a change outside the conflicting files, or an
    unstaged change; then stage the conflicting paths by name."""
    top = _toplevel(repo)
    conflicts = state["conflicts"]
    kept = [path for path in conflicts if os.path.exists(os.path.join(top, path))]
    for path in kept:
        if _has_marker(os.path.join(top, path)):
            raise FlowError("bad_resolution", f"{path} still has a conflict marker")
    if kept:
        run_git(repo, "add", "--", *kept)
    for path in conflicts:
        if path not in kept:  # resolved by deleting the file
            run_git(repo, "rm", "--cached", "-q", "--", path)
    current = _stage_zero(repo)
    for path in sorted(set(current) | set(state["index"])):
        if path not in conflicts and current.get(path) != state["index"].get(path):
            raise FlowError("bad_resolution", f"{path} changed outside the conflicting files")
    for path in run_git(repo, "diff", "--name-only", "-z").split("\0"):
        if path and path not in conflicts:
            raise FlowError("bad_resolution", f"{path} has an unstaged change")
    state["notes"] = {**state.get("notes", {}), **notes}


def _check_resolved_tips(repo, state):
    for branch, saved in state["resolved_tips"].items():
        if flow_git.rev(repo, f"refs/heads/{branch}") != saved:
            raise FlowError("bad_resolution", f"{branch} moved after the resolution was saved")


def _continue_rebase(repo, state):
    """Continue the paused rebase; another stop pauses again, any other failure restores."""
    try:
        run_git(repo, "-c", "core.editor=true", "rebase", "--continue")
    except FlowError as exc:
        if _rebase_in_progress(repo):
            _pause(repo, state)
        _abort_and_restore(repo, state)
        raise FlowError("rebase_conflict", f"{exc.detail}; every branch restored") from exc


def _save_resolved(repo, state, record):
    """Keep the resolved stack local: resolved true, the unit tips, and the branch back."""
    tips = {}
    for unit_id in state["units"]:
        entry = find_entry(record, unit_id)
        if entry is None:
            raise FlowError("not_started", f"unit {unit_id} is not recorded")
        tips[entry["branch"]] = flow_git.rev(repo, f"refs/heads/{entry['branch']}")
    state.update(resolved=True, paused=False, resolved_tips=tips)
    _save_state(repo, state)
    run_git(repo, "switch", state["branch_before"])


def _run_gates(repo, state, gates):
    """Run every gate with the top unit checked out; the first failure restores every branch."""
    run_git(repo, "switch", state["top"])
    cwd = _toplevel(repo)
    items = []
    for index, (label, argv) in enumerate(gates):
        try:
            proc = subprocess.run(argv, cwd=cwd, capture_output=True, check=False)
            code, note = proc.returncode, ""
        except OSError:
            code, note = 127, " (not found)"
        if code != 0:
            items.append(f"{label} fail{note}")
            items.extend(f"{later} not run" for later, _argv in gates[index + 1:])
            _abort_and_restore(repo, state)
            raise _GateFailure("gate_failed", f"{label} exited {code}{note}",
                               ["gates: " + "; ".join(items)])
        items.append(f"{label} pass")
    return "gates: " + "; ".join(items)


def _continue(repo, settings, record, args):
    """restack --continue: check, continue the rebase, gate, then publish."""
    state = _load_state(repo)
    if state is None:
        raise FlowError("restack_not_paused", "no restack is paused")
    if "units" not in state:
        raise FlowError(
            "restack_not_paused",
            "no pass is paused; fold.py restack --abort restores every branch and the record "
            "as they were when the command started")
    affected = {entry["branch"] for entry in record["units"]
                if entry["id"] in state["units"] or entry["id"] == state.get("moved_unit")}
    if not state.get("resolved"):
        affected.update(_range_branches(repo, state["old"], state["top"]))
    flow_git.guard_branches(repo, settings, record, affected)
    notes = _parse_notes(args.note)
    if not state.get("resolved"):
        _check_resolution(repo, state, notes)  # a refusal keeps the rebase paused for a retry
        _continue_rebase(repo, state)
    else:
        try:
            _check_resolved_tips(repo, state)
        except FlowError:
            _abort_and_restore(repo, state)
            raise
    gates = list(getattr(args, "adapter_gates", []))
    gates += [(shlex.join(argv), argv) for argv in settings["gates"]]
    resolved_lines = [f"resolved: {path} ({state['notes'].get(path) or '(how not stated)'})"
                      for path in state["conflicts"]]
    if not settings["gates"]:
        _save_resolved(repo, state, record)
        message = 'no gates configured: set them with fold.py settings set --gate "CMD"'
        raise _GateFailure("no_gates", message,
                           [*resolved_lines, "gates: none configured", message])
    gates_line = _run_gates(repo, state, gates)
    ids = _publish(repo, settings, record, state)
    return [*resolved_lines, gates_line], ids


def _pause_lines(repo):
    state = _load_state(repo) or {}
    lines = [f"conflict: {path}" for path in state.get("conflicts", [])]
    return [*lines, "next: fold.py restack --continue (or fold.py restack --abort)"]


def cmd_restack(args):
    """restack: sync on demand; --continue resolves a paused restack; --abort restores it."""
    repo = args.repo
    try:
        if args.abort:
            state = _load_state(repo)
            if state is None:
                raise FlowError("restack_not_paused", "no restack is paused")
            _abort_and_restore(repo, state)
            print(render("restack", "-", "-", ["restored: every branch at its starting tip"],
                         "aborted"))
            return 0
        settings, record = read_settings(repo), read_record(repo)
        if args.continue_:
            lines, ids = _continue(repo, settings, record, args)
            print(render("restack", "-", "-", [*lines, f"restacked: {', '.join(ids)}"], "done"))
            return 0
        restacked = _sync_restacked(repo, settings, record)
    except _GateFailure as exc:
        print(render("restack", "-", "-", [*exc.lines, f"refused: {exc.reason}: {exc.detail}"],
                     f"refused {exc.reason}"))
        return 1
    except FlowError as exc:
        if exc.reason == "conflict":
            print(render("restack", "-", "-", _pause_lines(repo), "paused"))
            return 1
        lines = [f"refused: {exc.reason}: {exc.detail}"]
        if exc.reason == "bad_resolution":
            lines.append("gates: none run")
        print(render("restack", "-", "-", lines, f"refused {exc.reason}"))
        return 1
    if restacked:
        print(render("restack", "-", "-", [f"restacked: {', '.join(restacked)}"], "done"))
    else:
        print(render("restack", "-", "-", [], "nothing to do"))
    return 0


def cmd_hotfix(args):
    """hotfix --target T --name N: branch hotfix/N at T's remote tip, recorded outside the stack.

    The hotfix is never a stacked unit: it is not the stack's top and is never restacked. A
    target must be in the settings targets (default the remote HEAD branch, else main).
    """
    repo, name, target = args.repo, args.name, args.target
    branch = f"hotfix/{name}"
    try:
        if not _HOTFIX_NAME.fullmatch(name):
            raise FlowError("bad_value", "name must match [A-Za-z0-9._-]{1,64}")
        settings, record = read_settings(repo), read_record(repo)
        if target not in settings["targets"]:
            raise FlowError("unknown_target", f"{target} is not in the targets setting")
        _sync_restacked(repo, settings, record)
        if find_entry(record, name) is not None or flow_git.rev(repo, f"refs/heads/{branch}"):
            raise FlowError("bad_value", f"{branch} already exists")
        if _dirty(repo):
            raise FlowError("dirty_tree", "commit or discard the working tree changes first")
        remote = primary_remote(repo, settings)
        tip = flow_git.remote_tip(repo, remote, target)
        if tip is None:
            raise FlowError("no_trunk", f"no remote {target} ref to branch from")
        run_git(repo, "branch", branch, tip)
        run_git(repo, "switch", branch)
        record["units"].append({
            "id": name, "kind": "hotfix", "target": target, "branch": branch, "parent": target,
            "parent_tip": tip, "pr": None, "state": "open", "mvp": False, "pushed": None,
            "pending": None, "tags": [], "title": f"Hotfix {name}", "goal": "", "checkpoints": 0,
        })
        write_record(repo, record)
    except FlowError as exc:
        print(render("hotfix", name, branch, [f"refused: {exc.reason}: {exc.detail}"],
                     f"refused {exc.reason}"))
        return 1
    print(render("hotfix", name, branch, [f"branched from {target} at {tip[:12]}"], "done"))
    return 0
