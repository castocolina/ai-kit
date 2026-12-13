# Writing the roster (spec-config Step 3)

Read this at SKILL.md Step 3, once the owner has confirmed the roster (or explicitly asked to clear it), before building the JSON. SKILL.md Step 3 holds the JSON shape and the `render-toml` call.

## Lane keys

Read the "Lane entry fields" section of [`config-file.md`](config-file.md): which key each entry carries and when (`vendor`, `purpose`, knobs, flags, `pool` and the data-use keys), beside an example, and the check of every key before the write. `render-toml` keeps an unknown key, a misspelled knob included, and still exits 0, so that check is the only one.

## The two evidence flags

Pass `--catalog-path "<catalog>"` (the path Step 1.5 printed; left out only in [`catalog.md`](catalog.md)'s missing or unreadable catalog session-default-only cases) and `--runtimes-json "$RUNTIMES_JSON"` (the snapshot Step 1 saved with `--save`; no separate snapshot write happens here), so the write checks each effort against the catalog and that snapshot. The proposal ran `propose-lanes --detect`, a live listing that can differ from the Step 1 snapshot: when a lane's effort levels changed in between, `render-toml` refuses that effort and [`write-failures.md`](write-failures.md) re-asks that lane.

## The JSON file

Write the JSON to `$SCRATCH/config.json` (make `$SCRATCH` first, as SKILL.md Step 0 says, when no earlier step made it). `--out` writes the target itself, atomically, creating parent folders as needed; never pipe stdout through a second write.

## Re-read the target right before the call

`Read` the target again (with any old roster beside it that is pending migration). When its roster differs from what Step 2.1's gate showed, other than by a migration an approved step of this run made, show the difference and ask the gate again instead of writing; when a target that had no roster now has one, ask the gate for the first time. A change made between that read and the write is not caught. With `--replace`, `render-toml` first migrates an old roster beside the target and prints one line.

## What the call captures

- `$SCRATCH/render-toml-stderr.txt`: the only place `render-toml` prints its `WARNING:` line for a dropped lane entry; Step 4 reads it.
- `$SCRATCH/rendered.toml`: the whole written file (stdout adds one trailing newline, so compare with `diff`, not `cmp`); Step 4 reads each role's order from it.
