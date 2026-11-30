---
created: 2026-10-18T17:21:10.347Z
title: Visible tool-advisory hooks (SessionStart, PreToolUse, PostToolUse) as setup knobs
area: tooling
severity: major
resolves_phase: 54
files:
  - tools/hooks/claude_session_start.py
  - tools/hooks/detect.py
  - tools/hooks/README.md
  - tools/setup.py
  - tools/wizard_app.py
---

## Problem

The previous milestone's tool-substitution hook works but has no visible effect:

- Verified 2026-10-18: `~/.claude/settings.json` wires `SessionStart` (`startup|compact`) to
  `python3 -S <ai-kit>/tools/hooks/claude_session_start.py`; a manual run exits 0 and emits
  `additionalContext` naming bat/rg/fd/sd/eza; the text reached the model of the v1.3 session
  after its compaction.
- It is model-only context, so the user never sees it, and the setup wizard does not show it as
  its own knob.
- One line at session start does not change behavior over a long session: agents (including the
  v1.3 orchestrator) keep using cat, grep, sed and find. Phase 03 deliberately deferred any
  PreToolUse mechanism.
- The briefing names rtk; the owner has uninstalled rtk (it truncates output and agents then
  report errors or miss results), so the hooks must not mention rtk at all.

## Solution

- Each hook is its own install/uninstall knob in ai-kit setup (wizard row and headless flag):
  tool advisory at SessionStart, a PreToolUse advisor, a PostToolUse reminder, plus the
  decision-system and PreCompact hooks from the sibling todos.
- Make the SessionStart briefing visible to the user (a user-facing message, if the host
  supports one) as well as to the model.
- PreToolUse advisor, never a command replacer: when a Bash call uses grep/cat/sed/find and the
  better tool is installed, say so ("someone pointing out a non-recommended habit"), e.g. rg,
  `bat --plain` (no color overhead; also `--paging=never`, an explicit `-l <lang>` to skip
  format guessing, `-r N:M` ranges), sd, fd.
- Before reading a file: report its size, line count and estimated tokens (wc-style) and suggest
  a ranged Read or `bat -r`.
- PostToolUse reminder: "you used grep; next time use rg", only for tools that are installed
  and known to help.
- Advice only names tools that are actually installed (reuse `detect.py`'s live presence
  check); drop the rtk parse.

## Research notes (2026-10-18, fast pass; docs read via a summarizing fetch, confirm wording)

- SessionStart `systemMessage` is shown to the user; `additionalContext` is model-only. The compact
  matcher re-fires after compaction.
- PreToolUse: `hookSpecificOutput.additionalContext` adds context to the model; do NOT return
  `permissionDecision: "allow"` for advice, because it skips the permission prompt. Advice only
  must omit `permissionDecision` (verify live that `additionalContext` alone is honored).
- PostToolUse: `hookSpecificOutput.additionalContext` lands next to the tool result ("you used
  grep; next time rg"); plain stdout is not added as context for this event.
- UI visibility of `additionalContext` on tool events is not documented; verify live.
- Output cap 10,000 characters per field; keys outside `hookSpecificOutput` are silently ignored.

## Promoted

Promoted to Phase 21.3 on 2026-10-18 (ROADMAP and REQUIREMENTS updated). Owner-approved order: 21.1 -> 21.2 -> 21.3, all before Phases 22 and 23.

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY
Items:
1. Each hook its own install knob (wizard row and headless flag) -- HOLDS -- evidence: tools/setup.py:1951-1999 (per-id hook registry), :5236-5272 (`--with-hooks=<ids>`); 21.3-VERIFICATION.md:36 (wizard row + headless flag verified by test_hook_registry, test_wizard_app); phase/commit: 21.3 (0ce9954)
2. SessionStart briefing visible to the user -- HOLDS (code) -- evidence: tools/hooks/claude_session_start.py:95 (`systemMessage`); tools/hooks/README.md:5; live visibility unconfirmed (item 7)
3. PreToolUse advisor naming rg / bat --plain / sd / fd, never a replacer -- HOLDS -- evidence: tools/hooks/advisor_core.py:33, :186, :216-231; rg "permissionDecision" in tools/hooks finds nothing (absence evidence), confirmed by 21.3-VERIFICATION.md:38
4. File size, line count and token estimate on a large Read -- HOLDS (deviation recorded) -- evidence: advisor_core.py:22-23, :278-294; the note arrives with the read's result and applies to the next read, by recorded decision 21.3-CONTEXT.md:217-218 (SC3 and ADV-03 amended in the SPEC)
5. PostToolUse reminder, only for installed tools -- HOLDS -- evidence: tools/hooks/claude_tool_reminder.py:25-30 (PostToolUse runs advisor_core "reminder", context only); tools/hooks/advisor_core.py:163-167 (installed_tools from detect), :225-235 (advice only when the modern tool is installed), :516-520, :557 ("next time use ..."); setup.py:1967; phase/commit: 21.3 (ac4df4c)
6. Only installed tools named; no rtk -- HOLDS -- evidence: tools/hooks/detect.py:45-65 (installed pairs only); rg -i "rtk" tools/hooks finds nothing (absence evidence)
7. Live checks: additionalContext honored without permissionDecision, UI visibility -- OPEN -- evidence: .planning/milestones/v1.3-phases/21.3-visible-tool-advisory-hooks-as-setup-knobs/21.3-LIVE.md:72, :74, :80, :99 (all "not run ... owner"); 21.3-VERIFICATION.md:4 human_needed; STATE.md:276
Open items: the 21.3 live matrix on Claude Code and pi, and the opencode spike plus its adapter (FEAT-04, Phase 54).
