# Design notes: why the SKILL.md rules are shaped this way

Background for `SKILL.md`. Nothing here is a step to run; read it when a rule looks arbitrary and
you are tempted to bend it.

## Why `superpowers:executing-plans` is out of scope

Its own SKILL.md (superpowers 7.0.2, read from the installed plugin on 2026-12-01) says "Execute the plan yourself, task by task, in this session: no
implementer subagent per task", so there is no implementer dispatch point to inject a resolution into.

## Why the Step 0 resolution has git-toplevel and cwd candidates

A dev or worktree checkout has no plugin root and is not under `~/.claude/skills`. Searching the
real git toplevel and then the cwd keeps every candidate an executable check, so the agent never
has to substitute a path by hand.

## Why mode is checked before `key`/`runtime`

The `quota_exhausted` shape (`mode`, `task_type`, `tried`, `reasons`, `all_auth_failures`,
`any_quota_recoverable`, `ladder_keys`) and the `no_candidate` shape (`mode`, `task_type`, `detail`,
`ladder_keys`) carry no `key`/`runtime`. Reading `["key"]` first raised `KeyError` on exactly the
cases Step 2 exists to handle.

`native` and `external_cli` are the two dispatch modes of one routing decision, never stored
fields. `native` means this host runs the pair itself (per the RUNTIMES table's native selectors in
`ai_kit_spec/detection.py`, only Claude Code selects a model per call; every other host runs only its session
default natively; check that table live). `external_cli` means a subprocess
through the supervised runner, including a route of `unverified`: the model list was unavailable,
so neither side checks the model before the CLI runs. A custom entry (a `command` and no
`runtime`) is the one exception to that runner path, and only in review: exec mode never runs
it (`purpose = "execute"` makes `resolve-injection` exit 2; otherwise the execute screen drops it with a `custom entries run only as reviewers` warning,
before any route, so it never shows as `no_formula`). In review the fixed-argv custom launcher runs it on the same
supervision core.

## Why `$INJECTION_KEY`, never `$INJECTION_RUNTIME`, goes into exclusions

`$INJECTION_KEY` is the ladder key (`codex/terra`). `$INJECTION_RUNTIME` is the runtime id
(`codex`), which matches no ladder key, so excluding it excludes nothing and the ladder retries the
same exhausted candidate forever.

## Why the permanent-failure stop is this adapter's own call

`subagent-driven-development`'s "Rulings, not stalls" section lists four stop-and-ask conditions:
an irreversible or destructive operation, a security-sensitive action, a side effect outside the
worktree, or a plan so broken every path forward is a guess. None of the typed failure reasons is
literally one of those. The adapter stops anyway because no configured candidate is usable for this task
in a way a later re-run can fix (a `"capacity"` failure may still clear by itself): no ruling it could make (another candidate) changes that, and the fix
(credentials, a config template, an investigation) is outside the session. That is the same shape
as the fourth condition, so the stop is consistent with that skill's intent without claiming
membership in its list. The same reasoning covers `no_candidate`.

## Report file: why `write` once, then `append`

A fix-loop round's `dispatch-task` call once overwrote the implementer's report and every earlier
round's evidence. Two separate controls close this:

- `--report-mode` governs only `dispatch-task`'s stdout fallback, used when the CLI did not write
  the report itself. `dispatch-task` compares the file before and after the call and never
  overwrites a file the CLI wrote; a fallback write carries a leading marker line.
- The prompt text governs what a compliant CLI does to the file. A round-2 prompt that only says
  "write your report to `$REPORT_FILE`" makes the CLI overwrite round 1, so every prompt after the
  first must say APPEND.

The initial mode comes from `[ -s "$REPORT_FILE" ]` because a resumed task may already have a
partial report on disk.

## Why the status comes from `stdout`, never the report file

The implementer contract is: detailed evidence in the report file, a short status reply returned
separately. That reply is `$DISPATCH_RESULT_JSON["stdout"]`. The report is free-form prose, and
`dispatch-task` never inspects it when the CLI wrote it, so scanning it for a status word misfires
whenever the prose mentions one in passing. The same holds inside the reply: taking the last
status word anywhere in it once read `BLOCKED: checks failed; task is not DONE` as `DONE`. So
`implementer-status` (unit-tested Python, no `rg` or other optional tool) counts only a line that
is itself a declaration, and reads a missing or conflicting declaration as `BLOCKED`.

## Why exec confinement differs by runtime

Codex runs under `--codex-sandbox workspace-write`, Codex's workspace-write sandbox mode rather than
a fixed path list: the workspace and temporary directories like `/tmp` are writable, and the
owner's codex configuration can add writable roots or exclude the temp locations (the sandbox is
therefore not an unconditional boundary). Git metadata inside a writable root is read-only, so a
task that must commit checks the lane's effective policy first and stops for the owner when it
cannot write it (sources and dates: `dispatch-external-cli.md`, Exec confinement). Every other exec target runs with full permissions and gets only the
soft-confinement sentence, which is guidance, not a boundary. A `claude` lane takes the route the shim returns:
a supported alias on a Claude Code host can be native; any other `claude` pair runs as a subprocess or is
skipped with the route the shim names (`no_formula` only when the runner's recorded `--describe` facts give
it no exec formula; check the runner's live `--describe` output when in doubt). pi exec uses the runner's pi formula, verified by its hermetic self-test only until
live verification, which is still open.

## Why `--timeout 1800` is a fixed constant

It is the budget for the whole runner call: every same-session and new-session retry rung runs
inside it, so it matches curated-config's runner floor of 1800 s (it was 900 s when one call was
one attempt).

`ai-kit-spec-config` can write a per-entry `timeout_tiers`, but `assemble_candidates` does not
carry it onto a candidate dict and `dispatch-task` reads no tiers (it takes one fixed `--timeout`);
`ai_kit_spec.config_io.resolve_timeout_tiers` exists for review dispatch only. Honoring it would mean threading a per-candidate timeout through
`resolve-injection`'s JSON, `dispatch-task`'s arguments and the Step 3 call. That per-entry
override exists for review dispatch; this adapter's execute budget is a separate axis. Add the
plumbing explicitly if a known-slow execute candidate needs more time; do not assume it works.

## Why a mid-dispatch `"quota"` failure is recorded with its reason

Folding the key straight into `$EXCLUDED_KEYS_JSON` with no reason makes a temporary exclusion
look permanent once resumable state is persisted, so the candidate never comes back after quota
recovers. Recording it in `$WAVE_TRIED_JSON`/`$WAVE_REASONS_JSON` lets `resume-exclusions` drop it
on resume. Within the same wave the exclusion is immediate. The candidate is not retried a moment
later: a failed dispatch never gets a same-round re-dispatch (except the owner-flagged `usage_limited` switch:
`dispatch-external-cli.md`, Flagged switch), because the runner already ran its
ladder inside that one call, and a second resolution could pick another CLI or model.

When the exclusions cover every candidate (a one-entry ladder tried once, or several failures in a
row), `resolve-injection` reports a controlled `quota_exhausted` result and recovers the known
reasons from `--excluded-reasons-json`. An older version raised `ValueError` here, mistaking
"every candidate excluded" for "nothing configured".

## Why `$FIX_ROUND` increments before the escalation check

Round 4's own dispatch is the first one where `$FIX_ROUND` reads `4`, and that is when capability
escalation must first apply. Incrementing after the check would delay escalation by one round.
Escalation is a pre-dispatch choice for that fix round. A dispatch that fails is not a new round
and is not re-dispatched: the runner already walked its ladder inside the call, so resolving again
would be a second walk the runner is not allowed to take.

## Why only the pinned injection is re-dispatched

The runner owns the soft ladder. A spent transient ladder and confirmed-router quota stop both
carry the caller-owned hard tier in `retry_after_s`; the caller waits that interval and re-dispatches
the persisted `injection_json` unchanged. The `hard_waits_s` values are configurable (see the
policy reference of [`../../ai-kit-cross-ai/SKILL.md`](../../ai-kit-cross-ai/SKILL.md)). This is a one-shot re-invoke of the same task, lane and model (NEVER index: no re-resolve). A hard-tier stop ends the sequence for the owner.

## Why the pre-dispatch choice and the Rounds 4–5 escalation are allowed

The never-switch rule (ai-kit-cross-ai section 8) forbids a change after a failed or unusable run.
Two key choices come before any failure and stay inside the ladder the owner configured: the
candidate `resolve-injection` picks before a task's first dispatch, and the Rounds 4–5
stronger-model re-resolution before a fix round's dispatch. Nothing after a failure but that flagged switch is
authorized (NEVER index), and a failed run never moves the work to the native session; the runner
owns the soft retry ladder and the owner decides.
