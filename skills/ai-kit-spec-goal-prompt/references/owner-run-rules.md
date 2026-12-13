# Owner run rules

The seven optional answers fields of an owner's run rules, and what to do on a length refusal.

Load when: a source states an owner field (the user's request, the project's `AGENTS.md`, or a rails
file the user names) at SKILL.md §3, or render refuses with `more than 60 rule lines`.

## The fields

Each field is absent by default. An absent field (or `null`, except `turn_cap`) leaves the default
wording. A wrong type or an empty value exits 2 naming the field, never its value.

- `push_after_fold`: `true` makes the cleanup rail fold the commits, push the working branch, then
  merge it into the main checkout and push that; no "never push" text remains. In both variants
  the next rail line says that where the project's rules reserve main for their own merge flow,
  the run leaves main alone (no merge into it, no push of it) and reports the branch to merge.
  Name both lines when you relay the flag.
- `leave_main`: `true` makes this run leave main alone whatever the project's rules say: the
  cleanup rail merges nothing into main, pushes nothing (with `push_after_fold`, it folds and
  pushes the working branch only), reports the working branch to merge and keeps it and its
  worktree. Set it when the user asks that this run not merge.
- `turn_cap`: a whole number from 1, used exactly in the file's STOP IF rails. The `/goal` pointer
  has no independent turn-limit clause, so enforcement depends on the host following those rails;
  whether it follows the pointer is unverified. `null` means no turn cap anywhere. Absent means
  40 turns per work item with a total of never below 60: `max(60, 40 × items)`, where items are
  the phases, else the plans, else one free-text task.
- `models`: `{"planner": {"model": "...", "effort": "..."}, "executor": {"model": "...", "effort":
  "..."}}`; one RULES line names both.
- `review_lens`: `{"name": "...", "skill": "...", "questions": "..."}` (`questions` optional;
  `skill` may be `plugin:skill`); one RULES line gives the lens to the planner and each reviewer and
  names the review skill.
- `phase_end`: a list of short steps. For GSD, ORDER gets "For executed phases only. Each phase ends
  with, in order:" and one numbered line per step. Apply them only after actual in-scope execution,
  not to verify-only or blocked phases. For superpowers plans the lead says each plan; for free text,
  the work.
- `report_language`: for example `"Spanish"`. REPORT says to write the report in it; files stay in
  the project's language.

## Sourcing and condensing

- Copy a field only from a source that states it, and say in the relay which source set it.
- Condense each phase-end step to one short line. When a step cannot fit one line without losing a
  condition, keep the condition and cut the explanation, and name the shortened step in the relay.

## When render refuses for length

A cross-AI (not native) GSD render already uses most of the 60 rule lines (the cross-AI checks and
reviewer lines), so two or three owner fields can pass the cap and every owner field set usually
does; render then refuses with `more than 60 rule lines`. A native render has a few lines more room. Shorten the wording of the owner fields without changing
any rule (a step's condition, a number, a name), then render again. If the rules still do not fit,
report the cap and the fields involved, and leave the file unwritten. Never drop or weaken an
explicit owner rule to fit. Keep an explicit `turn_cap: null` (no cap) as it is: removing the key
would bring back the default cap, which is a different rule. The owner decides which rule may
change, or whether to split the work into separate prompts.
