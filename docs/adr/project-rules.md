# Project rules: one skill

## Decision

Consolidate the project-rules skill prompts into [`ai-kit-project-rules`](../../skills/ai-kit-project-rules/SKILL.md). It owns the six checker domains—agent instructions, Makefiles, pre-commit, architecture, Docker and CI—the whole-repository audit, and the [fold and unit flow](../../skills/ai-kit-project-rules/references/fold.md). The older per-domain skill prompts are retired; domain `check` and `remediate` commands remain available. `check all` and `remediate all` preserve the aggregate remediation interface; unlike `audit`, they do not include instruction links. A README heading inventory is not a quality assessment. See the [aggregate guide](../../skills/ai-kit-project-rules/references/all.md) for failures and limitations.

## Rules and scaffolding

The [policy source](../../skills/ai-kit-project-rules/assets/generated-rules.md) supplies the hash-marked `AGENTS.md` block. Generation requires consent; preview first, and report conflicts or drift rather than overwriting edited content. The [bootstrap](../../skills/ai-kit-project-rules/references/bootstrap.md) migrates project instruction files only with consent; host wiring and Claude's handling of local notes have the verification limits stated there.

[Area proposals](../../skills/ai-kit-project-rules/references/area-workflow.md) cover setup, testing, CI and container assets, plus event playbooks. Review the preview and approve its SHA-256 before applying; hook installation requires separate consent. Use only verified runtime capabilities, and report unresolved checks rather than claiming a build or health check succeeded. The [playbook index](../run-book/playbooks/index.md) directs each development-loop event to its procedure.

For a GSD multi-plan run, the orchestrating session should arm its [session wake](../../skills/ai-kit-session-wake/SKILL.md) before dispatch, following the skill's ownership and refusal rules; a missing wake does not stop the run. GSD-specific guidance also points to the [cross-AI runner](../../skills/ai-kit-cross-ai/SKILL.md); the generated GSD rules apply only to confirmed GSD projects. These pointers do not assert that wake or runner support has been live-verified here.

The generated test policy calls for parallel unit tests and, where supported, integration and end-to-end tests; exceptions are explicit and commented. Workers are a share of available CPUs, not a hardcoded count, and settings may only lower the share. For slow suites, hooks should run tests covering the diff. These are policy goals, not proof that a project has adopted selective hooks.

## Verification boundary

Checks report observations, failures and unverified conditions; they do not themselves authorize edits. Before running commands that may execute repository-local code, follow the skill's trust gate. Runtime, host wiring and generated assets need their own live verification; a proposal or static inspection is not a passing runtime check.
