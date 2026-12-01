# Exit codes and the subcommands outside SKILL.md's table

Read when a subcommand exits non-zero and its stderr line does not say what to fix, or when you need
a subcommand that SKILL.md's "Subcommand reference" table does not list.

## Exit codes

| Exit | v1 subcommands | v2 subcommands |
|---|---|---|
| `0` | the call finished; for `apply-execution` read `cross_ai_command_written` and `degraded_reason` before calling it configured | success (read the JSON for warnings and `needs_choice`) |
| `2` | install problem (sibling skill, `node` or `gsd-tools.cjs` missing) or, for `apply-execution`/`apply-review`, an unrecognized `--cli` before any write. Surface stderr verbatim; do not retry | a refusal you can fix: bad `--out`, inventory digest mismatch, open `needs_choice`, malformed inventory or plan, held apply marker, refused `plan-set` value, skipped `agent_skills` reference — or the same install problems. Read the stderr line, fix the input, re-run (`inventory`/`recommend` first when it says so) |
| `1` | a gsd-tools read/write failed | `apply` write failed and rolled back (or `restore_error`); a follow-up command failed |

The rendered runner (`cross-ai.mjs`) has its own exits: [`runner.md`](runner.md#runner-exits).

## Other subcommands

| Subcommand | Flags | Role |
|---|---|---|
| `ensure-project` | `--project-dir` | runs only gsd-tools `config-new-project` (the approved first write of a new config: [`writes.md`](writes.md) "Removals on a new config"); exit 1 means it failed and no apply ran. It finds gsd-tools in `<root>/gsd-core`, `.claude/gsd-core`, `.codex/gsd-core`, then the global installs, not in the `.pi`/`.opencode`/`.cursor` folders `inventory` and `apply` try first: on such a host, check that it names the same gsd-core as the inventory's `gsd_core.path`, or let `apply` create the config |
| `classify-skills` | `--cwd` (optional; without it, the current directory) | advisory role proposals for unsorted skills (jev only, after Step 0's yes) |
| `confirm-skill-role` | `--name`, `--role`, then `--cwd <target>` or `--global` | writes one accepted sort to `<target>/.aikit/config.toml` (or the user file with `--global`) |
| v1: `apply-profile`, `apply-critical-agents`, `apply-execution`, `apply-review`, `apply-workflow-defaults`, `apply-claude-md-path`, `detect-claude-md-path`, `detect-frontend` | `--project-dir`, plus each one's own flags (`<subcommand> --help`) | [`v1-path.md`](v1-path.md) |
| v1: `detect-execution-candidate`, `detect-review-candidate` | none | [`v1-path.md`](v1-path.md) |
