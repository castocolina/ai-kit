---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 04
subsystem: curated-config gsd-docs subcommand (cli.py)
tags: [gsd-docs, update-offer, followups, tagged-docs, offline]
requires: [43-02, 43-03]
provides:
  - "`gsd-docs --project-dir <dir> [--host <host>] [--offline]`: one JSON object {installed, installed_reason, host, docs (rows without text), latest, update, gitignore_hint}; no --approve, never runs an installer"
  - "update block {offer, reason, counts, decided_by, entries (high and medium, at most 20), changelog (latest-tag row or null), followup (gsd_core_update row with fingerprint, or null), followup_reason, disclosures}"
  - "followups.followup_dict and followups.disclosures (public renames of the private helpers, texts unchanged)"
affects: [43-07]
key-files:
  created:
    - tests/test_curated_config_gsd_docs_cli.py
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/followups.py
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "none beyond the plan; docstrings and the test-module docstring reworded to fit the line limit"
metrics:
  tasks: 3
  commits: 3
---

# Phase 43 Plan 04: gsd-docs subcommand Summary

`gsd-docs` resolves the installed gsd-core (a version failing `gsd_docs.valid_version` reads as none), reads its docs
at the version tag through `gsd_docs.read_docs` (rows printed with source, status, cache_path and note, never the
text), reads the registry's latest version, reads `CHANGELOG.md` at the latest tag into its own cache folder only
when latest is newer, labels the newer entries through `changelog.label_entries` (jev runs with the project as its
working folder), applies `changelog.offer_rule` and prints the pinned project-local update command as the follow-up
row `gsd_core_update` with its fingerprint and every installer disclosure. A build-suffixed latest gets no row and
says why. `--offline` and a missing installed version fetch nothing.

## Commits

- `d7ed563` feat(43-04): gsd-docs prints the tagged-docs sources and the update offer
- `3b59f27` test(43-04): gsd-docs offer, offline, cache and refusal cases
- `1a2209c` test(43-04): gsd-docs cache boundary, warm offline, unreadable changelog and disclosures

## Checks (run by the chunk agent)

- Every acceptance line of Tasks 1-3 (two `"gsd-docs"`, `_DOCS_FETCH`, `_cmd_gsd_docs`, `"gsd_core_update"`, the
  build-suffix reason, `followup_dict`/`disclosures` defs, no `_followup_dict` or `_disclosures` left,
  `followups_mod.disclosures()`, the `functools.partial` binding, `_register_read_parsers` def and call, 13 test
  classes, `"latest unknown"`, `"no installed version"`, `"cache refused"`, `tmp/p43-04/plan-base.txt` = bb43a82).
  The Task 2 class-count pattern has no trailing `\(`, so after Task 3 it also matches `TestOfflineWarmCache` and
  prints 8; the seven Task 2 classes are all present.
- `tests.test_curated_config_gsd_docs_cli` 20 tests, `tests.test_curated_config_followups` 32,
  `tests.test_curated_config_docs` 56, `tests.test_curated_config_changelog` 38, `tests.test_gate_scope` 62,
  `tests.test_arch` 120, `tests.test_arch_hardcoded_models` 23, `tests.test_skill_text_history` 45,
  `tests.test_curated_config_inventory` 117, `tests.test_curated_config_skills` 103: all ok.
- unit + arch under orch-guard: 215/215 modules passed, peak 8 runner processes, nothing killed.
- Deferred e2e (the Task 1 commit hook deferred it to push; the other covering e2e modules are within the commit
  budget and ran in that hook), run at a clean HEAD under orch-guard: `tests.test_ai_kit_gsd_curated_config_matrix`
  ok, 35 tests, 1/1 modules passed (149.5 s).
- `make ruff`, `make pyright`, `make vulture`, `make pylint` (`_build_parser` unchanged in size), `make check-dogfood`:
  exit 0 each.
- Scope: `git diff --name-only bb43a82..HEAD` prints exactly the five `files_modified` paths;
  `tests/fixtures/no_hardcoded_models_baseline.json` unchanged.
- SKILL.md: none changed (ai-kit-gsd-curated-config SKILL.md 420 lines, 4665 words before and after).

## Deviations

- `make_project`'s `version` parameter is annotated `str | None` for pyright; the equal-version test pins the exact
  ordered fetch list (the plan asked for exactly three URLs; the list is those three).
