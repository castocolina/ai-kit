# E2E signals and evidence

The e2e facts detect reports, the zero-test markers, and the evidence a run must print.

Load when: before reporting any e2e fact (SKILL.md §2), or when detect's `e2e.none` is true.

## The four e2e signals

Detect lists them in `e2e.commands`, each with `source`, `kind` and `confidence`:

- `make` (kind `make`, `detected`): every Makefile target named `e2e`, `e2e-*`, `e2e_*` or `e2e.*`,
  in declaration order.
- `package` (kind `package`, `detected`): a package.json script with an e2e name (`e2e`, `e2e:*`,
  `*:e2e`), or any script whose body runs playwright or cypress.
- Browser config (kind `playwright` or `cypress`, `detected`): a browser config file, added only
  when no package script already runs that browser.
- PTY driver (kind `pty`, `inferred`): a test file that drives a terminal UI through a pseudo
  terminal, found by its file under `tests/`: a Python file that imports `pty`, `pexpect` or
  `ptyprocess`, or a JavaScript file that loads `node-pty`. A file that imports `textual.pilot` is
  never counted, even when it also imports `pty`. A driver that an e2e Makefile recipe names is
  not a separate command: it is added to that make entry as its `driver` key. Only a driver no
  recipe names becomes an `inferred` command; never present one as a detected suite.

`e2e.gates` lists the commands the run checks first. `e2e.none` is true when `e2e.commands` is
empty: no matching signal, not proof that the project has no end-to-end suite (a Textual Pilot
suite, for one). Look for an unrecognized suite before the run creates a new one.

## Zero-test markers

A runner can exit 0 or 5 while running no tests. The count line decides, not the exit code alone.
The table below is the data in `gp_e2e.ZERO_TEST_MARKERS`. A row marked `verified` was observed in
a scratch probe during research; a row marked `unverified` is an assumption about that runner.
Markers change between runner releases, so confirm one live (run the runner on an empty test
folder) before relying on it for a version not listed here. Re-checked on 2026-11-30: `unittest`
under Python 3.15.2 exits 5 with `NO TESTS RAN`; `node --test` under Node 24.21.0 exits 0 with
`tests 0` when no file matches, but counts an empty test file as one passing test (`tests 1`).
The `go test` and shell-harness rows carry no recorded version or date.

| Runner | Exit code | Count marker | Label |
|---|---|---|---|
| `unittest` | 5 | `NO TESTS RAN` | verified |
| `node --test` | 0 | `tests 0` | verified |
| `go test` | 0 | `[no test files]` | verified |
| `shell harness` | — | `0 passed` | verified |
| `pytest` | 5 | `no tests ran` | unverified |
| `jest` | 1 | `No tests found` | unverified |
| `vitest` | 1 | `No test files found` | unverified |
| `playwright` | 1 | `No tests found` | unverified |
| `cypress` | — | — | unverified |
| `cargo` | 0 | `running 0 tests` | unverified |

The `shell harness` row is the ai-kit shell harness (`tests/test_install.sh`), whose final line is
`N passed, M failed`. A `—` means the data holds no value for that column.

## Evidence format

The generated prompt asks the run to print, for every command:

- its exact exit code;
- its count line;
- the last 20 lines of output, with ANSI codes stripped.

The run also prints the paths of any screenshots or TUI text snapshots its e2e run produced. A
mockup adds a human-review line: the captures are listed for review, and no automated judge
decides fidelity. Exit 0 with a zero count is not green.

## Process groups

Each long-lived e2e process starts in its own process group. The run records each group id in
`tmp/`, kills those groups after the run, and prints a `ps` listing showing none remain.

## Create-first rule

When `e2e.none` is true (no e2e command was detected), the generated file's first task, before any
feature plan, looks for an existing suite that launches the real app and reuses it; only if none
exists does it create one (a PTY drive for a terminal UI, a browser for a web UI) and make it pass.
The next DONE WHEN line holds that suite to the same gate as a detected command: it exits 0 and
prints a test count above zero. Whether that task succeeds in the target repository is unverified
until a run does it.

## Unit tests

The generated done rule says unit tests alone never count as done. The gates run first (`make
test-unit` in the golden example). The e2e command must exit 0 and print a count above zero.

## Unverified

- Zero-test markers for pytest, jest, vitest, Playwright, Cypress and cargo: assumptions, labelled
  `unverified` in the table above.
- Cypress: no count rule is known, so its marker is omitted.
- Whether an inferred PTY driver matches a real e2e suite in the target repository.
- Whether the create-first task succeeds in a repository with no e2e suite.
