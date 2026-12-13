#!/usr/bin/env python3
"""One entry for a domain check, the aggregate audit, bootstrap, and the four modes.

Fold stays at scripts/fold.py. This module does not rewrite checker or bootstrap logic.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import runpy
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ai_kit_project_rules_all.dispatch import DOMAIN_ORDER

MODES = ("strong", "delegated", "serial", "weak")
_HERE = Path(__file__).resolve().parent
_BOOTSTRAP = _HERE / "scripts" / "bootstrap.py"
_FOLD = _HERE / "scripts" / "fold.py"
_GENERATE = _HERE / "scripts" / "generate_cmd.py"


def _load(name):
    return importlib.import_module(f"ai_kit_project_rules_{name}.cli")


def _check_domain(domain, repo_root):
    try:
        return _load(domain).check(repo_root)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return {"domain": domain, "status": "failed", "error": str(exc)}


def _readme_assessment(repo_root):
    path = Path(repo_root) / "README.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError):
        return {"path": "README.md", "status": "absent"}
    except (OSError, UnicodeError):
        return {"path": "README.md", "status": "unreadable"}
    headings = [line[2:].strip() for line in text.splitlines() if line.startswith("## ")]
    return {
        "path": "README.md",
        "status": "present",
        "has_title": text.startswith("# "),
        "headings": headings,
        "checklist": "references/assessment.md",
    }


def audit(repo_root, *, serial=False):
    """Read-only aggregate: domain checks, instruction links, README shape."""
    if serial:
        domains = {domain: _check_domain(domain, repo_root) for domain in DOMAIN_ORDER}
    else:
        try:
            with ThreadPoolExecutor(max_workers=len(DOMAIN_ORDER)) as executor:
                rows = list(executor.map(
                    lambda domain: _check_domain(domain, repo_root), DOMAIN_ORDER
                ))
        except (OSError, RuntimeError):
            domains = {domain: _check_domain(domain, repo_root) for domain in DOMAIN_ORDER}
        else:
            domains = dict(zip(DOMAIN_ORDER, rows, strict=True))
    links = []
    agents = domains.get("agents")
    if isinstance(agents, dict):
        links = agents.get("links", [])
    return {
        "domains": domains,
        "links": links,
        "readme": _readme_assessment(repo_root),
        "failed": [name for name, row in domains.items() if row.get("status") == "failed"],
    }


def _bootstrap_module():
    scripts = str(_BOOTSTRAP.parent)
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    return runpy.run_path(str(_BOOTSTRAP), run_name="ai_kit_bootstrap")


def migration_report(repo_root):
    """Read-only: which project Claude files bootstrap would migrate. Writes nothing."""
    root = Path(repo_root)
    names = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
    present = [name for name in names if (root / name).exists()]
    return {
        "needs_migration": bool(present),
        "files": present,
        "consent": "python3 <skill>/scripts/bootstrap.py --project <repo> --consent",
    }


def _assignments():
    root = Path()
    return {
        "agents": root / "AGENTS.md",
        "makefile": root / "Makefile",
        "precommit": root / ".pre-commit-config.yaml",
        "arch": root / "tests" / "test_arch.py",
        "docker": root / "docker-compose.yml",
        "cicd": root / ".github" / "workflows" / "ci.yml",
    }


def _reject_shared(assignments):
    seen = {}
    for domain, path in assignments.items():
        for prior, owner in seen.items():
            if path == prior or path in prior.parents or prior in path.parents:
                raise ValueError(f"shared path {path}: {owner} and {domain}")
        seen[path] = domain


def _runbook_edited(path):
    module = _bootstrap_module()
    if not path.is_file():
        return False
    current = path.read_text(encoding="utf-8")
    header, sep, body = current.partition("\n")
    if not sep:
        return True
    expected = module["hashlib"].sha256(body.encode()).hexdigest()
    return header != f"<!-- ai-kit:runbook topic=instruction-files sha256={expected} -->"


def _apply_strong(repo_root):
    """Deterministic fixes the checkers already expose. Never writes a user-edited runbook."""
    root = Path(repo_root)
    runbook = root / "docs" / "run-book" / "instruction-files.md"
    proposals = {domain: _load(domain).remediate(repo_root) for domain in DOMAIN_ORDER}
    if _runbook_edited(runbook):
        return {"applied": [], "kept": ["docs/run-book/instruction-files.md"],
                "proposals": proposals}
    before = runbook.read_bytes() if runbook.is_file() else None
    module = _bootstrap_module()
    module["runbook"](root.resolve())
    changed = runbook.is_file() and runbook.read_bytes() != before
    return {"applied": ["instruction-files"] if changed else [], "kept": [],
            "proposals": proposals}


def _template(domain, finding_count):
    return (
        f"# {domain}\n\n"
        f"pending: judgement for {domain} ({finding_count} checker rows). "
        "Do not treat this file as a decision.\n"
    )


def run_mode(mode, repo_root, *, assignments=None, workers=None, mutate=False):
    """strong, delegated, serial, or weak. mutate is the authorization to write."""
    if mode not in MODES:
        raise ValueError(f"unknown mode: {mode}")
    report = audit(repo_root, serial=mode == "serial")
    report["mode"] = mode
    report["mutated"] = False
    if mode == "weak":
        report["templates"] = {
            domain: _template(domain, len(row.get("workflow", row.get("remediate", [])) or []))
            if isinstance(row, dict) else _template(domain, 0)
            for domain, row in report["domains"].items()
        }
        report["model"] = "weak: templates only, every judgement labeled pending"
        return report
    if not mutate:
        report["writes"] = "refused until authorized"
        return report
    if mode == "strong":
        report["result"] = _apply_strong(repo_root)
        report["mutated"] = bool(report["result"]["applied"])
        return report
    if mode == "serial":
        report["order"] = list(DOMAIN_ORDER)
        report["writes"] = "refused: serial mode is the read-only fallback"
        return report
    chosen = assignments if assignments is not None else _assignments()
    root = Path(repo_root).resolve()
    chosen = {domain: (root / path).resolve() for domain, path in chosen.items()}
    if any(not path.is_relative_to(root) for path in chosen.values()):
        raise ValueError("assignment leaves repository")
    _reject_shared(chosen)
    if assignments is not None and any(path.exists() for path in chosen.values()):
        raise ValueError("refusing existing assignment destination")
    if workers is not None and len(workers) != len(set(workers)):
        raise ValueError("second writer for one domain")
    runbook = Path(repo_root) / "docs" / "run-book" / "instruction-files.md"
    if runbook.is_file() and _runbook_edited(runbook):
        raise ValueError("refusing write into user-edited runbook")
    report["assignments"] = {domain: os.fspath(path) for domain, path in chosen.items()}
    report["mutated"] = False
    report["writes"] = "authorized disjoint paths recorded; files unchanged by this entry"
    return report


def _print(payload):
    print(json.dumps(payload, indent=2))


def _repo(args):
    parser = argparse.ArgumentParser(prog=args[0], allow_abbrev=False)
    parser.add_argument("repo_root", nargs="?")
    parser.add_argument("--project", action="append", metavar="DIR")
    options = parser.parse_args(args[1:])
    if options.project and (options.repo_root is not None or len(options.project) != 1):
        parser.error("specify the repository once, as repo_root or --project DIR")
    root = options.project[0] if options.project else options.repo_root
    if root is None:
        root = "."
    if not root or not Path(root).is_dir():
        parser.error(f"repository is not a directory: {root!r}")
    return root


def _mode_command(args):
    if len(args) < 3 or args[1] not in MODES:
        print("usage: mode strong|delegated|serial|weak REPO [--mutate]", file=sys.stderr)
        return 2
    try:
        parser = argparse.ArgumentParser(prog="mode")
        parser.add_argument("mode", choices=MODES)
        parser.add_argument("repo")
        parser.add_argument("--mutate", action="store_true")
        parser.add_argument("--assign", action="append", default=[])
        options = parser.parse_args(args[1:])
        assignments = {}
        for item in options.assign:
            domain, sep, path = item.partition("=")
            if not sep or domain not in DOMAIN_ORDER or not path:
                raise ValueError(f"invalid assignment: {item}")
            if domain in assignments:
                raise ValueError(f"second writer for {domain}")
            assignments[domain] = path
        if assignments and options.mode != "delegated":
            raise ValueError("assignments require delegated mode")
        _print(run_mode(options.mode, options.repo, assignments=assignments or None,
                        mutate=options.mutate))
    except ValueError as exc:
        print(f"mode: {exc}", file=sys.stderr)
        return 1
    return 0


def _check_command(args):
    command, domain = args[0], args[1] if len(args) > 1 else "all"
    if command not in ("check", "remediate"):
        print(f"unknown subcommand: {command}", file=sys.stderr)
        return 2
    if domain not in (*DOMAIN_ORDER, "all"):
        print(f"unknown domain: {domain}", file=sys.stderr)
        return 2
    target = "all" if domain == "all" else domain
    return _load(target).main([command, *args[2:]])


def _usage() -> None:
    print(
        "usage: ai-kit-project-rules.py check|remediate [domain|all] [repo_root]\n"
        "       ai-kit-project-rules.py audit [repo_root | --project DIR]\n"
        "       ai-kit-project-rules.py migration [repo_root | --project DIR]\n"
        "       ai-kit-project-rules.py bootstrap --project DIR "
        "--consent|--audit [--host NAME]\n"
        "       ai-kit-project-rules.py generate --project DIR "
        "--facts JSON [--preview|--consent] [--advice JSON]\n"
        "       ai-kit-project-rules.py audit-generated --project DIR\n"
        "       ai-kit-project-rules.py mode strong|delegated|serial|weak REPO "
        "[--mutate] [--assign domain=path]...\n"
        "       ai-kit-project-rules.py areas --project DIR "
        "[--kind KIND] [--consent --approved-sha256 SHA256 | --install-hooks --consent]\n"
        "       ai-kit-project-rules.py playbooks list|show|propose|counts|diff|hook-target|"
        "redacted-search|markers|inventory|classify|scan|group ...\n"
        "       ai-kit-project-rules.py fold ...  (scripts/fold.py)"
    )


def _playbooks_command(args: list[str]) -> int:
    routes = {
        **dict.fromkeys(("list", "show", "propose"), "playbooks.py"),
        **dict.fromkeys(("counts", "diff", "hook-target"), "playbooks_close.py"),
        **dict.fromkeys(("redacted-search", "markers"), "playbooks_evidence.py"),
        **dict.fromkeys(("inventory", "classify", "scan", "group"), "playbooks_lifecycle.py"),
    }
    if len(args) < 2 or args[1] not in routes:
        print("unknown playbooks subcommand", file=sys.stderr)
        return 2
    path = _HERE / "scripts" / routes[args[1]]
    return subprocess.call([sys.executable, str(path), *args[1:]])


def main(args: list[str]) -> int:
    if not args or args[0] in ("-h", "--help"):
        _usage()
        return 0
    command = args[0]
    scripts = {
        "bootstrap": (_BOOTSTRAP, []),
        "fold": (_FOLD, []),
        "generate": (_GENERATE, ["generate"]),
        "audit-generated": (_GENERATE, ["audit"]),
        "areas": (_HERE / "scripts" / "areas.py", []),
    }
    if command == "playbooks":
        return _playbooks_command(args)
    if command in scripts:
        path, extra = scripts[command]
        return subprocess.call([sys.executable, str(path), *extra, *args[1:]])
    if command in ("audit", "migration"):
        _print(audit(_repo(args)) if command == "audit" else migration_report(_repo(args)))
        return 0
    if command == "mode":
        return _mode_command(args)
    return _check_command(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
