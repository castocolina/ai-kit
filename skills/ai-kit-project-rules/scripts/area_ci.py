"""Propose CI and architecture files. Never writes and never runs project commands."""

from __future__ import annotations

import hashlib
import importlib
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "area-ci"
MARKERS = {
    ".aikit/ci.mk": "# ai-kit:ci sha256={digest}",
    ".aikit/ci.gitlab.yml": "# ai-kit:ci sha256={digest}",
    ".github/workflows/ai-kit.yml": "# ai-kit:ci sha256={digest}",
    "scripts/check-arch.py": "# ai-kit:ci sha256={digest}",
    "scripts/check-ci.py": "# ai-kit:ci sha256={digest}",
    "docs/run-book/ci.md": "<!-- ai-kit:runbook topic=ci sha256={digest} -->",
}

GITHUB = """name: ai-kit CI
on:
  push:
    branches: ['**']
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
        with:
          fetch-depth: 0
          persist-credentials: false
      - run: make test-ci
"""
GITLAB = """ai-kit-test:
  variables:
    GIT_DEPTH: "0"
  script:
    - make test-ci
"""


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


def propose(root: Path, *, kind: str = "cli") -> dict:
    """Return managed CI proposals without running project commands or writing files."""
    root = Path(root)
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
    checks = [
        "CI runs make test-ci: validate, then the CI test selector (including architecture)",
        "requires root Makefile to include .aikit/ci.mk, Python 3, make and project test tools",
        "CI configuration is proposed without executing project commands",
    ]
    unresolved = []
    gitlab = (root / ".gitlab-ci.yml").is_file() or (root / ".gitlab-ci.yaml").is_file()
    workflows = root / ".github" / "workflows"
    github = workflows.is_dir() and any(
        path.suffix in {".yml", ".yaml"} for path in workflows.iterdir()
    )
    if github or not gitlab:
        proposals.append(_proposal(root, ".github/workflows/ai-kit.yml", GITHUB))
    if gitlab:
        fragment = ".aikit/ci.gitlab.yml"
        proposals.append(_proposal(root, fragment, GITLAB))
        skill = str(Path(__file__).resolve().parents[1])
        sys.path.insert(0, skill)
        ci_parse = importlib.import_module("ai_kit_project_rules_cicd.ci_parse")
        included = ci_parse.local_include_sites(str(root))
        unresolved.extend(included["unresolved"])
        if fragment not in included:
            unresolved.append(f"pending: add a local include for {fragment} to GitLab root CI")
        checks.append(
            "GitLab local include reading is static; "
            "conditions and remote includes are not verified"
        )
    return {"proposals": proposals, "checks": checks, "unresolved": unresolved}
