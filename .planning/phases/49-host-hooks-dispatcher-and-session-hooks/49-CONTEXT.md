# Phase 49: Host hooks, dispatcher and session hooks - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning
**Mode:** Owner offline. Decisions below are delegated from ROADMAP, REQUIREMENTS, the 2026-12-13 amendments, Phase 33, Phase 48 and the code named here. No host was invoked and no setting was written.

<domain>
## Phase Boundary

One installed dispatcher entry per already-wired host and event reads layered ai-kit settings when it fires. Switching a hook changes those settings only. Session advice names installed tools, install-relative docs and worktree state. The opt-in complex-command guard is the only path that may deny, and only through a fixture-proven adapter contract.

This phase delivers HOOK-02, HOOK-03 and HOOK-07, plus the two roadmap couplings: the folding reminder, the RULE-28 failed-check line and the RULE-29 leftover line. It does not deliver HOOK-01, HOOK-04, HOOK-05 or HOOK-06, and it does not mark those pending owner checks done.

A quota or usage figure recorded here is the personal verified cap only. No enterprise or API window is inferred. Network or VPN recovery runs only when the owner opts in. No such figure or recovery is in this phase's work.

</domain>

<decisions>
## Implementation Decisions

### Settings and the dispatcher

- **D-01:** Hook switches live only in the `[hooks]` table of ai-kit `config.toml`. Project `.aikit/config.toml` wins over `${XDG_CONFIG_HOME:-~/.config}/ai-kit/config.toml` per key. Missing files are empty. A malformed file fails open for the hook: the dispatcher uses built-in defaults and writes nothing. This is the Phase 33 D-03/D-22 contract. — **Reversibility:** costly — the keys become the installed hook contract.
- **D-02:** `tools/` keeps its own stdlib `tomllib` reader. It does not import `ai_kit_spec`. The copy follows the existing path and project-over-user rule, and a parity test covers the same absolute, relative, empty and whitespace `XDG_CONFIG_HOME` cases as `tests/test_config_dir_parity.py`. A project file whose real path leaves its `.aikit/` directory is ignored.
- **D-03:** The first keys are `enabled.<hook-id>`, boolean, defaulting to each registry row's `default`. Absent keys keep today's defaults: briefing, tool advisor and tool reminder on; decision probe, precompact and session wake off. The guard defaults off. Unknown keys are ignored.
- **D-04:** Toggling a hook, including the wizard hooks card, writes the layered ai-kit setting and does not rewrite Claude, Cursor, pi or opencode config. The one-time installer may still create the single dispatcher entry. A later toggle test compares host-config bytes before and after and then runs the dispatcher against the new settings.
- **D-05:** One thin dispatcher per host consumes the existing registry events. It does not add a host event that Phase 48 left unverified. Claude and Cursor use their existing Python entries. pi and opencode use their existing self-contained TypeScript shims, which call one shared stdlib core by argv with a timeout and fail open. Codex and Copilot get no dispatcher in this phase.

### Launch mode and advice

- **D-06:** Launch mode is reported, never inferred past the evidence. `AI_KIT_RUN_CONTEXT` set by ai-kit's own launcher to `direct`, `herdr`, `subagent` or `subprocess` wins. Else `HERDR_ENV=1` means herdr. Else a non-empty Claude `agent_id` or `agent_type` means subagent. Else `direct`. Any other value is `direct` and the line says the mode is unverified. `subprocess` without the env var is not claimed.
- **D-07:** An enabled advisory emits at most one line naming the playbook to load, through the host's existing context field (`additionalContext`, Cursor `additional_context`, or the shim's existing append). It never prints a `decision` field and exits 0. A missing playbook file still gets the one-line pointer; the dispatcher does not read or execute the playbook.
- **D-08:** Agentless events run nothing unless the command is on the opt-in `[hooks].agentless` list for that project. The list is exact argv prefixes resolved inside the checkout, with a timeout, no shell, and fail open. The default list is empty. Git hook wiring itself is out of this phase; the contract and its tests are in.
- **D-09:** The folding reminder fires on a commit or push tool call when the advisory hook is enabled. It says the fold runs without asking and names the Phase 47 playbook. It ships wherever the ai-kit hook is installed, not only in ai-kit's own repo.
- **D-10:** On a failed git hook, the advisory names the single existing Make target that re-runs that check. The target map is data in the dispatcher, limited to targets already named by RULE-28 (`test-unit`, `pyright`, and the other per-check targets the playbook already lists). It never says `make validate`. On session or subagent stop it names the RULE-29 leftover playbook. Both are advice, never a block.

### Session hooks

- **D-11:** Session start gives indexing advice only. It does not run `index_repository`, `graphify update`, a model, a host, or a network call. Phase 30's `post-checkout` hook remains the only indexing work. The line names `codebase-memory-mcp` or `graphify` only when that binary is on `PATH`.
- **D-12:** A linked worktree (`git rev-parse --git-dir` differs from `--git-common-dir`) or a checkout with no `.git` index marker gets one line saying which installed tool would index it. The line does not claim an index exists unless the existing codebase-memory database marker or `graphify-out/graph.json` is present. Git is invoked only for those two rev-parse queries, with a timeout, and a failure stays silent.
- **D-13:** Doc paths resolve from the hook file's own realpath, including a scratch `XDG_DATA_HOME/ai-kit` install. The path is in the model context as well as the user line. A user line over the existing 200-character cap drops only the `Usage:` suffix. The model context keeps the path, cut from the left with an ellipsis if needed, and never claims a path it could not resolve.
- **D-14:** Compaction metrics are two numbers when the host payload or the existing precompact state file actually carries them: window size and duration. A number derived from transcript bytes, a clock gap, or a missing field is prefixed `inferred:` or omitted. No personal quota cap is read or written.

### The complex-command guard

- **D-15:** The guard is off by default. When on, it matches the HOOK-07 shapes: a heredoc, a subshell or command substitution, a `cd`, or three or more segments joined by `&&`, `||`, `;` or `|`, or `>>` inside a chain. A single `cmd | head` and `a && b` pass. Thresholds live in `[hooks].guard`.
- **D-16:** Detection reuses `advisor_core._command_tokens` and `_command_words`. It does not add a second shell parser. The heredoc shortcut in that lexer stays: commands after a heredoc line are unseen until a live check says otherwise.
- **D-17:** The default action is `advise`. Phase 48's comparison says advice adds no owner wait and no rejection of its own, while deny adds one rejection and an enforced ask adds one owner wait. Those are documented mechanics, not measured counts. The owner has not picked another action, so the flow-stopping actions stay opt-in per `[hooks].guard.action`.
- **D-18:** `deny` and `ask` are emitted only by a host adapter whose decision contract is proven with a local fixture. Claude's documented `decision` field and Cursor's documented `permission`/`agent_message` pair are the only candidates, and both stay labeled documented-only until that fixture passes. pi and opencode have no verified deny/ask route: the guard falls back to `advise`, and `hooks status` says so. A deny message says why and names the four options: drop the `cd`, use absolute paths, write a script under `tmp/`, or split the call.
- **D-19:** The guard never reads a secret, a credential file, or a real host config. Tests use synthetic command strings and scratch `HOME`/`XDG_*` directories. An adapter that cannot encode the action emits advice and exits 0.

### the agent's Discretion

- File layout inside `tools/hooks/`, as long as each host keeps one dispatcher entry and the core stays stdlib.
- The exact one-line wording, as long as it names the playbook and stays inside the existing size caps.
- How the wizard writes the boolean, as long as the host-config bytes do not change.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase contract
- `.planning/ROADMAP.md` — Phase 49 goal, success criteria, couplings and the 2026-12-13 quota amendment.
- `.planning/REQUIREMENTS.md` — HOOK-02, HOOK-03, HOOK-07, RULE-28 and RULE-29.
- `.planning/phases/33-one-config-design/33-CONTEXT.md` — D-03 `[hooks]`, D-20 and D-22: tools copy the layered reader.
- `.planning/phases/48-host-hooks-spikes-and-status/48-SPIKE.md` — verified, documented-only and pending-owner facts. Pending rows are not evidence.
- `.planning/phases/48-host-hooks-spikes-and-status/48-VERIFICATION.md` — status wiring evidence; it does not prove a host fired.
- `.planning/todos/pending/2026-10-24-make-the-ai-kit-session-hooks-dynamic-worktree-indexing-advi.md` — indexing advice, install-relative docs and compact metrics. Phase 30 already indexes on checkout.

### Code
- `skills/ai-kit-spec-review/ai_kit_spec/config_io.py` — `cfg_layered_table` merges project over user. Do not import it from `tools/`.
- `tools/setup.py` — `HOOK_REGISTRY`, `wire_claude_rows`, `wire_hook_cursor`, `apply_hook_selection`.
- `tools/hooks/advisor_core.py` — command lexer and fail-open advice.
- `tools/hooks/detect.py` — installed-tool briefing and the 200-character user line.
- `tools/hooks/claude_session_start.py`, `tools/hooks/cursor_session_start.py`, `tools/hooks/claude_precompact.py` — existing context fields and fail-open exits.
- `tools/hooks/README.md` — current coverage table. New behavior updates this file.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `cfg_layered_table(cwd, env, "hooks")` is the behavior to copy, not a module to import.
- `advisor_core._command_tokens` and `_command_words` already split commands and stop at a heredoc line.
- `detect.compose_message` already names only installed curated tools and resolves the README from the hook realpath.
- `claude_session_start.emit` writes Claude context or `{}` and never a decision.

### Established Patterns
- Host adapters exit 0 with parseable JSON on every failure path.
- pi and opencode files are self-contained because the host links one file. They spawn `python3 -S` with argv and a hard timeout.
- Cursor user hooks stay at `$HOME/.cursor/hooks.json`. This phase does not move them.
- Status-line and hook JSON writes stay atomic. This phase avoids those writes on a toggle.

### Integration Points
- The registry remains the list of host entries setup may install once.
- The wizard hooks card calls `apply_hook_selection`; that path must learn the settings write.
- `hooks status` gains a documented-only guard fallback line. It still does not claim a host fired.

</code_context>

<specifics>
## Specific Ideas

No new product idea. The owner amendments are the quota boundary, the fold-without-asking reminder, and the RULE-28/RULE-29 advice lines.

</specifics>

<deferred>
## Deferred Ideas

- Live host firing, Cursor desktop prompts, pi briefing delivery, OpenCode child-session delivery, Codex trust and Copilot `.claude` firing. Pending in `48-SPIKE.md`.
- Measuring which command shapes stop each host. HOOK-06 stays Phase 48 until the owner runs the scratch corpus.
- A git `post-checkout` installer. Phase 30 owns indexing; this phase only advises.
- Codex and Copilot dispatcher entries.
- Any quota grid, wake arming, or limit capture. Phases 50 and 51.

</deferred>

---

*Phase: 49-host-hooks-dispatcher-and-session-hooks*
*Context gathered: 2026-12-13*
