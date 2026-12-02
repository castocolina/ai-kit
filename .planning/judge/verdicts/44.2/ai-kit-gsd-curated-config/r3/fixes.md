# Loop 44.2 round 3 fixes: ai-kit-gsd-curated-config

Round 3 (judged at e5b08c7): referee-one A 91.2 (2 high), native Opus high A 92.0 (0 high). Both judges at
grade A, so the loop ends (owner D-11); its 2 high findings (3 or fewer) are fixed here with no further
round. The skill's digest is stale by design until its next loop.

- D8-1 (referee-one, high, references/v1-path.md:17): `ensure-project` called `config-new-project` without
  `apply`'s user-defaults preflight, so a `~/.gsd/defaults.json` holding `depth` without `granularity`
  could be rewritten by gsd-core. `ensure-project` now runs the same check (`apply.user_defaults_problem`,
  shared) before creating a config and refuses with exit 2 and no write. Files:
  `ai_kit_gsd_curated_config/cli.py`, `ai_kit_gsd_curated_config/apply.py`, `references/v1-path.md`,
  `references/commands.md`; test `tests/test_ai_kit_gsd_curated_config.py`
  `test_ensure_project_refuses_legacy_user_defaults_before_creating`.
- D8-2 (referee-one, high, references/runner.md:105): `ready` is only the renderer's template check. The
  reference now says so, requires the `--print-argv` check (approved runtime, installed binary, model)
  before calling a lane configured, and `template=14` with no pending `.new` for `ai-kit-cross-ai`'s
  dispatch contract. File: `references/runner.md`.

Mediums and lows of this round stay open for the next loop (D-11): referee-one D5-1, D6-1, D7-1, D8-3,
D4-1, D7-2; native D5-1, D8-1, D8-2, D1-1, D3-1, D4-1, D6-1, D7-1.

SKILL.md: 445 lines, 5025 body words before; unchanged after (the fixes are in code and references).

## Post-record commits

Every commit that touched `skills/ai-kit-gsd-curated-config/` after the commit this round judged (e5b08c7), named for the judged-digest check (closing fix, 2026-12-02):

- a1147c9: the two round-3 highs above (`ensure-project` shares `apply`'s user-defaults preflight).
