---
status: focused_verified
---
# Runnable CI proposals

- Added dedicated managed GitHub and GitLab CI proposals and `make test-ci`, preserving existing CI files. GitLab requires a local include; runners need full history and project test tools.
- The generated selector uses supported branch-push ranges when safe and otherwise falls back to the full suite. Docs-only changes run a whitespace check instead of tests and architecture; other CI selections run the architecture check before tests.
- Focused verification: 83 tests across five area modules passed, including real generated `make test-ci` runs in both provider fixture environments (`tmp/suc55/focused64.log`). The scratch installer and `make dist-check` passed; the dogfood check passed with advisories (`tmp/suc55/install63.log`, `tmp/suc55/dog63.log`). Repository-wide gates are recorded separately by the integrator. Generated gates are not evidence of the full repository suite or hosted CI.
