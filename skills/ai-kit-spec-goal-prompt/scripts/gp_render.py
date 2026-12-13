#!/usr/bin/env python3
"""Prompt renderer for the goal-prompt skill (GPS-01..04; SPEC R2, R3; D-12..D-15, D-25..D-28).

The template lives in ../assets/prompt-template.md, split into named sections by `=== NAME ===`
lines. `PromptTemplate` uses the rare delimiter `§§` so `$?`, `${PIPESTATUS[0]}` and JSON braces
stay literal, and `fill` substitutes strictly: a missing key is a GuardError, never a blank.
`render` writes two segments: a pointer block first, then the saved rails under `## Full goal`.
When several strategies can run, the pointer is the recommended one and the other runnable
blocks stay as alternatives. `build_blocks` still builds one block per ranked strategy for
direct callers.
stdlib only.
"""

from __future__ import annotations

import functools
import os
import re
import string
import subprocess
import tempfile
import textwrap
from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from gp_common import (
    GuardError,
    is_machine_path,
    phase_key,
    plan_name,
    scan_text,
    slugify,
    unique_path,
)
from gp_learned import SOURCE_RANK, LearnedFit, apply_learned, load_records
from gp_matrix import autonomous_verified, fallback_plain, goal_supported
from gp_scope import Plan
from gp_sections import (
    GSD_FAMILIES,
    LINE_CAP,
    OBJECTIVE_TAIL,
    RAIL_BACK,
    TURN_FLOOR,
    Work,
    assemble_rails,
    fit_line,
    goal_block,
    loop_block,
    objective_cut,
    plain_block,
    rail_sections,
    strategy_heading,
)

__all__ = [
    "FULL_GOAL_HEADING",
    "FULL_OBJECTIVE_HEADING",
    "GOAL_POINTER_THRESHOLD",
    "GOAL_STYLES",
    "Block",
    "BlockView",
    "PromptTemplate",
    "RenderContext",
    "build_blocks",
    "check_condition",
    "check_fields",
    "check_text",
    "choose_path",
    "fill",
    "fit_learned",
    "load_template",
    "render",
    "write_atomic",
]

_TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "assets", "prompt-template.md"
)
_SECTION_RE = re.compile(r"^=== (\w+) ===$", re.MULTILINE)
HEADINGS = (
    "OBJECTIVE",
    "ROLE",
    "RULES FOR EVERY PLAN",
    "ORDER",
    "QUOTA",
    "DECISIONS",
    "SAFETY",
    "DONE WHEN",
    "CLEANUP",
    "STOP IF",
    "REPORT",
)
DELIMITER = "§§"
FENCE = "````"
OPEN_MARKER = "▼▼▼ COPY FROM HERE ▼▼▼"
CLOSE_MARKER = "▲▲▲ COPY TO HERE ▲▲▲"
SHARED_HEADING = "## Rails"
AUTONOMOUS_PREFIX = "/gsd-autonomous"
GOAL_CAP = 4000
GOAL_BUDGET = 1800
GOAL_POINTER_THRESHOLD = 1000  # an inline condition longer than this moves to `## Full goal`
GOAL_STYLES = ("auto", "inline", "pointer")
FULL_GOAL_HEADING = "## Full goal"
FULL_OBJECTIVE_HEADING = "## Full objective"
FULL_SECTION_RE = re.compile(r"\n(## Full (?:objective|goal))\n")
OBJECTIVE_POINTER_MARK = "section Full objective)"
FULL_GOAL_WIDTH = 100
INLINE_CAP = 7000
RULE_CAP = 60
WRAPPER_SENTENCES = 3
WRAPPER_SHARE = 0.15
UNIT_SENTENCE = "Unit tests alone never count as done."
GOAL_PREFIX = "/goal "
POINTER_PREFIX = "/goal read document `"
POINTER_LINE = (
    "/goal read document `{path}` at section `Full goal` and finish only when that section's "
    "DONE WHEN conditions hold"
)
POINTER_WARNING = (
    "goal form pointer: the /goal line points at section Full goal of the file; that the host "
    "follows /goal read document ... at section ... is unverified"
)
DELEGATION_REL = "docs/run-book/playbooks/delegation-brief.md"
DELEGATION_RULE = f"Delegation brief: `{DELEGATION_REL}`."
DELEGATION_HEADER = (
    "```text\n"
    "Never kill a process you did not start or a PID from untrusted records.\n"
    "No live CLI probes or real credentials; use job-owned fake binaries.\n"
    "Scratch only in the job temp directory or ./tmp/.\n"
    "Put more than a short command in a script, not an inline chain.\n"
    "Pass these rails to further subagents.\n"
    "For advice use decisions-advisor first; use decisions-classifier if available. "
    "Never ask jev directly. Ask about setup once; if unavailable, decide without blocking.\n"
    "After fixes rerun failing targets; run the full suite once at the end. "
    "Stop and report steps over twice their estimate.\n"
    "Use available codebase-memory, then verify source; do not block on index sync or "
    "add startup checks beyond worktree initialization.\n"
    "Export the real-home refusal guard. Never test real configs; compare their mtimes "
    "at close only with owner permission. Rails are advisory.\n"
    "```"
)
FLAG_RE = re.compile(r"--[A-Za-z]")
JEV_RE = re.compile(r"\bjev", re.IGNORECASE)
SKIP_RE = re.compile(r"skip.*test tier", re.IGNORECASE)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
GSD_KINDS = ("gsd", "opengsd", "gsd-unproven")
GSD_SCOPE_KINDS = ("opengsd", "gsd-unproven", "both")
GIT_TIMEOUT = 20
WRAPPER_OPENGSD = (
    "This project is OpenGSD, so the run uses /gsd-autonomous with convergence. Paste the block "
    "between the markers into a fresh session in this repository."
)
WRAPPER_UNPROVEN = (
    "This project has GSD but no verified OpenGSD identity, so /gsd-autonomous is unverified "
    "here. Paste one block between the markers into a fresh session in this repository."
)
WRAPPER_TARGET = (
    "This project is OpenGSD, but /gsd-autonomous on the target host is unverified. Paste one "
    "block between the markers into a fresh session in this repository."
)
WRAPPER_BY_ID = {
    "goal": "The recommended block is one /goal condition that stops when DONE WHEN holds.",
    "loop": "The recommended block is a loop that keeps the work going until DONE WHEN holds.",
}
# The plain wrapper follows the block's own wake line (`plain_block`): a timer row or manual resume.
WRAPPER_PLAIN_TIMER = (
    "The recommended block is a plain paragraph, resumed by hand unless the OS-timer wake of "
    "QUOTA A ({primitive}{label}) is armed."
)
WRAPPER_PLAIN_MANUAL = (
    "The recommended block is a plain paragraph; no wake primitive was seen, so resume the "
    "session by hand."
)
PASTE_ONE = "Paste one block between the markers into a fresh session in this repository."


class PromptTemplate(string.Template):
    """`§§KEY` placeholders with upper-case keys; NOFLAG keeps the key pattern case-sensitive."""

    delimiter = "§§"
    idpattern = r"[A-Z][A-Z0-9_]*"
    flags = re.NOFLAG


@functools.lru_cache(maxsize=1)
def load_template() -> dict[str, str]:
    """Section name -> body, with the leading and trailing blank lines removed."""
    with open(_TEMPLATE_PATH, encoding="utf-8") as handle:
        parts = _SECTION_RE.split(handle.read())
    return {name: body.strip("\n") for name, body in zip(parts[1::2], parts[2::2], strict=True)}


def fill(name: str, values: Mapping[str, str]) -> str:
    """Render one template section. A missing key or an unknown section raises GuardError."""
    sections = load_template()
    if name not in sections:
        raise GuardError(f"unknown template section: {name}")
    try:
        return PromptTemplate(sections[name]).substitute(values)
    except KeyError as exc:
        raise GuardError(f"template key missing: {exc.args[0]}") from exc


def check_condition(text: str) -> None:
    """A `/goal` condition may hold at most GOAL_CAP code points (len of a str counts them)."""
    size = len(text)
    if size > GOAL_CAP:
        raise GuardError(f"/goal condition is {size} code points; the cap is {GOAL_CAP}")


def check_fields(answers: Mapping[str, Any], home: str) -> None:
    """Path fields must be repo-relative. Messages name the field, never the value."""
    output_dir = answers.get("output_dir")
    if output_dir and is_machine_path(str(output_dir), home):
        raise GuardError("field output_dir holds a machine path")
    work_set = answers.get("work_set") or {}
    if any(is_machine_path(str(path), home) for path in work_set.get("files") or []):
        raise GuardError("field work_set.files holds a machine path")
    if any(is_machine_path(str(path), home) for path in answers.get("mockups") or []):
        raise GuardError("field mockups holds a machine path")


def _fenced_blocks(lines: list[str]) -> tuple[list[list[str]], bool]:
    """Lines of each four-backtick block, and whether the last block was left open."""
    blocks: list[list[str]] = []
    current: list[str] = []
    inside = False
    for line in lines:
        if line == FENCE:
            if inside:
                blocks.append(current)
                current = []
            inside = not inside
        elif inside:
            current.append(line)
    return blocks, inside


def _sections(body: list[str]) -> dict[str, list[str]]:
    """Lines under each labeled heading of a block (the first line is excluded by the caller)."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in body:
        if line in HEADINGS:
            current = line
            sections[line] = []
        elif current is not None:
            sections[current].append(line)
    return sections


def _goal_problems(condition: str) -> list[str]:
    try:
        check_condition(condition)
    except GuardError as exc:
        return [str(exc)]
    if len(condition) > GOAL_BUDGET:
        return [f"/goal condition over the {GOAL_BUDGET}-character budget"]
    return []


def _rule_lines(body: list[str]) -> list[str]:
    return [line for line in body if line.strip() and line not in HEADINGS]


def _rule_problems(lines: list[str]) -> list[str]:
    rules = _rule_lines(lines)
    problems: list[str] = []
    if len(rules) > RULE_CAP:
        problems.append(f"more than {RULE_CAP} rule lines")
    if any(len(line) > LINE_CAP for line in rules):
        problems.append(f"rule line over {LINE_CAP} characters")
    return problems


def _section_problems(sections: dict[str, list[str]]) -> list[str]:
    problems: list[str] = []
    done = sections.get("DONE WHEN")
    if done is not None and not any(UNIT_SENTENCE in line for line in done):
        problems.append(f"DONE WHEN lacks '{UNIT_SENTENCE}'")
    gated = [*sections.get("DONE WHEN", []), *sections.get("STOP IF", [])]
    if any(JEV_RE.search(line) for line in gated):
        problems.append("jev inside DONE WHEN or STOP IF")
    return problems


def _flag_section(body: list[str]) -> str:
    """The heading above the first flag-like line ("" when none), so the refusal names a field."""
    heading = "the lines before the first heading"
    # the go-back rail names fold.py --phase on purpose; owner text keeps the refusal
    for line in body:
        if line in HEADINGS:
            heading = line
        elif FLAG_RE.search(line) and line != f"- {RAIL_BACK}":
            return heading
    return ""


def _inline_problems(lines: list[str], opengsd_block: bool) -> list[str]:
    """The inline autonomous block: size, flags-only line 1, the rule caps and, for GSD scopes,
    all eleven sections."""
    body = lines[1:]
    problems: list[str] = []
    if len("\n".join(lines)) > INLINE_CAP:
        problems.append(f"OpenGSD block over {INLINE_CAP} characters")
    flagged = _flag_section(body)
    if flagged:
        problems.append(f"flag-like token after line 1 of the block, in {flagged}")
    problems += _rule_problems(body)
    if opengsd_block:
        sections = _sections(body)
        problems += [f"section missing: {name}" for name in HEADINGS if name not in sections]
    return problems


def _full_goal_lines(text: str) -> list[str] | None:
    """Lines of the `## Full goal` section after the COPY TO HERE marker; None when absent."""
    _, found, after = text.partition(CLOSE_MARKER)
    _, heading, body = after.partition(f"\n{FULL_GOAL_HEADING}\n")
    return body.split("\n") if found and heading else None


def _block_problems(lines: list[str], opengsd_block: bool) -> list[str]:
    problems: list[str] = []
    if lines and lines[0].startswith(AUTONOMOUS_PREFIX):
        problems += _inline_problems(lines, opengsd_block)
    if lines and lines[0].startswith(GOAL_PREFIX) and not lines[0].startswith(POINTER_PREFIX):
        problems += _goal_problems("\n".join([lines[0][len(GOAL_PREFIX) :], *lines[1:]]))
    return problems + _section_problems(_sections(lines[1:]))


def _shared_rails(text: str) -> list[str]:
    """Lines of the shared `## Rails` section after the COPY TO HERE marker; [] when absent."""
    _, found, after = text.partition(CLOSE_MARKER)
    _, heading, rails = after.partition(f"\n{SHARED_HEADING}\n")
    rails = FULL_SECTION_RE.split(rails)[0]
    return rails.split("\n") if found and heading else []


def _rails_problems(text: str) -> list[str]:
    """Validate nested canonical rails or the legacy shared rails, never a goal essay."""
    goal = _full_goal_lines(text)
    lines = []
    if goal is not None:
        body = "\n".join(goal)
        _, heading, rails = body.partition("\n### Rails\n")
        if heading:
            lines = re.split(r"\n#{1,3} ", rails, maxsplit=1)[0].split("\n")
    if not lines:
        lines = _shared_rails(text)
    if not lines:
        return []
    found = _sections(lines)
    return _rule_problems(lines) + _section_problems(found)


def _joined_size(sections: Sequence[tuple[str, Sequence[str]]]) -> int:
    return len(assemble_rails(sections))


def _learned_indexes(sections: Sequence[tuple[str, Sequence[str]]]) -> list[int]:
    rules = next(body for heading, body in sections if heading == "RULES FOR EVERY PLAN")
    return [index for index, line in enumerate(rules) if line.startswith("learned (")]


def _drop_learned(
    sections: list[tuple[str, list[str]]], index: int
) -> list[tuple[str, list[str]]]:
    rules = next(body for heading, body in sections if heading == "RULES FOR EVERY PLAN")
    trimmed = rules[:index] + rules[index + 1 :]
    return [
        (heading, trimmed if heading == "RULES FOR EVERY PLAN" else list(body))
        for heading, body in sections
    ]


def fit_learned(
    sections: list[tuple[str, list[str]]],
    records: Sequence[Mapping[str, str]],
    fit: LearnedFit,
    first_line: str = "",
) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Add learned rails, then drop the lowest-ranked ones until both caps hold.

    Fixed rails are never removed. The rule cap counts whole prompt rule lines; the
    character cap counts the assembled rails. When the fixed rails alone exceed a cap
    the learned set is empty and the existing guard still refuses the file.
    """
    fitted, notes = apply_learned(sections, records, fit)
    over = _joined_size(fitted) + (len(first_line) + 2 if first_line else 0) > INLINE_CAP
    over = over or len(_rule_lines(assemble_rails(fitted).split("\n"))) > RULE_CAP
    while over:
        learned = _learned_indexes(fitted)
        if not learned:
            break
        rules = next(body for heading, body in fitted if heading == "RULES FOR EVERY PLAN")
        drop = min(learned, key=lambda index: _learned_keep_key(rules[index], index))
        fitted = _drop_learned(fitted, drop)
        notes.append("learned rail skipped (record): dropped to stay inside the inline cap")
        over = _joined_size(fitted) + (len(first_line) + 2 if first_line else 0) > INLINE_CAP
        over = over or len(_rule_lines(assemble_rails(fitted).split("\n"))) > RULE_CAP
    return fitted, notes


def _learned_keep_key(line: str, index: int) -> tuple[int, int]:
    """Lowest source rank is dropped first when the inline cap still overflows."""
    source = next((name for name in SOURCE_RANK if f"({name}," in line), "")
    return (SOURCE_RANK.get(source, 99), -index)


def _wrapper_problems(text: str) -> list[str]:
    """The prose before the COPY marker: at most three sentences and 15 percent of the file."""
    head, found, _ = text.partition(OPEN_MARKER)
    if not found:
        return []
    title, _, rest = head.partition("\n")
    wrapper = (rest if title.startswith("# ") else head).strip()
    problems: list[str] = []
    if wrapper and len(SENTENCE_SPLIT_RE.split(wrapper)) > WRAPPER_SENTENCES:
        problems.append("wrapper over three sentences")
    if len(wrapper) > WRAPPER_SHARE * len(text):
        problems.append("wrapper over 15 percent of the file")
    return problems


def _scan_lines(text: str) -> list[str]:
    """The lines the per-line checks read. A wrapped `## Full goal` or `## Full objective` body
    counts as one line, as the text it replaces did, so a wrap cannot split a phrase past a
    check."""
    parts = FULL_SECTION_RE.split(text)
    lines = parts[0].split("\n")
    for heading, body in zip(parts[1::2], parts[2::2], strict=True):
        if heading == FULL_GOAL_HEADING and "\n### Rails\n" in body:
            lines += [heading, *body.split("\n")]
        else:
            lines += [heading, " ".join(body.split())]
    return lines


def check_text(
    text: str,
    *,
    opengsd_block: bool,
    home: str = "",
    secrets: tuple[str, ...] | list[str] = (),
) -> list[str]:
    """Problem kinds in a generated file; [] when it may be written. Never echoes a value.

    `opengsd_block` requires every inline autonomous block to carry all eleven sections.
    """
    lines = text.split("\n")
    problems = scan_text(text, home=home, secrets=secrets)
    if any(line.startswith(POINTER_PREFIX) for line in lines) and _full_goal_lines(text) is None:
        problems.append("/goal pointer without a Full goal section")
    if OBJECTIVE_POINTER_MARK in text and f"\n{FULL_OBJECTIVE_HEADING}\n" not in text:
        problems.append("objective pointer without a Full objective section")
    if "--no-verify" in text:
        problems.append("contains --no-verify")
    if DELIMITER in text:
        problems.append("template delimiter left in the output")
    if text.count(OPEN_MARKER) != 1 or text.count(CLOSE_MARKER) != 1:
        problems.append("copy markers not exactly once each")
    for line in _scan_lines(text.replace(DELEGATION_HEADER, "")):
        if SKIP_RE.search(line):
            problems.append("skipped test tier")
        if JEV_RE.search(line) and "advisory" not in line.lower():
            problems.append("jev mentioned without the word advisory")
        if FENCE in line and line != FENCE:
            problems.append("four-backtick token outside a fence line")
    blocks, unclosed = _fenced_blocks(lines)
    if unclosed:
        problems.append("unclosed four-backtick fence")
    for block in blocks:
        problems += _block_problems(block, opengsd_block)
    problems += _rails_problems(text)
    problems += _wrapper_problems(text)
    return list(dict.fromkeys(problems))


class RenderContext(NamedTuple):
    """Where and how a render writes: repo root, date, home to refuse, secrets, output override.

    `learned_path` is an explicit sanitized artifact. It is not opened when empty.
    `corrections` is the separate consent for source `correction` in that same artifact.
    """

    repo: str
    today: str
    home: str
    secrets: tuple[str, ...]
    out_dir: str | None
    learned_path: str | None = None
    corrections: bool = False
    corrections_path: str | None = None


class BlockView(NamedTuple):
    """What the blocks need: the file's repo-relative path, the objective clause for a `/goal`
    condition, the flags-only `/gsd-autonomous` line ("" when there is none), the rails and the
    turn cap (the floor when a caller does not derive one; None: no cap)."""

    path: str
    objective: str
    first_line: str
    rails: str
    turn_cap: int | None = TURN_FLOOR
    goal_style: str = "auto"


class _FileParts(NamedTuple):
    """Everything `_render_text` assembles, so the renderer stays inside the arg and local caps."""

    work: Work
    strategies: tuple[Mapping[str, Any], ...]
    relpath: str
    sections: tuple[tuple[str, tuple[str, ...]], ...]
    detect: Mapping[str, Any]
    answers: Mapping[str, Any]
    rails: str = ""
    blocks: str = ""
    full: str = ""
    objective: str = ""
    example: str = ""


class Block(NamedTuple):
    """One strategy's block: its heading, the fenced text, the text after `/goal ` ("" when
    none), whether the rails travel inline, and the full condition when the `/goal` line is a
    pointer to the `## Full goal` section ("" otherwise)."""

    heading: str
    text: str
    condition: str
    inline: bool
    full_goal: str = ""


def _unverified_note(strategy: Mapping[str, Any]) -> str:
    """Says in the paste text that a primitive is unverified; "" when the strategy is verified."""
    if strategy.get("label") != "unverified":
        return ""
    return f" Primitive unverified on this host: {strategy.get('primitive') or strategy['id']}."


def _use_pointer(style: str, condition: str) -> bool:
    """`pointer` always, `inline` never, `auto` when the inline condition is over the threshold."""
    return style == "pointer" or (style == "auto" and len(condition) > GOAL_POINTER_THRESHOLD)


def _goal_style(answers: Mapping[str, Any]) -> str:
    style = answers.get("goal_style") or "auto"
    if style not in GOAL_STYLES:
        raise GuardError(f"field goal_style must be one of {', '.join(GOAL_STYLES)}")
    return str(style)


def _one_block(strategy: Mapping[str, Any], heading: str, view: BlockView) -> Block:
    kind = strategy["id"]
    if kind == "autonomous":
        # The first line stays flags-only (D-12), so the label lives in the heading alone.
        text = fill("BLOCK_INLINE", {"FIRST_LINE": view.first_line, "RAILS": view.rails})
        return Block(heading, text, "", True)
    if kind == "goal":
        lines = goal_block(view.path, view.objective, view.turn_cap)
    elif kind == "loop":
        lines = loop_block(view.path, strategy.get("primitive"))
    elif kind == "plain":
        lines = plain_block(view.path, strategy.get("primitive"))
    else:
        raise GuardError(f"unknown strategy: {kind}")
    lines[-1] += _unverified_note(strategy)
    condition = lines[0][len(GOAL_PREFIX) :] if kind == "goal" else ""
    full_goal = ""
    if kind == "goal" and _use_pointer(view.goal_style, condition):
        full_goal = condition
        # POINTER_LINE has no closing period; a label note starts its own sentence after one.
        note = _unverified_note(strategy)
        lines = [POINTER_LINE.format(path=view.path) + ("." + note if note else "")]
        condition = lines[0][len(GOAL_PREFIX) :]
    text = fill("BLOCK_PLAIN", {"BODY": "\n".join(lines)})
    return Block(heading, text, condition, False, full_goal)


def build_blocks(
    strategies: Sequence[Mapping[str, Any]], view: BlockView
) -> list[Block]:
    """One block per strategy, the recommended first; each heading numbers its position."""
    ordered = sorted(strategies, key=lambda strategy: not strategy.get("recommended"))
    return [
        _one_block(strategy, strategy_heading(strategy, index), view)
        for index, strategy in enumerate(ordered, start=1)
    ]


def _ignored(repo: str, relpath: str) -> bool:
    """True when git ignores `relpath`; a missing git or a non-repo counts as not ignored."""
    try:
        result = subprocess.run(
            ["git", "-C", repo, "check-ignore", "-q", relpath],
            capture_output=True,
            check=False,
            timeout=GIT_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def choose_path(repo: str, kind: str, today: str, slug: str, out_dir: str | None) -> str:
    """A new repo-relative POSIX path for the goal file. Never returns an existing path."""
    if out_dir is not None:
        directory = out_dir
    elif kind in GSD_KINDS:
        directory = ".planning/goals"
    elif kind == "superpowers":
        directory = "docs/superpowers/goals"
    elif kind == "none":
        directory = "tmp"
    else:
        raise GuardError(f"unknown goal kind: {kind}")
    # tmp/ is scratch whether it is the free-text default or an explicit output_dir.
    top = os.path.normpath(directory.replace("\\", "/")).replace(os.sep, "/").split("/")[0]
    if top == "tmp" and not _ignored(repo, "tmp/x"):
        raise GuardError("tmp/ is not git-ignored: add it to .gitignore or pass output_dir")
    _require_inside(repo, os.path.join(repo, directory))
    path = unique_path(os.path.join(repo, directory), f"{today}-{slug}.md")
    return os.path.relpath(path, repo).replace(os.sep, "/")


def _require_inside(repo: str, directory: str) -> None:
    """Refuse a directory whose resolved path (symlinks followed) leaves the repository."""
    root = os.path.realpath(repo)
    if os.path.commonpath([root, os.path.realpath(directory)]) != root:
        raise GuardError("output directory resolves outside the repository")


def write_atomic(repo: str, relpath: str, text: str) -> None:
    """Write a temp file beside the target, then hard-link it into place; never overwrites."""
    target = os.path.join(repo, relpath)
    if os.path.exists(target):
        raise GuardError(f"refusing to overwrite {relpath}")
    directory = os.path.dirname(target)
    _require_inside(repo, directory)
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".goal-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        # os.link fails when the target appeared since the check; os.replace would overwrite it.
        os.link(tmp_path, target)
    except FileExistsError as exc:
        raise GuardError(f"refusing to overwrite {relpath}") from exc
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def _readiness_warnings(readiness: Mapping[str, Any]) -> list[str]:
    """Stdout-only warnings from the readiness problems; they never enter the goal file."""
    return [f"cross-AI readiness failed: {problem}" for problem in readiness.get("problems") or []]


def _plan(entry: Mapping[str, Any]) -> Plan:
    return Plan(
        file=str(entry["file"]),
        title=str(entry.get("title") or ""),
        depends_on=tuple(entry.get("depends_on") or ()),
        free_text=tuple(entry.get("free_text") or ()),
        tasks=int(entry.get("tasks") or 0),
    )


def _check_contiguous(roadmap_order: Sequence[str] | None, numbers: Sequence[str]) -> None:
    """/gsd-autonomous takes one --from/--to range, so a gapped set would run unselected phases."""
    if not roadmap_order or len(numbers) < 2:
        return
    start = roadmap_order.index(numbers[0])
    if list(roadmap_order[start : start + len(numbers)]) != list(numbers):
        raise GuardError("the phases are not a contiguous roadmap run; select a range")


def _phase_work(scope: Mapping[str, Any], work_set: Mapping[str, Any]) -> Work:
    if scope["kind"] not in GSD_SCOPE_KINDS:
        raise GuardError("phases work set needs a GSD scope in the detect result")
    try:
        numbers = sorted({str(n) for n in work_set.get("numbers") or []}, key=phase_key)
    except ValueError as exc:
        raise GuardError("a phase number is not a dotted integer") from exc
    selected = [p for p in scope["phases"] if str(p["number"]) in numbers]
    if not numbers or {str(p["number"]) for p in selected} != set(numbers):
        raise GuardError("a phase in the work set is not in the detected scope")
    selected.sort(key=lambda p: phase_key(str(p["number"])))
    _check_contiguous(scope.get("roadmap_order"), numbers)
    family = "opengsd" if scope.get("identity") == "opengsd" else "gsd-unproven"
    return Work(family, "phases " + ", ".join(numbers), selected, ())


def _plan_work(scope: Mapping[str, Any], work_set: Mapping[str, Any]) -> Work:
    if scope["kind"] not in ("superpowers", "both"):
        raise GuardError("plans work set needs superpowers plans in the detect result")
    names = {plan_name(str(path)) for path in work_set.get("files") or []}
    if not names:
        raise GuardError("plans work set names no plan files")
    known = {entry["file"]: entry for entry in scope["plans"]}
    if not all(name in known for name in names):
        raise GuardError("a plan in the work set is not in the detected scope")
    plans = [_plan(known[name]) for name in sorted(names)]
    count = len(plans)
    titles = ", ".join(plan.title or plan.file for plan in plans)
    desc = f"{count} plan{'' if count == 1 else 's'}: {titles}"
    return Work("superpowers", desc, (), tuple(plans))


def _free_work(work_set: Mapping[str, Any]) -> Work:
    text = " ".join(str(work_set.get("text") or "").split())
    if not text:
        raise GuardError("free work set holds no text")
    return Work("none", text)


def _work(detect: Mapping[str, Any], answers: Mapping[str, Any]) -> Work:
    work_set = answers.get("work_set") or {}
    kind = work_set.get("kind")
    if kind == "phases":
        return _phase_work(detect["scope"], work_set)
    if kind == "plans":
        return _plan_work(detect["scope"], work_set)
    if kind == "free":
        return _free_work(work_set)
    raise GuardError("work_set kind must be phases, plans or free")


def _autonomous_line(work: Work) -> str:
    numbers = [str(p["number"]) for p in work.phases]
    if work.family not in GSD_FAMILIES or not numbers:
        return ""
    if all(p.get("disk_status") == "complete" for p in work.phases) or any(
        p.get("has_verification") and p.get("disk_status") != "complete" for p in work.phases
    ):
        return ""
    if len(numbers) == 1:
        flags = f"--only {numbers[0]}"
    else:
        flags = f"--from {numbers[0]} --to {numbers[-1]}"
    return f"/gsd-autonomous {flags} --converge"


def _wrapper(family: str, first: Mapping[str, Any]) -> str:
    """The prose before the markers: at most three sentences, naming the recommended block."""
    first_id = first["id"]
    if first_id == "autonomous":
        if family != "opengsd":
            return WRAPPER_UNPROVEN
        return WRAPPER_TARGET if first.get("label") == "unverified" else WRAPPER_OPENGSD
    if first_id == "plain":
        primitive = first.get("primitive")
        label = ", unverified" if first.get("label") == "unverified" else ""
        head = (WRAPPER_PLAIN_TIMER.format(primitive=primitive, label=label)
                if primitive else WRAPPER_PLAIN_MANUAL)
        return f"{head} {PASTE_ONE}"
    return f"{WRAPPER_BY_ID[first_id]} {PASTE_ONE}"


def _wrapped_section(heading: str, text: str) -> str:
    """`heading` and `text` wrapped at FULL_GOAL_WIDTH, no line cap; "" when `text` is empty."""
    if not text:
        return ""
    body = textwrap.fill(
        text, width=FULL_GOAL_WIDTH, break_long_words=False, break_on_hyphens=False
    )
    return f"\n\n{heading}\n\n{body}"


def _check_strategies(strategies: Sequence[Mapping[str, Any]], family: str) -> None:
    if not strategies:
        raise GuardError("the detect result holds no strategy")
    if family not in GSD_FAMILIES and any(s["id"] == "autonomous" for s in strategies):
        raise GuardError("autonomous needs a GSD phases work set")


def _learned_fit(ctx: RenderContext) -> tuple[list[Any], list[str], LearnedFit]:
    """Consented rows and the fit. The corrections file stays closed unless corrections is set."""
    records, notes, supplied = load_records(
        ctx.learned_path, home=ctx.home, secrets=ctx.secrets, corrections=False
    )
    if ctx.corrections:
        extra, extra_notes, extra_sources = load_records(
            ctx.corrections_path, home=ctx.home, secrets=ctx.secrets, corrections=True
        )
        records, notes, supplied = (
            [*records, *extra], [*notes, *extra_notes], [*supplied, *extra_sources]
        )
    fit = LearnedFit(ctx.repo, ctx.home, tuple(supplied), ctx.corrections, LINE_CAP, RULE_CAP)
    return records, notes, fit


def _learned_sections(
    parts: _FileParts, ctx: RenderContext, first_line: str
) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Fixed rails plus any consented learned lines."""
    records, loader_notes, fit = _learned_fit(ctx)
    fixed = _delegation_rule(
        ctx.repo, rail_sections(parts.detect, parts.answers, parts.work, parts.relpath)
    )
    sections, notes = fit_learned(fixed, records, fit, first_line)
    return sections, [*loader_notes, *notes]


def _host_rows(detect: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """Primitive rows from detect; None when the detect result has no host object at all."""
    host = detect.get("host")
    if isinstance(host, Mapping) and isinstance(host.get("primitives"), list):
        return list(host["primitives"])
    if isinstance(detect.get("primitives"), list):
        return list(detect["primitives"])
    return None


def _goal_runnable(
    strategies: Sequence[Mapping[str, Any]], rows: list[dict[str, Any]] | None
) -> bool:
    """A goal strategy runs only with an available goal primitive.

    An injected detect result with no host object may keep an unlabeled goal strategy as
    support. A CLI host object with no goal row never counts.
    """
    if rows is not None:
        return goal_supported(rows)
    return any(item["id"] == "goal" and item.get("label") != "unverified" for item in strategies)


def _with_goal(
    strategies: Sequence[Mapping[str, Any]], rows: list[dict[str, Any]] | None
) -> list[dict[str, Any]]:
    """The ranked strategies plus a goal entry when the matrix omitted one and one can run."""
    present = [dict(item) for item in strategies]
    if any(item["id"] == "goal" for item in present) or not _goal_runnable(present, rows):
        return present
    present.append({
        "id": "goal",
        "recommended": False,
        "reason": "goal primitive available on the target",
        "label": "",
        "primitive": "/goal",
    })
    return present


def _autonomous_text(work: Work, detect: Mapping[str, Any], rails: str) -> str:
    """The optional autonomous block, only when the current target has a verified command."""
    rows = _host_rows(detect)
    identity = detect.get("scope", {}).get("identity")
    if rows is None or not autonomous_verified(work.family, identity, rows):
        return ""
    first = _autonomous_line(work)
    if not first:
        return ""
    return fill("BLOCK_INLINE", {"FIRST_LINE": first, "RAILS": rails})


def _delegation_rule(
    repo: str, sections: list[tuple[str, list[str]]]
) -> list[tuple[str, list[str]]]:
    """One fixed pointer to the delegation brief, only when that playbook exists in the repo."""
    if not os.path.isfile(os.path.join(repo, DELEGATION_REL)):
        return sections
    rules = next(body for heading, body in sections if heading == "RULES FOR EVERY PLAN")
    if any(DELEGATION_REL in line for line in rules):
        return sections
    # A fixed rule, so it is never the learned row a cap drops.
    extra = DELEGATION_RULE
    if len(extra) > LINE_CAP or any(extra.casefold() in line.casefold() for line in rules):
        return sections
    return [
        (heading, [*body, extra] if heading == "RULES FOR EVERY PLAN" else list(body))
        for heading, body in sections
    ]


def _scope_cut(scope_desc: str) -> bool:
    """True when the first OBJECTIVE rule cannot hold the whole scope."""
    rule = fit_line("Finish ", scope_desc, OBJECTIVE_TAIL)
    return scope_desc not in rule


def _full_goal_preamble(path: str, answers: Mapping[str, Any], scope_desc: str) -> str:
    """Stopping line, uncut scope when the first rule drops it, and the Full objective link."""
    parts = [f"Stop when every DONE WHEN item in {path} section Rails holds."]
    if _scope_cut(scope_desc):
        parts.append(f"Full goal: Finish {scope_desc}{OBJECTIVE_TAIL}")
    if objective_cut(answers):
        parts.append(f"The complete objective is in {path} section Full objective.")
    return "\n\n".join(parts)


def _strategy_block(parts: _FileParts, strategy: Mapping[str, Any], index: int) -> str:
    """One ranked strategy's fenced block; "" when that strategy has nothing to paste."""
    kind = strategy["id"]
    if kind == "goal":
        body = fill("BLOCK_POINTER", {"POINTER": POINTER_LINE.format(path=parts.relpath)})
    elif kind == "autonomous":
        body = _autonomous_text(parts.work, parts.detect, parts.rails)
    elif kind == "loop":
        body = fill("BLOCK_PLAIN", {"BODY": "\n".join(loop_block(
            parts.relpath, strategy.get("primitive")
        ))})
    else:
        body = fill("BLOCK_PLAIN", {"BODY": "\n".join(plain_block(
            parts.relpath, strategy.get("primitive")
        ))})
    return f"{strategy_heading(strategy, index)}\n\n{body}" if body else ""


def _file_text(parts: _FileParts) -> str:
    """The file: the pointer block, then the full objective when cut, then `## Full goal`."""
    body = fill(
        "FILE",
        {
            "TITLE": fit_line("Goal prompt: ", parts.work.scope_desc, prefix="# "),
            "WRAPPER": _wrapper(parts.work.family, parts.strategies[0]),
            "BLOCKS": parts.blocks,
            "SHARED_RAILS": "",
        },
    )
    tail = _wrapped_section(FULL_OBJECTIVE_HEADING, parts.objective)
    return body.rstrip("\n") + parts.example + tail + f"\n\n{parts.full}\n"


def _render_text(parts: _FileParts) -> tuple[str, str, str]:
    """The file, the pointer line and the rails. `goal_style` never changes this shape."""
    _goal_style(parts.answers)  # unknown values still refuse; every known value forces the pointer
    rails = assemble_rails([(heading, list(body)) for heading, body in parts.sections])
    pointer = POINTER_LINE.format(path=parts.relpath)
    blocks = [
        text for index, strategy in enumerate(parts.strategies, 1)
        if (text := _strategy_block(parts._replace(rails=rails), strategy, index))
    ]
    example = ""
    if not _goal_runnable(parts.strategies, _host_rows(parts.detect)):
        fence = fill("BLOCK_POINTER", {"POINTER": pointer})
        example = f"\n\n## Unavailable /goal example (do not paste)\n\n{fence}"
    whole = " ".join(str(parts.answers.get("objective") or "").split())
    filled = parts._replace(
        rails=rails,
        blocks="\n\n".join(blocks),
        full=fill("FULL_GOAL", {
            "PREAMBLE": _full_goal_preamble(
                parts.relpath, parts.answers, parts.work.scope_desc
            ), "RAILS": rails,
        }),
        objective=whole if objective_cut(parts.answers) else "",
        example=example,
    )
    return _file_text(filled), pointer, rails


def _ranked_strategies(
    detect: Mapping[str, Any], answers: Mapping[str, Any], work: Work
) -> list[dict[str, Any]]:
    """Runnable strategies, recommended first: the requested id, else goal, else the first."""
    rows = _host_rows(detect)
    present = _with_goal(
        sorted(detect["strategies"], key=lambda s: not s.get("recommended")), rows
    )
    _check_strategies(present, work.family)
    runnable = _goal_runnable(present, rows)
    verified_auto = rows is not None and autonomous_verified(
        work.family, detect.get("scope", {}).get("identity"), rows
    ) and bool(_autonomous_line(work))
    kept = [s for s in present if (
        (s["id"] != "goal" or runnable)
        and (s["id"] != "autonomous" or verified_auto)
        and (s["id"] != "loop" or (s.get("primitive") and s.get("label") != "unverified"))
    )] or [fallback_plain(rows or [])]
    preferred = next((s for s in kept if s["id"] == answers.get("strategy")), None)
    if preferred is None and runnable:
        preferred = next(s for s in kept if s["id"] == "goal")
    preferred = kept[0] if preferred is None else preferred
    ranked = [{**s, "recommended": s is preferred} for s in kept]
    ranked.sort(key=lambda s: not s["recommended"])
    return ranked


def _checked_path(ctx: RenderContext, work: Work, answers: Mapping[str, Any]) -> str:
    """A plain relative output path. Anything else refuses before a file is written."""
    relpath = choose_path(
        ctx.repo, work.family, ctx.today, slugify(work.scope_desc),
        answers.get("output_dir") or ctx.out_dir,
    )
    plain = relpath and relpath.isprintable() and "`" not in relpath and "\\" not in relpath
    if not plain or is_machine_path(relpath, ctx.home):
        raise GuardError("output path in the pointer is not a plain relative path")
    return relpath


def render(
    detect: Mapping[str, Any], answers: Mapping[str, Any], ctx: RenderContext
) -> dict[str, Any]:
    """Write one goal file: a `/goal` pointer, then the rails under `## Full goal`.

    Guard failures write nothing. `build_blocks` stays available for a direct caller that
    still wants one block per strategy.
    """
    check_fields(answers, ctx.home)
    work = _work(detect, answers)
    strategies = _ranked_strategies(detect, answers, work)
    relpath = _checked_path(ctx, work, answers)
    first_line = _autonomous_line(work) if any(s["id"] == "autonomous" for s in strategies) else ""
    sections, learned_notes = _learned_sections(
        _FileParts(work, tuple(strategies), relpath, (), detect, answers), ctx, first_line
    )
    text, pointer, rails = _render_text(_FileParts(
        work, tuple(strategies), relpath,
        tuple((heading, tuple(body)) for heading, body in sections), detect, answers,
    ))
    if os.path.isfile(os.path.join(ctx.repo, DELEGATION_REL)):
        text += f"\n### Delegation brief header\n\n{DELEGATION_HEADER}\n"
    problems = check_text(
        text,
        opengsd_block=work.family in GSD_FAMILIES,
        home=ctx.home,
        secrets=ctx.secrets,
    )
    if problems:
        raise GuardError("; ".join(problems))
    write_atomic(ctx.repo, relpath, text)
    condition = pointer.split("\n")[-1][len(GOAL_PREFIX) :]
    return {
        "path": relpath,
        # an ignored path (tmp/ scratch) is not offered for commit
        "committable": not _ignored(ctx.repo, relpath),
        "strategies": [
            {
                "id": s["id"],
                "recommended": bool(s.get("recommended")),
                "reason": s.get("reason", ""),
                "label": s.get("label", ""),
            }
            for s in strategies
        ],
        "full_objective": objective_cut(answers),
        "goal_form": "pointer",
        "conditions": [{"strategy": "goal", "chars": len(condition), "full_chars": len(rails)}],
        "sections": [heading for heading, _ in sections],
        "paste_chars": len(pointer),
        "rails_lines": len(_rule_lines(rails.split("\n"))),
        "warnings": [
            *(
                _readiness_warnings(detect["readiness"])
                if work.family in GSD_FAMILIES and not answers.get("native_execution")
                else []
            ),
            POINTER_WARNING,
            *learned_notes,
        ],
    }
