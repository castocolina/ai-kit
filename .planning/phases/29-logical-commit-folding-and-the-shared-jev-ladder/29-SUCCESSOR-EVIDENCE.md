# Phase 29 successor evidence addendum

This addendum supports re-verification. It is not a verifier verdict and does not change phase status. The recorded checkout-local status is stale (`tmp/scope71/phase29/native-status.json`). The historical verdict and owner acceptance remain in `29-VERIFICATION.md` and `29-UAT.md`.

## Evidence through `b17e2ae`

The supplied `tmp/scope71/close2.log` and clean-room `tmp/scope71/podman.log` cover the full `b17e2ae` code. Each records 300 passing modules: 252 unit, 3 unit-uv, 11 integration, 31 e2e and 3 architecture. Each also records 57 passing installer checks. Podman passed lint (ShellCheck and py-compile). These are supplied runs, not new runs for this addendum. They do not establish results for later changes.

Paths below are repository-relative. `fold/` means `skills/ai-kit-project-rules/`.

| Truth | Evidence and limits |
| --- | --- |
| R1 / SC2 | `fold/references/folding-policy.md` is named by `fold/references/fold.md`. `tests/test_arch.py` passed policy, pointer and planted-removal checks. |
| R2 / SC1 | `fold/scripts/fold.py` and `fold/scripts/fold_adapters.py` provide the GSD range. The adapter and capability suites include sequential two-feature fixtures. |
| R3 / SC1 | The same engine and adapter support Superpowers. `tests/test_ai_kit_commit_fold_adapters.py` includes a two-feature plan fixture. A separate frozen replay at `dd25b40` grouped two declared tasks into one commit from four, with equal trees. It is historical fixture evidence, not a current replay. |
| R4 / SC1 | `fold/scripts/fold_engine.py` checks tree equality and keeps a backup tag before the ref swap. The fold tests cover a one-byte mismatch and tag cleanup and preservation when the branch moves. D-09 accepts tip-tree build proof; the replay did not build intermediate commits. |
| R5 / SC1 | `fold/scripts/fold_engine.py` and `fold/scripts/flow_unit.py` enforce the base guard and recorded merged refs. Tests cover local and remote base refusals, a supplied merged ref and an unmerged pushed range. For standalone forms, `fold/references/fold.md` requires a PR identity and state check. These tests do not prove a current authenticated PR lookup. |
| R6 / SC1 | `fold/scripts/fold_engine.py` renders success, no-op and refusal reports. `fold/references/fold.md` describes inline operation and authorized delegation. Frozen model replays exposed output-relay omissions despite correct CLI reports. They did not exercise native subagent execution. |
| R7 | `fold/scripts/fold_group.py` validates proposals and retains rule grouping for no usable answer or a code/test split. Tests cover missing client, no backend, accepted answers and rejected splits. A separate low-ladder fixture at `dd25b40` observed a low answer, rule grouping, equal trees and a backup pointer; it is historical. |
| R8 / SC3 | `skills/decisions-classifier/scripts/jev_review.py` exposes `ladder` and `detect`; `skills/decisions-classifier/scripts/jev_ladder.py` owns the ladder. Tracked entries under `skills/jev-fast-decision/scripts/` are compatibility symlinks. Classifier, jev and install suites passed. The Laya probe in the earlier report is not a current live probe. |
| R9 / SC3 | The original target in `29-SPEC.md` says no caller imports another skill's code or opens its files. At `b17e2ae`, `tools/hooks/precompact_core.py::_config_module` loads the discovered client's adjacent `jev_config.py` by path for knob handling. `tools/hooks/claude_decision_probe.py` uses the shared `client_env` path. `34-REVIEW-FIX.md` in `.planning/phases/34-jev-backends-by-host-and-laya-calibration/` records this as CR-201. Passing absence, fallback and architecture tests do not prove the universal CLI-only target. Reconcile the Phase 34 design with R9, or change the implementation, before an unconditional pass. |
| R10 / SC3 | `tests/test_ai_kit_caller_text.py` passed caller prose, generated-rail and planted forbidden-term checks for the current rule. Discuss and goal-prompt use advisor delegation. The test has finite keyword coverage and stated exceptions. |
| SC4 / JDG-04 | `29-JUDGE.md` records the historical bar and fallback verdicts. Later records under `.planning/judge/verdicts/54.6/ai-kit-project-rules/` and `.planning/judge/verdicts/54.7/decisions-classifier/` give A 94.4 and A 96 respectively, each with one high and recorded corrections. They are not a fresh strict-gate pass. `tmp/scope71/strict.log` reports stale digests, the retired fold skill's missing live digest, and the goal-prompt round-cap exception. Applicable strict judge clearance remains separate and open. |

## Recovery goal and disposition

FLOW-01 has bounded fixture evidence for the engine and both adapters. JEV-06 has evidence for shared ownership, advisory fallback and caller wording, subject to the R9 exception above. The logs do not establish live backend behavior, a real authenticated PR lookup, or native delegation. Preserve the historical D-09 acceptance; do not infer that intermediate commits build.

The recovery goal is a fresh verifier-owned verdict, not a status change by this addendum. The recorded stale-status route is `/gsd-execute-phase 29`; the all-summarized route skips completed waves and runs applicable gates before verification. The verifier should use real successor and test paths, retain the previous `passed` and `14/14` in re-verification metadata, and report gaps and regressions. Any later fingerprint and status refresh belongs to that workflow. Neither was run or written for this addendum.
