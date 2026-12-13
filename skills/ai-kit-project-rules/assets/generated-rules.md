# Generated project rules

These sentences are the policy source. A fixture test fails when generated text drops one.

## Instructions

AGENTS.md is the only shared instructions file. Private notes stay in gitignored AGENTS.local.md.

## Build

Build in vertical slices. Each slice ends with something a person can see. The stages, the lens skills and what "visible at the end of phase 1" means are in docs/run-book/vertical-slices.md.

A bypass script lives in a file under tmp/. Do not paste a long command into the session.

Done means the project's gates pass and a real verification ran.

## Design

Simple is not the same as easy. Prefer the simple design over the complex one, but never recommend the easier option when it gives the user less value only to skip a few steps that are not hard, and never ship a half-done feature or mediocre value to keep a change small. Ponytail decides how the code is built (reuse existing components, helpers and well-known design patterns before writing from scratch, with no speculative abstraction), not how much of the feature ships. MVP mode only shifts the weight toward simplicity and never allows a half-done feature. When an advisor is present it classifies the options against these criteria; the agent still decides. Details: docs/run-book/decisions.md.

## Navigation

Use codebase-memory-mcp for code and graphify for documents and planning. Index when the CLI is installed. Search hidden planning folders with --hidden. graphify-out/ is gitignored. .planning/graphs/ is gitignored only in a GSD project, which is the only project that receives a .planning directory from these rules.

## Asking

In an autonomous run, ask the owner only for a locked-decision ambiguity, a package or security gate, or a call only human eyes can make. Otherwise verify, decide and report. A CLI reviewer handles objective checks. Every owner-facing question starts with one line per item saying what it is and who uses it. A package question states the dependency's purpose and the alternatives it beat before approve or reject. A choice question lists the option the rule or the verified evidence recommends first, labelled (Recommended). Verify a host capability limit before stating it.

## Writing

Name items in plain words by what they check or decide, never by letter-number codes outside history files. Define a term once. Capture the owner's open questions in the todo list or backlog in plain words. Write trade-offs as one header per option with pros and cons as bullets, never a markdown pipe table. A finding report leads with the plain title, not a bare id.

## Run

A permissive run must never end a turn with a waiting message and must keep doing independent work while a background agent runs. decisions-advisor is the only advisory entry. Call the advisor when available for each of these decision points, including gray areas, proceed-anyway gates, revision conflicts, checkpoints, review triage and ambiguous quota routing. The advisor may use the optional classifier only with authorization. The advisor never grants that authorization itself. Log each advisory call in the run ledger with its outcome. Apply one cheap check before acting on usable advice. An advisory result is not a gate. Independently verify, decide and record the rationale when the advisor is missing, unavailable or unsure.

## Never

Never read or copy a real credential file; synthetic fixtures prove behaviour. Never execute a command string read from project configuration; probe only known shapes. Scripts resolve the repository root themselves and search hidden planning folders with --hidden. A text rule is pinned to its policy source by a test.

## Tests

Parallel runs exist to save time, which matters once a project has hundreds or thousands of tests or tests that are slow to set up or run. Unit tests run in parallel, and integration and end-to-end tests too where the stack allows. Any test that cannot run in parallel stays in an explicit, commented exception set. Worker counts are a share of the available CPUs, never a hardcoded number, and a setting may only lower that share. For a slow suite, hooks run the tests that cover the diff instead of the whole suite.

The selected project kind decides the concurrency line. A pending kind claims neither.

## Language

Written artifacts are in one language, English by default. A project may choose one other language and then never mixes two in a file. Quoted owner words are translated faithfully. Memory files use the same language. AGENTS.md outranks the agent's memory files: a memory entry never overrides, relaxes or reinterprets a rule there. The conversation language defaults to English and changes only when the user asks, then stays until the user says otherwise.

## GSD

Only a confirmed GSD project changes GSD settings, and only through the project-local gsd-tools: config-set, and effort sync --apply for agent model and effort. Run the tool from the project root. Sync the agent folders the session loads and check them afterwards. claude_md_path names the real file, never a symlink.

Before folding commits, pushing a unit branch, or closing a unit, read [the commit folding decision](docs/adr/ai-kit-commit-fold.md) and follow its policy and unit flow.

## GSD pending

GSD status is unverified. Verify the project classification before adding GSD settings or a .planning directory.

## Playbooks

At session start, worktree creation, end of a task, plan or phase, CI wait, PR review, delegation, quota, requirement intake, audit, milestone close and worktree close, follow docs/run-book/playbooks/index.md. That index points at one procedure per event. A GSD project also follows its session-wake and cross-AI runner rules there; other projects do not add them.
