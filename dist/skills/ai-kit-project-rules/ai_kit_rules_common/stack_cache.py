"""Generic per-(namespace, stack) tooling-recommendation cache with a
staleness check. Never invents a recommendation from training data -- this
module only reads/writes a local, staleness-gated cache of per-stack
tool-name strings; filling a cold/stale entry is each consuming skill's own
research-dispatch job.

Domain-agnostic: every function takes `cache_root` explicitly. There is no
module-global default here, since this module is shared across skills with
different cache namespaces -- call `default_cache_root(namespace)` once per
skill and thread the result through.

`validate_stack_payload` is likewise parameterized by the caller's own
allowed-key collection, precisely because each consuming skill's tooling
schema differs -- this is what the design spec means by "keyed generically
instead of hardcoded".
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
from datetime import UTC, datetime, timedelta

STALE_AFTER_DAYS = 30
STACK_RESEARCH_BUDGET_S = 600
MAX_SOURCES_PER_CATEGORY = 3
KNOWN_STACKS = ("go", "python", "node", "java", "rust")
# Security pins move fastest; young linters next; formatters and runners last.
CATEGORY_MAX_AGE_DAYS = {
    "security-scanner": 14,
    "formatter": 90,
    "test-runner": 90,
    "code-smell-detector": 30,
    "duplicate-code-detector": 30,
    "dead-code-detector": 30,
}

_STACK_ID_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

# At least one character that is neither whitespace nor a closing paren must
# immediately follow "(source:" (and any whitespace after it) -- rejects a
# bare substring match against "(source:)" or "(source: )", not merely an
# absent citation. Copied verbatim from
# `ai-kit-project-rules-makefile`'s `tooling_payload._SOURCE_CITATION_RE`
# (read via `ast`, never imported) so the two cannot silently define "a
# cited recommendation" differently -- a non-vacuous drift guard in
# `tests/test_ai_kit_rules_common.py` pins the two against each other.
_SOURCE_CITATION_RE = re.compile(r"\(source:\s*[^\s)]")


def default_cache_root(namespace: str) -> str:
    """Return `~/.cache/ai-kit/<namespace>/stack-refs` (or `$XDG_CACHE_HOME`
    equivalent). `namespace` is each consuming skill's own cache-directory
    segment (e.g. `"agents-md-rules-checker"`, `"makefile-rules-checker"`)."""
    xdg_cache = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(xdg_cache, "ai-kit", namespace, "stack-refs")


def cache_path(stack: str, cache_root: str) -> str:
    """Return the cache file path for `stack` under `cache_root`, after
    validating `stack`'s shape.

    `stack` must be a bare `[a-z0-9][a-z0-9_-]{0,63}` identifier -- no `/`,
    no `.`, no leading `-`/`_`. Raises `ValueError` BEFORE ever joining the
    value into a filesystem path, so a path-traversal-shaped `stack`
    argument can never resolve to a location outside `cache_root`.
    """
    if not isinstance(stack, str) or _STACK_ID_RE.fullmatch(stack) is None:
        raise ValueError(f"invalid stack identifier: {stack!r}")
    return os.path.join(cache_root, f"{stack}.json")


def read_stack_cache(stack: str, cache_root: str) -> dict:
    """Return `{"state": "absent"|"stale"|"fresh", "data": dict|None}`.

    `data` is populated whenever the file parses, regardless of staleness --
    a stale cache is still returned so a caller CAN fall back to it, but
    must see the `state` flag.
    """
    path = cache_path(stack, cache_root)
    if not os.path.isfile(path):
        return {"state": "absent", "data": None}
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return {"state": "absent", "data": None}
    if not isinstance(payload, dict):
        return {"state": "absent", "data": None}
    cached_at = payload.get("cached_at")
    data = payload.get("tooling")
    if not isinstance(cached_at, str):
        return {"state": "stale", "data": data}
    try:
        cached_dt = datetime.fromisoformat(cached_at)
    except ValueError:
        return {"state": "stale", "data": data}
    if cached_dt.tzinfo is None:
        cached_dt = cached_dt.replace(tzinfo=UTC)
    age = datetime.now(UTC) - cached_dt
    state = "stale" if age > timedelta(days=STALE_AFTER_DAYS) else "fresh"
    return {"state": state, "data": data}


def write_stack_cache(stack: str, data: dict, cache_root: str) -> None:
    """Atomically write `{"cached_at": <iso now>, "stack": stack, "tooling": data}`
    under `cache_root`, via `tempfile.mkstemp` + `os.replace`."""
    path = cache_path(stack, cache_root)
    dirname = os.path.dirname(path)
    os.makedirs(dirname, exist_ok=True)
    payload = {
        "cached_at": datetime.now(UTC).isoformat(),
        "stack": stack,
        "tooling": data,
    }
    source = os.path.dirname(os.path.realpath(__file__))
    vendor = os.path.join(source, "atomic_json.py")
    shared = vendor if os.path.isfile(vendor) else os.path.join(
        source, "..", "..", "_shared", "atomic_json.py")
    spec = importlib.util.spec_from_file_location("_stack_atomic_json", shared)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {shared}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.write_json(path, payload, options={
        "follow_symlinks": False, "prefix": "tmp", "suffix": ".tmp", "create_parents": False,
    })


def _pending(state: str) -> dict:
    return {"state": state, "label": f"pending: {state}", "entry": None}


def _category_verdict(entry, category: str) -> dict:
    if not isinstance(entry, dict):
        return _pending("malformed")
    sources = entry.get("sources")
    value = entry.get("value")
    cited = isinstance(value, str) and _SOURCE_CITATION_RE.search(value)
    source_ok = (
        isinstance(sources, list)
        and sources
        and all(isinstance(item, str) and item for item in sources)
        and len(sources) <= MAX_SOURCES_PER_CATEGORY
    )
    if not source_ok or not cited:
        return {**_pending("unsourced"), "entry": entry}
    cached_at = entry.get("cached_at")
    if not isinstance(cached_at, str):
        return {**_pending("malformed"), "entry": entry}
    try:
        cached_dt = datetime.fromisoformat(cached_at)
    except ValueError:
        return {**_pending("malformed"), "entry": entry}
    if cached_dt.tzinfo is None:
        cached_dt = cached_dt.replace(tzinfo=UTC)
    limit = timedelta(days=CATEGORY_MAX_AGE_DAYS[category])
    if datetime.now(UTC) - cached_dt > limit:
        return {"state": "expired", "label": "pending: expired", "entry": entry}
    return {"state": "fresh", "label": "fresh", "entry": entry}


def category_entry_state(stack: str, category: str, cache_root: str) -> dict:
    """Return a category's freshness. Missing, expired, malformed and
    unsourced results stay visibly pending; a flat tooling file stays valid."""
    if category not in CATEGORY_MAX_AGE_DAYS:
        raise ValueError(f"unknown category: {category!r}")
    loaded = read_stack_cache(stack, cache_root)
    data = loaded["data"] if isinstance(loaded["data"], dict) else None
    categories = data.get("categories") if data else None
    if isinstance(categories, dict) and category in categories:
        return _category_verdict(categories[category], category)
    if loaded["state"] == "absent" and data is None and os.path.isfile(
        cache_path(stack, cache_root)
    ):
        return _pending("malformed")
    return _pending("absent")


def write_category_cache(stack: str, category: str, entry: dict, cache_root: str) -> None:
    """Merge one cited category into the existing stack file. At most three sources."""
    if category not in CATEGORY_MAX_AGE_DAYS:
        raise ValueError(f"unknown category: {category!r}")
    sources = entry.get("sources") if isinstance(entry, dict) else None
    if not isinstance(sources, list) or len(sources) > MAX_SOURCES_PER_CATEGORY:
        raise ValueError(f"at most {MAX_SOURCES_PER_CATEGORY} sources for {category}")
    loaded = read_stack_cache(stack, cache_root)
    tooling = dict(loaded["data"]) if isinstance(loaded["data"], dict) else {}
    categories = dict(tooling.get("categories") or {})
    categories[category] = entry
    tooling["categories"] = categories
    write_stack_cache(stack, tooling, cache_root)


def get_stack_tooling(stack: str, cache_root: str) -> tuple[dict | None, bool]:
    """Return `(tooling_or_None, needs_research)`.

    `needs_research` is `True` for both `"absent"` and `"stale"` states.
    """
    result = read_stack_cache(stack, cache_root)
    needs_research = result["state"] in ("absent", "stale")
    return result["data"], needs_research


def validate_stack_payload(data, allowed_keys) -> str | None:
    """Return a one-line error string, or `None` if `data` is valid.

    Generic, keyed by the caller's own `allowed_keys` collection -- each
    consuming skill's tooling schema differs, so this module hardcodes
    none of them. `data` must be a JSON object; every key must be a member
    of `allowed_keys`; every value must be a non-empty `str` carrying a
    non-empty `(source: ...)` citation. Never merely checking for the bare
    substring `"(source:"` -- `"...(source:)"` and `"...(source: )"` are
    both rejected too, matching `ai-kit-project-rules-makefile`'s own
    validator's stricter rule.
    """
    if not isinstance(data, dict):
        return "tooling JSON must be an object, not a list/scalar"
    for key, value in data.items():
        if key not in allowed_keys:
            return f"unknown tooling key: {key!r}"
        if not isinstance(value, str) or not value:
            return f"value for {key!r} must be a non-empty string"
        if _SOURCE_CITATION_RE.search(value) is None:
            return (
                f"value for {key!r} is missing a non-empty (source: ...) "
                "citation"
            )
    return None


__all__ = [
    "CATEGORY_MAX_AGE_DAYS",
    "KNOWN_STACKS",
    "MAX_SOURCES_PER_CATEGORY",
    "STACK_RESEARCH_BUDGET_S",
    "STALE_AFTER_DAYS",
    "cache_path",
    "category_entry_state",
    "default_cache_root",
    "get_stack_tooling",
    "read_stack_cache",
    "validate_stack_payload",
    "write_category_cache",
    "write_stack_cache",
]
