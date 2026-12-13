"""Propose CI and architecture files. Never writes and never runs project commands."""

from __future__ import annotations

import hashlib
import importlib
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "area-ci"
MARKERS = {
    ".aikit/ci.mk": "# ai-kit:ci sha256={digest}",
    "scripts/check-arch.py": "# ai-kit:ci sha256={digest}",
    "scripts/check-ci.py": "# ai-kit:ci sha256={digest}",
    "docs/run-book/ci.md": "<!-- ai-kit:runbook topic=ci sha256={digest} -->",
}


def _marker(relative: str, body: str) -> str:
    digest = hashlib.sha256(body.encode()).hexdigest()
    return MARKERS[relative].format(digest=digest) + "\n" + body


def _proposal(root: Path, relative: str, body: str) -> dict:
    path = root / relative
    content = _marker(relative, body)
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != root):
        return {"path": relative, "original_sha256": None, "content": content, "owned": False}
    if not path.exists():
        return {"path": relative, "original_sha256": None, "content": content, "owned": True}
    if not path.is_file():
        return {"path": relative, "original_sha256": None, "content": content, "owned": False}
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    header, separator, old = raw.partition(b"\n")
    expected = hashlib.sha256(old).hexdigest()
    wanted = MARKERS[relative].format(digest=expected)
    owned = bool(separator and header.decode("utf-8", "replace") == wanted)
    return {"path": relative, "original_sha256": digest, "content": content, "owned": owned}


def _targets(root: Path) -> set[str]:
    makefile = root / "Makefile"
    text = makefile.read_text(encoding="utf-8") if makefile.is_file() else ""
    names = set()
    for line in text.splitlines():
        if ":" in line[:40]:
            names.add(line.split(":", 1)[0].strip())
    return names


def _jobs(kind: str, targets: set[str]) -> list[str]:
    steps = ["make validate", "make test"]
    if "image" in targets or "docker-build" in targets:
        steps.append("make image")
    if kind != "cli" and "deploy" in targets:
        steps.append("make deploy")
    return steps


def _workflow(existing: str, steps: list[str]) -> str:
    job = ["  validate:", "    runs-on: ubuntu-latest", "    steps:"]
    job.extend(f"      - run: {step}" for step in steps)
    block = "\n".join(job) + "\n"
    if not existing.strip():
        return "name: ci\njobs:\n" + block
    if "\njobs:" in "\n" + existing:
        return existing.rstrip() + "\n" + block
    return existing.rstrip() + "\njobs:\n" + block


def _workflow_path(root: Path) -> str | None:
    directory = root / ".github" / "workflows"
    if not directory.is_dir():
        return None
    names = sorted(path.name for path in directory.iterdir() if path.suffix in {".yml", ".yaml"})
    return f".github/workflows/{names[0]}" if names else None


def propose(root: Path, *, kind: str = "cli") -> dict:
    """Return CI proposals. `kind` selects deploy jobs; it never writes."""
    root = Path(root)
    targets = _targets(root)
    steps = _jobs(kind, targets)
    managed = (
        "scripts/check-arch.py",
        "scripts/check-ci.py",
        ".aikit/ci.mk",
        "docs/run-book/ci.md",
    )
    proposals = [
        _proposal(root, relative, (ASSETS / Path(relative).name).read_text(encoding="utf-8"))
        for relative in managed
    ]
    workflow = _workflow_path(root)
    if workflow:
        current = (root / workflow).read_text(encoding="utf-8")
        desired = _workflow(current, steps)
        proposals.append({
            "path": workflow,
            "original_sha256": hashlib.sha256(current.encode()).hexdigest(),
            "content": desired,
            "owned": False,
        })
    checks = [
        "local checks: scripts/check-ci.py, scripts/check-arch.py",
        "make order: validate, test (arch-test included)",
    ]
    unresolved = ["pending: actions/checkout has no verified immutable revision"]
    gitlab = (root / ".gitlab-ci.yml").is_file() or (root / ".gitlab-ci.yaml").is_file()
    if gitlab:
        skill = str(Path(__file__).resolve().parents[1])
        sys.path.insert(0, skill)
        ci_parse = importlib.import_module("ai_kit_project_rules_cicd.ci_parse")
        included = ci_parse.local_include_sites(str(root))
        unresolved.extend(included["unresolved"])
        checks.append("gitlab local includes read: " + ", ".join(
            name for name in included if name != "unresolved") or "none")
    return {"proposals": proposals, "checks": checks, "unresolved": unresolved}
