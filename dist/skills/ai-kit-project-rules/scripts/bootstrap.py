#!/usr/bin/env python3
"""Bootstrap project instruction files without reading user host configuration."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from bootstrap_jsonc import atomic_write_text, insert_instructions, parse

RUNBOOK_TOPICS = ("instruction-files", "vertical-slices", "decisions")
BODY = (
    "# Instruction files\n\n"
    "Keep shared project instructions in AGENTS.md and private overrides in "
    "gitignored AGENTS.local.md. Local instructions apply only inside the project.\n\n"
    "Claude following @AGENTS.local.md is unverified; check the host before relying on it.\n"
)
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")


def safe(root, relative):
    path = root / relative
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ValueError(f"symlinked path: {relative}")
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"path leaves project: {relative}")
    return path


def write(path, text):
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, text)


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        text=True,
        capture_output=True,
        check=False,
    )


def main_checkout(root):
    result = git(root, "rev-parse", "--git-common-dir")
    if result.returncode:
        return None
    common = Path(result.stdout.strip())
    if not common.is_absolute():
        common = root / common
    common = common.resolve()
    # Standard non-bare git layout; refuse to infer a main checkout otherwise.
    if common.name != ".git":
        return None
    main = common.parent
    return main if main != root else None


def gsd_copy(root):
    path = safe(root, ".planning/config.json")
    if not path.exists():
        return False
    data = json.loads(path.read_text(encoding="utf-8"))

    def contains(value):
        if isinstance(value, dict):
            return any(
                (k == "claude_md_path" and v == "AGENTS.local.md") or contains(v)
                for k, v in value.items()
            )
        if isinstance(value, list):
            return any(contains(v) for v in value)
        return False

    return contains(data)


def local_status(root):
    main = main_checkout(root)
    if main and gsd_copy(root):
        local = root / "AGENTS.local.md"
        source = main / "AGENTS.local.md"
        if local.is_symlink():
            print("drift: GSD-owned AGENTS.local.md is a symlink, not a copy")
            return
        if local.exists() and source.is_file() and local.read_bytes() != source.read_bytes():
            print("drift: GSD-owned AGENTS.local.md differs from main checkout")


def audit(root):
    found = False
    if safe(root, "AGENTS.md").is_file():
        for name in CLAUDE_FILES:
            if safe(root, name).exists():
                print(f"critical: Claude instruction file reappeared: {name}")
                found = True
    local_status(root)
    return 1 if found else 0


def opencode_plan(root):
    candidates = [safe(root, name) for name in ("opencode.jsonc", "opencode.json")]
    existing = [path for path in candidates if path.exists()]
    if len(existing) > 1:
        raise ValueError("ambiguous opencode configs")
    path = existing[0] if existing else candidates[0]
    text = path.read_bytes().decode("utf-8") if path.exists() else "{}\n"
    data = parse(text)
    if not isinstance(data, dict) or not isinstance(data.get("instructions", []), list):
        raise ValueError("opencode instructions must be a list in a JSON object")
    instructions = list(data.get("instructions", []))
    if not all(isinstance(item, str) for item in instructions):
        raise ValueError("opencode instructions must contain strings")
    for name in ("AGENTS.md", "AGENTS.local.md"):
        if name not in instructions:
            instructions.append(name)
    if data.get("instructions") == instructions:
        return path, text
    missing = [name for name in instructions if name not in data.get("instructions", [])]
    updated = insert_instructions(text, missing)
    if parse(updated).get("instructions") != instructions:
        raise ValueError("invalid JSONC output")
    return path, updated


def owned_document(root, relative, topic, body, *, apply=False):
    """Preview or atomically write a hash-owned document, preserving owner edits."""
    if not body.endswith("\n"):
        body += "\n"
    path = safe(root, relative)
    digest = hashlib.sha256(body.encode()).hexdigest()
    desired = f"<!-- ai-kit:runbook topic={topic} sha256={digest} -->\n{body}"
    status = "insert"
    if path.exists():
        current = path.read_text(encoding="utf-8")
        header, sep, existing = current.partition("\n")
        expected = hashlib.sha256(existing.encode()).hexdigest() if sep else ""
        if not sep or header != f"<!-- ai-kit:runbook topic={topic} sha256={expected} -->":
            return "drift", desired
        status = "unchanged" if current == desired else "update"
    if apply:
        write(path, desired)
    return status, desired


def runbook_topic(root, topic, body):
    """Write one hash-owned runbook. An edited body is kept and reported."""
    status, _ = owned_document(root, f"docs/run-book/{topic}.md", topic, body, apply=True)
    if status == "drift":
        print(f"drift: keeping edited {topic} runbook")
        return status
    return "written"


def runbook(root):
    return runbook_topic(root, "instruction-files", BODY)


def migrate(existing, incoming, name):
    """Mark each source so a retry after a partial write cannot duplicate it."""
    digest = hashlib.sha256(incoming.encode()).hexdigest()
    marker = f"<!-- ai-kit:migrated {name} sha256={digest} -->"
    if marker in existing:
        return existing
    return (
        existing
        + ("" if not existing or existing.endswith("\n") else "\n")
        + marker
        + "\n"
        + incoming
    )


def prepare_local(root, main, local, private):
    """Validate worktree local state before any writes."""
    if local.is_symlink():
        if not main or local.resolve() != (main / "AGENTS.local.md").resolve():
            raise ValueError("unexpected AGENTS.local.md symlink")
        if private.exists():
            raise ValueError("refusing to append private notes through worktree symlink")
    else:
        safe(root, "AGENTS.local.md")
    if main and not local.exists() and not local.is_symlink() and private.exists():
        raise ValueError("refusing to overwrite worktree private notes with main checkout link")
    source = safe(main, "AGENTS.local.md") if main else None
    copy = gsd_copy(root) if main else False
    source_text = source.read_text(encoding="utf-8") if copy and source and source.is_file() else ""
    return source, copy, source_text


def shared_text(paths):
    shared = paths["AGENTS.md"].read_text(encoding="utf-8") if paths["AGENTS.md"].exists() else ""
    for name in CLAUDE_FILES[:2]:
        if paths[name].is_file():
            shared = migrate(shared, paths[name].read_text(encoding="utf-8"), name)
    if "@AGENTS.local.md" not in shared.splitlines():
        shared = shared.rstrip() + "\n\n@AGENTS.local.md\n"
    return shared.lstrip("\n")


def report_hosts(root, hosts):
    for host in hosts:
        if host != "opencode":
            print(f"{host}: unwired; additive instruction loading unverified")
    local_status(root)
    print(
        "Claude loading @AGENTS.local.md is unverified; "
        "local overrides apply within the project only."
    )


def bootstrap(root, hosts):
    # Preflight all paths and host data before moving any instruction files.
    paths = {
        name: safe(root, name)
        for name in (*CLAUDE_FILES, "AGENTS.md", ".gitignore", "docs/run-book/instruction-files.md")
    }
    if not hosts and any(
        (root / name).exists() or (root / name).is_symlink()
        for name in ("opencode.json", "opencode.jsonc")
    ):
        hosts = ["opencode"]
    local = root / "AGENTS.local.md"
    main = main_checkout(root)
    source, copy, source_text = prepare_local(root, main, local, paths["CLAUDE.local.md"])
    config = opencode_plan(root) if "opencode" in hosts else None
    if git(root, "ls-files", "--error-unmatch", "--", "AGENTS.local.md").returncode == 0:
        raise ValueError("AGENTS.local.md is tracked; private notes cannot be migrated safely")
    ignored = (
        paths[".gitignore"].read_text(encoding="utf-8") if paths[".gitignore"].exists() else ""
    )
    if paths["docs/run-book/instruction-files.md"].exists():
        paths["docs/run-book/instruction-files.md"].read_text(encoding="utf-8")
    shared = shared_text(paths)
    private = paths["CLAUDE.local.md"]
    previous = (
        local.read_text(encoding="utf-8") if local.exists() and not local.is_symlink() else ""
    )
    incoming = private.read_text(encoding="utf-8") if private.exists() else ""
    if "/AGENTS.local.md" not in ignored.splitlines():
        write(
            paths[".gitignore"],
            ignored
            + ("" if not ignored or ignored.endswith("\n") else "\n")
            + "/AGENTS.local.md\n",
        )
    # A missing main local file is allowed: a dangling link will become valid later.
    if source and not local.exists() and not local.is_symlink():
        if copy:
            write(local, source_text)
        else:
            local.symlink_to(os.path.relpath(source, root))
    if private.exists():
        write(local, migrate(previous, incoming, "CLAUDE.local.md"))
    write(paths["AGENTS.md"], shared.lstrip("\n"))
    if config:
        write(*config)
    runbook(root)
    for name in CLAUDE_FILES:
        if paths[name].exists():
            paths[name].unlink()
    report_hosts(root, hosts)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--consent", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--host", action="append", default=[], help="detected host; repeatable")
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        if not root.is_dir():
            raise ValueError("project must be an existing directory")
        if args.audit:
            return audit(root)
        if not args.consent:
            raise ValueError("explicit --consent required before writing or migrating")
        bootstrap(root, args.host)
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"bootstrap: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(cli())
