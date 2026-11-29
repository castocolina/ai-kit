---
phase: "44"
slug: "curated-config-writes-the-agreed-settings"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-28"
---

# Phase 44 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `unittest` through `tools/run_unittest_parallel.py` (one subprocess per module; groups `unit`, `unit-uv`, `integration`, `e2e`, `arch`) |
| **Config file** | none (groups are sets in `tools/run_unittest_parallel.py`; a new `tests/test_*.py` joins `unit`; `python3 tools/gen_test_groups.py` rewrites the Makefile and pre-commit listings) |
| **Quick run command** | `python3 tools/run_unittest_parallel.py tests.<module> [tests.<module> ...]` |
| **Full suite command** | `make test` (unit, integration, e2e incl. the curated-config e2e modules and `bash tests/test_install.sh`, arch) |
| **Estimated runtime** | ~10 seconds per slice module set; `make test` several minutes |

---

## Sampling Rate

- **After every task commit:** the slice's modules (the commit-stage `staged-tests` hook runs the covering modules)
- **After every plan wave:** `python3 tools/run_unittest_parallel.py --group unit` and `--group arch`, plus `make check-dogfood`
- **Before `/gsd-verify-work`:** `make test`, `make e2e-docker` and `make check-dogfood` green
- **Max feedback latency:** 60 seconds (commit budget)

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists |
|-------------|----------|-----------|-------------------|-------------|
| CUR-03 (R1) | effort value outside the installed gsd-core set refused with its key named, nothing written; clamp notes; seam spy sees only `config-set` writes; unplanned key survives; empty plan writes nothing; second apply leaves bytes unchanged; `write_order` puts `model_profile` and `graphify.enabled` first; balanced profile in the flow; standard routing flags and tier models on hosts with per-tier slots; jev effort advice with payload recorder and no-jev default | unit + e2e drift check | `python3 tools/run_unittest_parallel.py tests.test_curated_config_apply tests.test_curated_config_plan_edit tests.test_curated_config_recommend tests.test_curated_config_effort_jev tests.test_curated_config_apply_e2e` | ❌ W0 `tests/test_curated_config_effort_jev.py` |
| CUR-04 (R2) | UI flags mirror the UI detection in every rigor; `response_language` English; `claude_md_path` only for a real `AGENTS.md`, plan-set refusal; branching strategy `phase`, template never written, differing template noted; no `workflow.use_worktrees` write and a note naming both GSD cases; owner `false` kept | unit | `python3 tools/run_unittest_parallel.py tests.test_curated_config_defaults tests.test_curated_config_recommend` | ❌ W0 `tests/test_curated_config_defaults.py` |
| CUR-05 (R3) | role assignment through `roles.SKILL_ROLE_AGENTS`; absent skill never assigned; unsorted skill only in the classify offer; no-agent role note; host with no skills | unit | `python3 tools/run_unittest_parallel.py tests.test_curated_config_skills` | ✅ |
| CUR-07 (R4) | graphify installed -> both keys true with effects; absent -> note, no write; owner `false` kept; enabled written first | unit | `python3 tools/run_unittest_parallel.py tests.test_curated_config_defaults tests.test_curated_config_apply` | ❌ W0 (44-03) |
| LENS-03 (R5) | UI project proposes `impeccable`, non-UI not; plugin skill not proposed on a host that cannot load it; ai-kit's own wiring (synthetic fixture) yields an empty change | unit + golden fixture | `python3 tools/run_unittest_parallel.py tests.test_curated_config_skills` | ✅ |
| CUR-08 (R6) | two effort rows for the checkout and the main checkout under one approval; none runs without the token; stale agents reported with paths; one row when they are the same; path with a space is one argv item; second sync reports nothing; host without effort frontmatter or local gsd-core not offered; real linked-worktree e2e | unit + e2e | `python3 tools/run_unittest_parallel.py tests.test_curated_config_followups tests.test_curated_config_apply_e2e` | ✅ |
| CUR-09 (R7) | plan carries the `plan_check_citation` note; no new key for R7; owner `workflow.plan_check = false` kept; `workflow.plan_bounce` and `workflow.plan_review_convergence` survive; installed `plan-phase.md` still holds the cited lines | unit + e2e drift check | `python3 tools/run_unittest_parallel.py tests.test_curated_config_apply tests.test_curated_config_apply_e2e` | ✅ |
| JDG-04 (R8) | three new evals, shape, text history, flow-text doc contracts, judge records of `ai-kit-gsd-curated-config` | unit + dogfood | `python3 tools/run_unittest_parallel.py tests.test_skill_evals_shape tests.test_skill_text_history tests.test_gsd_curated_eval tests.test_curated_config_flow_text tests.test_cross_ai_docs_text`; `make check-dogfood` | ✅ |
| Arch | frozen cross-skill allowlist, `.planning` reader rule, hardcoded models, gate scope | arch | `python3 tools/run_unittest_parallel.py tests.test_arch tests.test_arch_hardcoded_models tests.test_gate_scope` | ✅ |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_curated_config_effort_jev.py` (44-02) and `tests/test_curated_config_defaults.py` (44-03), each listed by `python3 tools/gen_test_groups.py`
- [ ] Synthetic lens-wiring fixture `tests/fixtures/curated_config_v2/lens_wiring_ai_kit.json` (44-06; no `.planning/` read)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Installed-layout run of `inventory`, `recommend`, an apply dry run and `followups` from linked skill folders | CUR-03..CUR-08 | needs a scratch project with linked skills, not a module | closing plan 44-11 layout check |
| Skill-judge loop of the changed skill | JDG-04 | judge lanes are external models | judge plan 44-10 |
| Per-world evals with fakes | JDG-04 | real executors in isolated worlds | closing plan 44-11 evals step |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
