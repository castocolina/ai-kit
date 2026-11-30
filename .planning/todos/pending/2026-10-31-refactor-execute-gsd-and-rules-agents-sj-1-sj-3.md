---
created: 2026-10-31T03:01:00.476Z
title: Refactor execute-gsd and rules-agents (SJ-1, SJ-3)
area: skills
severity: major
files:
  - skills/ai-kit-spec-execute-gsd/SKILL.md
  - skills/ai-kit-project-rules-agents/SKILL.md
  - skills/ai-kit-spec-execute-superpowers/SKILL.md
  - .planning/milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/26-SKILL-JUDGE.md
---

## Problem

Phase 26 closed with two skills whose skill-judge verdicts the owner accepted as-is and deferred
(owner message, 2026-10-30), because the judge kept finding new detail in these large skills
round after round:

- ~~`ai-kit-spec-execute-gsd` (SJ-1)~~ *(closed 2026-11-03: Phase 31 removes the skill, 31-SPEC R1)*: UNRESOLVED, round 15 score 101 against the carried base 105,
  0 Critical and 2 Important open.
- `ai-kit-project-rules-agents` (SJ-3): FAIL, round 15 score 93, 1 Critical and 2 Important open.
  The Critical (an unattended `git restore` could discard uncommitted edits) was refuted by
  definition: a `clean` file is tracked and unmodified at backup time. It is a wording issue.

Both are pending a refactor, not accepted as good.

## Solution

Refactor both skills so a re-judge passes without a carried exception. Decide the rules-agents
refactor together with backlog item 999.16 (one event-keyed playbook skill for the
`ai-kit-project-rules-*` family), since that item may change where its content lives.

Evidence: `.planning/milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/26-SKILL-JUDGE.md`
(verdicts, rounds, owner decisions), the judge reports under
`.planning/milestones/v1.3-phases/26-session-self-resume-and-opengsd-quota-rules/skill-judge/r15/`, and the
owner captures SJ-1 and SJ-3 in `26-OWNER-CAPTURES.md` in the same phase directory.

*Status 2026-11-03 (Phase 31 discuss): SJ-1 closed by the removal; SJ-3 stays open and moves with the project-rules merge (Phase 45, 31 D-01); SJ-2 stays open.*

Done: SJ-1, by RMV-01 in Phase 31 (d1f0f9f, 31-VERIFICATION): `ai-kit-spec-execute-gsd` is removed. SJ-3 (Phase 45) and SJ-2 (Phase 41) stay open.

*Status 2026-11-07 (Phase 32 spec): SJ-2 gets a current-rubric verdict from the Phase 32 baseline, with the
rubric and its spec sources embedded in the judge prompt; the refactor stays with Phases 32.3 and 41. SJ-3 stays
with Phase 45 (the rules skills are excluded from the re-judge).*

*Status 2026-11-13 (Phase 32.3 discuss): 32.3 does not refactor SJ-2. The owner's batch scope "Narrow" (32.1 D-01)
keeps `ai-kit-spec-execute-superpowers` at its Phase 32 bar (86.4 B) with only the DEF-02 change, and that skill holds
no scanner, so it is unchanged; the refactor stays with Phase 41.*

## SJ-2: ai-kit-spec-execute-superpowers (deferred by the owner, 2026-10-31)

Round 24 scored 86/120 (72%, grade C), 1 Critical and 2 Important, under the original skill-judge
rubric; rounds 18-24 with the same judge scored 104, 89, 96, 97, 96, (23 invalid), 86. The judge
varies about 8 points on an unchanged package, so the skill is noise-limited at about 86-104/120.
Real defects found on the way were fixed (79edce6, ff1429f, 8a1ec6f, 034f05e, 36ee536). The cause
is structural: many resume paths (pinned resume, escalation re-entry, wake, owner stop), and each
one opens a new edge case in the next judge round.

Refactor goal: remove the alternative resume paths, leaving a single pinned-resume path and a
single owner-stop path. Then re-judge with the NEW percent-based skill-judge rubric (max 125, not
comparable with the 120-point scores above), embedding `references/rubric.md` and the spec sources
it cites in the judge prompt; the old prompt builder embedded only `SKILL.md`.

Proposal (not applied): replace the AGENTS.md pass rule `score >= 96/120` with a percent-based one,
since the installed rubric no longer has a 120-point maximum.

Dependency: backlog item 999.17 (lite or strong executor choice through jev-fast-decision) changes the same skills (`ai-kit-spec-execute`, `-gsd`, `-superpowers`, `ai-kit-spec-review`) and is built on the resume paths this refactor leaves.

Principle 'a SKILL.md carries behaviour, not history': see `2026-11-02-tooling-defects-and-skill-writing-principle-found-at-the-v1.md`.

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY (SJ-1 earlier, SJ-2 in Phase 41, SJ-3 open for Phase 45)
Items:
1. SJ-1: refactor or remove ai-kit-spec-execute-gsd -- HOLDS (removed) -- evidence: `skills/ai-kit-spec-execute-gsd` does not
   exist at HEAD (ls: no such file); phase 31 (d1f0f9f, RMV-01, per the todo's own line 40). DELIVERED-EARLIER.
2. SJ-2: ai-kit-spec-execute-superpowers keeps one pinned-resume and one owner-stop path, re-judged on the percent rubric --
   HOLDS -- evidence: skills/ai-kit-spec-execute-superpowers/references/state-management.md:53 (`## Pinned resume`),
   references/resolution-stops.md:11 (`## Owner stop`), :94 (stops point to the one resume path); judge loop 41 r2 worst grade
   B (88.0, lowest 84.0) vs base 87.2, bar met (41-13-SUMMARY.md:45, 41-VERIFICATION.md:44); phase 41 (7af5a8a).
3. SJ-3: refactor ai-kit-project-rules-agents so a re-judge passes -- OPEN -- evidence: assigned to Phase 45 (todo line 38;
   ROADMAP.md:1306-1309 "one ai-kit-project-rules skill replaces the seven rules skills"), beyond 44.1.
4. Proposal: percent-based pass rule instead of `score >= 96/120` -- HOLDS -- evidence: AGENTS.md:67 ("grade of B or better
   on the skill's own percent bands"); 0297213 (2026-11-02), before phase 39.
Open items: SJ-3 (Phase 45).
