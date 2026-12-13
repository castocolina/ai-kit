# Loop 44.2 round 1 fixes: ai-kit-spec-goal-prompt

Round 1 was below A (referee-one B 89.6 with 4 high; native Opus high A 93.6, no high), so every finding of
both judges is fixed or refuted before round 2 (owner rule: below A means fix and judge again).

## referee-one

- D8-1 (high, SKILL.md:97): §2 checks a stated dependency against `scope.plans[].depends_on` (the first
  `**Depends on:**` line, plan names in backticks), never against `scope.order`; a missing edge waits for the
  plan-file change and a rerun; a dependency outside the selection is settled under input 1.
- D8-2 (high, references/strategy-matrix.md:26): code. `goal_prompt._for_target` labels every `autonomous`
  strategy `unverified` when the target is not the known current host (reason `AUTONOMOUS_TARGET`) and adds
  `gp_matrix.manual_plain()` (M09, no wake primitive) as the alternative; `gp_render._wrapper` uses
  `WRAPPER_TARGET` for that label. Test `test_autonomous_for_a_non_current_target_is_unverified_with_a_manual_
  plain_block` (tests/test_ai_kit_spec_goal_prompt_cli.py). Text: strategy-matrix, host-primitives, SKILL.md
  Unverified and the spec-CLI row.
- D8-3 (high, scripts/gp_sections.py:651): code. `NONE_GATE` follows `CREATE_FIRST`: the reused or created
  suite exits 0 and prints a test count above zero. Test `test_no_e2e_holds_the_reused_or_created_suite_to_a_
  nonzero_count` (tests/test_ai_kit_spec_goal_prompt_variants.py); e2e-and-evidence.md, SKILL.md table and the
  no-e2e eval follow.
- D8-4 (high, references/worked-example.md:28): the detect readback and render relay take every fact from the
  golden fixture; the `phases:27` run is its own paragraph (one phase, `must_outlive` false).
- D8-5 (medium, references/evidence.md:29): cites
  https://github.com/open-gsd/gsd-core/blob/v1.22.0/gsd-core/workflows/autonomous.md (checked 2026-11-30;
  parse lines match the installed gsd-core 1.22.0), and separates the renderer's four flags from the parser's.
- D7-1 (medium, evals/evals.json:142): the codex eval names its plans and sets Claude as the current host; new
  control eval `precise-same-host-control` and test `test_same_host_control_has_a_label_other_than_unverified`.
- D6-1 (medium, scripts/gp_sections.py:522): kept by decision. The default merge line plus the project-rules
  deferral is the coordinator decision of loop 44.1 (r1 and r2 fixes.md); removing it would remove behaviour.
  Text fix: the SKILL.md hand-off now tells the user what the cleanup rail does and that they can ask for no
  merge before pasting. Owner item.
- D4-1 (low): the description names the plain fallback resumed by hand and a named repository task.
- D1-1 (low): the Gotchas list keeps its one new fact and points to the sections that hold the rest.

## native Opus high

- D1-1 (low): as referee-one D1-1.
- D4-1 (low): the description lists the real labels (available, not seen, absent, unverified).
- D5-1 (low): the Unverified list stays (refuted by a recorded run: replacing it with one pointer line fails
  `test_unverified_section_lists_at_least_five_items` and `test_pointer_form_is_labelled_unverified_in_skill_
  and_matrix`, 0 of 5 items and no `/goal read document`; tmp/judge-44.2/refute_d5_1.py). The size half is
  fixed: body words 2838 after the round-1 fixes trimmed to 2649 (2652 before the round).
- D6-1 (medium): live detect only in the user's own working checkout; a fresh clone, someone else's branch or
  pull request, or doubt defaults to `--no-runner-probe` with captured JSON, said in the relay.
- D7-1 (medium): `casual-opengsd-single` allows at most three questions and none about the work set.
- D8-1 (medium): `--gsd-cmd` only with the copy §0 resolved, for a phases or open work set.
- D8-2 (medium): §1 runs detect without `--work-set` before asking an open work set, and the scope.ask rule
  stands outside the untrusted-checkout bullet; `edge-both-frameworks` asserts that order.

The native lane.out was written from the agent's final message with `&lt;`/`&gt;` restored to angle brackets
(the notification escaped them; SKILL.md holds `<name>-2.md`).
