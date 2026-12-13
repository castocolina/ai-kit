# Loop 44.2 round 1 fixes: ai-kit-spec-config

Round 1 was below A (referee-one B 88.8 with 2 high; native A 90.4 with 0 high), so every finding is
fixed or refuted before round 2 (D-11). SKILL.md body 4858 -> 4386 words.

referee-one:
- D1-1 (low, SKILL.md:80): refuted by a recorded run, `python3 tmp/judge-44.2/config/refute_r1_d1_1.py`:
  without Step 1's unconditional `detect-tools` call, `test_headless_stop_comes_right_after_detection`
  errors (`substring not found`); the headless stop follows the two detection commands (pinned at
  tests/test_spec_config_flow_text.py:275-281).
- D5-1 (medium, SKILL.md:140) with native D5-1: Step 2.1's cases and full gate wording moved to the new
  references/write-target.md (MANDATORY read at Step 2.1); the pinned keep-answer and gate phrases stay.
- D6-1 (medium, wizard-flow.md:78): escalation is asked only for execute lanes with a lane ranked above,
  offering only the kinds that exist; review flags only on the owner's explicit request, labelled as no
  current effect.
- D7-1 (medium, evals.json:87): new eval edge-existing-local-config-stop (target bytes unchanged, no
  render-toml, no trusting call).
- D8-1 (medium, SKILL.md:53): Step 0 takes the first candidate holding `ai-kit-spec.py`; an owner-given
  folder re-runs the block so all three paths come from it.
- D8-2 (high, check-only.md:130): the migrate-only report promises a migration only for the pending form;
  superseded, unreadable and inactive cases say why they will not simply migrate.
- D8-3 (medium, SKILL.md:135): every target case, Step 1.5's included, ends at the announcement and the
  confirm-skill-role calls (write-target.md "After the target").
- D8-4 (high, write-failures.md:5): a nonzero exit leaves the write unconfirmed, not necessarily untouched.
- D8-5 (medium, write-roster.md:11): the writer's snapshot can differ from the proposal's live listing; a
  changed effort is refused and re-asked through write-failures.md.
- D8-6 (medium, catalog.md:33): the pane notice shows the helper's argv `copilot --allow-all
  --no-auto-update` and quotes `copilot --help` (1.0.112, read 2026-12-01) for both flags.

native:
- D1-1 (medium): the pre-filter and identifier NEVER items keep only the project-specific rule.
- D2-1 (medium): Step 2 opens with the wizard-flow progress list naming the 2.x lookup each step enters
  (replaces the lookup table).
- D3-1 (low): Gotcha added for render-toml keeping an unknown key with exit 0.
- D5-1 (medium): with referee-one D5-1; Step 4's config-status detail moved to write-confirmation.md; the
  Step 2.3 restatement of the infer-vendor NEVER item removed.
- D7-1 (medium): new evals edge-custom-command-trust-asked and edge-render-warning-not-plain-success (its
  fixture is real render-toml stderr from a scratch run).
- D8-1 (medium): a confirmed read-only runtime's test can be skipped after one confirmation with "run the
  test" first; the NEVER exception follows.
- D8-2 (medium): as referee-one D8-6.
- D8-3 (medium): session-default.md cites `claude --help` on 2.1.333, read 2026-12-01 (no model-listing
  command).
- D8-4 (low): the JSON shape shows non-default tiers.
