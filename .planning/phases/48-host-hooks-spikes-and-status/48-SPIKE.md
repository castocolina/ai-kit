# Phase 48 host hooks spike

Date: 2026-12-13

This record separates supplied observations, documentation and owner checks. No personal quota was measured. No enterprise or API quota window is inferred. Installer and status checks with synthetic configuration do not establish host firing.

## Verified

- Installed `--version` outputs were Claude Code 2.1.334, Pi 1.9.0, Cursor CLI 2026.11.13-eacade1, Codex CLI 0.177.4, GitHub Copilot CLI 1.0.112 and OpenCode 2.5.1.
- Static inspection of the installed legacy Cursor CLI `4107.index.js` found user hooks constructed with `join(homedir(), ".cursor", "hooks.json")` and project hooks at `.cursor/hooks.json`. The separate `index.js` selects `cli-config.json` using nonblank `CURSOR_CONFIG_DIR`, then `XDG_CONFIG_HOME/cursor`, then `~/.cursor`. Locate the bundle via the real path of `cursor-agent`. This is static CLI evidence, not a desktop runtime observation.
- The machine's already-installed Node binary, resolved via `volta which node`, launched the installed Pi CLI and ran a one-file `pi.on("session_start")` extension offline with scratch `HOME`, `PI_CODING_AGENT_DIR` and `XDG_*` directories. RPC arguments were `--offline --no-session --mode rpc --no-extensions --no-skills --extension PATH`. `get_state` returned `type=response`, `command=get_state`, `success=true`, and the extension wrote a JSON marker with `event=session_start` and `reason=startup`. No model, authentication or prompt was used. The marker proves the callback only.
- Supplied synthetic Claude wake hook, reset and fire suite results were 8, 22 and 45 passing tests respectively. Their cases include malformed input, reset not-before, rearm safety, and live-host and lock behavior using test seams. `tools/hooks/claude_session_wake.py` accepts reset text and requests a refresh only for an already armed wake. These results are not observations of a real personal limit. [Phase 26 research](../../milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/26-RESEARCH.md) is historical.

## Documented only

- [Cursor hooks](https://cursor.com/docs/hooks) and [subagents](https://cursor.com/docs/subagents) redirect to current documentation covering default locations and explicitly describing legacy `cursor-agent` subagents as project-only. [CLI lifecycle events](https://cursor.com/changelog/cli-jan-16-2026) have a separate changelog. The [current hooks reference](https://docs.grok.com/build/agents-window/hooks#beforeshellexecution-beforemcpexecution) says `beforeShellExecution` receives the command and can ask, deny or allow with `agent_message`. It says `preToolUse` ask is accepted but unenforced.
- [Pi extensions](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md#session_start) document `ctx.ui.notify` for user notification and `before_agent_start` for model context. `tool_call` can block with a reason. `ctx.ui.confirm` is available on clients with UI and notify is nonblocking. An extension owns its shell-shape policy. No pi briefing is shipped on the strength of the callback marker.
- [Claude StopFailure](https://code.claude.com/docs/en/hooks#stopfailure) documents `rate_limit` and optional `error_details` and `last_assistant_message`, with no dedicated reset-time field.
- OpenCode v2 [ACP](https://opencode.ai/docs/cli/acp/) and [API](https://opencode.ai/docs/build/api) describe linked child `parentID` and child notifications on parent and child `sessionID`. The [tools documentation](https://opencode.ai/docs/tools) provides tool context. V2 `execute.before` differs from V1 `tool.execute.before` in the [migration guide](https://opencode.ai/docs/build/plugins/migrate-v1/). [V2 permissions](https://opencode.ai/docs/permissions) check extracted subcommands and `cd` targets against rules. When the scanner cannot safely analyze input and a shell deny rule applies, it reports a scanner error. Otherwise, approval is required for both the full command as one shell resource and `external_directory` `*`.
- [Codex hook trust](https://developers.openai.com/codex/hooks#review-and-trust-hooks) uses exact-hook hash trust, skips changed hooks and offers interactive `/hooks` review. The installed `codex exec --help` documents a per-invocation trust override. [Copilot hook locations](https://docs.github.com/en/copilot/reference/hooks-reference#hooks-locations) list project `.claude/settings.json` and `.claude/settings.local.json` separately from GitHub/cloud hooks.

### Guard mechanics and comparison

The following are documented mechanics, conditional on the host, its configuration and the matched command. They are not measured counts.

| Host and command group | Documented mechanism | Open question |
|---|---|---|
| Claude `cd`, paths and redirects | [Bash permissions](https://code.claude.com/docs/en/permissions#bash) can treat a plain internal `cd` as read-only. Outside roots trigger path checks. Combined redirects, relative targets and another git repository can change the result. [Redirections](https://code.claude.com/docs/en/permissions#redirections) include target checks for `>>`. A heredoc has no file target. | Owner reports frequent prompts for `cd` into the current project, without a count. |
| Claude compound commands | `&&`, `\|\|`, `;` and `\|` segments are checked independently. Recognized inner commands in subshells and substitutions receive rules. `settings` `permissions.ask` matches known exact or wildcard commands. | Dynamic and untraceable inputs and individual shell shapes remain unmeasured. |
| Claude deletion and hook decisions | An `rm` pattern and destructive checks can apply. The auto classifier can gate commands. [PreToolUse decision control](https://code.claude.com/docs/en/hooks#pretooluse-decision-control) documents a generic interactive ask. | The main owner question is whether ask is enforced under `bypassPermissions`. Ordinary noninteractive contexts often deny without a prompt interface. |
| OpenCode commands and `cd` | V2 extracts subcommands and directory targets for rule evaluation, with the scanner fallback described above. | Per-shape behavior remains unmeasured. |
| Pi | An extension can inspect `tool_call`, block with a reason or request confirmation where a UI is available. | The extension defines its own shell-shape policy. Per-shape results are unmeasured. |
| Cursor | `beforeShellExecution` receives the command and supports ask, deny and allow with `agent_message`. | Exact CLI dispatch, prompt behavior and per-shape results remain unmeasured. |

There is no universal syntax classification across these hosts. Claude issue [77212](https://github.com/anthropics/claude-code/issues/77212) says an earlier silent approval issue was fixed in 2.1.233. A [later conflicting report](https://github.com/anthropics/claude-code/issues/103994) prevents a blanket guarantee.

| Per matching call | Added owner waits | Rejected calls |
|---|---:|---:|
| Deny with guidance | 0 | 1 |
| Enforced interactive ask | 1 | 0 or 1 |
| Advise | 0 | 0 |

These are conditional mechanics, not observed totals. Advice adds no block or wait of its own. Host checks can still apply. History is an owner report captured in requirements; no sanitized history was examined.

## Pending owner

- Cursor desktop runtime, exact CLI hook dispatch and prompts. Pi briefing delivery to user and model, and per-shape extension policy behavior. OpenCode actual hook delivery scope and gating, plus per-shape permission behavior.
- At a naturally occurring personal Claude limit, record only whether reset text and timezone are present. A real second background wake remains pending. No spending, login or deliberate quota exhaustion is requested. Network or VPN recovery requires explicit owner opt-in.
- On Claude 2.1.334, use a safe scratch TTY test for the `bypassPermissions` ask question. Do not infer a guarantee from issue reports.
- For Codex, use a harmless marker in scratch configuration to check untrusted, trusted and edited headless hooks without changing a real file or bypassing trust. For Copilot, use a marker-only scratch check of actual project format and firing.
- Compare baseline, deny, ask and advise with a harmless scratch command corpus. Include `cd` to the same directory and to the project root from a nested directory, `&&`, `||`, `;`, short and several pipes, a literal heredoc, `>>` to a scratch file, a subshell, `rm` of one created file, ambiguous or unparseable input, and passing controls. Record host version, permission mode, prompt reason, owner waits and rejected calls. Full counts are unmeasured. Use session history only when the owner supplies sanitized observations.
