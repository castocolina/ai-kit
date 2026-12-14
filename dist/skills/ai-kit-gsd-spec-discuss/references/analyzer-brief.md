# Analyzer brief template

Read before spawning `gsd-assumptions-analyzer` (or running the analysis inline). Start from the
spawn prompt in `discuss-phase-assumptions.md` (its `deep_codebase_analysis` step) and add the
blocks below. Fill every `<...>`; delete a block only where its condition says so.

```text
Phase <N>: <name>. Goal: <ROADMAP goal>.

Locked WHAT: <path to NN-SPEC.md>. Read it first; do not re-decide its requirements. If a live
fact contradicts it, report the contradiction with evidence instead of working around it.

Locked HOW (keep verbatim; only propose dated amendments): <list of D-ids and one-line
summaries from the existing NN-CONTEXT.md, or "none">.

Earlier phases' decisions that constrain this one: <D-ids from prior CONTEXT files>.

Quality rule: <mvp inactive: "The best design wins over the smallest diff; least-code findings
decide how code is written, not which design wins." | mvp active: "Prefer the simpler design as
long as it does not lower what reaches the product's user.">

Live-verify claims: installed versions, real config keys, real CLI output — in a scratch dir
under <tmp path>, never in the user's real config dirs. Never print a secret or key value.

<CODE INDEX BLOCK — include only when `command -v codebase-memory-mcp` succeeds>
codebase-memory-mcp is installed. Before exploring code, find this checkout's project with
`list_projects` (the one whose root_path is the repo or worktree path); when none covers it, run
`index_repository` on that path (it writes only the tool's own cache). Then use `search_graph`,
`trace_path` and `get_code_snippet` (the MCP tools, or `codebase-memory-mcp cli <tool> --flag value`)
before grep/read loops, and call `check_index_coverage` for every path you cite. A git worktree is
its own project: query the worktree's root, not the main checkout's.
</CODE INDEX BLOCK>

<COUPLING BLOCK — include only when this analyzer runs in the background beside other work,
which may only happen after this phase's spec step has finished (its SPEC is committed and
current)>
This runs after the phase's SPEC was committed, while other in-range work proceeds. The checkout
holds another phase's unit: read this phase's planning documents with
`git -C <REPO> show <this phase's unit branch>:<path>` (the Locked WHAT above included), never
by switching branches. Known coupling: <what other in-range work may affect this phase, or
"none known">. Report any dependency on other phases' open items explicitly.
</COUPLING BLOCK>

Output, per area: the standard Assumption / Why this way / If wrong / Confidence fields, plus
for every Likely or Unclear item:
- Alternatives: 2–3, with the best one and the easy one marked;
- Jev question: one standalone, summary-only question with neutral option descriptions and a
  non-empty context line (no code, no file contents, no secrets).
Do NOT call jev or decisions-advisor yourself: the orchestrator asks decisions-advisor and logs
the advice, even when `decisions-advisor` is among your agent skills.
End with "Needs External Research" (open factual questions only, never guesses) and one line
on what you skipped.
```

Why each block exists:
- **Locked WHAT/HOW** — the assumptions workflow reads the SPEC (`check_spec`) and, when updating,
  the existing CONTEXT; the brief carries those locked requirements forward and passes the locked
  HOW decisions explicitly, with their ids, so the analyzer does not re-litigate settled scope.
- **Quality rule** — analyzers default to the smallest diff.
- **Code index** — querying the main checkout's project from a worktree silently describes another branch.
- **No advice calls** — the orchestrator owns advice and the log. A wired
  `decisions-advisor` skill does not change this. The same prohibition covers
  `gsd-advisor-researcher`: SKILL.md §2 names the one sentence added to the advisor's spawn
  prompt.
