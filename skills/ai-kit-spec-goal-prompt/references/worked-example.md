# Worked example: one OpenGSD run

One complete pass, from the four answers to the hand-off, as a shape to copy.

Load when: you want to see a whole run, or to check the golden excerpt before you quote it.

## The four answers

1. Work set: phases 16, 16.1 and 17.
2. Target host: `claude`, the current host.
3. Native execution: no.
4. Mockups: none.

The answers file holds `"work_set": {"kind": "phases", "numbers": ["16", "16.1", "17"]}`, the
`target_host`, `"native_execution": false`, `"mockups": []`, and `"strategy": null`, because the user
asked for no particular strategy.

## Detect, read back

The run below is the golden fixture of `tests/test_ai_kit_spec_goal_prompt_golden.py` (an OpenGSD
project with phases 16, 16.1 and 17, a Makefile with an `e2e-test` target, a fake GSD seam); every
fact in this section and the next comes from that test and its golden file:

- Scope: `opengsd`, with identity `opengsd`.
- E2E: `make e2e-test` (detected); gate `make test-unit`.
- Primitives on `claude`: each row with its `availability` and `usage_source` labels; tool rows
  (`ScheduleWakeup` and the others) are `available` only when their names are in `--tools`, else
  `not seen`.
- Derived: `must_outlive` is true (three phases); `provable` is true (an e2e command exists and
  there are no mockups).

A separate, recorded read-only detect on this repository with the work set `phases:27` found the
`make e2e-test` and `make e2e-docker` commands (detected) and a PTY driver (inferred); with one
phase its `must_outlive` is false.

## The strategy chosen

An OpenGSD scope with no request fires row M01. The result has one strategy, `autonomous`,
recommended, with the reason "OpenGSD scope: /gsd-autonomous with --from/--to/--only and
--converge". It has no `/goal` condition, so render reports no condition lengths.

## The paste block (excerpt)

The first 19 lines of the block, copied from `tests/fixtures/goal_prompt/golden/opengsd-recommended.md`
(golden lines 10 to 28). The rest of the block, from ORDER to REPORT, is in that file:

```
/gsd-autonomous --from 16 --to 17 --converge

OBJECTIVE
- Finish phases 16, 16.1, 17, each verified. Then leave the repository clean.
- Ship phases 16 to 17 with the curated config checks green.

ROLE
- You are the orchestrator: the session that received this prompt. Dispatch plan work to subagents, reusing one or starting a fresh one, as you judge best.
- Verify every result yourself; never accept a reported pass.

RULES FOR EVERY PLAN
- Every PLAN.md frontmatter carries cross_ai: true, so GSD delegates it to cross-AI.
- First step, before any execution: confirm .planning/config.json enables workflow.cross_ai_execution and sets workflow.cross_ai_command.
- Then confirm the runner script exists, that its argv listing names at least one installed CLI, and that every default reviewer CLI is installed.
- These checks prove installation only, never quota or auth. If any check fails, stop and report what to fix.
- Reviewers come from .planning/config.json. Probe each one once before the first review. Record any failure; never substitute a model.
- Read AGENTS.md first, then each phase SPEC and CONTEXT. Their decisions are locked; never re-discuss them.
- Read a skill only when the task needs it. Candidate skills: ai-kit-gsd-spec-discuss, ai-kit-session-wake.
- With ai-kit-commit-fold, reopen an earlier phase via fold.py start --phase <N>, then fold.py guard --phase <N>, before planning or executing it; never move a branch or edit the stack record by hand.
```

"Each verified" covers the phases `/gsd-autonomous` runs: it skips complete and deferred phases
on its own, and a `--to` run that leaves milestone phases incomplete skips the milestone cleanup
([strategy-matrix.md](strategy-matrix.md), What `/gsd-autonomous` skips on its own).

## Render relay

- Path: the file is `<date>-<slug>.md` in the output directory; for the fixture,
  `.planning/goals/<date>-phases-16-16-1-17.md` (the pointer golden names that path). The recorded
  `phases:27` run above wrote `<date>-phases-27.md` into a scratch directory.
- Strategies: one entry, `autonomous`, recommended, with the reason above and an empty label.
- Derived: `must_outlive` true and `provable` true (no mockups were given; with a mockup render
  prints `provable` false and selects again).
- Goal form: `null`, because the file has no `/goal` block. Conditions: none. On a goal run each
  `conditions` entry gives `chars`, the characters on the `/goal` line, and for the pointer form
  `full_chars`, the length of the whole condition in `## Full goal`.
- Full objective: `false`; the objective fit one rule line.
- Dropped: none, because the answers asked for no strategy.
- Warnings: only readiness problems, such as a missing runner or reviewer. They are printed, never
  written into the file.

## Hand off

Give the path, then say why: "This repository is an OpenGSD project, so the run uses
`/gsd-autonomous` with convergence." Tell the user to paste the block between the markers into a
new session at the repository root. Offer to commit the file. Then stop.

## A superpowers run, in prose

The user names two plan files under `docs/superpowers/plans`, with the work set `plans:<a>,<b>`.
Detect finds no `.planning/` project, so the scope is `superpowers`. The plans are restricted to the
two named files and ordered by their dependencies.

- If the user asks for `autonomous`, the request is dropped with the reason that `/gsd-autonomous`
  needs a GSD phases work set. Nothing is emitted for it.
- If the host has a `goal` primitive that is not `absent`, and the work is provable, row M04 fires
  and the file gets a `/goal` block. Render prints the condition's length in characters and
  `goal_form`. An inline condition over 1,800 characters or 4,000 code points is refused; a
  condition over 1,000 characters becomes the pointer form instead (see the strategy matrix).
- If the work must outlive the session and a loop primitive is not `absent`, M06 fires when the
  work is not provable. When it is provable and both primitives are not `absent`, M04 and M07 both
  fire: the file holds a `/goal` block (rank 1, recommended) and a loop block (rank 2, the `/loop`
  row when the host has one), each labelled as the primitive table says (an `unverified` or
  `not seen` row still fires, with that label). Name the recommended strategy from render's `strategies`, call the other
  an alternative, and tell the user to paste only the chosen fenced block and keep the file at its
  printed path.

## A long goal, in the pointer form

The user asked for `strategy: "goal"` with a long `objective` (about 1,000 characters or more).
With `goal_style` left at `auto`, render prints `"goal_form": "pointer"`. The first block line is a
short pointer to the file's own section, copied from the committed pointer golden:

```
/goal read document `.planning/goals/2026-01-02-phases-16-16-1-17.md` at section `Full goal` and finish only when that section's DONE WHEN conditions hold
```

The file ends with a `## Full goal` section that holds the whole condition, wrapped at about 100
columns. Tell the user the file must stay at that path, and that whether the host follows the
pointer is unverified.
