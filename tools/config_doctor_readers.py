"""Read-only 3-state config readers for Config Doctor.

Stdlib-only. Imports nothing from setup.py or wizard_app.py.
Absent / ok-dict / unreadable are never conflated into {}.
"""

from __future__ import annotations

import importlib.util
import json
import os
import tomllib

UNKNOWN = object()

_SCANNER_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
    "skills", "ai-kit-spec-review", "ai_kit_spec", "jsonc_read.py",
)
_spec = importlib.util.spec_from_file_location("_config_doctor_jsonc_read", _SCANNER_PATH)
assert _spec is not None and _spec.loader is not None
_scanner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_scanner)
strip_jsonc_comments = _scanner.strip_jsonc_comments
strip_trailing_commas = _scanner.strip_trailing_commas


def _classify_parsed(path, loader):
    """Run ``loader(path) -> data`` through the 3-state contract."""
    if not os.path.isfile(path):
        return "absent", {}
    try:
        data = loader(path)
    except (ValueError, OSError):
        return "unreadable", None
    if not isinstance(data, dict):
        return "unreadable", None
    return "ok", data


def read_json_checked(path):
    """Three-state JSON reader: absent / ok-dict / unreadable."""

    def _load(p):
        with open(p, encoding="utf-8") as handle:
            return json.load(handle)

    return _classify_parsed(path, _load)


def read_jsonc_checked(path):
    """Three-state JSONC reader: strip comments + trailing commas, then JSON."""

    def _load(p):
        with open(p, encoding="utf-8") as handle:
            text = handle.read()
        stripped = strip_trailing_commas(strip_jsonc_comments(text))
        return json.loads(stripped)

    return _classify_parsed(path, _load)


def read_toml_checked(path):
    """Three-state TOML reader using stdlib tomllib. Distinct from setup.read_toml."""

    def _load(p):
        with open(p, "rb") as handle:
            return tomllib.load(handle)

    return _classify_parsed(path, _load)


def get_nested(data, *keys, default=UNKNOWN):
    """Walk ``data`` through successive string keys; return ``default`` on miss."""
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current
