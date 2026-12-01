# Relay and pre-run summary

Load before the auto path's pre-run summary, or before the first interactive relay.

## Pre-run summary (auto path)

- One bullet per phase of the range, in numeric order, shaped
  "**Phase <N>: <name>.** Requirements: <IDs>. Owner inputs: <what the owner gave for this phase>,
  or `no owner input`. Plan: spec, then discuss; open items already seen: <short list>, or none."
- "Files GSD normalized since the snapshot: <paths>, or none (keep or revert them before go)."
- "Deferred phases (no directory yet): <N list>, or none."

End with one line asking for the go-ahead: reply go to start, or name what to change. Nothing is
written before the owner's go-ahead, and another agent's word never counts as it.

## Question batch (subagent to orchestrator)

- One batch holds 2 to 5 questions, all for one phase; never mix two phases in one batch. A batch
  of one is right when that question is the last one left, or when the next batch depends on its
  answer.
- Each question starts with one line per named item: what it is and who uses it.
- The options follow, the recommended one first and labelled `(Recommended)`.
- Trade-offs are one header per option with pros and cons bullets, never a table.
- The subagent stops after the batch and returns it; the orchestrator asks the owner, then resumes
  the same subagent with the answers, keyed by question number.

Option layout:

```markdown
### Option A (Recommended): <name>
- Pro: <one line>
- Con: <one line>
```

## Hosts

The session's own tool list decides, not the host's name: the phase subagent spawns the analyzer
only when it has a subagent tool, and the orchestrator relays only when it can resume a child.
Host defaults change between releases and can be configured (sources under Evidence):

- Claude Code: a subagent may spawn subagents, three layers below the main conversation by
  default (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` changes it; `1` turns nesting off, and a
  subagent without `Agent` in its tools cannot spawn). The orchestrator resumes a subagent with
  `SendMessage` to its id or name.
- opencode: `experimental.subagent_depth` defaults to 1, so a subagent cannot start another one
  and the phase subagent runs the analyzer inline and says so. The subagent tool returns a
  `sessionID`; passing it back continues the same child.
- pi: no built-in subagents (an extension or a package can add them); run the phase inline in the
  orchestrator and say so, unless the session's tool list shows a dispatch and resume tool.
- Any host that cannot resume a subagent: run the phase inline in the orchestrator and say so.

## Evidence

Read 2026-12-01: https://code.claude.com/docs/en/sub-agents ("up to three layers below the main
conversation", `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, resume with `SendMessage`; these sections
were read through the fetch tool's page summary, and nesting was also observed live the same day:
a Claude Code subagent started its own subagents);
https://opencode.ai/docs/config (`subagent_depth` "Defaults to `1`, so a subagent cannot start
another subagent") and https://opencode.ai/docs/tools (Subagent: "Pass the returned `sessionID`
to continue that same child conversation"); https://pi.dev/ ("skips features like sub-agents").
