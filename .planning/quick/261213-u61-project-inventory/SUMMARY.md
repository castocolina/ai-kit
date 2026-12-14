---
status: focused_verified
---
# Project-local testing inventory

- Unified project-file discovery for test selection and unsupported-stack checks. Git inventory retains tracked dependency-directory files, excludes tooling, untracked dependencies and symlinks, and fails closed on inventory errors; non-Git walks prune those directories.
- Added conservative guards for first-party worktree files and Python package initializers, docs-only whitespace checks, and a visible failure when full selection discovers no tests. Added regression coverage for inventory and generated-runner behavior.
- Focused verification: 83 tests across five area modules passed, including generated `make test-ci` runs in both provider fixture environments (`tmp/suc55/focused64.log`). The scratch installer and `make dist-check` passed; the dogfood check passed with advisories (`tmp/suc55/install63.log`, `tmp/suc55/dog63.log`). Repository-wide gates are recorded separately by the integrator; this is not full-suite or hosted CI evidence.
