# Decisions advisor: round 2 fixes

Logical commit subject: `Constrain advisor side effects and report escalation evidence`

Resolve the commit hash after the commit exists with `git log --format='%H %s' -- .planning/judge/verdicts/44.4/decisions-advisor/r2/fixes.md`; no hash is assumed here.

- **D3-1:** Added the whole-transcript privacy guard beside mixed-result classification.
- **D7-1:** Strengthened the locked-conflict assertion to require only the low second opinion in the visible list before any host call, with the confident disagreement reported separately as provenance.
- **D8-1:** Required checking classifier stream, state, cache and egress before probes or dispatch, and confining writes to explicitly permitted temporary state. Documented the client's answer-log, capability-record and consent locations; classification permission alone does not authorize persistent writes.
- **D8-2:** Restricted lasting-consent-only routes to existing grants, with owner or separately authorized setup for later attempts; session consent is requested only where the installed client accepts it without writes.
- **D8-3:** Distinguished clear framing at 80 with justification pending from a grounded candidate assessment, and added the no-candidate example.

Source basis: `skills/decisions-classifier/scripts/jev_review.py`, `jev_learn.py`, and `skills/decisions-classifier/reference.md`. The round's skill digest is stale by design until its next judge.
