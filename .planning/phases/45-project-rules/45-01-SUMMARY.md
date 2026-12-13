# Phase 45 Plan 01: Candidate summary

**Status: `pending_integration` — not closed.** The current `git diff HEAD` is the merged candidate, not an installed or verified release.

## Candidate

- Consolidates the seven project-rules skills (six domains and the aggregate) and their shared library into `skills/ai-kit-project-rules/`. The fold implementation and policy move there too; the GSD capability ID remains `ai-kit-commit-fold`, and adapters retain the legacy lookup fallback.
- Provides domain checks, an aggregate audit, migration reporting, and strong, delegated, serial and weak modes. Assessment is read-only; delegated mode records validated disjoint assignments but does not launch agents or write their files. Weak mode returns pending-labeled templates; serial is read-only. Strong mode returns proposals and, when authorized, may write the protected instruction-files runbook.
- Bootstrap requires consent, preflights paths and host configuration, refuses tracked private destinations, unsafe symlinks and ambiguous opencode configs, and preserves edited runbooks using hashes. It migrates project Claude files into shared and gitignored local instructions, removes the source files from the working tree without staging deletions, and uses markers to avoid duplicate content on retry. Individual writes are atomic; the migration as a whole is not transactional. Linked worktrees use a local-instruction link, or a copy with drift reporting when GSD owns that path.
- Only opencode has a verified additive project-config route in the candidate; other named hosts are reported unwired and unverified. Claude following `@AGENTS.local.md` remains unverified. No host-global configuration is read or written by bootstrap. These are fixture-level claims, not a live installation or live host verification.
- The skill requires explicit trust before running repository-local executables. The GSD identity probe defaults to skipped; `AI_KIT_TRUST_GSD_PROBE=1` is only for explicit trust, and `AI_KIT_SKIP_GSD_PROBE=1` overrides it. Skipped R18/R19 checks remain unverified.

## Review and verification

- Judge round 1 scored **C, 78.4%**; its seven high findings were corrected. Round 2 scored **B, 87.2%**; fixes for its three high findings are recorded in `.planning/judge/verdicts/45/ai-kit-project-rules/r2/fixes.md`. The skill digest is stale by design until the next judge loop.
- The recorded focused run after the last fixes passed **123 tests** across four modules (14, 24, 84 and 1). No agent eval or GSD probe was executed in that run.
- An older branch's `make test` had failures. There is **no aggregate passing result** for this candidate. Integration, installer and live re-checks remain pending; no live changes are claimed.
