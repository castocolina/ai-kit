---
phase: 43-curated-config-reads-docs-at-the-installed-tag
plan: 02
subsystem: curated-config tagged docs reader (gsd_docs.py)
tags: [tagged-docs, per-version-cache, source-labels, network-consent, cache-confinement]
requires: [43-01]
provides:
  - "gsd_docs.read_docs(DocsRequest, paths=DOC_PATHS): rows {path, source, status, cache_path, note, text} from raw GitHub at v<version>, a sha-verified per-version cache under <project>/.aikit/gsd-docs/<version>/ with meta.json, or the installed copy"
  - "gsd_docs.latest_version(offline, fetch_fn=None): the npm registry's latest gsd-core version, or None with the reason"
  - "gsd_docs.key_source(project_dir, version, installed_root, key): tagged docs / installed copy / unverified from the cache and installed pages only, never fetching"
  - "constants for the later CLI step: DOC_PATHS, FALLBACK_PATHS, SOURCE_* labels, NOTE_REFUSED, GITIGNORE_HINT, MAX_BYTES, USER_AGENT"
affects: [43-03, 43-04, 43-07]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/gsd_docs.py
    - tests/test_curated_config_docs.py
  modified:
    - Makefile
    - .pre-commit-config.yaml
decisions:
  - "Task 1 ran as two lanes (module plus tracer tests, then the confinement and read-bounds test classes) for the lane time limit, so the plan has four commits instead of three; the fold merges them"
metrics:
  tasks: 3
  commits: 4
---

# Phase 43 Plan 02: tagged docs read, per-version cache and source labels Summary

`gsd_docs.py` (stdlib only, no CLI wiring yet) validates a gsd-core version, fetches `CHANGELOG.md` and
`docs/CONFIGURATION.md` at the version's tag through an injectable fetcher, caches them per version with a sha256
`meta.json` through the shared atomic writer, falls back to the installed copy when offline or unreachable, reads the
latest published version from the npm registry, and labels one config key's source from the cache. Fetched text is
stored and returned, never run.

## Commits

- `b170639` feat(43-02): read the open-gsd docs at the installed tag into a per-version cache
- `8b3a5ce` test(43-02): pin the cache confinement and the bounded reads
- `b8a27f0` test(43-02): pin every docs row condition and the cache refusals
- `e340ae9` feat(43-02): latest published version and per-key source labels

## Row table (for the later gsd-docs CLI step; the CLI drops `text`)

| condition | source | status | cache_path / note |
|---|---|---|---|
| invalid or empty version | unverified | invalid_version | no fetch, no `.aikit` |
| sha-verified cache hit (offline or not) | tagged docs (cached) | cached | cache_path set, no fetch |
| fetched | tagged docs | fetched | cache_path set, or None with note `cache refused` / `cache unavailable` / `cache write failed` |
| 404 at the tag | unverified | tag_not_found | no other tag tried |
| offline, unreachable, too_large, bad_encoding with an installed copy (docs/CONFIGURATION.md only) | installed copy, not the tagged docs | that reason | |
| the same with no installed copy (CHANGELOG.md always) | unverified | no_installed_copy | note = that reason |
| any row but the cache hit after a refused cache read | (as above) | (as above) | note gains `cache refused` (`offline; cache refused`) |

The added `note` field carries the refusal and fallback reasons; `latest_version` returns
`{"version", "source", "status"}` with statuses `offline`, `ok`, `invalid_version`, `bad_json` and the fetch statuses.

## Checks (run by the chunk agent)

- Every acceptance count of Tasks 1-3 as the plan states (5 public defs, 2 NamedTuples, `_confined`/`_read_capped`,
  `O_NONBLOCK`, `S_ISREG`, `_ShortReadError`, the 3 bounds tests, 5 link tests, 4 + 4 + 5 Task 2 names, `MAX_BYTES + 1`
  3 times, 3 Task 3 classes, the prefix test); the module reaches `ai_kit_spec` only through
  `gsd_catalog.load_ai_kit_spec_module("cache")`; the test module ends with the `__main__` guard.
- `tests.test_curated_config_docs`: 56 tests pass (inside the unit group run).
- unit + arch under orch-guard: 213/213 modules passed, peak 8 runner processes, nothing killed.
- Deferred e2e (the Task 3 commit hook deferred it to push), run at a clean HEAD under orch-guard:
  `tests.test_ai_kit_gsd_curated_config_matrix` ok, 35 tests, 1/1 modules passed (152 s).
- `make ruff`, `make pyright`, `make vulture`, `make pylint`, `make check-dogfood`: exit 0 each.
- Scope: `git diff --name-only f46e92d..HEAD` prints exactly the four `files_modified` paths;
  `tests/fixtures/no_hardcoded_models_baseline.json` unchanged.
- SKILL.md: none changed (ai-kit-gsd-curated-config SKILL.md 420 lines, 4665 words before and after).

## Deviations

- Task 1 split into two lanes and two commits (`b170639` module, tracer tests and listings; `8b3a5ce` the
  `TestCacheConfinement` and `TestReadBounds` classes); no module change was needed in the second lane.
- The shortcut comment about redirects sits above `_ShortReadError`, directly before `_urlopen_bytes`'s class
  dependency, rather than on the function itself.
- `test_large_body_under_the_cap_passes` narrows `result.text` with an `assert` for pyright; the prerelease test also
  asserts exact tag URLs.
- `key_source` with an invalid version still reads the installed pages (the plan's body does the same: only the cache is
  skipped).
