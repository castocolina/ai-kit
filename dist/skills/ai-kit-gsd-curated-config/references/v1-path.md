# v1 path (kept, secondary)

Read only when running the v1 flow. Never run v1 `apply-execution`/`apply-review` on a project
v2 `apply` configured: `apply-execution` overwrites `workflow.cross_ai_command` with its own
single-runtime runner command, dropping the runtime and model menu v2 chose.

One curated question (`model_profile`) plus detected and preset steps. Use it only when the
user asks for v1 by name and the target has no `.planning/config.json` yet, or the user confirms v2
never configured it; when that is unknown (a config with no runner hook proves nothing: v2 with
execution off writes none), use v2 and its dry run. v1 has no plan review or dry run: each `apply-*` call writes
at once. Before each write, show the user the command with the values passed on it, and say that
every `apply-*` except `apply-profile` and `apply-claude-md-path` also writes keys its flags do
not show (preset bundles, the runner command, review lanes), which v1 cannot preview; run it only
after they answer, whatever they say about speed. A user who wants every key before the write
gets the v2 dry run instead. Order and safeguards:

1. `ensure-project` first, always: without it `config-set` creates a sparse one-key config
   (observed with this skill's gsd-core runs, not an upstream statement; check live). It refuses
   (exit 2) with no write when the user-level `defaults.json` holds `depth` without `granularity`,
   as `apply` does: report that file and the reason, and never edit it.
2. `apply-profile`, then `apply-critical-agents`.
3. Run each `detect-*-candidate`, show the result, and pass its `{cli, model}` through
   unchanged: `apply-execution` flags are optional (omit both when nothing matched);
   `apply-review` flags are required. `detect-review-candidate` does not exclude the host CLI
   (opencode is tried first, and `claude`/`opus` is its native last resort): when the result
   names the host, say the review is not cross-AI before `apply-review`.
4. `detect-claude-md-path`: skip `apply-claude-md-path` when it prints `{"path": null}`.
5. `detect-frontend`, then `apply-workflow-defaults` with that boolean for both UI flags.
6. `apply-execution` can exit 0 without configuring execution. It always writes
   `workflow.cross_ai_execution: true` first (`cross_ai_execution_written` is always true), even with no
   `--cli`. Read its JSON: `cross_ai_command_written` false with a `degraded_reason` (`runner_not_ready`,
   `no_candidate`, `no_model`, `unsafe_hook_token`, `unsupported_model_id`, `no_builder`) means the command was left
   absent or unchanged while execution is on: say so before the call. After it, read
   `workflow.cross_ai_command` back with the target's gsd-tools `config-get` and report which case holds:
   no hook (execution on with nothing to run), a retained older hook (it now runs on every GSD
   execution call), or unverified (the read failed); never call a retained hook absent. The user turns
   execution off in `gsd-settings`. Report the reason and the printed notes (a copilot target's note, that
   its error rows are unverified, it runs with all tools allowed and its prompt shows on argv, is
   relayed verbatim before calling copilot execution configured); for `runner_not_ready`, fix the
   runner `ensure-runner` reported and re-run before telling the user execution is configured.
   `unsafe_hook_token`: the model id holds a character GSD's unquoted hook would split or glob
   (nothing was rendered; pick another id). `unsupported_model_id`: the id fails the runner's
   generic model-id floor; nothing was rendered. That floor does not check each runtime's grammar, so
   a bare pi or opencode id can still be written; the runner then only prints an advisory note on the
   unusual shape, ends `bad_model` when its live model listing lacks the id, and otherwise leaves the
   id to the CLI. Pass an inventoried `provider/model` id there. `no_builder`: the hook builder returned no command for this runtime (a
   missing `ai-kit-spec-review` sibling is an exit 2 before any write).

```bash
python3 "$ENTRYPOINT" ensure-project --project-dir "<target>"
python3 "$ENTRYPOINT" apply-profile --project-dir "<target>" --profile <profile>
python3 "$ENTRYPOINT" apply-critical-agents --project-dir "<target>"
python3 "$ENTRYPOINT" detect-execution-candidate
python3 "$ENTRYPOINT" apply-execution --project-dir "<target>" --cli <detected cli> --model <detected model>
python3 "$ENTRYPOINT" detect-review-candidate
python3 "$ENTRYPOINT" apply-review --project-dir "<target>" --cli <detected cli> --model <detected model>
python3 "$ENTRYPOINT" detect-claude-md-path --project-dir "<target>"
python3 "$ENTRYPOINT" apply-claude-md-path --project-dir "<target>" --path "<detected path>"
python3 "$ENTRYPOINT" detect-frontend --project-dir "<target>"
python3 "$ENTRYPOINT" apply-workflow-defaults --project-dir "<target>" --ui-phase <true|false> --ui-review <true|false>
```

