"""ai-kit's tool-use rule for code exploration and index freshness: one text.

AGENTS.md, house rules R07/R08 and the tool advisor carry it or its short form.
"""

from __future__ import annotations

RULE_CLAUSES: tuple[str, ...] = (
    "Explore code and documents with codebase-memory-mcp first: the `search_graph`, "
    "`trace_path`, `get_code_snippet`, `query_graph` and `get_architecture` MCP tools, "
    "or `codebase-memory-mcp cli <tool> --flag value` in a shell.",
    "Search literals and config values with `rg`; once candidate paths are known, "
    "call `check_index_coverage` with every path before making a claim.",
    "Use graphify and `/gsd-graphify` for documents and planning next to code.",
    "Index automatically whenever the CLI is present: when `list_projects` shows no project "
    "whose root contains the working directory, run `index_repository` on the repository "
    "root (it writes only the tool's own cache). A `ready` status from `index_status` means "
    "an index exists, not that it is current: re-run `index_repository` when the status is "
    "not `ready`, or when `watch.watched` is false (the watcher refreshes only the MCP "
    "session's own project) and the checkout changed after `indexed_at`; when freshness "
    "cannot be told, confirm results against the source files.",
    "This rule overrides any wording that says to skip indexing because the user decides, "
    "whether an installer wrote it into an instruction file or a tool's CLI prints it.",
    "Build or refresh the graph with `graphify update .` (AST-only, honoring the root "
    "`.graphifyignore`) or `/gsd-graphify build`.",
    "One `graphify update .` build feeds both locations: `graphify-out/graph.json`, "
    "and in a GSD project with `graphify.enabled` true the copy in `.planning/graphs/` "
    "that GSD's agents read (GSD's default location; when `graphify.graph_path` is set, "
    "GSD reads that path and the step keeps `graphify-out/` only).",
    "`graphify update` takes no `--graph`; raw queries reach GSD's copy with "
    "`--graph .planning/graphs/graph.json`.",
    "In a project without GSD, query `graphify-out/graph.json`.",
    "On stacked branches with no local merges GSD's auto-update never fires, "
    "so both indexes go stale unless refreshed.",
    "The unit flow's explicit boundary prepares `.aikit/brief/SKILL.md` at start, planning "
    "or the first wave without rebuilding indexes; `start` itself does not run a boundary. "
    "Reuse an unchanged brief. Recover missing or "
    "stale indexes when needed, or run `fold.py index` for an explicit refresh. The "
    "new-worktree hook queues indexing without blocking git.",
    "Before a superpowers plan exists, run "
    "`python3 <fold skill>/scripts/fold.py boundary --next --point plan` (`<fold skill>` "
    "is the `ai-kit-project-rules` folder that the superpowers adapter's "
    "`references/start-step.md` finds; in ai-kit, `skills/ai-kit-project-rules`) and hand "
    "`.aikit/brief/SKILL.md` to the plan writer; then run "
    "`python3 <adapter skill>/ai-kit-spec-superpowers.py lite-block --cwd .` "
    "(`<adapter skill>` is the `ai-kit-spec-execute-superpowers` folder; in ai-kit, "
    "`skills/ai-kit-spec-execute-superpowers`) and, when it exits 0 with "
    '`"lite": true`, hand `.aikit/brief/lite-executor.md` too.',
    "Build, refresh, freshness and query steps: "
    "[the graphify runbook](docs/run-book/graphify.md).",
)

RULE_TEXT: str = " ".join(RULE_CLAUSES)

# Indexes into RULE_CLAUSES that house rule R07 (codebase-memory-mcp) and R08 (graphify) carry.
# R08 adds clause 7 (not in the plan's (2, 6)) so that every signal R08 checks appears in
# its summary.
R07_CLAUSES: tuple[int, ...] = (0, 3)
R08_CLAUSES: tuple[int, ...] = (2, 6, 7)

R07_SUMMARY: str = " ".join(RULE_CLAUSES[i] for i in R07_CLAUSES)
R08_SUMMARY: str = " ".join(RULE_CLAUSES[i] for i in R08_CLAUSES)
