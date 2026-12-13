"""One hash-owned generated block in AGENTS.md. Writes nothing without consent."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass

BEGIN = "<!-- ai-kit:generated sha256={digest} -->"
END = "<!-- /ai-kit:generated -->"
_BLOCK = re.compile(
    r"<!-- ai-kit:generated sha256=([0-9a-f]{64}) -->\r?\n(.*?)\r?\n<!-- /ai-kit:generated -->",
    re.DOTALL,
)
LOCAL = "@AGENTS.local.md"


@dataclass(frozen=True)
class Result:
    status: str
    text: str


def _digest(body: str) -> str:
    return hashlib.sha256(body.encode()).hexdigest()


def render_block(body: str) -> str:
    if not body.endswith("\n"):
        body += "\n"
    return f"{BEGIN.format(digest=_digest(body))}\n{body}{END}\n"


def _place(text: str, block: str) -> str:
    if LOCAL in text.splitlines():
        head, _, tail = text.partition(f"\n{LOCAL}")
        if not head.endswith("\n"):
            head += "\n"
        return f"{head}\n{block}\n{LOCAL}{tail}"
    base = text if text.endswith("\n") or not text else text + "\n"
    return f"{base}\n{block}"


def propose(text: str, body: str | None) -> Result:
    """Whole-file result; None checks integrity without proposing changes."""
    matches = list(_BLOCK.finditer(text))
    begins = text.count("<!-- ai-kit:generated ")
    ends = text.count(END)
    if begins != ends or begins > 1 or (begins == 1 and not matches):
        return Result("refused", text)
    if not matches:
        if body is None:
            return Result("absent", text)
        return Result("insert", _place(text, render_block(body)))
    current = matches[0].group(2).replace("\r\n", "\n") + "\n"
    if matches[0].group(1) != _digest(current):
        return Result("conflict", text)
    if body is None or current == (body if body.endswith("\n") else body + "\n"):
        return Result("unchanged", text)
    block = render_block(body)[:-1]
    return Result("update", text[: matches[0].start()] + block + text[matches[0].end() :])


def _contained(root, relative):
    path = root / relative
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ValueError(f"symlinked path: {relative}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"path leaves project: {relative}")
    return path


def apply(root, body: str, *, consent: bool) -> Result:
    """Replace an owned block. Refuses consent gaps, escapes and edited bodies."""
    try:
        path = _contained(root, "AGENTS.md")
    except (OSError, ValueError):
        return Result("refused", "")
    if not consent or not path.is_file():
        text = path.read_bytes().decode("utf-8") if path.is_file() else ""
        return Result("refused", text)
    text = path.read_bytes().decode("utf-8")
    result = propose(text, body)
    if result.status in ("insert", "update"):
        _atomic_write(path, result.text)
    return result


def _atomic_write(path, text: str) -> None:
    """Same replace bootstrap uses: temp file in the destination directory, then replace."""
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(name, path)
    except Exception:
        os.unlink(name)
        raise
