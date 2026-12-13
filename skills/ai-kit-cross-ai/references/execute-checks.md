# Execute result checks

The detail behind the execute result checks in the ai-kit-cross-ai skill: which tasks count,
the finding codes in print order, and which result wins. Section numbers refer to
[`../SKILL.md`](../SKILL.md).

After a spawned execute run the runner checks the result against the prompt's plan and the commits since the run's baseline. Planned tasks are the prompt's `<task>` blocks whose type is absent or not a checkpoint type, each with its `<name>` and `<files>`; a task is covered when a commit since the baseline touched one of its files (a trailing `/` covers a directory), and a task with no files, or only glob patterns, is unchecked. Each finding prints one `cross-ai: finding reason=<code> detail=<text>` line before the status line (values redacted, control characters removed, at most 10 paths or phrases, then `(+N more)`), in this order:

| # | Finding | Result | Meaning |
|---|---|---|---|
| 1. | `no_commit` | partial | exit 0 with an answer and planned tasks, but no commit since the baseline |
| 2. | `task_uncovered` | partial | a checkable task has no covering commit, or the `--plan-id` commit count is short; the missing task names are printed |
| 3. | `admits_skipped` | partial | the answer holds an admission phrase outside fenced and inline code; the phrase is printed |
| 4. | `forbidden_path` | contract_violation | a forbidden path changed (committed or not) and the prompt's `<files>` does not name it |
| 5. | `no_tree_change` | info | the lane printed output but changed nothing in the checkout for the idle time |
| 6. | `outside_plan_files` | info | paths changed outside the prompt's `<files>`, counted |
| 7. | `uncommitted_edits` | info | the end tree differs from HEAD in paths that were clean at the baseline |
| 8. | `baseline_replaced` | info | a stored baseline record was rejected (invalid, future, expired, rebased or missing) and a fresh one taken; the reason is printed (a `--baseline` replacement prints no finding) |
| 9. | `coverage_unchecked` | info | tasks the runner could not check |

The Result column applies only to an otherwise successful attempt: there `contract_violation` wins over `partial`, and `no_change` (a clean tree) and unavailable Git evidence (`git_error` or `git_timeout`) win over both. `partial` (exit 1) writes no answer to stdout, so GSD cannot record it as a summary. An execute run that ends with another status, a failed attempt included, keeps that status and exit and still prints its findings: they are evidence and the missing list for the resume, never a reason to take the `partial` path. Files the owner left dirty and never touched are never the lane's. A lane hosted in a herdr tab is checked by the same rules on the same inputs.

## Baked defaults

Their baked defaults sit beneath the call: `CONFIG.idleTimeoutS` (shipped as 0; 0 or absent is off), and two seed lists in the runner that an optional CONFIG key replaces: `CONFIG.forbiddenPaths` (seed `.planning/STATE.md`, `.planning/ROADMAP.md` and `.planning/REQUIREMENTS.md`, the files GSD's orchestrator owns) and `CONFIG.admissionPhrases` (a short seed of lowercase phrases, labeled judged). Neither key is in the shipped CONFIG; a value that is not a list of strings prints `cross-ai: note: CONFIG.<key> is not a list of strings; the seed list is used`. A seed never decides which runtime or model runs; the owner replaces it in CONFIG, and every match is printed.

## Exec lane environment

The runner sets `AI_KIT_REFUSE_REAL_HOME=1` in the environment of every exec lane whose working directory is inside an ai-kit checkout: the nearest folder above it that holds `.git` also holds `skills/ai-kit-spec-review/ai_kit_spec/detection.py` and `tools/setup.py`. With it, `tools/setup.py` refuses a run whose HOME is the real home.

## Supervision flags

The values and exits behind the short table in SKILL.md section 1. None of these flags prints a `cross-ai: setting` line or changes the runtime, the model or the argv.

| Flag | Value | What it does |
|---|---|---|
| `--baseline <sha>` | a commit, 7 to 64 hex characters, checked against the repository | replaces the stored start-of-task baseline the execute checks compare against |
| `--blocked-clear <pool>` | a pool string such as `<provider>:free` | deletes the pool's blocked-until record (the owner's re-enable), spawns nothing and exits 0 (1 when the delete fails) |
| `--blocked-status <pool>` | a pool string such as `<provider>:free` | prints `blocked_until=<time or -> failures=<n>` for the pool, spawns nothing and exits 0; a missing or malformed record prints `-` and `0` |
| `--forbid <path>` | repeatable, relative to the repository; a trailing `/` covers a directory | adds a forbidden path to the post-run check: a change to it that the prompt's `<files>` does not name is a `forbidden_path` finding; it is not a write barrier, so a caller that needs an absolute prohibition needs verified write containment |
| `--idle-timeout <seconds>` or `--idle-timeout default` | 0 to 86400, 0 is off; `default` is 900 s | turns the idle watchdog on for this call ([hosting-and-locks.md](hosting-and-locks.md), Idle watchdog) |
| `--plan-id <id>` | a GSD plan id such as `12-03` | requires at least as many commits with the subject `<type>(<id>):` as the plan has tasks; the file-overlap coverage check runs on its own, and one commit can cover several tasks, so neither check proves one distinct commit per task |
| `--pool <pool>` | a pool string such as `<provider>:free`, for a lane the owner flagged `usage_limited` | a quota stop on a lane that is not a confirmed router lane writes the pool's blocked-until record; the runner never skips or switches a lane because of one |
| `--sweep` | no value | cleans up after runs that were killed hard, spawns no lane (only `herdr tab list` and `tab close`), takes no lock and exits 0 |

## Evidence

- The admission phrases are a judged seed from earlier execute reports that admitted skipped work; their recall is unverified.
- The forbidden-path default is the set of planning files GSD's orchestrator owns and writes itself.
