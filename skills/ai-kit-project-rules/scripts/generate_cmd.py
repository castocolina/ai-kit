"""Generate and audit the owned AGENTS.md block. Imported only by the CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import bootstrap
import generated_rules
import rules_audit
import rules_policy

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def _flag(args, name):
    if name not in args:
        raise ValueError(f"missing {name}")
    return args[args.index(name) + 1]


def _facts(args):
    payload = json.loads(_flag(args, "--facts"))
    if not isinstance(payload, dict):
        raise ValueError("facts must be an object")
    return payload


def _project(args):
    return Path(_flag(args, "--project")).resolve()


def _advice(args, facts):
    raw = json.loads(_flag(args, "--advice")) if "--advice" in args else None
    return rules_policy.advise(facts, raw)


def _existing(project):
    agents = project / "AGENTS.md"
    if agents.is_file() and not agents.is_symlink():
        return agents.read_text(encoding="utf-8")
    return ""


def generate(args) -> int:
    """Preview, or with --consent write the block and the two runbooks."""
    project = _project(args)
    facts = _facts(args)
    advice = _advice(args, facts)
    body = rules_policy.render(facts)
    proposed = generated_rules.propose(_existing(project), body)
    if "--preview" in args:
        print(json.dumps({
            "status": proposed.status, "advice": advice, "text": proposed.text,
        }, indent=2))
        return 0
    if "--consent" not in args:
        raise ValueError("explicit --consent required before writing generated rules")
    result = generated_rules.apply(project, body, consent=True)
    for topic in ("vertical-slices", "decisions"):
        source = (ASSETS / f"{topic}.md").read_text(encoding="utf-8")
        bootstrap.runbook_topic(project, topic, source)
    print(json.dumps({"status": result.status, "advice": advice}, indent=2))
    return 0 if result.status != "refused" else 1


def audit(args) -> int:
    """Read-only ownership and language report. Lines lead with the plain title."""
    project = _project(args)
    agents = project / "AGENTS.md"
    text = agents.read_text(encoding="utf-8") if agents.is_file() else ""
    block = generated_rules.propose(text, None).status
    findings = rules_audit.audit_language(agents, None)
    if block == "conflict":
        findings.insert(0, {
            "title": "Generated block was edited",
            "label": "conflict",
            "location": "AGENTS.md",
        })
    lines = [rules_audit.format_finding(row) for row in findings]
    print(json.dumps({"block": block, "findings": findings, "lines": lines}, indent=2))
    return 0


def main(argv) -> int:
    if argv and argv[0] == "generate" and any(arg in ("-h", "--help") for arg in argv[1:]):
        print("usage: generate --project DIR --facts JSON [--preview|--consent] [--advice JSON]")
        return 0
    try:
        if argv and argv[0] == "audit":
            return audit(argv[1:])
        return generate(argv[1:] if argv else argv)
    except (OSError, ValueError, json.JSONDecodeError, IndexError) as exc:
        print(f"generate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
