#!/usr/bin/env python3
"""Read-only close checks: fresh verdict counts and owned-resource comparison.

Nothing here kills a process, deletes a file, opens a socket or writes. The
operator rechecks each identity and runs a removal command themselves. A PID
or path that appears only in a diff or an untrusted record is never owned.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

HOOK_TARGETS = {
    "unittest": "make test-unit",
    "unittest-wizard": "make test-integration",
    "pyright": "make pyright",
    "vulture": "make vulture",
    "shellcheck": "make shellcheck",
    "ruff": "make ruff",
    "pylint": "make pylint",
    "py-compile": "make py-compile",
    "check-dogfood": "make check-dogfood",
}
_KINDS = ("process", "container", "browser", "lock", "temp", "scratch", "swap", "untracked")


def hook_target(hook_name: str) -> str | None:
    """The Makefile target that re-runs one failed hook, or None when unmapped."""
    return HOOK_TARGETS.get(hook_name)


def fresh_counts(verdict: Path, summary: Path, draft: Path | None = None) -> dict:
    """Re-read evidence and an optional close draft; unknown fields stay unresolved."""
    unresolved: list[str] = []
    found: dict[str, int] = {}
    verdicts: dict[str, str] = {}
    parsed: dict[str, dict[str, int]] = {}
    paths = [("verdict", verdict), ("summary", summary)]
    if draft is not None:
        paths.append(("draft", draft))
    for label, path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            unresolved.append(f"{label}: unreadable ({exc.__class__.__name__})")
            continue
        counts = _counts(text)
        if counts is None:
            unresolved.append(f"{label}: no counts")
        else:
            parsed[label] = counts
            found[label] = counts["total"]
            found.update({f"{label}.{key}": value for key, value in counts.items()})
        matches = re.findall(r"(?im)^\s*(?:status|verdict):\s*([^\r\n]+?)\s*$", text)
        if len(matches) == 1:
            verdicts[label] = matches[0].strip(' "\'').lower()
        else:
            unresolved.append(f"{label}: verdict missing or ambiguous")
    for label in ("summary", "draft"):
        if label in parsed and "verdict" in parsed and parsed[label] != parsed["verdict"]:
            unresolved.append(f"counts differ: verdict {parsed['verdict']} {label} {parsed[label]}")
        if label in verdicts and "verdict" in verdicts and verdicts[label] != verdicts["verdict"]:
            unresolved.append(
                f"verdicts differ: verdict {verdicts['verdict']} {label} {verdicts[label]}"
            )
    return {"counts": found, "verdicts": verdicts, "unresolved": unresolved}


def _counts(text: str) -> dict[str, int] | None:
    for line in text.splitlines():
        if line.startswith("counts:"):
            try:
                data = json.loads(line.split(":", 1)[1])
            except json.JSONDecodeError:
                return None
            if not isinstance(data, dict):
                return None
            out = {}
            for key, value in data.items():
                if isinstance(value, bool) or not isinstance(value, int):
                    return None
                out[str(key)] = value
            return out if "total" in out else None
    match = re.search(r"(?im)^\s*score:\s*(\d+)\s*/\s*(\d+)\b", text)
    if match:
        return {"total": int(match.group(2)), "verified": int(match.group(1))}
    return None


def untracked_files(root: Path) -> dict:
    """Report untracked, non-ignored files. Never stages, deletes or edits them."""
    try:
        result = subprocess.run(
            ['git', '-C', str(root), 'status', '--porcelain=v1', '--untracked-files=all', '-z'],
            capture_output=True, text=True, check=False, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        reason = exc.__class__.__name__
        return {'untracked': [], 'unresolved': [f'untracked scan unavailable ({reason})']}
    if result.returncode:
        return {'untracked': [], 'unresolved': ['untracked scan unavailable']}
    paths = [item[3:] for item in result.stdout.split('\0') if item.startswith('?? ')]
    return {'untracked': paths, 'unresolved': []}


def compare_snapshots(start: Path, close: Path, ledger: Path | None = None) -> dict:
    """Diff two snapshot files against an explicit owned ledger. Read-only."""
    unresolved: list[str] = []
    try:
        before = _load(start)
        after = _load(close)
    except (OSError, ValueError) as exc:
        return {"leftovers": [], "unresolved": [f"snapshot unreadable ({exc})"]}
    owned = _ledger(ledger, unresolved)
    leftovers = []
    for kind in _KINDS:
        leftovers.extend(_kind_rows(kind, before, after, owned, unresolved))
    return {"leftovers": leftovers, "unresolved": unresolved}


def _valid_fingerprint(kind, identity, fingerprint) -> bool:
    parts = fingerprint.split(":") if isinstance(fingerprint, str) else []
    process_proof = (kind == "process" and len(parts) == 2 and parts[0] == "start"
                     and parts[1].isascii() and parts[1].isdecimal() and int(parts[1]) > 0
                     and identity.isascii() and identity.isdecimal() and int(identity) > 0)
    file_proof = (kind in {"temp", "scratch", "lock", "untracked"} and len(parts) == 4
                  and parts[0] == "dev" and parts[2] == "ino"
                  and all(part.isascii() and part.isdecimal() for part in (parts[1], parts[3])))
    return process_proof or file_proof


def _kind_rows(kind, before, after, owned, unresolved) -> list[dict]:
    prior = before.get(kind, [])
    current = after.get(kind, [])
    if not isinstance(prior, list) or not isinstance(current, list):
        unresolved.append(f"{kind}: invalid rows")
        return []
    seen = {
        item.get("id") for item in prior
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    rows = []
    for item in current:
        if not isinstance(item, dict):
            unresolved.append(f"{kind}: invalid row")
            continue
        identity = item.get("id")
        if not isinstance(identity, str):
            unresolved.append(f"{kind}: item without an id")
            continue
        pre_existing = identity in seen
        proof = owned.get((kind, identity))
        fingerprint = item.get("fingerprint")
        if not (proof and proof.get("fingerprint") == fingerprint
                and _valid_fingerprint(kind, identity, fingerprint)):
            proof = None
        rows.append({
            "kind": kind,
            "id": identity,
            "pre_existing": pre_existing,
            "owned": proof is not None and not pre_existing,
            "bytes": item.get("bytes"),
            "inodes": item.get("inodes"),
            "removal": _removal(kind, identity, proof) if proof and not pre_existing else None,
        })
        if proof is None:
            unresolved.append(f"{kind} {identity}: not in the owned ledger; report only")
        elif pre_existing:
            unresolved.append(f"{kind} {identity}: existed at start; report only")
    return rows


def _load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("snapshot is not an object")
    return data


def _ledger(path: Path | None, unresolved: list[str]) -> dict[tuple[str, str], dict]:
    if path is None:
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        unresolved.append(f"ledger unreadable ({exc.__class__.__name__})")
        return {}
    if not isinstance(data, dict) or data.get("trusted") is not True:
        unresolved.append("ledger is not marked trusted; nothing is owned")
        return {}
    out = {}
    items = data.get("owned", [])
    if not isinstance(items, list):
        unresolved.append("ledger: invalid owned rows")
        return {}
    for item in items:
        if not isinstance(item, dict):
            continue
        kind, identity = item.get("kind"), item.get("id")
        if isinstance(kind, str) and isinstance(identity, str):
            out[(kind, identity)] = item
    return out


def _removal(kind: str, identity: str, proof: dict) -> str:
    """A command the operator may run after rechecking. Never executed here."""
    action = proof.get("action")
    quoted = shlex.quote(identity)
    if action == "move-under-tmp" and kind != "process":
        return f"mv -- {quoted} tmp/"
    if kind == "untracked":
        return f"git status -- {quoted}  # then move under tmp/, ignore or commit"
    if kind == "temp":
        return f"rm -- {quoted}  # recheck the file identity first"
    if kind == "process":
        return f"kill -- {quoted}  # recheck process start time first"
    return f"# report {kind} {identity}; no generic removal"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="playbooks_close.py")
    sub = parser.add_subparsers(dest="command", required=True)
    counts = sub.add_parser("counts")
    counts.add_argument("--verdict", required=True, type=Path)
    counts.add_argument("--summary", required=True, type=Path)
    counts.add_argument("--draft", type=Path)
    diff = sub.add_parser("diff")
    diff.add_argument("--start", required=True, type=Path)
    diff.add_argument("--close", required=True, type=Path)
    diff.add_argument("--ledger", type=Path)
    hook = sub.add_parser("hook-target")
    hook.add_argument("name")
    scan = sub.add_parser("untracked")
    scan.add_argument("--root", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "counts":
        payload = fresh_counts(args.verdict, args.summary, args.draft)
    elif args.command == "untracked":
        payload = untracked_files(args.root)
    elif args.command == "diff":
        payload = compare_snapshots(args.start, args.close, args.ledger)
    else:
        target = hook_target(args.name)
        payload = {"hook": args.name, "target": target, "unresolved": [] if target else [
            f"{args.name}: no mapped target; do not run make validate",
        ]}
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
