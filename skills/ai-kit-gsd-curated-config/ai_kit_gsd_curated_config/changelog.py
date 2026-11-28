"""Reads a gsd-core changelog, keeps the entries between two versions, labels each by impact
(jev when installed and confident, a keyword default otherwise) and decides whether an update
is worth offering. Entry text is data: it is parsed and labelled, never run or followed.
"""

import re
import subprocess
import time
from typing import NamedTuple

from . import gsd_catalog, gsd_docs

# A link right after the version, and text after the version or the date (a yanked marker, for
# example), still open the section.
HEADING_RE = re.compile(
    r"^## \[(?P<ver>[^\]]+)\](?:\([^)\s]*\))?(?: - (?P<date>\d{4}-\d{2}-\d{2}))?(?:\s.*)?$")
# A release heading names a version first; a prose `## ` heading is not a release.
RELEASE_HEADING_RE = re.compile(r"^## (?:\[|v?[0-9])")
SECTION_RE = re.compile(r"^### (\w+)")
# A bounded delimiter run keeps the scan linear on a run of thousands of backticks.
SPAN_RE = re.compile(r"(`{1,8})(.+?)\1")
FENCE_RUN_RE = re.compile(r"`{3,}")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
IMPACTS = ("high", "medium", "low")
DECIDED_JEV = "jev"
DECIDED_DEFAULT = "default"
HIGH_SECTIONS = ("Security", "Removed")
MEDIUM_SECTIONS = ("Fixed", "Added", "Changed")
# Seed data, calibrated on a real release slice of the gsd-core changelog (76 entries);
# the keyword default labels only, the offer rule decides.
HIGH_WORDS = ("security", "vulnerab", "data loss", "breaking")
# A word start only, never right after "non-" or "non " (a non-breaking change is not breaking).
HIGH_WORDS_RE = re.compile(r"(?<!non-)(?<!non )\b(?:" + "|".join(map(re.escape, HIGH_WORDS)) + ")")
WRITTEN_KEYS = ("model_profile", "model_overrides", "agent_skills", "cross_ai_command",
                "cross_ai_execution", "review.default_reviewers", "effort.", "dynamic_routing",
                "workflow.mvp_mode", "granularity", "workflow.ui_phase", "workflow.ui_review",
                "git.base_branch")
RELIED_VERBS = ("config-set", "config-new-project", "resolve-model", "isValidConfigKey",
                "buildAgentSkillsBlock", "git base-branch", "runtime-identity")
IMPACT_QUESTION = ("How much does this release-note entry of a tool matter to a project that "
                   "already uses and configures the tool?")
IMPACT_CRITERIA = {
    "high": "security, data loss, a breaking change, or a change to a setting the project writes",
    "medium": "a fix or feature in a command the project relies on",
    "low": "documentation, internal or cosmetic change",
}
# The shared stability floor, used when the review package is missing.
_STABLE_TOP_FALLBACK = 0.80
# Bound untrusted lines before pattern scans; the longest real entry is about 2400 characters.
ENTRY_CHARS = 4000
SUMMARY_CHARS = 300
TITLE_CHARS = 120
REDACTED = "[redacted]"
# Total wait for all batches; remaining entries keep the keyword default once spent.
JEV_BUDGET_SECONDS = 120


class Entry(NamedTuple):
    version: str
    section: str
    text: str


def _heading_version(line: str) -> str | None:
    """The valid version a `## ` heading names, or None."""
    match = HEADING_RE.match(line)
    ver = match.group("ver") if match else None
    return ver if gsd_docs.valid_version(ver) else None


def parse_entries(text: str) -> list:
    """Entries of every released section; [Unreleased] and invalid versions are skipped."""
    entries = []
    version = None
    section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            version = _heading_version(line)
            section = ""
        elif match := SECTION_RE.match(line):
            section = match.group(1)
        elif line.startswith("- ") and version is not None:
            entries.append(Entry(version, section, line[2:].strip()[:ENTRY_CHARS]))
    return entries


def unread_headings(text: str) -> int:
    """Release headings other than [Unreleased] that give no valid version."""
    return sum(1 for line in text.splitlines()
               if RELEASE_HEADING_RE.match(line) and not line.startswith("## [Unreleased]")
               and _heading_version(line) is None)


def version_key(version: str) -> tuple:
    """Sort prereleases before releases, ignoring builds; version must pass valid_version."""
    core = version.split("+", 1)[0]
    release, _, pre = core.partition("-")
    major, minor, patch = (int(part) for part in release.split("."))
    # Shortcut: prerelease tags compare as plain text (rc.10 sorts before rc.9);
    # compare dot-separated parts numerically if prereleases ever reach an offer.
    return (major, minor, patch, 0, pre) if pre else (major, minor, patch, 1)


def newer_entries(entries: list, installed: str, latest: str) -> list:
    """Keep entries after the installed version, up to and including the latest."""
    low, high = version_key(installed), version_key(latest)
    return [entry for entry in entries if low < version_key(entry.version) <= high]


def keyword_label(entry: Entry) -> str:
    """Apply the conservative keyword default to an entry."""
    spans = " ".join(match.group(2) for match in SPAN_RE.finditer(entry.text))
    lowered = entry.text.lower()
    if (entry.section in HIGH_SECTIONS or HIGH_WORDS_RE.search(lowered)
            or any(key in spans for key in WRITTEN_KEYS)):
        return "high"
    if entry.section in MEDIUM_SECTIONS and any(verb in spans for verb in RELIED_VERBS):
        return "medium"
    return "low"


def _title(entry: Entry) -> str:
    """The bold run that opens the entry, or an empty string; later bold is never a title."""
    match = BOLD_RE.match(entry.text)
    return match.group(1) if match else ""


def _shown_title(entry: Entry) -> str:
    """The row title the CLI prints: redacted when available, printable, capped,
    with no fence-closing backtick run.
    """
    raw = _title(entry) or entry.text
    raw = FENCE_RUN_RE.sub("'", raw)  # a quoted title cannot close the fence it is shown in
    shapes = gsd_catalog.load_ai_kit_spec_module("secret_shapes")
    if shapes is not None:
        raw = shapes.redact(raw, REDACTED)
    return "".join(ch for ch in raw if ch.isprintable())[:TITLE_CHARS]


def summary(entry: Entry) -> str | None:
    """Leading title without code, value tokens or URLs, redacted and capped ASCII.

    None means the redactor is unavailable; an empty string means no safe title remains.
    """
    shapes = gsd_catalog.load_ai_kit_spec_module("secret_shapes")
    if shapes is None:
        return None
    text = SPAN_RE.sub(" ", _title(entry)).replace(chr(96), " ")
    text = " ".join(token for token in text.split() if "=" not in token and "://" not in token)
    text = shapes.redact(text, REDACTED)
    text = "".join(ch if 32 <= ord(ch) <= 126 and ch not in "{}=" else " " for ch in text)
    return " ".join(text.split())[:SUMMARY_CHARS]


def _item(index: int, context: str) -> dict:
    return {"id": f"c{index}", "type": "choice", "instructions": IMPACT_QUESTION,
            "context": context, "criteria": dict(IMPACT_CRITERIA)}


def _budgeted(run, seconds: float, clock=time.monotonic):
    """Clamp each call to one total budget; calls after it expires time out without running."""
    deadline = clock() + seconds

    def call(argv, **kwargs):
        left = deadline - clock()
        if left <= 0:
            raise subprocess.TimeoutExpired(argv, 0)
        kwargs["timeout"] = min(kwargs.get("timeout", left), left)
        return run(argv, **kwargs)

    return call


def jev_label_entries(entries: list, env: dict, run=subprocess.run) -> dict:
    """Index to confident jev label; an absent jev leaves the keyword default."""
    jev = gsd_catalog.load_ai_kit_spec_module("jev_names") if entries else None
    entry_path = jev.find_jev(env) if jev is not None else None
    if jev is None or entry_path is None:
        return {}
    contexts = [summary(e) for e in entries]
    if None in contexts:
        return {}
    items = [_item(i, c) for i, c in enumerate(contexts) if c]
    if not items:
        return {}
    floor = getattr(gsd_catalog.load_ai_kit_spec_module("lane_order"), "STABLE_TOP",
                    _STABLE_TOP_FALLBACK)
    detection = gsd_catalog.load_ai_kit_spec_module("detection")
    if detection is not None:  # bound before the budget wraps it, so a timeout kills jev's group
        run = detection.bounded_run(run)
    answers = jev.ask_items(entry_path, items, env, _budgeted(run, JEV_BUDGET_SECONDS), strict=True)
    labels: dict[int, str] = {}
    for i in range(len(entries)):
        choice, top, reason = answers.get(f"c{i}", (None, None, "no answer"))
        if reason == "" and choice in IMPACTS and isinstance(top, (int, float)) and top >= floor:
            labels[i] = choice
    return labels


def label_entries(entries: list, env: dict, run=subprocess.run) -> list:
    """Label each entry and report the source of its label; jev never lowers a keyword high."""
    jev_labels = jev_label_entries(entries, env, run)
    rows = []
    for i, e in enumerate(entries):
        default = keyword_label(e)
        jev = jev_labels.get(i)
        use_jev = jev is not None and (default != "high" or jev == "high")
        rows.append({"version": e.version, "section": e.section, "title": _shown_title(e),
                     "label": jev if use_jev else default,
                     "decided_by": DECIDED_JEV if use_jev else DECIDED_DEFAULT})
    return rows


def _version_reason(installed, latest) -> str | None:
    if not gsd_docs.valid_version(installed):
        return "no installed version"
    if not gsd_docs.valid_version(latest):
        return "latest unknown"
    ki, kl = version_key(installed), version_key(latest)
    if ki == kl:
        return "installed is the latest"
    if ki > kl:
        return "installed is newer than the latest"
    return None


def offer_rule(installed, latest, labelled: list, unread: int = 0) -> dict:
    """Offer only for a high or medium entry in range; say why and who labelled;
    an empty range with unreadable headings is not up to date.
    """
    counts = {impact: sum(1 for row in labelled if row.get("label") == impact)
              for impact in IMPACTS}
    deciders = {row.get("decided_by") for row in labelled}
    if not labelled:
        decided_by = None
    elif deciders == {DECIDED_JEV}:
        decided_by = DECIDED_JEV
    elif deciders == {DECIDED_DEFAULT}:
        decided_by = DECIDED_DEFAULT
    else:
        decided_by = "mixed"
    reason = _version_reason(installed, latest)
    if reason is None:
        if not labelled:
            reason = "changelog headings not understood" if unread else "no entries in range"
        elif counts["high"] + counts["medium"] == 0:
            reason = "only low entries"
        else:
            reason = "high or medium entries"
    return {"offer": reason == "high or medium entries", "reason": reason,
            "counts": counts, "decided_by": decided_by}
