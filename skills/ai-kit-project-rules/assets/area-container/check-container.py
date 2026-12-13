#!/usr/bin/env python3
"""Run a project-scoped container workflow. Refuses anything it cannot prove it owns."""

import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

BACKEND = "__BACKEND__"
CAPABILITIES = "__CAPABILITIES__"
ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".aikit" / "container-run"
PROJECT = re.compile(r"aikit-[0-9a-f]{32}\Z")


def run(args, capture=False):
    return subprocess.run(
        args, cwd=ROOT, text=True, capture_output=capture, check=True, timeout=120
    )


def require(capability):
    if capability not in CAPABILITIES.split():
        raise ValueError(f"{capability} capability pending; see docs/run-book/container.md")


def _entries(text):
    text = text.strip()
    if not text:
        return []
    parsed = json.loads(text)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        return [parsed]
    raise ValueError("compose ps JSON is neither a list nor an object")


def ps_entries(prefix):
    """Read compose ps as a JSON array or as NDJSON, whichever the runtime printed."""
    text = run([*prefix, "ps", "--format", "json"], capture=True).stdout
    try:
        return _entries(text)
    except json.JSONDecodeError:
        rows = []
        for line in text.splitlines():
            if line.strip():
                rows.extend(_entries(line))
        if not rows:
            raise
        return rows


def owned_ids(entries, project):
    """Return ids whose labels prove this run created them, or refuse the whole set."""
    ids = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("compose ps entry is not an object")
        labels = entry.get("Labels") or entry.get("labels") or {}
        if isinstance(labels, str):
            labels = dict(
                item.split("=", 1) for item in labels.split(",") if "=" in item
            )
        if not isinstance(labels, dict):
            raise ValueError("compose ps labels are not a mapping")
        if labels.get("com.docker.compose.project") != project:
            raise ValueError("refusing resource that this run did not create")
        ident = entry.get("ID") or entry.get("Id") or entry.get("id")
        if not ident:
            raise ValueError("compose ps entry has no id")
        ids.append(ident)
    return ids


def _project(action):
    if STATE.is_symlink():
        raise ValueError("refusing symlink run state")
    if not STATE.is_file():
        if action not in {"up", "build"}:
            raise ValueError("no owned container run; start one first")
        STATE.parent.mkdir(parents=True, exist_ok=True)
        with STATE.open("x", encoding="utf-8") as handle:
            handle.write("aikit-" + uuid.uuid4().hex + "\n")
    project = STATE.read_text(encoding="utf-8").strip()
    if not PROJECT.fullmatch(project):
        raise ValueError("invalid owned run state")
    return project


def _act(action, prefix, project):
    if action in {"build", "up"}:
        run([*prefix, "build"])
        if action == "up":
            wait = ["--wait"] if "wait" in CAPABILITIES.split() else []
            run([*prefix, "up", "-d", *wait])
        return
    if action == "health":
        entries = ps_entries(prefix)
        ids = owned_ids(entries, project)
        healthy = all(e.get("State") == "running" and e.get("Health") == "healthy" for e in entries)
        if not ids or not healthy:
            raise ValueError("services are not all healthy")
        print("All owned services healthy")
        return
    if action == "clean":
        # Never --remove-orphans: an orphan can belong to another project.
        ids = owned_ids(ps_entries(prefix), project)
        if ids:
            run([BACKEND, "rm", "-f", *ids])
        STATE.unlink()
        return
    run([*prefix, action])


def main():
    action = sys.argv[1] if len(sys.argv) == 2 else "check"
    if action not in {"check", "build", "up", "health", "logs", "stop", "clean"}:
        raise ValueError("choose check, build, up, health, logs, stop or clean")
    if not BACKEND:
        raise ValueError("runtime capability pending; see docs/run-book/container.md")
    require("build")
    if action == "check":
        print(f"verified runtime {BACKEND}; capabilities: {CAPABILITIES or 'none'}")
        return
    if action in {"up", "health", "logs", "stop", "clean"}:
        require("compose")
    if action == "health":
        require("health")
    project = _project(action)
    _act(action, [BACKEND, "compose", "-p", project], project)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        print(f"container workflow: {exc}", file=sys.stderr)
        sys.exit(1)
