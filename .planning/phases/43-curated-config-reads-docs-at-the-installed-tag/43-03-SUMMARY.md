---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 03
subsystem: curated-config changelog labeler and offer rule (changelog.py)
tags: [changelog, impact-labels, jev-advisory, keyword-default, offer-rule]
requires: [43-02]
provides:
  - "changelog.parse_entries(text) -> [Entry(version, section, text)]: released sections only, [Unreleased] and invalid versions skipped, each entry cut to ENTRY_CHARS"
  - "changelog.version_key / newer_entries(entries, installed, latest): installed < version <= latest, prerelease before its release, build suffix ignored"
  - "changelog.label_entries(entries, env, run=subprocess.run) -> rows {version, section, title, label, decided_by}: jev when installed and confident (top >= the shared stability floor), the keyword default otherwise"
  - "changelog.offer_rule(installed, latest, labelled) -> {offer, reason, counts, decided_by} with the seven reasons verbatim"
affects: [43-04]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/changelog.py
    - tests/test_curated_config_changelog.py
  modified:
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "jev_label_entries narrows `jev is None or entry_path is None` in one check (pyright); behaviour as planned"
metrics:
  tasks: 3
  commits: 3
---

# Phase 43 Plan 03: changelog labels and the update offer Summary

`changelog.py` (stdlib only, no CLI wiring yet) parses a gsd-core changelog, keeps the entries between the installed
and the latest version, labels each high, medium or low and decides whether an update is worth offering. jev sees only
an entry's leading bold title (code spans of any backtick run, value tokens and URLs removed, redacted, printable
ASCII, capped at 300 characters); an entry without a leading title or with no safe title text is not sent and keeps
the keyword default. All jev batches of one run share `JEV_BUDGET_SECONDS = 120`. A missing jev, redactor or stability
module, a failed, unsure, unknown or missing answer, a timed-out or failing runner and a spent budget each leave the
keyword default in charge, and every row says who decided. Entry text is parsed and labelled, never run.

## Commits

- `66ecfd3` feat(43-03): label changelog entries by impact and decide the update offer
- `0ec1bf3` test(43-03): pin every offer reason and the changelog edge cases
- `6335e17` test(43-03): jev sees entry summaries only and never gates the labels

## Checks (run by the chunk agent)

- Every acceptance count of Tasks 1-3 as the plan states (8 public defs, the constants, one loader call for
  `jev_names`, one `strict=True`, `_budgeted` and its call, the backtick-run pattern, `BOLD_RE.match`, 9 test classes,
  the named tests, `"c0", "c1", "c2", "c4"`, `BODY-MARKER` 3, `BOLD-IN-BODY` 3); `changelog.py` reaches the review
  package only through `gsd_catalog.load_ai_kit_spec_module`; no broad `except`.
- A probe script (no jev, no process) confirmed the six payload summaries, the keyword cases, the redaction of the
  run-time token, the prerelease range and the invalid-heading skip before the test-only lanes ran.
- `tests.test_curated_config_changelog` 38 tests, `tests.test_curated_config_docs` 56, `tests.test_gate_scope` 62,
  `tests.test_arch` 120, `tests.test_arch_hardcoded_models` 23, `tests.test_skill_text_history` 45: all ok.
- unit + arch under orch-guard: 214/214 modules passed, peak 7 runner processes, nothing killed.
- Deferred e2e (the Task 1 commit hook deferred it to push), run at a clean HEAD under orch-guard:
  `tests.test_ai_kit_gsd_curated_config_matrix` ok, 35 tests, 1/1 modules passed (154.6 s).
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each.
- Scope: `git diff --name-only 1e42ac7..HEAD` prints exactly the four `files_modified` paths;
  `tests/fixtures/no_hardcoded_models_baseline.json` unchanged.
- SKILL.md: none changed (ai-kit-gsd-curated-config SKILL.md 420 lines, 4665 words before and after).

## Deviations

- Plan text: Task 1's test import list omitted `time`, which `test_long_entry_is_cut_and_labelled_fast` needs; the
  lane added `import time` (recorded in the anchor notes before the lane).
- `jev_label_entries` returns `{}` on `jev is None or entry_path is None` (one extra narrowing for pyright).
- The keyword data-loss case uses `could cause DATA LOSS` (upper case), which still exercises the case-insensitive match.

## For the next plan

`summary` sends the leading bold title only; entries with no leading title or no safe title text keep the keyword
default; `jev_label_entries` bounds all jev batches by `JEV_BUDGET_SECONDS`; `label_entries` and its signature are as
planned.
