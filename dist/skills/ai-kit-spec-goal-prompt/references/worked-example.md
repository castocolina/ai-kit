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

An OpenGSD scope with no request fires row M01. That row names `autonomous`, but the saved file
writes a `/gsd-autonomous` block only when `--tools` includes the exact name `/gsd-autonomous`
and that row is `available` on the current known target. The golden fixture does not pass that
name, so the file has no autonomous block. It writes the `/goal` pointer and a plain fallback.

## The paste block (excerpt)

In `tests/fixtures/goal_prompt/golden/opengsd-recommended.md`, golden line 7 recommends plain,
and golden line 10 is its pasteable paragraph between the markers. The complete instructions,
from OBJECTIVE through REPORT, are under `## Full goal`. The heading at golden line 15 marks the
pointer at golden line 18 as an unavailable example, not a pasteable block:

```
/goal read document `.planning/goals/2026-01-02-phases-16-16-1-17.md` at section `Full goal` and finish only when that section's DONE WHEN conditions hold
```

For this fixture plain is recommended, and the unavailable pointer is not pasteable. Paste the
plain block between the markers. "Each verified" in the rails covers the phases
`/gsd-autonomous` would run when that block is present: it skips complete and deferred phases on
its own, and a `--to` run that leaves milestone phases incomplete skips the milestone cleanup
([strategy-matrix.md](strategy-matrix.md), What `/gsd-autonomous` skips on its own).

## Render relay

- Path: the file is `<date>-<slug>.md` in the output directory; for the fixture,
  `.planning/goals/<date>-phases-16-16-1-17.md` (the pointer golden names that path). The recorded
  `phases:27` run above wrote `<date>-phases-27.md` into a scratch directory.
- Strategies: `plain` is the only recommended pasteable block. The preliminary `autonomous`
  candidate is not rendered because the fixture supplies no command evidence; `/goal` is unavailable.
- Derived: `must_outlive` true and `provable` true (no mockups were given; with a mockup render
  prints `provable` false and selects again).
- Goal form: `"pointer"`. The one `conditions` entry gives `chars`, the characters of the pointer
  text after `/goal `, and `full_chars`, the length of the rails under `## Full goal`.
- Full objective: `false`; the objective fit one rule line.
- Dropped: none, because the answers asked for no strategy.
- Warnings: relay the pointer-following warning and each absent or skipped learned-source
  diagnostic, plus any readiness problems such as a missing runner or reviewer. They are printed,
  never written into the file.

## Hand off

Give the path, then say: "Plain is recommended; `/goal` is unavailable and `/gsd-autonomous`
was not evidenced." Tell the user to paste only the marked plain block into a new session at the
repository root and keep the file at that path. Following the pointer is unverified; do not paste
this unavailable example. Offer to commit the file. Then stop.

A separate verified-command scenario in `tests/test_ai_kit_spec_goal_prompt_strategies.py`
provides an available `/gsd-autonomous` primitive for verified OpenGSD and renders the
`/gsd-autonomous --from 16 --to 17 --converge` line. It is not the golden fixture above.
If that command is verified but no goal primitive is available, autonomous can be the only
surviving pasteable block even without a requested strategy; the unavailable pointer is never
pasteable, and no plain fallback is inserted.

## A superpowers run, in prose

The user names two plan files under `docs/superpowers/plans`, with the work set `plans:<a>,<b>`.
Detect finds no `.planning/` project, so the scope is `superpowers`. The plans are restricted to the
two named files and ordered by their dependencies.

- If the user asks for `autonomous`, the request is dropped with the reason that `/gsd-autonomous`
  needs a GSD phases work set. Nothing is emitted for it.
- If the host has a `goal` primitive that is `available`, and the work is provable, row M04 fires
  and the file gets a pasteable `/goal` pointer. Render prints `"goal_form": "pointer"`, `chars`
  and `full_chars` (see the strategy matrix). A goal primitive that is not `available` leaves the
  pointer under `## Unavailable /goal example (do not paste)`.
- If the work must outlive the session and a loop primitive is not `absent`, M06 fires when the
  work is not provable. When it is provable and both primitives are not `absent`, M04 and M07 both
  produce candidates. Render filters them: a goal must be available, and a loop needs a primitive
  and a label other than `unverified`. Name the recommended strategy and any alternatives from
  render's `strategies`, and tell the user to paste only the chosen fenced block and keep the file
  at its printed path.

## A long objective, still a pointer

The user asked for `strategy: "goal"` with an `objective` longer than one rule line. Render still
prints `"goal_form": "pointer"`; the length does not change the `/goal` line, which stays the
pointer quoted above. The file also has `## Full objective` with the whole objective, then
`## Full goal` with the rails. Tell the user the file must stay at that path, and that whether
the host follows the pointer is unverified.

## An optional learned rail

The user also passes `--learned` with one sanitized artifact that is not a corrections file:

```json
{"schema_version": 1, "rails": [
  {"session": "previous", "source": "memory", "evidence": "review-17", "rule": "Check the end-to-end count before reporting success.", "privacy": "shareable"}
]}
```

The accepted rail in `## Full goal` keeps previous, memory, `review-17` and `shareable`. A rail
already stated by AGENTS.md or its generated block is omitted, and neither file is edited. No raw
session is read. A `correction` entry needs `--corrections PATH` together with the opt-in flag
that `goal_prompt.py render --help` prints beside `--corrections`. The optional `lesson-learned` host skill needs user-selected
current and previous ranges and sanitized diffs, or a sanitized lesson result; otherwise skip it
with a warning and do not traverse Git. Add a delegation-brief pointer only when
`docs/run-book/playbooks/delegation-brief.md` exists.
