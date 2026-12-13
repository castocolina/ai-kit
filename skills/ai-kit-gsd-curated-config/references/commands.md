# Exit codes and the subcommands outside SKILL.md's table

Read when a subcommand exits non-zero and its stderr line does not say what to fix, on a failure state
below, or when you need
a subcommand that SKILL.md's "Subcommand reference" table does not list.

## Exit codes

| Exit | v1 subcommands | v2 subcommands |
|---|---|---|
| `0` | the call finished; for `apply-execution` read `cross_ai_command_written` and `degraded_reason` before calling it configured | success (read the JSON for warnings and `needs_choice`) |
| `2` | install problem (sibling skill, `node` or `gsd-tools.cjs` missing) or, for `apply-execution`/`apply-review`, an unrecognized `--cli` before any write. Surface stderr verbatim; do not retry | a refusal you can fix: bad `--out`, inventory digest mismatch, open `needs_choice`, malformed inventory or plan, held apply marker, refused `plan-set` value, skipped `agent_skills` reference — or the same install problems. Read the stderr line, fix the input, re-run (`inventory`/`recommend` first when it says so) |
| `1` | a gsd-tools read/write failed | `apply` write failed and rolled back (or `restore_error`); a follow-up command failed |

The rendered runner (`cross-ai.mjs`) has its own exits: [`runner.md`](runner.md#runner-exits).

## Failure states

Report each as such:

- **`restore_error` (exit 1):** rollback failed — marker, config backup and runner snapshot
  stay. Do not delete the marker. The next `apply` refuses and prints the recovery steps
  recorded in the marker; follow them.
- **Exit 0 with cleanup warnings:** the apply **committed** — config and runner hold the
  applied state; **never** restore its backup. Delete only the leftovers the warning names.
  If a marker remains, the next `apply` refuses (exit 2) and prints the recovery steps
  recorded in it (the dry run does not check the marker).
- **Runner `git_timeout` or `git_error` status** (git could not read the work tree): the call
  ends there, exit 1, with `tree=unknown`. Claim nothing about the tree, and report the
  `cross-ai: report`, `cross-ai: upstream` and `AIKIT-XAI` lines only. Nothing proves the CLI wrote nothing, and a
  template 9 runner never runs a second CLI, whatever the outcome. **`tree=unknown`** on a run
  outside any git work tree means the CLI ran without the check: report that, and do not read
  it as a clean or dirty tree.
- **Effort sync** is not offered on claude and opencode when the inventory points at a workstream
  config (ai-kit's reading: gsd-core sync reads only the root config; check live). A codex workstream
  still gets the rows.

## Other subcommands

| Subcommand | Flags | Role |
|---|---|---|
| `ensure-project` | `--project-dir` | runs only gsd-tools `config-new-project` (the approved first write of a new config: [`writes.md`](writes.md) "Removals on a new config"); exit 1 means it failed and no apply ran; exit 2 with `ensure-project refused` means the user-level `defaults.json` holds `depth` without `granularity` (report it, never edit it, stop). It finds gsd-tools in `<root>/gsd-core`, `.claude/gsd-core`, `.codex/gsd-core`, then the global installs, not in the `.pi`/`.opencode`/`.cursor` folders `inventory` and `apply` try first: on such a host, check that it names the same gsd-core as the inventory's `gsd_core.path`; when it does not, stop with a plan-only report ([`writes.md`](writes.md) "Removals on a new config" holds the apply-anyway exception) |
| `classify-skills` | `--cwd` (optional; without it, the current directory) | advisory role proposals for unsorted skills (jev only, after Step 0's yes) |
| `confirm-skill-role` | `--name`, `--role`, then `--cwd <target>` or `--global` | writes one accepted sort to `<target>/.aikit/config.toml` (or the user file with `--global`) |
| v1: `apply-profile`, `apply-critical-agents`, `apply-execution`, `apply-review`, `apply-workflow-defaults`, `apply-claude-md-path`, `detect-claude-md-path`, `detect-frontend` | `--project-dir`, plus the flags in [`v1-path.md`](v1-path.md)'s command block | [`v1-path.md`](v1-path.md) |
| v1: `detect-execution-candidate`, `detect-review-candidate` | none | [`v1-path.md`](v1-path.md) |
