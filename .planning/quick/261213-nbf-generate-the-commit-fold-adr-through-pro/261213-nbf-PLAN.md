---
phase: quick-261213-nbf
plan: 01
type: quick
autonomous: true
---

# Quick task 261213-nbf: generate the commit-fold decision through project rules

<objective>
Generate a portable commit-fold ADR through project rules and link it from generated AGENTS.md instructions. Preserve existing projects, published history, and verification evidence while bringing completed code to main.
</objective>

<tasks>
1. Project rules: generate `docs/adr/ai-kit-commit-fold.md` from the canonical folding policy and unit-flow procedures, and generate an AGENTS.md link to it. Reuse existing generation and preserve unrelated owner content. Add tests for creation, repeat generation, correct links and policy parity.
2. Installer migration and capability: migrate the retired fold skill only where the installer owns the old link; preserve foreign links and unselected roots. Install or update the GSD fold capability at project scope only, never globally; test fresh installs, upgrades, repeat runs, and non-GSD projects with synthetic homes.
3. Reconcile completed work from concurrent agents: inspect each contribution and its evidence, integrate without overwriting unrelated work, and compare the resulting tree with the intended combined tree before moving a branch. Preserve already-published main and merged-branch history and the recorded test and review evidence; never rewrite protected history. Fold eligible unmerged work by logical feature under the project's folding policy.
4. Run project gates and real verification, including an installer dry run and hooks with a scratch HOME, then the required live installation and re-check. Record each result from fresh evidence; leave unavailable or not-yet-run host-session checks explicitly pending, not passed. Resolve failures before reporting completion.
5. The owner explicitly delegates merging and pushing all completed code to main. After the gates and reconciliation pass, follow the project unit-flow and merge procedures, verify the resulting main tree contains the completed work, and push main to the primary remote. Do not force-push or rewrite published main. Report the pushed commit and any remaining pending checks.
</tasks>

<verify>
Run focused generator, installer migration, capability-scope and folding tests, then `make test` and applicable commit/push hooks. Verify generated ADR policy and AGENTS.md link, idempotence, preservation of foreign installer links and project-only capability scope. Compare tree IDs before branch movement and after reconciliation; inspect ancestry to confirm published history is preserved. Check the primary remote main tip after push. Record commands and observed results; a pending live check remains pending until actually performed.
</verify>
