---
created: 2026-11-02T14:54:45.801Z
title: Tooling defects and skill-writing principle found at the v1.3 close-out
area: tooling
severity: major
files:
  - skills/ai-kit-session-wake/ai_kit_session_wake/fire.py
  - skills/ai-kit-spec-review/ai_kit_spec/routing.py
  - .planning/milestones/v1.3-OWNER-FOLLOWUP.md
---

## Problem

Collected 2026-11-02 during the v1.3 close-out. Owner rule: these go to the todo/backlog, not into the
closed v1.3 skills. This todo stays open until the owner says otherwise.

Related: the SJ-1/SJ-3 refactor todo
(`2026-10-31-refactor-execute-gsd-and-rules-agents-sj-1-sj-3.md`), backlog 999.16 (event-keyed playbooks
for the `ai-kit-project-rules-*` family), backlog 999.17 (lite or strong executor choice through
jev-fast-decision) and `.planning/milestones/v1.3-OWNER-FOLLOWUP.md`.

## Solution

### Desktop notices of the session-wake skill (owner report)

Facts, verified in the code and the user journal:

- The only desktop notice in ai-kit is `notify()` in
  `skills/ai-kit-session-wake/ai_kit_session_wake/fire.py`. It runs `notify-send <summary> <body>` only
  (Linux). There is no macOS path: no `osascript` / `terminal-notifier`, and the whole skill has no mention
  of macOS or launchd (its timers are systemd only).
- It is called from `give_up()` when a fired wake finds that the session does not exist
  ("session <id> not found"). The notice uses the default expiry and urgency, so it flashes for a few
  seconds with a short body.
- The two quick "not found" notices the owner saw came from the live lifecycle check run on 2026-11-02
  (a throwaway session id on purpose; the journal shows the give-up lines at 10:41 and 10:50 and no other
  wake in 3 days). It was not a bug in real use, but the notice itself is hard to read.

Checklist:

- [ ] Check the paths before notifying: the notice must say what was checked (the host, the session id, the
  transcript or session-store location that was looked at, and the state file), and only be sent when the
  situation is real (state valid, host not alive, the store path exists but the session id is absent). If
  the store path itself is missing, say "session store not found at <redacted path>" instead of
  "session not found".
- [ ] Make the notice readable: include host, session id (shortened), the reason, and the journal command to
  read the full line; set an urgency and an expire time long enough to read (for notify-send `--urgency` and
  `--expire-time`), or keep it until dismissed for a give-up.
- [ ] macOS parity: if notices exist on Linux they must exist on macOS (`osascript -e 'display notification ...'`
  or `terminal-notifier`), with the same path checks, and the same best-effort rule (never fail the wake
  because a notice failed). The wake itself (persistent timer, one-shot unit) is systemd only: macOS needs a
  launchd equivalent or an explicit "unsupported host" refusal at arm time. Decide which, and label the macOS
  behaviour unverified until run on a Mac.
- [ ] Tests for the notices: a fake notifier for each platform; a test that a missing store path produces the
  path-specific text.

### Tooling defects found during the v1.3 close-out

- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R10)* `edge_floor.py check` on the committed Phase 25.1 SPEC returns `ok:false` (floor 48 rows, table 47; the
  encoding case R9 is missing).
- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R11)* `goal_prompt.py detect --gsd-cmd` parses output as JSON only; real GSD workflows use `@file:` indirection
  for large outputs, which it does not handle.
- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R12)* Stale docstring at `skills/ai-kit-spec-review/ai_kit_spec/routing.py:49` ("until Phases 20-22").
- [ ] Error bodies seen in real runs with no dedicated row in the runner's error catalogue:
  provider_not_configured, `Policy budget exceeded` (429), data_inspection_failed (400),
  context_length_exceeded (400), the Zhipu plan-not-open code 1311, and the 502/503
  "Connection capacity reached for <member>" body (now generic transient).
- [ ] The Claude matcher in the runner reads stderr only; if `claude -p` prints a usage limit on stdout the lane
  is classified as a crash without a class. Verify on the next real limit and fix.
- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R8)* Cause found: link paths compared as strings (alias spellings) and checkout runs using `~/.local/share/ai-kit`. ai-kit-session-wake and the other ai-kit-* skills are not installed in pi although setup marks them for
  pi (observed in a live pi session: 29 skills listed, none of the ai-kit-* wake or cross-ai ones). Find out
  why.
- [ ] The StopFailure hook of session-wake does not record the payload; to capture the real body of the next
  Claude usage limit a small opt-in hook that writes field names and the redacted payload is needed.
- [ ] The rows `vendor-zhipu-1310`, `vendor-monthly-limit`, `text-insufficient-funds`,
  `text-model-access-disabled`, `model_cooldown` have real evidence now (see the Phase 25 / 25.1 follow-up
  sections) but are still marked unverified in the runner data; flipping them changes behaviour and the
  pinned template, so it is a separate change. `model_cooldown` also lasted from 2 minutes to over 2 hours
  in real logs while its row is transient.
- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R9)* Correction: pi 1.3.0 sets `PI_PROVIDER` and `PI_MODEL` for the agent's own bash-tool commands only; `!` and RPC bash commands never get them. pi exports only PI_CODING_AGENT; the Phase 22 guide expects PI_PROVIDER and PI_MODEL (they do not exist).
- [ ] Fix-up idea: the OmniRoute container logs do not contain the router error codes the catalogue matches
  on; the full bodies live in its database. Decide whether to match on the log wording that does exist
  ("all N active accounts cooling down for model X (reset after ...)").
- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R13)* Runtime lists copied by hand with no test that compares them with the runtime table: the runner-capable
  list, the host list, the host-binary map and the error text of the plan editor. The JavaScript template list
  is only tested as a superset. Add one drift test (found by the v1.3 audit).
- [x] *(folded into Phase 31, 2026-11-03; closed 2026-11-06, 31-SPEC R14)* The project `AGENTS.md` links `.claude/cli-environment.md`, but that file is gitignored, so the link
  dangles in a clean checkout. Either track the file or remove the link (found by the v1.3 audit).
- [x] *(closed 2026-11-06 by Phase 28-03, GATE-03: the tool-substitution compose tests no longer depend on checkout
  path length, proven from a 224-character clone path)* One goal-prompt test depends on the length of the checkout path because of a separate test of the
  tool-substitution hook; it passes only from a short path. Make the pair independent of path length
  (noted in the v1.3 close handoff).

### Skill-writing principle (owner, 2026-11-02): a SKILL.md carries behaviour, not history

- [ ] No version history in the main flow: no pinned CLI or tool versions, release history or observation
  dates. Use a short conditional only where behaviour truly differs by version ("if v1 ... if v2 ...");
  otherwise stay host-agnostic and state a limitation in one plain line.
- [ ] Mention Claude-, GSD- or other tool-specific facts only where the agent must act differently because
  of them.
- [ ] Provenance (where a claim was observed, binary strings, past sessions, versions, dates) goes at the end
  of the skill or in a `references/evidence.md` loaded only when a rule looks arbitrary or must be
  re-verified. In the flow an unobserved claim keeps a short `unverified` tag and at most one line of
  reason.
- [ ] Rare cases and caveats go to the end or to a reference, so common-path token cost stays low.
- [ ] Audit each refactor candidate SKILL.md for version numbers, dates and observation history in the main
  flow, together with the SJ-1 / SJ-2 / SJ-3 refactor and the event-keyed playbook idea (999.16):
  ai-kit-session-wake, ai-kit-spec-execute-gsd, ai-kit-spec-execute-superpowers, ai-kit-cross-ai,
  ai-kit-spec-review, ai-kit-gsd-curated-config and the rules family.
- [ ] Proposal (not applied): an AGENTS.md line under the SKILL.md rule: "SKILL.md describes behaviour;
  provenance and version history live in a trailing section or a reference, and version-specific text
  exists only as a conditional."
- [ ] Note to keep: the project rule that reverse-engineered or unverified facts must be visibly flagged
  stays; the flag is a short tag, not a history.

*Status 2026-11-07 (Phase 32 spec and discuss): the main-flow, provenance, audit, AGENTS.md-line and
unverified-tag items are folded into Phase 32 (32-SPEC R9: a test over the 16 kept skills, their text fixes and
the AGENTS.md line); the tool-specific-facts and rare-cases items stay with the judge rounds of the batch phases
32.1-32.4; the rules family is exempt until Phases 45-47 replace it.*

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY
(Todo text: "This todo stays open until the owner says otherwise", line 15. Nothing below was delivered in
phases 39 to 44.1; holding items are from phases 31, 32, 28 and 38.1.)
Items:
Desktop notices:
1. Check paths before notifying; store-missing text -- OPEN -- evidence: fire.py:133-154 notify() runs `notify-send <summary> <body>` with no path report; session-wake untouched in range; ROADMAP.md:1462 (Phase 51 SC1)
2. Readable notice (urgency, expire time, journal command) -- OPEN -- evidence: fire.py:148-154 passes no --urgency/--expire-time; ROADMAP.md:1462
3. macOS parity or launchd/refusal -- OPEN -- evidence: rg osascript/terminal-notifier in skills/ai-kit-session-wake: no hit; ROADMAP.md:1463 (Phase 51 SC2)
4. Tests with fake notifiers per platform -- OPEN -- evidence: ROADMAP.md:1462
Tooling defects:
5. edge_floor.py check on 25.1 SPEC -- HOLDS per todo annotation (line 59: closed 2026-11-06, 31-SPEC R10), HEAD not re-checked; phase 31 (earlier)
6. goal_prompt.py detect --gsd-cmd `@file:` -- HOLDS per todo annotation (line 61: 31-SPEC R11), HEAD not re-checked; phase 31 (earlier)
7. Stale routing.py docstring -- HOLDS per todo annotation (line 63: 31-SPEC R12), HEAD not re-checked; phase 31 (earlier)
8. Error bodies without catalogue rows (provider_not_configured, Policy budget exceeded, data_inspection_failed, context_length_exceeded, Zhipu 1311, connection capacity) -- HOLDS -- evidence: skills/ai-kit-spec-review/references/cross-ai-errors.json:133 provider-not-configured, :442 text-policy-budget-exceeded, :186 vendor-data-inspection-failed, :199 vendor-context-length-exceeded, :212 vendor-code-1311, :1100 text-connection-capacity (all labelled unverified, bodies not captured); b2c3d68, phase 38.1 (earlier)
9. Claude matcher reads stderr only -- fix HOLDS, live verify OPEN -- evidence: cross-ai-errors.json:578 claude-hit-your-limit-stdout and :591 claude-selected-model-stdout (input stdout); cross-ai.mjs:2444-2446, :2504-2523 plainStdoutText in classifyStop; a47c7b5, phase 38.1 (earlier). The "verify on the next real limit" half is open (ROADMAP.md:1515)
10. ai-kit-* skills missing in pi -- HOLDS per todo annotation (line 70: 31-SPEC R8), HEAD not re-checked; phase 31 (earlier)
11. Opt-in StopFailure payload capture hook -- OPEN -- evidence: tools/hooks/claude_session_wake.py:2 only refreshes an armed wake; skills/ai-kit-session-wake/references/unverified.md:14 payload unverified; ROADMAP.md:1450 (Phase 50 SC3)
12. Flip rows with real evidence to verified; model_cooldown duration -- HOLDS -- evidence: cross-ai-errors.json:173 vendor-zhipu-1310 verified, :344 vendor-monthly-limit verified, :400 text-insufficient-funds verified, :428 text-model-access-disabled verified; model_cooldown now two rows: :3 router-model-cooldown class quota (unverified) and :68 omniroute-model-cooldown class transient (verified); b2c3d68 (evidence text) and 074cbcc per row evidence (38.1 R4 D-22), phase 38.1 (earlier)
13. PI_PROVIDER/PI_MODEL correction -- HOLDS per todo annotation (line 80: 31-SPEC R9), HEAD not re-checked; phase 31 (earlier)
14. OmniRoute log wording match ("all N active accounts cooling down for model X") -- HOLDS -- evidence: cross-ai-errors.json:1048 router-accounts-cooling-down match "active accounts cooling down for model", :1074 router-persisted-cooldown; 889ef64, phase 38.1 (earlier)
15. Runtime-list drift test -- HOLDS per todo annotation (line 84: 31-SPEC R13), HEAD not re-checked; phase 31 (earlier)
16. AGENTS.md link to gitignored cli-environment.md -- HOLDS per todo annotation (line 87: 31-SPEC R14), HEAD not re-checked; phase 31 (earlier)
17. Goal-prompt test depends on checkout path length -- HOLDS per todo annotation (line 89: Phase 28-03 GATE-03), HEAD not re-checked; phase 28 (earlier)
Skill-writing principle:
18. No version history in the main flow -- HOLDS -- evidence: tests/test_skill_text_history.py:278 test_every_kept_skill_passes, :303 date, :348 tool version outside a conditional, :385 run log; 59d4636, phase 32 (earlier)
19. Tool-specific facts only where the agent acts differently -- OPEN (no mechanical check; todo line 117-118 left it to the 32.1-32.4 judge rounds; no closing record found) -- UNCHECKED beyond that
20. Provenance at the end or in a reference; unverified tag -- HOLDS -- evidence: tests/test_skill_text_history.py:319 test_date_under_evidence_heading_passes, :332 evidence heading must be last; phase 32 (earlier)
21. Rare cases and caveats to the end -- OPEN (same as item 19: judge-round item, no record found)
22. Audit the refactor candidates incl. the rules family -- PARTLY -> OPEN for the rules family -- evidence: kept skills audited by the test (:278); the seven ai-kit-project-rules-* are exempt by name, tests/test_skill_text_history.py:22-33 "replaced in Phases 45-47 (owner decision, 2026-11-07)"
23. AGENTS.md line "SKILL.md describes behaviour ..." -- HOLDS -- evidence: AGENTS.md:83-86; phase 32 (earlier)
24. Keep the unverified-flag rule as a short tag -- HOLDS -- evidence: AGENTS.md "No diagnostic ... visibly flagged" rule (Non-Negotiable Rules) and test_skill_text_history.py:391 test_confirmed_live_needs_a_colon_or_date; phase 32 (earlier)
Open items: 1-4 (notices, Phase 51), 9 live half, 11 (capture hook, Phase 50), 19, 21, 22 (rules family, Phases 45-47).
