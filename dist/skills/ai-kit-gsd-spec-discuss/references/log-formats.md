# Log formats

Read before writing a SPEC Interview Log, a CONTEXT, a DISCUSSION-LOG, an amendment or the
ledger. All artifacts in English.

## Cell format for a jev answer

- `choice 0.NN` — jev answered confidently (`needs_fallback` false); `0.NN` is its winning
  probability.
- `low 0.NN` — jev answered with `needs_fallback` true: low confidence, advisory only.
- `low 0.NN → advisor` — a low item decided after the advisor consultation (`## Deciders`); `forced → advisor` and `error: <code> → advisor` mark a forced answer and an item error decided the same way. The separator is `→`.
- `forced` — jev's answer came back forced (its `forced` flag true); decided as decision-table row 4 says.
- `<first> 0.NN; second opinion <choice> 0.NN` — the first answer, then a second-opinion request on the same item (a low second opinion reads `second opinion <choice> low 0.NN`).
- `none` — jev was not asked this item.
- `not installed` — the `decisions-classifier` skill is not on this host.
- `error: <code>` — the call failed or this item came back with an error; record the actual advice and caller's reasoning. Add ` → advisor` only after a host advisor consultation actually happened.

## Deciders

The caller decides every item; the closed list below records the source of advice or reasoning,
not a transfer of authority. Follow decisions-advisor's SKILL.md; retain these receipt labels.

- `jev confident` — a confident jev answer taken: `choice 0.NN`, or a confident second opinion (`<first> 0.NN; second opinion <choice> 0.NN`).
- `advisor` — advice from decisions-advisor, including its independent advice without a host consultation: record the actual classifier cell (`none`, `not installed`, or the receipt), and `**Advisor:** <why>` with the caller's reason in the Outcome. Use `→ advisor` only when a host advisor consultation actually happened.
- `own reasoning` — `**Own reasoning:** <why>` when only the caller reasoned, including a low item that the decisions-advisor SKILL.md leaves to the caller.
- `default` — a script's rule-based default; this skill never writes it.

The owner's own answer on the interactive path is not a decider row of this list: its Outcome reads
`**Owner:** <answer> (D-<n>)`, and its jev cell reads `none` when jev screened nothing, for example
`| B12 export format | none | **Owner:** CSV first (D-<n>) |`.

## SPEC Interview Log

```markdown
## Interview Log

<Run mode and rounds: `--auto`, <round count, 0 when the workflow skipped the interview> rounds
for the auto path; `interactive`, <round count> rounds otherwise>. Open items went to decisions-advisor;
record any classifier answer and the caller's reasoning. Summaries only, advisory. Rule:
<quality rule branch>.

| Round | Perspective | Question summary | jev (advisory) | Decision locked |
|-------|-------------|------------------|----------------|-----------------|
| 1 | Simplifier | The skill's name? | ai-kit-gsd-spec-discuss 0.89 | `ai-kit-gsd-spec-discuss` (R1) |
| 1 | Boundary Keeper | Delete the Claude subprocess inventory? | delete_all 0.75; second opinion keep_for_review low 0.74 → advisor | **Advisor:** keep it; `review.models.claude` is filled from it |
| 1 | Simplifier | Keep the local cache? | not installed | **Advisor:** keep it; independently advised, and the caller verified offline use needs it |
```

Without the advisor consultation (the decisions-advisor SKILL.md leaves the item to your own reasoning), the same row's jev cell ends `keep_for_review low 0.74` and its decision reads `**Own reasoning:** <why>`; worked example 2 shows that case.

When jev is not installed, keep the jev column and write `not installed` in it, and say so in
the intro line.

## CONTEXT decision entry

```markdown
- **D-14: The spike captures the payload under a scratch `CURSOR_CONFIG_DIR`** (SPEC R5
  amended).
  - <evidence, file:line, live check>
  - **jev overridden** (edit_real_file 0.72): the CLI rewrites the file during use. Second
    opinion scratch_config_dir 0.98.
```

The attribution comes last: one `choice 0.NN` for a confident jev answer taken,
`**Advisor** (jev low 0.NN): <why>. Ledger.` for a low item decided after the host consultation,
`**Advisor** (jev not installed): <caller reason>. Ledger.` for independent advisor advice,
or `**Own reasoning** (jev …): <why>. Ledger.` when only the caller reasoned.

## Updating an existing CONTEXT (never regenerate)

- Header: `**Gathered:** 2026-09-23 (interactive); updated 2026-10-14 (assumptions mode, after
  NN-SPEC.md)`.
- New decisions continue the numbering under `### Added 2026-10-14 (assumptions mode, after
  NN-SPEC.md)`.
- A refined locked decision gets an indented `**Refined 2026-10-14:** …` bullet; its text stays.
- Superseded text: `~~old text~~ *(superseded 2026-10-14, D-NN)*`.

## Cross-phase amendment markup

In the other phase's SPEC/CONTEXT, or in `REQUIREMENTS.md`/`ROADMAP.md`:
`*(amended 2026-10-14, NN D-xx: <one-line fact and its consequence>)*` — appended to the
sentence it corrects, or as an `- *Amended 2026-10-14 (NN D-xx):* …` bullet under a SPEC
requirement. Edge Coverage rows: `~~old resolution~~ *(superseded, D-NN)* new resolution`.

## DISCUSSION-LOG (new)

```markdown
# Phase NN: <name> - Discussion Log (<run mode: Assumptions Mode for the auto path, standard discuss mode (`--analyze --all --batch`) for the interactive path>)

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions captured in CONTEXT.md — this log preserves the analysis.

**Date:** YYYY-MM-DD
**Phase:** NN-slug
**Mode:** <run mode — auto path: assumptions (`--analyze --all --batch`); interactive path:
standard discuss mode (`--analyze --all --batch`) with the user>, jev screening, <quality rule> — add
", code index" only when the brief included the code index block.
**Areas analyzed:** <areas>

## Assumptions Presented

The analyzer was `gsd-assumptions-analyzer` (<model>), with <N> tool calls. <what it ran live,
what it did not>. (Interactive path with no analyzer run: "No analyzer ran; the user answered
the workflow's prompts.")

| Assumption | Confidence | Evidence |
|---|---|---|

## jev screening

Ask decisions-advisor about each open item; record classifier answers only when actually available
and the caller's reasoning. Summaries only; follow the advisor's permissions and privacy rules.

| Item | jev | Outcome |
|---|---|---|
| B10 spike capture | edit_real_file 0.72; second opinion scratch_config_dir 0.98 | **jev overridden**: D-<n> |
| B14 preview | low 0.35 → advisor | **Advisor:** synthetic cache, because the real one holds user data (D-<n>, ledger) |
| B15 offline cache | not installed | **Advisor:** keep it; independently advised, and the caller verified offline use needs it (D-<n>, ledger) |

## Live facts that changed the plan
## Corrections Made
## External Research
```

The Outcome column always names the D-id. "Own reasoning" and "Advisor" rows always say why, and whether they
are ledgered. The jev section heading stays "jev screening" even when jev is not installed; record
`not installed` and the actual source of advice or reasoning.

## DISCUSSION-LOG (existing)

Append, never rewrite:

```markdown
# Update 2026-10-14 (assumptions mode)

**Input:** `NN-SPEC.md` (committed in `<sha>`) and the <date> CONTEXT (D-<first>..D-<last> kept).
```

followed by the same sections as a new log.

## Evidence

- Low-answer outcome amended 2026-11-23 under the former `jev-fast-decision` rule. For low classifier confidence, follow the current `decisions-advisor` SKILL.md.
