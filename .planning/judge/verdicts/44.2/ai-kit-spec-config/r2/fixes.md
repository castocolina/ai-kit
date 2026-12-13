# Loop 44.2 round 2 fixes: ai-kit-spec-config

Round 2 was below A (referee-one B 89.6 with 2 high; native A 95.2 with 0 high), so every finding is
fixed before round 3 (D-11). SKILL.md body 4386 -> 4321 words.

referee-one:
- D1-1 (low, SKILL.md:12): the "Asking" line keeps only the rule (structured tool or plain text with
  multi-select, wait, headless stop); the generic tool definitions are gone.
- D4-1 (low, SKILL.md:3): the description names roster location, layers and lane trust questions.
- D5-1 (low, SKILL.md:8): each config question routes to its config-file.md section.
- D6-1 (medium, skill-role-sorting.md:28): each `confirmed ... in <path>` line is checked against the
  announced target; a different path stops before the next call.
- D7-1 (medium, evals.json:149): the router-alias eval carries a catalog fixture (model-catalog.txt; a
  scratch propose-lanes run prints its aliases row) and asserts the row; the old-roster probe eval states
  opencode lists the lane's model.
- D8-1 (high, check-only.md:74): the probe is named a review-mode call for every lane, execute lanes
  included; a pass is never reported as proof of execute access (quota.py `_probe_call` builds
  `review_spec` for every role).
- D8-2 (high, wizard-flow.md:9): step 1 takes a review CLI outside the runtime table as a custom entry
  (`detect-runtimes --runtime <binary>`, exact model id and template, review set, steps 5 and 6, trust,
  never execute).
- D8-3 (medium, SKILL.md:206): a reorder sent back from Step 3 re-asks step 10 for execute lanes whose
  lanes above changed.
- D8-4 (medium, trust-flow.md:43): trust is confirmed only on exit 0 with the final `trusted <path>
  sha256=` line; otherwise unconfirmed, re-read with `--show`, no retry without a new yes.

native:
- D2-1 (low): each lookup heading names the wizard step that enters it.
- D5-1 (medium): the session-default purpose reason moved to session-default.md, the write-risk scope to
  test-call.md, the strategy and per-lane tiers detail to config-file.md "Lane settings".
- D7-1 (medium): new evals precise-codex-bare-model-and-effort and precise-cursor-fast-in-the-id.
- D8-1 (medium): one write-risk answer per lane covers its effort test and its pair test (wizard-flow.md
  steps 5 and 6, test-call.md "Run the test call(s) now").
- D8-2 (low): the headless question list follows the flow order and adds the alternative-lane and
  interactive-pane questions.
- D8-3 (low): the build-command preview takes `--role execute` for an execute lane.
