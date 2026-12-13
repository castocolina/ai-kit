# Recovery checks

2026-12-13 rolling integration evidence for code `6f09952` and GSD snapshot `3b9591e`:

- The initial `make test-env-matrix` at `c102e07` matched plain, host-session, no-host-cli, long-path and outside-git. Custom `TMPDIR` with spaces exposed engine path splitting and skipped Herdr tests; `f7c3835` and `6f09952` corrected these. `python3 tools/env_matrix.py --only custom-tmpdir` matched 296 modules: plain took 283 seconds at `f7c3835`, and custom took 273 seconds with the Herdr fix. All 43 Herdr tests also passed separately both ways. This is evidence across six environments and multiple runs, not a complete matrix at one SHA.
- `make e2e-docker` via a Podman clean room passed 296 modules, 57 installer checks and lint on `6f09952`. `make lint`, `make dist-check` and `make check-dogfood` passed; both project config checksums were unchanged.
- Strict judge `--gate --require-current` still fails on historical and post-fix digests. At `27851d0`, metadata had nine name declarations, including fold and seven rules references; it has one now.
- In a network-isolated scratch home, the install dry run left it unchanged; install and repeat install exited zero. Claude 2.1.334 and the OpenCode API each listed the five requested skills exactly once, plus dependencies. Codex listed five; Pi listed four, excluding goal. No old names appeared.

These checks do not prove GUI cache refresh, Cursor discovery or a public upgrade. The milestone audit remains `gaps_found`.
