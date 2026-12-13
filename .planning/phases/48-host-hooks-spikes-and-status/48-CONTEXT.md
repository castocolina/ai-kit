---
phase: 48-host-hooks-spikes-and-status
status: in_progress
---

# Phase 48: Context

The owner requested a non-interactive implementation in this worktree. Show registry-driven global installer-managed hook configuration without executing hooks or claiming that hosts trust or fire them. Preserve existing installation behavior except for Cursor hooks, which use `$HOME/.cursor/hooks.json`; leave override files untouched. Keep Cursor CLI config and other paths unchanged.

The owner supplied evidence: current Cursor hooks documentation redirects to `https://docs.grok.com/build/agents-window/hooks` and names user `.cursor/hooks.json` and project `.cursor/hooks.json`. Installed Cursor CLI 2026.11.13-eacade1 release code uses those locations for hooks; `CURSOR_CONFIG_DIR` and `XDG_CONFIG_HOME` select `cli-config.json` instead. Current Cursor subagents documentation says legacy cursor-agent reads project `.cursor/agents`, while home agents serve the editor and self-hosted workers. Keep manual per-file project linking.

Owner-run interactive and host-behavior spikes remain open. No network, live host/config access, test execution, delegation or commits in this implementation session; verification is handed to the caller.
