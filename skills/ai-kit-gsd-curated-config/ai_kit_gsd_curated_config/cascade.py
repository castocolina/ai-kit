"""The cascade's facts: the MVP-to-rigor mapping, the runtime question, the base branch
read through the project's gsd-tools, and the source label of each cascade key."""
from __future__ import annotations

import os
import re
import subprocess

from . import gsd_catalog, gsd_docs, host

# Seed data, the owner's cascade decision: MVP yes maps to mvp rigor, no to standard;
# rigorous stays a plan edit. Keys: docs/CONFIGURATION.md, references/planning-config.md,
# workflows/settings.md.
MVP_RIGOR = {"yes": "mvp", "no": "standard"}
GRANULARITIES = ("coarse", "standard", "fine")
CASCADE_KEYS = {"mvp": ("workflow.mvp_mode",), "ui": ("workflow.ui_phase", "workflow.ui_review"),
                "granularity": ("granularity",)}
PREFERRED_RUNTIME = "claude"
BASE_BRANCH_TIMEOUT = 30
_BRANCH_RE = re.compile(r"[A-Za-z0-9._/-]{1,200}")
# gsd-tools' stderr warning when it defaulted to main without asking git
_UNVERIFIED_MARK = "WITHOUT verifying"


def runtime_question(inv: dict) -> dict:
    """Ask when another curated-config host is installed; show but never offer other runtimes."""
    detected = set(inv["installed_runtimes"]) | {inv["host"]}
    selectable = sorted(detected & set(host.HOSTS))
    return {"ask": any(rt != inv["host"] for rt in selectable), "host": inv["host"],
            "runtimes": selectable, "not_selectable": sorted(detected - set(host.HOSTS)),
            "recommended": PREFERRED_RUNTIME if PREFERRED_RUNTIME in selectable else inv["host"]}


def _unread(reason: str) -> dict:
    return {"branch": None, "verified": False, "reason": reason}


def _parse_base_branch(proc: subprocess.CompletedProcess) -> dict:
    lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
    branch = lines[-1] if lines and _BRANCH_RE.fullmatch(lines[-1]) else None
    if branch is None:
        reason = "unreadable output"
    elif proc.returncode != 0:
        reason = f"gsd-tools exited {proc.returncode}"
    elif _UNVERIFIED_MARK in (proc.stderr or ""):
        reason = "defaulted without verifying"
    else:
        reason = None
    return {"branch": branch, "verified": reason is None, "reason": reason}


def base_branch(project_dir: str, tools_path: str | None, deps: host.InventoryDeps) -> dict:
    """Read the base branch through gsd-core and report whether it was verified."""
    node = gsd_catalog.resolve_node_binary(deps.which_fn)
    if node is None or tools_path is None or not os.path.isfile(tools_path):
        return _unread("gsd-tools unavailable")
    try:
        proc = deps.run_fn([node, tools_path, "git", "base-branch", "--cwd", project_dir],
                           capture_output=True, text=True, timeout=BASE_BRANCH_TIMEOUT,
                           check=False, env=deps.env_fn())
    except subprocess.TimeoutExpired:
        return _unread("timeout")
    except UnicodeDecodeError:
        return _unread("unreadable output")
    except OSError:
        return _unread("gsd-tools unavailable")
    return _parse_base_branch(proc)


def _branch_for(inv: dict, project_dir: str, deps: host.InventoryDeps) -> dict:
    """The base branch read only through the gsd-core the inventory was taken for."""
    core, _error = host.resolve_gsd_core(project_dir, inv["host"], deps)
    if core is None:
        return _unread("gsd-tools unavailable")
    if core.scope != "local":
        return _unread("gsd-tools not project-local")
    recorded = inv["gsd_core"].get("path")
    if not isinstance(recorded, str) or os.path.realpath(recorded) != os.path.realpath(core.root):
        return _unread("gsd-core differs from the inventory; re-run inventory")
    return base_branch(project_dir, core.tools_path, deps)


def _key_rows(project_dir: str, inv: dict, group: str) -> list[dict]:
    core = inv["gsd_core"]
    version = core.get("version") if isinstance(core.get("version"), str) else ""
    return [{"key": key, "source": gsd_docs.key_source(project_dir, version, core.get("path"), key)}
            for key in CASCADE_KEYS[group]]


def cascade_report(inv: dict, project_dir: str, deps: host.InventoryDeps, offline: bool) -> dict:
    """Return cascade facts; offline spawns nothing as the branch resolver can ask the remote."""
    branch = _unread("offline") if offline else _branch_for(inv, project_dir, deps)
    keys = {group: _key_rows(project_dir, inv, group) for group in CASCADE_KEYS}
    for row in keys["granularity"]:
        row["values"] = list(GRANULARITIES)
    return {"runtime": runtime_question(inv), "base_branch": branch,
            "mvp_rigor": dict(MVP_RIGOR), "keys": keys}
