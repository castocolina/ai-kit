# Phase 54 archive and todo evidence

## External status-line segments

Recommend dropping the port as redundant, subject to the owner's separate decision. Viewed the entire four-commit delta with git diff from fcb8e72306087d35d5b66534c791096cbdc66eb3 to archive/remote-feat-e4c-external-segments (30190e2). It changes only the old tools/status-line.py and tests/test_external_segments.py.

- ExtSpec, first-ten-line header discovery, positional fields, defaults, permissions, and sorted discovery map to tools/common_types.py and tools/common_config.py. Current config also inserts enabled providers into the shared layout and tools/common_render.py adds their synthetic builders.
- XDG defaults, environment-over-TOML precedence, and cache location map to tools/common_config.py and the host specs. The historical unmerged CC_AI_KIT_SEGMENTS_DIR spelling is superseded by CC_AI_KIT_EXTERNAL_DIR. Claude keeps the provider-side AI_KIT_SEGMENT_ contract. Cursor uses its separate segments-cursor directory/cache, AI_KIT_CURSOR_EXTERNAL_DIR override, and AI_KIT_CURSOR_PROVIDER_ contract. Preserve the documented split interface.
- Workspace cwd, status JSON with segment metadata, environment mirror, timeout, nonzero/empty handling, and raw-output TTL cache map to core_run_provider/core_run_external in tools/common_render.py. First-line selection, SGR preservation, escape stripping, visible width truncation, and reset map to util_sanitize_external/util_truncate_visible in tools/common_types.py. Current tests/test_external_segments.py covers the archive's test groups and adds payload, cache, config, and rendering coverage. tests/test_cursor_status_line.py checks host isolation.

## Loop polish

Recommend dropping the port as redundant, subject to the owner's separate decision. Viewed the entire one-commit delta with git diff from 23bae2a8b3344fb7f4f361d06d6f67f23ea5ac6d to archive/remote-feat-e7-loop (c54b273), covering tools/status-line.py, tools/install.sh, README.md, tests/test_status_line.py and tests/test_install.sh.

- Both hosts register tools/common_segments.py's seg_git_branch, which adds the static leaf, falls back to the bare branch when width is tight, and keeps worktree state on the separate worktree segment. Current tests/test_status_line.py tests icon invariance across main/worktree and the branch width limits. Current rendering also caps long branch names.
- tools/install.sh consumes both flag forms before fetch, overrides AI_KIT_BRANCH, and keeps the flag out of setup.py. tests/test_install.sh retains both syntax checks, default repository, fork override, and delivery of remaining arguments. Current code, tests, and README also cover explicit branch switching in existing clones, dirty-tree and unpushed-commit refusal, and dry-run behavior. The README retains the flag-aware bootstrap and local checkout instructions.

## Six v1.3 todo dispositions

Names match file stems under .planning/todos/ and the list in .planning/milestones/NEXT-MILESTONE-INPUTS.md under Theme 9

**Audit evidence:** The current HEAD inspected for the audit was `bbcdff2aac640ba68ccbc9c75dc7824d637b8f48`. The Codebase Memory daemon timed out, so evidence rests on Git diffs and direct source reads.

**Rate-burn tag evidence:** `git show` through `git patch-id --stable` yielded identical patch ID `3deca4b5459e2f3005ed15bf98a1ba66242c0790` for `fc2d8bb` and `bc31b18`; `git merge-base --is-ancestor bc31b18 HEAD` exited 0.

**Windows entry:** The current `gp_render.py` `_one_block` still keeps the autonomous first line flags-only and the label outside the paste block, and `_wrapper` explains the unverified primitive when this branch is recommended. A waiver can cite the visible warning next to the paste block and preservation of its command syntax.

- The archival POC and split spec still exist at `archive/cursor-poc` (`c85f945`) and `archive/spec/host-split-statusline` (`703b470`); their dependency on the memory feature was resolved in Phase 30.2 (the live metric remains unverified). The historical list describes two backups, two pre-compaction refs, and a pre-curl fix without naming them. Five date-aligned June candidates are `archive/backup-before-compact` (`f1b06ed`), `backup-pre-compact` (`1fd52c0`), `precompact-ref` (`c38a92d`), `precompact-install-wizard` (`dea9113`), and `precurlfix` (`fe1ae0a`). `backup-pre-squash-dispatch-hardening` (`e46899c`, August) also exists, so the two historical backup names cannot be established from the grouping alone. Preserve these and ask for individual decisions; more archive tags exist now than the historical list.
- The quota + goal todo delivery also spans Phase 25.1; the `AGENTS.md` adoption decision remains a separate Theme 6 item. Request confirmation individually. Close the delivery todo where indicated and keep linked live checks in their owning item.

1. 2026-10-11-execute-system-one-decision-skill-plan (pending). Recommend close as delivered and superseded in part. Archived 21.1-VERIFICATION.md records all four automatable checks verified for the Jev client. Phase 34's verification records owner-approved Laya and TypeSafe behavior and removal of Zen. Roadmap 999.8–999.10 tracks the additional capabilities and points to their successor phases. The todo's earlier three-backend acceptance is superseded by recorded decisions.
2. 2026-10-18-atomic-reusable-decision-system-skills (completed). Confirm the existing closure. The todo records 21.1 delivery in skills/jev-fast-decision and the shared ladder delivered in Phase 29, JEV-06. Its handoff has supporting Phase 21.1 and 29 verification reports.
3. 2026-10-18-precompact-hook-pre-summarizes-chunks-via-decision-system (pending). Recommend close implementation after confirming its scoped delivery, carrying live delivery and measurement explicitly in FEAT-04. Archived 21.2-VERIFICATION.md records 4/6 must-haves, and this todo identifies S3–S5 and R9 as the live remainder. tools/hooks/README.md documents pre-summarization. Check the current host-specific evidence before changing defaults or labels.
4. 2026-10-18-visible-tool-advisory-hooks-pre-and-post-tool-use (pending). Recommend close implementation preserving the Phase 54 live matrix. Archived 21.3-VERIFICATION.md has 4/4 automatable must-haves. The todo's 2026-11-30 audit lists install knobs, advisor/reminder, and evidence still pending for live context and visibility. Current tools/hooks/README.md lists host routes and gaps.
5. 2026-10-12-promote-cursor-statusline-poc-into-999-4 (completed). Confirm existing closure. The completed todo and .planning/phases/30.2-cursor-status-line-parity-inserted/30.2-VERIFICATION.md record the parity delivery and live Cursor status line; Phase 30.2 passed 12/12. The proof-of-concept archive tag is a separate owner decision.
6. 2026-10-14-agents-md-quota-schedule-rules-and-goal-prompt-skill (pending). Recommend close the implementation with amended scheduling behavior and preserve owner live checks in Phase 54. Archived 26-VERIFICATION.md records 10/12 and separately labels judge and live limitations. Archived 27-VERIFICATION.md records 9/10 and separate owner captures. The current skills/ai-kit-session-wake/SKILL.md documents quota handling and the independent hourly wake; skills/ai-kit-spec-goal-prompt/SKILL.md documents goal generation with quota directives. Record any superseded old cadence as such on closure.

## Other housekeeping evidence

- Proposed tag deletion, separately consented: archive/worktree-agent-af8d0e0c2da92634f at ec47392 adds only a historical 15.1-01 summary. archive/fix/8.1-status-line-rate-burn-pace at fc2d8bb has a corresponding integrated change bc31b18. Both tags still exist locally.
- The local tag v1.3 peels to 6e3ce5c. Remote publication has its own consent. The phase's historical remote observation does not establish current remote state.
- Keep historical archive wording as the documented default, subject to the owner. The pending 2026-11-02 live-checks todo identifies the archived roadmap and requirement for the no-backend case, two Phase 24 spec lines, and the archived Phase 24 and 25 verifications.
- .planning/WINDOWS.md still lists entry 7 open, with counts 1 open and 0 waived. The entry concerns the flags-only first line of the generated autonomous block and the placement of the unverified label. A waiver needs a recorded rationale from the owner.

Source comparison only. No tests or live checks ran during this audit. No refs, todos, or tracked files changed.