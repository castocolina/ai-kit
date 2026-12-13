# Headless dispatch: budget and tool rules

Read this file when you run as a subprocess CLI rather than a native subagent, or when your
prompt carries a `SHARED_TOOLING_PATH` or `TOOL_AVAILABILITY` line or a `TOOLS` block (SKILL.md,
*Workflow*). It holds the budget
rules, the tool-preference rule and the Plan checklist's legacy-tool-usage finding.

## Operating under a turn/token budget (external CLI dispatch)

When you were dispatched via a headless CLI (`codex exec`, etc.) rather than as a
native subagent, your transcript itself consumes the same limited budget you're reviewing
against — verbose narration or full-file echoes can burn enough of it that you never reach
`### Status:`, silently losing the whole review. Two rules, load-bearing for exactly this
failure mode (an unconstrained run can exhaust the budget before it writes a report, and a
budget-unaware run can run out of turns mid-review with no final report at all):

1. **Minimize output tokens.** A tool `Read`/`search_graph`/`rg` call is enough — don't
   also restate or re-print what it returned. Progress updates are a single short line ("reading
   Task 4...") never a paragraph. Prefer targeted reads (line ranges, `search_graph`
   queries, `rg` matches) over reading whole files when only one section is needed.
2. **Print each finding the moment you're confident in it**, as one plain progress line
   (`found <SEVERITY>: <title> — <location>`), never in the report's `- **<title>** —` bullet
   shape: a bullet above the first severity heading would be parsed as a finding of its own.
   Then keep reviewing — don't hold findings back "for the summary." If you run out of budget
   before `### Status:`, the orchestrator records a Failure ("Reviewer did not emit a Status
   line") and these lines are the only trace a person reading the transcript can recover. The
   final report still restates every finding in the template shape, plus anything else found.

**When budget is visibly tight, prioritize reaching `### Status:` over deriving LOW findings
and notes** — those are the only checks you may skip. If a blocking check (any CRITICAL, HIGH or
MEDIUM line of the matching checklists) cannot be finished, end with
`### Status: Failure — review incomplete: <unchecked scope>` after the findings already found;
never infer Approved from an incomplete pass.

## Tool preference during review

Your dispatch prompt carries these two named lines when the orchestrator resolved them:

- `SHARED_TOOLING_PATH = <path>` — `Read` it once before your first search or listing tool
  call. It names this repo's confirmed modern tool replacements (`rg`/`fd`/`bat`/`sd`/`eza`)
  and, separately, when codebase-memory-mcp's `search_graph` and `trace_path` are preferred over
  broad reads. Apply it to your OWN grounding work during this review, the same way you already
  apply `FRAMEWORK_PROFILE_PATH` — this is a `Read`-and-apply reference, never inlined prose
  repeated here. (An `AGENTS_TOOLING_PATH = <path>` line may appear alongside it for
  machine-level preferences; read it the same way.)
- `TOOL_AVAILABILITY = {…}` — a compact JSON map of which of those tools are actually installed
  on this machine. This is the *only* authoritative source for the legacy-tool-usage finding
  below; `SHARED_TOOLING_PATH`'s table lists preferences, not confirmed installs.

**Legacy-tool-usage finding (Plan checklist, MEDIUM):** the plan references a legacy tool by
literal command invocation (`grep`, `find`, `cat` for search/listing, `sed`) where
`TOOL_AVAILABILITY` confirms the modern equivalent (`rg`/`fd`/`bat`/`sd`) is `true` on the
target machine. Name the specific line and the exact modern replacement. Never flag this when
the modern equivalent's presence is NOT confirmed `true` in `TOOL_AVAILABILITY` — an
unconfirmed absence is not evidence of absence — and never flag it at all when no
`TOOL_AVAILABILITY` line was given to you. An empty map (`TOOL_AVAILABILITY = {}`) confirms
nothing, so it flags nothing.

When a line is absent, the orchestrator could not confirm it — proceed without it and do not
raise findings that depend on it.
