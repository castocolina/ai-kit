import base64
import contextlib
import functools
import http.client
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any, NamedTuple

from ai_kit_spec import jsonc_read, secret_shapes
from ai_kit_spec.cache import cache_base
from ai_kit_spec.vendor import _MODEL_TIER_SUFFIXES

try:
    import tomllib as _tomllib_impl

    tomllib = _tomllib_impl
except ModuleNotFoundError:
    # stdlib boundary: absent on Python < 3.11; config_io imports this module, so not shared.
    tomllib = None  # type: ignore[assignment]

RUNTIMES_TTL_SECONDS = 30 * 24 * 3600   # ~30 days: CLI/model presence is near-static

# 16 D-12: pre-Phase-16 snapshots carry no key and are treated as version 1; bump this
# whenever the snapshot shape gains data a consumer relies on. Version 3 (17 D-32) adds the
# opencode 2.x `/api/model` image source (clis.opencode.image_input_source), so snapshots
# written before it re-detect even while their TTL is still fresh. Version 4 (18 D-25) adds
# clis.pi from pi's RPC get_available_models.
# Version 6 (22, ruling Q4) adds clis.pi.context_window and clis.pi.max_tokens,
# the exact RPC integers.
# Version 7 (25.1) adds clis.copilot.
# 18.1 D-04/D-13: clis keyed by runtime id, node recorded
# Version 8 (35) adds clis.<id>.listing (ok, failed, none), listed_from {command, version, at},
# listing_error, clis.opencode.model_records and clis.codex.context_window / max_context_window.
RUNTIMES_SCHEMA_VERSION = 8

# ── Runtime/CLI detection ───────────────────────────────────────────────

PI_RPC_ARGS = (
    "--mode", "rpc", "--offline", "--no-session", "--no-extensions",
    "--no-skills", "--no-context-files", "--no-mcp",
)
PI_RPC_REQUEST = '{"id":"1","type":"get_available_models"}\n'

# One-line verification labels copied from detect_current_runtime's docstring (Pitfall 9).
_LABEL_PI = (
    "source-inspected-only — confirmed in the installed "
    "`@earendil-works/pi-coding-agent` package's `dist/config.js`, not live-verified "
    "from a real pi session (16 D-03; live validation is Phase 22)."
)
_LABEL_OPENCODE = (
    "live-verified (01.2 on opencode 1.x; Phase 20 on v2.0.31 via a headless opencode run "
    "--standalone env dump, names only)."
)
_LABEL_CURSOR = (
    "live-verified (Phase 21) via a headless cursor-agent 2026.10.14-941492e session's env dump "
    "(names only) — TUI confirmation pending (an interactive session check)."
)
# One label for both codex signals (D-05 keeps both names; the evidence is the same run).
_LABEL_CODEX = (
    "live-verified (Phase 20) via a headless codex exec 0.162.1 session's env dump "
    "(names only) — TUI confirmation pending (an interactive session check)."
)
_LABEL_CLAUDE = "live-verified (01.2) via the process's own env dump."


class Advice(NamedTuple):
    """Seed advice the wizard and the preview show, labelled unverified; no branch reads it
    (36 SPEC R7).
    """

    text: str
    source: str


class Runtime(NamedTuple):
    binaries: tuple[str, ...]
    host_signals: tuple[tuple[str, str], ...]
    scrub_signals: tuple[str, ...] = ()
    list_argv: tuple[str, ...] | None = None
    native_selectors: tuple[str, ...] = ()
    model_suffix: str | None = None
    multi_provider: bool = False
    advice: Advice | None = None


# Insertion order is host precedence.
# 35 R11: seed data labeled by its _LABEL_* source strings; the claude native selectors and
# CLAUDE_FALLBACK_MODEL_IDS are deciding lists kept in the guard baseline for Phase 36.
RUNTIMES: dict[str, Runtime] = {
    "pi": Runtime(
        ("pi",),
        (("PI_CODING_AGENT", _LABEL_PI),),
        list_argv=PI_RPC_ARGS,
        model_suffix=r":(?:off|minimal|low|medium|high|xhigh|max)$",
    ),
    "opencode": Runtime(
        ("opencode",),
        (("OPENCODE", _LABEL_OPENCODE),),
        list_argv=("models",),
        model_suffix=r"#[^#/]+$",
        multi_provider=True,
    ),
    "cursor": Runtime(
        ("cursor-agent", "agent"),
        (("CURSOR_AGENT", _LABEL_CURSOR),),
        list_argv=("models",),
        model_suffix=r"\[[^\]]*\]$",
        multi_provider=True,
    ),
    "codex": Runtime(
        ("codex",),
        (("CODEX_THREAD_ID", _LABEL_CODEX), ("CODEX_VERSION", _LABEL_CODEX)),
        scrub_signals=("CODEX_SANDBOX",),
        list_argv=("debug", "models"),
    ),
    "claude": Runtime(
        ("claude",),
        (("CLAUDECODE", _LABEL_CLAUDE),),
        scrub_signals=("CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT"),
        native_selectors=("fable", "opus", "sonnet", "haiku"),
        advice=Advice("usually the main agent in this host", "seed row"),
    ),
    # copilot has no known host signal (unverified) and its runner rows are unverified.
    "copilot": Runtime(("copilot",), ()),
}

KNOWN_CLIS = tuple(RUNTIMES)

# 39.1 D-02: runtimes ai-kit removed, mapped to the runtimes that still reach their models.
REMOVED_RUNTIMES: dict[str, tuple[str, ...]] = {"grok": ("opencode", "pi", "cursor-agent")}


def removed_runtime_message(rid: object) -> str | None:
    """The one removal message for an exact removed runtime id, else None (39.1 D-02)."""
    if not isinstance(rid, str) or rid not in REMOVED_RUNTIMES:
        return None
    return (f"runtime {rid!r} was removed from ai-kit; its models stay usable through the "
            f"{', '.join(REMOVED_RUNTIMES[rid])} runtimes: pick one and re-save the lane with "
            "the ai-kit-spec-config wizard or render-toml --out <file> --replace")


def advice_line(runtime: str) -> str | None:
    """The seed advice line for a preview or the wizard, or None; display only (36 SPEC R7)."""
    row = RUNTIMES.get(runtime)
    if row is None or row.advice is None:
        return None
    return f"{row.advice.text} [{row.advice.source}, unverified]"

# 16 D-04: the host's own `--model` flag resolves these selectors (from its help and
# documentation). Hardcoded because the host has no list-models command; these are its
# documented short aliases.
CLAUDE_MODEL_ALIASES = RUNTIMES["claude"].native_selectors

# 16 D-04: DATED FALLBACK, not a live list -- these ids were verified present in the fixed
# seed provider on 2026-09-23 (Phase 16 research), one per current family. Used only when
# model-catalog.json has no recorded ids; refresh the ids and date together when needed.
CLAUDE_FALLBACK_MODEL_IDS = ("claude-fable-5-1", "claude-opus-5-5", "claude-sonnet-5",
                             "claude-haiku-4-5-20251001")
CLAUDE_FALLBACK_AS_OF = "2026-09-23"

_LEGACY_RUNTIME_NAMES = {"cursor-agent": "cursor", "agent": "cursor"}
_GUARDED_BINARIES = {"agent": "cursor-agent"}
_GENERIC_HOST_MARKERS = ("AI_AGENT",)


def cache_runtimes_path(env: dict) -> str:
    return os.path.join(cache_base(env), "runtimes.json")


def runtime_id(name: str) -> str:
    """Map a legacy binary name onto its runtime id; any other name is unchanged."""
    return _LEGACY_RUNTIME_NAMES.get(name, name)


def normalize_runtime_keys(mapping) -> dict:
    """Copy with keys passed through runtime_id. An id key wins over its legacy alias."""
    if not isinstance(mapping, dict):
        return {}
    merged: dict = {}
    exact: dict = {}
    for key, value in mapping.items():
        rid = runtime_id(key) if isinstance(key, str) else key
        if rid == key:
            exact[rid] = value
        else:
            merged[rid] = value
    merged.update(exact)
    return merged


def _guarded_hits(name, which_fn, path_env):
    """Yield each PATH-directory hit for name. which_fn must accept `path=` (shutil.which)."""
    effective_path = os.environ.get("PATH", "") if path_env is None else path_env
    for directory in effective_path.split(os.pathsep):
        hit = which_fn(name, path=directory or os.curdir)
        if hit:
            yield hit


def resolve_runtime_binary(rid, which_fn=shutil.which, realpath_fn=os.path.realpath,
                          path_env=None):
    """First PATH hit for rid as an absolute path (it is cached across cwds, like the
    runner's path.resolve); guarded names are scanned across PATH and basename-checked."""
    for name in RUNTIMES[rid].binaries:
        expected = _GUARDED_BINARIES.get(name)
        hits = _guarded_hits(name, which_fn, path_env) if expected else (which_fn(name),)
        for found in hits:
            if found and (expected is None or
                          os.path.basename(realpath_fn(found)) == expected):
                return os.path.abspath(found)
    return None


def cached_binary_usable(path, realpath_fn=os.path.realpath) -> bool:
    """A cached binary path may stand in for a failed lookup only when it is absolute and,
    for a guarded name, its realpath still has the expected basename (D-02/D-09)."""
    if not isinstance(path, str) or not os.path.isabs(path):
        return False
    expected = _GUARDED_BINARIES.get(os.path.basename(path))
    return expected is None or os.path.basename(realpath_fn(path)) == expected


def detect_installed_clis(which_fn=shutil.which, realpath_fn=os.path.realpath,
                          path_env=None) -> dict:
    """{runtime id: absolute path or None} for each RUNTIMES row."""
    return {
        rid: resolve_runtime_binary(rid, which_fn=which_fn, realpath_fn=realpath_fn,
                                    path_env=path_env)
        for rid in RUNTIMES
    }


# ids come from RUNTIMES, binaries are a row detail.
_RUNTIME_ENV_SIGNALS = tuple(
    (rid, var) for rid, row in RUNTIMES.items() for var, _label in row.host_signals
)

# Every variable runtime detection reads (D-14), plus host identity markers not tied to a
# specific runtime (AI_AGENT, CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_SSE_PORT, CODEX_SANDBOX),
# so a cross-AI child spawned by dispatch never mistakes itself for the host.
# The runner template's literal `scrubEnv` array is kept equal to this authoritative set.
HOST_SIGNAL_ENV_VARS = frozenset(
    {var for _rid, var in _RUNTIME_ENV_SIGNALS}
    | {var for row in RUNTIMES.values() for var in row.scrub_signals}
    | set(_GENERIC_HOST_MARKERS)
)


def detect_current_runtime(env: Mapping[str, object] | None = None) -> str:
    """Which CLI is hosting THIS process right now.

    Walks `_RUNTIME_ENV_SIGNALS` in the documented fixed order and returns the
    first label whose env var is truthy, or `"unknown"` when none match
    (D-04: never silently omitted). A present-but-empty value (e.g.
    `CLAUDECODE=""`) is treated as falsy/absent — implemented via a plain
    truthiness check (`if env.get(var):`, never a bare `var in env` presence
    check). That is a deliberate contract matching ordinary env-var
    conventions, not an accident of `if env.get(var):`'s default behavior.

    Unlike `detect_installed_clis`/`build_runtimes_snapshot`, this is never
    cached or TTL'd (D-01/D-03): which CLI hosts a process is fixed for that
    process's whole lifetime, cheap to recompute, and never needs
    cross-process persistence. Nested-subprocess env vars accumulate, so
    two signals may both be set; the function never claims to resolve "true
    immediate parent" beyond what the fixed order establishes (D-02/D-03).
    The fixed order is pi > opencode > cursor > codex > claude
    (16 D-01, amended by Phase 20 D-02).

    Signal verification is NOT uniform — never treat all six as equally
    confirmed (AGENTS.md certainty-labeling):

    - pi (`PI_CODING_AGENT`): source-inspected-only — confirmed in the
      installed `@earendil-works/pi-coding-agent` package's
      `dist/config.js`, not live-verified from a real pi session (16 D-03;
      live validation is Phase 22).
    - opencode (`OPENCODE`): live-verified (01.2 on opencode 1.x; Phase 20
      on v2.0.31 via a headless opencode run --standalone env dump, names only).
    - cursor (`CURSOR_AGENT`): live-verified (Phase 21) via a headless
      cursor-agent 2026.10.14-941492e session's env dump (names only) —
      TUI confirmation pending (an interactive session check).
    - codex (`CODEX_THREAD_ID`): live-verified (Phase 20) via a headless
      codex exec 0.162.1 session's env dump (names only) —
      TUI confirmation pending (an interactive session check).
    - codex (`CODEX_VERSION`): live-verified (Phase 20) via a headless
      codex exec 0.162.1 session's env dump (names only) —
      TUI confirmation pending (an interactive session check).
    - claude (`CLAUDECODE`): live-verified (01.2) via the process's own
      env dump.
    """
    effective: Mapping[str, object] = os.environ if env is None else env
    for label, var in _RUNTIME_ENV_SIGNALS:
        if effective.get(var):
            return label
    return "unknown"


def _list_argv(rid: str) -> tuple[str, ...]:
    """Model-list argv tail for a runtime that enumerates; empty when the row has none."""
    argv = RUNTIMES[rid].list_argv
    if argv is None:
        return ()
    return argv


class _RecordingRun:
    """Capture the last subprocess result so a failed listing can be described safely."""

    def __init__(self, run_fn):
        self.run_fn = run_fn
        self.last = None

    def __call__(self, *args, **kwargs):
        try:
            self.last = self.run_fn(*args, **kwargs)
        except Exception as exc:
            self.last = exc
            raise
        return self.last

    def describe(self) -> str:
        if isinstance(self.last, BaseException):
            if isinstance(self.last, subprocess.TimeoutExpired):
                return "timeout"
            return type(self.last).__name__
        rc = getattr(self.last, "returncode", 0)
        if rc:
            stderr = getattr(self.last, "stderr", None)
            first = stderr.splitlines()[0] if isinstance(stderr, str) and stderr.splitlines() \
                else ""
            first = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", first)
            first = secret_shapes.redact(first, "[redacted]")
            return f"exit {rc}: {first}"[:200]
        return "unparsable output"


def _host_version(binary: str, run_fn) -> str | None:
    """Read a sanitized version line without allowing a host command to stall detection."""
    try:
        result = run_fn([binary, "--version"], capture_output=True, text=True,
                        check=False, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    stdout = getattr(result, "stdout", None)
    if getattr(result, "returncode", 1) != 0 or not isinstance(stdout, str):
        return None
    for line in stdout.splitlines():
        line = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", line)
        line = secret_shapes.redact(line, "[redacted]").strip()
        if line:
            return line[:80]
    return None


def _listing_stdout(result) -> str | None:
    """Stdout of an exit-0 listing. A missing or non-zero returncode is a failure."""
    if getattr(result, "returncode", 1) != 0:
        return None
    stdout = getattr(result, "stdout", None)
    return stdout if isinstance(stdout, str) else None


def detect_opencode_models(binary: str, run_fn=subprocess.run, env=None) -> list | None:
    """Runs `<binary> models`; one model id per non-blank line. None on OSError,
    TimeoutExpired, or a non-zero exit. Exit 0 returns the lines, possibly []."""
    try:
        result = _run_opencode(run_fn, [binary, *_list_argv("opencode")], 15, env)
    except (OSError, subprocess.TimeoutExpired):
        return None
    stdout = _listing_stdout(result)
    if stdout is None:
        return None
    return [line.strip() for line in stdout.splitlines() if line.strip()]


_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_CURSOR_MODEL_LINE = re.compile(
    r"([A-Za-z0-9._-]+)(?: - .*| \((?:current|default|current, default)\))?"
)


def parse_cursor_models(stdout: str) -> list[str] | None:
    """Parse cursor-agent models output without raising.

    Returns [] for a recognized empty listing and None for unrecognized output. Model ids
    are ASCII tokens restricted to letters, digits, period, underscore, and hyphen. A
    nameless line (`auto (current, default)`) counts only after the `Available models`
    header, so a stray `Loading...` or `Error` is not read as a model id. The runner
    template's `parseCursorListingIds` applies the same rule.
    """
    models: list[str] = []
    unrecognized = False
    seen_header = False
    for raw in _ANSI_RE.sub("", stdout).splitlines():
        line = raw.strip()
        if line == "Available models":
            seen_header = True
            continue
        if not line or line.startswith("Tip:"):
            continue
        if line == "No models available for this account.":
            continue
        match = _CURSOR_MODEL_LINE.fullmatch(line)
        if match and (seen_header or " - " in line):
            models.append(match.group(1))
        else:
            unrecognized = True
    if models:
        return models
    return None if unrecognized else []


def detect_cursor_agent_models(binary: str, run_fn=subprocess.run) -> list[str] | None:
    """Run `<binary> models` and parse its header, id/name or flagged lines and Tip footer.

    Exit 1 (including authentication failure), launch errors, timeouts, and unrecognized
    output return None. Exit 0 with an empty-account notice returns []. The CLI may rewrite
    privacyCache in ~/.cursor/cli-config.json while listing.
    """
    try:
        result = run_fn([binary, *_list_argv("cursor")], capture_output=True, text=True,
                         check=False, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    stdout = _listing_stdout(result)
    if stdout is None:
        return None
    return parse_cursor_models(stdout)


def _codex_reasoning_modes(item: dict) -> list[str]:
    levels = item.get("supported_reasoning_levels")
    modes: list[str] = []
    if not isinstance(levels, list):
        return modes
    for level in levels:
        if not isinstance(level, dict):
            continue
        effort = level.get("effort")
        if not isinstance(effort, str) or not effort.strip() or effort in modes:
            continue
        modes.append(effort)
    return modes


def _parse_one_codex_debug_model(item, seen: set) -> dict | None:
    if not isinstance(item, dict):
        return None
    slug = item.get("slug")
    if not isinstance(slug, str) or not slug.strip() or item.get("visibility") != "list":
        return None
    if slug in seen:
        return None
    seen.add(slug)
    return {"id": slug, "reasoning_modes": _codex_reasoning_modes(item),
            "context_window": _exact_int(item.get("context_window")),
            "max_context_window": _exact_int(item.get("max_context_window"))}


def parse_codex_debug_models(stdout) -> list | None:
    """Parses the JSON stdout of `codex debug models` into
    `[{"id": <slug>, "reasoning_modes": [<effort>, ...]}, ...]`, one entry
    per listed model, in output order. Built from a real capture
    (codex-cli 0.147.0, resolved via PATH — a volta shim, i.e. a real
    executable, not an alias/function; see
    tests/fixtures/codex_debug_models.json). Only models whose
    `visibility` is exactly the string "list" are returned: the "hide"
    entries (gpt-reserve, codex-auto-review) read as internal/reserved
    slugs, not user-selectable models, and a MISSING `visibility` key
    counts as hidden too. `reasoning_modes` collects each
    `supported_reasoning_levels[].effort` value, in order, without
    duplicates. An unusable envelope returns None and never raises: a non-`str`
    input, invalid JSON, a non-dict top level, or a missing/non-list `models`.
    Inside a valid envelope, a bad item is skipped and an empty or all-hidden
    list is []. The function reads only
    `slug`, `visibility` and `supported_reasoning_levels[].effort` — the
    real payload is ~260KB, almost all of it `model_messages`/
    `base_instructions` prompt text that must never be copied."""
    if not isinstance(stdout, str):
        return None
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        return None
    parsed = []
    seen: set[str] = set()
    for item in data["models"]:
        record = _parse_one_codex_debug_model(item, seen)
        if record is not None:
            parsed.append(record)
    return parsed


def detect_codex_models(binary: str, run_fn=subprocess.run) -> list | None:
    """Runs `<binary> debug models` and keeps `visibility` "list" slugs. None on
    OSError, TimeoutExpired, a non-zero or missing returncode, or a None parse.
    A valid empty or all-hidden payload is []. Never raises."""
    try:
        result = run_fn([binary, *_list_argv("codex")], capture_output=True, text=True,
                        check=False, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    stdout = _listing_stdout(result)
    if stdout is None:
        return None
    return parse_codex_debug_models(stdout)


def _pi_reasoning_modes(item: dict) -> list[str]:
    """Mirror pi-ai getSupportedThinkingLevels; omit off because this feeds effort pins."""
    if not item.get("reasoning"):
        return []
    level_map = item.get("thinkingLevelMap")
    if not isinstance(level_map, dict):
        level_map = {}
    levels = ("minimal", "low", "medium", "high", "xhigh", "max")
    return [level for level in levels
            if (level not in level_map or level_map[level] is not None)
            and (level not in ("xhigh", "max") or level in level_map)]


def _exact_int(value) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _parse_one_pi_model(item, seen: set) -> dict | None:
    if not isinstance(item, dict):
        return None
    bare_id = item.get("id")
    provider = item.get("provider")
    if not isinstance(bare_id, str) or not bare_id.strip():
        return None
    if not isinstance(provider, str) or not provider.strip():
        return None
    full_id = f"{provider}/{bare_id}"
    if full_id in seen:
        return None
    seen.add(full_id)
    input_cap = item.get("input")
    image_input = isinstance(input_cap, list) and "image" in input_cap
    return {
        "id": full_id,
        "reasoning_modes": _pi_reasoning_modes(item),
        "image_input": image_input,
        "context_window": _exact_int(item.get("contextWindow")),
        "max_tokens": _exact_int(item.get("maxTokens")),
    }


_PI_JSON_BAD = object()


def _pi_json_line(line: str):
    """One JSON value, or ``_PI_JSON_BAD`` when the line is not JSON (22 D-04/R1).

    ValueError covers an integer past the conversion limit (a 5,000-digit maxTokens);
    RecursionError covers a deeply nested payload. A JSON null stays a value: only a
    parse error is the structured failure.
    """
    try:
        return json.loads(line)
    except (json.JSONDecodeError, ValueError, RecursionError):
        return _PI_JSON_BAD


def _pi_models_envelope(stdout: str):
    """The one ``get_available_models`` envelope, or None when the output is unusable.

    A blank line is ignored. A non-blank line that is not JSON, including an integer past
    the conversion limit, fails the whole listing (22 D-04/R1). A valid JSON event that is
    not the models response is allowed and does not count.
    """
    lines = [_pi_json_line(line.strip()) for line in stdout.splitlines() if line.strip()]
    if any(line is _PI_JSON_BAD for line in lines):
        return None
    envelopes = [line for line in lines
                 if isinstance(line, dict) and line.get("command") == "get_available_models"]
    if len(envelopes) != 1 or envelopes[0].get("success") is not True:
        return None
    data = envelopes[0].get("data")
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        return None
    return data["models"]


def parse_pi_models(stdout) -> list | None:
    """Parse pi RPC records; the envelope was re-checked on pi 1.3.0 with an empty scratch
    agent dir (22-RESEARCH Pitfall 3). Exactly one response is required; None is the structured
    error (the snapshot omits `models`, inventory reports `failed`). Invalid input/envelopes,
    a non-blank non-JSON line (22 D-04/R1), and an integer that escapes JSON parsing return
    None; blank lines and unrelated valid JSON events are ignored. Invalid model rows are
    skipped, the first duplicate provider/id wins, and an all-skipped listing returns [].
    Never raises."""
    if not isinstance(stdout, str):
        return None
    models_raw = _pi_models_envelope(stdout)
    if models_raw is None:
        return None
    parsed_models = []
    seen: set[str] = set()
    for item in models_raw:
        record = _parse_one_pi_model(item, seen)
        if record is not None:
            parsed_models.append(record)
    return parsed_models


def _listing_fields(rid, binary, run_fn, env=None) -> dict | None:
    """The snapshot fields one runtime's listing yields: `models`, plus `reasoning_modes`
    (codex, pi; only ids with a non-empty list), `image_input` (pi), and pi integer maps
    `context_window` and `max_tokens` (only ids with exact integers). None means the
    listing failed or the runtime has no lister (claude's ids come from the catalog)."""
    if rid in ("opencode", "cursor"):
        models = (detect_opencode_models(binary, run_fn=run_fn, env=env) if rid == "opencode"
                  else detect_cursor_agent_models(binary, run_fn=run_fn))
        return {"models": models} if isinstance(models, list) else None
    if rid not in ("codex", "pi"):
        return None
    listed = (detect_codex_models if rid == "codex" else detect_pi_models)(binary, run_fn=run_fn)
    if not isinstance(listed, list):
        return None
    fields = {"models": [item["id"] for item in listed],
              "reasoning_modes": {item["id"]: item["reasoning_modes"]
                                  for item in listed if item["reasoning_modes"]}}
    if rid == "codex":
        for key in ("context_window", "max_context_window"):
            values = {item["id"]: item[key] for item in listed if item[key] is not None}
            if values:
                fields[key] = values
    if rid == "pi":
        fields["image_input"] = {item["id"]: item["image_input"] for item in listed}
        fields["context_window"] = {item["id"]: item["context_window"] for item in listed
                                    if item["context_window"] is not None}
        fields["max_tokens"] = {item["id"]: item["max_tokens"] for item in listed
                                if item["max_tokens"] is not None}
    return fields


def list_runtime_models(rid, binary, run_fn=subprocess.run, env=None) -> list[str] | None:
    """Model ids for one runtime. None means the listing failed (or this runtime has no
    lister: claude's ids come from the catalog, never a listing); [] means it succeeded
    with nothing selectable. `env` locates opencode's private cwd (None: os.environ)."""
    fields = _listing_fields(rid, binary, run_fn, env)
    return fields["models"] if fields is not None else None


def detect_pi_models(binary: str, run_fn=subprocess.run) -> list | None:
    """Runs pi RPC `get_available_models` (shape verified live 2026-10-15, pi 1.2.0;
    not live-validated from a pi host, Phase 22). A non-zero exit, OSError,
    TimeoutExpired, or parser None -> None; a parsed listing (even empty) -> the list."""
    try:
        result = run_fn(
            [binary, *_list_argv("pi")],
            input=PI_RPC_REQUEST,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if getattr(result, "returncode", 1) != 0:
        return None
    return parse_pi_models(getattr(result, "stdout", None))


def _opencode_verbose_record(obj: dict, header: str) -> bool | None:
    provider_id = obj.get("providerID")
    model_id = obj.get("id")
    if not isinstance(provider_id, str) or not provider_id.strip():
        return None
    if not isinstance(model_id, str) or not model_id.strip():
        return None
    if f"{provider_id}/{model_id}" != header:
        return None
    capabilities = obj.get("capabilities")
    if not isinstance(capabilities, dict):
        return None
    input_cap = capabilities.get("input")
    if not isinstance(input_cap, dict):
        return None
    image = input_cap.get("image")
    return image if isinstance(image, bool) else None


def parse_opencode_verbose_image_input(stdout) -> dict:
    """Parses a models command's verbose output into a dict mapping
    header-line (provider/id format) to a bool (whether image is in the
    input capabilities). The output format is a repeated pattern of:
    header line (e.g., "fake/placeholder-model-1"), newline, 2-space-indented
    JSON object, newline.

    Records `result[header] = image` only when the decoded value has all of:
    - providerID and id are both non-blank str
    - f"{providerID}/{id}" == header (addresses review: mismatched header/
      id pairs are skipped, so a shifted or swapped stream can never
      attribute capability data to the wrong model)
    - capabilities is a dict whose input is a dict whose image is a bool

    Stops at the first undecodable JSON block; blocks that fail any check
    are silently skipped and parsing continues. Never raises. Returns {} on
    non-str input or if the first character is { (no header line)."""
    if not isinstance(stdout, str):
        return {}
    result = {}
    decoder = json.JSONDecoder()
    index = 0
    while index < len(stdout):
        # Skip whitespace
        while index < len(stdout) and stdout[index].isspace():
            index += 1
        if index >= len(stdout):
            break
        # Check for headerless JSON (format changed)
        if stdout[index] == "{":
            break
        # Read header line
        line_end = stdout.find("\n", index)
        if line_end == -1:
            break
        header = stdout[index:line_end].strip()
        if not header:
            break
        index = line_end + 1
        # Skip whitespace after header
        while index < len(stdout) and stdout[index].isspace():
            index += 1
        if index >= len(stdout):
            break
        # Decode JSON
        try:
            obj, end_index = decoder.raw_decode(stdout, index)
            index = end_index
        except ValueError:
            # Malformed JSON; stop parsing
            break
        if not isinstance(obj, dict):
            continue
        image = _opencode_verbose_record(obj, header)
        if image is not None:
            result[header] = image
    return result


# 17 D-24: a runtime 2.x release replaced `models --verbose` with a v2 HTTP API; the image
# source is version-gated so older installs keep the verbose path.
OPENCODE_API_MIN_MAJOR = 2
OPENCODE_API_IMAGE_SOURCE = "opencode-api"
_OPENCODE_PROBE_DEADLINE_S = 15
_OPENCODE_503_TRIES = 6
_OPENCODE_503_PAUSE_S = 2.0
_OPENCODE_REQUEST_DEADLINE_S = _OPENCODE_PROBE_DEADLINE_S
_opencode_sleep = time.sleep
_opencode_clock = time.monotonic
_OPENCODE_BANNER_MAX_LINES = 50
# The probe talks to its own loopback server only: never through an http_proxy, which would
# receive the Basic-auth password (17-REVIEW C-WR-01).
_LOOPBACK_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
# The default `urlopen_fn` for the loopback probe: never routed through http_proxy.
LOOPBACK_URLOPEN = _LOOPBACK_OPENER.open
# fullmatch on stripped stdout, so a model listing (e.g. "fake/placeholder-model-1") can
# never read as a version string.
_OPENCODE_VERSION_RE = re.compile(r"(?:opencode\s+)?v?(\d+)\.\d+\.\d+\S*")


def opencode_major_version(binary: str, run_fn=subprocess.run, env=None) -> int | None:
    """Returns the opencode major version parsed from `<binary> --version`
    (e.g. "opencode v2.0.29" -> 2), or None on any failure: an OSError or
    subprocess.TimeoutExpired, a non-zero `returncode` (via `getattr(..., 1)`), a
    non-str stdout, or stdout that does not fully match the version pattern. Like
    every detector here, it never raises."""
    try:
        result = _run_opencode(run_fn, [binary, "--version"], 10, env)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if getattr(result, "returncode", 1) != 0:
        return None
    stdout = getattr(result, "stdout", None)
    if not isinstance(stdout, str):
        return None
    match = _OPENCODE_VERSION_RE.fullmatch(stdout.strip())
    return int(match.group(1)) if match else None


def parse_opencode_api_models(payload) -> dict:
    """Parses a decoded `GET /api/model` body (`{"location": ..., "data":
    [Model.Info, ...]}`) into `{"providerID/id": "image" in input}`. Strict shape
    checks (17 T-17-04): items with a blank providerID/id, a non-dict `capabilities`
    or a non-list `capabilities.input` are skipped, never guessed. Returns {} for a
    non-dict payload or a payload whose `data` is not a list. Never raises."""
    if not isinstance(payload, dict):
        return {}
    data = payload.get("data")
    if not isinstance(data, list):
        return {}
    result = {}
    for item in data:
        if not isinstance(item, dict):
            continue
        provider_id = item.get("providerID")
        model_id = item.get("id")
        if not isinstance(provider_id, str) or not provider_id.strip():
            continue
        if not isinstance(model_id, str) or not model_id.strip():
            continue
        capabilities = item.get("capabilities")
        if not isinstance(capabilities, dict):
            continue
        input_caps = capabilities.get("input")
        if not isinstance(input_caps, list):
            continue
        result[f"{provider_id}/{model_id}"] = "image" in input_caps
    return result


def _exact_positive_int(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def parse_opencode_api_records(payload) -> dict:
    """Parse per-model listing facts from a decoded `/api/model` response."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        return {}
    result = {}
    for item in payload["data"]:
        if not isinstance(item, dict):
            continue
        provider_id, model_id = item.get("providerID"), item.get("id")
        if not isinstance(provider_id, str) or not provider_id.strip():
            continue
        if not isinstance(model_id, str) or not model_id.strip():
            continue
        variants = item.get("variants")
        efforts = [variant["id"] for variant in variants
                   if isinstance(variant, dict) and isinstance(variant.get("id"), str)] \
            if isinstance(variants, list) else []
        limits = item.get("limit")
        limit = {key: _exact_positive_int(limits.get(key)) for key in
                 ("context", "input", "output")} if isinstance(limits, dict) else {
                     "context": None, "input": None, "output": None}
        enabled = item.get("enabled")
        status = item.get("status")
        cost = item.get("cost")
        result[f"{provider_id}/{model_id}"] = {
            "efforts": efforts, "limit": limit,
            "enabled": enabled if isinstance(enabled, bool) else None,
            "status": status if isinstance(status, str) else None,
            "cost": cost if isinstance(cost, list) else [],
        }
    return result


def parse_opencode_api_payload(payload) -> dict:
    return {"image": parse_opencode_api_models(payload),
            "records": parse_opencode_api_records(payload)}


def _read_opencode_banner(stream) -> tuple:
    """Reads at most _OPENCODE_BANNER_MAX_LINES lines from `stream` (the probe
    server's stdout) and returns (port, token), either None when not found. Stops on
    EOF ("") or once both are found."""
    port = None
    token = None
    for _ in range(_OPENCODE_BANNER_MAX_LINES):
        line = stream.readline()
        if line == "":
            break
        if port is None:
            port_match = re.search(r"server listening on http://127\.0\.0\.1:(\d+)", line)
            if port_match:
                port = port_match.group(1)
        if token is None and line.startswith("server password "):
            token = line[len("server password "):].strip()
        if port is not None and token is not None:
            break
    return port, token


# Both spellings opencode has used for the project-config opt-out (NF-2).
_OPENCODE_PROJECT_CONFIG_OFF = ("OPENCODE_DISABLE_PROJECT_CONFIG",
                                "OPENCODE_CONFIG_PROJECT_DISABLE")
# A caller's server password suppresses the one-time password line (C-WR-02, NF-3).
_OPENCODE_PASSWORD_VARS = frozenset({"OPENCODE_SERVER_PASSWORD", "OPENCODE_PASSWORD"})
_PRIVATE_DIR_PREFIX = "ai-kit-opencode-probe-"


def _probe_env() -> dict:
    """The env of every opencode subprocess: never project config from the cwd or its
    ancestors (a planted opencode.json could run MCP commands, C-CR-01) under either
    opt-out name, overriding any inherited value, and never a caller's server password."""
    env = {k: v for k, v in os.environ.items() if k not in _OPENCODE_PASSWORD_VARS}
    env.update(dict.fromkeys(_OPENCODE_PROJECT_CONFIG_OFF, "1"))
    return env


def _private_dir(env=None) -> str:
    """A fresh 0700 dir under ai-kit's user-owned cache, so no ancestor is a shared,
    world-writable temp root another user could plant opencode.json in (NF-2). tempfile
    is only the fallback, also when the cache base is relative (no HOME) and would land
    in the caller's cwd. `env` is the caller's env (None: os.environ)."""
    base = cache_base(dict(os.environ if env is None else env))
    if os.path.isabs(base):
        try:
            os.makedirs(base, mode=0o700, exist_ok=True)
            return tempfile.mkdtemp(prefix=_PRIVATE_DIR_PREFIX, dir=base)
        except OSError:
            pass
    return tempfile.mkdtemp(prefix=_PRIVATE_DIR_PREFIX)


@contextlib.contextmanager
def _opencode_private_dir(env=None):
    """The private cwd of one opencode subprocess, removed afterwards: opencode loads
    opencode.json from its cwd and every ancestor (NF-1)."""
    path = _private_dir(env)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _run_opencode(run_fn, argv: list, timeout: int, env=None):
    """`run_fn(argv, ...)` from a private cwd with `_probe_env()` -- the one path every
    non-server opencode subprocess takes (NF-1)."""
    with _opencode_private_dir(env) as cwd:
        return run_fn(argv, capture_output=True, text=True, check=False, timeout=timeout,
                      cwd=cwd, env=_probe_env())


def _signal_server(proc, sig) -> None:
    """Signals the probe server's whole process group (it runs in its own session), so a
    launcher shim or an MCP child cannot outlive it (C-WR-03); plain terminate/kill where
    process groups do not exist."""
    with contextlib.suppress(OSError):
        killpg = getattr(os, "killpg", None)
        pid = getattr(proc, "pid", None)
        if killpg is not None and isinstance(pid, int):
            killpg(pid, sig)
        elif sig == signal.SIGTERM:
            proc.terminate()
        else:
            proc.kill()


def run_in_own_group(argv, *, timeout, capture_output=False, check=False,
                     **kwargs: Any) -> subprocess.CompletedProcess:
    """`subprocess.run` for a short node child, but the child leads its own session and, on a
    timeout or any other error, its whole process group is killed. A launcher shim that runs
    itself again (Volta's `node` under a HOME without its toolchain) forks a chain inside that
    group; `subprocess.run` would kill only the first link and leave the chain forking."""
    if capture_output:
        kwargs["stdout"] = kwargs["stderr"] = subprocess.PIPE
    data = kwargs.pop("input", None)  # subprocess.run's input: fed through a stdin pipe
    if data is not None:
        kwargs["stdin"] = subprocess.PIPE
    with subprocess.Popen(argv, start_new_session=True, **kwargs) as proc:
        finished = False
        try:
            stdout, stderr = proc.communicate(input=data, timeout=timeout)
            finished = True
        finally:
            if not finished:  # the leader is not reaped yet, so its group id is still ours
                _signal_server(proc, _SIGKILL)
    result = subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)
    if check:
        result.check_returncode()
    return result


_real_run = subprocess.run  # captured at import, so a test's mock.patch never compares equal


def bounded_run(run_fn):
    """The real `subprocess.run`, bare or inside a functools.partial, becomes run_in_own_group;
    any other run_fn is a test seam."""
    if isinstance(run_fn, functools.partial) and run_fn.func is _real_run:
        return functools.partial(run_in_own_group, *run_fn.args, **run_fn.keywords)
    return run_in_own_group if run_fn is _real_run else run_fn


_SIGKILL = getattr(signal, "SIGKILL", signal.SIGTERM)


@contextlib.contextmanager
def _sigterm_unwinds():
    """While the probe runs, SIGTERM raises SystemExit so the `finally` below still stops
    the server when a caller times this process out with SIGTERM (B-WR-05)."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def _raise(signum, _frame):
        raise SystemExit(128 + signum)

    previous = signal.signal(signal.SIGTERM, _raise)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


# _stop_server's worst case; catalog_adapter's SIGTERM grace must outlast it (B-WR-05).
_STOP_TERM_WAIT_S = 5
_STOP_KILL_WAIT_S = 2  # SIGKILL cannot be ignored: only reaping is left


def _stop_server(proc) -> None:
    _signal_server(proc, signal.SIGTERM)
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(timeout=_STOP_TERM_WAIT_S)
    _signal_server(proc, _SIGKILL)  # stragglers in the group; ESRCH when none is left
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(timeout=_STOP_KILL_WAIT_S)
    with contextlib.suppress(OSError, AttributeError):
        proc.stdout.close()


def probe_opencode_api(binary: str,
                       popen_fn: Callable[..., Any] = subprocess.Popen,
                       urlopen_fn: Callable[..., Any] = LOOPBACK_URLOPEN,
                       env=None) -> dict:
    """Starts a private `opencode serve --hostname 127.0.0.1 --port 0`, reads the
    printed loopback port and one-time password from its stdout, and calls
    `GET http://127.0.0.1:<port>/api/model` with HTTP basic auth `opencode:<password>`
    (17 D-24/D-32). Returns image capability and full model records; any failure returns {}.

    The server runs in its own session from `_opencode_private_dir()` with
    `_probe_env()`: opencode loads opencode.json from its cwd and every ancestor, and can
    execute MCP commands declared there. Only the process
    group this function started is ever signalled -- a user's long-running
    `opencode serve --service` is never touched. The request bypasses proxies. The
    password stays in a local variable and never enters a return value, an exception
    message or any output (17 T-17-01). A daemon threading.Timer kills a silent server
    so `readline` cannot block forever; the `finally` block always stops the server
    group (SIGTERM -> wait -> SIGKILL). opencode writes its own state (db, log) in its
    XDG data dir, never config. opencode 1.x must not reach this (see
    opencode_image_input_with_source)."""
    with _opencode_private_dir(env) as probe_dir, _sigterm_unwinds():
        return _probe_from(
            binary, probe_dir, popen_fn, urlopen_fn, parse=parse_opencode_api_payload)


def probe_opencode_api_image_input(binary: str,
                                   popen_fn: Callable[..., Any] = subprocess.Popen,
                                   urlopen_fn: Callable[..., Any] = LOOPBACK_URLOPEN,
                                   env=None) -> dict:
    """Image-only wrapper for older callers. Thin wrapper of probe_opencode_api (35)."""
    return probe_opencode_api(binary, popen_fn, urlopen_fn, env).get("image", {})


def _probe_from(binary, probe_dir, popen_fn, urlopen_fn,
                parse=parse_opencode_api_models) -> dict:
    try:
        proc = popen_fn([binary, "serve", "--hostname", "127.0.0.1", "--port", "0"],
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                        cwd=probe_dir, env=_probe_env(), start_new_session=True)
    except OSError:
        return {}
    timer = threading.Timer(_OPENCODE_PROBE_DEADLINE_S, _signal_server, (proc, _SIGKILL))
    timer.daemon = True
    try:
        start = _opencode_clock()
        timer.start()
        port, token = _read_opencode_banner(proc.stdout)
        if port is None or token is None:
            return {}
        request = urllib.request.Request(f"http://127.0.0.1:{port}/api/model")
        # Unredirected: a redirect never carries the password to another host.
        request.add_unredirected_header(
            "Authorization", "Basic " + base64.b64encode(f"opencode:{token}".encode()).decode())
        body = _opencode_request_body(request, urlopen_fn, start)
        return parse(json.loads(body)) if body is not None else {}
    except (OSError, subprocess.TimeoutExpired, urllib.error.URLError,
            http.client.HTTPException, ValueError):
        return {}
    finally:
        timer.cancel()
        _stop_server(proc)


def _opencode_request_body(request, urlopen_fn, start):
    for attempt in range(_OPENCODE_503_TRIES):
        remaining = _OPENCODE_REQUEST_DEADLINE_S - (_opencode_clock() - start)
        if remaining <= 0:
            return None
        try:
            with urlopen_fn(request, timeout=min(10, remaining)) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code != 503 or attempt == _OPENCODE_503_TRIES - 1:
                raise
            remaining = _OPENCODE_REQUEST_DEADLINE_S - (_opencode_clock() - start)
            if remaining <= _OPENCODE_503_PAUSE_S:
                return None
            _opencode_sleep(_OPENCODE_503_PAUSE_S)
    return None


def opencode_image_input_with_source(binary: str, run_fn=subprocess.run,
                                     popen_fn: Callable[..., Any] = subprocess.Popen,
                                     urlopen_fn: Callable[..., Any] = LOOPBACK_URLOPEN,
                                     env=None) -> tuple:
    """Version-gated image-capability detection for opencode. Returns
    `(map, source)` where source is OPENCODE_API_IMAGE_SOURCE ("opencode-api", the
    v2 `GET /api/model` probe) on opencode >= 2, or "opencode" (the
    `opencode models --verbose` parser) on 1.x. A `--version` output that does not
    fully match the version pattern counts as unknown and takes the 1.x verbose
    path, unchanged. The probe is called by its module-level name so tests can patch
    it."""
    major = opencode_major_version(binary, run_fn=run_fn, env=env)
    if major is not None and major >= OPENCODE_API_MIN_MAJOR:
        return probe_opencode_api_image_input(binary, popen_fn=popen_fn,
                                              urlopen_fn=urlopen_fn, env=env), \
            OPENCODE_API_IMAGE_SOURCE
    return detect_opencode_verbose_image_input(binary, run_fn=run_fn, env=env), "opencode"


def detect_opencode_verbose_image_input(binary: str, run_fn=subprocess.run, env=None) -> dict:
    """Runs `<binary> models --verbose` and parses the output via
    `parse_opencode_verbose_image_input`, returning a dict mapping model
    id/header to a bool. A non-zero exit is a FAILURE, not a success with
    stale/partial output: the result's `returncode` must be exactly 0; a
    `run_fn` stub returning None or an object without a `returncode`
    attribute yields {}. Like every parser, any failure (OSError,
    subprocess.TimeoutExpired, invalid JSON, unexpected shape) degrades to
    {} and never raises."""
    try:
        result = _run_opencode(run_fn, [binary, "models", "--verbose"], 15, env)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if getattr(result, "returncode", 1) != 0:
        return {}
    return parse_opencode_verbose_image_input(getattr(result, "stdout", None))


def group_models_by_family(models: list) -> dict:
    """Collapses tier/effort/mode variants of the same base model into one
    group, e.g. ["placeholder-model-5-high", "placeholder-model-5-high-fast",
    "placeholder-model-5-low"] -> {"placeholder-model-5": [...three ids...]}. Strips
    only a TRAILING run of tokens from `_MODEL_TIER_SUFFIXES` (hyphen-
    joined) off the end of each id — an id with no such trailing run
    becomes its own family unchanged (e.g. "auto", "placeholder-model-25"). This
    is a best-effort heuristic over a live-fetched, presumably-current
    catalog — it does not know which family is "newest" or "best" for
    any purpose; that judgment belongs to whoever (or whatever, e.g. a
    wizard doing live research on an unfamiliar name) is choosing among
    the returned families, not to this function. Preserves each model's
    original relative order within its group and preserves the order
    families are first seen in `models`."""
    groups = {}
    for model in models:
        parts = model.split("-")
        cut = len(parts)
        while cut > 1 and parts[cut - 1] in _MODEL_TIER_SUFFIXES:
            cut -= 1
        family = "-".join(parts[:cut]) or model
        groups.setdefault(family, []).append(model)
    return groups


def runtimes_schema_is_current(data) -> bool:
    """16 D-12: True only when `data` is a dict whose `schema_version` is a non-bool int
    >= RUNTIMES_SCHEMA_VERSION. Everything else (None, non-dict, missing key, a bool,
    a string, an older version) is False -- a missing or older version counts as stale
    whatever the TTL says. Never raises, never mutates its input."""
    if not isinstance(data, dict):
        return False
    version = data.get("schema_version")
    return isinstance(version, int) and not isinstance(version, bool) \
        and version >= RUNTIMES_SCHEMA_VERSION


def _catalog_meta(raw) -> dict:
    """Copy of a catalog `_meta` dict, or {}. Never raises."""
    if not isinstance(raw, dict):
        return {}
    meta = raw.get("_meta")
    return dict(meta) if isinstance(meta, dict) else {}


def claude_runtime_fields(catalog_raw) -> dict:
    """16 D-04 hybrid claude model sourcing: `aliases` is what Claude Code's `--model`
    resolves (see CLAUDE_MODEL_ALIASES); `models` holds full ids taken from
    model-catalog.json's recorded `anthropic_model_ids` when available
    (`models_source: "catalog"`, plus `models_as_of` when the record carries a date), or the
    dated in-code fallback otherwise (`models_source: "dated-fallback"`). Confidence labeling
    per 16 D-04: the fallback is visibly labeled as dated, never presented as a live list.
    Nothing is executed here -- claude has no list-models command, and 16 D-07 forbids
    running the alias-wrapped binary (16 D-07). Never raises: any malformed catalog shape
    (None, non-dict `_meta`, non-list or junk-filled `anthropic_model_ids`) degrades to the
    dated fallback or a filtered subset, never an exception. Aliases stay OUT of `models` so
    catalog discovery (which walks every `models` array) never tries to match a bare alias
    against models.dev or mint a bogus `anthropic/opus`-style key."""
    meta = _catalog_meta(catalog_raw)
    raw_ids = meta.get("anthropic_model_ids")
    ids: list = []
    if isinstance(raw_ids, list):
        seen = set()
        for item in raw_ids:
            if not isinstance(item, str) or not item.strip() or item in seen:
                continue
            seen.add(item)
            ids.append(item)
    if ids:
        fields = {"aliases": list(CLAUDE_MODEL_ALIASES), "models": ids,
                  "models_source": "catalog"}
        as_of = meta.get("anthropic_model_ids_as_of")
        if isinstance(as_of, str) and as_of.strip():
            fields["models_as_of"] = as_of
        return fields
    return {"aliases": list(CLAUDE_MODEL_ALIASES), "models": list(CLAUDE_FALLBACK_MODEL_IDS),
            "models_source": "dated-fallback", "models_as_of": CLAUDE_FALLBACK_AS_OF}


def _snapshot_node(which_fn) -> dict:
    """Display-only node presence. Dispatch resolves node live (D-13)."""
    path = which_fn("node")
    record = {"installed": bool(path)}
    if path:
        record["path"] = path
    return record


class OpencodeSeams(NamedTuple):
    """How the opencode 2.x image probe spawns, and the env whose cache holds every opencode
    subprocess's private cwd (None: os.environ)."""
    popen_fn: Callable[..., Any] = subprocess.Popen
    urlopen_fn: Callable[..., Any] = LOOPBACK_URLOPEN
    env: Mapping[str, str] | None = None


_DEFAULT_OPENCODE_SEAMS = OpencodeSeams()
_EXTRA_RUNTIME_RX = re.compile(r"[a-z][a-z0-9-]{0,30}")


def detect_unlisted_runtimes(ids, which_fn=shutil.which) -> dict:
    """Report valid user-named runtime ids outside RUNTIMES without executing them."""
    result = {}
    for rid in ids:
        if (not isinstance(rid, str) or not _EXTRA_RUNTIME_RX.fullmatch(rid)
                or rid in RUNTIMES or rid in REMOVED_RUNTIMES):
            continue
        path = which_fn(rid)
        result[rid] = ({"installed": True, "path": path, "listing": "none",
                        "note": "installed, no listing"} if path else {"installed": False})
    return result


def _opencode_fields(binpath, run_fn, opencode) -> dict:
    major = opencode_major_version(binpath, run_fn=run_fn, env=opencode.env)
    if major is not None and major >= OPENCODE_API_MIN_MAJOR:
        facts = probe_opencode_api(binpath, opencode.popen_fn, opencode.urlopen_fn, opencode.env)
        fields = {}
        image = facts.get("image")
        if image:
            fields["image_input"] = image
            fields["image_input_source"] = OPENCODE_API_IMAGE_SOURCE
        else:
            fields["image_input_probe"] = "failed"
        records = facts.get("records")
        if records:
            fields["model_records"] = records
        return fields
    image = detect_opencode_verbose_image_input(binpath, run_fn=run_fn, env=opencode.env)
    return {"image_input": image, "image_input_source": "opencode"} if image else {}


def build_runtimes_snapshot(which_fn=shutil.which, run_fn=subprocess.run, catalog_fn=None,
                            opencode: OpencodeSeams = _DEFAULT_OPENCODE_SEAMS,
                            path_env=None) -> dict:
    """{"schema_version": RUNTIMES_SCHEMA_VERSION, "clis": {name: {"installed": bool,
    "path"?: str, "real_path"?: str, "models"?: [str],
    "reasoning_modes"?: {model_id: [effort, ...]},
    "aliases"?: [str], "models_source"?: str, "models_as_of"?: str, "image_input"?: {id: bool},
    "image_input_source"?: str, "image_input_probe"?: "failed",
    "context_window"?: {id: int}, "max_tokens"?: {id: int}}}}.
    `models` is set only when a listing succeeded, an empty list included, so a missing
    key means the listing failed (opencode, cursor, codex, pi); claude's models come from
    the 16 D-04 hybrid (aliases + full ids); `reasoning_modes` maps each enumerated model id
    to CLI-reported effort/thinking levels (codex/pi), only for ids with a non-empty list;
    `image_input` (pi/opencode) maps model id to bool. `catalog_fn` (claude only) is optional
    zero-argument callable returning the parsed model-catalog.json or None -- injected rather
    than imported so the function stays pure and tests stay hermetic; it is called ONLY when
    claude is installed (claude is never executed, 16 D-07). Pure function -- the caller
    (this module's CLI entrypoint) decides whether/where to persist this via
    cache_write_json. `opencode` reaches the opencode 2.x probe, so a caller that fakes
    `run_fn` can fake the private server too, and names the env for the private cwd. `path_env`
    replaces os.environ["PATH"] for the guarded-name PATH scan."""
    installed = detect_installed_clis(which_fn=which_fn, path_env=path_env)
    snapshot = {"schema_version": RUNTIMES_SCHEMA_VERSION, "clis": {}}
    for cli, binpath in installed.items():
        if not binpath:
            snapshot["clis"][cli] = {"installed": False}
            continue
        # Informational only; consumers rely on schema v6 fields.
        entry = {"installed": True, "path": binpath, "real_path": os.path.realpath(binpath)}
        if cli in ("opencode", "cursor", "codex", "pi"):
            rec = _RecordingRun(run_fn)
            fields = _listing_fields(cli, binpath, rec, opencode.env)
            command = " ".join([os.path.basename(binpath), *_list_argv(cli)])
            if cli == "pi":
                command += " (rpc get_available_models)"
            entry["listed_from"] = {
                "command": command,
                "version": _host_version(binpath, run_fn),
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            if fields is not None:
                entry.update(fields)
                entry["listing"] = "ok"
            else:
                entry["listing"] = "failed"
                entry["listing_error"] = rec.describe()
        else:
            entry["listing"] = "none"
        if cli == "opencode":
            entry.update(_opencode_fields(binpath, run_fn, opencode))
        elif cli == "claude":
            # 16 D-04: hybrid alias + catalog-id sourcing; never calls run_fn (claude is
            # never executed) and never calls catalog_fn unless claude is installed (the
            # `if not binpath` branch above already continued first).
            entry.update(claude_runtime_fields(catalog_fn() if catalog_fn is not None else None))
        snapshot["clis"][cli] = entry
    snapshot["node"] = _snapshot_node(which_fn)
    return snapshot


def claude_runtime_is_current(runtimes_data, catalog_fn=None) -> bool:
    """16 D-04/D-12 freshness edge (review cycle 1): runtimes.json's claude ids are DERIVED
    from model-catalog.json's `_meta`, so the catalog is an input of the runtimes cache -- a
    catalog change to the recorded anthropic ids or their as-of date makes the cached claude
    portion stale even while the file's TTL and schema are still fresh. Returns True only
    when the stored `clis.claude` entry (installed) matches what
    `claude_runtime_fields(catalog_fn())` yields for `aliases`/`models`/`models_source`/
    `models_as_of`. An unchanged catalog is always current -- including "no recorded ids" vs
    a stored dated fallback -- so the edge never loops. Everything the TTL and schema checks
    already own (a non-dict runtimes payload, a missing/uninstalled claude entry) is True
    without ever calling `catalog_fn`; never raises."""
    if not isinstance(runtimes_data, dict):
        return True
    clis = runtimes_data.get("clis")
    if not isinstance(clis, dict):
        return True
    stored = clis.get("claude")
    if not isinstance(stored, dict) or not stored.get("installed"):
        return True
    expected = claude_runtime_fields(catalog_fn() if catalog_fn is not None else None)
    return all(stored.get(k) == expected.get(k)
               for k in ("aliases", "models", "models_source", "models_as_of"))


def detect_tool_availability(which_fn=shutil.which) -> dict:
    """Deterministic presence check for the token-efficient tooling AGENTS-TOOLING.md
    recommends. codebase-memory-mcp is binary presence only; its per-host MCP registration is
    cbm_registration."""
    return {name: which_fn(name) is not None
            for name in ("rg", "sd", "bat", "eza", "fd", "codebase-memory-mcp")}


def resolve_agents_tooling_path(env=None) -> str | None:
    """Machine-level file, not project-level -- never hardcode one user's absolute path.
    AGENTS_TOOLING_PATH env override wins IF it actually exists on disk; else the conventional
    ~/.agents/AGENTS-TOOLING.md location if it exists; else None (the caller omits tooling
    guidance entirely, same never-guess principle as `cbm_registration`). The
    override is validated, not trusted blindly -- a stale/misconfigured env var must never put
    an unverified path into a dispatch prompt."""
    env = env if env is not None else os.environ
    override = env.get("AGENTS_TOOLING_PATH")
    if override:
        return override if os.path.isfile(override) else None
    candidate = os.path.join(env.get("HOME", ""), ".agents", "AGENTS-TOOLING.md")
    return candidate if os.path.isfile(candidate) else None


# codebase-memory-mcp (SPEC R3, D-05): a read-only registration reader per host, and one index
# refresh call. Detection never writes a host config and never runs the tool's installer.
CBM_NAME = "codebase-memory-mcp"
# A first full index of a large repository takes seconds to a minute (4.2 s on the owner's machine).
CBM_INDEX_TIMEOUT_SECONDS = 120
# The top-level key that holds MCP servers in each host's config, as codebase-memory-mcp 0.12.1's
# installer writes it. pi has no key: its installer writes an extension file (None). tools/ never
# imports skills/, so the doctor keeps its own copy of this table (Plan 07); keep the two equal.
CBM_REGISTRATION_KEYS: dict[str, str | None] = {
    "claude": "mcpServers",
    "opencode": "mcp",
    "cursor": "mcpServers",
    "copilot": "mcpServers",
    "codex": "mcp_servers",
    "pi": None,
}


class CbmRegistration(NamedTuple):
    registered: bool | None  # None: unknown (no reader, or a config that cannot be read)
    detail: str


def _cbm_config_paths(runtime: str, env) -> list[str]:
    """Registration files for one runtime, lowest precedence first; relative paths are dropped."""
    home = env.get("HOME", "")
    # shortcut: user-level files only; per-project overrides (Claude's projects map, opencode
    # project files) are not read; read them when a lane reports a mismatch
    if runtime == "claude":
        # per Claude Code's CLAUDE_CONFIG_DIR documentation (not live-checked on this machine):
        # the global config moves to $CLAUDE_CONFIG_DIR/.claude.json; a relative base is dropped
        paths = [os.path.join(env.get("CLAUDE_CONFIG_DIR") or home, ".claude.json")]
    elif runtime == "opencode":
        paths = jsonc_read.opencode_user_config_paths(env)
        paths.append(env.get("OPENCODE_CONFIG", ""))
    elif runtime == "cursor":
        paths = [os.path.join(home, ".cursor", "mcp.json")]
    elif runtime == "copilot":
        copilot_home = env.get("COPILOT_HOME") or os.path.join(home, ".copilot")
        paths = [os.path.join(copilot_home, "mcp-config.json")]
    elif runtime == "codex":
        codex_home = env.get("CODEX_HOME") or os.path.join(home, ".codex")
        paths = [os.path.join(codex_home, "config.toml")]
    elif runtime == "pi":
        pi_home = env.get("PI_CODING_AGENT_DIR") or os.path.join(home, ".pi", "agent")
        paths = [os.path.join(pi_home, "extensions", "cbmem.ts")]
    else:
        paths = []
    return [path for path in paths if os.path.isabs(path)]


def _cbm_read_config(path: str):
    """The config parsed as data, or None when it cannot be read or parsed. Only the parsed
    value leaves this function, never the text: the file may hold API keys."""
    try:
        with open(path, "rb") as handle:
            text = handle.read().decode("utf-8")
        if path.endswith(".toml"):
            return tomllib.loads(text) if tomllib is not None else None
        return json.loads(jsonc_read.strip_trailing_commas(jsonc_read.strip_jsonc_comments(text)))
    except (OSError, ValueError, RecursionError):
        return None


def _cbm_entry(data, key: str) -> tuple[str, dict | None]:
    """("ok", entry) for the codebase-memory-mcp table under `key`, else ("no entry" or
    "unknown", None): a servers key or an entry that is not a table is unknown."""
    if not isinstance(data, dict):
        return "unknown", None
    servers = data.get(key)
    if servers is None:
        return "no entry", None
    if not isinstance(servers, dict):
        return "unknown", None
    entry = servers.get(CBM_NAME)
    if entry is None:
        return "no entry", None
    if not isinstance(entry, dict):
        return "unknown", None
    return "ok", entry


def _cbm_entry_state(path: str, key: str) -> str:
    """"no file", "no entry", "registered", "disabled" or "unknown" for one config file."""
    if not os.path.exists(path):
        return "no file"
    state, entry = _cbm_entry(_cbm_read_config(path), key)
    if entry is None:
        return state
    # both spellings occur in MCP client configs; opencode uses `enabled`
    if entry.get("enabled") is False or entry.get("disabled") is True:
        return "disabled"
    return "registered"


def _cbm_pi(path: str) -> CbmRegistration:
    # inferred: the installer-chosen extension file name, not a documented contract (AGENTS.md)
    if os.path.isfile(path):
        return CbmRegistration(
            True, f"inferred: extension file {path} exists "
                  "(installer-chosen name, not a documented contract)")
    return CbmRegistration(False, f"not registered (checked {path})")


def _cbm_decide(paths: list[str], key: str) -> CbmRegistration:
    """The highest-precedence file that holds the entry or cannot be read decides."""
    decided = None
    for path in paths:
        state = _cbm_entry_state(path, key)
        if state in ("registered", "disabled", "unknown"):
            decided = (state, path)
    if decided is None:
        return CbmRegistration(False, f"not registered (checked {', '.join(paths)})")
    state, path = decided
    if state == "registered":
        return CbmRegistration(True, f"configured in {path}")
    if state == "disabled":
        return CbmRegistration(False, f"disabled in {path}")
    return CbmRegistration(None, f"unreadable or malformed: {path}")


def cbm_registration(cli: str, env=None) -> CbmRegistration:
    """Whether codebase-memory-mcp is configured for one host, read from that host's config as
    data. Never writes, never starts a subprocess. An absent file or entry is not registered, a
    disabled entry is not registered, and an unreadable or malformed file is unknown."""
    env = os.environ if env is None else env
    runtime = runtime_id(cli)
    if runtime not in CBM_REGISTRATION_KEYS:
        return CbmRegistration(None, f"no registration reader for {runtime}")
    paths = _cbm_config_paths(runtime, env)
    if not paths:
        return CbmRegistration(None, f"no registration file location for {runtime}")
    key = CBM_REGISTRATION_KEYS[runtime]
    if key is None:
        return _cbm_pi(paths[0])
    return _cbm_decide(paths, key)


def check_cbm_registered(cli: str, env=None) -> bool:
    """True only when cbm_registration reads the entry as registered."""
    return cbm_registration(cli, env).registered is True


def run_cbm_index(target_dir: str, run_fn=subprocess.run) -> bool:
    """Refresh the target's index with one index_repository call (decision Q4). Not a read-only
    check: it writes the tool's own cache, never a host config or the repository (no
    --persistence). True only when the tool reports status indexed."""
    try:
        proc = run_fn(
            [CBM_NAME, "cli", "index_repository", "--repo-path", ".", "--mode", "full"],
            cwd=target_dir, capture_output=True, text=True, check=False,
            timeout=CBM_INDEX_TIMEOUT_SECONDS,
        )
    except (subprocess.TimeoutExpired, OSError):
        return False
    if proc.returncode != 0:
        return False
    try:
        data = json.loads(proc.stdout)
    except (TypeError, ValueError):
        return False
    return isinstance(data, dict) and data.get("status") == "indexed"


# The two multi-provider CLIs with their own per-model catalog (a single-vendor CLI's
# list - codex's enumerated slugs included - only ever serves that one vendor's models, so
# it can never be a *target* alternative for another CLI's model here; only these two
# multi-provider CLIs can).
_MULTI_PROVIDER_CLIS = tuple(
    rid for rid, row in RUNTIMES.items() if row.multi_provider
)


def find_code_index_alternative(
    cli: str, model: str, runtimes_snapshot: dict, env=None
) -> str | None:
    """Best-effort only (design spec §8, §14): when `cli` has no codebase-memory-mcp registration
    reader (not in CBM_REGISTRATION_KEYS: a custom entry or an id outside the table, which gets
    the CLI form only) but a
    substring match suggests the SAME base model is reachable through a multi-provider CLI
    that has codebase-memory-mcp registered (read from its config), return that CLI's name --
    informational only, never a
    hard filter. Model-id naming conventions differ across CLIs (e.g. "placeholder-model-46" vs.
    "placeholder-model-46-high") so this is a substring heuristic, not a guarantee; a missed match
    degrades silently to None, never a false claim."""
    cli = runtime_id(cli)
    clis = normalize_runtime_keys(
        runtimes_snapshot.get("clis") if isinstance(runtimes_snapshot, dict) else None
    )
    if cli in CBM_REGISTRATION_KEYS:
        return None
    needle = model.lower()
    for candidate_cli in _MULTI_PROVIDER_CLIS:
        entry = clis.get(candidate_cli, {})
        if not entry.get("installed") or not check_cbm_registered(candidate_cli, env):
            continue
        for candidate_model in entry.get("models", []):
            if needle in candidate_model.lower():
                return candidate_cli
    return None
