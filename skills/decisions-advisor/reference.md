# Decision rubric and JEV-14

## Clarity score

Score the initial decision framing before selecting a route. After an actual candidate answer exists, rescore its justification against the supplied evidence, not the model's own assertion that it is correct. Do not invent a candidate to inflate the initial score: score justification 0 until one exists. Use only the anchored values 0, 10 or 20 independently for each dimension; choose the lower anchor when between descriptions.

| Dimension | 0 | 10 | 20 |
| --- | --- | --- | --- |
| Objective | No identifiable decision or goal. | Decision identified, success criterion vague. | Decision and observable success criterion explicit. |
| Evidence | Essential facts absent or unsupported. | Some relevant facts supported, material gaps remain. | Relevant claims supported and essential facts available. |
| Constraints | Limits and permissions unknown. | Some limits known, material limits unresolved. | Applicable limits, permissions and locked decisions explicit. |
| Alternatives | No actionable options identified. | Options named but their differences unclear. | Viable options and decision-relevant differences explicit. |
| Justification | No candidate answer or no evidence-based reason. | Candidate has a relevant reason but material tradeoffs unaddressed. | Candidate ties evidence and constraints to the choice and addresses material tradeoffs. |

Each dimension has equal weight: sum the five 0–20 values for a 0–100 score. **0–40 hold:** material framing or reasoning gaps; seek essential facts or withhold unsafe advice. **50–70 review:** identify and resolve material gaps, or qualify advice. **80–100 clear:** framing is substantially explicit; if no candidate exists, 80 can mean clear framing with justification pending. A clear candidate assessment requires a grounded answer with evidence-based justification; still check risk and permissions. This is a heuristic, not a probability, calibration, confidence measure or authorization gate. Missing essential evidence or permission overrides any score; never proceed as though a high score supplies either.

Example: For a reversible internal button label, the owner wants the label matching the style guide; options are Save and Apply, and the supplied guide explicitly prefers Save. No other constraints are supplied. Candidate: “Choose Save because the guide prefers it; Apply is understood but departs from that rule.” Objective 20, evidence 20, constraints 10 (other limits unknown), alternatives 20, justification 20 = 90/100, clear. The choice remains subject to any missing essential permission. Before that candidate existed, justification was 0 and the framing score was 70/100, review. If all applicable constraints and permissions were also explicit, the initial scores would be 20 + 20 + 20 + 20 + 0 = 80/100: clear framing, with candidate justification still pending.

## Starting tier

Evaluate clarity alongside consequence, reversibility and complexity independently; choose the lowest adequate suitable available route rather than mechanically advancing for one missing detail. A high clarity score does not reduce severe risk.

| Tier | Typical starting conditions |
| --- | --- |
| Haiku/Luna | Local, well-evidenced, unambiguous choice; cheap to reverse and minor consequence; one straightforward tradeoff. |
| Sonnet/Terra | Several interacting tradeoffs or moderate ambiguity, with adequate evidence; reversible at some cost or moderate consequence. |
| Opus/Sol | Difficult multi-constraint reasoning, substantial uncertainty despite useful evidence, costly reversal, or high consequence. A clear but technically difficult high-impact decision can start here. |
| Fable/Astra | Exceptional complexity or consequential, hard-to-reverse choices where errors have severe impact and lower tiers are insufficient; evidence still must support advice. |

Sparse evidence does not justify inventing an answer or automatically sending it to a stronger model. Ask the one essential question if appropriate; otherwise qualify or withhold advice. A model's family label alone does not verify capability or availability. Discover actual live-supported models through the host's available listing; use only a verified capable, allowlisted native selector or an explicitly configured, installed route with permission. Check supported selector syntax, privacy and side effects. Follow `ai-kit-cross-ai` for an authorized external route only when the owner pre-authorized scratch and receipts and approved read-only containment of runner, preflight, child and extensions; confirm side effects stay in scope. If authorization, containment or no-recursion enforcement is unavailable, skip unsafe external models. Never assume aliases exist or create a runner. Report the actual route. Route selection and escalation also follow SKILL.md.

## Operational route report

For each decision, make the applicable checks and report their outcomes:

- Name the suitable **starting tier**, including when session reasoning is the actual fallback. Distinguish a planned or simulated route from a real call; never invent a call or availability.
- Identify applicable safety, privacy, permission and authorization constraints. For an external route, check the model and selector, egress and side effects; require owner-approved scratch and receipts and read-only containment of the runner, preflight, child and extensions. Keep project, configuration and user state read-only. Skip the route if any required authorization or containment is absent.
- Forbid subagents and onward delegation by consulted models; skip a route if this cannot be enforced.
- Use a useful, available, authorized local typed classifier first, after the stream, state, cache, egress and temporary-write containment checks in SKILL.md. The current client appends dispatched items to `${XDG_STATE_HOME:-~/.local/state}/ai-kit/jev-answers.jsonl` and may write capability records under `ai-kit/jev/` in that state base; probes may also fetch upstream. Check the installed client for changes and confine writes to explicitly permitted temporary state, or skip. Its consent record is under `${XDG_CONFIG_HOME:-~/.config}/ai-kit/jev-consent.json`; do not write it here. If the classifier later becomes unavailable, continue with independent offline reasoning without reasking about setup or consent. Preserve the silent skip for consent-dependent optional calls when setup was declined, missing or offline; otherwise report relevant failures and their consequences.

## Classifier states and host consultation

Complete this step's classifier calls first, including any permitted second opinion. Use the classifier's current documented result shape; the legacy shapes below specify the distinction when encountered. A screen call answers at least one item only if it has an actual answer; a ladder answers at least one when a backend column holds a choice. Disabled, unavailable, nonzero exit, a ladder `client_status`, or a call with no answers is total failure, not a collection of low items. An old client without the needed ladder is unavailable for that path. Decide yourself; do not invoke the host advisor for total failure. Consent-required is a distinct state; the advisor, not the classifier's generic prompt, owns the decision to ask. Ask only if essential and within the single-question budget; skip optional remote-only or additional classification when that budget is spent or independent reasoning suffices. Ask about Jev/Laya setup at most once per session; silently skip consent-dependent optional calls when declined, missing or offline, and proceed independently. Do not record consent here.

In a call that answered something, classify each item:

- **Confident:** an answer not marked `needs_fallback` (ladder: a confident `decided_by` rung). Retain it as advisory evidence, not an automatic verdict.
- **Attempted-low:** screen answer with `needs_fallback: true`, including forced; or an error with an attempted rung in `trail`. For ladder, `decided_by: own_reasoning` plus at least one backend answer or error. A trail records an attempt, not proof of receipt.
- **Unattempted:** no trail on a screen error, or all ladder backend columns null. Reason independently, not as low.
- **Invalid:** rejected before backend dispatch, such as ladder `invalid_input`, including duplicate or unsafe IDs. Repair explicitly if appropriate and authorized, not as low; otherwise reason independently.

Use the input order (ladder's `order` maps positions to item keys). A low second opinion is part of the same step's list. Never re-ask the classifier for a better result after this step's consultation.

For the optional host advisor call, **all** must hold: the transcript is already shareable with the separate model under the owner's permissions; the latest session probe says `advisor_fallback.on: true`; the host advisor tool is visible in the actual tool list; at least one item was answered; and there are attempted-low items. If a grant or first-run answer changed settings, a fresh authorized probe is needed. Missing, false, invalid or unknown switch, an unauthorized probe, missing tool, sensitive transcript or no low items means skip; say why unless this is a consent-dependent optional call skipped because setup was declined, missing or offline. The host advisor may receive the entire transcript, including tool results; a sanitized list does not sanitize that transcript. Do not seek consent merely to make optional consultation possible when independently reasoning suffices.

Before the one call per step, visibly list only attempted-low items in input order, with their low top value, forced status or error; list only summaries already in the conversation. Do not fetch or paste more material. Then invoke the visible host advisor once for the whole list. If it declines, fails or has no usable advice, do not retry in that step; decide independently. Decide every item yourself, including those not listed. Identify the decider as `jev confident` (the historic persisted label for a confident classifier result), `advisor`, or `own reasoning`; deterministic script consumers without a tool path retain their `default` rather than pretending an advisor was called. The log cell for `advisor` is `low 0.NN → advisor` (also `forced → advisor` and `error: <code> → advisor`); the separator is `→`, never `->`.

If confident classifier advice conflicts with a lock or verified fact, a permitted classifier second opinion may be useful; do not request it automatically. Before asking for consent or calling for a second opinion, visibly name the item, conflicting value, provenance (backend or `decided_by`), reported `top` if present, and the exact locked value or verified evidence it contradicts. Distinguish session and lasting consent: this workflow cannot grant or record lasting consent. A lasting-consent-only path requires an existing grant; otherwise report it unavailable. The owner or a separately authorized workflow must configure lasting consent before any later attempt. If consent is essential and the question budget permits, ask once for session consent only where the installed client accepts it without writes, naming the backend and host, summaries only, and the revoke command. The current ladder and off-loopback Laya require a recorded grant; a direct TypeSafe screen can accept session consent. Retain the lock/fact unless verified otherwise. If any second opinion or host advice still conflicts, retain the lock/fact and mark **needs confirmation**; do the same when a second opinion is unavailable or declined.

## Invalid fallback setting

If a probe reports `invalid_value:advisor_fallback`, the effective switch is off. Report the exact `problem` from the probe, skip the advisor, and state your own reasoning for every affected item. Identify the source layer from the probe/config evidence without exposing values or guessing. Explain that `config set` writes only the user `config.toml`; project `./.aikit/config.toml` overrides that setting, so a project-layer error needs correction there by the owner or an authorized workflow. An unreadable layer also needs owner attention. Do not write either file or claim a user-level fix overrides the project. Continue with independent reasoning.
