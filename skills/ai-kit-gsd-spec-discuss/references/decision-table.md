# Decision table

Read before the first gray-area decision, with or without classifier advice. In legacy receipts,
"jev" denotes the classifier used through decisions-advisor. "High" means the classifier's answer
is confident (`needs_fallback` false); "low" means decisions-advisor counts the item as low.
For confidence bands, see decisions-classifier; for fallback handling, see decisions-advisor.
This table does not restate them.
"Evidence" means what you verified live or what an earlier SPEC/CONTEXT locks — not what
seems plausible.

## Which answer wins

Ask decisions-advisor for each gray area; it may use the classifier when useful, available and
authorized, otherwise it reasons independently. Work down the list to reconcile any classifier
receipts; the caller decides, and advice is evidence, never a verdict.

One order comes before the first matching row. A low item (row 4, or a low second opinion under
row 3) is settled in two steps. First follow the decisions-advisor SKILL.md: it says whether the
step's low items go to the advisor consultation it describes, or stay with your own reasoning.
Then reconcile the advisor's answer, when there is one, with row 1 and the verified evidence before
you record it: where it would change or contradict a user-locked decision or contradicts verified
evidence, decide the item provisionally, flag it `needs confirmation` and ledger it; it never
overrides either without that flag. A blocking item that stays unresolved still stops as
**Blocking, low** says.

1. **The item would change or contradict a user-locked decision** (a decision from an earlier
   interactive CONTEXT or one the user stated): decide provisionally, flag `needs
   confirmation`, put it on the ledger. Never a silent override, whatever jev says. An
   answer that agrees with a user-locked decision without a preceding conflict is not flagged.
   A confident answer that contradicts the lock is handled by row 3 first (the lock is evidence):
   when a confident second opinion sides with the lock and your decision keeps it verbatim, log
   **jev overridden** with no flag. If the second opinion is low, follow row 4, keep the lock verbatim,
   and flag the disputed advice `needs confirmation` in both the ledger and the DISCUSSION-LOG,
   not the lock itself; do not label jev overridden. The flag also applies to advice or a provisional
   decision that would change or contradict the lock.
2. **jev's answer is confident and consistent with the evidence** → consider it provisionally;
   the caller decides. Log `choice 0.NN`.
3. **jev's answer is confident but contradicts the evidence** → ask decisions-advisor to reconcile
   the conflict; any second opinion follows its SKILL.md and permissions.
   - A confident second opinion on the evidence's side → take it, log it as
     `<first> 0.NN; second opinion <choice> 0.NN`, and log that the first answer was **jev overridden** by the
     evidence.
   - A second opinion that agrees with the first → re-check the evidence (a stale doc? a
     misread?). Still contradicted → own reasoning, ledgered.
   - No confident second opinion: a low second opinion, or an item error, goes to row 4 with the
     step's other low items; no answer → own reasoning; ledgered either way.
4. **jev gave no confident answer** (`needs_fallback` or an item error) → the decisions-advisor
   SKILL.md says who decides the step's low items and which item errors count as low (one that
   does not keeps that SKILL.md's repair path); an error item with no attempt recorded is decided
   by your own reasoning, logged `error: <code>`. After the advisor consultation it describes, log
   `low 0.NN → advisor` (or `error: <code> → advisor`); when it leaves them to your own reasoning,
   reason against the evidence and log `low 0.NN` (or `error: <code>`). No answer at all (the call
   failed) → own reasoning against the evidence, logged `error: <code>`. The answer is one input,
   not the decision, and so is the advisor's: reconcile it as the order above the list says, and
   neither jev nor the advisor is a gate.
   - A forced answer (`forced` true: the item or its request passed jev's size guard, so the answer is no real judgment) is a low item like the others: logged `forced` when your own reasoning decides it, or `forced → advisor` after the advisor consultation; next time, shorten the item or split the request.
5. **jev is not installed or was not asked** → decisions-advisor reasons independently against
   the evidence; if the advisor itself is unavailable use own reasoning; ledger it when it blocks nothing.
   - jev reports `no_client` (no jev client found) → this row; log `not installed`.
   - jev reports `incompatible_client` (the client found is too old for jev's ladder) → this row; log `error: incompatible_client`, and tell the user to re-run the ai-kit installer.

Own reasoning is not a fallback of last resort in quality terms: it is the step that reads the
actual code and docs. When jev's first answer and its second opinion split, the evidence decides,
and the log says so.

## Blocking × confidence

"Blocking" = another decision **in this run** cannot be made until this one is. An item that
blocks only later planning or execution is not blocking here; ledger it with `Blocks: <what>`.

- **Non-blocking, high** → decide and log.
- **Non-blocking, low** → decide provisionally, log the decider (`advisor` or `own reasoning`, row 4), ledger it.
- **Blocking, high** → decide and log; dependent items follow.
- **Blocking, low** → first try to unblock: a live check, a scratch experiment, a second
  opinion. Still low → **stop** and ask the user that one question, with the ledger so far.
  An advisor-informed decision counts as resolved under the same test as your own reasoning:
  you are highly confident in it and it conflicts with no locked decision (a conflict is the
  `needs confirmation` case of row 1); otherwise this stop applies unchanged.
- **User-owned precondition** (land or shelve a branch, approve a real-token spike, an approval
  a skill asks for) → ledger it with what it blocks; it is not a spec/discuss stop.

## Out-of-scope proposals

A model (or the analyzer) may recommend fixing something outside the phase's requirements (23
B12: jev 0.97 "fix both" for a hooks bug next to the status-line config dir). Before deferring:
check feasibility against the confirmed architecture (size, which phases' decisions it would
change). Defer only with a real goal statement in `ROADMAP.md` §Backlog (`999.x`), and say in
the log why it is deferred.

## Ledger row

```
| Phase | Item | jev | Provisional decision | Blocks |
| 23 | D-<n> wizard preview | low 0.35 | synthetic fresh cache in a temp XDG_CACHE_HOME; static samples cannot show gauge colors | nothing |
```

The `jev` column holds the answer in the cell format of `log-formats.md` (`choice 0.NN`,
`low 0.NN`, `low 0.NN → advisor`, `error: <code>`), or `not installed`.

The committed DISCUSSION-LOG marks the same row by its decider: "**Own reasoning:** … (D-<n>, ledger)"
or "**Advisor:** … (D-<n>, ledger)".

## Evidence

- Low-answer outcome amended 2026-11-23 under the former `jev-fast-decision` rule. For low classifier confidence, follow the current `decisions-advisor` SKILL.md.
