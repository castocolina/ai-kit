"""Small JSONC scanner and atomic text writer for standalone bootstrap."""

from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from pathlib import Path

TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/', re.MULTILINE)


def clean_jsonc(text: str) -> str:
    """Mask comments and trailing commas without changing character offsets."""
    chars = list(text)
    for match in TOKEN.finditer(text):
        if not match.group().startswith('"'):
            for i in range(match.start(), match.end()):
                if text[i] not in "\r\n":
                    chars[i] = " "
    masked = "".join(chars)
    strings = [(m.start(), m.end()) for m in TOKEN.finditer(masked) if m.group().startswith('"')]
    for match in re.finditer(r",(?=\s*[}\]])", masked):
        if not any(start <= match.start() < end for start, end in strings):
            chars[match.start()] = " "
    return "".join(chars)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse(text: str):
    return json.loads(clean_jsonc(text), object_pairs_hook=_unique)


def insert_instructions(text: str, missing: list[str]) -> str:
    """Insert entries without replacing any existing JSONC bytes."""
    clean = clean_jsonc(text)
    decoder = json.JSONDecoder()
    pos = clean.index("{") + 1
    while True:
        while clean[pos].isspace() or clean[pos] == ",":
            pos += 1
        if clean[pos] == "}":
            opening = clean.index("{") + 1
            member = '"instructions": ' + json.dumps(missing)
            return text[:opening] + member + (", " if parse(text) else "") + text[opening:]
        key, pos = decoder.raw_decode(clean, pos)
        while clean[pos].isspace() or clean[pos] == ":":
            pos += 1
        start = pos
        _, pos = decoder.raw_decode(clean, pos)
        if key == "instructions":
            existing = parse(text)["instructions"]
            if not existing:
                return text[: start + 1] + ", ".join(map(json.dumps, missing)) + text[start + 1 :]
            last_end = start + 1
            for _ in existing:
                while clean[last_end].isspace() or clean[last_end] == ",":
                    last_end += 1
                _, last_end = decoder.raw_decode(clean, last_end)
            return text[:last_end] + ", " + ", ".join(map(json.dumps, missing)) + text[last_end:]


def atomic_write_text(path: Path, text: str) -> None:
    """Replace a file atomically, retaining its mode and syncing its directory."""
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    try:
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass
