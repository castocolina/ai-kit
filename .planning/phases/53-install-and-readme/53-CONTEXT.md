# Phase 53 — Install through npx skills and the README

**Status:** Planning only. Owner authorized topic decisions for this delegation. Integrated-tree and live-host assumptions remain unverified.

<domain>

Phase 53 delivers DIST-02, DIST-04, DIST-06, DIST-07 and DIST-08 after Phase 52. The one-line installer still fetches the repository and setup stages selected skills from its committed `dist/skills`. Commands, agents, hooks, status lines and unrelated configuration retain their existing contracts. `STATE.md` says Phase 45 is ready to plan and has an inconsistent Phase 35 focus. It is not proof that Phase 52 has landed.

</domain>

<decisions>

- D-01. The upstream CLI is an untrusted staging producer, never the writer to real host roots. Invoke pinned `skills@1.9.0` once per selected host in a fresh isolated HOME, with explicit manifest-owned names, controlled environment and inherited output. Validate the entire stage before publishing.
- D-02. ai-kit prints its own complete dry run without npx, filesystem writes or lock changes. It reports selected hosts, target physical roots, additions, updates, removals, drift, conflicts and unknown host-discovery confidence. Apply requires the existing consent or explicit headless opt-in.
- D-03. An atomic app-owned per-physical-root ledger records selected hosts and each owned skill's identity and full tree digest. Existing unproven copies are foreign. Exact legacy links may migrate only when source and destination shapes and names match known current or retired ai-kit skills. Edited owned copies conflict. No unknown same-name replacement is allowed unless a separate explicit, safely preserved backup/replace contract is authorized.
- D-04. Lock sync, recheck paths and ownership after staging, and use recoverable staged replacement with atomic state. Fail closed on incomplete stage, changed targets, ambiguous paths, interrupted state or shared-root host collisions. Never remove foreign files or sweep a directory by name alone.
- D-05. Headless explicit skills selection remains additive. Wizard selection reconciles only proven ownership. A fresh bare headless install does not select skills. A subsequent bare installer/setup may replay a recorded explicit skill-host selection only on an install path that already opts into that behavior. Resolve CLI ambiguity explicitly in help and tests, never infer a new skill host from status-line hosts. Preserve all dormant features.
- D-06. Pi retains its owner-controlled path and eligible subset. In a private offline fresh HOME and PI_CODING_AGENT_DIR, Pi 1.9.0 RPC `get_commands` showed that exact negative shared-skill paths in synthetic user settings suppress those paths while retaining Pi-local demo and an unrelated foreign skill. The fixture exited 0 without a prompt or model call. See `53-SPIKE.md` for the isolated command and paths. When independent Pi selection requires it, use exact per-ai-kit path exclusions, never blanket exclusions. Preserve unrelated settings and preexisting exclusions. Track and reconcile only entries ai-kit created, preview additions and removals, and retain the real-configuration consent gate. Compare identifiers and resolved paths and report foreign duplicates without changing them. Reproduce on other hosts and for release. Codex discovery and live rollout remain unverified.
- D-07. Document the pinned tree-URL route and a genuine Claude marketplace route with an explicit dist skill list. Describe local fixture evidence and unpublished public transport separately. The independent npm and source pins, Node requirement, update and overwrite caveats belong in README and help where relevant.
- D-08. Existing headless agent and command behavior is separate backlog **999.22**, not 32.2.1 in this checkout. Preserve it and describe the wizard/headless distinction. Do not claim headless agent installation is implemented.
- D-09. No real HOME rollout or live machine doctor apply without the owner's agreement. CI uses fakes or a pre-provisioned package only and never downloads npm packages. No runtime dependency beyond Node/npm is added.

</decisions>

<code_context>

`tools/setup.py` owns `enumerate_entries`, `link_one`, `installed_links`, `stale_link_candidates`, `_pi_entries`, `apply_additive_skills`, `apply_selection`, `cmd_install_headless` and the existing replacement gate. `tools/wizard_app.py` owns the wizard commit path. `tools/install.sh` fetches and delegates to setup. `tools/build_dist.py` currently has `--output`, but the completed Phase 52 manifest and integration contract are not established by this checkout. Existing doctor and installer tests are starting points, not proof of final behavior.

</code_context>

<canonical_refs>

- `.planning/ROADMAP.md` Phase 53 and backlog 999.22.
- `.planning/REQUIREMENTS.md` DIST-01 through DIST-09.
- `.planning/phases/52-script-ownership-and-dist/52-CONTEXT.md` and `52-01-PLAN.md`.
- `.planning/research/2026-11-07-skill-distribution-today.md` and `53-SPIKE.md`.

</canonical_refs>

<deferred>

Public GitHub transport, publication, integrated Phase 52 closure, Codex discovery, other host and release reproduction, real-home rollout and owner checks remain unverified. If literal shorthand remains mandatory, request a narrow owner-confirmed DIST-01 and ROADMAP wording amendment. Neither requirement nor roadmap is changed in this delegation. Independent plan checking and cross-AI review were not run by instruction.

</deferred>
