# Quick Plan: Fold Skill Identity

**Goal:** Replace active references that emit the legacy fold skill with `ai-kit-project-rules`, while retaining compatibility with existing plans.

## Tasks

1. Update the Superpowers executor `SKILL.md` metadata and generated final todo to use exactly `Fold the plan's commits (ai-kit-project-rules)`. Keep the existing start-step script resolution.
2. Update `fold_check.py` and `apply-findings.md` to emit the canonical todo. Accept legacy fold markers in the last real actionable task lines. Preserve title, checkbox, and fence boundaries. A generic `ai-kit-project-rules` mention must not satisfy the check.
3. Update the GSD phase return rail in `gp_sections.py` and both OpenGSD goal golden fixtures.
4. Update `test_fold_check.py`, `test_lane_failure_text.py`, and `test_ai_kit_spec_superpowers.py` for the new wording and compatibility cases.

## Verification

In the scratch copy, run the focused repo runner modules: `test_fold_check`, `test_lane_failure_text`, `test_ai_kit_spec_superpowers`, `test_ai_kit_spec_goal_prompt_golden`, `test_ai_kit_spec_goal_prompt_render`, and `test_skill_evals_shape`.

Keep the legacy capability ID, ADR, legacy fixtures, and frozen historical records unchanged. Skip distribution generation, judging, Git changes, and real host calls.
