# Confirming the write (spec-config Step 4)

Read this at SKILL.md Step 4, after its exit-status check, for the wording and order of what it prints. `$SCRATCH` is the run's scratch folder and `<target path>` the target Step 2.1 announced.

## Confirmation and orders

Only when the captured file has no `WARNING:` lines, print a plain summary confirming the write, always including the exact absolute path (repeat it even though Step 2 already announced it — this is the confirmation that the write actually happened, not just the plan to do it): "Config written to: `<target path>`." Then, either way, the resolved `policy.mode` and **each role's priority order** as its own explicit numbered list, read from the `ladder` line of `[lanes.policy.review]` and of `[lanes.policy.execute]` in `$SCRATCH/rendered.toml` (what was actually written, which omits any rejected entry), never re-typed from Step 2's confirmed lists — e.g.:

```
Review order:
  1. review-primary
  2. session-fallback
Execute order:
  1. execute-primary
```

never summarized in a sentence, so the owner sees each fallback sequence without opening the file. If an order differs from the one confirmed at Step 2.2, name the missing keys; a role with no lane has no order.

## Other lines

Show every other stderr line (a migration line, a usage-limited role warning, a legacy-order note) as printed. Name every entry saved untested at Step 2.5 ("untested: `<key>` — its availability is unverified") and every entry saved without a vendor at Step 2.3 ("vendor unknown: `<key>` — the cross-vendor filter cannot exclude it").

## config-status

- `active`: show each `capability <runtime>/<model> <role>: <summary>` line, one per lane, review and
  execute lanes alike, in config order.
- `pending` or `none`: no capability line is printed. Relay the `checked` lines: a `pending-migration` or
  `migration-held*` file is named with what migrates or re-saves it ("Migration from review-spec.toml" in
  [`config-file.md`](config-file.md)), and an `untrusted` project file takes SKILL.md Step 4's trust step
  (also after a global write: a user `command` entry can change a project's trust digest).
- A non-zero exit: quote its stderr and say the capability view is unavailable.
- Skill roles sorted at Step 1.6: list each role written (`confirmed <name> role=<role>`), each confirm that
  failed with its stderr (an earlier confirm stays written), and each skill left unsorted.

## Capability lines

The `capability` lines `config-status` prints show that project's effective roster (project over user, per `strategy`), not only the file just written: label them so, and after a global write say when a `local-only` project file hides the saved lanes there.
