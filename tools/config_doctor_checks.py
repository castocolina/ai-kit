"""Declarative Config Doctor engine — check registry, path resolution, catalog.

Stdlib-only. Imports nothing from textual, setup.py, wizard_app.py, or any
skills/* package. This is the core engine Wave 2 (more rows) and Wave 3
(apply writers) extend without restructuring.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tomllib
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple, cast

import common_config
import config_doctor_appliers
import config_doctor_readers
import dist_skill_sync
import global_rules
import setup_dev

UNKNOWN = config_doctor_readers.UNKNOWN

CONFIG_STATE_ABSENT = "absent"
CONFIG_STATE_OK = "ok"
CONFIG_STATE_UNREADABLE = "unreadable"

_READERS = {
    "claude": config_doctor_readers.read_json_checked,
    "cursor": config_doctor_readers.read_json_checked,
    "opencode": config_doctor_readers.read_jsonc_checked,
    "codex": config_doctor_readers.read_toml_checked,
}


class CheckRow(NamedTuple):
    id: str
    runtime: str
    scope: str
    check: str
    read: object
    recommended: object
    confidence: str
    why: str
    source: str
    apply: object = None
    reads_section_file: bool = True
    apply_target: object = None
    security_relevant: bool = False
    visible: object = None
    apply_when: object = None


class ReadContext(NamedTuple):
    """Per-evaluation inputs for a CheckRow.read function.

    data: parsed config dict, or None when the section file is unreadable.
    env: the env mapping build_catalog received.
    runner: subprocess-runner callable, or None to use the default later.
    """

    data: object
    env: object
    runner: object


def _first_nonblank(env, keys):
    """The first env value that is set and holds something other than whitespace.

    A blank/whitespace-only override is treated as unset, matching the Cursor
    CLI's own resolver (`CURSOR_CONFIG_DIR` "if non-blank"), so an exported but
    empty variable falls through to the next source instead of resolving a
    path of spaces.
    """
    for key in keys:
        value = env.get(key)
        if value and value.strip():
            return value
    return None


def resolve_runtime_config_paths(env):
    """Absolute config-file paths for the four known runtimes.

    Precedence is each runtime's own, not ai-kit's installer paths:
    claude honors CLAUDE_CONFIG_DIR; cursor honors Cursor CLI's three-step
    layout (non-blank CURSOR_CONFIG_DIR, then non-blank XDG_CONFIG_HOME/cursor,
    then ~/.cursor — no platform gate) for cli-config.json; opencode honors
    OPENCODE_CONFIG_DIR > XDG_CONFIG_HOME > ~/.config; codex honors CODEX_HOME.

    This is the ONLY Cursor config-path resolver in the bundle: setup.py's
    `Paths.cursor_config_dir`/`cursor_cli_config` read it from here (D-21).
    """
    home = env.get("HOME", "")
    claude_dir = env.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
    cursor_override = _first_nonblank(env, ("CURSOR_CONFIG_DIR",))
    xdg_config = _first_nonblank(env, ("XDG_CONFIG_HOME",))
    if cursor_override:
        cursor_dir = cursor_override
    elif xdg_config:
        cursor_dir = os.path.join(xdg_config, "cursor")
    else:
        cursor_dir = os.path.join(home, ".cursor")
    opencode_dir = env.get("OPENCODE_CONFIG_DIR")
    if opencode_dir:
        opencode_base = opencode_dir
    elif env.get("XDG_CONFIG_HOME"):
        opencode_base = os.path.join(env["XDG_CONFIG_HOME"], "opencode")
    else:
        opencode_base = os.path.join(home, ".config", "opencode")
    codex_dir = env.get("CODEX_HOME") or os.path.join(home, ".codex")
    return {
        "claude": os.path.join(claude_dir, "settings.json"),
        "opencode": os.path.join(opencode_base, "opencode.jsonc"),
        "codex": os.path.join(codex_dir, "config.toml"),
        "cursor": os.path.join(cursor_dir, "cli-config.json"),
    }


def evaluate_row(row, ctx):
    """Evaluate one CheckRow against a ReadContext."""
    value = UNKNOWN if ctx.data is None and row.reads_section_file else row.read(ctx)
    current_display = "unknown" if value is UNKNOWN else str(value)
    return {
        "id": row.id,
        "runtime": row.runtime,
        "scope": row.scope,
        "check": row.check,
        "current_value": value,
        "current_display": current_display,
        "recommended_value": row.recommended,
        "recommended_display": str(row.recommended),
        "confidence": row.confidence,
        "apply_eligible": row.apply is not None
        and (row.apply_when is None or bool(row.apply_when(ctx))),
        "why": row.why,
        "source": row.source,
        "apply_target": row.apply_target,
        "security_relevant": row.security_relevant,
    }


def _row_by_id(row_id):
    for row in CONFIG_DOCTOR_ROWS:
        if row.id == row_id:
            return row
    return None


def apply_row(row_id, ctx, dry):
    """Dispatch one apply by row identity. Never raises.

    Looks up ``row_id`` in CONFIG_DOCTOR_ROWS and invokes that row's own
    ``apply(ctx, row.apply_target, dry)``. Dispatches by row identity via
    ``row.apply``, never by inspecting ``row.runtime``. An unknown id or a
    row with ``apply is None`` returns ``{"ok": False, "reason": "not
    apply-eligible"}`` — never a silent no-op write. Any exception an
    applier raises is converted to ``{"ok": False, "reason": "applier
    error: ..."}`` so it cannot reach ConfigDoctorApp's event loop (Textual
    8.x swallows unhandled exceptions into a graceful shutdown;
    tools/wizard_app.py:129-137).
    """
    row = _row_by_id(row_id)
    if row is None or row.apply is None:
        return {"ok": False, "reason": "not apply-eligible"}
    try:
        apply_fn = cast(Callable[[object, object, bool], dict], row.apply)
        result = apply_fn(ctx, row.apply_target, dry)
    except Exception as exc:  # pylint: disable=broad-exception-caught  # TUI backstop, see docstring
        return {"ok": False, "reason": f"applier error: {exc}"}
    if not isinstance(result, dict):
        return {"ok": False, "reason": f"applier error: non-dict result {result!r}"}
    return result


def _claude_settings_path(ctx):
    return resolve_runtime_config_paths(ctx.env)["claude"]


def _opencode_config_path(ctx):
    return resolve_runtime_config_paths(ctx.env)["opencode"]


def _codex_config_path(ctx):
    return resolve_runtime_config_paths(ctx.env)["codex"]


def _apply_claude_retention(ctx, target, dry):
    """Write cleanupPeriodDays. Categorically refuses target 0.

    The 0-guard is unconditional and independent of apply_target's declared
    value (04-RESEARCH.md Common Pitfall 2). RETURNS a refusal dict, never
    raises — an exception reaching ConfirmApplyScreen's confirm handler is
    a Textual 8.x crash-to-graceful-shutdown path, not a caught refusal
    (tools/wizard_app.py:129-137).
    """
    if target == 0:
        return {
            "ok": False,
            "reason": "refused: cleanupPeriodDays 0 is never writable",
        }
    path = _claude_settings_path(ctx)

    def compute(_text, parsed):
        data = dict(parsed) if parsed is not None else {}
        before = data.get("cleanupPeriodDays")
        data["cleanupPeriodDays"] = target
        return data, {
            "ok": True,
            "before": before,
            "after": target,
            "current_display": str(target),
        }

    return config_doctor_appliers.apply_guarded(
        path,
        compute,
        dry,
        parse=json.loads,
        kind="a JSON object",
        write=config_doctor_appliers.atomic_write_json,
        backups_dir=config_doctor_appliers.backups_root(ctx.env),
        label="claude",
    )


def _apply_claude_sandbox_enabled(ctx, target, dry):
    path = _claude_settings_path(ctx)

    def compute(_text, parsed):
        data = dict(parsed) if parsed is not None else {}
        # Normalize a present-but-non-dict "sandbox" value (e.g. {"sandbox": "x"})
        # to {} rather than letting it flow through: dict.setdefault only inserts
        # when the key is ABSENT, so a stray non-dict value would otherwise
        # survive setdefault unchanged and crash the next line's .get() call.
        existing_sandbox = data.get("sandbox")
        sandbox = dict(existing_sandbox) if isinstance(existing_sandbox, dict) else {}
        data["sandbox"] = sandbox
        before = sandbox.get("enabled")
        sandbox["enabled"] = target
        return data, {
            "ok": True,
            "before": before,
            "after": target,
            "current_display": str(target),
            "literal_resulting_config": data,
        }

    return config_doctor_appliers.apply_guarded(
        path,
        compute,
        dry,
        parse=json.loads,
        kind="a JSON object",
        write=config_doctor_appliers.atomic_write_json,
        backups_dir=config_doctor_appliers.backups_root(ctx.env),
        label="claude",
    )


def _parse_jsonc_text(text):
    stripped = config_doctor_readers.strip_trailing_commas(
        config_doctor_readers.strip_jsonc_comments(text)
    )
    return json.loads(stripped)


def _apply_opencode_share_mode(ctx, target, dry):
    path = _opencode_config_path(ctx)

    def compute(text, parsed):
        source = "{\n}\n" if text is None else text
        before = parsed.get("share") if parsed is not None else None
        spliced = config_doctor_appliers.set_jsonc_value(source, ("share",), target)
        try:
            _parse_jsonc_text(spliced)
        except (ValueError, TypeError):
            return {
                "ok": False,
                "reason": ("refused: spliced JSONC failed self-validation, no write performed"),
            }
        return spliced, {
            "ok": True,
            "before": before,
            "after": target,
            "current_display": str(target),
        }

    return config_doctor_appliers.apply_guarded(
        path,
        compute,
        dry,
        parse=_parse_jsonc_text,
        kind="a JSONC object",
        write=config_doctor_appliers.atomic_write_text,
        backups_dir=config_doctor_appliers.backups_root(ctx.env),
        label="opencode",
    )


def _toml_table_span(text, table_name):
    """Span of the table [table_name], matched only when it starts its own line.

    Line-anchored (``^...$`` in MULTILINE mode) rather than a bare
    ``text.find()`` substring search — a comment (``# ... [table_name] ...``)
    or a string value elsewhere in the file that happens to contain the
    literal text ``[table_name]`` can never be mistaken for the real table
    header. A real TOML table header is always alone on its own line, so
    this anchor is exact, not a heuristic.
    """
    header = f"[{table_name}]"
    match = re.search(rf"(?m)^{re.escape(header)}[ \t]*$", text)
    if match is None:
        return None
    start = match.start()
    body_start = match.end()
    nxt = text.find("\n[", body_start)
    end = len(text) if nxt < 0 else nxt
    return start, body_start, end


def _upsert_toml_table_key(text, table_name, key, value):
    """String-level table/key upsert; no stdlib TOML writer exists.

    04-RESEARCH.md Standard Stack: Python has no stdlib TOML writer, so
    Codex config.toml is mutated by splicing the [history] table region
    rather than a parse-mutate-dump round trip that would rewrite every
    other byte.
    """
    dumped = _toml_dump_value(value)
    span = _toml_table_span(text, table_name)
    if span is None:
        suffix = "" if text.endswith("\n") or not text else "\n"
        return f"{text}{suffix}\n[{table_name}]\n{key} = {dumped}\n"
    _start, body_start, end = span
    body = text[body_start:end]
    replaced, count = re.subn(
        rf"(?m)^(\s*{re.escape(key)}\s*=\s*).*$",
        rf"\1{dumped}",
        body,
        count=1,
    )
    if count:
        return text[:body_start] + replaced + text[end:]
    insert = f"\n{key} = {dumped}"
    if body.endswith("\n"):
        insert = f"{key} = {dumped}\n"
        return text[:end] + insert + text[end:]
    return text[:end] + insert + text[end:]


def _toml_dump_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return json.dumps(value)


def _apply_codex_history_persistence(ctx, target, dry):
    path = _codex_config_path(ctx)

    def compute(text, parsed):
        source = "" if text is None else text
        before = None
        if parsed is not None and isinstance(parsed.get("history"), dict):
            before = parsed["history"].get("persistence")
        new_text = _upsert_toml_table_key(source, "history", "persistence", target)
        try:
            tomllib.loads(new_text)
        except tomllib.TOMLDecodeError:
            return {
                "ok": False,
                "reason": "refused: spliced TOML failed self-validation, no write performed",
            }
        return new_text, {
            "ok": True,
            "before": before,
            "after": target,
            "current_display": str(target),
        }

    def write(target_path, new_text):
        # write_toml_region_replace is the backstop: it validates again before the replace.
        if not config_doctor_appliers.write_toml_region_replace(target_path, new_text):
            raise OSError("TOML write failed self-validation")

    return config_doctor_appliers.apply_guarded(
        path,
        compute,
        dry,
        parse=tomllib.loads,
        kind="a TOML table",
        write=write,
        backups_dir=config_doctor_appliers.backups_root(ctx.env),
        label="codex",
    )


def _nested(ctx, *keys, default=UNKNOWN):
    return config_doctor_readers.get_nested(ctx.data, *keys, default=default)


def read_claude_retention(ctx):
    """cleanupPeriodDays, or Claude Code's documented 30-day default."""
    return _nested(ctx, "cleanupPeriodDays", default=30)


def read_claude_prompt_cache_ttl(ctx):
    """promptCacheTtl — UNKNOWN when absent (billing-mode-dependent default)."""
    return _nested(ctx, "promptCacheTtl", default=UNKNOWN)


def read_claude_subagent_prompt_cache_ttl(ctx):
    """subagentPromptCacheTtl — documented default is always 5 minutes."""
    return _nested(ctx, "subagentPromptCacheTtl", default="5m")


def read_claude_sandbox_enabled(ctx):
    return _nested(ctx, "sandbox", "enabled", default=False)


def read_claude_sandbox_fail_if_unavailable(ctx):
    return _nested(ctx, "sandbox", "failIfUnavailable", default=False)


def read_claude_telemetry(ctx):
    """Process-env CLAUDE_CODE_ENABLE_TELEMETRY only — not settings.json env."""
    env = ctx.env if isinstance(ctx.env, dict) else {}
    return env.get("CLAUDE_CODE_ENABLE_TELEMETRY") or "unset"


def read_opencode_retention(ctx):
    del ctx
    return "not currently configurable"


_OPENCODE_PERMISSION_ACTIONS = (
    ("read", "allow"),
    ("edit", "allow"),
    ("glob", "allow"),
    ("grep", "allow"),
    ("bash", "allow"),
    ("task", "allow"),
    ("skill", "allow"),
    ("lsp", "allow"),
    ("question", "allow"),
    ("webfetch", "allow"),
    ("websearch", "allow"),
    ("external_directory", "ask"),
    ("doom_loop", "ask"),
)


def read_opencode_permissions(ctx):
    """Summarize permission.* vs documented defaults; UNKNOWN if non-dict."""
    permission = _nested(ctx, "permission", default=None)
    if permission is not None and not isinstance(permission, dict):
        return UNKNOWN
    diffs = []
    for action, documented_default in _OPENCODE_PERMISSION_ACTIONS:
        value = _nested(ctx, "permission", action, default=documented_default)
        if value != documented_default:
            diffs.append(f"{action}={value}")
    if not diffs:
        return "all defaults (see Why for the full action set)"
    return ", ".join(diffs)


def read_opencode_share_mode(ctx):
    return _nested(ctx, "share", default="manual")


def read_opencode_model_options(ctx):
    """Walk provider.<id>.models.<model>.options; best-effort repr."""
    provider = _nested(ctx, "provider", default=None)
    if not isinstance(provider, dict):
        return "no per-model options configured"
    found = []
    for provider_id, pdata in provider.items():
        if not isinstance(pdata, dict):
            continue
        models = pdata.get("models")
        if not isinstance(models, dict):
            continue
        for model_id, mdata in models.items():
            if not isinstance(mdata, dict) or "options" not in mdata:
                continue
            found.append(f"{provider_id}/{model_id}: {mdata['options']!r}")
    if not found:
        return "no per-model options configured"
    return "; ".join(found)


def read_codex_sandbox_mode(ctx):
    return _nested(ctx, "sandbox_mode", default=UNKNOWN)


def read_codex_hooks(ctx):
    hooks = _nested(ctx, "features", "hooks", default=UNKNOWN)
    if hooks is not UNKNOWN:
        return hooks
    alias = _nested(ctx, "features", "codex_hooks", default=UNKNOWN)
    if alias is not UNKNOWN:
        return alias
    return False


def read_codex_model_reasoning_effort(ctx):
    model = _nested(ctx, "model", default="unknown")
    effort = _nested(ctx, "model_reasoning_effort", default=UNKNOWN)
    effort_display = "unknown" if effort is UNKNOWN else effort
    return f"model={model}, effort={effort_display}"


def read_codex_history_max_bytes(ctx):
    return _nested(ctx, "history", "max_bytes", default="unset (no cap)")


def read_codex_memories_durations(ctx):
    unused = _nested(ctx, "memories", "max_unused_days", default=30)
    rollout = _nested(ctx, "memories", "max_rollout_age_days", default=30)
    idle = _nested(ctx, "memories", "min_rollout_idle_hours", default=6)
    return (
        f"max_unused_days={unused}, max_rollout_age_days={rollout}, min_rollout_idle_hours={idle}"
    )


def read_codex_history_persistence(ctx):
    return _nested(ctx, "history", "persistence", default="save-all")


def read_cursor_permissions(ctx):
    allow = _nested(ctx, "permissions", "allow", default=[])
    deny = _nested(ctx, "permissions", "deny", default=[])
    return f"allow={allow}, deny={deny}"


def read_cursor_approval_mode(ctx):
    return _nested(ctx, "approvalMode", default=UNKNOWN)


def read_cursor_sandbox_cli_config(ctx):
    mode = _nested(ctx, "sandbox", "mode", default=UNKNOWN)
    network = _nested(ctx, "sandbox", "networkAccess", default=UNKNOWN)
    mode_d = "unknown" if mode is UNKNOWN else mode
    net_d = "unknown" if network is UNKNOWN else network
    return f"mode={mode_d}, networkAccess={net_d}"


def read_cursor_sandbox_json(ctx):
    """Read <cursor_dir>/sandbox.json, not cli-config.json.

    This is the one catalog row whose read function performs its own file
    I/O. Common Pitfall 5: cli-config.json's sandbox.mode/networkAccess
    (row 15a) is a DISTINCT mechanism from the separate sandbox.json file
    (row 15b) and must never share a reader. Open Question 1: no official
    doc names a sandbox-policies/ directory; sandbox.json, singular file,
    is the only citable target. A generic per-runtime data blob cannot
    represent this row.
    """
    env = ctx.env if isinstance(ctx.env, dict) else {}
    cursor_path = resolve_runtime_config_paths(env)["cursor"]
    path = os.path.join(os.path.dirname(cursor_path), "sandbox.json")
    state, data = config_doctor_readers.read_json_checked(path)
    if state == CONFIG_STATE_ABSENT:
        return "type=workspace_readwrite"
    if state != CONFIG_STATE_OK or not isinstance(data, dict):
        return UNKNOWN
    stype = config_doctor_readers.get_nested(data, "type", default="workspace_readwrite")
    net = config_doctor_readers.get_nested(data, "networkPolicy", "default", default="deny")
    return f"type={stype}, networkPolicy.default={net}"


def read_cursor_model_parameters(ctx):
    mp = _nested(ctx, "modelParameters", default=None)
    if mp is not None and not isinstance(mp, dict):
        return UNKNOWN
    if mp is None:
        return "no modelParameters configured"
    return repr(mp)


def read_cursor_local_retention(ctx):
    del ctx
    return UNKNOWN


def read_cursor_cli_telemetry(ctx):
    del ctx
    return UNKNOWN


def read_cursor_attribution(ctx):
    commits = _nested(ctx, "attribution", "attributeCommitsToAgent", default=True)
    prs = _nested(ctx, "attribution", "attributePRsToAgent", default=True)
    return f"attributeCommitsToAgent={commits}, attributePRsToAgent={prs}"


_CODEX_SOURCE = "https://learn.chatgpt.com/docs/config-file/config-reference"
_CURSOR_CONFIG_SOURCE = "https://cursor.com/docs/cli/reference/configuration"


def read_cbm_global_block(ctx):
    """Which block each global instruction file holds; never raises."""
    return global_rules.summary(ctx.env)


# codebase-memory-mcp replaced codegraph in Phase 32.5. Its own installer owns client wiring: the
# rows below only read, and CBM_INSTALL_COMMAND is shown to the user, never run.
CBM_NAME = "codebase-memory-mcp"
CBM_INSTALL_COMMAND = setup_dev.CBM_INSTALL_COMMAND  # one string, shared with `make setup-dev`
CBM_HOSTS = ("claude", "opencode", "cursor", "copilot", "codex", "pi")
# copied from ai_kit_spec.detection (tools/ never imports skills/); a drift test keeps them equal
CBM_REGISTRATION_KEYS: dict[str, str | None] = {
    "claude": "mcpServers",
    "opencode": "mcp",
    "cursor": "mcpServers",
    "copilot": "mcpServers",
    "codex": "mcp_servers",
    "pi": None,
}
# detection parses every JSON host through its JSONC stripper, so the doctor reads them all as JSONC
_CBM_READERS = {
    "claude": config_doctor_readers.read_jsonc_checked,
    "opencode": config_doctor_readers.read_jsonc_checked,
    "cursor": config_doctor_readers.read_jsonc_checked,
    "copilot": config_doctor_readers.read_jsonc_checked,
    "codex": config_doctor_readers.read_toml_checked,
}


def _cbm_opencode_user_paths(env):
    """opencode.json, then opencode.jsonc: under OPENCODE_CONFIG_DIR, else XDG_CONFIG_HOME/opencode
    when that is absolute, else ~/.config/opencode. A relative base gives a relative path the
    caller drops, so it never falls back to a cwd-relative read."""
    base = env.get("OPENCODE_CONFIG_DIR", "")
    if not base:
        xdg = env.get("XDG_CONFIG_HOME", "")
        if not os.path.isabs(xdg):
            xdg = os.path.join(env.get("HOME", ""), ".config")
        base = os.path.join(xdg, "opencode")
    return [os.path.join(base, "opencode.json"), os.path.join(base, "opencode.jsonc")]


# mirrors ai_kit_spec.detection._cbm_config_paths (tools/ never imports skills/); the parity test
# in tests/test_config_doctor.py TestCodeIndexRows compares both, host by host
def _cbm_config_paths(host, env):
    """Registration files for one host, lowest precedence first; relative paths are dropped."""
    home = env.get("HOME", "")
    if host == "claude":
        # per Claude Code's CLAUDE_CONFIG_DIR documentation (not live-checked on this machine)
        paths = [os.path.join(env.get("CLAUDE_CONFIG_DIR") or home, ".claude.json")]
    elif host == "opencode":
        paths = [*_cbm_opencode_user_paths(env), env.get("OPENCODE_CONFIG", "")]
    elif host == "cursor":
        paths = [os.path.join(home, ".cursor", "mcp.json")]
    elif host == "copilot":
        copilot_home = env.get("COPILOT_HOME") or os.path.join(home, ".copilot")
        paths = [os.path.join(copilot_home, "mcp-config.json")]
    elif host == "codex":
        codex_home = env.get("CODEX_HOME") or os.path.join(home, ".codex")
        paths = [os.path.join(codex_home, "config.toml")]
    else:
        pi_home = env.get("PI_CODING_AGENT_DIR") or os.path.join(home, ".pi", "agent")
        paths = [os.path.join(pi_home, "extensions", "cbmem.ts")]
    return [path for path in paths if os.path.isabs(path)]


def _cbm_entry(data, key):
    """("ok", entry), ("no entry", None) or ("unknown", None) for the codebase-memory-mcp table
    under `key`: a servers key or an entry that is not a table is unknown."""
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


def _cbm_file_state(reader, path, key):
    """One file's state word, or None when the file does not decide (no file, or no entry).
    Only the parsed entry is read here; the file text never leaves the reader."""
    state, data = reader(path)
    if state == CONFIG_STATE_ABSENT:
        return None
    if state != CONFIG_STATE_OK:
        return "unknown"
    entry_state, entry = _cbm_entry(data, key)
    if entry_state == "unknown":
        return "unknown"
    if entry is None:
        return None
    # both spellings occur in MCP client configs; opencode uses `enabled`
    if entry.get("enabled") is False or entry.get("disabled") is True:
        return "disabled"
    return "registered"


def _cbm_host_state(host, paths):
    """"registered", "not registered", "disabled" or "unknown". The highest-precedence file that
    holds the entry or cannot be read decides, as detection._cbm_decide does."""
    if host == "pi":
        # inferred: the installer-chosen extension file name, not a documented contract
        return "registered" if paths and os.path.isfile(paths[0]) else "not registered"
    reader = _CBM_READERS[host]
    decided = "not registered"
    for path in paths:
        state = _cbm_file_state(reader, path, CBM_REGISTRATION_KEYS[host])
        if state is not None:
            decided = state
    return decided


def read_cbm_binary(ctx):
    """Whether codebase-memory-mcp is on PATH; the binary is never run."""
    path = ctx.env.get("PATH", "")
    if path and shutil.which(CBM_NAME, path=path):
        return "present"
    return f"missing; install: {CBM_INSTALL_COMMAND}"


def read_cbm_registration(ctx):
    """Each host's registration as `host: state`; reads the config as data, never prints it."""
    parts = []
    for host in CBM_HOSTS:
        state = _cbm_host_state(host, _cbm_config_paths(host, ctx.env))
        if host == "pi" and state == "registered":
            state = "registered (inferred from its extension file)"
        parts.append(f"{host}: {state}")
    return "; ".join(parts)


# Playwright MCP browser row (30.1 R7, D-15). Paths are distro-standard install
# locations named by the SPEC; tests patch these constants to scratch paths.
PLAYWRIGHT_PLUGIN_ID = "playwright@claude-plugins-official"
PLAYWRIGHT_ENV_KEY = "PLAYWRIGHT_MCP_EXECUTABLE_PATH"
PLAYWRIGHT_DEFAULT_CHROME = "/opt/google/chrome/chrome"
PLAYWRIGHT_FLATPAK_CHROME = "/var/lib/flatpak/exports/bin/com.google.Chrome"


def _is_executable(path):
    return bool(path) and os.path.isfile(path) and os.access(path, os.X_OK)


def _playwright_enabled(ctx):
    data = ctx.data if isinstance(ctx.data, dict) else {}
    plugins = data.get("enabledPlugins")
    return isinstance(plugins, dict) and plugins.get(PLAYWRIGHT_PLUGIN_ID) is True


def _configured_env_value(data):
    env_block = data.get("env")
    value = env_block.get(PLAYWRIGHT_ENV_KEY) if isinstance(env_block, dict) else None
    return value if isinstance(value, str) else ""


def _playwright_problem(data):
    """True when the browser Playwright would launch is missing. A configured variable
    wins over the default path: the plugin launches that path instead (R7, amended)."""
    configured = _configured_env_value(data)
    return not _is_executable(configured or PLAYWRIGHT_DEFAULT_CHROME)


def read_claude_playwright_browser(ctx):
    data = ctx.data if isinstance(ctx.data, dict) else {}
    configured = _configured_env_value(data)
    if configured:
        if _is_executable(configured):
            return f"ok: {PLAYWRIGHT_ENV_KEY} names {configured}"
        return f"problem: {PLAYWRIGHT_ENV_KEY} names no executable at {configured}"
    if _is_executable(PLAYWRIGHT_DEFAULT_CHROME):
        return f"ok: Chrome at {PLAYWRIGHT_DEFAULT_CHROME}"
    return f"problem: no Chrome at {PLAYWRIGHT_DEFAULT_CHROME}; {PLAYWRIGHT_ENV_KEY} unset"


def _playwright_apply_when(ctx):
    """True only for a problem row whose flatpak wrapper exists (D-15, R7)."""
    if not isinstance(ctx.data, dict):
        return False
    return _playwright_problem(ctx.data) and _is_executable(PLAYWRIGHT_FLATPAK_CHROME)


def _cbm_global_block_apply_when(ctx):
    """True only while a global file holds a codegraph block that the codebase-memory-mcp
    migration can replace or remove."""
    return any(c.status in global_rules.WRITE_STATUSES for c in global_rules.plan_changes(ctx.env))


def _apply_claude_playwright_chrome(ctx, _target, dry):
    # apply_target is display-only: the row tuple is built at import and tests patch
    # the constant, so the applier reads PLAYWRIGHT_FLATPAK_CHROME at call time.
    wrapper = PLAYWRIGHT_FLATPAK_CHROME
    if not _is_executable(wrapper):
        return {"ok": False, "reason": f"refused: {wrapper} is not executable; nothing was written"}
    path = _claude_settings_path(ctx)

    def compute(_text, parsed):
        data = dict(parsed) if parsed is not None else {}
        if not _playwright_problem(data):
            return {"ok": False, "reason": "refused: nothing to fix; nothing was written"}
        env_block = data.get("env", {})
        if not isinstance(env_block, dict):
            return {"ok": False, "reason": "refused: env is not an object; nothing was written"}
        before = _configured_env_value(data) or None
        data["env"] = {**env_block, PLAYWRIGHT_ENV_KEY: wrapper}
        return data, {"ok": True, "before": before, "after": wrapper, "current_display": wrapper}

    return config_doctor_appliers.apply_guarded(
        path,
        compute,
        dry,
        parse=json.loads,
        kind="a JSON object",
        write=config_doctor_appliers.atomic_write_json,
        backups_dir=config_doctor_appliers.backups_root(ctx.env),
        label="claude",
    )


def _skill_roots(env):
    home = env.get("HOME", "")
    paths = resolve_runtime_config_paths(env)
    shared = os.path.join(home, ".agents", "skills")
    roots = {
        "claude": [os.path.join(os.path.dirname(paths["claude"]), "skills")],
        "opencode": [os.path.join(os.path.dirname(paths["opencode"]), "skills"), shared],
        "codex": [os.path.join(os.path.dirname(paths["codex"]), "skills"), shared],
        "cursor": [os.path.join(os.path.dirname(paths["cursor"]), "skills"), shared],
        "pi": [
            os.path.join(
                env.get("PI_CODING_AGENT_DIR") or os.path.join(home, ".pi", "agent"), "skills"
            ),
            shared,
        ],
    }
    return {host: [Path(root) for root in host_roots if os.path.isabs(root)]
            for host, host_roots in roots.items()}


def _ledger_path(ctx):
    config = common_config.cfg_ai_kit_dir(ctx.env)
    return os.path.join(config, "skills-sync.json") if config else ""


def _digest_or_none(path):
    try:
        return dist_skill_sync._digest(path)  # pylint: disable=protected-access  # Shared internal digest.
    except (OSError, ValueError):
        return None


def _skill_copy_drift(path, digest, dist_root, name):
    issues = []
    actual = _digest_or_none(path)
    if actual is None:
        word = "missing" if not os.path.lexists(path) else "unknown"
        issues.append(f"{word}: {path}")
    elif path.is_symlink() or not path.is_dir() or actual != digest:
        issues.append(f"changed: {path}")
    if dist_root is None or not dist_root.is_dir():
        issues.append(f"unknown dist: {name}")
    else:
        dist = dist_root / name
        try:
            dist.lstat()
        except FileNotFoundError:
            issues.append(f"stale upstream: {name}")
        except OSError:
            issues.append(f"unknown dist: {name}")
        else:
            dist_digest = _digest_or_none(dist)
            if dist_digest is None:
                issues.append(f"unknown dist: {name}")
            elif actual is not None and actual != dist_digest:
                issues.append(f"differs from dist: {path}")
    return issues


def read_skill_drift(ctx):
    try:
        config = os.path.dirname(_ledger_path(ctx))
        # The sync ledger's validation is deliberately internal and shared here.
        ledger = dist_skill_sync._ledger(SimpleNamespace(config_dir=config))  # pylint: disable=protected-access
        issues = []
        install = ctx.env.get("AI_KIT_DIR") or str(Path(__file__).resolve().parent.parent)
        dist_root = Path(install) / "dist" / "skills" if os.path.isabs(install) else None
        for root, entries in ledger["entries"].items():
            for name, digest in entries.items():
                issues.extend(_skill_copy_drift(Path(root) / name, digest, dist_root, name))
        return "; ".join(issues) or "no drift detected"
    except (OSError, ValueError, TypeError):
        return "unknown: invalid or unreadable skill ledger"


def _pi_skill_exclusions(env, issues):
    pi_dir = env.get("PI_CODING_AGENT_DIR") or os.path.join(env.get("HOME", ""), ".pi", "agent")
    if not os.path.isabs(pi_dir):
        return set()
    settings_path = os.path.join(pi_dir, "settings.json")
    state, settings = config_doctor_readers.read_json_checked(settings_path)
    if state == CONFIG_STATE_ABSENT:
        return set()
    if state == CONFIG_STATE_OK and isinstance(settings, dict):
        skills = settings.get("skills", [])
        if isinstance(skills, list) and all(isinstance(item, str) for item in skills):
            return {item[1:] for item in skills if item.startswith("-")}
    issues.append(f"unknown: {settings_path}")
    return set()


def _collect_skill_copy(skill, host_names, issues):
    try:
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", text, re.S)
        body = match.group(1) if match else ""
        found = re.findall(r"(?m)^name:\s*([a-zA-Z0-9_-]+)\s*$", body)
        if len(found) != 1:
            raise ValueError("invalid name")
        host_names.setdefault(found[0], set()).add(str(skill.resolve()))
    except (OSError, UnicodeError, ValueError, RuntimeError):
        issues.append(f"unknown: {skill}")


def read_skill_duplicates(ctx):
    names = {}
    issues = []
    excluded = _pi_skill_exclusions(ctx.env, issues)
    for host, roots in _skill_roots(ctx.env).items():
        for root in roots:
            if not root.exists():
                continue
            try:
                for skill in sorted(root.iterdir()):
                    if not skill.is_dir():
                        continue
                    if host == "pi" and str(skill / "SKILL.md") in excluded:
                        continue
                    _collect_skill_copy(skill, names.setdefault(host, {}), issues)
            except OSError:
                issues.append(f"unknown: {root}")
    for host, host_names in names.items():
        for name, copies in host_names.items():
            if len(copies) > 1:
                issues.append(f"{host}: {name}: {', '.join(sorted(copies))}")
    suffix = "; host loading inferred, not verified"
    return ("; ".join(issues) or "no duplicate names detected") + suffix


CONFIG_DOCTOR_ROWS = [
    CheckRow(
        id="claude-retention",
        runtime="claude",
        scope="runtime",
        check="Local transcript retention (cleanupPeriodDays)",
        read=read_claude_retention,
        recommended=3650,
        confidence="HIGH",
        why=(
            "Local transcript retention defaults to 30 days; raising it serves "
            "Phase 5's usage-metrics dashboard, which needs longer local history. "
            "cleanupPeriodDays: 0 must NEVER be recommended or applied — it is "
            "now rejected outright by Claude Code v2.1.89 rather than silently "
            "disabling persistence (the prior behavior GitHub #23710 described)."
        ),
        source="https://code.claude.com/docs/en/data-usage",
        apply=_apply_claude_retention,
        apply_target=3650,
    ),
    CheckRow(
        id="claude-prompt-cache-ttl",
        runtime="claude",
        scope="runtime",
        check="Prompt-cache TTL (main conversation, promptCacheTtl)",
        read=read_claude_prompt_cache_ttl,
        recommended='"1h" (only changes anything on the 5-min-default auth modes)',
        confidence="HIGH",
        why=(
            "The true default when promptCacheTtl is absent depends on billing/"
            "auth mode in a way the local file alone cannot reveal: 1h on a "
            "Claude subscription within-plan usage, 5m for API-key / usage-"
            "credits / cloud-provider auth. Absence is therefore unknown, not "
            "a guessed flat default. The setting requires Claude Code v2.1.242+. "
            "Apply: yes, but the reader must report depends on billing mode, "
            "not a flat current value."
        ),
        source="https://code.claude.com/docs/en/prompt-caching",
    ),
    CheckRow(
        id="claude-subagent-prompt-cache-ttl",
        runtime="claude",
        scope="runtime",
        check="Prompt-cache TTL (subagents, subagentPromptCacheTtl)",
        read=read_claude_subagent_prompt_cache_ttl,
        recommended='"1h" if idle-then-resume subagent/workflow usage is common',
        confidence="HIGH",
        why=(
            "subagentPromptCacheTtl defaults to 5 minutes always, even on a "
            "subscription — not billing-dependent. Same source as promptCacheTtl. "
            "Apply: yes."
        ),
        source="https://code.claude.com/docs/en/prompt-caching",
    ),
    CheckRow(
        id="claude-sandbox-enabled",
        runtime="claude",
        scope="runtime",
        check="Sandboxed Bash tool (sandbox.enabled)",
        read=read_claude_sandbox_enabled,
        recommended=True,
        confidence="HIGH",
        why=(
            "OS-level (Seatbelt on macOS, bubblewrap+socat on Linux/WSL2) "
            "filesystem/network isolation. This is security-relevant. "
            "Apply: yes, security-relevant."
        ),
        source="https://code.claude.com/docs/en/sandboxing",
        apply=_apply_claude_sandbox_enabled,
        apply_target=True,
        security_relevant=True,
    ),
    CheckRow(
        id="claude-sandbox-fail-if-unavailable",
        runtime="claude",
        scope="runtime",
        check="Sandbox hard-fail (sandbox.failIfUnavailable)",
        read=read_claude_sandbox_fail_if_unavailable,
        recommended=(
            "true only if sandboxing should be a hard security gate rather than "
            "best-effort — the user's own risk call, not a universal True"
        ),
        confidence="HIGH",
        why=(
            "Default false silently falls back to unsandboxed if deps are "
            "missing. Not a universal True recommendation — analogous framing "
            "to opencode permissions. Apply: yes, security-relevant, user's "
            "own risk call."
        ),
        source="https://code.claude.com/docs/en/sandboxing",
    ),
    CheckRow(
        id="claude-telemetry",
        runtime="claude",
        scope="runtime",
        check="OpenTelemetry export (CLAUDE_CODE_ENABLE_TELEMETRY)",
        read=read_claude_telemetry,
        recommended='"1" (with exporter env vars) for org/self usage-cost visibility',
        confidence="HIGH",
        why=(
            "This is DISTINCT from Anthropic's own default-on operational "
            "metrics/error-reporting stream (DISABLE_TELEMETRY / "
            "DISABLE_ERROR_REPORTING, a different mechanism entirely). This "
            "setting's real provider-conditionality is which API provider is "
            "connected through (off by default on Vertex/Bedrock/Foundry/AWS, "
            "on for direct Claude API), never individual-vs-corporate account "
            "tier. This row's claim is scoped to the process environment value "
            "only — Claude Code's settings.json separately supports its own "
            '"env" block, and a CLAUDE_CODE_ENABLE_TELEMETRY value configured '
            "only there (never exported to the process) is NOT read by this "
            "row. Apply: yes."
        ),
        source="https://code.claude.com/docs/en/data-usage",
        reads_section_file=False,
    ),
    CheckRow(
        id="opencode-retention",
        runtime="opencode",
        scope="runtime",
        check="Session retention",
        read=read_opencode_retention,
        recommended="N/A",
        confidence="HIGH",
        why=(
            "Not currently configurable: GitHub issue #22110 was closed as "
            '"not planned", and the full official config reference documents '
            "every key and has no retention/cache-TTL/cleanup-period key "
            "anywhere. Phrased as not currently configurable, never will never "
            "be configurable — a disposition, not a permanent guarantee. "
            "Apply stays None permanently (there is no setting to ever write), "
            "distinct from rows whose apply=None is merely not yet wired."
        ),
        source="https://opencode.ai/docs/config/",
    ),
    CheckRow(
        id="opencode-permissions",
        runtime="opencode",
        scope="runtime",
        check="permission block (full action set)",
        read=read_opencode_permissions,
        recommended=(
            "lock down per the user's own risk tolerance (ask/deny per action) "
            "— a personal risk-tolerance choice, not one fixed target"
        ),
        confidence="HIGH",
        why=(
            "Full documented action set and defaults: read, edit, glob, grep, "
            "bash, task, skill, lsp, question, webfetch, websearch default "
            "allow; doom_loop and external_directory default ask. A non-dict "
            '"permission" value degrades to unknown rather than a guessed '
            "per-action default. Apply: yes, security-relevant."
        ),
        source="https://opencode.ai/docs/permissions/",
    ),
    CheckRow(
        id="opencode-share-mode",
        runtime="opencode",
        scope="runtime",
        check="share mode",
        read=read_opencode_share_mode,
        recommended='"disabled" for privacy-conscious users',
        confidence="MEDIUM",
        why=(
            "Default is manual. Confidence MEDIUM — carried forward from the "
            "source PRD, not re-fetched this research session. Apply: yes."
        ),
        source="https://opencode.ai/docs/share/",
        apply=_apply_opencode_share_mode,
        apply_target="disabled",
    ),
    CheckRow(
        id="opencode-model-options",
        runtime="opencode",
        scope="model",
        check="Per-model reasoning/verbosity options",
        read=read_opencode_model_options,
        recommended=(
            "reasoningEffort/textVerbosity/reasoningSummary for "
            '"openai"; thinking.budgetTokens for "anthropic" — documented '
            "shape confirmed only for those literal provider ids; a custom "
            "router provider id (this machine's own opencode.jsonc uses "
            '"router-env") is UNVERIFIED to honor these options at all'
        ),
        confidence="LOW",
        why=(
            "Documented JSONC shape is provider.<id>.models.<model>.options."
            "{reasoningEffort, textVerbosity, reasoningSummary} for openai and "
            "options.thinking.{type, budgetTokens} for anthropic. HIGH on that "
            "documented shape, LOW on this machine's own custom-router "
            "applicability: this machine's opencode.jsonc uses provider id "
            '"router-env", which is unverified to honor these options at all '
            "(Assumption A2). Overall confidence is LOW, the honest ceiling "
            "for a reader running against this machine's real file. Apply: "
            "yes for documented provider ids; no (informational) for custom-"
            "router setups until verified."
        ),
        source="https://opencode.ai/docs/models/",
    ),
    CheckRow(
        id="codex-sandbox-mode",
        runtime="codex",
        scope="runtime",
        check="sandbox_mode",
        read=read_codex_sandbox_mode,
        recommended=(
            '"workspace-write" + approval_policy = "on-request" (or the newer granular object form)'
        ),
        confidence="MEDIUM",
        why=(
            'Enum is "read-only" | "workspace-write" | "danger-full-access". '
            "No documented default; absence is unknown, not a guessed fallback. "
            "approval_policy also supports a newer granular object form "
            "({granular = {sandbox_approval, rules, mcp_elicitations, "
            "request_permissions, skill_approval}}), distinct from a simple "
            "string enum. Apply: yes, security-relevant."
        ),
        source=_CODEX_SOURCE,
    ),
    CheckRow(
        id="codex-hooks",
        runtime="codex",
        scope="runtime",
        check="features.hooks",
        read=read_codex_hooks,
        recommended="N/A — informational only",
        confidence="HIGH",
        why=(
            "Informational only per D-04, matching opencode-retention's "
            "treatment. features.codex_hooks is a documented deprecated alias "
            "the reader must check. Apply stays None permanently (D-04 locks "
            "this, not merely not yet wired)."
        ),
        source=_CODEX_SOURCE,
    ),
    CheckRow(
        id="codex-model-reasoning-effort",
        runtime="codex",
        scope="model",
        check="model_reasoning_effort",
        read=read_codex_model_reasoning_effort,
        recommended=(
            '"high"/"xhigh" for complex/multi-file work — research found no '
            "per-model mapping backed by an official source, so this "
            "recommendation does not vary by which model is active despite the "
            'scope="model" label; the schema supports a real per-model mapping '
            "once one is sourced, without an architecture change"
        ),
        confidence="LOW",
        why=(
            'Enum is "minimal" | "low" | "medium" | "high" | "xhigh" (xhigh '
            "model-dependent, Responses API only). No documented default for "
            "the effort value itself. Confidence LOW is the honest ceiling "
            "(community-sourced default claim only; the enum values themselves "
            "are HIGH). Apply: yes, labeled low-confidence in the UI."
        ),
        source=_CODEX_SOURCE,
    ),
    CheckRow(
        id="codex-history-max-bytes",
        runtime="codex",
        scope="runtime",
        check="history.max_bytes",
        read=read_codex_history_max_bytes,
        recommended="set a cap if disk usage is a concern",
        confidence="HIGH",
        why=(
            "Caps history.jsonl by byte size (drops oldest entries), NOT a "
            "duration control. Apply: yes."
        ),
        source=_CODEX_SOURCE,
    ),
    CheckRow(
        id="codex-memories-durations",
        runtime="codex",
        scope="runtime",
        check="[memories] duration settings",
        read=read_codex_memories_durations,
        recommended="N/A — informational only unless [memories] is confirmed active",
        confidence="HIGH",
        why=(
            "These govern a SEPARATE memory-consolidation feature, NOT "
            "session-history retention, despite the duration-adjacent naming. "
            'GitHub issue #6015 ("Codex retains every conversation '
            'indefinitely") confirms Codex has no actual history-cleanup '
            "window. Apply: None."
        ),
        source="https://github.com/openai/codex/issues/6015",
    ),
    CheckRow(
        id="codex-history-persistence",
        runtime="codex",
        scope="runtime",
        check="history.persistence",
        read=read_codex_history_persistence,
        recommended=(
            '"none" only if the user wants it (privacy trade-off) — never auto-recommended'
        ),
        confidence="HIGH",
        why=(
            "Default is save-all. This is opt-in only, never defaulted to "
            '"recommended: apply". Apply: yes, opt-in only.'
        ),
        source=_CODEX_SOURCE,
        apply=_apply_codex_history_persistence,
        apply_target="none",
    ),
    CheckRow(
        id="cursor-permissions",
        runtime="cursor",
        scope="runtime",
        check="permissions.allow / permissions.deny",
        read=read_cursor_permissions,
        recommended="lock down per risk tolerance, same framing as opencode row 6",
        confidence="HIGH",
        why=(
            "Entries are typed exact-match strings (Shell(cmd), Read(glob), "
            "Write(glob), WebFetch(domain), Mcp(server:tool)); deny takes "
            "precedence over allow. Apply: yes, security-relevant."
        ),
        source="https://cursor.com/docs/cli/reference/permissions",
    ),
    CheckRow(
        id="cursor-approval-mode",
        runtime="cursor",
        scope="runtime",
        check="approvalMode",
        read=read_cursor_approval_mode,
        recommended='"allowlist" (the tightest documented mode) if not already set',
        confidence="HIGH",
        why=(
            "No documented default found; absence is unknown. Apply: yes "
            "(mostly a confirmation on this machine)."
        ),
        source=_CURSOR_CONFIG_SOURCE,
    ),
    CheckRow(
        id="cursor-sandbox-cli-config",
        runtime="cursor",
        scope="runtime",
        check="cli-config.json sandbox.mode / sandbox.networkAccess",
        read=read_cursor_sandbox_cli_config,
        recommended="N/A — informational only pending clearer official docs on exact values",
        confidence="MEDIUM",
        why=(
            "This is NOT the same mechanism as row 15b (sandbox.json) — "
            "Common Pitfall 5 — and must never be read from the same function. "
            "Keys confirmed to exist; exact semantics unconfirmed. Apply: None."
        ),
        source=_CURSOR_CONFIG_SOURCE,
    ),
    CheckRow(
        id="cursor-sandbox-json",
        runtime="cursor",
        scope="runtime",
        check="sandbox.json (separate file)",
        read=read_cursor_sandbox_json,
        recommended=(
            '"workspace_readonly" or a scoped networkPolicy, analogous to Claude Code row 3'
        ),
        confidence="HIGH",
        why=(
            "Fully documented schema: type defaults workspace_readwrite if "
            "absent, networkPolicy.default defaults deny. Protected always-"
            "write-blocked paths: .cursor/*.json, .git/hooks/**, .vscode/**. "
            "Open Question 1: this machine's ~/.cursor/sandbox-policies/ "
            "directory is present but empty; no official doc names it; "
            "sandbox.json is the correct target. Apply: yes, security-relevant."
        ),
        source="https://cursor.com/docs/reference/sandbox",
        reads_section_file=False,
    ),
    CheckRow(
        id="cursor-model-parameters",
        runtime="cursor",
        scope="model",
        check="modelParameters",
        read=read_cursor_model_parameters,
        recommended="N/A — informational only, schema undocumented",
        confidence="LOW",
        why=(
            "[VERIFIED: read from a real file] and [documented by Cursor] are "
            "NOT the same confidence tier — this key is entirely absent from "
            "the official Configuration reference. A non-dict modelParameters "
            "value degrades to unknown rather than a guessed repr(). Apply "
            "stays None permanently (never gate this behind a future apply "
            "path without a documented schema to validate against)."
        ),
        source=_CURSOR_CONFIG_SOURCE,
    ),
    CheckRow(
        id="cursor-local-retention",
        runtime="cursor",
        scope="runtime",
        check="Local CLI chat/session retention",
        read=read_cursor_local_retention,
        recommended="N/A",
        confidence="LOW",
        why=(
            "Genuinely open, not confirmed absent (unlike opencode row 5, "
            "which has a closed-not-planned GitHub issue as positive evidence). "
            "CLI chats live under ~/.cursor/chats; the only retention "
            "information found concerns cloud-side storage, not local on-disk "
            "history. No citable source exists. Apply stays None permanently."
        ),
        source="",
        reads_section_file=False,
    ),
    CheckRow(
        id="cursor-cli-telemetry",
        runtime="cursor",
        scope="runtime",
        check="CLI-specific telemetry toggle",
        read=read_cursor_cli_telemetry,
        recommended="N/A",
        confidence="LOW",
        why=(
            "No CLI docs page documents a telemetry flag/env var for "
            "cursor-agent; only the unrelated editor's VS-Code-style "
            "telemetry.* settings were found (a different product surface). "
            "Apply stays None permanently."
        ),
        source="",
        reads_section_file=False,
    ),
    CheckRow(
        id="cursor-attribution",
        runtime="cursor",
        scope="runtime",
        check="attribution.attributeCommitsToAgent / attributePRsToAgent",
        read=read_cursor_attribution,
        recommended="leave as-is or disable per privacy preference",
        confidence="HIGH",
        why=('Adds a "Made with Cursor" trailer/footer to commits/PRs. Apply: yes, low-stakes.'),
        source=_CURSOR_CONFIG_SOURCE,
    ),
    CheckRow(
        id="skill-drift",
        runtime="cross",
        scope="global",
        check="ai-kit skill copy drift",
        read=read_skill_drift,
        recommended="no drift detected",
        confidence="MEDIUM",
        why=(
            "Compares ledger-owned mounted copies with their recorded digests and current dist "
            "copies. It reports uncertainty for invalid ledger or skill entries "
            "and never offers apply. Actual host loading is not verified."
        ),
        source="tools/dist_skill_sync.py",
        visible=lambda ctx: bool(_ledger_path(ctx)) and os.path.lexists(_ledger_path(ctx)),
        reads_section_file=False,
    ),
    CheckRow(
        id="skill-duplicates",
        runtime="cross",
        scope="global",
        check="duplicate mounted skill names",
        read=read_skill_duplicates,
        recommended="no duplicate names detected",
        confidence="MEDIUM",
        why=(
            "Reports the same frontmatter name at more than one physically resolved skill path. "
            "Canonical aliases resolving to one physical copy are not duplicates; shared aliases "
            "attribute every affected host. Foreign copies are included. Host startup is inferred, "
            "not verified. Apply: none."
        ),
        source="runtime skill roots",
        visible=lambda ctx: any(
            root.exists() for roots in _skill_roots(ctx.env).values() for root in roots
        ),
        reads_section_file=False,
    ),
    CheckRow(
        id="cbm-binary",
        runtime="cross",
        scope="global",
        check="codebase-memory-mcp on PATH",
        read=read_cbm_binary,
        recommended="present",
        confidence="HIGH",
        why=(
            "ai-kit's boundary step, lane guidance and code-exploration rule use "
            "codebase-memory-mcp (it replaced codegraph in Phase 32.5). Apply: none; its own "
            "installer installs it and wires each AI CLI."
        ),
        source="github.com/DeusData/codebase-memory-mcp README",
        reads_section_file=False,
    ),
    CheckRow(
        id="cbm-registration",
        runtime="cross",
        scope="global",
        check="codebase-memory-mcp MCP registration per host",
        read=read_cbm_registration,
        recommended="registered on the hosts you use",
        confidence="MEDIUM",
        why=(
            "Reads each host's user-level MCP config as data, as codebase-memory-mcp 0.12.1's "
            "installer writes it (Claude ~/.claude.json mcpServers, opencode opencode.json, "
            "opencode.jsonc and $OPENCODE_CONFIG mcp, Cursor ~/.cursor/mcp.json, Copilot "
            "mcp-config.json, Codex config.toml mcp_servers): verified on one machine; another "
            "version may write elsewhere. A switched-off entry reads disabled; pi has no MCP "
            "config, so its state is inferred from the installer's extension file. ai-kit never "
            "runs `codebase-memory-mcp install`. Apply: none."
        ),
        source="github.com/DeusData/codebase-memory-mcp README (client table); 32.5-RESEARCH",
        reads_section_file=False,
    ),
    CheckRow(
        id="cbm-global-block",
        runtime="cross",
        scope="global",
        check=(
            "global instruction files: leftover codegraph block (codebase-memory-mcp replaces it)"
        ),
        read=read_cbm_global_block,
        recommended="codebase-memory-mcp block",
        confidence="MEDIUM",
        why=(
            "Replaces a "
            "leftover codegraph 1.6.2 installer block with the codebase-memory-mcp block "
            "between the markers codebase-memory-mcp 0.12.1's installer uses "
            "(read from its binary, not its docs); a file that already holds that block keeps "
            "it, and a complete codegraph block beside codebase-memory-mcp's is removed. "
            "Apply: offered only while a codegraph block can give way to codebase-memory-mcp; "
            "changes only that block, backup first."
        ),
        source="tools/global_rules.py",
        apply=config_doctor_appliers.apply_cbm_global_block,
        apply_when=_cbm_global_block_apply_when,
        reads_section_file=False,
    ),
    CheckRow(
        id="claude-playwright-mcp-browser",
        runtime="claude",
        scope="user",
        check="Playwright MCP browser path",
        read=read_claude_playwright_browser,
        recommended="ok",
        confidence="MEDIUM",
        why=(
            "The Playwright MCP plugin launches Chrome from the default path "
            f"{PLAYWRIGHT_DEFAULT_CHROME}. Where that path is missing and Chrome is installed as "
            f"a flatpak ({PLAYWRIGHT_FLATPAK_CHROME} exists), the row offers "
            f"{PLAYWRIGHT_ENV_KEY} pointing at its wrapper. The plugin detection "
            "(enabledPlugins) is inferred from settings.json, and the variable reaching the "
            "MCP process and a headed launch are inferred until the Phase 54 live check. "
            "Apply: yes, writes only that one env key, backed up first."
        ),
        source="@playwright/mcp README (PLAYWRIGHT_MCP_EXECUTABLE_PATH); 30.1-SPEC R7",
        apply=_apply_claude_playwright_chrome,
        # apply_target is display-only; the applier reads the constant at call time.
        apply_target=PLAYWRIGHT_FLATPAK_CHROME,
        visible=_playwright_enabled,
        apply_when=_playwright_apply_when,
    ),
]


def _row_visible(row, ctx):
    return row.visible is None or bool(row.visible(ctx))


def build_catalog(env, runner=None):
    """Presence-gated catalog: skip missing files; omit zero-row sections."""
    if runner is None:
        runner = subprocess.run
    paths = resolve_runtime_config_paths(env)
    sections = []
    for runtime in ("claude", "opencode", "codex", "cursor"):
        path = paths[runtime]
        if not os.path.isfile(path):
            continue
        state, data = _READERS[runtime](path)
        matching = [row for row in CONFIG_DOCTOR_ROWS if row.runtime == runtime]
        ctx_data = None if state == CONFIG_STATE_UNREADABLE else data
        ctx = ReadContext(data=ctx_data, env=env, runner=runner)
        rows = [evaluate_row(row, ctx) for row in matching if _row_visible(row, ctx)]
        if not rows:
            continue
        sections.append({"runtime": runtime, "config_path": path, "rows": rows})
    matching_cross = [row for row in CONFIG_DOCTOR_ROWS if row.runtime == "cross"]
    if matching_cross:
        ctx = ReadContext(data=None, env=env, runner=runner)
        rows = [evaluate_row(row, ctx) for row in matching_cross]
        sections.append({"runtime": "cross", "config_path": None, "rows": rows})
    return {"sections": sections}
