"""Generate and audit the owned AGENTS.md block. Imported only by the CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import bootstrap
import generated_rules
import rules_audit
import rules_policy

SKILL = Path(__file__).resolve().parents[1]
ASSETS = SKILL / "assets"
ADR = "docs/adr/ai-kit-commit-fold.md"


def _adr(project):
    policy = (SKILL / "references/folding-policy.md").read_text(encoding="utf-8")
    policy = policy.split("\n\n", 2)[2]
    body = (
        "# Commit folding\n\n## Status\n\nAccepted.\n\n"
        "## Context\n\nUnit branches need reviewable, tested logical commits.\n\n"
        "## Decision\n\nUse the ai-kit-commit-fold GSD capability shipped with "
        "ai-kit-project-rules at project scope only. During authorized setup, follow the "
        "skill-relative `references/gsd-install.md` disclosure and install steps: show "
        "the owner the disclosure, then install with project scope only after approval "
        "and re-check the installation. Do this during setup, not as a start preflight. "
        "The canonical policy is the skill-relative `references/folding-policy.md`, "
        "reproduced below. "
        "Use the ai-kit-project-rules fold tools for unit commit folding. "
        "When the skill and its tools are available, follow its unit flow with the "
        "appropriate selector (`--phase N`, `--plan FILE`, or `--unit-id ID`): "
        "check push consent, `fold.py start`, `fold.py boundary --point plan`, "
        "then `fold.py guard` and verify the current branch before execution. "
        "Use `fold.py checkpoint` after each chunk (`--final` on the last); it "
        "folds locally and pushes when authorized and there is something to push. "
        "After verification, follow the Unit flow PR check in skill-relative "
        "`references/fold.md` using read-only PR and remote state before deciding "
        "whether to run `fold.py ready`. An MVP target push expects no PR and no `ready`. "
        "Run `fold.py merge-chain` only when the owner asks. Consult the skill's "
        "fold reference for prerequisites and exceptions. This decision does not "
        "install or run the tools.\n\n"
        "## Folding policy\n\n" + policy
    )
    status, text = bootstrap.owned_document(project, ADR, "ai-kit-commit-fold", body)
    return {"path": ADR, "status": status, "text": text}, body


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
        return agents.read_bytes().decode("utf-8")
    return ""


def generate(args) -> int:
    """Preview, or with --consent write the block and the two runbooks."""
    project = _project(args)
    facts = _facts(args)
    advice = _advice(args, facts)
    body = rules_policy.render(facts)
    proposed = generated_rules.propose(_existing(project), body)
    adr, adr_body = _adr(project) if facts.get("gsd") is True else (None, None)
    if "--preview" in args:
        print(json.dumps({
            "status": proposed.status, "advice": advice, "text": proposed.text, "adr": adr,
        }, indent=2))
        return 0
    if "--consent" not in args:
        raise ValueError("explicit --consent required before writing generated rules")
    if adr and adr["status"] == "drift":
        raise ValueError(f"keeping owner-edited {ADR}; refusing to publish its link")
    agents = bootstrap.safe(project, "AGENTS.md") if adr else None
    if (
        adr
        and agents is not None
        and agents.is_file()
        and proposed.status not in ("refused", "conflict")
    ):
        status, _ = bootstrap.owned_document(
            project, ADR, "ai-kit-commit-fold", adr_body, apply=True
        )
        if status == "drift":
            raise ValueError(f"keeping owner-edited {ADR}; refusing to publish its link")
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
    text = agents.read_bytes().decode("utf-8") if agents.is_file() else ""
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
