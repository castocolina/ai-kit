# Loop 44.1 round 1 fixes: ai-kit-commit-fold

Four high findings (referee-one; referee-three had none): the next-round fix, before round 2. File for all four:
`skills/ai-kit-commit-fold/SKILL.md`.

- D6-1 (high, SKILL.md:20): a new paragraph under "Run the fold" says that before a `gsd` or `superpowers` fold the
  agent confirms the branch and that its PR has not merged (these forms pass no merged-branch list), passes
  `--base` for `superpowers` whenever the branch holds earlier work (without it the range starts at the base
  branch's merge base), stops and asks when the range is unclear, and uses `fold.py checkpoint` for a recorded unit.
- D8-1 (high, SKILL.md:67): `guard` now says it refuses `wrong_parent` when the recorded parent tip is not an
  ancestor of the unit branch, never compares the parent branch's current tip and passes when the branch is
  missing, so the agent also checks `git branch --show-current` and stops on any refusal.
- D8-2 (high, SKILL.md:73): `ready` now says `signal_order` also covers a lower unit that is not ready, and only
  `--phase` reads GSD's verification for `not_verified`; with any other selector the agent confirms verification
  itself first.
- D8-3 (high, SKILL.md:70): `checkpoint` now says the draft PR opens at the first push only with a GitHub primary
  remote and an installed, signed-in `gh`; otherwise the push happens and the report says `no PR opened: <reason>`;
  the agent reads `pr:` in `fold.py show` before claiming a PR, and with none reports both and fixes the cause.
