# Loop 44.2 round 1 fixes: ai-kit-gsd-curated-config

Round 1 (judged at f951664): referee-one B 88.0 (3 high), native Opus high B 89.6 (0 high). Below A, so
every finding is fixed (or refuted) before round 2 (D-03, D-11).

referee-one:
- D4-1 (low): the description no longer promises a dry run before any write (v2 config writes only) and
  names the docs-only route.
- D5-1 (medium): runner-model unset and effort-pin detail moved to references/runner.md ("Runner models
  in the plan"). The pi session-steer bullet stays: pinned (refuted, `refute_pi_steer.py`, errors=2).
- D6-1 (high): for a missing config, the `ensure-project` path is the default; a decline, or a resolver
  that does not match the inventory's gsd-core, stops with a plan-only report (SKILL.md Step 4, writes.md).
- D6-2 (medium): before `ensure-runner` or writing a merged `.new`, show the path, the active template and
  the expected write, then wait for a yes (runner.md, Scope row).
- D7-1 (medium): the quick-setup assertion includes the Step 0 consent question; the router eval names its
  world (fixture C); the graphify eval names how each world is set up, with an owner-false fixture.
- D7-2 (low): two easy negatives replaced by near misses; a positive that names neither GSD nor config.
- D8-1 (high): a supplied inventory adds `--inventory <path>` to every `plan-set`/`plan-unset` and stays on
  its host unless the user supplies another snapshot or allows a fresh inventory.
- D8-2 (medium): with no inventory, installed-copy reads use the gsd-core the resolution order finds,
  read-only, else unverified; never `inventory` for it (docs-and-cascade.md).
- D8-3 (high): v1-path: a bare id gets the runner's advisory shape note, `bad_model` only when the live
  listing lacks it, otherwise the CLI decides.
- D8-4 (medium): sources.md row for pi `--no-skills --no-extensions` with the `pi --help` check-live form.

native:
- D1-1 (medium): the `.new` rule kept once in NEVER; the Cross-AI section points to it; the exit-code
  paragraph is one line plus the commands.md link.
- D2-1 (medium): Step 3 ends with a checkpoint (no `needs_choice`, every `unset` row named). The
  router_backed sentences stay in Step 3: pinned (refuted, `refute_pinned.py` plant 2, failures=1).
- D3-1 (low): reasons added to the apply-marker and effort-sync NEVER items.
- D5-1 (medium): the v1 permission bullet shortened with detail in runner.md; pi steer pinned (above).
- D7-1 (medium): fixtures `evals/files/owner-keys-project` and `evals/files/graphify-owner-false` listed in
  their evals.
- D8-1 (medium): `ai-kit-cross-ai` named as a required sibling, with a stop-and-report fallback when its
  SKILL.md cannot be read.

SKILL.md: 463 lines, 5191 body words before; 461 lines, 5184 body words after.
