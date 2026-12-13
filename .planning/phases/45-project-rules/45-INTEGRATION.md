# Phases 45–47.1 integration evidence

Tested on `gsd/v2-integrated` at `d7337d55944f910a9e8c845968e5fac48200461b`. The offline checks below passed where stated. Phase closure remains open.

## Observed results

- The consolidated CLI's `audit .` ran all six domains with `failed: []` and zero links flagged. It found a README title and ten second-level headings. README quality requires the separate checklist. `AI_KIT_SKIP_GSD_PROBE=1` kept R18 and R19 unverified even though their machine-readable status was `not_applicable`. A fresh comparison with the retired orchestrator was outside this run.
- The self-audit still flagged pre-commit parity for `format`, `check-format`, and `security-scanner`. The Makefile already identifies the scanner as informational, and `duplicate-code` already exists despite the audit's missing-category finding. Eight hooks still need taxonomy research. The architecture checker followed the parallel runner and could not verify the backing AST tests. The makefile, Docker, and CI domains returned zero findings.
- In a scratch Git project, strong, delegated, serial, and weak read-only modes completed with zero failed domains. This verifies dispatch through the CLI. The delegated CLI records disjoint assignments for callers to execute, so it does not establish a live worker-write result.
- Two `generate --preview` runs with identical facts returned identical output and left every fixture file byte unchanged. Applying the approved scratch operation returned `insert`. Applying again returned `unchanged` and preserved every file byte, including the decisions and vertical-slices runbooks. `audit-generated` found no conflicts or language findings. Its `block: update` value on internally consistent content comes from comparing with an empty proposed body and is misleading as an audit status.
- Two `areas` previews after generation returned identical JSON and the same SHA-256, preserving every fixture file byte. `playbooks list` showed all development and lifecycle events, including requirement intake, audit, milestone close and worktree close.
- The parallel unittest runner passed 26 of 26 focused modules, totaling 1,095 tests. It covered consolidation, migration and bootstrap safety, generated rules, area setup and hook installation, container capability fixtures, lifecycle input and branch handling, push-range scanning and the fold move. The area smoke test ran real `make validate` and `make test` on scratch Python and Node projects, then verified that a deliberately failing test failed the generated target in each project.

## Focused integrated-worktree recheck

The following is a later working-tree recheck, not a retest of the historical
`d7337d55944f910a9e8c845968e5fac48200461b` evidence above:

- With `AI_KIT_SKIP_GSD_PROBE=1` and a scratch HOME, `audit .` returned
  `failed: []` and zero links. The only target-without-hook finding is
  `check-format`, which has no adjacent non-gating declaration and remains
  pending owner decision. `format` and `security-scanner` have adjacent
  declarations. Eight hooks remain unclassified; the duplicate-code finding
  now says no duplicate-code hook was detected and names hook candidates,
  not that standalone tooling is absent. R18 and R19 remain unverified.
  Makefile, Docker and CI domains returned no findings.
- The architecture advisory remains `no_parse_call`: `Makefile:92-94` runs
  `--group arch`, `tools/run_unittest_parallel.py:92-94` statically names
  three test modules, and `tests/test_arch.py:349` calls `ast.parse`. The
  checker deliberately reads one backing file (the runner), not the named
  modules; the advisory is not suppressed and this evidence makes no new
  claim about checker coverage.
- The generated-block audit fix already landed locally. The CLI was previously
  verified with 21 tests (supplied result); this recheck independently passed
  `tests.test_project_rules_generated_cli` (5 tests), plus the precommit,
  all-domain, consolidation and architecture checker modules (208 tests).
  Ruff on the changed Python files and `git diff --check` passed.

## Parity follow-up

A later local recheck mirrors the existing `check-format` advisory policy in the
Makefile; the aggregate audit returned zero parity findings. The architecture
group independently passed 3/3 modules and 165 tests. The static wrapper's
`no_parse_call` remains an honest advisory: the checker does not follow the
runner into those test modules.

## Remaining release evidence

- The integration state's dogfood run reports that the local GSD capability list lacks `ai-kit-commit-fold`. The checkout has its relocated manifest in `skills/ai-kit-project-rules/gsd/ai-kit-commit-fold/`. Verify project-scoped registration, activation and the expected hook rendering in scratch using the skill's GSD install reference before the authorized live rerun.
- Resolve or record the remaining audit findings. Compare the legacy and consolidated assessments if audit reproduction still requires direct evidence. The architecture advisory remains a checker limitation; following the runner to its backing test modules would require separate checker work.
- Live host instruction loading and Claude local-instruction precedence, real delegated worker writes, real container capability, and live event/playbook flows still need evidence. The focused run used fixtures for hook or push ranges and lifecycle evidence. It neither operated on actual outgoing content nor established coverage for every push route.
- No real host configuration served as a fixture. Scratch fixture files were removed. This run did not repeat the full project gate, installer, or skill judge.

## Delegated worker follow-up — 2026-12-13

Before the round 2 fixes, the orchestrator validated the delegated Makefile and architecture assignments in `tmp/delegation-proof/assignment.json` on the `gsd/v2-integrated` working tree. Two real native `gpt-6.2-sol` medium workers each ran check and remediate on `.`, revalidated their assigned fresh in-root paths, and exclusively created `tmp/delegation-proof/makefile.json` and `tmp/delegation-proof/arch.json`, respectively. Their outputs were verified byte-for-byte.

The parent reviewed the outputs: Makefile had no proposal; architecture reported `arch-test-ast-only` as not verifiable on the parallel runner, with `auto_apply: false`. No target edits were warranted. This establishes delegated workers writing separate output files, not concurrent wall-clock execution, automatic CLI worker launch, other domains, or mutation of a shared target file. The separate test fixture uses parent integration.
