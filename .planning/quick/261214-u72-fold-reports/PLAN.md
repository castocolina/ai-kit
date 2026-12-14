---
objective: Align fold reporting, consent, evaluation fixtures, and focused regression coverage.
quick_task: 261214-u72-fold-reports
---

# Quick plan: Fold reports and consent

<task>
<files>
- skills/ai-kit-project-rules/references/fold.md
- skills/ai-kit-project-rules/fold-evals/evals.json
- skills/ai-kit-project-rules/fold-evals/files/make-fold-repo.sh
- tests/test_flow_docs.py
- tests/test_ai_kit_commit_fold_adapters.py
- tests/test_skill_evals_shape.py (if practical)
- Generated dist files affected by the build
</files>
<action>
Inspect existing procedures, cases, fixtures, tests, and generated-output conventions before editing. Require inline and delegated runs to reproduce each five-line fold report verbatim in command order, with outcome last, and show --all rows verbatim with exists and tip, or units: none. For Push consent, put every proposed exact unit branch, destination remote, expected PR action, and revoke command in one ask; retain the read-only consent check and ask before the ordinary local checkpoint, which may proceed without an answer. Preserve the special pre-merge and MVP wait rules. Quote literal skipped and outcome lines for no-consent results.

Align skipped-push A1 and its expected output with the exact naming and order. For edge-pr-state-unknown, align expected output and assertions with the known signed-out context: ask for a verified URL or repo+number and a way to confirm matching unmerged state; do not probe by branch alone or rewrite before verification. Add fold-evals/files/gsd-plan/07-01-PLAN.md as a declared dependency of edge-missed-fold-status, edge-skipped-push-without-consent, and precise-show-all-units. Never change the frozen historical artifact; retain the restack engine and current checkpoint/ready semantics.

In make-fold-repo.sh, normalize a relative destination after mkdir using quoted cd/pwd so the sibling bare remote works. Extend the existing targeted tests readably, including per-case declared dependency checks in test_skill_evals_shape.py if practical. Regenerate dist with python3 tools/build_dist.py and check generated output. Do not change identities or any SKILL.md.
</action>
<verify>
Before running repository-local executables, identify them and obtain explicit execution trust; inspection and permission to write do not grant that trust. With trust, run only the focused tests covering the changed documentation, adapters, and, if changed, eval shape; exercise the relative-destination fixture case. Run the dist generator and its documented check, and inspect the resulting diff for the requested scope and unchanged frozen artifact. Use a unique temporary directory, export TMPDIR, and remove it on every exit path. Report any blocked verification rather than claiming it passed.
</verify>
<done>
The requested report and consent requirements, eval expectations and dependencies, fixture path handling, focused tests, and generated dist agree; no identity, SKILL.md, frozen artifact, restack engine, or unrelated changes are made.
</done>
</task>

## Success criteria

- Reports and consent instructions specify the exact requested output, order, evidence, and timing without changing special wait or checkpoint/ready semantics.
- The named eval cases and fixture dependencies match those instructions, and relative fixture destinations support the sibling bare remote.
- Focused tests and the dist check pass when execution is explicitly trusted; otherwise the unverified checks are clearly reported.
