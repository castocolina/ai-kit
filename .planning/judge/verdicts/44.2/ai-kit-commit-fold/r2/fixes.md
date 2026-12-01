# Loop 44.2 round 2 fixes: ai-kit-commit-fold

Round 2 was below A (referee-one B 87.2 with 4 high; native A 92.0 with 0 high), so the findings are
fixed before round 3 (D-03).

referee-one:
- D6-1 (high, SKILL.md:213): Push consent step 1 reads `fold.py settings show` and `git remote -v`
  too, before the first push and after any remote, URL or target change; the grant is per repository,
  so a changed or unclear destination means asking again before a syncing command. Gotchas repeats it.
- D8-1 (high, SKILL.md:23): Choose the task tells the unit flow from `show --all`, `.aikit/flow.json`,
  `.gsd-capabilities.json` or the project's instructions; `units: none` alone proves nothing; ask if
  unknown.
- D8-2 (high, SKILL.md:39): a pushed branch whose remote copy is gone may have merged; check the PR
  by number or URL, and ask when the PR is unknown.
- D8-3 (high, SKILL.md:262): the hotfix's last checkpoint takes `--final` before `ready --unit-id`
  (unit-contract.md, Hotfix and merge chain).
- D8-4 (medium): `branch_missing` row: with a recorded pushed or pending tip, `start --unit-id`
  recreates it (owner's go-ahead).
- D8-5 (medium): `fold.py` is defined at the top as `python3 <this skill's folder>/scripts/fold.py`.
- D8-6 (medium): gsd-install.md evidence links the upstream v1.22.0 file (fetched 2026-12-01: the
  `scope || 'global'` default and the aborted output with exit 1 confirmed).
- D5-1 (medium): the hook inventory stays one paragraph pointing to adapter-guide.md; hotfix and
  merge-chain detail moved to unit-contract.md, Hotfix and merge chain.
- D5-2 (low): the unit-contract pointer names `fold.py fold` JSON (Checkpoint JSON).
- D7-1 (medium): the merge-chain eval names the units below and above phase-07 and asserts phase-06
  merges first and phase-08 and fix-1 do not.
- D3-1 (low): new Gotchas section. D4-1 (low): description shortened, hotfix in the triggers.
- D7-2 (low, structured flow report): not done. It is a new output format, outside this phase's
  boundary (no new feature, 44.2-CONTEXT.md); owner item.

native:
- D1-1 (low): `detached_head`, `bad_checkpoint` and `git_error` share one row.
- D2-1 (low): the `show --all` line format points to unit-contract.md; the per-step caveats stay in
  the command bullets (partly done).
- D3-1, D4-1 (low): as referee-one D3-1 and D4-1.
- D5-1 (medium): generic flow refusal rows moved to unit-contract.md, Next step by reason (details
  merged); SKILL.md keeps the owner-safety rows and a pointer; hotfix and merge-chain detail moved.
- D7-1 (medium): the merge-chain eval carries the report it reads; the conflict, restack and install
  evals still state their situation in the prompt (a paused restack or a PR stack needs a forge; owner
  item if a real fixture is wanted).
- D8-1 (medium): as referee-one D8-1.
- D8-2 (medium): `--mode` belongs to the `gsd`, `superpowers` and `fold` forms only.
