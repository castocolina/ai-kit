# Phase 54 context

## Scope and delegated decisions

This worktree delivers the FEAT-02 project-local Cursor agent selector and records the remaining Phase 54 checks; it does not depend on phases 52 or 53. The owner delegated implementation decisions while offline. No live account, global configuration, install, commit, push or owner-consent action is authorized.

- `--cursor-agents all|name1,name2` is a dedicated operation from the current project directory: install/reconfigure require `--headless`; uninstall accepts the selector without `--headless`. It cannot be combined with other action selectors or the wizard; `--dry-run` previews only.
- Selection is additive; uninstall removes only selected links pointing to this checkout's corresponding file. Conflicts, including dangling links, remain untouched. Unknown names fail before mutation. Refuse symlinked destination directories and the home directory as project root.
- Historical Cursor CLI discovery is version-specific, not billing or current UI proof. Explore settings are documented from official release notes; effective model and dashboard confirmation remain owner-attended checks.
- Remaining Phase 54 requirements stay open until their own checks and consents are recorded. No roadmap or state updates in this worktree.
