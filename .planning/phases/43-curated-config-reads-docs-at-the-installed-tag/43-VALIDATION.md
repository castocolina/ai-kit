---
phase: "43"
slug: "curated-config-reads-docs-at-the-installed-tag"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-27"
---

# Phase 43 — Validation Strategy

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
- **Before `/gsd-verify-work`:** `make test`, `make e2e-docker`, `python3 -m unittest tests.test_wizard_pty` (through `make test-integration`) and `make check-dogfood` green
- **Max feedback latency:** 60 seconds (commit budget)

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists |
|-------------|----------|-----------|-------------------|-------------|
| CUR-01 (R1) | first run fetches and caches under `.aikit/gsd-docs/<version>/`; second run fetches no docs; another version uses another folder; offline or declined falls back to the installed copy with its label; a verified cache keeps `tagged docs (cached)` offline; path-character version refused; missing tag reported; prerelease and build suffix get their own folder; empty version fetches nothing; linked `.aikit`, linked subfolder or linked file refused; short read and over-cap body never cached; FIFO never blocks | unit (fake `fetch_fn`, temp project) | `python3 tools/run_unittest_parallel.py tests.test_curated_config_docs` | ❌ W0 `tests/test_curated_config_docs.py` |
| CUR-01 (R2) | security or key-change entry -> high and an offer; docs-only -> low, no offer; no jev -> keyword default and `default`; latest equal or older -> no offer; low beside medium offers; empty range, non-ASCII entries, instruction line as data; jev payload is the leading bold title only (sentinels absent); offered argv is `installer_argv(<latest>, <host>)`, printed, never run | unit (fake jev, fixture lines) | `python3 tools/run_unittest_parallel.py tests.test_curated_config_changelog tests.test_curated_config_gsd_docs_cli tests.test_curated_config_followups` | ❌ W0 `tests/test_curated_config_changelog.py`, `tests/test_curated_config_gsd_docs_cli.py` |
| CUR-02 (R3) | five cascade items in order, none of the four old questions; runtime question only with another selectable host (`not_selectable` shown); detected base branch shown, unverified flagged, offline skips the probe, only a project-local gsd-core probed; MVP-to-rigor table pinned; `plan:` header edits rebuild and re-apply decisions (kept, replaced, dropped); exec off strips execution dependencies | unit + doc contract | `python3 tools/run_unittest_parallel.py tests.test_curated_config_cascade tests.test_curated_config_plan_edit tests.test_curated_config_recommend tests.test_curated_config_flow_text` | ❌ W0 `tests/test_curated_config_cascade.py`, `tests/test_curated_config_flow_text.py` |
| CUR-10 (R4) | run record of eleven dated rows with command, argv, exit, output keys, changed files (script `43-v1-run.py`, isolated fixture, scratch HOME, host-free PATH); guard fails when a v1 entry point leaves `cli.py` without a `remove` row; owner decisions recorded | unit + recorded run + owner checkpoint | `python3 tools/run_unittest_parallel.py tests.test_curated_config_v1_records` | ❌ W0 `tests/test_curated_config_v1_records.py` |
| JDG-04 (R5) | three new evals, shape, text history, judge records of `ai-kit-gsd-curated-config` | unit + dogfood | `python3 tools/run_unittest_parallel.py tests.test_skill_evals_shape tests.test_skill_text_history tests.test_gsd_curated_eval`; `make check-dogfood` | ✅ |
| Arch | frozen cross-skill allowlist, `.planning` reader rule, hardcoded models, gate scope | arch | `python3 tools/run_unittest_parallel.py tests.test_arch tests.test_arch_hardcoded_models tests.test_gate_scope` | ✅ |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_curated_config_v1_records.py` (43-01), `tests/test_curated_config_docs.py` (43-02), `tests/test_curated_config_changelog.py` (43-03), `tests/test_curated_config_gsd_docs_cli.py` (43-04), `tests/test_curated_config_cascade.py` (43-06), `tests/test_curated_config_flow_text.py` (43-07), each listed by `python3 tools/gen_test_groups.py`
- [ ] Fixture changelog lines trimmed from real entries, built inside the tests (no megabyte fixture committed)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Owner keep / merge / remove decision per v1 subcommand | CUR-10 | an owner call on the recorded evidence | checkpoint plan 43-10 |
| Installed-layout run of `gsd-docs`, `cascade` and a `plan:` header edit from linked skill folders | CUR-01, CUR-02 | needs a scratch project with linked skills, not a module | closing plan 43-11 layout check |
| Skill-judge loop of the changed skill | JDG-04 | judge lanes are external models | judge plan 43-09 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
