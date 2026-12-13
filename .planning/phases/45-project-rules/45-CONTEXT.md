# Phase 45: Project rules, one skill and AGENTS.md only - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning
**Directory:** `.planning/phases/45-project-rules` (owner override of the roadmap slug directory)

<domain>
## Phase Boundary

Ship one portable `ai-kit-project-rules` skill that replaces the seven `ai-kit-project-rules-*` skills and the temporary `ai-kit-commit-fold` skill. The shared checker library lives inside the new skill. Today's audit still reproduces. Bootstrap of instruction files works: consent, `AGENTS.md` plus `AGENTS.local.md`, atomic host wiring, and hash-protected runbooks. The skill assesses domains in parallel, can assign disjoint writes, falls back to serial work, and on a weak model writes labeled templates. The fold engine moves to `skills/ai-kit-project-rules/scripts/fold.py`.

This phase does not write the generated top-rules block, the never list, stack runbooks, or event playbooks. Those stay in phases 45.1 through 47.1. It leaves the domain table and the runbook writer those phases extend. No plugin framework.

</domain>

<decisions>
## Implementation Decisions

### One skill, library inside
- **D-01:** Create `skills/ai-kit-project-rules/` and delete `skills/ai-kit-project-rules-{agents,makefile,precommit,arch,docker,cicd,all}/`, `skills/_shared/ai_kit_rules_common/`, and `skills/ai-kit-commit-fold/`. Move `ai_kit_rules_common` and the six domain packages in unchanged, plus the `all` aggregator. One entry script dispatches a domain or all domains. — **Reversibility:** costly — install links, tests, `pyproject.toml`, and the wizard skill list follow the directory name.

### Audit stays audit
- **D-02:** Domain checkers stay detect-and-report. They do not edit the target. The unified audit calls the same check functions and must reproduce today's finding identities (domain, rule id, path) on ai-kit, pinned by a snapshot taken from those functions in this change. Checker failure in one domain stays a failed entry, not a crashed run.

### Parallel assessment and disjoint writes
- **D-03:** The owner authorizes parallel domain assessment and, when a writer is assigned, disjoint delegated writes. This narrows RULE-10's "only the orchestrator writes" for assigned outputs only. Each writer gets one output path. An integration step rejects overlapping paths, a write into a path the user edited, and a second writer for the same path. Assessment itself is read-only. If process or thread start fails, or the host has no subagents, run `DOMAIN_ORDER` one at a time. The same four modes (`strong`, `delegated`, `serial`, `weak`) are fixture-tested.
- **D-04:** Weak mode is not a stub. Deterministic checks still run. Generated files are real templates with a `pending:` line on every judgement the model must not invent. Nothing unmarked is presented as a decision.

### Bootstrap, consent, atomic writes
- **D-05:** Bootstrap asks before migrating project Claude files (`CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`) into `AGENTS.md` and `AGENTS.local.md`, then removes the project Claude files (`git rm` when tracked). Never touch `~/.claude/CLAUDE.md`. Tests pass consent explicitly. A Claude file that reappears is a critical audit finding.
- **D-06:** Personal notes live only in gitignored `AGENTS.local.md`. Do not create `CLAUDE.local.md` or `AGENTS.override.md` (the first hides `AGENTS.md` from Claude; the second replaces `AGENTS.md` on Codex and pi). The committed block ends with a plain `@AGENTS.local.md` line. Whether Claude follows that line stays labeled unverified until a live check. A missing `AGENTS.local.md` is not an audit failure.
- **D-07:** In a linked worktree, `AGENTS.local.md` is a symlink to the main checkout's file. If GSD's `claude_md_path` is `AGENTS.local.md`, write a copy instead, because GSD's rename would replace a symlink, and the audit reports drift. This phase does not set `claude_md_path`.
- **D-08:** Host wiring uses the existing atomic writers (`set_jsonc_value`, `atomic_write_json`, and setup's `_atomic_write_json`). opencode's project `instructions` list is the one verified additive route and must name both files. Every other detected host with no verified additive key is recorded as unwired and unverified, and the skill writes no guessed key. Fixture tests only. `AI_KIT_REFUSE_REAL_HOME` stays set. Never read or write a real host config.

### Runbooks
- **D-09:** The writer emits `docs/run-book/<topic>.md` with one header: `<!-- ai-kit:runbook topic=<topic> sha256=<hex of the body below the header> -->`. A second bootstrap that generates the same body produces no diff. A body whose hash no longer matches the header is a user edit and is kept. A matching hash and a changed template may update the file. Phase 45 ships the writer and the `instruction-files` topic only. Later phases append topics. They do not add a second writer.

### Fold move
- **D-10:** The fold implementation and `references/folding-policy.md` move under `skills/ai-kit-project-rules/`. The script path is exactly `skills/ai-kit-project-rules/scripts/fold.py`. The GSD capability id stays `ai-kit-commit-fold`, at `skills/ai-kit-project-rules/gsd/ai-kit-commit-fold/`. The public task title `Fold the plan's commits (ai-kit-commit-fold)` and the fold report contract stay. Adapters look up `ai-kit-project-rules` first and still accept a leftover `ai-kit-commit-fold` directory. Tests keep their behavior assertions; only path fixtures change.
- **D-11:** Path edits required by D-10 are in scope in this worktree. Do not change startup behavior (phase 44.3) or decision-caller behavior (phase 44.4) beyond that path string. Do not edit the other worktrees.

### What this phase leaves for later
- **D-12:** Phases 45.1–47.1 own the generated rules block, stack and testing runbooks, and event playbooks. Extension points are the existing `DOMAIN_ORDER` tuple and a `RUNBOOK_TOPICS` tuple starting with `instruction-files`. No registry, no hook framework, no new dependency.

### the agent's Discretion
- Package layout inside the skill, as long as D-01 and D-10 hold and existing check functions stay callable.
- Process pool versus threads for D-03, as long as one domain cannot sink the run and serial fallback exists.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase contract
- `.planning/ROADMAP.md` — Phase 45 goal, success criteria 1–7, and the 45.1–47.1 boundary
- `.planning/REQUIREMENTS.md` — RULE-01, RULE-02, RULE-04, RULE-10, RULE-11, RULE-27 (RULE-03 and RULE-05 onward are out of scope)
- `.planning/phases/29-logical-commit-folding-and-the-shared-jev-ladder/29-CONTEXT.md` — D-01 and D-11 (fold engine built to move; policy travels with it)

### Design notes (not a new authority)
- `.planning/research/2026-11-02-next-milestone/28-project-rules-playbook-design.md` §4–§5 — instruction-file procedure this phase implements; §4's generated block is phase 45.1, not this phase

### Code the move must preserve
- `skills/ai-kit-project-rules-all/ai_kit_project_rules_all/dispatch.py` — `DOMAIN_ORDER` and per-domain failure isolation
- `skills/_shared/ai_kit_rules_common/` — library to move, not rewrite
- `skills/ai-kit-commit-fold/scripts/fold.py` and `skills/ai-kit-commit-fold/references/folding-policy.md` — move as-is
- `skills/ai-kit-commit-fold/gsd/ai-kit-commit-fold/capability.json` — keep id `ai-kit-commit-fold`
- `tools/config_doctor_appliers.py` — `atomic_write_json`, `set_jsonc_value`
- `skills/ai-kit-spec-execute-superpowers/references/start-step.md` and `references/fold-step.md` — installed-skill lookup to retarget

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- Six domain packages plus `ai_kit_project_rules_all` already return `check` / `remediate` dicts. Call them. Do not reimplement rules.
- `dispatch.DOMAIN_ORDER` is the domain list and the tie-break order.
- Fold scripts (`fold.py`, `fold_engine.py`, `fold_group.py`, `flow_*.py`) and the policy reference are the engine. Move them.
- Host JSON writes already go through `tools/config_doctor_appliers.py`.

### Established Patterns
- Checkers are argparse-free, stdlib-only, and detect-only. The agents skill is the one remediate hand-off, and only when the user asked to fix.
- Skill lookup is a directory walk (checkout sibling, then host skill dirs), never `PATH`.
- Tests use a temp `HOME` and `AI_KIT_REFUSE_REAL_HOME=1`. No real host config.

### Integration Points
- `pyproject.toml` package dirs, `tests/test_gate_scope.py` path patterns, `tools/setup.py` `PI_SKILLS`, `.pre-commit-config.yaml` fold index entry, `tools/flow_live_check.py`, `tools/check_dogfood.py`, README skill rows, and AGENTS.md fold-path words.
- Adapter and spec-discuss snippets that walk a directory named `ai-kit-commit-fold`.

</code_context>

<specifics>
## Specific Ideas

- Fold script path, confirmed by the parent: `skills/ai-kit-project-rules/scripts/fold.py`.
- Keep the GSD capability identity `ai-kit-commit-fold` where that identity is what hooks and tests already match.
- Disjoint writer delegation is an owner instruction for the shipped skill, not an optional idea.

</specifics>

<deferred>
## Deferred Ideas

- Generated top rules, never list, language section, and vertical-slices runbook content — phase 45.1 (RULE-03, RULE-12 through RULE-15, RULE-24, RULE-26, RULE-32, RULE-33, DESIGN-02).
- Makefile, Node, CI, and testing runbook bodies, and applying those rules to a fresh project — phase 46 (RULE-05, RULE-07, RULE-08, RULE-09, RULE-16, RULE-25, RULE-34).
- Event playbooks, including session-start injection for hosts with no file route — phases 47 and 47.1 (RULE-06, RULE-17 through RULE-23, RULE-28 through RULE-31).
- A live Claude check that `@AGENTS.local.md` loads. This phase only labels it unverified.
- Todos matched by keyword (`todo.match-phase` scores) are not this phase's work. None were folded.

</deferred>

---

*Phase: 45-project-rules*
*Context gathered: 2026-12-13*
