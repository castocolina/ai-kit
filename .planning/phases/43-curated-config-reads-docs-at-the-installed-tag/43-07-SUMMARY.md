---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 07
subsystem: curated-config skill text (SKILL.md, references/docs-and-cascade.md) and its doc contract
tags: [skill-text, docs-check, consent, cascade, header-edits, doc-contract]
requires: [43-06]
provides:
  - "SKILL.md Step 0 `0. **Docs and update check**`: one consent question naming raw GitHub, the npm registry and the git remote, then end the turn and wait; `gsd-docs --project-dir` (`--offline` on no, no answer, or an offline or no-write request, for both `gsd-docs` and `cascade`); relays source labels, update counts, decider and reasons; shows `update.followup` argv, cwd and disclosures for a yes or no and never runs it or `gsd update`"
  - "SKILL.md Step 2 is the one-message cascade (MVP, UI, granularity, runtime only when `runtime.ask`, base branch), then `recommend --profile adaptive --rigor <mvp_rigor>` with no cross-AI flag and the answer `plan-set` lines; the four old questions are gone"
  - "SKILL.md Step 3 shows the header with `defaulted` and edits it through `plan:rigor`, `plan:profile`, `plan:cross-ai.review`, `plan:cross-ai.exec` before any other edit; dropped edits are re-run, `replaced` lines relayed and never re-run"
  - "references/docs-and-cascade.md: Network consent, What `gsd-docs` reads, Cache, Source labels, Update check, Cascade, Header edits (rigor level meanings moved here from Step 2)"
  - "tests/test_curated_config_flow_text.py: TestDocsStep (12 tests) and TestCascadeStep (12 tests), with non-vacuity cases, pinned against gsd_docs, changelog, cascade and plan_header constants"
affects: [43-08, 43-09]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/references/docs-and-cascade.md
    - tests/test_curated_config_flow_text.py
  modified:
    - skills/ai-kit-gsd-curated-config/SKILL.md
    - skills/ai-kit-gsd-curated-config/references/v1-path.md
    - tests/test_curated_config_apply.py
    - README.md
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "The reference's null-branch bullet lists all six reasons `cascade.py` gives a null branch (the plan named four; `gsd-tools not project-local` and `gsd-core differs from the inventory; re-run inventory` added); the four pinned `BASE_REASONS` still pass"
metrics:
  tasks: 2
  commits: 2
---

# Phase 43 Plan 07: SKILL.md Step 0, the cascade and the header edits Summary

The curated-config skill text now drives the code of plans 43-02 to 43-06. Step 0 asks one consent question before
any network read, runs `gsd-docs`, relays every claim with its source label, and prints the pinned update for a yes or
no without ever running it. Step 2 asks the five cascade items in one message and runs `recommend` with
`--profile adaptive` and the rigor `mvp_rigor` maps. Step 3 shows the plan header first and changes rigor, profile and
both cross-AI answers through the `plan:` keys, so no feature is lost: `plan:cross-ai.exec y` turns execution on where
it defaults off. The detail sits in the new `references/docs-and-cascade.md`, behind one MANDATORY read line.

## Commits

- `f74f95c` docs(43-07): add the docs and update check as Step 0 of the curated flow
- `851835b` docs(43-07): ask the question cascade in Step 2 and edit the plan header in Step 3

## Checks (run by the chunk agent)

- SKILL.md diffs equal the plan's lines; the reference equals the plan's 80 lines with the one corrected bullet
  (compared by script). Every Task 1 and Task 2 acceptance line holds: Step 0 once, the `gsd-docs` line once, one
  reference line, the NEVER bullet, the `gsd-docs` and `cascade` rows, `plan-set plan:rigor` twice, `plan:cross-ai.exec`
  four times, no `four questions`, no old profile menu, no `--cross-ai-review <y|n>` and no `--cross-ai-exec`;
  `tmp/p43-07/plan-base.txt` = 176d9a5. The anchors `3. **Review the plan with the user**`,
  `**Refusals `--force` cannot bypass:**`, `These are this CLI's exits.` and `## Resolve the entrypoint` stay once each;
  `## Evidence` is still the last `##` heading.
- Modules (ok): curated_config_flow_text 24 tests, curated_config_apply 119, cross_ai_docs_text 40,
  cross_ai_skill_text 40, quota_policy_text 20, curated_config_recommend 139, curated_config_cross_ai 55,
  skill_text_history 45, skill_frontmatter 7, ai_kit_spec_runtimes_table 63, arch_hardcoded_models 23, gate_scope 62,
  curated_config_skills 103, curated_config_inventory 117, curated_config_plan_edit 107, gsd_curated_eval 319,
  cross_ai_settings_text 25, arch 120.
- unit + arch under orch-guard: 217/217 modules passed, peak 8 runner processes, nothing killed.
- Deferred e2e (both lanes' commit hooks deferred it to push), run at a clean HEAD under orch-guard:
  `tests.test_ai_kit_gsd_curated_config_matrix` ok, 35 tests, 1/1 (152.9 s). Also under the guard:
  `tests.test_curated_config_e2e` 21 tests and `tests.test_curated_config_apply_e2e` 8 tests, ok.
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each (check-dogfood prints
  the expected stale-digest and facts-drift notes, including this skill's, until its judge loop).
- Scope: `git diff --name-only 176d9a5..HEAD` prints exactly the eight `files_modified` paths.
- SKILL.md: 420 lines, 4573 body words (4665 with the frontmatter) before; 442 lines after Task 1; 461 lines, 5057
  body words (5162 with the frontmatter) after Task 2 (cap 462).

## Deviations

- The reference's null-branch reasons follow the code (six reasons, see decisions). Each task ran as its own lane from
  the plan's task text (anchors checked first, `tmp/run-2026-11-23/anchors-43-07.md`); both lanes wrapped lines the
  plan gave as one physical line in the test module only (ruff E501).
- Left for code review (outside this plan's files): `plan_edit._require_script_artifact` still tells the user to
  rerun `recommend` with `--cross-ai-exec y`, while the skill now routes that through `plan-set plan:cross-ai.exec y`.
