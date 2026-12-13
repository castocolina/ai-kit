---
phase: 44-curated-config-writes-the-agreed-settings
plan: 02
subsystem: curated-config profile, routing and per-agent effort defaults
tags: [balanced-profile, dynamic-routing, tier-models, jev-advisory, offline]
requires: [44-01]
provides:
  - "SKILL.md Step 2 runs recommend --profile balanced; plan:profile and --profile still reach adaptive"
  - "presets.PRESETS['standard'] routing flags; PROBED_EXTRA_KEYS + dynamic_routing.tier_models.light|standard|heavy; DYNAMIC_ROUTING_EFFECT rewritten, DYNAMIC_ROUTING_STANDARD_EFFECT, DYNAMIC_ROUTING_PARTIAL_EFFECT"
  - "recommend: _routing_layer (standard rigor, hosts with per-tier slots), public tier_bands and routing_effects (also used by plan_edit), _tier_models_notes (note kind tier_models_note), _leftover_unsets never unsets a tier model; model_profile why 'profile balanced (recommended)'"
  - "apply: _reconcile_candidate keeps dynamic_routing.tier_models.*; TIER_MODELS_NOTE and tier_models_note(plan, live) as a dry-run and apply warning"
  - "plan_edit: TIER_MODELS_PREFIX, BAND_TIER, _tier_model_pool, _tier_model_refusal (force pins), _refresh_routing_effects after plan-set and plan-unset"
  - "effort_jev.advise_effort(plan, env, run_fn, offline) and the plan note kind effort_jev_note ('effort decided by: jev|default|mixed'); AGENT_PURPOSE seed for gsd-executor, gsd-code-fixer, gsd-code-reviewer"
  - "changelog.budgeted and changelog.STABLE_TOP_FALLBACK (shared, renamed from private)"
  - "cli: recommend and the header rebuild of plan-set plan:<key> call effort_jev.advise_effort; --offline on recommend and plan-set; the recommend parser now lives in _register_plan_edit_parsers"
  - "tests: no_jev in tests/test_curated_config_recommend.py (module-level patcher via setUpModule/tearDownModule there and in test_curated_config_plan_edit.py) for later test helpers; new tests/test_curated_config_effort_jev.py"
affects: [44-03, 44-05, 44-10, 44-11]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/effort_jev.py
    - tests/test_curated_config_effort_jev.py
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/presets.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_edit.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/changelog.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py
    - skills/ai-kit-gsd-curated-config/SKILL.md
    - skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md
    - skills/ai-kit-gsd-curated-config/evals/evals.json
    - tests/fixtures/curated_config_v2/golden/*.json (17)
    - tests/fixtures/curated_config_v2/gsd_tables_1_16.json
    - tests/fixtures/no_hardcoded_models_baseline.json
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "Owner decision to confirm: claude and pi get no tier models (on claude tier models outrank the balanced picks at the first spawn; on pi only pi.sonnet takes effect); routing flags are still written there with the unverified effect"
metrics:
  tasks: 3
  commits: 3
---

# Phase 44 Plan 02: balanced profile, routing and jev effort advice Summary

The default flow now writes `model_profile = balanced`. The standard rigor writes `dynamic_routing.enabled`,
`escalate_on_failure` and `max_escalations = 1`, and on codex, opencode and cursor adds tier models equal to the per-tier
slot models (so the first spawn runs the same models and only an escalation changes); claude, pi, mvp, rigorous and
needs_choice slots get none. Routing effects are recomputed from the whole plan at recommend and after every routing
edit; the installed-docs effect appears only when routing and escalation are planned on and every used tier has a tier
model. Existing or copied tier models are never removed and are named in a note and a report warning. `plan-set` checks
a tier model against its slot's candidates (`--force` pins it; a malformed id is refused even forced). jev, when present
and allowed, advises each preset per-agent effort from a one-sentence ai-kit purpose only; a confident answer replaces
the value, and the plan says `effort decided by: jev|default|mixed`. `--offline` on `recommend` and `plan-set` asks
nothing; SKILL.md Step 0 and the consent reference name the new jev use.

## Commits

- `106dea7` feat(44-02): write the balanced profile and standard routing with tier models
- `90bca48` feat(44-02): check tier-model edits and advise per-agent effort with jev
- `9cd370e` feat(44-02): run the jev effort advice where the CLI builds a plan

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first,
`tmp/run-2026-11-23/anchors-44-02.md`, carrying the objective's guard, commit and golden-refresh paragraphs): lane a
(Task 1) ok in 431 s, lane b (Task 2) ok in 529 s (its first commit attempt failed on ruff and pylint line length, fixed
inside the lane; hook 225/225 with the regenerated test listings), lane c (Task 3) ok in 351 s; each `status=ok
attempts=1`, each committed once.

## Checks (run by the chunk agent)

- Plan verification modules, run in pairs at 9cd370e: effort_jev 20, recommend 148, plan_edit 119, inventory 117, golden 15,
  apply 134, cross_ai 55, followups 32, skills 103, flow_text 32, skill_text_history 45, gsd_curated_eval 319,
  curated_config_e2e 21, apply_e2e 11, arch 120, changelog 45, cross_ai_docs_text 40, skill_evals_shape 6, gate_scope 62,
  arch_hardcoded_models 23: all ok. `test_standard_codex_apply_writes_tier_models` ran (not skipped) against the
  checkout-local gsd-core and passed.
- Every acceptance grep of the three tasks printed its expected count; each commit subject matches. Scope: the three
  commits touch only `files_modified` paths (codex-mvp-budget.json changed only in Task 3).
- Baseline: Task 1 added five repeat hits (opencode-standard-adaptive +3, opencode-standard-quality +2, the same
  `zai-coding-plan/glm-5.3` id already listed for each file), add-only; Task 3 left it unchanged.
- SKILL.md (ai-kit-gsd-curated-config): before 461 lines (body 457 lines, 5092 words); after 465 lines (body 461 lines,
  5139 words). The four doc anchors are present once each; `EXEC_PREAMBLE` is untouched.
- Gates at 9cd370e: unit+arch under orch-guard `218/218 modules passed` (peak 8 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; `make check-dogfood` ok (stale-digest lines and
  facts-drift lines for ai-kit-gsd-curated-config and ai-kit-spec-review are informational until the judge loop);
  the commit hooks deferred `tests.test_ai_kit_gsd_curated_config_matrix` to push and the chunk agent ran it under the
  guard at the clean HEAD: 35 tests ok in 156.2 s, `1/1 modules passed`.
- Real-config audit after each lane: only host-session paths (`~/.codex` daemon logs and models cache,
  `~/.claude/skills/synced`).

## Deviations

- Task 2 test uses the invented id `placeholder-model-999` for the off-pool tier model instead of
  `placeholder-off-pool-1` (an allowed invented form; the test still proves the off-pool refusal and the forced pin).
- Task 3 also rewrapped SKILL.md's Step 2 paragraph that Task 1 left ragged (no word change), and added `--offline` to
  `test_cli_recommend_touches_only_inventory_and_out` as the plan asked, so it keeps its no-subprocess contract.
- No assertion that compares a CLI-written note list with a `build_plan` result needed a change.
- Existing assertions changed, each as the plan directs (checked from the removed lines of `tests/*.py`):
  `test_recommend_line_keeps_its_flags_and_drops_the_cross_ai_ones` (`--profile adaptive` to `--profile balanced`),
  `test_step0_asks_and_waits_before_the_first_read` (the consent phrase), `test_cli_recommend_writes_canonical_plan`
  (why `profile adaptive`), `test_dynamic_routing_standard_unset_rigorous_set` renamed
  `test_dynamic_routing_set_in_standard_and_rigorous_unset_in_mvp` (standard now `set`), and
  `test_cli_recommend_touches_only_inventory_and_out` (`--offline` added). The other removed lines are wrapper or
  import changes (`no_jev`, `changelog.budgeted`, `--offline` in the real-gsd recommend argv).
- jev reach: every test path that runs `recommend` or a `plan-set plan:<key>` header edit is covered: `run_recommend`
  and `_run_plan_set` wrap `cli.main` in `no_jev`, the recommend and plan-edit modules start a module-level `no_jev`
  patcher, the inventory module's direct call runs under `no_jev`, the real-gsd e2e recommend calls pass `--offline`,
  and gsd_curated_eval.py and the golden and apply-e2e modules reach recommend only through `run_recommend`. This
  matters because `find_jev` searches the checkout's own `skills/` first, where `jev-fast-decision` exists.
