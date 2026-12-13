# Loop 44.1 round 2 fixes: jev-fast-decision

Three high findings (referee-one; referee-three had none), fixed under the 3-or-fewer rule with no further round.
SKILL.md stays at 499 body words; the pinned sentences of 024307f and 022936c are unchanged.

- D8-1 (high, SKILL.md:43): the consent question now asks "session or lasting", and only a lasting yes runs
  `consent grant <backend>` (word-neutral: "off-loopback Laya too", "each backend's host", "After `ladder`").
  `reference.md` `## Consent record` adds that an off-loopback Laya ignores `JEV_ALLOW_REMOTE` and runs only on a
  recorded grant, so with session-only consent the agent decides itself there. Files: SKILL.md, reference.md.
- D8-2 (high, reference.md:241): a new `## Ladder input` section gives the ladder item contract from
  `scripts/jev_ladder.py` (`item_error`, `_bad_text`, `_criteria_error`, `_id_error`): exactly id/type/
  instructions/context/criteria, non-empty context (`empty_context`), 1,500 characters per field, no fence or
  secret-shaped text, no `#` id prefix, no screen shorthand, rejected items return `invalid_input` with a reason.
  `## Ladder output` points to it. File: reference.md.
- D8-3 (high, reference.md:269): the host advisor bullet now says the host forwards the full transcript, tool
  results included, to a separate model independent of jev's consent, so a summaries-only listing cannot shield
  it; skip the advisor (own reasoning, say so) when sharing the transcript is not permitted or sensitive material
  is already in it. File: reference.md.
