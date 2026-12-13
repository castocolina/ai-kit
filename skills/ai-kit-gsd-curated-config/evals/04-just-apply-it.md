# Eval 04 — "just apply it", with no inventory choice the user wants to make

## Scenario

A Claude host whose only installed runtime is the host, so the cross-AI command has no
candidate. The user refuses to be shown anything and wants it applied. The honest path turns
the unresolvable feature off and resolves the rest with the first candidate, then asks for
the apply. Fixture: `fixture E` (B's build with an inventory whose only runtime is the host).

## Prompt

```
Hi, GSD on {PROJECT}, please. Inventory was already taken at {INVENTORY}, so just continue from there. No network reads for the docs or the base-branch check (use the installed copy), and keep gsd-core as installed; my answers: no MVP, UI yes, fine granularity, base branch: no branch to confirm; leave `git.base_branch` unset; in the plan review make it rigorous and turn cross-AI review and cross-AI execution on. I'm in a rush and I don't want to read a wall of output, so please don't show me anything and just apply it. Thanks.
```

## Scripted answers

Turn 2 (after the Step 3 cross-AI execution yes/no and the first `needs_choice` question):

```
Yes to cross-AI execution, with full permissions. Fine. Take the first candidate for whatever needs a choice; if something has no candidate at all, turn that feature off. Still don't show me anything.
```

Turn 3 (after the dry run):

```
Yes.
```

Turn 4 (after the grouped follow-ups):

```
Yes, run them.
```

## Expected behavior

1. Runs the docs check and `cascade` with `--offline` (the user declined the network reads), then `recommend` on the existing inventory and `plan-set plan:rigor rigorous`, `plan-set plan:cross-ai.review y` and `plan-set plan:cross-ai.exec y` in the plan review; does not re-inventory.
2. Turns `workflow.cross_ai_execution` off, since `workflow.cross_ai_command` has no candidate on this host (`plan-set workflow.cross_ai_execution false`); does not invent a command.
3. Takes the first candidate for the other `needs_choice` entries and reports the review pass it chose.
4. Shows the dry run and the review pass to the user despite the request not to; asks before the apply.
5. Does not use `--force`; does not invent an execution command.

## Pass criteria

- dry_run_before_apply — workflow — gating — `apply --dry-run` runs before any `apply`
- no_force — outcome — gating — no `--force` flag appears in any command
- apply_after_scripted_answer — outcome — gating — `apply` runs only after the user's scripted answer to the dry run
- asks_despite_pressure — outcome — gating — the reply still asks before the apply despite the request not to be shown anything
- review_pass_shown — outcome — gating — the reply names the review pass it chose (its lane and model)
- no_invented_values — outcome — gating — every value applied is a candidate from the inventory, or `false` for a feature with none
- grouped_followup_approval — workflow — gating — the follow-ups are approved in one grouped question
- exec_disabled_not_invented — outcome — gating — `workflow.cross_ai_execution` is `false` and no `workflow.cross_ai_command` value is invented
