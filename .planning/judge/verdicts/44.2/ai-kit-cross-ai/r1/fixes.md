# Loop 44.2 round 1 fixes: ai-kit-cross-ai

Round 1 (judged at d6adc55): referee-one B 88.0 (3 high), native Opus high A 90.4 (0 high). Both judges
did not grade A, so every finding is fixed (or refuted) before round 2 (D-03, D-11). SKILL.md body words
6228 -> 6227.

referee-one:
- D4-1 (low): the description names the need and the stops, drops the procedure (979 -> 780 characters).
- D5-1 (medium): partly fixed, partly refuted. The schedule paragraph keeps only its pinned clauses (the
  list-end example, the `check=` values, the under-60 s detail and the bounds column moved to
  subprocess-quota-policy.md); moving the paragraph and the key table out is refuted by
  `tmp/judge-44.2/crossai/refute_pinned.py` plant 2 (two `PolicyText` tests fail).
- D6-1 (medium): every host other than a confirmed Claude Code `CronCreate` defaults to print-and-stop,
  even one whose tools offer a scheduler, unless the owner authorizes it and it shows one fire no earlier
  than the due time and a cancel by job id; the undated "none is known" claim is gone.
- D7-1 (medium): the id_carries eval expects the owner to remove or replace the `#high` suffix; changing
  `--effort` alone keeps `id_carries`.
- D7-2 (medium): the hard-tier evals carry a launch record fixture (`evals/files/hard-tier/launch.txt`)
  and assert the handoff and the job replay it unchanged.
- D8-1 (high): `--plan-id` requires at least as many `<type>(<id>):` commit subjects as planned tasks,
  never one distinct commit per task (SKILL.md and execute-checks.md).
- D8-2 (high): a stopped session does not fire the one-shot job and `--resume`/`--continue` restores it
  while its time has not passed (scheduled-tasks page, Limitations, checked 2026-12-01): delete it and see
  it gone before the handoff; look for a restored job before arming another.
- D8-3 (high): Pitfalls split retry-config rewrites (mode kept, cross-ai.mjs:3392) from cycle and
  blocked-until state rewrites (always 0600, cross-ai.mjs:4026-4038).
- D8-4 (medium): section 2 records the launch (working directory, `$RUNNER`, exact arguments, prompt
  file) in `launch.txt` beside the lane files; the re-invocation and the handoff replay it, and a missing
  part is reported instead of scheduled.
- D8-5 (medium): an `ok` with `tree=unknown` is unchecked for either role.

native Opus high:
- D1-1 (low): the upstream reset-time sentence is cut to its pinned clauses plus one pointer; the full
  one-clause form is refuted by plant 4 (`test_upstream_sentence_bounds_the_stated_time` fails).
- D2-1 (low): the checklist uses `- [ ]` gates with their stop; the partial fix round is four numbered
  steps. The heading rename is refuted by plant 1 (`test_headings_in_order` errors).
- D3-1 (low): section 8 gives the reason (the owner's lane choice, another account's quota, an unapproved
  provider, a hidden failure).
- D4-1 (low): as referee-one D4-1.
- D5-1 (medium): as referee-one D5-1.
- D7-1 (low): two trigger positives are casual and runner-free (round-2 sanity check, rerun on claude).
- D8-1 (medium): verified containment is a `--print-argv` capabilities `write` of `none` with label state
  `verified`, or an owner-named approved sandbox; `unknown` is not.
- D8-2 (low): the owner's idle-timeout value is passed unchanged; under 900 s on a review lane the owner
  is told it may end healthy lanes.

Tests before commit: `bash tmp/judge-44.2/crossai/doc_tests.sh` (16 modules, 1332 tests, OK).
