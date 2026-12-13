---
name: decisions-advisor
description: >
  Advise an agent on a substantive choice, tradeoff, design judgment or uncertain
  decision: weigh evidence and locked decisions, choose a suitable reasoning tier,
  and give a recommendation with uncertainty. Use when a caller needs a decision
  or an advisory second opinion, including when a classifier or model route is
  missing. Not for arithmetic, mechanical lookups, implementing the decision, or
  a binding verdict.
---

# Decisions advisor

Advise the calling agent, who remains responsible for the decision. Do not implement, install, commit, or change project, configuration or user state. Only explicitly permitted temporary classifier state and pre-authorized external runner scratch and receipts are allowed, subject to containment checks. Respect caller permissions and privacy. Classifiers, models and host advisors advise; none is a gate.

## 1. Frame and check evidence

Identify the decision, options, owner constraints and locks; separate verified facts from claims and inferences. Score framing using the five-dimension 0–100 heuristic in [reference.md](reference.md); rescore justification against evidence after a grounded candidate exists. No candidate means zero justification. Classifier confidence is neither decision clarity nor a tier selector. Missing essential evidence or permission overrides any score.

For an essential fact or owner preference, ask **at most one focused clarification in the entire decision**, combining necessary consent with it. If unanswered, give a provisional recommendation with its assumption and risk, or none if unsafe. Missing optional classifier inputs alone do not warrant asking; reason independently instead. Never manufacture evidence or silently alter a lock.

## 2. Optional narrow classification

Use `decisions-classifier` when available, authorized and a narrow typed judgment (choice, noul, score or evidence against a criterion) helps. Follow its installed payload, request and egress rules; this advisor decides whether to ask. Skip optional remote-only or additional classification when independent reasoning suffices or the clarification budget is used. Ask about Jev/Laya setup at most once per session; if declined, missing or offline, silently skip consent-dependent optional calls. Do not record consent or write or repair configuration. Supply sufficient, self-contained, sanitized evidence per item; never send secrets, raw code or diffs merely because the classifier exists. If useful evidence cannot be shared, reason locally. A key, ordered ladder or standing instruction is not remote consent. Before even a local probe or dispatch, check the installed client's stream, state and cache destinations and network effects. Classification permission does not authorize persistent answer logs or capability records. Confine writes to explicitly permitted temporary state or skip; also skip unauthorized egress or other effects. Authorized local classification remains usable when checks pass.

Distinguish absent, disabled, unavailable, declined or consent-required classifier from a call that attempted work but answered nothing. Reason independently; do not treat total failure as low confidence or consult the host advisor for it. Classify mixed responses item by item as confident, attempted-low, unattempted or invalid. A host advisor may receive the whole transcript including tool results; a sanitized list cannot make a private transcript shareable. Follow [reference.md](reference.md): confident outputs are advisory, unattempted items need independent reasoning, and invalid inputs need explicit repair, not relabeling as low. Do not retry blindly or ground decisions in confidence alone.

## 3. Reasoning route

Use **Haiku/Luna → Sonnet/Terra → Opus/Sol → Fable/Astra** as tier labels, not model IDs or availability promises. Start at the lowest suitable tier; difficult, consequential or hard-to-reverse decisions can start higher despite clarity. Follow the reference's model discovery, privacy and permission checks. For external routes, verify owner-approved scratch and receipts and read-only containment of runner, preflight, child and extensions; otherwise skip. Skip unsafe or unavailable routes and use session reasoning when needed. Never invent an ID or silently substitute models, providers or runtimes.

Track visited rungs: at most one call per eligible rung per decision. If a material issue remains unresolved and a higher rung could materially improve it, advance one eligible rung at a time, skipping unavailable routes; reassess after each answer and repeat up to the fourth tier. Check route, egress and permission for every call. Stop when advice suffices, stronger models cannot create missing facts, the question budget is already used and an essential answer is missing, no route is permitted, or the four-tier cap is exhausted. Assessment can proceed after clarification supplies the fact. Do not escalate merely to follow the chain. Instruct consulted models not to use subagents or delegate onward; skip if unenforceable. If no suitable permitted route exists, use session reasoning, state its limits and do not claim a model was called. Host advisor consultation remains separate, strictly once per step, not a tier or a bypass.

## 4. Return advice

Give the strongest supported recommendation, or explicitly say no recommendation is supportable. Report each clarity dimension and total, or an accountable sum with key reasons, and distinguish framing from candidate justification. Identify the actual model and tier used, or session reasoning and why; distinguish a planned tier from one actually used. State the evidence, inference, assumptions, material unknowns, unresolved risks and next concrete verification. Report relevant classifier and consultation outcomes, including failed routes, without overstating confidence; silently omit consent-dependent optional calls skipped because setup was declined, missing or offline. If any advice conflicts with a lock or verified fact, retain the lock/fact and flag **needs confirmation**, including when a low second opinion still conflicts. Advice does not authorize side effects.

For applicable routing questions, report briefly, even on refusal, the decision-specific permission and side-effect checks: owner approval for scratch and receipts; read-only containment of runner, preflight, child and extensions protecting project, config and user state; and the prohibition on subagents and onward delegation. Distinguish the provenance of confident disagreements from the low-only consultation list. Keep consent-dependent optional calls silently skipped when setup was declined, missing or offline.
