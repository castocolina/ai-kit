#!/usr/bin/env python3
"""Section builders for the goal-prompt rails (GPS-02..04; D-26..D-28; SPEC R3).

Each builder returns plain rule lines: no bullets, no headings. `assemble_rails` adds the `- `
bullets and the section headings. A line that starts with three spaces is a sub-line and keeps
its text unprefixed. Every fixed line stays at most LINE_CAP characters (guards are in gp_render).
Variable text (a plan title, the objective, a free-text dependency) is cut by `fit_line` so its
line fits; a list of work items or a command is never cut, because a cut list would hide work from
the run: `wrap_items` breaks it between items onto three-space continuation sub-lines.
stdlib only; gp_e2e and gp_common are the only siblings used.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

import gp_e2e
from gp_common import GuardError, phase_key
from gp_scope import Plan, dependents, execution_order

__all__ = [
    "GSD_FAMILIES",
    "LINE_CAP",
    "Work",
    "assemble_rails",
    "cleanup_lines",
    "decision_lines",
    "done_lines",
    "fit_line",
    "generic_rule_lines",
    "goal_block",
    "loop_block",
    "objective_cut",
    "objective_lines",
    "objective_text",
    "order_lines",
    "owner_rule_lines",
    "phase_end_lines",
    "plain_block",
    "plan_rule_lines",
    "quota_lines",
    "rail_sections",
    "report_lines",
    "resolve_turn_cap",
    "role_lines",
    "safety_lines",
    "stop_lines",
    "strategy_heading",
    "superpowers_order_lines",
    "superpowers_rule_lines",
    "turn_cap",
    "work_items",
    "wrap_items",
]

LINE_CAP = 200
GOAL_SCOPE_CAP = 600  # the scope clause of a /goal condition; the 1,800 budget holds the rest
RULE_BULLET = "- "
SUB_INDENT = "   "
ELLIPSIS = "..."
TURN_FLOOR = 60
TURN_PER_ITEM = 40
GSD_FAMILIES = ("opengsd", "gsd-unproven")
GOAL_EVIDENCE = "exit code and count line"
UNIT_CLAUSE = "Unit tests alone never count as done."
E2E_HEAD = "E2E, each exits 0 and prints a test count above zero (zero is not green): "
INFERRED_SUFFIX = " (inferred: confirm it runs the real app)"
RAIL_ASK = (
    "Ask the owner only for a locked-decision ambiguity, a package or security gate, or a call "
    "only human eyes can make; otherwise verify, decide and report."
)
RAIL_WAIT = (
    "Never end a turn with a waiting message while independent work remains; put a blocking item "
    "in the ledger and continue."
)
RAIL_PING = (
    "In every progress or resume ping give the local time, the running step and when it started."
)
# fold.py belongs to ai-kit-commit-fold; the rail names that condition instead of assuming it.
RAIL_BACK = (
    "With ai-kit-commit-fold, reopen an earlier phase via fold.py start --phase <N>, then fold.py "
    "guard --phase <N>, before planning or executing it; never move a branch or edit the stack "
    "record by hand."
)
OBJECTIVE_TAIL = ", each verified. Then leave the repository clean."
OBJECTIVE_POINTER = " (full text: {path}section Full objective)"
# Only the `/loop` row is typed as a `/loop` command; a schedule or wake tool never becomes an
# interval loop, and an OS timer or no primitive falls to the plain paragraph.
LOOP_COMMAND = "/loop"
SCHEDULE_TOOLS = ("CronCreate one-shot", "CronCreate recurring", "ScheduleWakeup")
PLAIN_FLAG = "flagged: no goal, loop or schedule primitive"


class Work(NamedTuple):
    """What the prompt covers: a family (opengsd | gsd-unproven | superpowers | none), the scope
    text the objective names, and the selected phases (GSD) or plans (superpowers)."""

    family: str
    scope_desc: str
    phases: Sequence[Mapping[str, Any]] = ()
    plans: Sequence[Plan] = ()


CROSS_AI_RULE = (
    "Every PLAN.md being executed carries cross_ai: true in frontmatter, so GSD delegates it to "
    "cross-AI."
)
NATIVE_RULE = (
    "Native execution was chosen when this prompt was written: plans being executed omit "
    "cross_ai: true and run in this session."
)
READINESS_RULES = (
    "First step, before any execution: confirm .planning/config.json enables "
    "workflow.cross_ai_execution and sets workflow.cross_ai_command.",
    "Then confirm the runner script exists, that its argv listing names at least one installed "
    "CLI, and that every default reviewer CLI is installed.",
    "These checks prove installation only, never quota or auth. If any check fails, stop and "
    "report what to fix.",
)
GAP_KINDS = (
    ("No CONTEXT (discuss, then plan)", lambda p: not p["has_context"]),
    ("No SPEC (spec, then discuss, then plan)", lambda p: not p["has_spec"]),
    (
        "Plans already exist (execute them; the plan checker still runs)",
        lambda p: p["plan_count"] > 0,
    ),
)
CREATE_FIRST = (
    "No e2e command was detected. The first task, before any feature plan, checks for an existing "
    "suite that launches the real app and reuses it; if none exists, it creates one that passes."
)
NONE_GATE = (
    "The suite that task reuses or creates is the e2e gate: it exits 0 and prints a test count "
    "above zero (zero is not green)."
)
EVIDENCE = (
    "Print each command with its exact exit code, its count line and the last 20 lines of "
    "output, ANSI codes stripped, and the paths of the screenshots or TUI text snapshots the e2e "
    "run produced."
)
MOCKUP_REVIEW = (
    "Mockup fidelity: capture e2e screenshots or TUI text snapshots, print their paths, and list "
    "them for human review against {mockups}. No automated judge decides it."
)
PROCESS_GROUPS = (
    "Start each long-lived e2e process in its own process group and record its group id in "
    "tmp/. After the run kill those groups and print a process listing (ps) that shows none "
    "remain."
)
# The status line follows the work family: plans and free text have no phase VERIFICATION.
STATUS_BY_FAMILY = {
    "opengsd": "Phase status: VERIFICATION shows passed for every phase in scope",
    "gsd-unproven": "Phase status: VERIFICATION shows passed for every phase in scope",
    "superpowers": "Plan status: every plan's own checks pass and its tasks are done",
    "none": "Task status: the task's own checks pass",
}
STATUS_TAIL = ", or the item is listed as human verification with its reason. " + UNIT_CLAUSE


def turn_cap(items: int) -> int:
    """The turn cap in STOP IF and in a /goal condition: 40 turns per item, never below 60."""
    return max(TURN_FLOOR, TURN_PER_ITEM * items)


def work_items(work: Work) -> int:
    """The items the turn cap counts: phases, else plans, else one free-text task."""
    return len(work.phases) or len(work.plans) or 1


def resolve_turn_cap(answers: Mapping[str, Any], work: Work) -> int | None:
    """The one turn cap that STOP IF and every `/goal` condition use: the answers' `turn_cap` when
    the key is present (None means no cap), else the cap derived from the work set."""
    if "turn_cap" in answers:
        return answers["turn_cap"]
    return turn_cap(work_items(work))


def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def fit_line(
    head: str, variable: str, tail: str = "", prefix: str = RULE_BULLET, cap: int = LINE_CAP
) -> str:
    """`head` + `variable` + `tail` as one line that, with `prefix` in front, fits LINE_CAP. A
    variable that is too long is cut and ends with `...`. A str slices by code point, so a
    multi-byte character is never split. A fixed head or tail too long for the line is left for
    the cap guard in gp_render to refuse."""
    room = cap - len(prefix) - len(head) - len(tail)
    if len(variable) > room:
        variable = variable[: max(room - len(ELLIPSIS), 0)].rstrip() + ELLIPSIS
    return f"{head}{variable}{tail}"


def wrap_items(
    head: str, items: Sequence[str], tail: str = "", sep: str = ", ", section: str = "a rule"
) -> list[str]:
    """`head`, the items joined by `sep`, then `tail`, filled greedily onto rule lines of LINE_CAP.
    The first line is a bullet (a sub-line when `head` starts with SUB_INDENT); later lines are
    SUB_INDENT continuations. A break falls only between items, so none is cut or dropped; an item
    too long for a line of its own raises GuardError naming `section`."""
    room = LINE_CAP if head.startswith(SUB_INDENT) else LINE_CAP - len(RULE_BULLET)
    pieces = [f"{item}{sep}" for item in items[:-1]] + [f"{items[-1]}{tail}"] if items else [tail]
    lines: list[str] = []
    current = head
    for piece in pieces:
        if len((current + piece).rstrip()) <= room:
            current += piece
            continue
        if len((SUB_INDENT + piece).rstrip()) > LINE_CAP:
            raise GuardError(
                f"rule line over {LINE_CAP} characters in {section}: "
                "one list item or command word is longer than a line"
            )
        if current.strip():
            lines.append(current.rstrip())
        current = SUB_INDENT + piece
        room = LINE_CAP
    lines.append(current.rstrip())
    return lines


def _words(text: str, section: str, head: str = "") -> list[str]:
    """`text` split between its words onto rule lines; a free-text value is never cut."""
    return wrap_items(head, _one_line(text).split(" "), "", " ", section)


def _paren(label: str) -> str:
    return f" ({label})" if label else ""


def role_lines() -> list[str]:
    return [
        "You are the orchestrator: the session that received this prompt. Dispatch plan work to "
        "subagents, reusing one or starting a fresh one, as you judge best.",
        "Verify every result yourself; never accept a reported pass.",
    ]


def objective_cut(answers: Mapping[str, Any]) -> bool:
    """True when the user's objective is too long for one rule line, so the file keeps its full
    text in a `## Full objective` section."""
    objective = _one_line(answers.get("objective") or "")
    return len(RULE_BULLET) + len(objective) > LINE_CAP


def objective_lines(answers: Mapping[str, Any], scope_desc: str, path: str = "") -> list[str]:
    """OBJECTIVE rule lines. `scope_desc` is `phases 16, 16.1, 17` or `3 plans: <titles>`; each
    line is cut to fit LINE_CAP, so a long title or objective never refuses generation. A cut
    objective ends with a pointer to the file's `## Full objective` section (`path` names it)."""
    lines = [fit_line("Finish ", scope_desc, OBJECTIVE_TAIL)]
    objective = _one_line(answers.get("objective") or "")
    if objective_cut(answers):
        tail = OBJECTIVE_POINTER.format(path=f"{path} " if path else "")
        lines.append(fit_line("", objective, tail))
    elif objective:
        lines.append(objective)
    return lines


def objective_text(answers: Mapping[str, Any], scope_desc: str) -> str:
    """The objective on one line for a `/goal` condition (its own cap, GOAL_CAP). The scope clause
    is cut at GOAL_SCOPE_CAP, so many plan titles cannot exhaust the condition budget;
    the user's own objective text stays uncut."""
    objective = _one_line(answers.get("objective") or "")
    scope = fit_line("Finish ", scope_desc, OBJECTIVE_TAIL, prefix="", cap=GOAL_SCOPE_CAP)
    return " ".join(part for part in (scope, objective) if part)


def plan_rule_lines(candidate_skills: Sequence[str], native: bool) -> list[str]:
    """Rules that bind each plan. Native swaps the first rule and drops the readiness step."""
    lines = [NATIVE_RULE] if native else [CROSS_AI_RULE, *READINESS_RULES]
    lines += [
        "Reviewers come from .planning/config.json. Probe each one once before the first review. "
        "Record any failure; never substitute a model.",
        "Read AGENTS.md first, then each phase SPEC and CONTEXT. Their decisions are locked; never "
        "re-discuss them.",
        *wrap_items(
            "Read a skill only when the task needs it. Candidate skills: ",
            list(candidate_skills) or ["none"],
            ".",
            section="RULES FOR EVERY PLAN",
        ),
    ]
    return lines


def superpowers_rule_lines(candidate_skills: Sequence[str]) -> list[str]:
    """Superpowers plans: one subagent per plan in dependency order, verified by the orchestrator"""
    return [
        "Dispatch each plan's work to a subagent, one plan at a time. Reuse a subagent or start a "
        "fresh one as you judge best; no two plans share the working tree at once.",
        "You own AGENTS.md compliance and the deterministic rails; read AGENTS.md first. The "
        "subagent implements, you verify.",
        "After each plan, run its done checks yourself and print their output before starting "
        "the next plan.",
        "A failed plan stops only the plans that depend on it; every independent plan still runs.",
        *wrap_items(
            "Read a skill only when the task needs it. Candidate skills: ",
            list(candidate_skills) or ["none"],
            ".",
            section="RULES FOR EVERY PLAN",
        ),
    ]


def generic_rule_lines(candidate_skills: Sequence[str]) -> list[str]:
    """Free-text work with no plan files: the same verification and skill rules, no plan loop."""
    return [
        "Work the task in order and verify each step yourself; never accept a reported pass.",
        "You own AGENTS.md compliance; read AGENTS.md first.",
        *wrap_items(
            "Read a skill only when the task needs it. Candidate skills: ",
            list(candidate_skills) or ["none"],
            ".",
            section="RULES FOR EVERY PLAN",
        ),
    ]


def superpowers_order_lines(plans: Sequence[Plan], order: Sequence[str]) -> list[str]:
    """Order and stop scope. A single plan with no free text has no lines at all."""
    by_file = {plan.file: plan for plan in plans}
    lines: list[str] = []
    if len(plans) > 1:
        lines += wrap_items("Plans in order: ", list(order), ".", section="ORDER")
        for name in order:
            children = dependents(plans, name)
            if children:
                lines += wrap_items(
                    f"If {name} fails, skip its dependents: ",
                    list(children),
                    ".",
                    section="ORDER",
                )
    for name in order:
        for text in by_file[name].free_text:
            note = _one_line(text).rstrip(".")
            lines.append(fit_line("Dependency to confirm before starting: ", note, "."))
    return lines


def goal_block(
    path: str, objective: str, cap: int | None, evidence: str = GOAL_EVIDENCE
) -> list[str]:
    """One `/goal` line: the objective, the rails section and DONE WHEN, evidence, a turn cap
    (no cap when `cap` is None)."""
    # No cap: keep going until it holds; never "stop" while it does not hold yet.
    tail = (
        "Keep working until it holds; stop and report early only when a STOP IF applies."
        if cap is None
        else f"If it does not hold, stop and report after {cap} turns."
    )
    condition = _one_line(
        f"{objective} Done when every DONE WHEN item in {path} section Rails holds, with the "
        f"{evidence} of every command printed. {UNIT_CLAUSE} {tail}"
    )
    return [f"/goal {condition}"]


def _continue(path: str) -> str:
    return f"Continue the work described in {path} section Rails"


def plain_block(path: str, timer: str | None = None) -> list[str]:
    """A paragraph for the QUOTA A wake: manual resume, with the OS-timer row (`timer`) named as
    an optional wake only once it is armed (detect cannot prove that for the target session);
    without a row it says no wake primitive was seen."""
    head = f"{_continue(path)}; stop and report once DONE WHEN holds."
    if timer:
        return [f"{head} Resume this session by hand unless the OS-timer wake of QUOTA A "
                f"({timer}) is armed; only then does that wake re-enter this session."]
    return [f"{head} No wake primitive was seen on this host: resume this session by hand."]


def loop_block(path: str, primitive: str | None, interval: str = "30m") -> list[str]:
    """A `/loop` line only for the `/loop` row; a schedule or wake tool names itself, an OS timer
    or none gets the plain paragraph. The block is labelled by the same row it types."""
    if primitive == LOOP_COMMAND:
        # A fixed-interval /loop keeps firing until it is cancelled; stopping work is not enough.
        return [
            f"/loop {interval} {_continue(path)}; once DONE WHEN holds or a STOP IF ends the run, "
            "cancel this loop, then stop and report."
        ]
    if primitive in SCHEDULE_TOOLS:
        return [
            f"{_continue(path)}; stop and report once DONE WHEN holds. The {primitive} wake of "
            "QUOTA A re-enters this session."
        ]
    return plain_block(path, primitive)


def strategy_heading(strategy: Mapping[str, Any], index: int) -> str:
    """`## Strategy N (recommended): id`, with the plain flag and any unverified label."""
    recommended = " (recommended)" if strategy.get("recommended") else ""
    flag = f" ({PLAIN_FLAG})" if strategy["id"] == "plain" else ""
    label = ""
    if strategy.get("label") == "unverified":
        label = f" [unverified: {strategy.get('primitive') or strategy['id']}]"
    return f"## Strategy {index}{recommended}: {strategy['id']}{flag}{label}"


def order_lines(phases: Sequence[Mapping[str, Any]], native: bool = False) -> list[str]:
    """Numeric order, then one line per gap kind that has at least one phase. Native execution
    keeps its plans without cross_ai: true, so it never lists the cross_ai gap."""
    ordered = sorted(phases, key=lambda p: phase_key(p["number"]))
    complete, review, unfinished = [], [], []
    for phase in ordered:
        if phase.get("disk_status") == "complete":
            complete.append(phase)
        elif phase.get("has_verification"):
            review.append(phase)
        else:
            unfinished.append(phase)
    lines = wrap_items(
        "Phases in numeric order: ", [p["number"] for p in ordered], ".", section="ORDER"
    )
    if complete:
        lines += wrap_items("Complete (verify only): ", [p["number"] for p in complete],
                            ".", section="ORDER")
    if review:
        lines += wrap_items(
            "Live GSD verdict (pass/stale: verify only; gaps: in-scope fixes; "
            "unclear: human verification with reason): ",
            [p["number"] for p in review], ".", section="ORDER",
        )
    for label, applies in GAP_KINDS:
        listed = [p["number"] for p in unfinished if applies(p)]
        if listed:
            lines += wrap_items(f"{label}: ", listed, ".", section="ORDER")
    if not native:
        missing = [
            p["number"]
            for p in unfinished
            if p["plan_count"] > 0 and p["cross_ai_plans"] < p["plan_count"]
        ]
        if missing:
            lines += wrap_items(
                "Existing plans missing cross_ai: true (add it, then execute): ",
                missing,
                ".",
                section="ORDER",
            )
    return lines


def owner_rule_lines(answers: Mapping[str, Any]) -> list[str]:
    """The model-split and review-lens rules; each appears only when its answers field is set."""
    lines: list[str] = []
    models = answers.get("models")
    if models:
        planner, executor = models["planner"], models["executor"]
        lines += _words(
            f"Models: the planner runs on {planner['model']} at {planner['effort']} effort, "
            f"the executor on {executor['model']} at {executor['effort']} effort.",
            "RULES FOR EVERY PLAN",
        )
    lens = answers.get("review_lens")
    if lens:
        text = f"the {lens['name']} lens"
        if lens.get("questions"):
            text += f": {lens['questions']}"
        end = "" if text[-1] in ".?!" else "."
        lines += _words(
            f"Give the planner and each reviewer {text}{end} "
            f"Run {lens['skill']} beside the code review.",
            "RULES FOR EVERY PLAN",
        )
    return lines


def phase_end_lines(steps: Sequence[str], family: str) -> list[str]:
    """The per-phase end sequence: a lead line for the family, then each step numbered from 1."""
    if not steps:
        return []
    if family in GSD_FAMILIES:
        lead = "For executed phases only. Each phase ends with, in order:"
    elif family == "superpowers":
        lead = "Each plan ends with, in order:"
    else:
        lead = "The work ends with, in order:"
    lines = [lead]
    for number, step in enumerate(steps, start=1):
        lines += _words(step, "ORDER", head=f"{SUB_INDENT}{number}. ")
    return lines


def quota_lines(wake: Mapping[str, Any], runner: Mapping[str, Any]) -> list[str]:
    """Two separate directives: A is this session's own wake, B is the cross-AI children."""
    primitive = wake.get("primitive")
    if primitive:
        wake_line = f"   Wake primitive on this host: {primitive}{_paren(wake.get('label', ''))}."
    else:
        wake_line = "   Wake primitive on this host: none found."
    lines = [
        "A. This session (its own quota): On a quota stop, ai-kit-session-wake may self-resume by "
        "exact session id only with a verified current personal subscription, matching window and "
        "known reset.",
        "   Enterprise, API or unverified evidence needs a report and no wake. No preflight or "
        "periodic quota wakes. Run done for your wake. Generic recovery is separate. Network "
        "recovery is owner opt-in.",
        wake_line,
        "B. Cross-AI children (a child CLI hits its limit): follow the ai-kit-cross-ai skill. The "
        "runner cross-ai.mjs owns the retry ladder and never switches CLI, provider or model.",
        "   Read its last AIKIT-XAI status line before acting.",
        "   A quota stop whose AIKIT-XAI line has a whole-number retry_after_s: wait that exact "
        "time once (one one-shot job, never a fixed-interval re-check), "
        "then re-invoke the same lane.",
        "   Check the working tree and resume only the unfinished work. After stopped=hard-waits "
        "or stopped=cap schedule nothing more.",
        "   A quota stop without retry_after_s is an owner stop: report the evidence and stop. "
        "Whether this host can run a one-shot job is unverified.",
    ]
    tokens = _one_line(runner.get("command") or "").split()
    # OpenGSD refuses flag-like tokens after line 1; name the config key instead.
    cut = next((i for i, token in enumerate(tokens) if "--" in token), len(tokens))
    if tokens:
        if cut < len(tokens):
            lines.append(
                f"   Runner: Use the complete command in workflow.cross_ai_command"
                f"{_paren(runner.get('label', ''))}."
            )
        else:
            lines += wrap_items(
                "   Runner: ", tokens, f"{_paren(runner.get('label', ''))}.",
                sep=" ", section="QUOTA",
            )
    return lines


def decision_lines() -> list[str]:
    return [
        "Verifiable questions: check and fix them directly; do not ask.",
        "Gray areas: ask the decisions-advisor skill; it may use the classifier when useful "
        "and authorized, else reasons independently. You decide; respect locks and approvals. "
        "Prefer best design to easiest.",
        RAIL_ASK,
        RAIL_WAIT,
        "Never remove existing features.",
    ]


def safety_lines(push: bool = False) -> list[str]:
    secrets = (
        "Never print secrets. Never stage everything blindly. Push only after the fold."
        if push
        else "Never print secrets. Never push. Never stage everything blindly."
    )
    return [
        "Never touch the real ~/.claude, ~/.cursor, ~/.config/opencode, ~/.codex, ~/.pi or ~/.gsd; "
        "use a scratch HOME.",
        secrets,
        "Pre-commit hooks and every test tier always run on every commit; fix a real failure at "
        "its root, no step may skip one.",
    ]


# The working branch survives when it waits for a merge (reserved main): only other worktrees go.
ARCHIVE_ALL = (
    "Archive the unmerged work of each other worktree this run created as a tag, then remove it "
    "and its branch; keep the working branch while it waits for a merge, else remove this "
    "worktree last."
)


def cleanup_lines(push: bool = False, leave_main: bool = False) -> list[str]:
    # Each rule is its own line under LINE_CAP. No flag-like token: the OpenGSD block refuses one
    # after line 1 (the workflow greps it), so the porcelain and force rules use words.
    if leave_main:
        # The owner asked for this run to leave main alone: no merge line, the branch is kept.
        merge = (
            "Fold the commits and push the working branch; leave main alone (no merge into it, no "
            "push of it)."
            if push
            else "Leave main alone: no merge into it and no push of anything."
        )
        defer = "Report the working branch to merge; keep it and its worktree."
        archive = ("Archive the unmerged work of each other worktree this run created as a tag, "
                   "then remove that worktree and its branch.")
        tail = [merge, defer, archive]
    else:
        merge = (
            "Fold the commits, push the working branch, then merge it into the main checkout and "
            "push that."
            if push
            else "Merge the working branch into the main checkout; never push."
        )
        # A project whose rules keep main for its own merge flow (stacked PRs, a merge chain) wins.
        defer = (
            "Where the project's rules reserve main for their own merge flow, leave main alone (no "
            "merge into it, no push of it) and report the branch to merge."
        )
        tail = [merge, defer, ARCHIVE_ALL]
    return [
        "Leave no stray files: commit, ignore or remove each.",
        "Act only on worktrees, branches and tags this run created and recorded in a run ledger "
        "under tmp/; anything older or not owned by this run is reported, never removed.",
        "Mark each backlog entry finished in this run done in the backlog's Done list, with the "
        "date and what delivered it; delete no entry or directory; list the rest.",
        "Before any merge or removal, the porcelain form of git status must be empty in that "
        "worktree and in the main checkout.",
        "Never force a merge, removal or branch delete. On a conflict or a dirty tree, stop and "
        "report.",
        *tail,
    ]


def stop_lines(cap: int | None, opengsd: bool) -> list[str]:
    lines = [
        "The same failure repeats 3 times with no progress, or a decision blocks other work and "
        "nothing resolves it.",
    ]
    if cap is not None:
        lines.append(f"Stop after {cap} turns and report.")
    lines.append("A step needs a real config write, a login or sudo.")
    if opengsd:
        lines.append("Every cross-AI candidate for a role is unusable.")
    # The turn cap ends the whole run; only the item-local stops park and continue.
    lines.append(
        "In every case but the turn cap, which ends the whole run: park the item, continue "
        "independent work, then report."
        if cap is not None
        else "In each case park the item, continue independent work, then report."
    )
    return lines


def report_lines(jev: Mapping[str, Any], push: bool = False, language: str = "") -> list[str]:
    lines = ["Per item: status, verification, the evidence printed, the cross-AI CLI used."]
    if language:
        lines += _words(
            f"Write the report in {language}; files stay in the project's language.", "REPORT"
        )
    lines.append(
        "The ledger of your decisions, the commits made, the pushes."
        if push
        else "The ledger of your decisions, the commits made, nothing pushed."
    )
    lines.append(
        "Advisory (not a gate): ask the decisions-advisor skill one choice item (follow its "
        "SKILL.md), objectives all, mostly, partly or not met, from text summaries only."
    )
    lines.append(
        "Report the advisory answer; without the advisor judge it yourself. "
        "A missing classifier does not prevent advisor reasoning."
    )
    lines.append(RAIL_PING)
    return lines


def _marker_labels(commands: Sequence[Mapping[str, str]]) -> str:
    labels: list[str] = []
    for entry in commands:
        for row in gp_e2e.markers_for_text(entry["command"]):
            if row["marker"] is None:
                continue
            label = f"'{row['marker']}' for {row['runner']}"
            if not row["verified"]:
                label += " (unverified)"
            if label not in labels:
                labels.append(label)
    return "; ".join(labels)


def _code_chunks(command: str, end: str) -> list[str]:
    """The command as code spans, whole when it fits a continuation sub-line, else split between
    words into the fewest spans that each fit; `end` follows the last span."""
    room = LINE_CAP - len(SUB_INDENT)
    chunks: list[str] = []
    current = ""
    for word in command.split(" "):
        if len(f"`{word}`") + len(end) > room:
            raise GuardError(
                f"rule line over {LINE_CAP} characters in DONE WHEN: one list item or command word "
                "is longer than a line"
            )
        candidate = f"{current} {word}" if current else word
        if current and len(f"`{candidate}`") + len(end) > room:
            chunks.append(f"`{current}`")
            current = word
        else:
            current = candidate
    chunks.append(f"`{current}`")
    chunks[-1] += end
    return chunks


def _e2e_lines(commands: Sequence[Mapping[str, str]]) -> list[str]:
    lines: list[str] = []
    if commands:
        items: list[str] = []
        last = len(commands) - 1
        for index, entry in enumerate(commands):
            end = INFERRED_SUFFIX if entry["confidence"] == "inferred" else ""
            end += ";" if index < last else ""
            items += _code_chunks(_one_line(entry["command"]), end)
        lines = wrap_items(E2E_HEAD, items, ".", sep=" ", section="DONE WHEN")
    markers = _marker_labels(commands)
    lines.append(
        f"Zero-count markers: {markers}."
        if markers
        else "Zero-count markers: read the count line yourself."
    )
    return lines


def done_lines(
    e2e: Mapping[str, Any], mockups: Sequence[Any], family: str = "opengsd",
    conditional_authority: bool = False,
) -> list[str]:
    """DONE WHEN: the create-first task when no e2e suite exists, the detected e2e commands
    otherwise, a human-review line when mockups are given, and a status line for the family."""
    gates = list(e2e.get("gates") or [])
    fallback = ["the project's lint and unit commands (none detected: find them)"]
    none = bool(e2e.get("none"))
    lines = [CREATE_FIRST, NONE_GATE] if none else []
    if none and conditional_authority:
        lines = [
            "No e2e command was detected. Reuse an available real-app suite; create one only "
            "for authorized in-scope gap fixes. The suite must exit 0 with a nonzero test count.",
            "If no suite is available and creation is not authorized, report missing evidence "
            "for human verification without writes; make no pass claim.",
        ]
    lines += [EVIDENCE, *wrap_items("Gates first: ", gates or fallback, ".", section="DONE WHEN")]
    if not none:
        lines += _e2e_lines(e2e["commands"])
    if mockups:
        head, _, tail = MOCKUP_REVIEW.partition("{mockups}")
        mockup_names = [_one_line(mockup) for mockup in mockups]
        lines += wrap_items(head, mockup_names, tail, section="DONE WHEN")
    status = STATUS_BY_FAMILY.get(family, STATUS_BY_FAMILY["none"])
    lines += [PROCESS_GROUPS, status + STATUS_TAIL]
    return lines


def assemble_rails(sections: Sequence[tuple[str, Sequence[str]]]) -> str:
    """Headings on their own lines, rules as `- ` bullets, one blank line between sections."""
    parts = []
    for heading, lines in sections:
        body = [heading]
        body += [line if line.startswith("   ") else f"- {line}" for line in lines]
        parts.append("\n".join(body))
    return "\n\n".join(parts)


def _rules_and_order(
    detect: Mapping[str, Any], answers: Mapping[str, Any], work: Work
) -> tuple[list[str], list[str]]:
    """The rule lines and the ORDER lines (empty when the work has no order) for one family."""
    skills = detect["candidate_skills"]
    if work.family in GSD_FAMILIES:
        native = bool(answers.get("native_execution"))
        return [*plan_rule_lines(skills, native), RAIL_BACK], order_lines(work.phases, native)
    if work.family == "superpowers":
        return superpowers_rule_lines(skills), superpowers_order_lines(
            work.plans, execution_order(work.plans)
        )
    return generic_rule_lines(skills), []


def rail_sections(
    detect: Mapping[str, Any],
    answers: Mapping[str, Any],
    work: Work,
    path: str = "",
    learned: Sequence[str] = (),
) -> list[tuple[str, list[str]]]:
    """The labeled sections of D-28 for one work family; ORDER is present only when it has lines.

    `learned` is appended after every fixed rule. Callers drop what does not fit before
    passing it, so a fixed rail is never trimmed here.
    """
    rules, order = _rules_and_order(detect, answers, work)
    rules = [*rules, *owner_rule_lines(answers), *learned]
    order = [*order, *phase_end_lines(answers.get("phase_end") or [], work.family)]
    sections: list[tuple[str, list[str]]] = [
        ("OBJECTIVE", objective_lines(answers, work.scope_desc, path)),
        ("ROLE", role_lines()),
        ("RULES FOR EVERY PLAN", rules),
    ]
    if order:
        sections.append(("ORDER", order))
    push = answers.get("push_after_fold") is True
    return [
        *sections,
        ("QUOTA", quota_lines(detect["wake"], detect["runner"])),
        ("DECISIONS", decision_lines()),
        ("SAFETY", safety_lines(push)),
        (
            "DONE WHEN",
            done_lines(
                detect["e2e"], answers.get("mockups") or [], work.family,
                bool(work.phases) and all(
                    p.get("disk_status") == "complete" or p.get("has_verification")
                    for p in work.phases
                ),
            ),
        ),
        ("CLEANUP", cleanup_lines(push, answers.get("leave_main") is True)),
        (
            "STOP IF",
            stop_lines(resolve_turn_cap(answers, work), work.family in GSD_FAMILIES),
        ),
        (
            "REPORT",
            report_lines(detect["jev"], push, answers.get("report_language") or ""),
        ),
    ]
