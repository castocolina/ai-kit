"""Read-only audit of generated rules, runbooks and an authorized memory directory."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

_ROLE_SKILLS = {
    "ui_lens": ("impeccable",),
    "edit_lens": ("ponytail", "simplify"),
    "review_lens": (
        "ponytail-review", "ponytail-audit", "ponytail-debt", "reducing-entropy",
        "naming-analyzer",
    ),
}
_STAGE_ROLE = {
    "mocks": "ui_lens",
    "front": "ui_lens",
    "backend": "edit_lens",
    "database": "edit_lens",
    "real data": "review_lens",
    "security": "review_lens",
    "infrastructure": "edit_lens",
    "observability": "review_lens",
    "accessibility": "ui_lens",
}
_LANGUAGE_NEEDLES = (
    "talk in the user's language",
    "ignore english-only",
    "overrides the project language",
)
_HEADER = "<!-- ai-kit:runbook topic={topic} sha256={digest} -->"


def discover(stages, installed):
    """Name a seed skill only when that exact name is installed. Never invent one."""
    present = set(installed)
    found = []
    for stage in stages:
        names = sorted(present.intersection(_ROLE_SKILLS.get(_STAGE_ROLE.get(stage, ""), ())))
        found.append({
            "stage": stage,
            "skills": names,
            "status": "present" if names else "missing",
        })
    return found


def _read(path: Path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def audit_language(agents, memory_dir):
    """Flag a missing language section and contradictory memory phrases.

    memory_dir None means the caller did not authorize a directory: do not look one up.
    Phrase matches are inferred. Unreadable entries are unverified.
    """
    findings = []
    text = _read(Path(agents)) or ""
    if "Written artifacts are in one language" not in text:
        findings.append({
            "title": "Missing language section",
            "label": "missing",
            "location": "AGENTS.md",
        })
    if memory_dir is None:
        return findings
    root = Path(memory_dir)
    if not root.is_dir():
        findings.append({
            "title": "Memory directory unreadable",
            "label": "unverified",
            "location": str(root.name),
        })
        return findings
    for path in sorted(root.glob("*.md")):
        body = _read(path)
        if body is None or "\x00" in body:
            findings.append({
                "title": "Memory entry unreadable",
                "label": "unverified",
                "location": path.name,
            })
            continue
        lowered = body.lower()
        for needle in _LANGUAGE_NEEDLES:
            if needle in lowered:
                findings.append({
                    "title": "Memory contradicts the language section",
                    "label": "inferred",
                    "location": path.name,
                    "matched": needle,
                })
                break
    return findings


def format_finding(finding: dict) -> str:
    """Lead with the plain title. The id, when present, stays at the end."""
    title = finding.get("title") or "Untitled finding"
    label = finding.get("label") or ""
    tail = f" ({finding['id']})" if finding.get("id") else ""
    return f"{title}: {label}{tail}".rstrip()


def render_runbook(topic: str, body: str) -> str:
    if not body.endswith("\n"):
        body += "\n"
    digest = hashlib.sha256(body.encode()).hexdigest()
    return f"{_HEADER.format(topic=topic, digest=digest)}\n{body}"


def accept_runbook(owned: str, current: str, topic: str) -> dict:
    """Keep a file whose body hash no longer matches its header."""
    header, sep, body = current.partition("\n")
    expected = hashlib.sha256(body.encode()).hexdigest() if sep else ""
    pattern = rf"<!-- ai-kit:runbook topic={re.escape(topic)} sha256=([0-9a-f]{{64}}) -->"
    owned_header = re.match(pattern, header or "")
    if not sep or not owned_header or owned_header.group(1) != expected:
        return {"status": "drift", "text": current}
    return {"status": "owned", "text": owned}
