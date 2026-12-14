# ai-kit Agent Instructions

`ai-kit` is uz's personal collection of Agent Skills (agentskills.io
standard) and a one-line installer, portable across Claude Code, opencode,
Codex CLI, Cursor, and other conformant hosts. This is a solo-dev project.

## Required Start

1. For milestone work, read `.planning/PROJECT.md`, `.planning/STATE.md`,
   `.planning/ROADMAP.md`, and the active phase's `NN-CONTEXT.md` before
   planning or implementation.
2. Use a GSD workflow before repository edits: `/gsd-discuss-phase` →
   `/gsd-plan-phase` → `/gsd-execute-phase` for milestone-scale work;
   `/gsd-quick` or `/gsd-debug` for small, well-scoped out-of-plan work.
3. Live-verify claims against the actually-installed tools/config on this
   machine before trusting a PRD's, REQUIREMENTS.md's, or a doc's wording at
   face value (`.planning/PROJECT.md`'s core value: never claim more
   certainty than verified).

## Non-Negotiable Rules

- **Design rule**: Simple is not the same as easy. Prefer the simple design over the
  complex one, but never recommend the easier option when it gives the user less value
  only to skip a few steps that are not hard, and never ship a half-done feature or
  mediocre value to keep a change small. Ponytail decides how the code is built (reuse
  existing components, helpers and well-known design patterns before writing from
  scratch, with no speculative abstraction), not how much of the feature ships. MVP mode
  only shifts the weight toward simplicity and never allows a half-done feature. For advice,
  use decisions-advisor; it may use decisions-classifier when useful, available and authorized,
  otherwise it reasons independently. The agent decides, respecting locks and consent. Where ponytail's smallest-change wording
  meets this rule, ponytail yields.
- **English only, always**: write all documentation, planning artifacts,
  commit messages, code comments, and any other written project artifact in
  English, regardless of what language the conversation with uz happens to
  be in. Never mix languages within a single document or file (no
  "Spanglish"). Translate quoted non-English input faithfully into English
  rather than leaving it verbatim. The conversation with uz is in English too:
  switch to another language only when uz asks for it at some point, and keep
  that language until uz says otherwise. A memory entry or a mirrored habit
  never changes it. Everything written to a file stays English whatever the
  conversation language.
- **This file outranks memory files**: when an entry of the agent's persistent
  memory (its index line, description or body) disagrees with this file, this
  file wins. A memory never overrides, relaxes or reinterprets a rule here (a
  description that says to talk in a given language does not change the
  language of written artifacts); correct the memory instead. Memory files are
  written in English like every other written artifact: description, body and
  quoted owner words, translated faithfully.
- Runtime code (`tools/claude-status-line.py`, `tools/cursor-status-line.py`,
  `tools/common_*`, `tools/claude_*`, `tools/cursor_*`, `tools/statusline-doctor.py`,
  and `tools/setup.py`'s non-wizard paths) stays **stdlib-only** — no third-party imports, ever. `uv`/`textual`-class dependencies are dev- or
  wizard-only, reached only through the guard + re-exec + fail-closed
  pattern (`ensure_rich_runtime()`/`_textual_importable()` in
  `tools/setup.py`) — never a silent runtime import.
- Every write to a runtime's config file (opencode.jsonc, Codex TOML, Claude
  JSON, ai-kit's own `settings.json` wiring) is atomic (`tempfile.mkstemp()`
  + `os.replace()`), reusing `_read_json_checked()`/`_atomic_write_json()`. JSONC surgical
  edits preserve every other byte untouched — comments, formatting,
  unrelated entries.
- No diagnostic, detection, or catalog result is presented with more
  certainty than its actual sourcing — reverse-engineered formats,
  informational-only settings, and inferred classifications are visibly
  flagged, never shown at the same confidence as officially documented
  behavior.
- Any new or materially updated `SKILL.md` passes the `skill-judge` review
  loop before being marked complete: no remaining critical or high-severity
  finding, or a grade of B or better on the skill's own percent bands (the
  `skill-judge` rubric defines the bands and the total, so this rule carries no
  absolute score), and no regression against the previous judged result of the
  same skill beyond the judge's run-to-run variation.
  A judge loop stops after three rounds per skill: its result is recorded as it
  stands, and an unmet bar goes to the owner. When a round leaves 3 or fewer
  findings of severity critical, important or high, counted together across the
  skill's judges, fix them in the skill's own files and continue: that fix needs no
  further judge round. Record the fix commit beside the round's record (a
  `fixes.md` in the round folder, committed with the fix), and note that the
  skill's digest is stale by design until its next loop. With more than 3 such
  findings, the three-round rule applies. A disputed finding counts as refuted
  only through a recorded run (the finding id, `path:line`, the command and its
  observed output), never through another judge round. Before each judge round,
  ping that round's judge lanes with `ai-kit-spec.py ping-lanes` on a judge lane
  file whose keys no roster uses (so nothing is replaced); a judge whose ping
  fails is not launched that round. SKILL.md describes
  behaviour; provenance and version history live in a trailing section or a
  reference, and version-specific text appears only as a conditional.
- Commit one coherent, buildable logical change (a logical commit) with its
  tests and documentation together. Let pre-commit hooks run; never use
  `--no-verify` to skip pre-commit checks or dodge a real failure. The one
  sanctioned exception: deliberately committing a failing test before
  turning it green (TDD red-green) is not "skipping the check" — the check
  still runs, the red state is intentional.
- Preserve unrelated dirty or untracked work. Never `git reset --hard`,
  `git clean -f`, `git checkout .`/`git restore .` without uz's explicit
  confirmation.
- Never hardcode an absolute path (a machine-specific filesystem path) in
  source, tests, or project assets — resolve a relative path against the
  repo root, or via a discovered/passed-in base path, instead.
- Fix a failing test or bug; no excuse-driven deflection ("flaky test",
  "unrelated tooling", "pre-existing issue") or silently redefining it as
  out of scope to dodge the work. When something genuinely is pre-existing
  or out of scope, say so explicitly to uz — don't quietly work around it.

## Architecture

- `ai-kit-project-rules` consolidates the six project-rule checkers, whole-repository audit and fold flow; see [the decision record](docs/adr/project-rules.md).
- ai-kit installs only its own skills, not third-party packages, plugins, or GSD.
- The `RUNTIMES` table in `skills/ai-kit-spec-review/ai_kit_spec/detection.py`
  is the single source of truth for runtime ids, binaries, host signals,
  listing, native selectors, the exec-formula mirror of the runner and the
  seed advice text (shown to the owner, never a refusal). `KNOWN_CLIS` derives
  from it. `detect_installed_clis()` (binary-on-PATH) and
  `detect_current_runtime()` (which CLI hosts *this* process) stay different
  questions — never conflate them.
- A reviewer or executor entry is a (runtime, model) pair, the session default
  (neither a runtime nor a model), or a trust-gated custom `command` entry
  (a command and no runtime). Native versus subprocess is decided per call by
  `ai_kit_spec/routing.py` and never stored. Every subprocess runs through the
  runner template via `ai_kit_spec/runner_dispatch.py`; a custom entry runs
  through the custom launcher on the same core. Legacy reviewer fields still
  load in memory, with a note naming the entry and the re-save command.
- `model-catalog.json` reserves the top-level key `_meta` for cache metadata such as
  `schema_version`; every other top-level key is a `provider/model` entry. Code that iterates
  the catalog must skip `_meta` (the sibling skills that read this file already skip non-model
  values, pinned by regression tests); writers go through
  `model_catalog.split_catalog_meta`/`join_catalog_meta`, and `merge_catalog_entry` rejects
  `_meta` as a model id.
- Status-line role modules use banner-delimited blocks and role-prefixed top-level functions.
  `tests/test_arch.py` enforces those conventions, dependency direction (common modules do not
  import either host family; host families do not import one another), allowed host imports, and
  the networking boundary in `cursor_quota.py` via AST checks. The same test scans Python
  under `tools/` and `skills/` for selected import, cross-skill path and layer violations,
  with exact allowlisted exceptions. Computed imports and runtime search paths remain unknown;
  the shared-primitive duplicate check is heuristic. Extend these rules, don't bypass them.
- Skills under `skills/` follow the Agent Skills open standard so they work
  unmodified across hosts — don't write one against Claude-Code-specific
  behavior unless there's genuinely no portable equivalent; flag the gap
  explicitly instead of silently degrading.
- Before reusing the `ensure_rich_runtime()` guard pattern for a new
  interactive feature, confirm its fail-closed path is exercised by more
  than a mock — a prior investigation found it lacks a genuinely-clean-
  container e2e test.

## Tools and Stack

- Dev/lint env is `uv`-managed, pinned via `uv.lock`
  (`pyproject.toml`'s `dev` group): `ruff~=0.14` (target `py312`,
  line-length 100, `select = [E, F, W, I, UP, B, SIM, RUF]` — the `RUF00x`
  ambiguous-unicode rules are ignored globally since the status line is
  intentionally unicode-rich UI), `pylint~=4.0` (`max-args=5`,
  `max-locals=15`, `max-branches=12`, `max-returns=6`, `max-statements=50`),
  `pyright~=1.1` (`basic` mode), `vulture~=2.14` (`min_confidence=80`),
  `pre-commit~=4.4`, `textual>=8.0,<9.0` (dev/wizard-only), `libcst>=1.5,<2` (dev-only: cst-refactor's behaviour tests in `unit-uv`).
- `tools/install.sh` and `tests/test_install.sh` are checked with
  `shellcheck` — fix findings, don't suppress without a documented reason.
- Don't add a new dev dependency without checking whether an existing
  stdlib-only or already-approved approach covers the need (e.g. the
  hand-rolled-JSONC-scanner precedent over a JSONC-parser dependency).
- uz's local shell may add modern CLI tools (`rg`, `bat`, `sd`, `fd`, `eza`) and `graphify` (knowledge-graph indexing; `graph.json` under `graphify-out/`) over the defaults; use them when present.

## Testing

- `make test` is the aggregate over four pyramid tiers, each a runner group:
  `test-unit` runs `unit` under system python3 plus `unit-uv` under uv;
  `test-integration` runs `integration`, the Textual app and PTY suites;
  `e2e-test` runs `e2e`, the real git worktrees, memory checks and real
  `node` runs against the checkout-local gsd-core, plus
  `bash tests/test_install.sh`; `arch-test` runs `arch`. Run `make test`
  before considering work done — the Python suite alone doesn't cover
  installer behavior (fetch, symlink, wiring).
- Every tier runs one subprocess per module, in parallel, through
  `tools/run_unittest_parallel.py --group <name>`, never a sequential
  `python3 -m unittest` list. A new `tests/test_*.py` joins the `unit` group
  automatically. A module that needs uv, a PTY or Textual run, or must stay
  out of `make validate` goes into the matching commented exception set in
  the runner; a module that cannot run in parallel goes into an explicit,
  commented exception set, never a silent sequential path.
  `tests/test_gate_scope.py` enforces this.
- Parallelism is a share of the available CPUs (`os.process_cpu_count()`,
  then the affinity mask, then `os.cpu_count()`), capped at 40%.
  `AI_KIT_TEST_CPU_SHARE` may lower the share, never raise it. Never
  hardcode a worker or core count.
- `make lint` — the shellcheck and py-compile hooks (pre-commit, all files),
  aggregated like `validate`. `make validate` — the commit and push hooks, run
  across all files via the per-hook single-tool targets (`ruff`, `pylint`,
  `pyright`, `vulture`, `shellcheck`, `py-compile`, `unittest`,
  `unittest-wizard`, `check-dogfood`). Ruff, py-compile, pyright and vulture cover
  `tools/`, `skills/` and `tests/`; pylint covers `tools/` and `skills/`.
  `security-scanner` and `duplicate-code` are informational-only Makefile
  targets, not wired into `validate`.
- Commit stage: the `staged-tests` hook (pre-commit, verbose) runs
  `tools/run_unittest_parallel.py --staged`, which runs only the modules that
  cover the staged files. The name index (`tools/staged_mapper.py`) is rebuilt on
  every commit; `python3 tools/staged_mapper.py --stats` shows its selectivity.
  A staged data file outside the unit folders (`.md`, `.json`, `.jsonc`, `.yaml`,
  `.yml`, `.toml`, `.txt`) selects only the modules whose code names it: a comment
  or docstring that names it selects nothing. Code files match anywhere.
  Unit and arch modules run under python3; the modules that need uv (unit-uv,
  integration, and the covering e2e modules within budget) run under uv after
  them. A covering e2e module over the 60 s commit budget
  (`COMMIT_E2E_BUDGET_SECS`), or with no recorded time (`E2E_RECORDED_SECS`), is
  not run at commit: the hook prints `staged: deferred to push` with its run-now
  command, and the pre-push `deferred-e2e` hook runs it. The full unit and arch
  groups run instead when a `SHARED_MACHINERY` file is staged, a tests/ helper or
  fixture covers two or more modules, a staged file that the test sources name
  has no covering module, or the mapper fails. Refresh `E2E_RECORDED_SECS` from
  the `=== <module>: ok in <s>` lines of `make e2e-test` when an e2e module's time
  changes. Known limit: a test that reaches files only through a glob (for example
  `skills/*/SKILL.md`) is not selected for them at commit; the push stage still
  runs it. A tool that another tool loads by path is selected only when the
  loader's test names it.
- Push stage: the pre-push hooks are `unittest` (unit and arch, under python3),
  `unittest-wizard` (unit-uv and integration, under uv), `pyright`, `vulture`,
  `check-dogfood` (the live-project check) and `deferred-e2e`. `deferred-e2e` runs
  the covering e2e modules the commit stage deferred. It narrows to the pushed
  range only when the proof holds: the push is the checked-out branch, pushed from
  its own checkout, and no other unpushed local branch or worktree HEAD holds a
  commit outside it. Local tags are left out of that check, so unpushed archive or
  backup tags do not force the slow path; a tag pushed by name, or with `--tags`
  beside the branch and pointing outside it, is not seen, so push such a tag on its
  own. Every other push (several refs, a branch other than the checkout, an
  unpushed side branch, no range, a mapper error) runs every over-budget e2e module,
  the worst case below. Like every push hook, the checks test the checkout, so push
  a branch from its own checkout to test that branch's code.
- Push timing: the 60 s target covers the two test hooks only, their subtotal,
  measured back to back by `python3 tools/time_prepush.py` at the default 40 %
  share. Before this phase they took 183.9 s (2026-11-03: 24 CPUs, 9 workers,
  one-minute load 1.86 at start); after this phase and the runner self-test split
  they took 55.4 s (2026-11-04: 24 CPUs, 9 and 5 workers, share 0.40, one-minute
  load 4.48 at start; unit and arch 34.4 s, wizard 21.0 s); after the test-time
  cuts, 30.7 s (2026-11-04: 9 and 7 workers, load 1.90; unit and arch 21.6 s,
  wizard 9.0 s); after the four slowest hook modules were split by test class and
  the runner started the slowest modules first, 45.4 s (2026-11-13: 24 CPUs, 9 and
  9 workers, load 1.37; unit and arch 27.5 s, wizard 17.9 s). The pyright (11.2 s),
  vulture (2.2 s), check-dogfood (8.1 s: its no-write guard runs the real gsd-tools
  tests and its judge records check rebuilds the staged-mapper index) and
  deferred-e2e (0.0 s, no push range; at that 2026-11-13 snapshot no e2e module
  was over the commit budget) times are recorded beside the subtotal, never inside
  the 60 s figure, with `push-worst` (all six pre-push hooks timed alone,
  deferred-e2e at its no-range worst case) as the historical worst-case whole push:
  67.0 s. In a 2026-12-13 paired run, `tests.test_ai_kit_gsd_curated_config_matrix`
  and `tests.test_ai_kit_gsd_curated_config_matrix_2` took 91.6 s and 73.0 s
  respectively (unittest reported 19 and 16 tests; one counted standalone Pi probe and nine
  Pi class cases were skipped; 91.69 s total).
  Both exceed the commit budget and share `tests/curated_config_matrix_cases.py`.
- Runner self-test shards: `cross-ai.mjs --self-test-list` prints every self-test
  case as `name<TAB>kind`, `logic` or `runtime` (a case that waits on or measures
  a real clock is `runtime`). `tests/cross_ai_selftest.py` deals each kind,
  longest first by the generated `tests/fixtures/cross_ai_selftest_secs.json`,
  into the `tests/test_cross_ai_selftest_<kind>_<i>_e2e.py` shard modules, so each
  fits the commit budget and a template change runs its shards at commit. Refresh
  that file with `python3 tests/cross_ai_selftest.py --record-times` on a quiet
  machine after adding or slowing a case.
- Isolation: every module runs behind a tripwire. A stub for each host CLI sits
  first on its PATH, and a real host call fails the module with a `tripwire:`
  block; host behaviour comes from `tests/host_fakes.py`. The stubs make
  `shutil.which` find every host inside a module, so a test that needs a host
  absent sets its own PATH. Every module also runs under a baseline env: no host
  signals or inherited git state, no host config, status-line, credential or
  backend-URL overrides, a temporary HOME with `AI_KIT_REFUSE_REAL_HOME=1`, and
  the caller's tool caches forwarded. The tripwire sees PATH lookups only; a host
  CLI called through an absolute path is not seen at run time, and the arch rule
  in `tests/test_arch.py` catches a test that names a host CLI as the program it
  spawns. No test reads the repo's `.planning/`: archived data lives under
  `tests/fixtures/archived/`, pinned by an arch rule with no exceptions.
- `make check-dogfood`: the live-project check. It verifies that the project's own
  cross-AI runner copy is a pristine render of the shipped template, and that the
  curated-config write flows leave the live `.planning/` config and runner files
  untouched. It also checks that every ROADMAP phase after 32 that names a SKILL.md cites
  JDG-04 in its success criteria, and that the judge records in `.planning/judge/` are valid
  and reproduce `REJUDGE.md` (`tools/judge_loop.py check`). It is the only reader of
  `.planning/`, part of `make validate`, and a
  pre-push hook.
- `make test-env-matrix`: the six-environment proof (SPEC R7). It runs `make test`
  in plain, host-session, no-host-cli, long-path (a checkout path of 200+
  characters), custom-tmpdir (a TMPDIR with a space inside a repo) and outside-git
  (started from outside any repository) environments, one after another, for about
  six `make test` durations (about 45 minutes here). Each environment is compared
  module by module with the plain run, which must itself be green with one report
  per module. It is not part of `make test`, `validate` or any hook; run it when
  test infrastructure changes. Because the runner baseline already strips host
  signals, stubs host CLIs and fixes the cwd, the host-session, no-host-cli and
  outside-git environments mainly check make, uv and `tests/test_install.sh`; the
  long-path and custom-tmpdir environments carry most of the module-level evidence.
  The long-path clone has no `.planning/`, so a test that still reads it shows as a
  difference there.
- `tests/*` gets a lighter ruff bar than runtime code (idiomatic test
  patterns are fine there even where they'd fail elsewhere).
- `tests/test_arch.py` is a structural-fitness test (parses source with
  `ast`, no import/execution). Its `TestArchNonVacuity` class proves each
  rule actually catches the violation it claims to — don't add a structural
  rule without a non-vacuity counterpart.
- Never use uz's real config files (`~/.claude/settings.json`,
  `~/.cursor/...`, `~/.config/opencode/...`) as a test fixture — use
  temporary directories and synthetic content.
- For UI/wizard changes, actually run `tools/wizard_app.py` under `uv run`
  before reporting done — type checking and unit tests verify code
  correctness, not feature correctness.
- Kill/stop any ephemeral process or window spawned for e2e verification (a
  dev server, a spawned terminal, a background listener) once verification
  is done — never leave it orphaned after the task ends.
- Don't run `make validate` before each commit or push: the hooks run the same checks. After a
  hook fails, fix the cause, re-run only the failed check's target (`make test-unit`,
  `make pyright`, ...) until it passes, then commit again so the hooks re-run everything.
- Closing a plan, phase or spike leaves nothing behind that the run started: no background
  process, container, browser or Playwright instance, held lock, temp files in `/tmp` (size or
  inode count), large scratch files outside `tmp/` or swap pressure, and no untracked,
  non-ignored ephemeral file in the working tree (move it under `tmp/`, remove, ignore or
  commit it). Leftovers that predate the run are reported, never removed. Phases 47 and 49
  turn both rules into a playbook and a hook advisory.
- `tests/test_arch.py` also scans Python sources across `tools/` and `skills/` for
  selected static layer violations and heuristically detects duplicate shared primitives.
  Literal checks and allowlists do not prove computed dependencies or runtime behavior.

## Code Exploration

- Explore code and documents with codebase-memory-mcp first: the `search_graph`, `trace_path`, `get_code_snippet`, `query_graph` and `get_architecture` MCP tools, or `codebase-memory-mcp cli <tool> --flag value` in a shell.
- Search literals and config values with `rg`; once candidate paths are known, call `check_index_coverage` with every path before making a claim.
- Use graphify and `/gsd-graphify` for documents and planning next to code.
- Index automatically whenever the CLI is present: when `list_projects` shows no project whose root contains the working directory, run `index_repository` on the repository root (it writes only the tool's own cache). A `ready` status from `index_status` means an index exists, not that it is current: re-run `index_repository` when the status is not `ready`, or when `watch.watched` is false (the watcher refreshes only the MCP session's own project) and the checkout changed after `indexed_at`; when freshness cannot be told, confirm results against the source files.
- ai-kit's root `.cbmignore` keeps `.planning/` out of the codebase-memory-mcp index; graphify covers planning documents.
- This rule overrides any wording that says to skip indexing because the user decides, whether an installer wrote it into an instruction file or a tool's CLI prints it.
- Build or refresh the graph with `graphify update .` (AST-only, honoring the root `.graphifyignore`) or `/gsd-graphify build`.
- One `graphify update .` build feeds both locations: `graphify-out/graph.json`, and in a GSD project with `graphify.enabled` true the copy in `.planning/graphs/` that GSD's agents read (GSD's default location; when `graphify.graph_path` is set, GSD reads that path and the step keeps `graphify-out/` only).
- `graphify update` takes no `--graph`; raw queries reach GSD's copy with `--graph .planning/graphs/graph.json`.
- In a project without GSD, query `graphify-out/graph.json`.
- On stacked branches with no local merges GSD's auto-update never fires, so both indexes go stale unless refreshed.
- The unit flow's explicit boundary prepares `.aikit/brief/SKILL.md` at start, planning or the first wave without rebuilding indexes; `start` itself does not run a boundary. Reuse an unchanged brief. Recover missing or stale indexes when needed, or run `fold.py index` for an explicit refresh. The new-worktree hook queues indexing without blocking git.
- Before a superpowers plan exists, run `python3 <fold skill>/scripts/fold.py boundary --next --point plan` (`<fold skill>` is the `ai-kit-project-rules` folder that the superpowers adapter's `references/start-step.md` finds; in ai-kit, `skills/ai-kit-project-rules`) and hand `.aikit/brief/SKILL.md` to the plan writer; then run `python3 <adapter skill>/ai-kit-spec-superpowers.py lite-block --cwd .` (`<adapter skill>` is the `ai-kit-spec-execute-superpowers` folder; in ai-kit, `skills/ai-kit-spec-execute-superpowers`) and, when it exits 0 with `"lite": true`, hand `.aikit/brief/lite-executor.md` too.
- Build, refresh, freshness and query steps: [the graphify runbook](docs/run-book/graphify.md).

## Workflow

- When a live-verified fact contradicts `REQUIREMENTS.md`/`ROADMAP.md`
  wording, amend those files formally (not just the phase's own
  `CONTEXT.md`) — downstream researcher/planner agents trust them as the
  source of truth for phase boundaries.
- Genuinely unresolved factual questions get routed to the
  `gsd-phase-researcher` as explicit open questions, never answered by
  invented/guessed content.
- A proposal outside a phase's literal requirement scope gets a real
  feasibility check against the already-confirmed architecture before being
  deferred — don't reflexively push it to the backlog.
- An idea that's genuinely out of scope goes to the GSD backlog
  (`.planning/ROADMAP.md` §Backlog) with a real goal statement, not silently
  dropped.
- Review `git status`/`git diff` after a broad `git add` before committing;
  double-check file contents (not just filenames) for anything that might
  be a secret.
- Every implementation plan must be written so a cross-AI reviewer can
  review it (cross-AI review / plan-review convergence), a cheap cross-AI
  model can execute it (cheap model execution), and every generated command
  is path-agnostic and portable — never a machine-specific absolute path
  baked into a plan.
- Before closing out a plan or PR, fold its commits by the one folding policy,
  `skills/ai-kit-project-rules/references/folding-policy.md` (one buildable commit
  per logical feature; this compaction covers the whole plan's history, and the
  per-commit rule in Non-Negotiable Rules above still applies to each folded
  commit). Fold before every push without asking for confirmation.
- Ship a finished unit in this order: gates green on the unit branch; an
  installer dry run and the new hooks against a scratch HOME; then the main
  checkout on the unit branch's tip for the install and a live re-check, all
  before verification is marked passed (so the orchestrator's
  `ai-kit-fold ready` runs after them); local `main` moves only when the
  stacked PRs merge, through the owner-started `fold.py merge-chain`.
- Update READMEs and other nested docs (submodule READMEs, diagrams,
  docstrings) after any significant feature change — stale docs are a
  defect, not a follow-up.
- On gray-area or genuinely new/unfamiliar technical topics, verify before
  trusting potentially-stale training data — treat it as stale knowledge
  until confirmed against current external resources (docs, changelogs).
  This is distinct from Required Start #3's live-verify rule: that one
  covers this machine's installed tools/config, this one covers
  external/web currency.
- For genuinely new or unfamiliar technical territory, follow theory →
  hypothesis → spike (`/gsd-spike`) before writing a plan — never plan
  directly on untested assumptions about how something behaves.
- Before closing out a plan, leave no unexplained dangling
  uncommitted/untracked files in the working tree — fold them into a
  commit, add them to `.gitignore`, or ask uz explicitly. This is narrower
  than "preserve unrelated dirty work" in Non-Negotiable Rules above: that
  rule protects work that predates your task from destruction; this one
  stops your own task from leaving its own mess behind.
- Ephemeral scratch files or throwaway scripts with no lasting project
  value go under `./tmp/` (already gitignored) — never scattered loose
  through the repo tree.
- Keep commit messages, plan docs, and summaries concise — no excess
  documentation, no narrative padding: state what was done and why, and
  skip narrating rejected alternatives unless the rejection itself carries a
  load-bearing lesson (e.g. "tried X, breaks because Y" is worth keeping;
  "considered X, went with Y" with no Y-specific reason is not).

## Commands

- `uv sync` — provision the uv-managed dev/lint venv only (no hook install)
- `make dev` — `uv sync` plus install the pre-commit hooks
- `make setup-env` — compatibility alias for `make setup-dev`
- `make setup-dev` — `uv sync`, each missing flow tool (graphify, pre-commit, gh, gh-stack; codebase-memory-mcp is checked and its own install command printed) and the pre-commit hooks (including `post-checkout`), each through a guarded step that reports a failure with its manual command and still exits 0
- `make test` — aggregate of `test-unit`, `test-integration`, `e2e-test`, `arch-test`
- `make test-unit` / `test-integration` / `e2e-test` / `arch-test` — individual pyramid tiers
- `make lint` — shellcheck + py-compile hooks (pre-commit, all files)
- `make validate` — the commit and push hooks, all files (via per-hook targets)
- `make check-dogfood` — the live-project check (dogfood runner copy, curated-config guards, JDG-04 citations, judge records); also a pre-push hook
- `make test-env-matrix` — the six-environment proof (about six `make test` durations); not part of `make test`, `validate` or any hook
- `make check-format` — advisory formatting check for `tools/`, `skills/` and `tests/`; not wired into validate
- `make format` — `ruff format .` (dev-only, mutates files, not wired into validate)
- `make security-scanner` / `make duplicate-code` — informational/non-gating checks, not wired into `validate`
- `make doctor` / `make check` — installer diagnostics

<!-- ai-kit:generated sha256=7ba586cee94c3464f3916bddb4e608de0d02b89e27b071d279f4b4ee894e6a8e -->
AGENTS.md is the only shared instructions file. Private notes stay in gitignored AGENTS.local.md.

Build in vertical slices. Each slice ends with something a person can see. The stages, the lens skills and what "visible at the end of phase 1" means are in docs/run-book/vertical-slices.md.

A bypass script lives in a file under tmp/. Do not paste a long command into the session.

Done means the project's gates pass and a real verification ran.

Simple is not the same as easy. Prefer the simple design over the complex one, but never recommend the easier option when it gives the user less value only to skip a few steps that are not hard, and never ship a half-done feature or mediocre value to keep a change small. Ponytail decides how the code is built (reuse existing components, helpers and well-known design patterns before writing from scratch, with no speculative abstraction), not how much of the feature ships. MVP mode only shifts the weight toward simplicity and never allows a half-done feature. When an advisor is present it classifies the options against these criteria; the agent still decides. Details: docs/run-book/decisions.md.

Use codebase-memory-mcp for code and graphify for documents and planning. Index when the CLI is installed. Search hidden planning folders with --hidden. graphify-out/ is gitignored. .planning/graphs/ is gitignored only in a GSD project, which is the only project that receives a .planning directory from these rules.

Confirmed tools: codebase-memory-mcp, graphify.

In an autonomous run, ask the owner only for a locked-decision ambiguity, a package or security gate, or a call only human eyes can make. Otherwise verify, decide and report. Every owner-facing question starts with one line per item saying what it is and who uses it. A package question states the dependency's purpose and the alternatives it beat before approve or reject. A choice question lists the option the rule or the verified evidence recommends first, labelled (Recommended). Verify a host capability limit before stating it.

Name items in plain words by what they check or decide, never by letter-number codes outside history files. Define a term once. Write trade-offs as one header per option with pros and cons, never a markdown pipe table. A finding report leads with the plain title, not a bare id.

A permissive run must never end a turn with a waiting message and must keep doing independent work while a background agent runs. decisions-advisor is the only advisory entry. An advisory result is not a gate: verify, decide and record the rationale, including when the advisor is missing, unavailable or unsure.

Never read or copy a real credential file; synthetic fixtures prove behaviour. Never execute a command string read from project configuration; probe only known shapes. Scripts resolve the repository root themselves and search hidden planning folders with --hidden. A text rule is pinned to its policy source by a test.

Parallel runs exist to save time, which matters once a project has hundreds or thousands of tests or tests that are slow to set up or run. Unit tests run in parallel, and integration and end-to-end tests too where the stack allows. Any test that cannot run in parallel stays in an explicit, commented exception set. Worker counts are a share of the available CPUs, never a hardcoded number, and a setting may only lower that share. For a slow suite, hooks run the tests that cover the diff instead of the whole suite.

The selected project kind decides the concurrency line. A pending kind claims neither.

This is a single-user project: concurrency tests on shared state are optional.

Written artifacts are in one language, English by default. A project may choose one other language and then never mixes two in a file. Quoted owner words are translated faithfully. Memory files use the same language. AGENTS.md outranks the agent's memory files: a memory entry never overrides, relaxes or reinterprets a rule there. The conversation language defaults to English and changes only when the user asks, then stays until the user says otherwise.

The project's artifact language is English.

Only a confirmed GSD project changes GSD settings, and only through the project-local gsd-tools: config-set, and effort sync --apply for agent model and effort. Run the tool from the project root. Sync the agent folders the session loads and check them afterwards. claude_md_path names the real file, never a symlink.

Before folding commits, pushing a unit branch, or closing a unit, read [the commit folding decision](docs/adr/ai-kit-commit-fold.md) and follow its policy and unit flow.

At session start, worktree creation, end of a task, plan or phase, CI wait, PR review, delegation, quota, requirement intake, audit, milestone close and worktree close, follow docs/run-book/playbooks/index.md. That index points at one procedure per event. A GSD project also follows its session-wake and cross-AI runner rules there; other projects do not add them.
<!-- /ai-kit:generated -->
