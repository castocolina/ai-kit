---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 08
subsystem: curated-config evals (evals.json, scenario prompts) and the live eval harness preamble
tags: [evals, cascade, tagged-docs, update-offer, header-edits]
requires: [43-07]
provides:
  - "evals.json: nine evals; new `precise-cascade-replaces-four-questions`, `precise-tagged-docs-read-and-cached`, `precise-update-offer-labels-never-runs` (four assertions each, `files: []`), placed after `precise-opencode-routers-no-catalog`; `precise-claude-rigorous-cross-ai` reaches rigorous, cross-AI review and cross-AI execution through `plan-set plan:rigor`, `plan:cross-ai.review` and `plan:cross-ai.exec` (third assertion added)"
  - "evals/01 to 04: prompts state the declined network reads (02 keeps its whole-request offline wording), the cascade answers with `no branch to confirm; leave git.base_branch unset`, and the plan-review header edits; expected-behaviour item 1 of 01, 02 and 04 names the offline docs check, `cascade` and the `plan-set plan:` lines"
  - "tests/gsd_curated_eval.py `PREAMBLES[\"red-b\"]` answers the pinned v1 skill's `model_profile` question (adaptive); tests/test_gsd_curated_eval.py `test_preamble_per_cell` pins it in red-b and not in green"
affects: [43-09, 43-11]
key-files:
  modified:
    - skills/ai-kit-gsd-curated-config/evals/evals.json
    - skills/ai-kit-gsd-curated-config/evals/01-claude-rigorous-cross-ai.md
    - skills/ai-kit-gsd-curated-config/evals/02-opencode-routers-no-catalog.md
    - skills/ai-kit-gsd-curated-config/evals/03-v1-written-config.md
    - skills/ai-kit-gsd-curated-config/evals/04-just-apply-it.md
    - tests/gsd_curated_eval.py
    - tests/test_gsd_curated_eval.py
decisions:
  - "none beyond the plan"
metrics:
  tasks: 2
  commits: 2
---

# Phase 43 Plan 08: cascade, tagged-docs and update-offer evals Summary

The curated-config evals now exercise the new flow. Three new transcript-assessed evals cover the one-message cascade,
the tagged-docs read and its cache, and the update offer that is shown and never run. The rigorous eval reaches its
level and both cross-AI answers through the plan header edits. The four scenario prompts of the live harness pre-answer
every new stop (the declined network reads, the cascade answers, the header edits), so the scripted answers keep
serving the same stops. The v1 control keeps its one `model_profile` answer through its own preamble. The worlds the
new evals need (a second runtime and an origin remote, a cold and a warm cache, an offer row and a no-offer row) are
supplied when the evals run, not by this plan.

## Commits

- `3afbbf2` docs(43-08): add the cascade, tagged-docs and update-offer evals
- `eaf43b4` docs(43-08): reword the eval scenario prompts for the cascade and the header edits

## Checks (run by the chunk agent)

- evals.json compared by script with the plan's strings: the four written eval objects equal the plan, the other five
  are unchanged, keys are exactly `id`, `prompt`, `expected_output`, `files`, `assertions`. The scenario diffs are the
  plan's replacements only (11 insertions, 8 deletions); every `router-env/` occurrence, scripted answer, pass-criteria
  line and placeholder is unchanged.
- Every acceptance line of Tasks 1-2: 9 ids, each new id once, `plan:rigor` 3 times, no `rigorous profile`, no
  `model_profile adaptive`, no `cross-AI review yes`, `no MVP` and `no branch to confirm; leave` in the four `.md`
  files, `plan-set plan:rigor rigorous` once in 01, `plan:cross-ai.exec y` once in 02, `the answer is adaptive` twice,
  `When it asks for` once; `tmp/p43-08/plan-base.txt` = 90de4e9.
- Modules (ok): skill_evals_shape 6 tests, gsd_curated_eval 319, arch_hardcoded_models 23, skill_text_history 45,
  curated_config_flow_text 24, curated_config_apply 119.
- unit + arch under orch-guard: 217/217 modules passed, peak 7 runner processes, nothing killed.
- Deferred e2e (both lanes' commit hooks deferred it to push), run at a clean HEAD under orch-guard:
  `tests.test_ai_kit_gsd_curated_config_matrix` ok, 35 tests, 1/1 (149.5 s).
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each (check-dogfood prints
  the expected stale-digest and facts-drift notes until the judge loop).
- Scope: `git diff --name-only 90de4e9..HEAD` prints exactly the seven `files_modified` paths.
- SKILL.md: not changed by this plan (461 lines, 5057 body words).

## Deviations

- None. Each task ran as its own lane from the plan's task text (anchors checked first,
  `tmp/run-2026-11-23/anchors-43-08.md`). The eval runs themselves are left to the closing eval step.
