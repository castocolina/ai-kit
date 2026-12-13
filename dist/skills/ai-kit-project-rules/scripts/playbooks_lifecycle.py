"""Lifecycle proposals and read-only diagnostics. stdlib only.

Relocation inventory, branch classification and the pre-push scan never tag,
move, delete, fetch or push. A result is evidence for a person, not permission.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import secret_shapes

SCHEMA_VERSION = 1
MARKER = "ai-kit:lifecycle"
_GENERIC = "lifecycle check unresolved"
_TEXT_SUFFIXES = {".md", ".txt", ".json", ".yml", ".yaml", ".toml"}
_HOME = re.compile(r"(?:^|[\s\"'`=(])(?:~/|/home/|/Users/|[A-Za-z]:\\Users\\)")
_SENSITIVE = re.compile(
    r"(?i)(?:^|[\\/])(?:id_rsa|id_ed25519|\.env|credentials|secrets?)(?:\.[A-Za-z0-9]+)?$"
)
_STATUSES = (
    "implemented",
    "partly done",
    "decided otherwise",
    "deferred",
    "lost",
    "claimed but missing",
)


class LifecycleError(Exception):
    """Coarse failure. Message never includes repository content."""


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    for name in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_COMMON_DIR",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_REPLACE_REF_BASE",
        "GIT_NO_REPLACE_OBJECTS",
    ):
        env.pop(name, None)
    return env


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
        errors="replace",
        timeout=10,
        env=_git_env(),
    )


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _move_rows(root: Path, moves: dict[str, str], unresolved: list[str]) -> list[dict]:
    items = []
    destinations = {}
    for src, dest in sorted(moves.items()):
        source = root / src
        target = root / dest

        def valid(path: Path) -> bool:
            try:
                path.resolve().relative_to(root)
                return not path.is_absolute() or path.is_relative_to(root)
            except (ValueError, OSError, RuntimeError):
                return False

        unsafe = (
            Path(src).is_absolute()
            or Path(dest).is_absolute()
            or ".." in Path(src).parts
            or ".." in Path(dest).parts
            or not valid(source)
            or not valid(target)
            or any(
                p.is_symlink()
                for p in (source, target, *source.parents, *target.parents)
                if p != root and p.is_relative_to(root)
            )
        )
        if unsafe:
            unresolved.append("invalid move path")
            continue
        if not source.exists():
            unresolved.append(f"source missing: {src}")
        collision = target.exists() or dest in destinations
        destinations[dest] = src
        items.append(
            {
                "source": src,
                "destination": dest,
                "collision": collision,
                "source_exists": source.exists(),
            }
        )
        if collision:
            unresolved.append(f"collision: {dest}")
    return items


def _inventory_paths(root: Path, unresolved: list[str]) -> list[Path]:
    try:
        top = _git(root, "rev-parse", "--show-toplevel")
        if top.returncode == 0 and Path(top.stdout.strip()).resolve() == root:
            listed = _git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
            if listed.returncode:
                raise OSError("inventory unavailable")
            paths = sorted({root / name for name in listed.stdout.split("\0") if name})
        else:
            paths = []
            for directory, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = [name for name in dirs if name != ".git"]
                paths.extend(Path(directory) / name for name in files)
                paths.extend(
                    Path(directory) / name for name in dirs if (Path(directory) / name).is_symlink()
                )
            paths.sort()
    except (OSError, subprocess.TimeoutExpired):
        paths = []
        unresolved.append("tree unreadable")
    return paths


def _references(root: Path, moves: dict[str, str], unresolved: list[str]) -> list[dict]:
    references = []
    paths = _inventory_paths(root, unresolved)
    needles = list(moves)
    for path in paths:
        relative = _rel(root, path)
        if path.is_symlink() or not path.is_file():
            unresolved.append(f"unsupported: {relative}")
            continue
        if path.suffix.lower() not in _TEXT_SUFFIXES:
            unresolved.append(f"unsupported: {relative}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unresolved.append(f"unreadable: {relative}")
            continue
        for needle in needles:
            if needle in text:
                references.append({"file": relative, "refers_to": needle})
    return references


def relocation_inventory(root: Path, moves: dict[str, str]) -> dict:
    """Inventory planned moves and references in regular text files under root.

    Unreadable, binary and symlinked files are unresolved; completeness is not claimed.
    """
    root = Path(root).resolve()
    unresolved: list[str] = []
    items = _move_rows(root, moves, unresolved)
    references = _references(root, moves, unresolved)
    return {
        "schema_version": SCHEMA_VERSION,
        "moves": items,
        "references": references,
        "unresolved": unresolved,
        "inspected_scope": "regular text files with a known suffix under root",
    }


def _checked_out(repo: Path, branch: str) -> bool:
    head = _git(repo, "symbolic-ref", "--short", "-q", "HEAD")
    if head.returncode == 0 and head.stdout.strip() == branch:
        return True
    proc = _git(repo, "worktree", "list", "--porcelain")
    if proc.returncode != 0:
        return True
    return f"branch refs/heads/{branch}\n" in proc.stdout or proc.stdout.endswith(
        f"branch refs/heads/{branch}"
    )


def _merge_tree(repo: Path, base: str, branch: str) -> subprocess.CompletedProcess[str] | None:
    objects = _git(repo, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    if objects.returncode:
        return None
    with tempfile.TemporaryDirectory() as directory:
        env = _git_env()
        env["GIT_OBJECT_DIRECTORY"] = directory
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = objects.stdout.strip()
        try:
            return subprocess.run(
                ["git", "-C", str(repo), "merge-tree", "--write-tree", base, branch],
                capture_output=True,
                text=True,
                errors="replace",
                check=False,
                timeout=10,
                env=env,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None


def _merge_classification(repo: Path, base: str, branch: str, evidence: list[str]) -> str:
    tree = _merge_tree(repo, base, branch)
    if tree is None:
        return "unknown"
    if tree.returncode != 0:
        evidence.append("merge-tree-conflict-or-error")
        return "conflict" if "CONFLICT" in tree.stdout + tree.stderr else "unknown"
    merged_oid = tree.stdout.splitlines()[0].strip() if tree.stdout.strip() else ""
    base_tree = _git(repo, "rev-parse", f"{base}^{{tree}}")
    if base_tree.returncode != 0 or not merged_oid:
        evidence.append("tree-unresolved")
        return "unknown"
    same_tree = merged_oid == base_tree.stdout.strip()
    evidence.append("merge-tree-equals-base" if same_tree else "merge-tree-differs")
    if same_tree:
        evidence.append("not-hash-merged")
        return "superseded"
    return "useful"


def _branch_class(repo: Path, base: str, branch: str, evidence: list[str]) -> str:
    if _checked_out(repo, branch):
        evidence.append("checked-out")
        return "checked-out"
    ancestor = _git(repo, "merge-base", "--is-ancestor", branch, base)
    if ancestor.returncode == 0:
        evidence.append("hash-ancestor")
        return "merged"
    if ancestor.returncode != 1:
        evidence.append("ancestry-error")
        return "unknown"
    cherry = _git(repo, "cherry", base, branch)
    if cherry.returncode != 0:
        evidence.append("cherry-error")
        return "unknown"
    lines = [line for line in cherry.stdout.splitlines() if line.strip()]
    evidence.append(f"cherry-plus:{sum(line.startswith('+') for line in lines)}")
    evidence.append(f"cherry-minus:{sum(line.startswith('-') for line in lines)}")
    return _merge_classification(repo, base, branch, evidence)


def classify_branch(repo: Path, base: str, branch: str) -> dict:
    """Classify a branch using ancestry, cherry and merge-tree; errors stay unknown.

    Superseded is not permission to delete the branch.
    """
    evidence: list[str] = []
    classification = _branch_class(Path(repo), base, branch, evidence)
    return {"branch": branch, "base": base, "classification": classification, "evidence": evidence}


def _safe_location(path: str) -> str:
    if (
        _SENSITIVE.search(path)
        or secret_shapes.detect(path)
        or _HOME.search(path)
        or any(fragment in "/" + path for fragment in ("/home/", "/Users/", "\ufffd"))
        or any(ord(ch) < 32 or ord(ch) == 127 for ch in path)
    ):
        return "sha256:" + hashlib.sha256(os.fsencode(path)).hexdigest()[:16]
    return path


def _outgoing_commits(repo: Path, base: str, tip: str, blocked: list[str]) -> list[str]:
    commits = []
    for ref in (base, tip):
        if not ref:
            blocked.append("range-unresolved")
            return []
        if ref == "--root":
            continue
        resolved = _git(repo, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
        if resolved.returncode:
            blocked.append("range-unresolved")
            return []
        commits.append(resolved.stdout.strip())
    if base == "--root":
        listed = _git(repo, "rev-list", "--reverse", commits[0])
    else:
        listed = _git(repo, "rev-list", "--reverse", f"{commits[0]}..{commits[1]}")
    if listed.returncode:
        blocked.append("range-unresolved")
        return []
    return listed.stdout.splitlines()


def _read_blob(repo: Path, commit: str, path: str, blocked: list[str]) -> str | None:
    size = _git(repo, "cat-file", "-s", f"{commit}:{path}")
    if size.returncode or not size.stdout.strip().isdigit():
        blocked.append(f"unreadable:{path}")
        return None
    if int(size.stdout.strip()) > 1_048_576:
        blocked.append(f"binary-or-large:{path}")
        return None
    blob = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "blob", f"{commit}:{path}"],
        capture_output=True,
        check=False,
        timeout=10,
        env=_git_env(),
    )
    if blob.returncode:
        blocked.append(f"unreadable:{path}")
        return None
    try:
        text = blob.stdout.decode("utf-8")
        if "\0" in text:
            raise UnicodeError
    except UnicodeError:
        blocked.append(f"binary-or-large:{path}")
        return None
    return text


def _scan_path(repo: Path, commit: str, path: str, result: dict, seen: set) -> None:
    blocked = result["blocked"]
    location = _safe_location(path)
    if location != path:
        blocked.append(f"unsafe-location:{location}")
        return
    text = _read_blob(repo, commit, path, blocked)
    if text is None:
        return
    categories = list(secret_shapes.detect(text))
    if _HOME.search(text):
        categories.append("home-path")
    for category in categories:
        key = (commit[:12], location, category)
        if key not in seen:
            seen.add(key)
            result["findings"].append({"commit": key[0], "path": key[1], "category": key[2]})


def _scan_commit(repo: Path, commit: str, result: dict, seen: set) -> None:
    names = _git(
        repo,
        "diff-tree",
        "-m",
        "--root",
        "-z",
        "--no-renames",
        "--no-commit-id",
        "--name-status",
        "-r",
        commit,
    )
    if names.returncode:
        result["blocked"].append("diff-unreadable")
        return
    fields = names.stdout.split("\0")
    for status, path in zip(fields[0::2], fields[1::2], strict=False):
        if path and not status.startswith("D"):
            _scan_path(repo, commit, path, result, seen)


def _scan(repo: Path, base: str, tip: str, remote: str | None = None) -> dict:
    result = {"schema_version": SCHEMA_VERSION, "clear": False, "findings": [], "blocked": []}
    try:
        if remote is None:
            commits = _outgoing_commits(repo, base, tip, result["blocked"])
        else:
            valid = bool(remote) and _git(
                repo, "check-ref-format", f"refs/remotes/{remote}/x"
            ).returncode == 0
            resolved = (
                _git(repo, "rev-parse", "--verify", "--end-of-options", f"{tip}^{{commit}}")
                if tip else None
            )
            if not valid or resolved is None or resolved.returncode:
                result["blocked"].append("range-unresolved")
                commits = []
            else:
                listed = _git(
                    repo, "rev-list", resolved.stdout.strip(), "--not", f"--remotes={remote}"
                )
                if listed.returncode:
                    result["blocked"].append("range-unresolved")
                commits = listed.stdout.splitlines() if listed.returncode == 0 else []
        seen: set[tuple[str, str, str]] = set()
        for commit in commits:
            _scan_commit(repo, commit, result, seen)
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        result["blocked"].append("scan-unavailable")
    result["clear"] = not result["findings"] and not result["blocked"]
    return result


def scan_outgoing(repo: Path, base: str, tip: str) -> dict:
    """Scan every changed surviving blob in the exact outgoing range; block on gaps."""
    return _scan(repo, base, tip)


def scan_new_branch(repo: Path, remote: str, tip: str) -> dict:
    """Scan commits reachable from tip but absent from the remote's tracking refs."""
    return _scan(repo, "", tip, remote)


def group_open_items(items: list[dict]) -> dict:
    """Group open items. An item whose only home is a review stays unresolved."""
    groups: dict[str, list[dict]] = {}
    unresolved: list[str] = []
    for item in items:
        homes = set(item.get("homes") or [])
        if homes <= {"review"}:
            unresolved.append(item.get("id") or "review-only")
        theme = str(item.get("theme") or "unspecified")
        groups.setdefault(theme, []).append(
            {
                "id": item.get("id"),
                "size": item.get("size"),
                "dependencies": list(item.get("dependencies") or []),
                "owner": item.get("owner"),
                "homes": sorted(homes),
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "groups": groups,
        "unresolved": unresolved,
        "close_blocked": bool(unresolved),
    }


def _print(payload: dict) -> int:
    json.dump(payload, sys.stdout)
    sys.stdout.write("\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Positional subcommands: inventory, classify, scan, group."""
    args = list(sys.argv[1:] if argv is None else argv)
    cmd, rest = (args[0], args[1:]) if args else ("", [])
    status = 0
    try:
        if cmd == "inventory" and len(rest) == 2:
            moves = json.loads(Path(rest[1]).read_text(encoding="utf-8"))
            if not isinstance(moves, dict):
                raise LifecycleError(_GENERIC)
            result = relocation_inventory(Path(rest[0]), {str(k): str(v) for k, v in moves.items()})
        elif cmd == "classify" and len(rest) == 3:
            result = classify_branch(Path(rest[0]), rest[1], rest[2])
        elif cmd == "scan" and len(rest) == 3:
            result = scan_outgoing(Path(rest[0]), rest[1], rest[2])
            status = 0 if result["clear"] else 1
        elif cmd == "group" and len(rest) == 1:
            items = json.loads(Path(rest[0]).read_text(encoding="utf-8"))
            if not isinstance(items, list):
                raise LifecycleError(_GENERIC)
            result = group_open_items(items)
        else:
            result = None
            status = 2
        if result is not None:
            _print(result)
        else:
            print(_GENERIC, file=sys.stderr)
    except (OSError, UnicodeError, subprocess.TimeoutExpired, json.JSONDecodeError, LifecycleError):
        print(_GENERIC, file=sys.stderr)
        status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
