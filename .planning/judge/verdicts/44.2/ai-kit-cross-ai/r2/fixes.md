# Loop 44.2 round 2 fixes: ai-kit-cross-ai

Round 2 (judged at 3483a9a): referee-one B 89.6 (2 high), native Opus high A 92.8 (0 high). Both judges
did not grade A, so every finding is fixed (or refuted) before round 3 (D-03, D-11). SKILL.md body words
6227 -> 6218.

referee-one:
- D2-1 (medium): the checklist applies to a launch or replay; a `--print-argv` preview takes the call's
  own inputs and launches nothing; `--describe`, `--blocked-*` and `--sweep` take only their own inputs.
- D4-1 (low): the description says what the skill does first and names the runner controls (skill or
  MCP config, herdr tabs off, retry tuning).
- D5-1 (medium): partly fixed, partly refuted. The hard-tier paragraph now carries only the pinned
  clauses and the table only the pinned key and default columns (bounds, meanings and an upgraded
  copy's list are in subprocess-quota-policy.md); the idle-watchdog paragraph points to
  hosting-and-locks.md. The full move is refuted by `refute_pinned.py` plant 2.
- D6-1 (medium): a `CronCreate` job is armed only where `CronList` and `CronDelete` are callable too.
- D7-1 (medium): the scheduler eval stubs the scheduler (report the job instead of creating it) and the
  launch record names a concrete fixture checkout and runner path.
- D7-2 (medium): the partial eval supplies the original prompt (evals/files/partial/prompt.md) and a
  hermetic pi `--print-argv` preview with `session` `applied`; it asserts the preview gate, nothing on
  ignored, and one fix round.
- D8-1 (high): a no-write review needs an owner-named, approved sandbox covering the runner, its
  preflight, the child and any MCP server or extension; the capabilities line describes the CLI flags
  only (even `write` `none` `verified`), so without that sandbox nothing launches.
- D8-2 (high): the launch builds one `ARGS` array, launches with it and writes `launch.txt` from it with
  `printf '%q'` (working directory, runner, arguments, prompt file), in SKILL.md and both
  launch-and-wait.md blocks.
- D8-3 (medium): the owner notice is defined once after the exit table (report and AIKIT-XAI lines,
  upstream lines only when present, what the owner must act on); section 6 points to it.
- D8-4 (medium): the 300 s comparison cites gsd-core v1.22.0 elaboration.md on GitHub (fetched
  2026-12-01: `config-get workflow.cross_ai_timeout --raw ... || echo "300"`) and says to read the
  installed workflow when the version matters.

native Opus high:
- D2-1 (low): the checklist names the Git-work-tree gate for an execute lane that must be verified.
- D3-1 (low): the stop-by-own-launch rule gives its reason (other lanes' runners; the run lock and run
  directory left to the stale and sweep rules).
- D4-1 (low): as referee-one D4-1.
- D5-1 (medium): as referee-one D5-1.
- D7-1 (medium): new evals edge-gsd-retry-after-bare-75 (hermetic execute quota stop, abort, never
  skip) and edge-unverified-outcome (lane.rc 1 against exit=0).
- D7-2 (low): two negatives are near misses (429 backoff in app code, a background test run).
- D8-1 (medium): as referee-one D8-2.

Tests before commit: `bash tmp/judge-44.2/crossai/doc_tests.sh` (16 modules, 1332 tests, OK).
