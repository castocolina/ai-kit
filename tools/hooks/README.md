# Session-start briefing and advisory hooks

## What these hooks do

- **Session briefing (`session-briefing`)** runs at session start and after compaction. It names installed modern tools from ai-kit's curated pairs crossed with `shutil.which`; Claude Code shows the user one `systemMessage` line, while the model receives the useful flags as context.
- **Tool advisor (`tool-advisor`)** advises on Bash uses of grep, cat, sed and find when their replacements are installed, structural searches and source edits when ast-grep is installed, and reports the size of an unranged large Read. Advice only: the large-read note arrives alongside that read's result and applies to the next read. Pi forwards Bash, Read, Grep, Write and Edit results; the original content is preserved.
- **Tool reminder (`tool-reminder`)** reports output size and a better installed tool after a matching command. It appears on the first occurrence and every tenth repeat; shared state lives in `$XDG_RUNTIME_DIR/ai-kit/advisor/` (with the cache fallback).
- **Decision probe (`decision-probe`)** runs the `startup` probe, off by default, and names usable backends only. It performs one bounded probe of at most 3 seconds.
- **PreCompact pre-summary (`precompact`)** is described below; its host behavior and default follow the recorded verdicts.
- **Session wake reset (`session-wake`)** is an experimental, default-off Claude Code `StopFailure` hook for `rate_limit`. It refreshes only a separately enrolled personal wake when fresh personal window evidence, corroborated by Claude auth status, matches the exact hook session and a supported five-hour reset message. Its internal deadline is 8 s, under the row's 10 s timeout. Legacy wiring without `--shim` exits silently. Rewire it with `python3 tools/setup.py install --headless --with-hooks=session-wake:claude`. Live payload delivery remains unverified.

The complex-command guard is off by default. When enabled, the Claude advisor currently
adds advice only; it never blocks or prompts. Guard settings live in the project's
`.aikit/config.toml` or the user's `${XDG_CONFIG_HOME:-~/.config}/ai-kit/config.toml`:
set `[hooks.enabled] guard = true` to enable advice. Project settings are untrusted:
they do not authorize command execution or a guard decision. The guard recognizes
heredocs, subshells, command substitutions, `cd`, long chains and append redirects
in chains; its lexer cannot see commands after a heredoc line. Short pipes and
`a && b` pass. Claude and Cursor decision encodings have synthetic fixture coverage
only; live enforcement and prompts are unverified. pi and opencode have no verified
decision route and must fall back to advice.

Launch mode is reported from `AI_KIT_RUN_CONTEXT`, `HERDR_ENV=1`, or Claude's
nonempty agent fields, in that order; without evidence, direct mode is unverified.
Hook results fail open. Agentless execution is inert by default: a project may list argv
prefixes under `[hooks] agentless`, but each exact prefix must also be approved in the
personal `[hooks.agentless]` table under the checkout's real absolute path. Only an
executable resolved inside that checkout runs, without a shell and with a five-second
timeout. This contract does not install a git hook or add a host event. Approving a
prefix trusts the checkout's command and its arguments; approve only projects you trust.

## Modern tools: how to use them

These flags are the session briefing's guidance for installed tools:

- `bat --plain --paging=never; use -l <lang> and -r N:M for a slice` — `-l` skips language detection, plain/no-paging keeps agent output clean, and `-r` reads a line range.
- `rg -n for line numbers, rg -l for file names, and --glob to filter` — search output is concise and can be limited to matching paths or file patterns.
- `fd --type f --glob to find files by pattern` — filter directly by file type and glob.
- `sd -p to preview before writing` — inspect replacements before changing files.
- `--long --git` — show eza's detailed listing with repository status.

### Structural search and edits

Use `rg` or native Grep for literal text. Use ast-grep for syntax-aware searches
and structural rewrites. Use native Write and Edit for new files and targeted
changes. AST matches are syntactic, so check the intended scope and run tests.
Preview a rewrite on a narrow path without `--update-all`, then apply it with
`--update-all` and inspect the diff. See the [ast-grep run reference](https://ast-grep.github.io/reference/cli/run).

These commands were verified with ast-grep 0.51.1 on local scratch files.

```sh
ast-grep run -l python -p 'print($VALUE)' example.py
ast-grep run -l java -p 'System.out.println($VALUE)' Example.java
ast-grep run -l go --selector call_expression -p 'func f() { fmt.Println($VALUE) }' example.go
ast-grep run -l javascript -p 'console.log($VALUE)' -r 'logger.info($VALUE)' example.js
ast-grep run -l bash -p 'echo $VALUE' -r 'printf "%s\n" $VALUE' example.sh
```

The Go pattern supplies syntax context because the parser can mistake the call
for a type conversion. The Bash capture retains existing quotes, so the
replacement does not add another pair. The JavaScript and Bash commands preview
the rewrite. Add `--update-all` only after reviewing it.

Avoid heredocs and inline interpreter commands where practical because host shell
scanners have more to analyze. Prefer one direct invocation, or review a script
file and invoke it by path. This does not guarantee avoiding an approval prompt.
Pi delivers this advice after the tool result, so it applies to future calls.

### Claude lifecycle advice

Claude's `PostToolUseFailure` route provides context for known pre-commit output.
`Stop` runs at turn completion. `Stop` and `SubagentStop` provide a user-facing
`systemMessage`. These routes have synthetic fixture coverage only. Live firing
and lifecycle routes for other hosts remain unverified. See the [Claude hooks reference](https://code.claude.com/docs/en/hooks).

## Configured status

Run `python3 tools/setup.py hooks status` for each registered host and event.
`on` means installer-managed wiring and its target are present and the layered
setting is enabled; `wired, disabled` means wiring exists but the setting is off.
`off` means wiring or its target is absent; `unknown` means host configuration
cannot be read or interpreted. Settings include the current project's layer, but
status does not establish host trust or actual firing. Guard capabilities are
reported separately: decision encodings are documented-only, not live-verified.

Existing Claude hook installations can add the new entries with
`python3 tools/setup.py install --headless --with-hooks=tool-advisor:claude,tool-reminder:claude,session-briefing:claude`.

Headless `--with-hooks` installs wiring only; it does not enable hook settings.
Set `[hooks.enabled]` in the user or project config as needed. Precompact and
decision-probe additionally require an affirmative personal user setting; a project
setting alone cannot authorize them. The wizard records that personal opt-in when
selected, and updates an existing project setting when necessary.
Installed legacy Cursor CLI bundle evidence points to `$HOME/.cursor/hooks.json`
for user hooks and `.cursor/hooks.json` for project hooks. Desktop locations are
documented only, and desktop runtime behavior is untested. CLI config may use
`CURSOR_CONFIG_DIR` or `XDG_CONFIG_HOME`. If you relied on an old override hook
file, create `$HOME/.cursor` if needed and run
`python3 tools/setup.py install --headless --with-hooks=session-briefing:cursor`.
The old override file and project configuration are left untouched. See the
[Phase 48 spike record](../../.planning/phases/48-host-hooks-spikes-and-status/48-SPIKE.md)
for evidence and pending checks.

## Host coverage

Every cell gives an explicit status. PreCompact delivery/default wording reflects `PRECOMPACT_VERDICTS` in `tools/setup.py` at the time this table was written; a live result in `21.3-LIVE.md` can change a cell.

| Host | session-briefing | tool-advisor | tool-reminder | decision-probe | precompact | session-wake |
|------|------------------|--------------|---------------|----------------|------------|--------------|
| Claude Code | wired | wired | wired | wired (default off) | wired; default off: unmeasured | experimental, default off (StopFailure, fresh enrolled personal window evidence required, payload unverified) |
| Cursor | wired (model context only; no user-visible field) | gap (secondary host, SPEC R7) | gap (secondary host, SPEC R7) | gap (secondary host) | gap (no verified PreCompact route) | gap (no StopFailure route) |
| pi | gap (no verified session-start route) | wired (tool_result) | wired (tool_result) | gap (no verified session-start route) | wired; default off: unmeasured (`session_before_compact`) | gap (no StopFailure route) |
| opencode | gap (no documented session-start injection point) | gap (tool.execute.after append unverified; spike S-OC in 21.3-LIVE.md) | gap (tool.execute.after append unverified; spike S-OC in 21.3-LIVE.md) | gap (no documented session-start injection point) | experimental; default off: unmeasured (`experimental.session.compacting`) | gap (no StopFailure route) |
| Codex | gap (no verified hook route) | gap (no verified hook route) | gap (no verified hook route) | gap (no verified hook route) | gap (no verified hook route) | gap (no verified hook route) |

The precompact delivery verdict and default are separate: a `gap: <reason>` verdict is shown as `gap (<reason>)`; a non-gap route is `wired` (opencode is `experimental`), with `default on` only for `positive` and `default off: <verdict>` otherwise. A live result in `21.3-LIVE.md` can change a cell.

## PreCompact pre-summary

Before a Claude Code compaction, the `PreCompact` entry hands the session's
transcript to `precompact_core.py`: the core splits the active conversation
part (everything after the last recognized `compact_boundary`) into chunks,
classifies each chunk keep/summarize/discard through the 21.1 decision client
on a loopback backend only, and writes an extractive pre-summary of at most
9,500 characters. Low-confidence `needs_fallback` decisions keep an explicit keep
and downgrade summarize/discard to summarize; the header counts those downgrades as
summarize. User text is preserved verbatim ahead of non-user content when applying
the cap. Oversized Claude transcripts are read from the last bounded window, with
`head_truncated` recorded in the header. The file is `{session_id}-{slug}-compact.md` in
`$XDG_RUNTIME_DIR/ai-kit/compact/` (cache fallback), 0600 in a 0700 dir,
deleted after injection and swept after 24 h. Its header records the session
id, host, per-label chunk counts, skipped-line counters and elapsed time.

The hooks follow the jev knob: `[jev] enabled = false` in the project's `.aikit/config.toml` or the
user's `config.toml`, or `GSD_PATH_JEV=0` in the session, turns the jev-backed hooks off. The hook
resolves the knob itself (project over user) and hands its client only `GSD_PATH_JEV=0`; the client's
`XDG_CONFIG_HOME` still points at a folder that is never created, so no recorded consent, `laya_url`
or `JEV_ALLOW_REMOTE` reaches it, and the hooks never fetch upstream notes.

The `compact`-matcher `SessionStart` entry then injects that session's file as
`additionalContext` and deletes it. Neither entry ever blocks: every path
exits 0, no output carries a `decision` field, and Claude Code still writes
its own compaction summary — the pre-summary only adds context after it. The
transcript format is undocumented and internal to Claude Code; the reader is
defensive (malformed, truncated, unknown and foreign lines are skipped and
counted, never raised) and no test reads a real transcript.

The same core serves the pi and opencode routes. On pi (D-08), the previous
compaction summary that the event hands over is pinned first in the
replacement summary and never trimmed — when the header, the previous summary
and the newest kept chunk cannot fit the cap whole, the pi entry returns
nothing so pi's default compaction runs; a replacement summary never drops
earlier-compacted history. The pi summary also ends with `<read-files>` /
`<modified-files>` blocks computed the way pi's own file lists are (modified =
edited plus written, read = read minus modified, sorted), because pi does not
carry file lists from an extension summary into later compactions; over the
cap the lists are trimmed path by path, ending with a `(+N more)` line. On
opencode the pre-summary is one extra `output.context` string and the
compaction prompt stays opencode's own.

With precompact personally enabled and allowed by the project, a successful pi
compaction also persists `ai-kit-compaction-metrics` as a custom session entry,
which pi excludes from LLM context. It contains only the known context-window
size and `inferred_hook_elapsed_ms`, the inferred time between the before and
success hooks, including pre-summary work. Unknown windows, failures and
cancellations produce no entry. An offline smoke test exercised the metric on
installed Pi 1.9.0 using a synthetic session and a classifier stub.

## Non-goals

No ai-kit hook approves, denies, blocks or rewrites a tool call or its output.
The advisors only add context. Other tools' hook entries are separate array
entries; ai-kit never reads, edits or removes them. This preserves the Phase 03
D-02 boundary documented in `.planning/milestones/v1.0-phases/03-tool-substitution-awareness-hook/03-CONTEXT.md`.
