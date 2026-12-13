# v1 subcommand run record (2026-11-27)

Environment: scratch HOME and GSD_HOME (XDG cache and config folders inside it), a PATH holding only node and git, AI_KIT_REFUSE_REAL_HOME=1 and nothing else (no inherited GIT_ variable), and a fixture project in the system temp folder, outside this checkout, with its own `git init` run in that environment (its git toplevel checked to be itself), a `package.json` naming react and an `AGENTS.md`; its `.claude/gsd-core` links this checkout's gsd-core 1.22.0. Each command ran once, in the v1 path's order, as `python3 <entrypoint> ...` in its own process group with a 45 s timeout (a timed-out command's whole group is killed). That kills only the group the run started, so after every command the script also stopped any of its own processes whose command line or working folder still named the fixture; the leftover-processes line counts them. Output keys are the top-level JSON keys of stdout, never values; `(all null)` marks an object whose values are all null; changed files are paths under the fixture (`project/`) or the scratch HOME (`home/`). The real-home line compares the modification times of three user-level files (the Claude settings, the GSD defaults and the opencode config) under the passwd home folder: a tripwire, not proof that no user-level path was read or changed. The checkout-config line compares the sha256 of this checkout's `.planning/config.json`.

| # | date | command | argv | exit | output keys | changed files |
|---|---|---|---|---|---|---|
| 1 | 2026-11-27 | ensure-project | python3 <entrypoint> ensure-project --project-dir <project> | 0 | ensured | project/.planning/config.json |
| 2 | 2026-11-27 | apply-profile | python3 <entrypoint> apply-profile --profile adaptive --project-dir <project> | 0 | applied, key, value | project/.planning/config.json |
| 3 | 2026-11-27 | apply-critical-agents | python3 <entrypoint> apply-critical-agents --project-dir <project> | 0 | unconditional_written, heavy_sweep_applied, heavy_agents_written, degraded_reason | project/.planning/config.json |
| 4 | 2026-11-27 | detect-execution-candidate | python3 <entrypoint> detect-execution-candidate | 0 | cli, model, rule (all null) | none |
| 5 | 2026-11-27 | apply-execution | python3 <entrypoint> apply-execution --project-dir <project> | 0 | cross_ai_execution_written, cross_ai_command_written, degraded_reason, runner, notes | project/.planning/config.json |
| 6 | 2026-11-27 | detect-review-candidate | python3 <entrypoint> detect-review-candidate | 0 | cli, model, rule | none |
| 7 | 2026-11-27 | apply-review | python3 <entrypoint> apply-review --cli claude --model opus --project-dir <project> | 1 | empty | none |
| 8 | 2026-11-27 | detect-claude-md-path | python3 <entrypoint> detect-claude-md-path --project-dir <project> | 0 | path | none |
| 9 | 2026-11-27 | apply-claude-md-path | python3 <entrypoint> apply-claude-md-path --path ./AGENTS.md --project-dir <project> | 0 | applied, key, value | project/.planning/config.json |
| 10 | 2026-11-27 | detect-frontend | python3 <entrypoint> detect-frontend --project-dir <project> | 0 | frontend_present | none |
| 11 | 2026-11-27 | apply-workflow-defaults | python3 <entrypoint> apply-workflow-defaults --ui-phase true --ui-review true --project-dir <project> | 0 | bundle_written, ui_phase, ui_review | project/.planning/config.json |

leftover processes: none
real home: unchanged
checkout config: unchanged
