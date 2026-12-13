"""Opt-in local evidence and learned rails. stdlib only. Read-only.

Callers pass files explicitly. Nothing here discovers transcripts, host config or
credentials, and nothing is sent off the machine. Redaction is best-effort: known
secret shapes plus a conservative allowlist. It is not a claim that every secret,
identifier or path is removed.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from collections.abc import Iterable
from pathlib import Path

import secret_shapes

SCHEMA_VERSION = 1
MAX_BYTES = 1_048_576
MAX_RULE = 200
STATUSES = (
    "implemented",
    "partly done",
    "decided otherwise",
    "deferred",
    "lost",
    "claimed but missing",
)
_SAFE_RULE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .,:'-]{0,199}$")
_OPAQUE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
_AUTH = re.compile(
    r"(?i)(?:password|passwd|secret|token|api[_-]?key|authorization|bearer|credential)"
)
_HOME = re.compile(r"(?:^|[\s\"'`=(])(?:~|/home/|/Users/|[A-Za-z]:\\Users\\)")
_PATHISH = re.compile(r"(?:^|[\s\"'`=(])(?:\.\./|/)[A-Za-z0-9._/-]{2,}")
_GENERIC = "evidence unreadable"


class EvidenceError(Exception):
    """A coarse failure. The message never includes source text or paths."""


def _reject(text: str) -> bool:
    """True when a candidate must be dropped. Conservative, not complete."""
    if not text or len(text) > MAX_RULE or "\n" in text or "\r" in text:
        return True
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return True
    if secret_shapes.detect(text) or _EMAIL.search(text) or _URL.search(text) or _AUTH.search(text):
        return True
    if _HOME.search(text) or _PATHISH.search(text):
        return True
    if "/" in text or "\\" in text or "@" in text or "~" in text:
        return True
    return _SAFE_RULE.fullmatch(text) is None


def _read_file(path: Path) -> str:
    """Read one regular file the caller named. Never follow a symlink."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise EvidenceError(_GENERIC)
            data = source.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES or b"\x00" in data:
            raise EvidenceError(_GENERIC)
        return data.decode("utf-8")
    except (OSError, UnicodeError, EvidenceError):
        raise EvidenceError(_GENERIC) from None


def _evidence_id(session: str, rule: str) -> str:
    digest = hashlib.sha256(f"{session}\n{rule}".encode()).hexdigest()[:12]
    return f"rail-{digest}"


def _record(obj: dict) -> dict | None:
    session = obj.get("session")
    if session not in ("current", "previous") or obj.get("source") != "correction":
        return None
    if obj.get("consent") is not True:
        return None
    rule = obj.get("rule")
    if not isinstance(rule, str) or _reject(rule):
        return None
    return {
        "session": session,
        "source": "correction",
        "evidence": _evidence_id(session, rule),
        "rule": rule,
    }


def _records_from_text(text: str) -> list[dict]:
    """Prepared JSONL only. A bad line is skipped; a non-JSONL file is refused."""
    rows: list[dict] = []
    saw = False
    for line in text.splitlines():
        if not line.strip():
            continue
        saw = True
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            raise EvidenceError(_GENERIC) from None
        if not isinstance(obj, dict):
            raise EvidenceError(_GENERIC)
        row = _record(obj)
        if row is not None:
            rows.append(row)
    if not saw:
        return []
    return rows


def learned_rails(sources: Iterable[Path]) -> dict:
    """Sanitized rails from explicit local JSONL files.

    Return ``{"schema_version": 1, "rails": [...]}``. Each rail is
    ``session`` (``current`` or ``previous``), ``source`` ``correction``,
    a sanitized ``evidence`` id and a one-line ``rule``. Unsafe or ambiguous
    candidates are omitted. Duplicate (session, rule) pairs collapse.
    Errors are generic and carry no excerpt, path or exception text.
    """
    rails: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for source in sources:
        for row in _records_from_text(_read_file(Path(source))):
            key = (row["session"], row["rule"])
            if key in seen:
                continue
            seen.add(key)
            rails.append(row)
    rails.sort(key=lambda row: (row["session"], row["rule"]))
    return {"schema_version": SCHEMA_VERSION, "rails": rails}


def _marker(obj: dict) -> dict:
    kind = obj.get("kind")
    if kind not in ("intake", "audit"):
        raise EvidenceError(_GENERIC)
    ident = obj.get("id")
    status = obj.get("status")
    if (
        not isinstance(ident, str)
        or _OPAQUE.fullmatch(ident) is None
        or secret_shapes.detect(ident)
    ):
        raise EvidenceError(_GENERIC)
    if status not in STATUSES and status != "pending":
        raise EvidenceError(_GENERIC)
    return {"kind": kind, "id": ident, "status": status}


def classify_markers(sources: Iterable[Path]) -> dict:
    """Typed intake/audit markers from the same explicit JSONL files.

    A marker is ``kind``, an opaque ``id`` and an enum ``status``. Raw log
    text is never a marker. Conflicting statuses for one id stay ``pending``.
    """
    found: dict[tuple[str, str], set[str]] = {}
    for source in sources:
        text = _read_file(Path(source))
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                raise EvidenceError(_GENERIC) from None
            if not isinstance(obj, dict) or "kind" not in obj:
                continue
            if obj.get("consent") is not True:
                continue
            marker = _marker(obj)
            found.setdefault((marker["kind"], marker["id"]), set()).add(marker["status"])
    markers = []
    for (kind, ident), statuses in sorted(found.items()):
        clean = statuses - {"pending"}
        status = next(iter(clean)) if len(clean) == 1 else "pending"
        markers.append({"kind": kind, "id": ident, "status": status})
    return {"schema_version": SCHEMA_VERSION, "markers": markers}


def redacted_search(sources: Iterable[Path]) -> dict:
    """CLI-shaped search over explicit files. Same schema as ``learned_rails``."""
    return learned_rails(sources)


def main(argv: list[str] | None = None) -> int:
    """``redacted-search|markers --source PATH`` (repeatable). Generic errors."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in ("redacted-search", "markers"):
        print(_GENERIC, file=sys.stderr)
        return 2
    sources: list[Path] = []
    index = 1
    while index < len(args):
        if args[index] != "--source" or index + 1 >= len(args):
            print(_GENERIC, file=sys.stderr)
            return 2
        sources.append(Path(args[index + 1]))
        index += 2
    try:
        payload = classify_markers(sources) if args[0] == "markers" else redacted_search(sources)
        json.dump(payload, sys.stdout)
        sys.stdout.write("\n")
    except EvidenceError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
