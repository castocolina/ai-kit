#!/usr/bin/env python3
"""Preview and explicitly apply project-area proposals without running project commands."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import area_ci
import area_container
import area_setup
import area_testing
from bootstrap import safe, write

MANIFEST = ".aikit/areas.json"
STARTER = ".aikit/testing/test_concurrency.py"
FRAGMENTS = (".aikit/setup.mk", ".aikit/testing.mk", ".aikit/ci.mk", ".aikit/container.mk")

_PUSH_HOOK = """#!/usr/bin/env python3
import hashlib, json, os, re, subprocess, sys
from pathlib import Path
refs = [line.split() for line in sys.stdin]
def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)
_OID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
def _oid(value):
    return bool(_OID.fullmatch(value)) and set(value) != {"0"}
def _zero(value):
    return bool(_OID.fullmatch(value)) and set(value) == {"0"}
def fail():
    sys.exit("pre-push: outgoing scan blocked or unresolved")
try:
    top = git("rev-parse", "--show-toplevel")
    if top.returncode:
        fail()
    root = Path(top.stdout.strip()).resolve()
    os.chdir(root)
    testing = root / ".aikit/testing"
    manifest = json.loads((root / ".aikit/areas.json").read_text())
    for name in ("playbooks_lifecycle.py", "secret_shapes.py"):
        path = testing / name
        if (path.is_symlink() or not path.is_file() or
                hashlib.sha256(path.read_bytes()).hexdigest() !=
                manifest.get(".aikit/testing/" + name)):
            fail()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(testing))
    import playbooks_lifecycle as lifecycle
    ranges = []
    for parts in refs:
        if len(parts) != 4:
            fail()
        local, tip, remote, base = parts
        if (not local or git("check-ref-format", remote).returncode or
                len(tip) != len(base) or not (_oid(tip) or _zero(tip)) or
                not (_oid(base) or _zero(base))):
            fail()
        if _zero(tip):
            if local != "(delete)" or not _oid(base):
                fail()
            continue
        if _zero(base):
            if not remote.startswith("refs/heads/") or len(sys.argv) != 3:
                fail()
            result = lifecycle.scan_new_branch(root, sys.argv[1], tip)
        else:
            result = lifecycle.scan_outgoing(root, base, tip)
        if (not isinstance(result, dict) or result.get("clear") is not True or
                result.get("findings") != [] or result.get("blocked") != []):
            fail()
        ranges.append((base, tip))
except Exception:
    fail()
args = []
if len(ranges) == 1 and len(refs) == 1:
    local, tip, remote, base = refs[0]
    head = git("symbolic-ref", "-q", "HEAD")
    current = git("rev-parse", "HEAD")
    branches = git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/tags")
    worktrees = git("worktree", "list", "--porcelain")
    valid = _oid(base) and _oid(tip)
    if (valid and local.startswith("refs/heads/") and remote.startswith("refs/heads/")
            and head.returncode == current.returncode == 0 and head.stdout.strip() == local
            and current.stdout.strip() == tip and branches.returncode == worktrees.returncode == 0
            and worktrees.stdout.count("worktree ") == 1
            and all(git("merge-base", "--is-ancestor", ref, tip).returncode == 0
                    for ref in branches.stdout.splitlines())
            and git("merge-base", "--is-ancestor", base, tip).returncode == 0):
        args = ["--push", ranges[0][0], ranges[0][1]]
os.execvp("python3", ["python3", ".aikit/testing/check-tests", *args])
"""


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _path(root: Path, name: str) -> Path:
    path = Path(name)
    if not name or path.is_absolute() or any(part in ("", "..", ".") for part in name.split("/")):
        raise ValueError(f"unsafe destination: {name}")
    return safe(root, name)


def _current(root: Path, name: str) -> bytes | None:
    path = _path(root, name)
    if path.exists() and not path.is_file():
        raise ValueError(f"not a regular file: {name}")
    return path.read_bytes() if path.exists() else None


def _manifest(root: Path) -> dict:
    raw = _current(root, MANIFEST)
    if raw is None:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise ValueError("invalid areas ownership manifest")
    return data


def _strip_targets(text: str, targets: set[str]) -> str:
    lines = text.splitlines(keepends=True)
    result = []
    skip = False
    for line in lines:
        match = re.match(r"^([a-zA-Z0-9_-]+):", line)
        if match:
            skip = match.group(1) in targets
        elif line and not line[0].isspace() and line.strip() and not line.startswith("#"):
            skip = False
        if not skip:
            result.append(line)
    return "".join(result)


def _area_results(root: Path, kind: str) -> list[dict]:
    setup_kind = (
        "node"
        if (root / "package.json").is_file()
        else "python"
        if (root / "pyproject.toml").is_file()
        else kind
    )
    results = [
        area_setup.propose(root, kind=setup_kind),
        area_testing.propose(root, kind=kind),
        area_ci.propose(root, kind=kind),
        area_container.propose(root, kind=kind),
    ]
    try:
        module = importlib.import_module("playbooks")
    except ModuleNotFoundError as exc:
        if exc.name != "playbooks":
            raise
    else:
        if callable(getattr(module, "propose", None)):
            results.append(module.propose(root, kind=kind))
    return results


def _collect(root: Path, results: list[dict], managed: dict) -> tuple:
    checks, unresolved, proposals = [], [], []
    seen = set()
    for result in results:
        checks.extend(result.get("checks", []))
        unresolved.extend(result.get("unresolved", []))
        for item in result["proposals"]:
            name = item["path"]
            if name in seen or any(
                name.startswith(other + "/") or other.startswith(name + "/") for other in seen
            ):
                raise ValueError(f"overlapping destination: {name}")
            seen.add(name)
            raw = _current(root, name)
            actual = digest(raw) if raw is not None else None
            if name == STARTER and (raw is not None or name in managed):
                continue
            if actual != item["original_sha256"]:
                if (
                    name not in managed
                    or actual != managed[name]
                    or item["original_sha256"] is not None
                ):
                    raise ValueError(f"proposal source changed: {name}")
                item = dict(item, original_sha256=actual)
            if name in managed and actual != managed[name]:
                raise ValueError(f"managed file edited: {name}")
            if raw is not None and name not in managed and not item["owned"]:
                unresolved.append(f"preserved foreign file: {name}")
                continue
            content = item["content"]
            if raw is not None and name not in managed and (
                not isinstance(content, str) or content.encode() != raw
            ):
                unresolved.append(f"preserved untracked ownership: {name}")
                continue
            proposals.append(dict(item, owned=True))
    return checks, unresolved, proposals, seen


def _adjust_fragments(root: Path, managed: dict, proposals: list[dict], unresolved: list) -> None:
    by_name = {item["path"]: item for item in proposals}
    if "Makefile" in by_name:
        lines = []
        for name in FRAGMENTS:
            raw = _current(root, name) if name in managed and name not in by_name else None
            if raw is not None and digest(raw) != managed[name]:
                raise ValueError(f"managed file edited: {name}")
            if name in by_name or raw is not None:
                lines.append(f"include {name}\n")
            elif name != ".aikit/container.mk":
                lines.append(f"$(error required managed fragment unavailable: {name})\n")
        by_name["Makefile"]["content"] = "".join(lines)
    else:
        unresolved.append("Makefile is foreign; add the area includes manually")
    if ".aikit/setup.mk" in by_name:
        item = by_name[".aikit/setup.mk"]
        item["content"] = _strip_targets(
            item["content"],
            {
                "setup-docker",
                "validate",
                "test",
                "test-unit",
                "test-integration",
                "e2e-test",
                "arch-test",
            },
        )
    if ".aikit/ci.mk" in by_name:
        item = by_name[".aikit/ci.mk"]
        item["content"] = (
            _strip_targets(item["content"], {"validate"}) + "\nvalidate: check-ci check-setup\n"
        )


def _add_hooks(root: Path, managed: dict, proposals: list, unresolved: list, seen: set) -> None:
    hooks = {
        ".aikit/testing/pre-commit": (
            "#!/bin/sh\nexec python3 .aikit/testing/check-tests --staged\n"
        ),
        ".aikit/testing/pre-push": _PUSH_HOOK,
    }
    for name, content in hooks.items():
        if name in seen or any(
            name.startswith(other + "/") or other.startswith(name + "/") for other in seen
        ):
            raise ValueError(f"overlapping destination: {name}")
        seen.add(name)
        raw = _current(root, name)
        original = digest(raw) if raw is not None else None
        if name in managed and original != managed[name]:
            raise ValueError(f"managed file edited: {name}")
        if raw is not None and name not in managed and raw != content.encode():
            unresolved.append(f"preserved foreign file: {name}")
            continue
        proposals.append(
            {"path": name, "original_sha256": original, "content": content, "owned": True}
        )


def propose(root: Path, kind: str = "cli") -> dict:
    """Collect area output, retaining only safe and non-overlapping edits."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("project must be an existing directory")
    managed = _manifest(root)
    checks, unresolved, proposals, seen = _collect(root, _area_results(root, kind), managed)
    _adjust_fragments(root, managed, proposals, unresolved)
    _add_hooks(root, managed, proposals, unresolved, seen)
    manifest = _current(root, MANIFEST)
    result = {"proposals": proposals, "checks": checks, "unresolved": unresolved,
              "manifest_sha256": digest(manifest) if manifest is not None else None}
    result["sha256"] = digest(json.dumps(result, sort_keys=True, separators=(",", ":"),
                                         ensure_ascii=True).encode("utf-8"))
    return result


def apply(root: Path, result: dict) -> list[str]:
    """Preflight every destination and digest before atomic individual replacements."""
    root = Path(root).resolve()
    managed = _manifest(root)
    manifest = _current(root, MANIFEST)
    if (digest(manifest) if manifest is not None else None) != result["manifest_sha256"]:
        raise ValueError("ownership manifest changed since preview")
    items = result["proposals"]
    seen = set()
    for item in items:
        name = item["path"]
        if (
            name == MANIFEST
            or name in seen
            or any(name.startswith(p + "/") or p.startswith(name + "/") for p in seen)
        ):
            raise ValueError(f"overlapping destination: {name}")
        seen.add(name)
        raw = _current(root, name)
        actual = digest(raw) if raw is not None else None
        if not item["owned"] or actual != item["original_sha256"]:
            raise ValueError(f"unowned or changed destination: {name}")
        if name in managed and actual != managed[name]:
            raise ValueError(f"managed file edited: {name}")
        if name not in managed and raw is not None and raw != item["content"].encode():
            raise ValueError(f"foreign destination: {name}")
    _current(root, MANIFEST)
    written = []
    try:
        for item in items:
            name = item["path"]
            destination = _path(root, name)
            write(destination, item["content"])
            if name in (".aikit/testing/pre-commit", ".aikit/testing/pre-push"):
                os.chmod(destination, destination.stat().st_mode | 0o111)
            if name != STARTER:
                managed[name] = digest(item["content"].encode())
            written.append(name)
        managed.pop(STARTER, None)
        write(_path(root, MANIFEST), json.dumps(managed, indent=2, sort_keys=True) + "\n")
    except OSError as exc:
        raise OSError(f"partial apply; completed {written}: {exc}") from exc
    return written


def install_hooks(root: Path) -> None:
    """Install only into an ordinary local checkout, without replacing foreign hooks."""
    root = Path(root)
    if root.is_symlink():
        raise ValueError("symlinked project root")
    root = root.resolve()
    git_dir = _path(root, ".git")
    if not git_dir.is_dir():
        raise ValueError("hook installation requires a local .git directory")

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
        )

    top = git("rev-parse", "--show-toplevel")
    configured = git("config", "--get-all", "core.hooksPath")
    if top.returncode or Path(top.stdout.strip()).resolve() != root:
        raise ValueError("project is not the local repository root")
    if configured.returncode != 1:
        raise ValueError("core.hooksPath configured or unavailable")
    managed = _manifest(root)
    for name in ("playbooks_lifecycle.py", "secret_shapes.py"):
        rel = f".aikit/testing/{name}"
        content = _current(root, rel)
        if content is None or managed.get(rel) != digest(content):
            raise ValueError("outgoing scanner missing or not managed")
    hooks = []
    for name in ("pre-commit", "pre-push"):
        source = _path(root, f".aikit/testing/{name}")
        target = _path(root, f".git/hooks/{name}")
        if not source.is_file():
            raise ValueError(f"missing hook source: {name}")
        content = source.read_text(encoding="utf-8")
        if managed.get(f".aikit/testing/{name}") != digest(content.encode("utf-8")):
            raise ValueError(f"hook source not managed or edited: {name}")
        if target.exists() and (
            not target.is_file() or target.read_text(encoding="utf-8") != content
        ):
            raise ValueError(f"foreign hook: {name}")
        hooks.append((target, content))
    for target, content in hooks:
        write(target, content)
        os.chmod(target, target.stat().st_mode | 0o111)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--kind", default="cli")
    parser.add_argument("--consent", action="store_true", help="authorize the approved write")
    parser.add_argument("--approved-sha256", help="sha256 from the reviewed area preview JSON")
    parser.add_argument(
        "--install-hooks", action="store_true", help="separately install managed hooks"
    )
    args = parser.parse_args()
    try:
        if args.install_hooks:
            if not args.consent:
                raise ValueError("--install-hooks requires --consent")
            install_hooks(args.project)
        else:
            result = propose(args.project, args.kind)
            print(json.dumps(result, indent=2))
            if args.consent:
                if args.approved_sha256 != result["sha256"]:
                    raise ValueError(
                        "approved preview sha256 missing or mismatched; review a fresh preview"
                    )
                if propose(args.project, args.kind)["sha256"] != args.approved_sha256:
                    raise ValueError("preview changed before apply; review a fresh preview")
                apply(args.project, result)
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"areas: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
