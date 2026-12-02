# Strategy matrix

How the script picks one to three strategies, row by row, and how it drops a request.

Load when: before overriding or explaining a strategy (SKILL.md §2), or when detect's
`strategies` or `dropped` look surprising.

## How the selector works

- Inputs: the scope kind (`opengsd`, `gsd-unproven`, `superpowers`, `both`, `none`), the user's
  request (`goal`, `loop`, `autonomous` or none), the primitive table, and two derived flags.
- Derived, never asked: `must_outlive` is true when the work has more than one phase or plan.
  `provable` is true when an e2e command exists and there are no mockups. Detect derives them with
  no mockups; render derives them again with the answers' mockups, selects with that result and
  prints it as `derived`.
- A row fires when its scope, request, needs, outlive and provable columns all match; a column set
  to `None` matches anything. A `needs` column means a primitive of that kind is not `absent`.
- One strategy per id: the lower rank wins, and on equal rank the earlier row wins. The result is
  ordered by rank, then by row order, capped at three. Exactly one is recommended.
- If no row fires, the fallback row M09 fires.
- A requested goal or loop whose primitive is missing goes to `dropped`. It is never emitted.
- A scope with an open question (`scope.ask`) has no strategies until the question is answered.

## Rows

- M01: OpenGSD scope, no request or an `autonomous` request. Strategy `autonomous`, rank 1, the
  `/gsd-autonomous` line with `--from`, `--to` or `--only`, and `--converge`.
- M02: OpenGSD scope, user asked for `goal`. Strategy `goal`, rank 1; needs a goal primitive.
- M03: OpenGSD scope, user asked for `loop`. Strategy `loop`, rank 1; needs a loop primitive.
- M02b: OpenGSD scope, user asked for `goal` or `loop`. Strategy `autonomous`, rank 2, listed
  behind the request.
- M04: a non-OpenGSD scope (superpowers, gsd-unproven or none), needs a goal primitive, provable.
  Strategy `goal`, rank 1.
- M05: as M04, not provable (mockups, or no e2e). Strategy `goal`, rank 2; the condition needs a
  human check.
- M06: a non-OpenGSD scope, needs a loop primitive, must outlive the session, not provable.
  Strategy `loop`, rank 1.
- M07: as M06, provable. Strategy `loop`, rank 2.
- M08: scope `gsd-unproven` only. Strategy `autonomous`, rank 3, labelled `unverified`: whether
  the workflow exists on that install is unverified.
- M09: fallback, used when no other row fires (and added after the fact when every strategy is
  `unverified`, see below). Strategy `plain`, rank 9. The plain prompt
  is resumed by hand; an OS-timer row is named as an optional wake that re-enters the session only
  once it is armed, flagged with the row's availability. Without one the reason, the wrapper and
  the block all say the session is resumed by hand.
- M11g: a non-OpenGSD scope, user asked for `goal`. Strategy `goal`, rank 0.
- M11l: a non-OpenGSD scope, user asked for `loop`. Strategy `loop`, rank 0.

## Why an OpenGSD scope gets only `autonomous`

M01 fires for every OpenGSD scope with no request, and its strategy is `autonomous`. The goal and
loop rows fire only when the user asked for them. So an OpenGSD run with no request has one
strategy when the target is the current host. Its first line carries only the flags, because the
workflow greps all of its arguments.

The OpenGSD identity proves the project, not the target host's slash command. When the target is
not the current host, or the current host is unknown, every `autonomous` strategy is labelled
`unverified` (its reason says why); the wrapper says so when autonomous is the recommended block,
otherwise only its heading label does. Whenever every strategy is then `unverified` (this case, or
M08 alone on a host with no goal primitive), a plain strategy is added as the alternative: row M09
for the same primitive table, so it names the same OS-timer row as the shared QUOTA A wake line
(flagged with that row's label, as a wake that works only once armed) or, with none, says to
resume by hand. Either way the plain block itself is a manual resume, so the user always has a
path that needs no unverified command. With the target equal to the known current host, an OpenGSD file holds
the autonomous block alone; SKILL.md §4 has the agent check that the session lists the command.

What `/gsd-autonomous` skips on its own (installed gsd-core 1.22.0 `workflows/autonomous.md`,
read 2026-12-02; re-read the target's copy when its version differs): it drops from its queue
every phase already complete with verification passed and every phase listed in STATE.md's
`## Deferred Verification` table, and `--only`, or a `--to` run that leaves milestone phases
incomplete, skips the milestone lifecycle (audit, complete, cleanup). The OBJECTIVE's "each
verified" therefore covers the phases the workflow runs. A request to re-verify a complete or
deferred phase, or to run the milestone cleanup after one phase, is not met by this block: say so
before the hand-off, and offer `strategy` `goal` or `loop`, or the deferred phase's recorded
command (`/gsd-verify-work <N>`, `/gsd-plan-phase <N> --gaps`).

## Superpowers scope

- A user request for `autonomous` on a superpowers scope has no row. It is dropped with the reason
  `/gsd-autonomous needs a GSD phases work set on this scope`.
- `goal` on a superpowers scope uses M04, M05 or M11g, depending on provability and the request.
- `loop` uses M06, M07 or M11l, depending on whether the work outlives the session and on
  provability.

## Inline and pointer form of a `/goal` block

Only the `goal` strategy has two forms; loop, autonomous and plain blocks never change.

- Inline: the whole condition is on the `/goal` line. The renderer refuses an inline condition
  over `GOAL_BUDGET` (1,800 characters) and over `GOAL_CAP` (4,000 code points).
- Pointer: the `/goal` line is `/goal read document` + the file's own repository-relative path
  (the final unique path from `choose_path`) + `at section` + `Full goal` + `and finish only when
  that section's DONE WHEN conditions hold`. The condition moves, unchanged, to a `## Full goal`
  section at the bottom of the file, wrapped at about 100 columns with no per-line cap. The
  1,800 and 4,000 refusals do not apply to it. The `## Rails` line caps still do.
- `goal_style` in the answers picks the form: `auto` (default) uses the pointer when the inline
  condition is longer than `GOAL_POINTER_THRESHOLD` (1,000 characters: below the 1,800 budget, and above the fixed text of about 300
  characters plus the scope clause cut at 600, so only a long objective crosses it); `inline` and
  `pointer` force one.
- Render prints `goal_form` (`inline`, `pointer` or `null` when no `/goal` block exists) and, in the
  pointer form, `full_chars` in the `conditions` entry and a warning that the host's behaviour is
  unverified.

## The loop block

A `loop` strategy takes the host's `/loop` row first, then a schedule or wake tool, then an OS
timer, each when not `absent` (ranking them all by survival would always pick the OS timer).
Only the `/loop` row is typed as `/loop 30m ...`; its label is that row's own availability.
Stopping the work or pressing Esc does not cancel a fixed-interval
loop: Claude cancels it on request, and the host expires a recurring task on its own 30 days after
it was created (https://code.claude.com/docs/en/scheduled-tasks, sections "Stop a loop" and
"Recurring task expiry", checked 2026-11-30). So the line tells the run to cancel the loop once DONE
WHEN holds or a STOP IF ends the run, then stop and report; a run longer than 30 days would also
lose its loop to that expiry. The session-wake matrix note "recurring jobs expire after 7 days
(claude 2.1.299)" is the older limit: the same page says the limit was 7 days before v2.1.330. A schedule or wake tool (`CronCreate one-shot`, `CronCreate recurring`,
`ScheduleWakeup`) renders a plain paragraph that names the tool as the QUOTA A wake, never an
interval loop. An OS timer or no primitive renders the plain paragraph.

## What render refuses

Render exits 2, writes nothing, and names the cap, section or field. Besides the length caps in
SKILL.md §3:

- A flag-like token (`--x`) after the first line of a `/gsd-autonomous` block, named by its
  section: reword the owner text (objective, phase-end step, lens) without `--`. A workflow
  `cross_ai_command` with flags trips it in QUOTA; no answers field fixes that: report it and
  offer a `goal` or `loop` strategy, whose blocks do not carry the rails inline.
- The skip-hook flag anywhere, a sentence that skips a test tier, or jev in DONE WHEN or STOP IF,
  or named without "advisory": these come only from owner text; reword it.
- A secret or a home path in the text: remove it from the answers.
- An inline `/goal` condition over 1,800 characters or 4,000 code points: `goal_style` `auto`.

## A long objective

The OBJECTIVE rule line holds at most one 200-character line. When the user's `objective` is
longer, the line is cut with `...` and ends with `(full text: <path> section Full objective)`,
where `<path>` is the file's final unique path. The file then ends with a `## Full objective`
section (before `## Full goal`) that holds the whole objective, wrapped at about 100 columns
with no line cap. Render prints `full_objective` as `true` in that case. A cut scope clause
(many plan titles) does not add the section: the titles are in the plan files.

## Unverified

- Original GSD (`gsd-unproven`): `/gsd-autonomous` may not exist on that install. M08 offers it
  last, labelled `unverified`.
- Whether the host follows `/goal read document ... at section ...` (the pointer form). No live
  run has shown it. Render prints a warning for it each time and the paste text stays valid
  without it: the pointer names the file and the section.
- Whether a multi-line `/gsd-autonomous` paste is parsed by its flags as intended. That the paste
  arrives whole is observed (see evidence.md); the flag parse is simulated from the workflow's own grep.
- The `native_execution` answer: its wording effect is coded for OpenGSD cross-AI and not checked
  in a live run.
