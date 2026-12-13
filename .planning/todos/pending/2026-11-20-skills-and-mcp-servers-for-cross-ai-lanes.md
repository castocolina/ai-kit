---
created: 2026-11-20T04:56:00.000Z
title: Hand skills and MCP servers to cross-AI review and execute lanes by name, path or prose
area: tooling
severity: major
files:
  - skills/ai-kit-spec-review/references/cross-ai.mjs
  - skills/ai-kit-spec-review/ai_kit_spec/tooling_guidance.py
  - skills/ai-kit-spec-review/ai_kit_spec/reviewer_dispatch.py
  - skills/ai-kit-spec-review/ai_kit_spec/execute_dispatch.py
---

## Problem

Two owner requests during the 2026-11-19 autonomous run (translated), one gap in the Phase 37 and Phase 39 specs.

1. Skills for lanes. Tell the runner (cross-ai.mjs) which skills a lane may use, for execution (agentic editing) and
   for review, chosen by task kind (frontend, backend, review, exec). Discover first which known skills exist on each
   runtime (pi, opencode, copilot, cursor, codex; claude as the caller). Pass the NAME where the lane's runtime can load
   the skill, else the PATH, else the full PROSE as a system-prompt-style block, so the lane can do its work.
2. MCP servers for lanes. Consider enabling useful MCP servers for review and execution when needed.

Where it stands (read in ROADMAP, REQUIREMENTS and the 39 SPEC on 2026-11-19):
- REV-03 (Phase 39) covers lens skills for REVIEWERS only: by path in the prompt guidance, inlined when the host cannot
  load by path (Claude built-ins; pi `--skill` is the one verified path form). REV-05 (Phase 39) is the role-keyed table of
  skills present on each host, shared by review, execute and curated-config. REV-04 (Phase 39) is the capability block
  computed by the runner from the final argv. Nothing gives EXECUTE lanes a skill block, nothing chooses name, path or
  prose per runtime and task kind, and nothing ENABLES an MCP server for a lane (REV-05 lists them by name only).
- Live facts from each host's own `--help` on 2026-11-19 (claude 2.1.328, codex 0.170.0, opencode 2.3.2, pi 1.5.2,
  copilot 1.0.112, cursor-agent 2026.11.13): claude `--mcp-config` and `--strict-mcp-config`; copilot
  `--additional-mcp-config <json>` and the GitHub MCP tool flags; pi `--no-mcp` and `--skill <path>`, servers from its own
  config; cursor-agent `--approve-mcps` only; codex and opencode only an `mcp` management subcommand (a per-call
  override form is unverified).

## Solution

TBD. Amend Phase 39 (REV-03 and REV-05 text, its SPEC and CONTEXT) to cover execute lanes and three delivery modes
(name, path, prose; prose is subject to the context-window refusal), chosen from the role-keyed table and the task
kind, and to enable MCP servers per lane only for the task kind that needs them (a browser or docs server for a frontend
task, codebase-memory-mcp for code exploration), read-only by default, never editing the user's real host config (use the
per-call form or a run-scoped scratch config; where a host has only a config file, report the server as ignored with the
reason), never printing server arguments or secrets, and naming only what was actually enabled in the capability block.
Amend Phase 37 (the runner side): a recorded per-host form for loading a skill or an MCP server, with source labels and
host version, printed as applied, ignored or unknown like the other settings. Apply as dated amendments when units 37
and 39 are reached.

Severity is the orchestrator's suggestion from an unattended run; confirm it at triage.

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY (the runner forms are Phase 37, before 39; discovery, delivery and the code-index MCP pick are Phase 39)
Items:
1. Discover which skills exist on each runtime -- HOLDS -- evidence: skills/ai-kit-spec-review/ai_kit_spec/skill_table.py:16-30
   (closed role list), :245 `scan`, :428 `mcp_names`; phase 39 (6679707, 39-04).
2. Deliver a skill by NAME, else PATH, else PROSE per runtime -- HOLDS -- evidence: cross-ai.mjs:41-43 (`--skill-path`,
   `--skill-name`, `--mcp-config`); 39-SPEC.md:114-124 (forms name/path/prose with `applied form=` report lines); lens
   selection and byte budget lens_delivery.py:73-98 and capability_block.py:634-691; runner forms phase 37, selection phase 39
   (fdc2741, e6af142).
3. Skills for EXECUTE lanes too -- HOLDS (partly: same review-lens set) -- evidence: execute_dispatch.py:101-105 calls
   `compose_for_lane` with no `lens_role`, so the default `review_lens` (capability_block.py:418, :582) gives execute lanes the
   review lenses plus `ui_lens` for UI paths (lens_delivery.py:73-77) and the capability block; phase 39 (e6af142).
4. Choose skills by task kind (frontend, backend, review, exec) -- OPEN -- evidence: the closed roles at skill_table.py:16-30
   include no execute or task-kind role; the only switch is the UI file-extension rule (lens_delivery.py:20,76-77). Task labels
   frontend/backend exist only for jev's executor pick (executor_pick.py:14), not for skill choice.
5. Enable useful MCP servers per lane, read-only, run-scoped, never editing host config, naming only what was enabled -- HOLDS
   for the code-index server only -- evidence: lens_delivery.py:40-70 (`mcp_pick` keeps role `code_index` only; mode 0600 file),
   capability_block.py:587-600 (private run dir, removed on failure); 39-CONTEXT.md:254-261 (D-21); phase 39 (fdc2741).
6. Enable a browser or docs MCP server for a frontend task -- OPEN -- evidence: lens_delivery.py:51 (`if role != "code_index":
   continue`); 39-SPEC.md:223 "No other task kind or server role enables a server in this phase".
7. Runner side: per-host form for a skill or MCP server, printed applied, ignored or unknown with source and version -- HOLDS --
   evidence: cross-ai.mjs:1904 (claude `--mcp-config` row with verified label, version and date); 39-SPEC.md:120-124 (`setting
   skill=... applied form=...` / `ignored reason=`; `--mcp-config` applied on claude and copilot, ignored on pi); phase 37.
Note: 39-CONTEXT.md:248-250 (D-20) says no pending todo was folded into Phase 39; this todo was not cited there, the work
landed through 37 R14 and 39 D-21.
Open items: task-kind skill choice (item 4); non-code-index MCP servers per task kind (item 6).
