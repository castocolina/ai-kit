#!/usr/bin/env python3
"""Read-only playbook proposals and the worktree hook check.

`propose` never writes. The parent applies a proposal only after confirmation,
and only when `original_sha256` still matches.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "playbooks"
DEST_ROOT = Path("docs/run-book/playbooks")
HOOK_REL = Path(".git-hooks/post-checkout")
EVENTS = (
    "session-start", "worktree-created", "end-of-unit", "ci-wait", "pr-review",
    "delegation", "delegation-brief", "quota", "requirement-intake", "audit",
    "milestone-close", "worktree-closed",
)

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _markup(body: str) -> str:
    """Marker digest is the LF body. CRLF on disk is the same body, not a fork."""
    normalized = _normalize(body)
    digest = _sha(normalized.encode())
    return f"<!-- ai-kit:playbook sha256={digest} -->\n{normalized}"


def _contained(root: Path, relative: Path) -> Path | None:
    if relative.is_absolute() or ".." in relative.parts:
        return None
    candidate = root.joinpath(relative)
    try:
        candidate.resolve().relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def _symlink_between(root: Path, path: Path) -> bool:
    current = path
    while True:
        if current.is_symlink():
            return True
        if current == root:
            return False
        if current.parent == current:
            return True
        current = current.parent


def _read_regular(path: Path) -> tuple[bytes | None, str | None]:
    """Return file bytes, or `(None, reason)` when the path is not a regular file."""
    try:
        path.lstat()
    except OSError as exc:
        return None, f"unreadable ({exc.__class__.__name__})"
    if not path.is_file():
        return None, "not a regular file"
    try:
        return path.read_bytes(), None
    except OSError as exc:
        return None, f"unreadable ({exc.__class__.__name__})"


def _refused(relative: Path, content: str, digest: str | None) -> dict:
    return {
        "path": relative.as_posix(), "original_sha256": digest, "content": content, "owned": False,
    }


def _proposal(root: Path, relative: Path, content: str) -> tuple[dict, list[str]]:
    path = _contained(root, relative)
    unresolved: list[str] = []
    if path is None:
        unresolved.append(f"{relative.as_posix()}: path escapes the repository")
        return _refused(relative, content, None), unresolved
    if _symlink_between(root, path):
        unresolved.append(f"{relative.as_posix()}: symlinked destination or ancestor; not read")
        return _refused(relative, content, None), unresolved
    if not path.exists():
        return {
            "path": relative.as_posix(), "original_sha256": None, "content": content, "owned": True,
        }, unresolved
    raw, reason = _read_regular(path)
    if raw is None:
        unresolved.append(f"{relative.as_posix()}: {reason}")
        return _refused(relative, content, None), unresolved
    digest = _sha(raw)
    if b"\0" in raw:
        unresolved.append(f"{relative.as_posix()}: binary content differs from managed text")
        return _refused(relative, content, digest), unresolved
    normalized = _normalize(raw.decode("utf-8", errors="replace"))
    # Owned means the whole file is the proposal. A matching marker over a
    # rewritten body, or a binary file, is drift and must not be replaced.
    owned = normalized == content and b"\0" not in raw
    if not owned:
        unresolved.append(f"{relative.as_posix()}: foreign or edited; not owned")
    return {
        "path": relative.as_posix(), "original_sha256": digest, "content": content, "owned": owned,
    }, unresolved


def _asset(name: str) -> str:
    return _normalize((ASSETS / name).read_text(encoding="utf-8"))


def _doc_proposals(root: Path) -> tuple[list[dict], list[str]]:
    proposals, unresolved = [], []
    index = _markup(_asset("index.md"))
    one, notes = _proposal(root, DEST_ROOT / "index.md", index)
    proposals.append(one)
    unresolved.extend(notes)
    for event in EVENTS:
        body = _markup(_asset(f"{event}.md"))
        item, item_notes = _proposal(root, DEST_ROOT / f"{event}.md", body)
        proposals.append(item)
        unresolved.extend(item_notes)
    return proposals, unresolved


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False, timeout=5,
            env={key: value for key, value in os.environ.items() if key not in {
                "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_PREFIX",
            }},
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _hooks_dir(root: Path) -> tuple[Path | None, str | None]:
    common = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common is None:
        return None, "not a git checkout; hook proposal skipped"
    hooks = root / ".git-hooks"
    if hooks.is_symlink():
        return None, f"{hooks}: hooks directory is a symlink; refuse"
    configured = _git(root, "config", "--get", "core.hooksPath")
    if configured:
        configured_path = Path(configured)
        if not configured_path.is_absolute():
            configured_path = root / configured_path
        if configured_path.is_symlink() or configured_path.resolve() != hooks.resolve():
            return None, (
                f"core.hooksPath is {configured}; left untouched. Compose the managed "
                "post-checkout script into the existing hook manually; changing hooksPath "
                "displaces other hooks and untracked scripts may not survive checkout."
            )
    return hooks, None


def _hook_content() -> str:
    body = _asset("post-checkout")
    first, rest = body.split("\n", 1)
    return f"{first}\n# ai-kit:playbook sha256={_sha(body.encode())}\n{rest}"


def _hook_proposal(root: Path) -> tuple[dict | None, list[str], list[str]]:
    checks: list[str] = []
    unresolved: list[str] = []
    content = _hook_content()
    hooks, reason = _hooks_dir(root)
    if hooks is None:
        unresolved.append(reason or "hook path unavailable")
        return None, checks, unresolved
    target = hooks / "post-checkout"
    if target.exists() or target.is_symlink():
        if _symlink_between(hooks.parent, target):
            unresolved.append(f"{target}: symlink; existing hook kept, no replacement proposed")
            return None, checks, unresolved
        raw, read_reason = _read_regular(target)
        if raw is None:
            unresolved.append(f"{target}: {read_reason}; existing hook kept")
            return None, checks, unresolved
        text = _normalize(raw.decode("utf-8", errors="replace"))
        if text != content or b"\0" in raw:
            quoted = shlex.quote(str(target))
            unresolved.append(
                f"existing hook kept at {target}. Save the managed script separately and "
                f"call its path with \"$@\" from the existing hook ({quoted}); do not overwrite it"
            )
            checks.append("hook: existing custom hook preserved")
            return None, checks, unresolved
    relative = Path(os.path.relpath(target, root))
    item, notes = _proposal(root, relative, content)
    unresolved.extend(notes)
    checks.append(
        f"hook: proposed {relative.as_posix()}; manual activation only. Changing core.hooksPath "
        "displaces all other hooks; this file may not survive checkout unless tracked. "
        "Compose it from an existing hook using: .git-hooks/post-checkout \"$@\""
    )
    return item, checks, unresolved


def propose(root: Path, *, kind: str = "cli") -> dict:
    """Return owned playbook proposals. `kind` selects wording only; nothing runs."""
    del kind
    root = Path(root)
    proposals, unresolved = _doc_proposals(root)
    hook, checks, hook_notes = _hook_proposal(root)
    if hook is not None:
        proposals.append(hook)
    unresolved.extend(hook_notes)
    checks.insert(0, f"playbooks: {len(EVENTS)} event docs plus index")
    return {"proposals": proposals, "checks": checks, "unresolved": unresolved}


def _event_text(name: str) -> str:
    path = ASSETS / f"{name}.md"
    if name not in (*EVENTS, "index") or not path.is_file():
        known = ", ".join(EVENTS)
        raise SystemExit(f"unknown event {name!r}; known: {known}")
    return _markup(_normalize(path.read_text(encoding="utf-8")))


def _cmd_list() -> int:
    print("index")
    for name in EVENTS:
        print(name)
    return 0


def _cmd_show(name: str) -> int:
    sys.stdout.write(_event_text(name))
    return 0


def _cmd_propose(root: str) -> int:
    json.dump(propose(Path(root)), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="playbooks.py")
    sub = parser.add_subparsers(dest="command", required=True)
    propose_p = sub.add_parser("propose", help="print read-only proposals as JSON")
    propose_p.add_argument("--root", default=".")
    sub.add_parser("list", help="list managed event names")
    show_p = sub.add_parser("show", help="print one managed event")
    show_p.add_argument("event")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "propose":
        return _cmd_propose(args.root)
    if args.command == "list":
        return _cmd_list()
    if args.command == "show":
        return _cmd_show(args.event)
    return 2


if __name__ == "__main__":
    sys.exit(main())
