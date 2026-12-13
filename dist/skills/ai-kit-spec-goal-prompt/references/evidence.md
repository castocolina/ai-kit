# Evidence and limits

Where each closed claim in SKILL.md comes from, and what it does not prove.

Load when: a rule looks arbitrary, or you must re-verify a claim before relying on it.

Each source is a vendor page (with the date it was checked), an earlier run or an installed
binary, not a run of this skill. Re-check a claim before you rely on it for a different version of
the host; when a page has moved or no longer states the claim, check the host live (`--help`, its
own tool list) instead of citing it.

## The `/goal` limit

- Claim: a `/goal` condition can be up to 4,000 characters.
- Source: Claude Code's goal page, https://code.claude.com/docs/en/goal, section "Write an effective
  condition": "The condition can be up to 4,000 characters." (checked 2026-11-30). The page does not
  say how characters are counted.
- Version-specific observation (reverse-engineered, date not recorded): the strings of one
  installed Claude Code binary (version 2.1.314) show a refusal when the condition length is
  greater than 4000 UTF-16 units (JavaScript `length`). Read from binary strings, not run live;
  another version may count differently. To check a host live, paste a `/goal` whose condition
  holds emoji near the limit and see whether the host accepts it.
- Limit: the saved `/goal` line is always a short pointer to `## Full goal`, not the full
  condition, so the 4,000-character host limit applies to that pointer text. If the host counts
  UTF-16 units, an emoji counts as two. Host pointer-following remains unverified; this evidence
  does not prove it.

## A pasted multi-line block

- Claim: a pasted multi-line `/gsd-autonomous` block arrives whole as `ARGUMENTS`.
- Source: observed in two real past sessions of the owner on Claude Code (dates and versions not
  recorded). To check a host live, paste a two-line `/gsd-autonomous` block into a scratch
  workflow that prints `$ARGUMENTS` and compare.
- Flag parse: the OpenGSD workflow greps `$ARGUMENTS` for `--from N`, `--to N`, `--only N`,
  `--interactive`, `--converge`/`--cross-ai`, reviewer selector flags and `--max-cycles N`:
  https://github.com/open-gsd/gsd-core/blob/v1.22.0/gsd-core/workflows/autonomous.md (tag v1.22.0,
  whose parse lines match the copy installed in this repository, gsd-core 1.22.0; checked
  2026-11-30). The renderer
  emits only `--from`, `--to`, `--only` and `--converge`, a subset of what the parser accepts.
- Limit: the flag parse of a pasted block stays simulated (those `grep` lines applied to the
  generated block). The first line must use ASCII `--`; a typographic dash is not a flag.

## Other hosts' primitives

- codex `/goal`: the usage string `Usage: /goal [<objective>|clear|edit|pause|resume]` is the
  `GOAL_USAGE` constant in OpenAI's CLI source,
  https://github.com/openai/codex/blob/main/codex-rs/tui/src/goal_display.rs (main branch, no
  release tag; checked 2026-11-30); `codex-rs/tui/src/chatwidget/slash_dispatch.rs` parses its
  `clear`, `edit`, `pause` and `resume` arguments. A real codex session also used `/goal` (its log
  holds `thread_goal_updated` events). Whether a given codex install enables it is checked on that
  install (`codex features list`); detect keeps every non-current host `unverified` by rule.
- opencode: its published API, https://opencode.ai/docs/openapi.json, lists
  `/api/experimental/automation` ("Create an automation that sends a prompt, runs a Code Mode
  program, or runs a shell command at a time, every interval, or on a cron", marked experimental;
  checked 2026-11-30). Detect's matrix has no row for it, so detect cannot label it; a session that
  lists such a tool shows it in its own tool list.
- Help probes: the `--help` output of opencode, pi and cursor was searched for goal, loop and
  schedule keywords on 2026-11-02 and none matched. That covers those help texts only, not chat
  commands, server APIs, plugins or later releases.
- Limit: community wrappers are unchecked. A non-current host stays `unverified` in detect by rule.

## `ToolSearch`

- `ToolSearch` is Claude Code's tool name: https://code.claude.com/docs/en/tools-reference.md lists
  it as the tool that "Searches for and loads deferred tools when tool search is enabled" (checked
  2026-11-30).
- Other hosts, by the surface checked: codex binary strings hold a lowercase `tool_search` for MCP
  apps (an earlier research run; version not recorded); the tool lists of one opencode session and
  one pi session showed no such tool. None of this says what a later session exposes, so §0 reads
  the session's own tool list every run.

## GSD queries and the template delimiter

- `runtime-identity` and `init.phase-op` answered in other OpenGSD projects (gsd-tools 1.17.0 and
  1.16.0; dates not recorded) and again on gsd-core 1.22.0 in this repository on 2026-12-01
  (`runtime-identity` printed `packageName` `@opengsd/gsd-core`; `init.phase-op` printed
  `has_verification` and `plan_count`). Original GSD's `/gsd-autonomous`, `runtime-identity` and
  phase-op `has_verification` stay `unverified`.
- The `§§` template delimiter works under Python 3.12.12 (date not recorded) and 3.15.2 (the
  goal-prompt tests pass there on 2026-12-01).

## The pointer form

- Nothing shows that a host follows `/goal read document ... at section ...`. The form is coded and
  tested for its text only, and render warns each time it is used.

## History

- Low-answer outcome amended 2026-11-23 under the former `jev-fast-decision` rule. For low classifier
  confidence, follow the current `decisions-advisor` SKILL.md; the caller describes this and
  the rule itself is in SKILL.md §1, Settle four inputs.
