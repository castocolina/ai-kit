# Review consent summary

Conditional replies were treated as authorization to fix findings. The consent fix distinguishes a conditional response from explicit approval and preserves the review's resume state. Explicit prior approval proceeds without another request; a refusal does not trigger a rewrite or another request. Prerequisite ordering now checks what the resumed work needs before proceeding. The two-turn evaluator was corrected to assess the consent exchange; an evaluation schema failure was also fixed by putting evaluator instructions in `expected_output`.

## Evidence

Frozen `98d6d31` prompts on `dd25b40` produced FFPP for both `precise-gsd-reviews-present-validates` and `edge-review-only-asks-before-fix`. Interim wording produced GSD PPPP and RFC PFPP, with the RFC response paraphrased. Explicit prior approval ran without re-asking; refused scope and explicit RFC refusal did not rewrite or re-ask. The verbatim patch produced PPPP for both.

After prerequisite ordering, one original GSD replay stopped after approval because the roadmap was missing. Phase 2 `ROADMAP.md` fixtures were supplemented. Three current mediated OpenCode `router-env/my-coding` cases all produced PPPP: `precise-gsd-reviews-present-validates` asked before the expanded planner, then validated and re-reviewed; `edge-review-only-asks-before-fix` returned the exact opening report on refusal and left the RFC unchanged; `precise-gsd-plan-routes-native-cmd` handed off missing reviews without asking or writing.

An independent native GPT-6.2-sol medium review scored 54.8 A 93.6 and found one high issue, which was fixed. Only one judge was available versus the suggested two; the digest is stale by design.

All 38 targeted and nine shape tests passed. Scratch offline upgrades from `27851d0`, dry run, repeat installation, and Claude/OpenCode discovery found no retired or duplicate names; both host files matched dist. Evidence used fake lanes and a fake planner, not live UI or wake behavior. No phase closure was performed.
