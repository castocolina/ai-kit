#!/usr/bin/env python3
"""Learned-rail adapter for the goal-prompt skill (FLOW-14; schema 1).

Accepts only an explicitly supplied, already sanitized JSON artifact. Never discovers
sessions, transcripts, handoffs, memory or rails files, and never writes AGENTS.md.
A refused entry is dropped; the message names the source, never the text. stdlib only.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from gp_common import GuardError, is_machine_path, scan_text

__all__ = [
    "EVIDENCE_RE",
    "LEARNED_SOURCES",
    "SCHEMA_VERSION",
    "SOURCE_ABSENT",
    "SOURCE_RANK",
    "LearnedFit",
    "apply_learned",
    "learned_lines",
    "load_records",
    "project_rule_text",
]

SCHEMA_VERSION = 1
_SCALAR = (str, int, float, bool, type(None))
_URL_RE = re.compile(r"https?://|www\.", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SKIP_RE = re.compile(r"(?:--no-verify|skip[- ]?hooks?|no-verify)", re.IGNORECASE)
_PUSH_RULE_RE = re.compile(r"^(?:do not |never |always )?push\b", re.IGNORECASE)
LEARNED_SOURCES = ("correction", "lesson", "rails", "handoff", "memory")
# Higher keeps. Same source and session: earlier file order wins (stable sort, negated index).
SOURCE_RANK = {"lesson": 0, "rails": 1, "handoff": 2, "correction": 3, "memory": 4}
SESSION_RANK = {"previous": 0, "current": 1}
SESSIONS = frozenset(SESSION_RANK)
SOURCE_ABSENT = {
    "correction": "source absent: correction (no --corrections consent or no artifact)",
    "lesson": "source absent: lesson (no sanitized lesson artifact)",
    "rails": "source absent: rails (no sanitized rails artifact)",
    "handoff": "source absent: handoff (no sanitized handoff artifact)",
    "memory": "source absent: memory (no sanitized memory artifact)",
}
EVIDENCE_RE = re.compile(r"[A-Za-z0-9_.-]+")
_RULE_RE = re.compile(r"^[\w /:;,.+-]+$")
_GENERATED_RE = re.compile(
    r"<!--\s*ai-kit:start\s*-->(.*?)<!--\s*ai-kit:end\s*-->", re.DOTALL | re.IGNORECASE
)
_MAX_BYTES = 1 << 20


def _note(source: str, reason: str) -> str:
    label = source if source in LEARNED_SOURCES else "record"
    return f"learned rail skipped ({label}): {reason}"


def _raw_text(value: str) -> bool:
    """True when the text is one line of ordinary characters, before any collapsing."""
    return bool(value) and value.isprintable() and "\n" not in value and "\r" not in value


def _reject(entry: Mapping[str, Any], reason: str, notes: list[str]) -> None:
    raw = entry.get("source")
    source = raw if isinstance(raw, str) else "record"
    notes.append(_note(source, reason))


def _unsafe_text(value: str, home: str, secrets: Sequence[str]) -> bool:
    """A URL, address, secret, skip-gate, token shape or machine path. The text is not echoed."""
    if _URL_RE.search(value) or _EMAIL_RE.search(value) or _SKIP_RE.search(value):
        return True
    if is_machine_path(value, home):
        return True
    return bool(scan_text(value, home=home, secrets=secrets))


def _fields(entry: Mapping[str, Any], notes: list[str]) -> tuple[str, str, str] | None:
    source = entry.get("source")
    session = entry.get("session")
    evidence = entry.get("evidence")
    try:
        known_source = source in LEARNED_SOURCES
        known_session = session in SESSIONS
    except TypeError:
        _reject(entry, "session must be current or previous", notes)
        return None
    if not known_source:
        _reject(entry, "unknown source", notes)
    elif not known_session:
        _reject(entry, "session must be current or previous", notes)
    elif (
        not isinstance(evidence, str)
        or not _raw_text(evidence)
        or EVIDENCE_RE.fullmatch(evidence) is None
    ):
        _reject(entry, "evidence is not a sanitized identifier", notes)
    else:
        return str(source), str(session), evidence
    return None


def _rule_ok(entry: Mapping[str, Any], source: str, notes: list[str]) -> str | None:
    rule = entry.get("rule")
    if not isinstance(rule, str) or not _raw_text(rule):
        _reject(entry, "rule is not one sanitized line", notes)
        return None
    if _RULE_RE.fullmatch(rule) is None:
        _reject(entry, "rule is not one sanitized line", notes)
        return None
    privacy = entry.get("privacy")
    if source == "memory" and privacy != "shareable":
        _reject(entry, "memory requires privacy shareable", notes)
        return None
    if source != "memory" and privacy not in (None, "shareable"):
        _reject(entry, "privacy must be shareable", notes)
        return None
    return rule


def _values_ok(
    entry: Mapping[str, Any], home: str, secrets: Sequence[str], notes: list[str]
) -> bool:
    for value in entry.values():
        if not isinstance(value, _SCALAR):
            _reject(entry, "field is not a scalar", notes)
            return False
        if isinstance(value, str) and (not _raw_text(value) or _unsafe_text(value, home, secrets)):
            _reject(entry, "refused by the text guard", notes)
            return False
    return True


def _clean_entry(
    entry: Any, *, home: str, secrets: Sequence[str], notes: list[str]
) -> dict[str, str] | None:
    if not isinstance(entry, dict):
        notes.append(_note("record", "not an object"))
        return None
    fields = _fields(entry, notes)
    if fields is None:
        return None
    source, session, evidence = fields
    rule = _rule_ok(entry, source, notes)
    if rule is None or not _values_ok(entry, home, secrets, notes):
        return None
    if _unsafe_text(f"{evidence} {rule}", home, secrets):
        _reject(entry, "refused by the text guard", notes)
        return None
    kept = {"session": session, "source": source, "evidence": evidence, "rule": rule}
    if source == "memory":
        kept["privacy"] = "shareable"
    return kept


def _openable(path: str) -> None:
    """A regular file within the byte cap. A symlink or a huge file is refused unopened."""
    try:
        info = os.lstat(path)
    except OSError as exc:
        raise GuardError("learned artifact is missing or does not hold JSON") from exc
    if not os.path.isfile(path) or os.path.islink(path) or info.st_size > _MAX_BYTES:
        raise GuardError("learned artifact is missing or does not hold JSON")


def _schema_one(payload: Any) -> bool:
    """Schema 1 exactly. `True` is a bool, so it is not version 1."""
    if not isinstance(payload, dict):
        return False
    version = payload.get("schema_version")
    return version.__class__ is int and version == SCHEMA_VERSION


def load_records(
    path: str | None,
    *,
    home: str,
    secrets: Sequence[str] = (),
    corrections: bool = False,
) -> tuple[list[dict[str, str]], list[str], list[str]]:
    """Validate one explicit artifact. The file is not opened when `path` is None.

    `corrections` is the separate consent for source `correction`. Without it those
    entries are skipped and their text is never echoed. Invalid JSON raises GuardError
    without including the file body.
    """
    notes: list[str] = []
    if not path:
        return [], notes, []
    _openable(path)
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.loads(handle.read(_MAX_BYTES))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise GuardError("learned artifact is missing or does not hold JSON") from exc
    if not _schema_one(payload):
        raise GuardError("learned artifact is not schema 1")
    rails = payload.get("rails")
    if not isinstance(rails, list):
        raise GuardError("learned artifact rails must be a list")
    kept: list[dict[str, str]] = []
    present: list[str] = []
    for entry in rails:
        source = entry.get("source") if isinstance(entry, dict) else None
        if isinstance(source, str) and source in LEARNED_SOURCES and source not in present:
            present.append(source)
        if source == "correction" and not corrections:
            notes.append(_note("correction", "no corrections consent"))
            continue
        clean = _clean_entry(entry, home=home, secrets=secrets, notes=notes)
        if clean is not None:
            kept.append(clean)
    return kept, notes, present


def _inside_repo(repo: str, path: str) -> bool:
    root = os.path.realpath(repo)
    return os.path.commonpath((root, os.path.realpath(path))) == root


def project_rule_text(repo: str) -> str:
    """Read-only AGENTS.md plus its generated block, for the redundancy check. Never writes.

    A symlink whose target leaves the repository is not opened. A missing file stays empty.
    """
    path = os.path.join(repo, "AGENTS.md")
    if os.path.islink(path) and not _inside_repo(repo, path):
        return ""
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read(_MAX_BYTES)
    except (OSError, UnicodeDecodeError):
        return ""
    generated = "\n".join(_GENERATED_RE.findall(text))
    return f"{text}\n{generated}".casefold()


def _conflicts(rule: str, taken: Sequence[tuple[int, str]]) -> bool:
    folded = rule.casefold()
    return any(folded == other.casefold() or folded in other.casefold() for _, other in taken)


def _opposite(rule: str, other: str) -> bool:
    def normalize(text: str) -> tuple[bool, str]:
        text = text.casefold().strip(" -.;")
        match = re.match(r"(?:do not|never|always)\s+", text)
        negative = bool(match and match.group().strip() != "always")
        return negative, text[match.end():] if match else text

    neg, text = normalize(rule)
    other_neg, other_text = normalize(other)
    return neg != other_neg and text == other_text


def learned_lines(
    records: Sequence[Mapping[str, str]],
    project_text: str,
    fixed_lines: Sequence[str],
    line_cap: int,
    rule_cap: int,
) -> tuple[list[str], list[str]]:
    """Ranked learned bullets that still fit. Fixed lines are never trimmed.

    Rank is source, then session (previous before current), then file order. A rule
    already stated by a fixed rail or by the project text is dropped. When the fixed
    rails alone exceed `rule_cap`, nothing learned is added and the caller still fails
    its own cap check.
    """
    notes: list[str] = []
    ranked = sorted(
        enumerate(records),
        key=lambda pair: (
            -SOURCE_RANK[pair[1]["source"]],
            -SESSION_RANK[pair[1]["session"]],
            -pair[0],
        ),
    )
    room = rule_cap - len(fixed_lines)
    if room < 0:
        notes.append("fixed rails exceed the rule cap; no learned rail added")
        return [], notes
    taken = [(SOURCE_RANK["memory"] + 1, line) for line in fixed_lines]
    folded_project = project_text.casefold()
    chosen: list[tuple[int, str]] = []
    for index, record in ranked:
        label = (
            f"learned ({record['source']}, {record['session']}, {record['evidence']}"
            + (", privacy shareable" if record["source"] == "memory" else "")
            + f"): {record['rule']}"
        )
        if len(label) > line_cap:
            notes.append(_note(record["source"], "over the line cap"))
            continue
        # shortcut: push directives need semantic review; expand only with a sound policy parser.
        if _PUSH_RULE_RE.match(record["rule"].strip()):
            notes.append(_note(record["source"], "possible push-policy conflict; review manually"))
            continue
        if any(_opposite(record["rule"], line) for _, line in taken) or any(
            _opposite(record["rule"], line) for line in folded_project.splitlines()
        ):
            notes.append(_note(record["source"], "possible textual conflict; review manually"))
            continue
        if record["rule"].casefold() in folded_project or _conflicts(record["rule"], taken):
            notes.append(_note(record["source"], "already stated"))
            continue
        if len(chosen) >= room:
            notes.append(_note(record["source"], "dropped to stay inside the rule cap"))
            continue
        chosen.append((index, label))
        taken.append((SOURCE_RANK[record["source"]], record["rule"]))
    chosen.sort(key=lambda pair: pair[0])
    return [line for _, line in chosen], notes


class LearnedFit(NamedTuple):
    """Caps and which sources were opened with consent. `home` is accepted and unused."""

    repo: str
    home: str
    supplied: tuple[str, ...] = ()
    corrections: bool = False
    line_cap: int = 200
    rule_cap: int = 60


def apply_learned(
    sections: list[tuple[str, list[str]]],
    records: Sequence[Mapping[str, str]],
    fit: LearnedFit,
) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Insert learned lines after the fixed RULES lines.

    `fit.supplied` names sources present in an opened artifact. Without correction
    consent that source stays absent even if the file named it.
    """
    present = set(fit.supplied)
    if not fit.corrections:
        present.discard("correction")
    notes = [SOURCE_ABSENT[name] for name in LEARNED_SOURCES if name not in present]
    fixed = next(lines for heading, lines in sections if heading == "RULES FOR EVERY PLAN")
    other_fixed = "\n".join(line for heading, body in sections
                            if heading != "RULES FOR EVERY PLAN" for line in body)
    lines, extra = learned_lines(
        records, project_rule_text(fit.repo) + "\n" + other_fixed, fixed,
        fit.line_cap, fit.rule_cap
    )
    if not lines:
        return sections, [*notes, *extra]
    updated: list[tuple[str, list[str]]] = []
    for heading, body in sections:
        if heading == "RULES FOR EVERY PLAN":
            updated.append((heading, [*body, *lines]))
        else:
            updated.append((heading, body))
    return updated, [*notes, *extra]
