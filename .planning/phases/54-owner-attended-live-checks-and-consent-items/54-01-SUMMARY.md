---
phase: 54-owner-attended-live-checks-and-consent-items
plan: '01'
status: complete
completed: 2026-12-13
requirements-completed: []
---

# Plan 54-01 summary: project-local Cursor agents

The selector slice was implemented in existing commit `c47ed5e`; this records-only pass adds no implementation. FEAT-02 remains open: the current IDE Explore setting and owner-confirmed non-fast dashboard usage still need live evidence.

Install or reconfigure selects shipped agents and adds individual project-local links without replacing conflicts; unknown names are refused before mutation. Uninstall removes only selected links whose stored absolute targets exactly match this checkout's sources, preserving relative and alias links and other conflicts. The command rejects a home project root and symlinked destination directories. The README documents the selector and constraints.

On 2026-12-13, the recovery checkout at tracked HEAD `9a64acf` ran `python3 tools/run_unittest_parallel.py tests.test_cursor_agents_cli tests.test_cursor_agents`: both modules passed, 20 tests total, 10 per module. The tests exercise selection and removal, unknown names, conflicts, symlinked directories, dry-run, idempotency and incompatible flags; the CLI tests also invoke the local installer in a scratch project. Git shows no changes to Cursor-agent source files or these test modules between `c47ed5e` and HEAD; unrelated `setup.py` changes exist. Earlier focused and historical evidence, its limits, and all remaining phase gaps are in [54-VERIFICATION.md](54-VERIFICATION.md).

No fees, account access, host writes, owner decisions, tag actions, or live model or billing confirmations were performed in this pass. No phase closure or release gate is claimed; dependencies 51 and 53 remain outstanding in full. The conditional skill gate is inapplicable to this selector/evidence slice: it added or materially changed no `SKILL.md`. Other recovery skills have separate gates.
