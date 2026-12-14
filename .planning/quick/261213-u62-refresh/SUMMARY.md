---
status: focused_verified
---
# Safe area asset refresh

- Refresh intact managed assets from current proposals while refusing edited managed files. The coordinated testing proposal supplies the desired replacement content.
- Treat the concurrency test as a user-owned starter; migrate legacy manifest entries without overwriting edits or recreating a missing legacy starter. Added apply and reapply regression coverage.
- Focused verification: 83 tests across five area modules passed (`tmp/suc55/focused64.log`). In a scratch project, the integrator applied the old checkout `27851d0` proposal, modified the concurrency starter, then reapplied with current dist using the reviewed digest. `cmp` confirmed the modified starter was unchanged and the selector matched current dist; the manifest excluded the starter and the workflow contained `make test-ci`. The older worktree was clean.
- The scratch installer, `make dist-check`, and dogfood check passed; dogfood reported advisories (`tmp/suc55/install63.log`, `tmp/suc55/dog63.log`). Repository-wide gates are recorded separately by the integrator; this is not full-suite or hosted CI evidence.
