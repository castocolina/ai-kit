"""Read-only inventory assembly: host, gsd-core tables, and probed valid keys (INV-01, REC-06).

All inventory I/O lives here; nothing in this module writes project or gsd-core config.
Read-only is not sandboxed: with project-local-first resolution (D-11) the inventory runs
the project's own gsd-core (`node .../gsd-tools.cjs config-path` and `require()` of its lib
modules), so only run it on trusted checkouts.
"""
from __future__ import annotations

import json
import os
import re
from typing import NamedTuple

from . import catalog_adapter, gsd_catalog, host, plan_io, presets, project_facts, skill_scan

_PI_PROVIDER_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

_PROBE_UNAVAILABLE = (
    "gsd-core at {root} (version {version}): isValidConfigKey unavailable "
    "(require failed or export missing)"
)

PROJECT_CONFIG_KEYS = (
    "model_profile",
    "models",
    "model_overrides",
    "model_profile_overrides",
    "effort",
    "dynamic_routing",
    "review",
    "agent_skills",
    "workflow",
    "granularity",
    "intel",
    "plan_review",
    "code_quality",
    "refactor",
    "runtime",
    "resolve_model_ids",
    "model_policy",
    "claude_md_path",
    "manager",
    "agent_skills_security",
    "git",
    "graphify",
    "phase_branch_template",
    "response_language",
)

GLOBAL_CONFIG_KEYS = ("model_policy", "runtime", "resolve_model_ids")

# gsd-core configuration.cjs DEPTH_TO_GRANULARITY; an unmapped depth passes through as-is.
_DEPTH_TO_GRANULARITY = {"quick": "coarse", "standard": "standard", "comprehensive": "fine"}

_LATENT = "latent (copied into the project config by config-new-project)"
_COPIED_WHY = "copied into the project config by config-new-project"
_INERT_WHY = "inert: gsd-tools ignores ~/.gsd/defaults.json when a project config exists (#3532)"


def _copied_why(facts: dict) -> str:
    # gsd-core reads ~/.gsd/defaults.json at resolution while .planning/ is absent.
    if facts.get("planning_dir_present"):
        return _COPIED_WHY
    return _COPIED_WHY + "; read at resolution while .planning/ is absent"


class InventoryOpts(NamedTuple):
    host: str | None
    refresh: bool = False


def _filter_allowlist(values: dict, allowed: tuple[str, ...]) -> dict:
    return {key: values[key] for key in allowed if key in values}


def _hoist_legacy_depth(raw: dict) -> tuple[dict, bool]:
    """Mirrors gsd-core's normalization 4 (configuration.cjs): a top-level `depth` with no
    `granularity` is read as granularity. Returns `(config, hoisted)`."""
    if "depth" not in raw or "granularity" in raw:
        return raw, False
    depth = raw["depth"]
    mapped = _DEPTH_TO_GRANULARITY.get(depth, depth) if isinstance(depth, str) else depth
    return {**raw, "granularity": mapped}, True


def project_config_path(project_dir: str, resolved: str | None) -> str:
    """gsd-core's resolved config path when it lies inside `project_dir`, compared without
    resolving symlinks so a linked `.planning` store counts as inside; otherwise the folder's own
    `.planning/config.json`, because `--project-dir` always names the project root."""
    own = os.path.join(project_dir, ".planning", "config.json")
    if not resolved:
        return own
    root = os.path.abspath(project_dir)
    if os.path.commonpath([root, os.path.abspath(resolved)]) == root:
        return resolved
    return own


def _root_values(project_dir: str, path: str) -> dict | None:
    """Return allowlisted root config values for a workstream, otherwise None."""
    root = os.path.join(project_dir, ".planning", "config.json")
    if os.path.abspath(path) == os.path.abspath(root):
        return None
    raw, _warn = plan_io.read_json_object(root)
    if not isinstance(raw, dict):
        return None
    return _filter_allowlist(raw, PROJECT_CONFIG_KEYS)


def _existing_config(project_dir, tools_path, node_bin, deps):
    gsd = gsd_catalog.load_ai_kit_spec_module("gsd_tools")
    path = os.path.join(project_dir, ".planning", "config.json")
    if gsd is not None and node_bin is not None:
        tools = gsd.GsdTools(node_bin, tools_path)
        resolved = gsd.config_path(tools, project_dir, deps.run_fn, deps.env_fn())
        path = project_config_path(project_dir, resolved)
    raw, warn = plan_io.read_json_object(path)
    exists = os.path.isfile(path)
    raw, hoisted = _hoist_legacy_depth(raw or {})
    values = _filter_allowlist(raw, PROJECT_CONFIG_KEYS)
    section = {"path": path, "exists": exists, "values": values}
    root_values = _root_values(project_dir, path)
    if root_values is not None:
        section["root_values"] = root_values
    if hoisted:
        section["legacy_depth"] = raw["depth"]
    return section, warn


def _global_defaults(env: dict):
    path = os.path.join(host.gsd_home_dir(env), "defaults.json")
    raw, warn = plan_io.read_json_object(path)
    exists = os.path.isfile(path)
    values = _filter_allowlist(raw, GLOBAL_CONFIG_KEYS) if raw else {}
    return {"path": path, "exists": exists, "values": values}, warn


def _probe_keys(host_name: str, existing_values: dict, global_values: dict) -> list[str]:
    keys = set(presets.closed_key_set(host_name))
    keys.update(presets.flatten_config(existing_values))
    policy = global_values.get("model_policy")
    if isinstance(policy, dict):
        keys.update(presets.flatten_config({"model_policy": policy}))
    return sorted(keys)


def _missing_lib_error(core, filename: str) -> str:
    ver = core.version or "unknown"
    return f"gsd-core at {core.root} (version {ver}): missing lib/{filename}"


def probe_gsd_tables(core, node_bin, project_dir, probe_keys, deps):
    """gsd-core's tables for ``probe_keys`` (shared with apply's pre-flight): ``(tables, None)``
    or ``(None, one-line error)``."""
    if node_bin is None:
        return None, "could not resolve 'node' on PATH"
    model_catalog = gsd_catalog.resolve_model_catalog_cjs_path(core.tools_path)
    config_schema = gsd_catalog.resolve_config_schema_cjs_path(core.tools_path)
    if model_catalog is None or config_schema is None:
        missing = "model-catalog.cjs" if model_catalog is None else "config-schema.cjs"
        return None, _missing_lib_error(core, missing)
    paths = gsd_catalog.GsdCorePaths(node_bin, model_catalog, config_schema, host.HOSTS)
    ver = core.version or "unknown"
    try:
        tables = gsd_catalog.query_gsd_tables(
            paths, project_dir, probe_keys, deps.run_fn, deps.env_fn()
        )
    except gsd_catalog.NodeQueryError as exc:
        return None, f"gsd-core at {core.root} (version {ver}): {exc}"
    if tables is None:
        return None, _PROBE_UNAVAILABLE.format(root=core.root, version=ver)
    return tables, None


def _catalog_fields(project_dir, opts, host_name, env, run_fn):
    cat, cat_err = catalog_adapter.refresh_catalog(project_dir, env, opts.refresh, run_fn)
    if cat is None:
        return None, cat_err
    try:
        candidates = catalog_adapter.build_candidates(
            cat.runtimes, cat.entries, host_name, cat.weights
        )
    except ImportError as exc:
        return None, str(exc)
    clis = cat.runtimes.get("clis", {}) if isinstance(cat.runtimes, dict) else {}
    installed = sorted(
        name
        for name, row in clis.items()
        if isinstance(name, str) and isinstance(row, dict) and row.get("installed") is True
    )
    return {
        "catalog": {"state": cat.state, "scored": cat.scored},
        "candidates": candidates,
        "candidate_heuristic_fields": list(catalog_adapter.CANDIDATE_HEURISTIC_FIELDS),
        "catalog_warnings": cat.warnings,
        "installed_runtimes": installed,
        "runtime_enumeration": enumeration_status(clis, installed),
    }, None


def enumeration_status(clis: dict, installed: list[str]) -> dict[str, str]:
    """Per installed runtime: ``failed`` (no ``models`` list: the listing failed), ``empty``
    or ``ok``, so recommend never reports a failed listing as a ceiling outcome (C-W12)."""
    out: dict[str, str] = {}
    for name in installed:
        models = clis[name].get("models")
        out[name] = "failed" if not isinstance(models, list) else "ok" if models else "empty"
    return out


def _item(kind: str, scope: str, value, why: str, **extra) -> dict:
    """A conflict/info row; its `key` is always the top-level config key `kind`."""
    row = {"kind": kind, "scope": scope, "key": kind, "value": value, "why": why}
    row.update(extra)
    return row


def _global_model_policy(existing: dict, global_values: dict, facts: dict) -> tuple[list, list]:
    if existing["exists"]:
        return [], []
    policy = global_values.get("model_policy")
    if policy is None:
        return [], []
    return [
        _item("model_policy", "global", policy, _copied_why(facts),
              effect=_LATENT)
    ], []


def _project_model_policy(existing: dict, global_values: dict) -> tuple[list, list]:
    conflicts, info = [], []
    policy = existing["values"].get("model_policy")
    if policy is not None:
        conflicts.append(
            _item(
                "model_policy",
                "project",
                policy,
                "project model_policy shadows model_profile_overrides (resolver step 2.5)",
            )
        )
    g_policy = global_values.get("model_policy")
    if g_policy is not None and existing["exists"]:
        info.append(
            _item(
                "model_policy",
                "global",
                g_policy,
                _INERT_WHY,
            )
        )
    return conflicts, info


def _resolve_model_ids(
    host_name: str, existing: dict, global_values: dict, facts: dict
) -> tuple[list, list]:
    if host_name != "claude":
        return [], []
    conflicts, info = [], []
    project_val = existing["values"].get("resolve_model_ids")
    if project_val == "omit":
        conflicts.append(
            _item(
                "resolve_model_ids",
                "project",
                project_val,
                "resolve_model_ids omit makes resolve-model return an empty model for "
                "every agent without a per-agent override on a claude host",
            )
        )
    global_val = global_values.get("resolve_model_ids")
    if global_val != "omit":
        return conflicts, info
    if existing["exists"]:
        info.append(
            _item(
                "resolve_model_ids",
                "global",
                global_val,
                _INERT_WHY,
            )
        )
        return conflicts, info
    conflicts.append(
        _item(
            "resolve_model_ids",
            "global",
            global_val,
            _copied_why(facts),
            effect=_LATENT,
        )
    )
    return conflicts, info


def _runtime_entries(host_name: str, existing: dict, global_values: dict) -> tuple[list, list]:
    conflicts, info = [], []
    project_rt = existing["values"].get("runtime")
    if isinstance(project_rt, str) and project_rt != host_name:
        conflicts.append(
            _item(
                "runtime",
                "project",
                project_rt,
                f"project runtime {project_rt} differs from host {host_name}; "
                "resolve-model uses the project runtime",
            )
        )
    global_rt = global_values.get("runtime")
    if global_rt is not None:
        info.append(
            _item(
                "runtime",
                "global",
                global_rt,
                "a global runtime never drives resolve-model (gsd-tools fills an absent "
                "project runtime from env or an install marker); the installer bake reads "
                "it when the project has none",
            )
        )
    return conflicts, info


def _claude_md_info(project_dir: str, existing: dict, facts: dict) -> list:
    configured = existing["values"].get("claude_md_path")
    if not isinstance(configured, str):
        return []
    rel = configured[2:] if configured.startswith("./") else configured
    if os.path.isfile(os.path.join(project_dir, rel)):
        return []
    detected = facts.get("instruction_file")
    text = f"configured claude_md_path {configured} is missing"
    if detected:
        text += f"; detected instruction file {detected}"
    return [_item("claude_md_path", "project", configured, text)]


def _legacy_depth_info(existing: dict) -> list:
    if "legacy_depth" not in existing:
        return []
    depth = existing["legacy_depth"]
    granularity = existing["values"].get("granularity")
    return [
        _item(
            "depth",
            "project",
            depth,
            f"legacy top-level depth {json.dumps(depth)} is read as granularity "
            f"{json.dumps(granularity)} by gsd-core (configuration.cjs normalization 4); "
            "a written granularity takes precedence and leaves depth unused",
        )
    ]


def classify_conflicts(
    host_name: str, existing: dict, global_defaults: dict, facts: dict, project_dir: str
) -> tuple[list, list]:
    """Pure conflict/info classification (INV-03, D-10, D-21, D-31)."""
    global_values = global_defaults.get("values") or {}
    conflicts: list = []
    info: list = []
    for part in (
        _project_model_policy(existing, global_values),
        _global_model_policy(existing, global_values, facts),
        _resolve_model_ids(host_name, existing, global_values, facts),
        _runtime_entries(host_name, existing, global_values),
    ):
        conflicts.extend(part[0])
        info.extend(part[1])
    info.extend(_claude_md_info(project_dir, existing, facts))
    info.extend(_legacy_depth_info(existing))
    return (
        sorted(conflicts, key=lambda row: (row["kind"], row["scope"])),
        sorted(info, key=lambda row: (row["kind"], row["scope"])),
    )


_LANE_REGISTRY_WARN = (
    "gsd-core review-lane registry unavailable; review lanes need plan-set"
)
_HOST_ROOT_WARN = (
    "gsd-core reported no global skills root for {host}; its global skills are not inventoried"
)
_SKILLS_ROOTS_WARN = (
    "gsd-core skills roots unavailable; global and plugin skills are not inventoried"
)
_SKILL_TABLE_MISSING_WARN = (
    "the review skill's skill_table module is unavailable (older install); "
    "skill_roles is not inventoried"
)
_SKILL_ROLES_NOTE_WARN = "skill_roles: {note}"


def _seed_order(table) -> list[dict]:
    """The skill rows of the shared role table in row order, or [] if unreadable."""
    try:
        seed = table.load_seed()
    except (OSError, ValueError):
        return []
    return [{"name": row["name"], "role": row["role"]} for row in seed
            if row.get("kind") == "skill" and isinstance(row.get("name"), str)
            and row.get("role") in table.ROLES]


def _classifiable(scan: dict) -> list[str] | None:
    """Unsorted names the shared classifier offers, or None if unavailable."""
    classify = gsd_catalog.load_ai_kit_spec_module("skill_classify")
    if classify is None:
        return None
    try:
        return sorted({item[0] for item in classify.unsorted_skills(scan)})
    except (KeyError, TypeError):
        return None


def _skill_roles(project_dir, env, parts) -> None:
    """Load the shared table once; surface missing modules and scan notes as warnings."""
    table = gsd_catalog.load_ai_kit_spec_module("skill_table")
    parts["skill_table"] = table
    if table is None:
        parts["config_warnings"] = [*parts["config_warnings"], _SKILL_TABLE_MISSING_WARN]
        return
    parts["skill_roles"] = table.scan(env, project_dir)
    parts["skill_seed"] = _seed_order(table)
    classifiable = _classifiable(parts["skill_roles"])
    if classifiable is not None:
        parts["skill_classifiable"] = classifiable
    for note in next(iter(parts["skill_roles"].values()), {}).get("notes", []):
        parts["config_warnings"] = [
            *parts["config_warnings"], _SKILL_ROLES_NOTE_WARN.format(note=note)
        ]


def _normalize_lane_tables(tables: dict, host_name: str) -> tuple[dict, list[str]]:
    """Ensure lane/root fields exist for schema 2; warn when gsd-core reported null."""
    out = dict(tables)
    warnings: list[str] = []
    if "review_lanes" not in out:
        out["review_lanes"] = []
    elif out["review_lanes"] is None:
        out["review_lanes"] = []
        warnings.append(_LANE_REGISTRY_WARN)
    if "skills_roots" not in out:
        out["skills_roots"] = {}
    elif out["skills_roots"] is None:
        out["skills_roots"] = {}
        warnings.append(_SKILLS_ROOTS_WARN)
    elif out["skills_roots"] and out["skills_roots"].get(host_name) is None:
        warnings.append(_HOST_ROOT_WARN.format(host=host_name))
    return out, warnings


def _assemble_inventory(project_dir, host_name, host_source, core: host.GsdCore, parts: dict):
    existing = parts["existing_config"]
    configured = existing["values"].get("claude_md_path")
    facts = project_facts.project_facts(
        project_dir, configured if isinstance(configured, str) else None
    )
    facts["graphify_installed"] = parts.get("graphify_installed") is True
    conflicts, info = classify_conflicts(
        host_name, existing, parts["global_defaults"], facts, project_dir
    )
    home = parts["home"]
    skills_roots = parts["tables"].get("skills_roots") or {}
    skills = skill_scan.scan_skills(project_dir, host_name, skills_roots, home)
    ponytail = skill_scan.ponytail_visibility(skills_roots, home, parts.get("skill_table"))
    if any(row.get("root_kind") == "plugin" for row in skills):
        info.append(
            _item(
                "plugin_skills",
                "project",
                None,
                "enabledPlugins layering assumed per key (unverified)",
            )
        )
        info = sorted(info, key=lambda row: (row["kind"], row["scope"]))
    warnings = set(core.warnings) | set(parts["catalog_warnings"]) | set(parts["config_warnings"])
    return {
        "schema_version": plan_io.INVENTORY_SCHEMA_VERSION,
        "host": host_name,
        "host_source": host_source,
        "gsd_core": {
            "path": core.root,
            "scope": core.scope,
            "version": core.version,
            **parts["tables"],
        },
        "existing_config": existing,
        "global_defaults": parts["global_defaults"],
        "catalog": parts["catalog"],
        "candidates": parts["candidates"],
        "candidate_heuristic_fields": parts["candidate_heuristic_fields"],
        "project": facts,
        "skills": skills,
        "ponytail_visibility": ponytail,
        "system_one_backend": parts["system_one_backend"],
        "installed_runtimes": parts["installed_runtimes"],
        "runtime_enumeration": parts["runtime_enumeration"],
        "conflicts": conflicts,
        "info": info,
        "warnings": sorted(warnings),
        # apply's gsd-core skill check runs under this HOME, the one the skills were scanned in
        "home": home,
        **({"pi_session": parts["pi_session"]} if "pi_session" in parts else {}),
        **({"skill_roles": parts["skill_roles"]} if "skill_roles" in parts else {}),
        **({"skill_seed": parts["skill_seed"]} if "skill_seed" in parts else {}),
        **({"skill_classifiable": parts["skill_classifiable"]}
           if "skill_classifiable" in parts else {}),
    }


def _load_configs(project_dir, deps, host_name, core: host.GsdCore):
    """Project and global config plus the probed gsd-core tables, as inventory parts:
    `(parts, None)` or `(None, error_message)`."""
    node_bin = gsd_catalog.resolve_node_binary(deps.which_fn)
    env = deps.env_fn()
    existing, ex_warn = _existing_config(project_dir, core.tools_path, node_bin, deps)
    global_defaults, gl_warn = _global_defaults(env)
    probe = _probe_keys(host_name, existing["values"], global_defaults["values"])
    tables, table_err = probe_gsd_tables(core, node_bin, project_dir, probe, deps)
    if tables is None:
        return None, table_err
    lane_tables, lane_warns = _normalize_lane_tables(tables, host_name)
    return {
        "existing_config": existing,
        "global_defaults": global_defaults,
        "tables": lane_tables,
        "config_warnings": [w for w in (ex_warn, gl_warn, *lane_warns) if w],
        "home": env.get("HOME") or os.path.expanduser("~"),
    }, None


def build_inventory(project_dir, opts: InventoryOpts, deps: host.InventoryDeps):
    """Returns `(inventory_dict, None)` or `(None, error_message)`."""
    host_name, host_source = host.detect_host(deps.env_fn(), opts.host)
    if host_name is None:
        return None, host_source
    core, error = host.resolve_gsd_core(project_dir, host_name, deps)
    if core is None:
        return None, error
    configs, error = _load_configs(project_dir, deps, host_name, core)
    if configs is None:
        return None, error
    fields, error = _catalog_fields(project_dir, opts, host_name, deps.env_fn(), deps.run_fn)
    if fields is None:
        return None, error
    parts = {**configs, **fields}
    if host_name == "pi":
        # pi exports the session provider id to its bash tool; this is an id, not a secret.
        provider = deps.env_fn().get("PI_PROVIDER")
        valid = isinstance(provider, str) and _PI_PROVIDER_RE.fullmatch(provider)
        parts["pi_session"] = {"provider": provider if valid else None}
    parts["system_one_backend"] = skill_scan.system_one_backend(
        deps.env_fn(), deps.connect_fn
    )
    # Fixed at inventory time: recommend and apply never look the binary up.
    parts["graphify_installed"] = deps.which_fn("graphify") is not None
    _skill_roles(project_dir, deps.env_fn(), parts)
    return _assemble_inventory(project_dir, host_name, host_source, core, parts), None
