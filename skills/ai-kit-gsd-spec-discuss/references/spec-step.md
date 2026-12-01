# Spec step: Edge Coverage and a reused SPEC

Read before spec-phase's edge-coverage step (its Step 5.5), and when the workflow reuses an
existing SPEC. `<S>` and `<REPO>` are the SKILL.md §0 step 1 literals.

## Edge Coverage floor

spec-phase builds its own requirements JSON and runs its engine before Step 6 writes the SPEC;
`edge_floor.py` reads the SPEC file instead and builds each requirement's text from its title
and every body line, so the two floors can differ. Use one floor only:

1. At Step 5.5, write the SPEC's `## Requirements` into `<SPEC>` first.
2. `python3 "<S>/edge_floor.py" floor <SPEC>`, in place of the workflow's own engine call.
3. Resolve each floor row: ✅ covered, 🧪 backstop, or ⛔ dismissed with a reason (the last only
   on the user's answer; `--auto` never dismisses). Mark any row you add with `(added …)` in the
   Resolution cell.
4. Leave every `unclassified` row `⚠ UNRESOLVED`, even when an interactive user specified it (tell
   the user so: `check` refuses any other status for it).
5. `python3 "<S>/edge_floor.py" check <SPEC>`: exit 0 passes, exit 1 is drift (fix the table).
   Amending a requirement's text later changes its floor: re-run `check` after every amendment.

`edge_floor.py` sends only the requirement text, never the `text_en` translation that spec-phase
adds when `response_language` is set, so non-English requirements can classify to fewer shapes.
Log the floor's actual `unclassified` rows (their count) in the Interview Log; the
`⚠ UNRESOLVED` rule applies only to the rows the engine marks `unclassified`.

Exit 2 prints a JSON `error` on stderr:
- a requirement-format error (`numbered requirement without a **bold** title`,
  `duplicate requirement id`, `no requirements extracted`): fix the SPEC's `## Requirements` and
  run the command again;
- node or the engine missing, the engine failing (`edge-probe exited <N>`) or a malformed engine
  row: fail closed. Stop the whole run as an early stop (SKILL.md § End of range), and never write the table by
  hand.

## A reused SPEC

On the auto path the workflow's `--auto` picks Skip for an existing SPEC and skips its commit
step; on the interactive path the user's Update/View/Skip answer decides. A reused SPEC whose
`check` exits 1: fix its Edge Coverage table, run `check` again, and commit the SPEC on phase N's
unit with the resolved GSD command `query commit "docs(<N>): ..." --files <SPEC>` before discuss.
