---
phase: 44-curated-config-writes-the-agreed-settings
plan: 07
subsystem: curated-config effort sync follow-ups
tags: [effort-sync, worktree, followups, approval, stale-report]
requires: [44-06]
provides:
  - "host.linked_main_checkout(project_dir, root, run_fn) -> str | None (public wrapper of _linked_main_checkout)"
  - "followups.SyncDirs(config_root, project_dir) NamedTuple; effort_sync_argv(node, tools, host_name, dirs: SyncDirs, *, apply) (five parameters, pylint max-args 5)"
  - "followups: _sync_candidates (checkout within its git toplevel, then in a linked worktree the same folder of the main checkout within the main checkout), _target_problem, _sync_dirs (HOME, a user-level host config folder from gsd_tools.gsd_core_roots minus local_gsd_core_roots, and a folder/host dir/agents folder resolving outside its boundary are never offered; a note names each), _build_effort_rows (one effort_sync row per directory; REQUIRE_IDS unchanged, so one --require effort_sync and one --fingerprint cover both)"
  - "_resolve_effort_argv swaps only the node and gsd-tools items ([node, tools, *row.argv[2:]]), so each row keeps its --config-dir"
  - "cli._approval_refused: an --approve of a block holding an effort_sync row without --fingerprint exits 2 (`the effort sync needs --fingerprint from approve_with; ...`); an installer-only approve is unchanged"
  - "followups.AGENT_FILE_EXT {claude: .md, codex: .toml, opencode: .md}; effort_dry_run_changes(argv, run_fn, env) -> [{path, agent, from, to}] | None (a codex field \"model\" change is left out; effort_dry_run_count still counts every entry); verify_sync(result, ctx) -> {agents_dir, status, stale, skipped, read_failures} with status ok | stale | unverified | failed; approve_output(results, ctx) adds `verification` and `stale_agents` only when an effort row ran"
affects: [44-08, 44-10, 44-11]
key-files:
  created: []
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/host.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/followups.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py
    - tests/test_curated_config_followups.py
    - tests/test_curated_config_apply_e2e.py
metrics:
  tasks: 3
  commits: 4
---

# Phase 44 Plan 07: two-directory effort sync Summary

When an apply changes `effort.*` keys and the checkout is a linked worktree, `followups` lists two `effort_sync` rows:
the checkout (`--config-dir <checkout>/<host dir>`), then the launch directory, the same folder in the main checkout
(`--config-dir <main checkout>/<host dir>`, detail `launch directory <dir>: the same folder in the main checkout of this
linked worktree; ...`); both carry `--project-dir <checkout>` and cwd the checkout. Both rows keep the id `effort_sync`,
so `approve_with` names `--require effort_sync` once with one `--fingerprint` over both rows, and one approval runs both.
Listing runs only dry runs. An effort approve without `--fingerprint` is refused, and a block whose launch row changed
after listing is refused by the existing fingerprint check (neither directory runs).

A checkout that is its own launch directory, or a project nested in the main checkout, lists one row. A project nested in
a linked worktree maps to the same nested folder of the main checkout, whose boundary is the main checkout itself. Not
offered (a note each): the home folder (`... it is the home folder, so its host dir is the user-level config`), a host dir
equal to a user-level host config folder (`... its host dir is a user-level config folder`, for example
`CLAUDE_CONFIG_DIR`), and a folder, host dir or `agents` folder that resolves (realpath, `os.path.commonpath`) outside
its boundary (`... the folder, its host dir or its agents folder resolves outside <boundary>`). These checks run again at
`--approve`, because the block is rebuilt and fingerprinted again.

After an approved run, `followups --approve` prints `{"results": [...], "verification": [...], "stale_agents": [...]}`
when at least one effort row ran (also when one failed); with no effort row the output stays `{"results": []}`. Each
`verification` row comes from that directory's own `effort sync --dry-run`: `failed` when its sync exited non-zero;
`unverified` when the dry run cannot be read, answers with a `reason`, reports `read_failures`, the host is codex, or
claude's `--raw` dry run prints anything but `ok` or `changed`; `stale` when the dry run still reports changes; else
`ok`. `skipped` is reported and never decides a status. `stale_agents` flattens every row's `stale` items
`{path, agent, from, to}` with `path` = `<agents_dir>/<agent>.md` (`.toml` on codex).

## Commits

- `b0ae878` feat(44-07): list the effort sync for the checkout and the worktree launch directory
- `5f5eeea` test(44-07): split the two-directory effort sync tests into the named cases
- `ac1896a` feat(44-07): report agent files still on the old effort after the approved sync
- `d35158d` test(44-07): sync two real agents dirs from a linked worktree

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first at
ff47a5f, `tmp/run-2026-11-23/anchors-44-07.md`; plan base and the e2e test count 12 written by the chunk agent):

- lane a (Task 1) ok in 288 s, commit b0ae878: the code matched the plan, but the lane merged the plan's named tests into
  three parameterized ones (`test_nested_targets`, `test_unsafe_launch_targets`, `test_effort_approval_binding`) and
  dropped `_inside_any` and the exact-note equality, so two acceptance greps printed 0 and 5.
- lane a2 (test fix-up, tests file only) ok in 166 s, commit 5f5eeea: the 15 named tests of step 11 with every listed
  assertion, `_inside_any`; acceptance greps 6 and 9.
- lane b (Task 2) ok in 407 s, commit ac1896a (fixed ruff line lengths and 19 pyright findings before committing).
- lane c (Task 3) ok in 208 s, commit d35158d.

Every lane `status=ok attempts=1`.

## Checks (run by the chunk agent)

- Every acceptance grep of the three tasks printed its expected count (Task 1: 1/1/1/8/0/1/6/1/1/0/9; Task 2:
  7/1/1/0/8/1/1/1; Task 3: 1/1/2/2/1).
- Task 3's report run (`tmp/p44-07/report/tests.test_curated_config_apply_e2e.json`): `rc 0`, `skips []`, `ran 13`
  (12 before), so the real two-directory test ran, not skipped.
- Plan verification at d35158d, in pairs: followups 55, apply 141, inventory 117, apply_e2e 13 (`ok in 22.8s`, under the
  34 s refresh line, so `E2E_RECORDED_SECS` stays), arch 120, arch_hardcoded_models 23, skill_text_history 45: all ok.
- The chunk agent read every test diff against the plan's assertion lists: none dropped. Removed lines: Task 1's
  parameterized tests (replaced by the named ones in 5f5eeea) and, in Task 3, a pure rename of a loop variable `host` to
  `host_name` in `TestEffortTablesDrift` (ruff flagged it as shadowing the new `host` import). The two approve tests the
  plan names (`test_idempotent_second_approve`, `test_opencode_one_approve_runs_installer_and_effort`) gained a listing
  call and the fingerprint; no assertion changed. No existing count assertion needed a change for the extra dry runs
  (they already filtered `--apply`).
- Real-checkout guard: the chunk agent hashed this checkout's `.claude/agents/*` and `.claude/gsd-file-manifest.json`
  (36 files) before lane a and after lane c: identical. The e2e syncs only `tempfile.mkdtemp` folders; its HOME agent
  file keeps its bytes and `st_mtime_ns`.
- Scope: `git diff --name-only ff47a5f HEAD` lists the five `files_modified` paths only.
- Gates at d35158d: unit+arch under orch-guard `219/219 modules passed` (peak 7 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; the commit hooks deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` to push, so the chunk agent ran it under the guard at the clean HEAD:
  35 tests ok in 163.5 s, `1/1 modules passed`; `make check-dogfood` after this SUMMARY.
- Real-config audit after each lane: host-session paths only (`~/.codex` logs and models cache,
  `~/.claude/skills/synced`).

## Deviations

- Task 1 took two commits (the feat commit plus the test fix-up), both in this plan's contiguous run.
- Docstrings and comments are shorter than the plan's wording (line length); behaviour is as the plan states.
- Task 3 renamed the loop variable `host` in `TestEffortTablesDrift` to `host_name` (shadowing of the new `host`
  import); the test's proof is unchanged.
