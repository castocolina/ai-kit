# Phase 54: Owner-attended live checks and consent items — Specification

**Created:** 2026-12-13
**Ambiguity:** 0.16 (gate ≤ 0.20)
**Requirements:** 8

## Goal

Complete and record the Phase 54 checks and decisions, distinguishing observed results from unresolved owner-dependent work.

## Background

The earlier `54-CONTEXT.md` recorded the project-local Cursor selector and an offline delegation with no installation or shipping permission. The current owner recovery instruction in `.planning/goals/2026-12-13-v2-recovery.md` supersedes that narrower permission for this kit: installation, uninstallation, sync, testing, conflict resolution, commits, merging and, after verification and applicable release gates, pushing main are delegated. It does not authorize unrelated account access or override explicit security and package consent gates. The present reconciliation itself permits no commits. `54-VERIFICATION.md` records partial FEAT-02 and FEAT-03 evidence and leaves the phase open. The roadmap names phases 51 and 53 as dependencies; this reconciliation does not assert their completion.

## Requirements

1. **Cursor agents (FEAT-02)**: Link selected pinned agents per file in a project and record current Cursor behavior and owner-confirmed non-fast usage.
   - Current: Selector and focused tests are recorded; historical discovery and release notes are not current live acceptance.
   - Target: Project-local selection, documentation, Explore model setting check and owner dashboard confirmation are evidenced.
   - Acceptance: Check selection and removal, conflict and unknown-name safeguards, documentation, current Explore setting, and a dated owner-confirmed non-fast dashboard run.

2. **Agent-run checks (FEAT-03)**: Record the specified live checks using Herdr and a scratch home.
   - Current: Isolated foreground readiness, automated fixtures and large inline roadmap detection are recorded; the remaining live checks are open.
   - Target: Real wake resume and retry/skip/abort prompt, Claude pointer, native-execution and done-when semantics, quota-checked task, decision-backend-free spec/discuss chain, copied Pi config grammar, background permission modes, OpenCode and Pi launch-and-wait, and large-roadmap detection are checked.
   - Acceptance: Each check has dated conditions and observed results; a genuine `@file:` response is separately identified as unverified until observed.

3. **Global marker (JEV-04)**: With owner consent, place the jev marker in all four global instruction files using the atomic marked-block editor.
   - Current: No global write or consent is recorded.
   - Target: Claude, Codex, Gemini and OpenCode global files contain the intended block without damaging other content.
   - Acceptance: Record consent and verify all four files and preserved surrounding content; absent consent leaves the item open.

4. **Image questions (JEV-05)**: After key and owner consent, test TypeSafe image and bounding-box questions and re-check Laya.
   - Current: No authenticated or paid spike is recorded.
   - Target: A named caller compares a delivered screen against a supplied mockup, live request limits are recorded, and Laya 0.4.27 image support and HTTP exposure are checked.
   - Acceptance: Record consent, observed image and box answers, caller and comparison, limits, Laya version and both capability results; unavailable access remains open.

5. **Housekeeping (DEF-05)**: Resolve the v1.3 todos, tag decisions and Windows ledger item.
   - Current: These actions and decisions remain open in the partial verification.
   - Target: Six delivered todos are verified and closed; stale archive wording is decided; Windows ledger entry 7 is waived; the two named archive tags are dropped with consent; the v1.3 tag is pushed with consent; remaining archive tags each have a keep/drop decision.
   - Acceptance: Record each todo, decision, consent and corresponding action with evidence; never treat an absent decision or consent as approval.

6. **Owner-attended checks (FEAT-04)**: Record results or retain unverified labels for each live host check.
   - Current: The Cursor post-login status-line check is recorded as done in Phase 30.2; other checks remain unverified in Phase 54.
   - Target: Check next real Claude limit payload, `claude -p` output channel and headless wake resume; reboot survival of wake and notices with linger; Phase 21.2 PreCompact delivery and measurement; Phase 21.3 OpenCode hook matrix; Playwright MCP environment propagation and headed flatpak Chrome launch. Pi steering is optional.
   - Acceptance: Each item records dated observed evidence or remains explicitly unverified; the earlier Cursor evidence is cited rather than represented as a new run.

7. **Archived ideas (FEAT-05)**: Record the owner's separate port-or-drop decision for each June archive idea.
   - Current: A focused comparison identifies current external-provider and loop-polish counterparts, not full equivalence or an owner decision.
   - Target: Compare each archive's diff with the split status line; record decisions for external segments and loop icon/install flag; implement and test any chosen port.
   - Acceptance: Both decisions and comparisons are recorded; each chosen port has tests, and no drop is assumed from partial similarity.

8. **Skill quality (JDG-04)**: Apply the required judge and evaluation gate to every skill added or materially changed by this phase.
   - Current: The partial work reports no such skill change.
   - Target: Applicable new-shape evals and tests and the project judge bar are met without regression beyond judge variation.
   - Acceptance: Each qualifying skill has recorded gate evidence; if none qualify, record that fact without claiming other requirements complete.

## Boundaries

**In scope:**
- The seven roadmap requirements, conditional skill gate, evidence and explicit outstanding owner decisions above.
- Preservation of existing partial results and their stated limitations.

**Out of scope:**
- Treating autonomous planning alone as consent for global instruction-file writes, authenticated or paid calls, destructive tag changes or unrelated accounts. The recovery instruction separately authorizes this kit's gated shipping push; it does not authorize those other actions.
- Reopening or claiming completion of earlier phases; their dependency status must be checked during later planning.
- General archive equivalence claims from the existing focused comparison.

## Constraints

- Preserve non-ai-kit files, conflicts and unrelated configuration; refuse unknown Cursor agent names before mutation and reject a home project root or symlinked destination directories. Selection is additive; uninstall removes only selected links to this checkout.
- Live checks use evidence appropriate to the claim: readiness is not task completion, fixtures are not a live run, and model identifiers do not prove billing. No credentials are included in records.
- Missing access, consent, events or results remain open; no fabricated owner grant or pass. MVP mode is inactive: the best design wins over the smallest diff.

## Acceptance Criteria

- [ ] R1: Project selector behavior, docs, current Explore setting and owner-confirmed non-fast dashboard evidence satisfy FEAT-02.
- [ ] R2: Every FEAT-03 check is recorded with actual conditions and result; missing genuine file-indirection evidence remains explicitly unverified.
- [ ] R3: Owner consent and all four atomic marked-block changes and preservation checks are recorded.
- [ ] R4: Owner consent, image and box spike, named caller comparison, live limits and both Laya capability checks are recorded.
- [ ] R5: Six todo closures, both consented tag deletions, archive wording, Windows waiver, consented v1.3 push and all remaining tag decisions are recorded.
- [ ] R6: Each FEAT-04 check is evidenced or explicitly unverified; optional pi steering is identified as optional.
- [ ] R7: Both archive comparisons and owner decisions are recorded, with tests for any selected port.
- [ ] R8: Each materially changed or new skill meets the applicable judge/eval gate, or the absence of qualifying changes is recorded.
- [ ] No owner grant, live pass, billing result or phase completion is inferred from partial, historical or synthetic evidence.

## Edge Coverage

**Coverage:** 30/30 applicable edges resolved · 0 unresolved. Held-out backstops are obligations for planning, not claims that tests exist or passed.

| Category | Requirement | Status | Resolution / Reason |
|---|---|---|---|
| empty | R1 | 🧪 backstop | Held-out selector test: empty and single selection. |
| encoding | R1 | 🧪 backstop | Held-out selector test: non-ASCII and distinct names. |
| concurrency | R1 | 🧪 backstop | Held-out interrupted-operation safety test. |
| adjacency | R2 | 🧪 backstop | Held-out evidence review: distinguish adjacent checks. |
| empty | R2 | 🧪 backstop | Held-out evidence review: missing results remain open. |
| ordering | R2 | 🧪 backstop | Held-out evidence review: results independently attributable. |
| idempotency | R2 | 🧪 backstop | Held-out rerun review: preserve prior evidence. |
| concurrency | R2 | 🧪 backstop | Held-out interruption review: incomplete checks remain open. |
| adjacency | R3 | 🧪 backstop | Held-out marked-block test: adjacent content preserved. |
| empty | R3 | 🧪 backstop | Held-out marked-block test: empty file. |
| ordering | R3 | 🧪 backstop | Held-out marked-block test: unrelated content order preserved. |
| concurrency | R3 | 🧪 backstop | Held-out atomic-write interruption test. |
| concurrency | R4 | 🧪 backstop | Held-out interrupted-spike review: partial evidence stays open. |
| adjacency | R5 | 🧪 backstop | Held-out review: distinguish each tag and todo. |
| empty | R5 | 🧪 backstop | Held-out review: absent decisions remain open. |
| ordering | R5 | 🧪 backstop | Held-out review: consent precedes each gated action. |
| boundary | R6 | 🧪 backstop | Held-out review: distinguish active limit from other states. |
| adjacency | R6 | 🧪 backstop | Held-out review: distinguish individual host checks. |
| empty | R6 | 🧪 backstop | Held-out review: missing observation remains unverified. |
| encoding | R6 | 🧪 backstop | Held-out review: faithfully capture relevant output. |
| ordering | R6 | 🧪 backstop | Held-out review: evidence attributed to the correct event. |
| precision | R6 | 🧪 backstop | Held-out review: measurement units and precision recorded. |
| adjacency | R7 | 🧪 backstop | Held-out review: separate archive decisions. |
| empty | R7 | 🧪 backstop | Held-out review: missing owner decision stays open. |
| ordering | R7 | 🧪 backstop | Held-out review: decision precedes any selected port. |
| adjacency | R8 | 🧪 backstop | Held-out review: distinguish each qualifying skill. |
| empty | R8 | 🧪 backstop | Held-out review: verify no qualifying skills before recording none. |
| ordering | R8 | 🧪 backstop | Held-out review: match each verdict and correction to its skill. |
| idempotency | R8 | 🧪 backstop | Held-out review: reruns retain prior judge history. |
| concurrency | R8 | 🧪 backstop | Held-out review: incomplete judge runs are not passes. |

## Prohibitions (must-NOT)

| Prohibition | Requirement | Status | Verification |
|---|---|---|---|
| MUST NOT infer consent for global writes, authenticated or paid calls, or tag deletion from autonomous planning or the kit shipping grant; the gated kit push is separately authorized. | R3, R4, R5 | resolved | judgment: inspect the scope of recorded owner grants and actions |
| MUST NOT present historical, synthetic or partial evidence as a live pass or a billing confirmation. | R1, R2, R6, R7 | resolved | judgment: inspect evidence provenance and labels |

## Ambiguity Report

| Dimension | Score | Minimum | Status |
|---|---:|---:|---|
| Goal | 0.85 | 0.75 | met |
| Boundary | 0.85 | 0.70 | met |
| Constraints | 0.85 | 0.65 | met |
| Acceptance | 0.80 | 0.70 | met |
| **Ambiguity** | **0.16** | **≤ 0.20** | met |

Scores describe specification clarity, not actual completion or owner approval. Live access, consents, owner decisions and a real limit event remain prerequisites, not assumptions that they will occur.

## Interview Log

Retroactive autonomous reconstruction (`--auto`): zero owner-interview rounds; no interview answers are implied. Roadmap, requirements, context and partial verification supply the scope. At reconstruction time the recovery goal was unavailable; it is now present and supplies the explicit, limited shipping grant described above. No jev screening or other agent was used in that reconstruction; existing scope and reasoning preserve outstanding decisions rather than inventing them. The best design wins over the smallest diff. Original engine floor: 30 applicable, 0 unclassified; auto resolution: 0 explicit, 30 backstop, 0 unresolved. Prohibitions: 2 resolved, 0 unresolved.
