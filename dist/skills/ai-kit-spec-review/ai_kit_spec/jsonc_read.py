"""Read-only JSONC scanner and opencode provider name reader.

The scanner is shared with tools/config_doctor_readers.py; this skill does not import tools/.
Provider reading opens only the paths the caller names and never writes to them.
"""

import importlib.util
import json
import os
from pathlib import Path

MAX_BYTES = 1 << 20

_source = Path(__file__).resolve().parent
_vendor = _source / "jsonc_scan.py"
_shared = _vendor if _vendor.is_file() else _source.parent.parent / "_shared" / "jsonc_scan.py"
_spec = importlib.util.spec_from_file_location("_jsonc_scan", _shared)
assert _spec is not None and _spec.loader is not None
_scanner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_scanner)
strip_jsonc_comments = _scanner.strip_jsonc_comments
strip_trailing_commas = _scanner.strip_trailing_commas


def read_provider_names(path: str) -> list[str] | None:
    """Child keys of `provider` and `providers` in file order, without duplicates.

    None when the file is missing, unreadable, over MAX_BYTES, not UTF-8 or not a JSON object
    (fail soft: the caller's label says which source applied).
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_BYTES)
        text = raw.decode("utf-8")
        data = json.loads(strip_trailing_commas(strip_jsonc_comments(text)))
    except (OSError, ValueError, RecursionError):  # deep nesting in a repo file fails soft too
        return None
    if not isinstance(data, dict):
        return None
    names: list[str] = []
    for section_key in ("provider", "providers"):
        section = data.get(section_key)
        if not isinstance(section, dict):
            continue
        for name in section:
            if name not in names:
                names.append(name)
    return names


def project_config_paths(cwd: str) -> list[str]:
    """opencode config files the project itself defines."""
    return [
        os.path.join(cwd, "opencode.json"),
        os.path.join(cwd, "opencode.jsonc"),
        os.path.join(cwd, ".opencode", "opencode.json"),
        os.path.join(cwd, ".opencode", "opencode.jsonc"),
    ]


def opencode_user_config_paths(env: dict) -> list[str]:
    """User-level opencode config files (opencode.json, then opencode.jsonc). Relative bases are
    dropped."""
    explicit = env.get("OPENCODE_CONFIG_DIR", "")
    if explicit:
        base = explicit
    else:
        xdg = env.get("XDG_CONFIG_HOME", "")
        if not os.path.isabs(xdg):
            home = env.get("HOME") or os.path.expanduser("~")
            xdg = os.path.join(home, ".config")
        base = os.path.join(xdg, "opencode")
    user_paths = [
        os.path.join(base, "opencode.json"),
        os.path.join(base, "opencode.jsonc"),
    ]
    return [path for path in user_paths if os.path.isabs(path)]


def opencode_config_paths(env: dict, cwd: str) -> list[str]:
    """User-level opencode config files, then the project's. Relative bases are dropped."""
    return opencode_user_config_paths(env) + project_config_paths(cwd)
