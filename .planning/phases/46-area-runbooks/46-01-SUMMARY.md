---
phase: 46-area-runbooks
plan: '01'
status: partial
---

# Area runbooks integration status

Area setup, testing, CI and container proposal code and fixture tests are present. `tmp/verification/self2.json` is a pre-fix audit, not a green verdict; `failed: []` does not resolve its findings.

- **Help:** fixed by a real `help` target and `.DEFAULT_GOAL := help`; bare `make` prints help instead of installing.
- **Hook parity:** `format` deliberately stays outside hooks because it rewrites files; `check-format` is an advisory, non-gating check. `security-scanner` is informational and outside gates; no check is suppressed.
- **Duplicate-code:** the separate `duplicate-code` target exists but is informational and outside gates; the audit did not detect it as category tooling. No check is suppressed.
- **Taxonomy:** classifications for `ai-kit-index`, `check-dogfood`, `deferred-e2e`, `py-compile`, `pylint`, `shellcheck`, `staged-tests` and `unittest-wizard` remain pending research.
- **Architecture:** AST-only verification remains unverified by the checker, which found the runner rather than its backing architecture tests.
- **GSD conditions:** session wake and cross-AI runner conditions remain unverified because the identity probe was skipped; neither is a confirmed non-applicability.

The intermediate `tmp/verification/focus2.log` reports the four area modules passing, alongside failures elsewhere. Later focused fixes do not make that log a final integration result. Aggregate gates and the skill judge remain pending. Container fixtures are not live backend proof; no phase closure is claimed.
