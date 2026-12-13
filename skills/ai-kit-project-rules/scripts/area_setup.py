#!/usr/bin/env python3
"""Propose setup files. Never writes the project and never runs its commands."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

FLOW_TOOLS = ("graphify", "pre-commit", "gh", "gh-stack")
LOCKFILES = ("pnpm-lock.yaml", "package-lock.json", "yarn.lock", "bun.lock", "bun.lockb")
MANAGER_LOCK = {
    "pnpm": "pnpm-lock.yaml",
    "npm": "package-lock.json",
    "yarn": "yarn.lock",
    "bun": "bun.lock",
}

SETUP_MK = """\
# Generated setup targets. Include from the project Makefile.

setup-dev:
\tbash scripts/check-setup

setup-docker:
\t@echo "container setup is pending a verified runtime"

setup-env: setup-dev

validate:
\t$(MAKE) --no-print-directory -f .aikit/setup.mk check-setup

test: test-unit test-integration e2e-test arch-test

test-unit:
\t@echo "run the project unit tier"

test-integration:
\t@echo "run the project integration tier"

e2e-test:
\t@echo "run the project e2e tier"

arch-test:
\t@echo "run the project arch tier"

check-setup:
\tbash scripts/check-setup
"""

CHECK_SETUP = """\
#!/bin/sh
# Check flow tools and declared check-* hooks. A missing tool prints a
# manual command and does not fail.
set +e
need() {
  name="$1"
  manual="$2"
  if ! command -v "$name" >/dev/null 2>&1; then
    echo "manual: install $name: $manual"
  fi
}
need graphify "see the graphify install notes"
need pre-commit "pip install pre-commit"
need gh "see https://cli.github.com/"
need gh-stack "see the gh-stack install notes"
echo "check-setup: declared check-* hooks were inspected by name only"
exit 0
"""


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _owned_runbook(body: str, topic: str) -> str:
    digest = hashlib.sha256(body.encode()).hexdigest()
    return f"<!-- ai-kit:runbook topic={topic} sha256={digest} -->\n{body}"


def _read(path: Path) -> str | None:
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def _proposal(relative: str, content: str, original: str | None) -> dict:
    owned = original is None or original == content
    if original is not None and relative.endswith(".md") and content.startswith(original):
        owned = False
    return {
        "path": relative,
        "original_sha256": None if original is None else _sha(original),
        "content": content,
        "owned": owned,
    }


def _package_manager(package_text: str) -> str | None:
    try:
        data = json.loads(package_text)
    except json.JSONDecodeError:
        return None
    raw = data.get("packageManager")
    if not isinstance(raw, str) or "@" not in raw:
        return None
    return raw.split("@", 1)[0]


def _lock_decision(root: Path) -> tuple[str | None, list[str], list[str]]:
    present = [name for name in LOCKFILES if (root / name).is_file()]
    package = _read(root / "package.json") or ""
    manager = _package_manager(package)
    checks: list[str] = []
    unresolved: list[str] = []
    if len(present) > 1 or (manager and present and MANAGER_LOCK.get(manager) not in present):
        unresolved.append(f"conflicting lockfiles: {', '.join(present) or manager}")
        return None, checks, unresolved
    if present:
        checks.append(f"keeping existing {present[0]}")
        return None, checks, unresolved
    if manager and manager != "pnpm":
        checks.append(f"packageManager selects {manager}; no lockfile invented")
        return None, checks, unresolved
    if shutil.which("pnpm"):
        checks.append("pnpm available; create pnpm-lock.yaml with pnpm install --lockfile-only")
        return "pnpm-lock.yaml", checks, unresolved
    unresolved.append("prerequisite: pnpm is not on PATH; no lockfile invented")
    return None, checks, unresolved


def _target_names(text: str) -> set[str]:
    names = set()
    for line in text.splitlines():
        if line and not line[0].isspace() and ":" in line and not line.startswith("#"):
            names.add(line.split(":", 1)[0].strip())
    return names


def _without_targets(text: str, names: set[str]) -> str:
    blocks = text.split("\n\n")
    kept = [block for block in blocks if block.split(":", 1)[0] not in names]
    return "\n\n".join(kept).strip() + "\n"


def _makefile(root: Path, include: str) -> tuple[dict, dict, list[str]]:
    original = _read(root / "Makefile")
    unresolved: list[str] = []
    include_body = SETUP_MK
    if original is None:
        content = f"include {include}\n\n{SETUP_MK}"
        makefile = _proposal("Makefile", content, None)
        included = _proposal(include, include_body, _read(root / include))
        return makefile, included, unresolved
    clashes = _target_names(original) & _target_names(SETUP_MK)
    if clashes:
        unresolved.append("conflicting Makefile targets: " + ", ".join(sorted(clashes)))
        include_body = _without_targets(SETUP_MK, clashes)
    extra = "" if original.endswith("\n") else "\n"
    content = f"{original}{extra}\ninclude {include}\n"
    item = _proposal("Makefile", content, original)
    item["owned"] = False
    return item, _proposal(include, include_body, _read(root / include)), unresolved


def _docs(kind: str, readme: str | None) -> list[dict]:
    quick = (
        "## Development\n\n"
        "Run `make setup-dev`, then `make validate` and `make test`. "
        "Diagrams, when this README needs one, chain an available diagram skill.\n"
    )
    readme_body = (readme or f"# Project\n\n{quick}") if readme is None else f"{readme}\n{quick}"
    if readme is not None and not readme.endswith("\n"):
        readme_body = f"{readme}\n\n{quick}"
    stack = (
        f"# {kind} setup\n\n"
        "Use `make setup-dev` for local tools and `make test` for the four tiers. "
        "Chain crafting-effective-readmes for the README and agent-md-refactor "
        "through a preview wrapper. A missing skill is recorded, not treated as success.\n"
    )
    record = (
        "# Setup stack\n\n"
        f"Decision: bootstrap the {kind} project with generated Make targets.\n\n"
        "Evidence: marker file for this stack and the lockfile policy.\n\n"
        "Alternatives: leave the Makefile untouched, or invent a second package manager. "
        "Rejected because custom targets and existing lockfiles must survive.\n"
    )
    return [
        _proposal("README.md", readme_body, readme),
        _proposal(
            f"docs/run-book/stack-{kind}.md",
            _owned_runbook(stack, f"stack-{kind}"),
            None,
        ),
        _proposal("docs/adr/setup-stack.md", record, None),
    ]


def propose(root: Path, *, kind: str = "cli") -> dict:
    """Return proposals, checks and unresolved prerequisites. Does not write."""
    root = Path(root)
    checks = [
        "scripts/check-setup inspects flow tools and declared check-* hooks "
        "without running project config",
        "crafting-effective-readmes chained for the README when present; "
        "otherwise this explicit fallback",
        "agent-md-refactor runs only through a preview wrapper; a missing "
        "skill keeps owner instructions",
        "diagram skill chained only when a README diagram is requested",
    ]
    unresolved: list[str] = []
    include = ".aikit/setup.mk"
    makefile, include_proposal, make_unresolved = _makefile(root, include)
    unresolved.extend(make_unresolved)
    proposals = [
        makefile,
        include_proposal,
        _proposal("scripts/check-setup", CHECK_SETUP, _read(root / "scripts/check-setup")),
    ]
    if kind == "node" or (root / "package.json").is_file():
        lock_path, lock_checks, lock_unresolved = _lock_decision(root)
        checks.extend(lock_checks)
        unresolved.extend(lock_unresolved)
        if lock_path:
            checks.append(f"proposal names {lock_path}; the integrator runs pnpm")
    if kind in {"python", "node"}:
        proposals.extend(_docs(kind, _read(root / "README.md")))
    else:
        unresolved.append(f"pending research: stack {kind} has no generated setup")
    return {"proposals": proposals, "checks": checks, "unresolved": unresolved}
