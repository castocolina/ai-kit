# Phase 52: Script ownership audit (DIST-05)

**Status:** Bounded source audit of this integrated checkout, including existing staged
changes; not a complete orphan check or a DIST-05 acceptance verdict. Starting point:
[historical orphan research](../../research/2026-11-02-next-milestone/13-orphaned-scripts.md).
That 2026-11-02 scan describes an earlier tree, not a current exhaustive inventory.
Ownership below identifies a maintainer or a documented driver; a test alone is not
an owner. The supervisor separately authorized the helper deletions recorded below.

## Ownership and disposition

| Item | Owner and evidence | Disposition |
| --- | --- | --- |
| `skills/ai-kit-spec-review/ai_kit_spec/cross_ai_catalog.py` | **Spec-review maintainer**, for maintaining `references/cross-ai-errors.json` and the patterns block in `references/cross-ai.mjs`. In `tools/`, `skills/` and `tests/`, the only external reference found is `tests/test_cross_ai_catalog.py`; the test is drift evidence, not the owner. | Adopt the maintenance workflow below. |
| `skills/decisions-classifier/scripts/eval_cases.py` | **Decisions-classifier maintainer**; `skills/decisions-classifier/reference.md` documents recording cases, calibration and the guarded apply step. | Already adopted; do not execute calibration as part of this audit. |
| `skills/jev-fast-decision/scripts/` | **Decisions-classifier compatibility paths**: the Git index records exactly six mode `120000` links, `eval_cases.py`, `jev_config.py`, `jev_ladder.py`, `jev_learn.py`, `jev_review.py`, and `secret_shapes.py`, each pointing to the corresponding `../../decisions-classifier/scripts/` file. No tracked `skills/jev-fast-decision/SKILL.md` exists. | Preserve as compatibility links, not a separately installable skill. The index evidence is not a copy-install test. |
| `skills/ai-kit-spec-review/references/cross-ai.mjs` | **Spec-review**, the runner template used by the catalog compiler. | Live source template; do not confuse it with its rendered copy. |
| `.planning/scripts/cross-ai.mjs` | **This project's GSD configuration**: `.planning/config.json` names it in `cross_ai_command`; `tools/check_dogfood.py` checks the render against the template. | Active configured runner; wiring is not proof of a successful live run. |
| `.planning/research/2026-10-13-audit/cross-ai.mjs` | **Historical audit research**; the starting research identifies it as the superseded prototype. | Retain as historical, not the configured runner. |
| `.planning/spikes/001-claude-timer-resume/`, `002-claude-resume-while-alive/`, `003-pi-opencode-timer-resume/`, and `004-cron-and-limit-evidence/` | **Historical spike research**; the starting research identifies their scripts and READMEs. | Retain research, not runtime ownership. No timer, scheduler or host was run. |
| `.planning/docs/system-one-decision-skill/scratchpad/` | **Historical owner material** from decision-skill research. | Retain the subtree, its plan and review history. The literal ROADMAP Phase 52 criterion requiring scratchpad deletion conflicts with the current no-deletion direction and remains **unresolved**; do not mark it passed. |

### Spec-review catalog maintenance

From the checkout root, after editing the catalog, regenerate the template and review
the resulting diff:

```sh
PYTHONPATH=skills/ai-kit-spec-review python3 -m ai_kit_spec.cross_ai_catalog --write
```

To check for drift without rewriting the template:

```sh
PYTHONPATH=skills/ai-kit-spec-review python3 -m ai_kit_spec.cross_ai_catalog --check
```

The CLI's `--help` confirms that `--write` and `--check` are mutually exclusive.
`--check` passed: `catalog ok 97 rows`. No `--write` was run. Refreshing the
configured runner is separate; rewriting the template alone does not refresh its render.

## Integrated tool families

These are ownership anchors, not a file-by-file proof for all tools or skills. The
checkout contains pre-existing staged work; references below describe its current
source, not a claim that the parallel phases have passed verification.

| Family | Owner / driver and source evidence |
| --- | --- |
| Installation and setup | `tools/install.sh` delegates to `tools/setup.py`; setup owns its `_sibling`-loaded modules, including `command_ownership`, `global_rules`, and config-doctor modules. `tools/wizard_app.py` is loaded by setup and receives its context and commit callback from setup. |
| Phase 53 distribution sync | `tools/dist_skill_sync.py` is a **setup-owned sync engine**, not a test-only script: `setup._dist_sync_context` and `_dist_sync` load it with `_sibling("dist_skill_sync")`. The wizard's setup-supplied commit path reaches `_dist_sync`; `tools/config_doctor_checks.py` also directly imports it for distribution checks. Headless setup uses the same sync path. These are source traces, not proof that a real sync succeeds. |
| Phase 54 Cursor agents | `tools/cursor_agents.py` is driven by setup's `--cursor-agents` option; `tools/setup.py` dispatches to `_sibling("cursor_agents").run(...)`. No real host invocation was performed. |
| Distribution build | `tools/build_dist.py` and `tools/dist_manifest.json` belong to the distribution build; `Makefile` invokes the builder's `--check` for `dist-check`. No build or drift check was run here. |
| Config doctor | `config_doctor_app.py`, `config_doctor_checks.py`, `config_doctor_readers.py`, and `config_doctor_appliers.py` serve the setup/config-doctor workflow; setup loads them dynamically via `_sibling`. Shared JSONC and atomic JSON sources in `skills/_shared/` are integrated staged dependencies; their closure is outside this audit. |
| Status line | `claude-status-line.py` and `cursor-status-line.py` are host-specific entry points; `common_*`, `claude_*`, and `cursor_*` form their shared and host-specific implementation families. Their dynamic segment dispatch means name-only orphan detection is insufficient. |
| Hooks | `tools/hooks/` owns the setup-linked hook family and its shared helpers; the historical research notes dynamically imported `detect`. A complete runtime dependency and installation-closure proof is outside this audit. |
| Development and gates | `tools/run_unittest_parallel.py`, `staged_mapper.py`, `gen_test_groups.py`, `env_matrix.py`, `check_dogfood.py`, `judge_loop.py`, and `time_prepush.py` serve repository test, hook, or maintenance workflows; `Makefile` names the runner, environment matrix and setup-dev entry. Individual ownership and invocation of every helper was not independently traced. |
| Repository flow verification | `tools/flow_live_check.py` is driven by the owner-attended regression harness documented in Phase 29.1 UAT, with fixture coverage in `tests/test_flow_contract_3.py`. No external operation was invoked here. |

## Removed helpers and scan limits

The supervisor separately authorized and completed removal of `tools/setup.py`
`_visible_len`, `_trunc_visible`, `_env_truthy`, `_term_dimensions` and their
exclusive `_ANSI_RE`, and `tools/wizard_app.py` `_goto`. Before removal, exact-name
searches found the helpers only as definitions in tracked source and tests and all
tracked nonhistorical wiring. Related longer identifiers are different names; dynamic
lookup, external consumers and untracked files were not ruled out.

A raw static name/word-stem scan of tracked `tools/`, `skills/`, README, docs,
examples, Makefile, hooks and CI, excluding tests and research, flagged
`tools/flow_live_check.py` with no other filename-stem hits despite its documented
Phase 29.1 driver. This is triage evidence, not proof of an orphan; no permanent
checker was added.

The historical candidates `_review_from_board`, `_all_hosts_gate_done`, and
`resolve_model_profile` had no matches in that same tracked scope; this is not a
claim about other branches, archives or external code.

## Verification limits and follow-up

- Inspected the historical research, Phase 52 context and plan, roadmap and current
  source; used `git grep`, `git ls-files --stage`, targeted source reads and the
  catalog CLI's `--help`. Git searches are bounded to tracked paths and do not prove
  dynamic reachability or absence of external callers. The symlink count is index
  state; staged changes are not assumed committed.
- The codebase-memory CLI was reported disconnected after a timeout; this audit used
  source fallback and did not obtain a graph generation or coverage report.
- No network, installation, real host CLI, scheduler, calibration, runner execution,
  test suite, distribution build or configuration mutation was performed. No
  exhaustive scan of every runnable source, indirect import or resource was made.
- No ownership checker was added: a small name/reference check would either misclassify
  dynamic loaders and staged tool families or need an unverified exception inventory;
  treating tests as owners would give false assurance. A later checker needs a
  reviewed complete owner/entry-point inventory, meaningful dynamic-driver evidence,
  and passing and failing controls before it can support a no-orphan claim.
- The scratchpad is retained (82 tracked files). DIST-05 and the literal Phase 52
  cleanup criterion remain open: resolve the scratchpad conflict with the owner and
  complete a full integrated-tree ownership check before claiming acceptance.
