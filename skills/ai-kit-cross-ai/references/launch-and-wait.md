# Launch and wait

Per-host patterns for section 2 and section 3 of [`../SKILL.md`](../SKILL.md). Each section below
is named for the host the caller runs in, never for the target runtime: every example passes the
owner's `$RUNTIME` and `$MODEL` unchanged, the runner path `$RUNNER` section 2 resolved, and `$ROLE` as section 2 settles it (`review` for a
review, `execute` only for an authorized change; unresolved means stop before launching). Pick the pattern by what the host can do: a host whose
background primitive posts a completion notice uses it; any other host uses the foreground wait.

Every launch writes into its own scratch directory beneath an explicitly selected absolute
`SCRATCH_PARENT`, whose physical path is verified outside the work tree or in a directory git
ignores as a whole, per section 2 of [`../SKILL.md`](../SKILL.md). Do not rely on `TMPDIR`.
A lane's files are:
- `lane.out`: the answer (stdout);
- `lane.err`: the evidence (stderr), whose last line is the `AIKIT-XAI` status line;
- `lane.rc`: the exit code, written by the launch itself.
- `launch.txt`: the exact nonsecret outer context: working directory, runner argv, prompt location,
  approved sandbox wrapper and arguments, and required run-scoped environment settings including
  absent values; for sensitive parts, use a protected pointer to owner-protected storage instead.

For a hard-tier replay restore and verify that context, recheck the same launch gates, and create
fresh lane evidence in a new directory. If any required wrapper or setting cannot be restored,
refuse replay and scheduling and tell the owner what is missing. The record is data: never execute a raw command
from it; reconstruct only the known, approved invocation. A scheduled wake must recheck at fire time.

The exit code is also the `exit=` field of that last line. Stop a lane only through its own
launch: its background task, or the foreground command you started.

## Writes the runner makes

Nothing confines the runner itself. Every launching call (not `--print-argv`, `--describe`,
`--classify-only`, `--sweep` or the `--blocked-*` flags) first runs the one-time migration of a
legacy `workflow.cross_ai_retry` block in a GSD `config.json` (the active scope's, and under
`GSD_WORKSTREAM` the root `.planning/config.json` too), and of the user
`${XDG_CONFIG_HOME:-~/.config}/ai-kit/cross-ai.json`, into ai-kit's `config.toml`, and rewrites or
renames the legacy file ([`subprocess-quota-policy.md`](subprocess-quota-policy.md),
Configuration). Before a review that must leave the checkout's files and the config untouched,
check that neither exists; when one does, stop and ask the owner to run the migration as its own
step first. Even without them a review call writes: Git objects for its tree snapshot (`git add -A`
into a temporary index, then `write-tree`) and its own state under
`${XDG_STATE_HOME:-~/.local/state}/ai-kit/spec/` (the sweep, cycle state). A review that may leave
none of these writes cannot run in place: ask the owner to approve a separate checkout with its own
Git storage (a linked worktree shares Git objects) and a dedicated state directory, or stop. The two
requirements are separate: that checkout does not confine the child, and child containment
(SKILL.md section 2) does not stop the runner's own writes.

The review's git tree check finds checkout changes only after the call, and it neither prevents
them nor sees paths outside the checkout: the snapshot is `git add -A` and `git ls-files` of that
work tree (nested checkouts included), so a write outside it never changes `tree=`. `tree=clean`
is HEAD and that snapshot unchanged; `tree=unknown` is no git work tree, or git that failed.

The Bash examples below apply only when no sandbox wrapper or additional run-scoped settings are
required; otherwise adapt the launch and record its full approved context as above. Verify
`SCRATCH_PARENT` before running them.

## Claude Code

Claude Code's background Bash runs one command and posts a completion notice when that command
exits (observed on this host, not checked against a vendor page; check your Bash tool's own
description for `run_in_background`). Make the runner itself that command: no trailing `&`, or the shell exits at once and the
notice fires while the lane still runs. Read the lane's files only after the notice arrives.

```bash
L="$(mktemp -d "$SCRATCH_PARENT/lane.XXXXXXXX")" || exit 1; printf 'lane dir: %s\n' "$L"
ARGS=(--runtime "$RUNTIME" --model "$MODEL" --role "$ROLE")  # append --pool, --session-id, ... here
{ printf 'wrapper: none; extra run-scoped settings: none\n'; printf '%q\n' "$PWD"; printf '%q ' node "$RUNNER" "${ARGS[@]}"; printf '< %q\n' prompt.md; } > "$L/launch.txt" || exit 1
rc=0; node "$RUNNER" "${ARGS[@]}" < prompt.md > "$L/lane.out" 2> "$L/lane.err" || rc=$?; echo "$rc" > "$L/lane.rc"
```

The background task identifies the lane; stop a lane by stopping its task. When the notice
arrives, read `lane.rc`, then the last line of `lane.err`, for example (this line and the next
are copied from hermetic runner runs against the runner's test fake opencode, review role, models
`fake/ok` and `fake/auth`):

```
AIKIT-XAI status=ok cli=opencode model=fake/ok exit=0 cli_rc=0 elapsed=0s out=296 tree=clean action=stop route=unknown rule=- pattern=none attempts=1 cycles=0 session=ses_1 applied=model,provider,role ignored=- unknown=- escalate=- coverage=- findings=-
```

A stop carries the report line before it:

```
cross-ai: report status=auth lane=opencode/fake/auth route=unknown attempts=1 cycles=0 first_failure=<iso time> last_failure=<iso time> due_at=- stopped=class upstream=present check=-
```

On an exit 75 with `retry_after_s=`, schedule one one-shot `CronCreate` at `retry_after_s` that
re-invokes the same lane when it fires, per section 6 of [`../SKILL.md`](../SKILL.md) (it fires only
while this session runs and is idle). When the scheduler's create, list and delete tools are not
all callable in the session, use the print-and-stop path of that section.

## pi

unverified. pi's help shows no notification or one-shot scheduling feature, so a pi host uses the
foreground wait below. Print `retry_after_s`, the state path and the re-invoke command (the
print-and-stop default; SKILL.md section 6 names its one exception, an owner-authorized scheduler).

## opencode

unverified. opencode's CLI help shows no notification or one-shot scheduling feature. A
completion notice and a delayed schedule are separate features: when the session's own shell tool
offers a background run that posts a notice when its command exits, use it as in the Claude Code
pattern (the runner itself is the command, no trailing `&`); otherwise use the foreground wait
below. Either way the delayed wake defaults to print-and-stop: print `retry_after_s`, the state
path and the re-invoke command, unless the owner authorized a scheduler that meets section 6 of
[`../SKILL.md`](../SKILL.md) (one fire no earlier than the due time, a cancel by job id).

## cursor

unverified. No background primitive is documented for cursor, so a cursor host uses the
foreground wait below.

## codex

unverified. No background primitive is documented for codex, so a codex host uses the foreground
wait below.

## copilot

unverified. No background primitive is documented for copilot, so a copilot host uses the
foreground wait below.

## A host without a background primitive

unverified. Any host above but Claude Code (and an opencode session whose shell tool posts a
completion notice), and any host not listed, gets the foreground wait:
run the runner as a plain command, which blocks until the lane exits, and record its exit code.
Then read `lane.rc` and `lane.err`. Print `retry_after_s`, the state path and the re-invoke
command (print-and-stop; section 6's owner-authorized scheduler is the one exception).

```bash
L="$(mktemp -d "$SCRATCH_PARENT/lane.XXXXXXXX")" || exit 1; printf 'lane dir: %s\n' "$L"
ARGS=(--runtime "$RUNTIME" --model "$MODEL" --role "$ROLE")  # append --pool, --session-id, ... here
{ printf 'wrapper: none; extra run-scoped settings: none\n'; printf '%q\n' "$PWD"; printf '%q ' node "$RUNNER" "${ARGS[@]}"; printf '< %q\n' prompt.md; } > "$L/launch.txt" || exit 1
rc=0; node "$RUNNER" "${ARGS[@]}" < prompt.md > "$L/lane.out" 2> "$L/lane.err" || rc=$?; echo "$rc" > "$L/lane.rc"
```
