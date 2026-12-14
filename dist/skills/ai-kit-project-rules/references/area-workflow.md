# Area and playbook workflow

Resolve `<skill>` to this skill directory. Apply the trust gate in SKILL.md before executing any target-local code. Preview first, inspect proposals and unresolved items, and obtain explicit authorization for each write or hook installation. Never imply a proposal was applied, a check passed, or an unobserved runtime capability was verified.

## Areas

- `python3 <skill>/ai-kit-project-rules.py areas --project <repo> [--kind <kind>]` prints JSON proposals and a stable `sha256` preview identifier and writes nothing. Inspect the checks, ownership, hashes and unresolved items, then obtain approval for that preview.
- Repeat with the same project and kind plus `--consent --approved-sha256 <sha256>` to apply it. The script rechecks the candidate, ownership and hashes before any write. A missing or mismatched identifier refuses the apply: report the refusal and obtain approval of a fresh preview. Foreign or edited files are preserved; an I/O error may cause a partial apply. Report what actually happened.
- Hook installation is separate: `areas --project <repo> --install-hooks --consent`. It verifies managed hook sources and scanner dependencies and refuses foreign hooks and configured hook paths; it does not silently compose them.
- `--kind` selects project usage: `cli` (default), `desktop`, `api`, `service` or `multi-user`. CLI and desktop shared-state concurrency tests are optional; API, service and multi-user require a real test. Other kinds stay pending. Independently, setup detects the stack from root marker files: `package.json` takes precedence over `pyproject.toml`; otherwise it receives the selected kind. Pass the project root as `<repo>`; nested markers do not select the setup stack.
- Teammate setup guidance proposes `make setup-dev`, `make validate` and `make test`; inspect prerequisites, lockfile conflicts and existing targets first. `check-setup` inspects tools and declared hooks; availability by inspection is not execution. Hook installation verifies managed sources and scanner dependencies, not that hooks or their tests ran. After authorized installation, exercise setup and both hooks in a trusted test environment and report unavailable checks as unverified.
- Testing proposals include a generated selector, runner, skipped concurrency starter and delegation brief, not a completed integration with an existing project's runner, hooks and CI. Through the host, drive the brief and exercise staged and pushed-range selection and conservative fallbacks. Inventory retains tracked files in dependency directories but excludes untracked dependencies, tooling and symlinks; first-party untracked or ignored source forces full selection for staged and push checks. Docs-only selection checks whitespace without running tests. A full fallback with no discovered tests fails visibly.
- Reapplying refreshes intact managed assets; edited managed files are protected. The concurrency starter is user-owned once created: reapply does not overwrite it, and migration removes its legacy ownership entry without recreating a missing legacy starter. For required kinds, implement it and mark it `IMPLEMENTED`: `check-testing` discovers it directly in its own Python process, and `make test-integration` invokes that checker. The checker rejects empty, failing, skipped or expected-failure tests, and requires the project kind and concurrency requirement to agree. Preview does not execute it. This gate proves execution, not meaningful concurrent application behavior; validate that separately with a project-specific shared-state integration or end-to-end test.
- CI proposals use `make test-ci`: `validate` checks the generated CI include wiring, then the selector runs. For non-docs selections, CI runs the generated Python AST architecture check before selected tests; it checks exact imports between discovered project modules, not all possible dependencies. Docs-only selection returns after the whitespace check, without architecture or tests. Supported GitHub and GitLab branch-push ranges can select tests; unsupported or ambiguous events fall back to the full suite. Runners need full history, Python 3, make, the generated testing runner and project test dependencies.
- GitHub gets a dedicated workflow with a pinned checkout, read-only contents permission and no persisted checkout credentials. GitLab gets a separate fragment that must be included from root CI; existing CI files remain unchanged. Static GitLab include inspection cannot verify conditions or remote includes, and reports unresolved includes without fetching them. The separate legacy `check cicd` reads root CI configs only; see [CI assessment](cicd.md). Neither proposal deploys or configures secrets. Inspect proposals and run the real pipeline or an equivalent trusted command when available; otherwise leave runtime behavior unverified.
- Setup, testing, CI and container proposals use the bundled `scripts/area_setup.py`, `area_testing.py`, `area_ci.py` and `area_container.py`. Missing runtime capabilities remain unresolved, not a successful build or health check.
- Use the host to discover and invoke applicable installed README, diagram and refactor skills and the UI, edit and review lens skills when their work is relevant; report missing skills rather than claiming a handoff ran. For vertical-slice stage roles, see the project's `docs/run-book/vertical-slices.md` when present; otherwise use the bundled [vertical-slices asset](../assets/vertical-slices.md).

## Playbooks

`areas` includes playbook proposals; `playbooks propose` alone is read-only. Consult the relevant generated event playbook, delegate to the named existing skill or script where instructed, and do not claim a delegated operation ran unless it did. For a new linked worktree, follow the worktree-created playbook once, not once per session. Quota guidance uses only the owner's personally verified cap, not an inferred API or enterprise limit.

All commands below start with `python3 <skill>/ai-kit-project-rules.py playbooks`:

| Subcommand | Arguments and behavior |
| --- | --- |
| `list` | List available events. |
| `show` | `<event>`: print an event or `index`. |
| `propose` | `[--root <repo>]`: print read-only proposals. |
| `counts` | `--verdict <file> --summary <file>`: compare fresh counts. |
| `diff` | `--start <file> --close <file> [--ledger <file>]`: compare resource snapshots; never remove resources. |
| `hook-target` | `<name>`: suggest the mapped targeted check, if known. |
| `redacted-search` | `[--source <prepared-jsonl>]...`: optional, explicitly authorized local evidence only. Redaction is best-effort, not a privacy guarantee; do not discover or transmit transcripts. |
| `markers` | `[--source <prepared-jsonl>]...`: classify authorized intake and audit markers from explicitly authorized local files; conflicting statuses remain pending. |
| `inventory` | `<repo> <moves-json>`: read-only relocation inventory; scope and gaps are reported. |
| `classify` | `<repo> <base> <branch>`: read-only branch classification, not permission to delete. |
| `scan` | `<repo> <base> <tip>`: scan outgoing content; nonzero means findings or unresolved coverage. |
| `group` | `<items-json>`: group open items and flag review-only homes. |

These dispatch respectively to `scripts/playbooks.py`, `playbooks_close.py`, `playbooks_evidence.py` and `playbooks_lifecycle.py`; their exit codes and arguments pass through. Existing hooks are preserved; proposed post-checkout activation is manual and must not displace other hooks without separate authorization.
