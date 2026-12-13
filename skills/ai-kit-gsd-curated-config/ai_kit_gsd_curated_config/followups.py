"""Post-apply follow-ups (installer, effort sync): listed in one block; nothing runs without
`followups --approve`. Machine-level installs are never run. The installer argv pins
`@opengsd/gsd-core` to the inventory-resolved version (never an npm dist-tag name) and to the
public registry, so the target project's `.npmrc` cannot redirect the download (U-2)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from typing import Any, NamedTuple

from . import gsd_catalog, gsd_docs, host

HOST_DIRS = {"claude": ".claude", "codex": ".codex", "opencode": ".opencode"}
EFFORT_SYNC_HOSTS = ("claude", "codex", "opencode")
# gsd-core's effort sync reads gsd-*.md agent files on claude and opencode and *.toml on codex.
AGENT_FILE_EXT = {"claude": ".md", "codex": ".toml", "opencode": ".md"}
PACKAGE = "@opengsd/gsd-core"
NPM_REGISTRY = "https://registry.npmjs.org/"
# An exact release (with optional prerelease); the VERSION file may sit in an untrusted checkout.
_SEMVER = re.compile(gsd_docs.SEMVER_CORE)
REQUIRE_IDS = ("installer", "effort_sync")

_INSTALLER_PURPOSE = "install a project-local gsd-core for this host"
_INSTALLER_ALT = (
    "pnpm dlx @opengsd/gsd-core@<version> --<host> --local (unverified under pnpm)"
)
_EFFORT_PURPOSE = "sync effort settings into agent frontmatter for this host"


class FollowUp(NamedTuple):
    id: str
    argv: list[str]
    cwd: str
    purpose: str
    alternative: str
    detail: str


class FollowupCtx(NamedTuple):
    plan_path: str
    inv_path: str
    project_dir: str
    deps: host.InventoryDeps


class SyncDirs(NamedTuple):
    """The agent folder's root and the checkout holding effort settings."""

    config_root: str
    project_dir: str


def installer_argv(version: str, host_name: str) -> list[str]:
    # Both flags: a scoped `@opengsd:registry` in .npmrc outranks a plain --registry.
    return [
        "npx",
        "-y",
        f"--registry={NPM_REGISTRY}",
        f"--@opengsd:registry={NPM_REGISTRY}",
        f"{PACKAGE}@{version}",
        f"--{host_name}",
        "--local",
    ]


def local_gsd_tools(project_dir: str, host_name: str, deps: host.InventoryDeps) -> str | None:
    core, _err = host.resolve_gsd_core(project_dir, host_name, deps)
    if core is not None and core.scope == "local":
        return core.tools_path
    return None


def changed_keys(plan: dict) -> list[str]:
    keys: list[str] = []
    for entry in plan.get("entries") or []:
        op = entry.get("op")
        key = entry.get("key")
        if not isinstance(key, str):
            continue
        if op == "set":
            if entry.get("value") != entry.get("existing"):
                keys.append(key)
        elif op == "unset" and entry.get("existing") is not None:
            keys.append(key)
    return sorted(keys)


def followup_ids(keys: list[str] | set[str], host_name: str) -> set[str]:
    ids: set[str] = set()
    for key in keys:
        if key.startswith("effort."):
            ids.add("effort_sync")
        if host_name == "codex" and key.startswith("model_overrides."):
            ids.add("installer")
    if host_name == "opencode":
        ids.add("installer")
    return ids


def workstream_config(inv: dict, project_dir: str, env: dict) -> str | None:
    recorded = inv.get("existing_config") or {}
    path = recorded.get("path")
    if isinstance(path, str) and path:
        root_cfg = os.path.join(project_dir, ".planning", "config.json")
        try:
            if os.path.realpath(path) != os.path.realpath(root_cfg):
                return path
        except OSError:
            return path
    ws = env.get("GSD_WORKSTREAM")
    if ws:
        return str(ws)
    return None


def effort_sync_argv(
    node: str,
    tools: str,
    host_name: str,
    dirs: SyncDirs,
    *,
    apply: bool,
) -> list[str]:
    flag = "--apply" if apply else "--dry-run"
    host_dir = HOST_DIRS[host_name]
    return [
        node,
        tools,
        "effort",
        "sync",
        flag,
        "--runtime",
        host_name,
        "--config-dir",
        os.path.join(dirs.config_root, host_dir),
        "--project-dir",
        dirs.project_dir,
    ]


def _dry_run_body(argv: list[str], run_fn: Any, env: dict) -> dict | None:
    try:
        proc = run_fn(
            argv,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
            env=env,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    try:
        body = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return None
    if not isinstance(body, dict):
        return None
    return body if isinstance(body.get("changes"), list) else None


def _argv_value(argv: list[str], flag: str) -> str:
    return argv[argv.index(flag) + 1] if flag in argv[:-1] else ""


def _change_rows(body: dict, runtime: str) -> list[dict]:
    """The changes as {path, agent, from, to}; the path is printed, never opened."""
    agents_dir = body.get("agents_dir")
    ext = AGENT_FILE_EXT.get(runtime, ".md")
    rows: list[dict] = []
    for change in body["changes"]:
        if (not isinstance(change, dict) or not isinstance(change.get("agent"), str)
                or not change["agent"]):
            continue
        # codex reports a stripped model pin as field "model": a model cleanup, not stale effort.
        if change.get("field") == "model":
            continue
        path = (os.path.join(agents_dir, change["agent"] + ext)
                if isinstance(agents_dir, str) and agents_dir else None)
        rows.append({"path": path, "agent": change["agent"],
                     "from": change.get("from"), "to": change.get("to")})
    return rows


def effort_dry_run_changes(argv: list[str], run_fn: Any, env: dict) -> list[dict] | None:
    """The changes one `effort sync --dry-run` reports; None when the output cannot be read."""
    body = _dry_run_body(argv, run_fn, env)
    return None if body is None else _change_rows(body, _argv_value(argv, "--runtime"))


def _raw_read_failed(dry: list[str], run_fn: Any, env: dict) -> bool:
    # claude folds unreadable files into skipped; only the --raw token tells.
    try:
        proc = run_fn([*dry, "--raw"], capture_output=True, text=True,
                      check=False, timeout=120, env=env)
    except (OSError, ValueError, subprocess.SubprocessError):
        return True
    return proc.returncode != 0 or (proc.stdout or "").strip() not in ("ok", "changed")


def verify_sync(result: dict, ctx: FollowupCtx) -> dict:
    """One synced directory, checked by its own dry run: ok, stale, unverified or failed."""
    env = ctx.deps.env_fn()
    dry = ["--dry-run" if part == "--apply" else part for part in result["argv"]]
    runtime = _argv_value(dry, "--runtime")
    body = _dry_run_body(dry, ctx.deps.run_fn, env)
    agents_dir = body.get("agents_dir") if body is not None else None
    if not isinstance(agents_dir, str) or not agents_dir:
        agents_dir = os.path.join(_argv_value(dry, "--config-dir"), "agents")
    row = {"agents_dir": agents_dir, "status": "ok", "stale": [], "skipped": 0, "read_failures": []}
    if body is not None:
        row["stale"] = _change_rows(body, runtime)
        row["skipped"] = body["skipped"] if isinstance(body.get("skipped"), int) else 0
        row["read_failures"] = (list(body["read_failures"])
                                if isinstance(body.get("read_failures"), list) else [])
    if result["returncode"] != 0:
        row["status"] = "failed"
        return row
    if body is None or "reason" in body or row["read_failures"] or runtime == "codex":
        row["status"] = "unverified"
        return row
    if runtime == "claude" and _raw_read_failed(dry, ctx.deps.run_fn, env):
        row["status"] = "unverified"
        return row
    if row["stale"]:
        row["status"] = "stale"
    return row


def approve_output(results: list[dict], ctx: FollowupCtx) -> dict:
    """Approve results, with per-directory verification and a flat stale list when sync ran."""
    out: dict = {"results": results}
    rows = [verify_sync(r, ctx) for r in results if r["id"] == "effort_sync"]
    if rows:
        out["verification"] = rows
        out["stale_agents"] = [item for row in rows for item in row["stale"]]
    return out


def followup_dict(row: FollowUp) -> dict:
    """The JSON row the follow-up block prints for one command."""
    return {
        "id": row.id,
        "argv": row.argv,
        "cwd": row.cwd,
        "purpose": row.purpose,
        "alternative": row.alternative,
        "detail": row.detail,
    }


def _inventory_version(inv: dict) -> str | None:
    version = (inv.get("gsd_core") or {}).get("version")
    if not isinstance(version, str) or not _SEMVER.fullmatch(version):
        return None
    return version


def disclosures() -> list[str]:
    """What the owner is told before running an installer follow-up."""
    return [
        "npx -y downloads and runs an npm package from the registry",
        f"the argv pins the registry to {NPM_REGISTRY} so the project's .npmrc cannot "
        "redirect it; its other settings (proxy, auth, scripts) still apply",
        "pnpm dlx is the equivalent of npx -y (unverified under the pnpm shim)",
        "a non-Claude --local install rewrites ~/.gsd/defaults.json and scans home "
        "host dirs unless --no-legacy-cleanup is passed; the locked argv above omits it",
    ]


def _intel_recommended(plan: dict, inv: dict) -> list[dict]:
    enabled = False
    for entry in plan.get("entries") or []:
        if entry.get("key") == "intel.enabled" and entry.get("op") == "set":
            enabled = entry.get("value") is True
    project = inv.get("project") or {}
    if enabled and not project.get("intel_index_present", False):
        return [{"id": "map_codebase", "text": "Run /gsd-map-codebase to build the intel index"}]
    return []


def _no_effort_host_note(host_name: str) -> str:
    return f"effort sync not offered on {host_name}: no effort: frontmatter"


def _missing_local_note(host_name: str, project_dir: str) -> str:
    return (
        f"effort sync not offered: no project-local gsd-core for {host_name} in "
        f"{project_dir}; effort keys take effect only after a local gsd-core install "
        "runs its effort sync"
    )


def _workstream_note(ws: str) -> str:
    return (
        f"effort sync not offered for workstream config {ws}: gsd-core's effort sync reads "
        "only the root .planning/config.json and ~/.gsd/defaults.json, so it would sync "
        "the root's effort settings, not the ones apply wrote"
    )


def _config_dir_note() -> str:
    return "effort sync --config-dir value is inferred from the host layout (unverified)"


def _home_dir_note(path: str) -> str:
    return (f"effort sync not offered for {path}: it is the home folder, so its host dir "
            "is the user-level config")


def _user_dir_note(path: str) -> str:
    return f"effort sync not offered for {path}: its host dir is a user-level config folder"


def _escape_note(path: str, boundary: str) -> str:
    return (f"effort sync not offered for {path}: the folder, its host dir or its agents folder "
            f"resolves outside {boundary}")


def _inside(path: str, root: str) -> bool:
    return os.path.commonpath([os.path.realpath(path), os.path.realpath(root)]) == os.path.realpath(
        root
    )


def _sync_candidates(ctx: FollowupCtx, gsd_tools) -> list[tuple[SyncDirs, str]]:
    """List checkout and linked main-checkout targets with their boundaries."""
    # An empty env gives the git toplevel, not the gsd-core install root.
    root = ctx.project_dir if gsd_tools is None else gsd_tools.project_root(
        {}, ctx.project_dir, ctx.deps.run_fn
    )
    pairs = [(SyncDirs(ctx.project_dir, ctx.project_dir), root)]
    main = host.linked_main_checkout(ctx.project_dir, root, ctx.deps.run_fn)
    if main is not None:
        rel = os.path.relpath(os.path.realpath(ctx.project_dir), os.path.realpath(root))
        pairs.append((SyncDirs(os.path.normpath(os.path.join(main, rel)), ctx.project_dir), main))
    return pairs


def _target_problem(
    config_root: str, boundary: str, host_dir: str, user_dirs: set[str]
) -> str | None:
    """Why one sync target is refused, or None."""
    if os.path.realpath(os.path.join(config_root, host_dir)) in user_dirs:
        return _user_dir_note(config_root)
    paths = (config_root, os.path.join(config_root, host_dir),
             os.path.join(config_root, host_dir, "agents"))
    if any(not _inside(path, boundary) for path in paths):
        return _escape_note(config_root, boundary)
    return None


def _sync_dirs(ctx: FollowupCtx, host_name: str, notes: list[str]) -> list[SyncDirs]:
    """Return safe checkout and main-checkout targets, excluding user-level folders."""
    gsd_tools = gsd_catalog.load_ai_kit_spec_module("gsd_tools")
    env = ctx.deps.env_fn()
    home = env.get("HOME")
    host_dir = HOST_DIRS[host_name]
    user_dirs = set(host.user_config_dirs(env))
    kept: list[SyncDirs] = []
    for dirs, boundary in _sync_candidates(ctx, gsd_tools):
        if home and os.path.realpath(dirs.config_root) == os.path.realpath(home):
            notes.append(_home_dir_note(dirs.config_root))
        else:
            problem = _target_problem(dirs.config_root, boundary, host_dir, user_dirs)
            if problem is not None:
                notes.append(problem)
            else:
                kept.append(dirs)
    return kept


def _smoke_scope(host_name: str) -> str:
    """What the ai-kit Phase 20 smoke actually ran, and what it did not."""
    return (
        f"observed in the ai-kit Phase 20 smoke, which ran gsd-core 1.17.0's cached installer "
        f"as --{host_name} --local --no-legacy-cleanup under a throwaway HOME; this follow-up's "
        "argv (no --no-legacy-cleanup, the real HOME, the inventory's version), the shipped "
        "npx launcher and its registry fetch were not exercised"
    )


def _opencode_root_note(project_dir: str) -> str:
    root = os.path.join(project_dir, ".opencode", "gsd-core")
    return f"the local install root {root} follows the layout {_smoke_scope('opencode')}"


_GITIGNORE_KEEP_DIR = {
    # bin/install.js installCodexConfig merges GSD's block into this file (gsd-core 1.17.0)
    "codex": "gsd-core 1.17.0's installer merges its block into .codex/config.toml "
    "(source-inspected), which may hold your own codex settings",
    "opencode": "opencode keeps its own files in .opencode/ (D-12; an opencode-written "
    ".opencode/.gitignore was not observed in the Phase 20 smoke)",
}


def _gitignore_prefix_note(host_name: str) -> str | None:
    if host_name not in _GITIGNORE_KEEP_DIR:
        return None
    host_dir = HOST_DIRS[host_name]
    return (
        f"GSD-generated paths to gitignore by prefix in this project: {host_dir}/gsd-core/, "
        f"{host_dir}/agents/gsd-*, {host_dir}/commands/gsd-*, {host_dir}/skills/gsd-*, "
        f"{host_dir}/plugins/gsd-core.js, {host_dir}/gsd-*.json; never ignore the whole "
        f"{host_dir} directory: {_GITIGNORE_KEEP_DIR[host_name]}; curated-config reports "
        "this and never edits .gitignore"
    )


def _unknown_version_note() -> str:
    return (
        "local gsd-core installer not offered: inventory gsd_core.version is unknown or "
        "not an exact release version; pin a version by hand before installing"
    )


def _codex_installer_note() -> str:
    layout = "codex installer follow-up: the <project>/.codex/gsd-core layout was"
    return f"{layout} {_smoke_scope('codex')}"


def _maybe_installer(
    host_name: str,
    inv: dict,
    ctx: FollowupCtx,
    candidates: set[str],
    notes: list[str],
) -> FollowUp | None:
    if "installer" not in candidates:
        return None
    if host_name not in ("opencode", "codex"):
        return None
    version = _inventory_version(inv)
    if version is None:
        notes.append(_unknown_version_note())
        return None
    if host_name == "codex":
        notes.append(_codex_installer_note())
    return FollowUp(
        "installer",
        installer_argv(version, host_name),
        ctx.project_dir,
        _INSTALLER_PURPOSE,
        _INSTALLER_ALT,
        f"pinned to gsd-core {version} from inventory",
    )


def _effort_blocked(
    host_name: str,
    ctx: FollowupCtx,
    inv: dict,
    has_installer: bool,
    notes: list[str],
) -> bool:
    if host_name not in EFFORT_SYNC_HOSTS:
        notes.append(_no_effort_host_note(host_name))
        return True
    if host_name in ("claude", "opencode"):
        ws = workstream_config(inv, ctx.project_dir, ctx.deps.env_fn())
        if ws is not None:
            notes.append(_workstream_note(ws))
            return True
    tools = local_gsd_tools(ctx.project_dir, host_name, ctx.deps)
    if tools is None and not has_installer:
        notes.append(_missing_local_note(host_name, ctx.project_dir))
        return True
    return False


def _effort_detail(dry_argv: list[str] | None, ctx: FollowupCtx, has_installer: bool) -> str:
    if dry_argv is None and has_installer:
        return "change count unavailable until the local install exists"
    if dry_argv is None:
        return "change count unavailable"
    body = _dry_run_body(dry_argv, ctx.deps.run_fn, ctx.deps.env_fn())
    if body is None:
        return "change count unavailable (dry-run failed)"
    if isinstance(body.get("reason"), str) and body["reason"]:
        return f"effort sync --dry-run gives no change count: {body['reason']}"
    return f"effort sync --dry-run reports {len(body['changes'])} change(s)"


def _build_effort_rows(
    host_name: str,
    ctx: FollowupCtx,
    has_installer: bool,
    notes: list[str],
) -> list[FollowUp]:
    node = gsd_catalog.resolve_node_binary(ctx.deps.which_fn)
    if node is None:
        notes.append("effort sync not offered: node was not found on PATH")
        return []
    tools = local_gsd_tools(ctx.project_dir, host_name, ctx.deps)
    notes.append(_config_dir_note())
    rows: list[FollowUp] = []
    for dirs in _sync_dirs(ctx, host_name, notes):
        dry = effort_sync_argv(node, tools, host_name, dirs, apply=False) if tools else None
        detail = _effort_detail(dry, ctx, has_installer)
        if dirs.config_root != ctx.project_dir:
            detail = (f"launch directory {dirs.config_root}: the same folder in the main checkout "
                      f"of this linked worktree; {detail}")
        argv = effort_sync_argv(node, tools or "<local-gsd-tools>", host_name, dirs, apply=True)
        rows.append(FollowUp("effort_sync", argv, ctx.project_dir, _EFFORT_PURPOSE, "", detail))
    return rows


def block_fingerprint(required: list[dict]) -> str:
    """Binds an approval to the exact rows the user saw (id, argv, cwd)."""
    rows = [{"id": r["id"], "argv": r["argv"], "cwd": r["cwd"]} for r in required]
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _approve_with(ctx: FollowupCtx, required: list[dict]) -> str:
    if not required:
        return ""
    ids = {row["id"] for row in required}
    ordered = [i for i in REQUIRE_IDS if i in ids]
    argv = [
        "followups",
        "--plan",
        ctx.plan_path,
        "--inventory",
        ctx.inv_path,
        "--project-dir",
        ctx.project_dir,
        "--approve",
        "--require",
        ",".join(ordered),
        "--fingerprint",
        block_fingerprint(required),
    ]
    return shlex.join(argv)


def build_followups(
    plan: dict,
    inv: dict,
    ctx: FollowupCtx,
    force_ids: tuple[str, ...] | list[str] = (),
) -> dict:
    host_name = plan.get("host")
    if not isinstance(host_name, str):
        host_name = str(inv.get("host") or "")
    candidates = followup_ids(changed_keys(plan), host_name) | set(force_ids)
    notes: list[str] = []
    installer = _maybe_installer(host_name, inv, ctx, candidates, notes)
    has_installer = installer is not None
    if host_name == "opencode" and has_installer:
        notes.append(_opencode_root_note(ctx.project_dir))
    gitignore_note = _gitignore_prefix_note(host_name)
    if has_installer and gitignore_note is not None:
        notes.append(gitignore_note)
    effort: list[FollowUp] = []
    if "effort_sync" in candidates and not _effort_blocked(
        host_name, ctx, inv, has_installer, notes
    ):
        effort = _build_effort_rows(host_name, ctx, has_installer, notes)
    required = [followup_dict(row) for row in (installer, *effort) if row is not None]
    return {
        "required": required,
        "recommended": _intel_recommended(plan, inv),
        "notes": notes,
        "disclosures": disclosures() if has_installer else [],
        "approve_with": _approve_with(ctx, required),
    }


def _tail(text: str, limit: int = 2000) -> str:
    if len(text) <= limit:
        return text
    return text[-limit:]


def _run_one(row: FollowUp, run_fn: Any, env: dict) -> dict:
    try:
        proc = run_fn(
            row.argv,
            capture_output=True,
            text=True,
            check=False,
            timeout=600,
            cwd=row.cwd,
            env=env,
        )
        rc = proc.returncode
        out = proc.stdout or ""
        err = proc.stderr or ""
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        rc = 1
        out = ""
        err = str(exc)
    return {
        "id": row.id,
        "argv": row.argv,
        "cwd": row.cwd,
        "returncode": rc,
        "stdout_tail": _tail(out),
        "stderr_tail": _tail(err),
    }


def _resolve_effort_argv(
    row: FollowUp,
    host_name: str,
    ctx: FollowupCtx,
) -> tuple[FollowUp | None, str | None]:
    if row.id != "effort_sync":
        return row, None
    if row.argv and "<local-gsd-tools>" not in row.argv[1]:
        return row, None
    tools = local_gsd_tools(ctx.project_dir, host_name, ctx.deps)
    node = gsd_catalog.resolve_node_binary(ctx.deps.which_fn)
    if tools is None or node is None:
        return None, "no project-local gsd-core after the installer"
    resolved = FollowUp(
        row.id,
        [node, tools, *row.argv[2:]],
        row.cwd,
        row.purpose,
        row.alternative,
        row.detail,
    )
    return resolved, None


def run_followups(
    block: dict,
    host_name: str,
    ctx: FollowupCtx,
) -> tuple[int, list[dict]]:
    env = ctx.deps.env_fn()
    results: list[dict] = []
    for raw in block.get("required") or []:
        row = FollowUp(
            raw["id"],
            list(raw["argv"]),
            raw["cwd"],
            raw.get("purpose", ""),
            raw.get("alternative", ""),
            raw.get("detail", ""),
        )
        row, err = _resolve_effort_argv(row, host_name, ctx)
        if err is not None:
            print(
                f"ai-kit-gsd-curated-config: effort_sync failed; {err}",
                file=sys.stderr,
            )
            return 1, results
        assert row is not None
        result = _run_one(row, ctx.deps.run_fn, env)
        results.append(result)
        if result["returncode"] != 0:
            cmd = shlex.join(row.argv)
            print(
                f"ai-kit-gsd-curated-config: {row.id} failed; run it yourself: {cmd} "
                f"(cwd {row.cwd})",
                file=sys.stderr,
            )
            return 1, results
    return 0, results
