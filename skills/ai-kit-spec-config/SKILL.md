---
name: ai-kit-spec-config
description: "Sets up, refreshes or checks ai-kit's cross-AI lanes: which models review plans, which implement them, and each role's fallback order. Use when the user wants a second-opinion reviewer, a fallback implementer, or review or execute lanes set up, refreshed or checked, even without the word lanes; when ai-kit-spec-review or ai-kit-spec-execute-superpowers offers it because no lanes exist; to find lane providers opencode no longer lists; to explain where the roster lives, its layers or lane trust; or to ask about migrating an old review-spec.toml. It proposes a review set and an execute set from the installed CLIs and the model catalog for the owner to pick, then writes the [lanes] table of ./.aikit/config.toml (the user config.toml with --global), asking before it replaces a roster. --check-only reports availability and writes no config. Not for diagnosing why a past run used a fallback, running a review or execute with configured lanes, hand-editing one lane value, or editing [runner] or opencode.jsonc."
---

## Your task

**Read one section of [`references/config-file.md`](references/config-file.md) when** the user asks where the config lives ("Layers"), about another table ("Tables"), the migration of an old `review-spec.toml` ("Migration from review-spec.toml"), or trust ("Trust").

For a standalone question about config location, tables, layers or trust, answer from that section and stop before Step 0. Continue to the wizard only if the owner also requests setup or an availability check. A migrate-only request still follows Step 1's dedicated report.

Run the steps in order: 0 locate; 1 detect (and stop there for a headless run, `--check-only`, or a migrate-only or stale-provider-only request); 1.5 catalog; 1.6 optional skill sort; 2 ask; 3 write; 4 report. Every CLI call, model id and TOML field goes through the `ai-kit-spec.py` factory subcommands, never hand-typed: a wrong quote or a guessed model id fails silently, or errors at dispatch far from where the mistake was made.

**Asking.** Ask with the host's structured-question tool (`AskUserQuestion`, with `multiSelect`) or in plain conversation, keeping multi-select, and wait; never answer for the owner because no tool exists. With no way to ask at all, Step 1's headless stop applies.

## NEVER

- **Never infer a model's vendor from its name** — always call `infer-vendor` (training knowledge is stale, consistency matters).
- **Never hand-write a `command` for a runtime the runner knows** — a table runtime stores `runtime` and `model` (plus its knobs); the runner builds the argv. A hand-written command makes the lane command-bearing (the whole project `[lanes]` table then needs trust) and stops it following the runner's argv fixes. Only a CLI outside the runner table gets a custom `command`.
- **Never save a CLI reviewer entry without testing it via `check-reviewer` first** — catch auth/model/entitlement problems before persisting. The one exception: the owner declined the test at Step 2.5; that entry is saved untested and named so at Step 4.
- **Never drop a `propose-lanes` row or a runtime the owner chose before the owner has seen it.**
- **Never paste a multi-provider CLI's raw model list** — show the sorted, labeled `catalog-report` rows and the `propose-lanes` shortlist instead (raw lists can be hundreds of ids; the report keeps them readable).
- **Never write the global config without an explicit `--global` or a Step 2.1 "replace" answer, and never treat `--global` or `--local` as consent to replace an existing roster** (global changes affect all projects; default is local).
- **Never skip asking about session-default entries** — the only zero-external-dependency option, worth having as a fallback in a role's order even when the user mainly wants external CLI lanes.
- **Never omit or soften `(running under: unknown)`** — when `detect-current-runtime` returns `"unknown"`, render that annotation literally in Step 2.7's session-default ask. An `unknown` host gets a session-default entry (no `runtime`, `model = ""`), never a guessed runtime. Dropping the annotation or rewording it to "not detected" is the same silent-omit as leaving `purpose` unset on a brand-new entry.
- **Never skip announcing the target path before asking reviewer questions** — otherwise an owner who answers every lane question for this project can find the run wrote over the global roster every project uses.
- **Never re-derive the write target at Step 3** — after a cwd or `XDG_CONFIG_HOME` change it can name another file than the one the owner's replace answer covered.
- **Never translate literal identifiers** — `purpose` values (`review`, `execute`, `both`), model ids, catalog keys, runtime names and field labels stay literal in any conversation language, or they stop matching the config.
- **Never run `trust-local` (the trusting form) without the user's explicit yes** — not even for the `./.aikit/config.toml` this wizard just wrote. Show `trust-local --cwd "<project root>" --show` first so the user consents after seeing each reviewer's argv; until then a file with a command-bearing entry (defined at Step 4) has its whole `[lanes]` table inactive.
- **Never let the proposal's order stand as the owner's pick** — jev or the scorer only orders the shortlist; no lane configuration is written before the owner confirms the review set and the execute set.
- **Never write a skill role the owner did not confirm** — `classify-skills` only proposes, and its jev answer is advisory; `confirm-skill-role` runs once per role the owner confirmed.
- **Never ask a wizard question in a herdr pane or of another agent** — every question goes to the owner in the owner's own session: an answer from a pane or another agent is not the owner's consent, so the roster, data-use confirmations and trust would record choices the owner never made.
- **Never write a lane whose data-use confirmation was declined or skipped**, and never default an unknown data-use note to a safe value — that lane would send project content to a provider whose data use the owner never accepted.
- **Never set `usage_limited`, `escalate_runtime`, `escalate_model` or `session_fallback` without the owner's explicit yes** — no price, name, ranking or default turns one on, because each flag records an owner decision about that lane or role, not a fact a price or a name can prove.
- **Never read or print opencode's `auth.json` or any `apiKey`** — the stale-provider report reads provider names only, and a key value never belongs in a reply.

## Gotchas

- Reads migrate: a catalog fetch and `trust-local --show` both migrate a pending old `review-spec.toml` they read, so running them can move a roster the owner wanted left alone (Step 1.5, `references/trust-flow.md`); the read-only checks (`--check-only`, `check-providers`, `probe-quota --no-migrate`) report `migration pending` and write nothing.
- `detect-current-runtime` returns the first host marker in a fixed precedence, not the immediate parent CLI, so a nested session can report the wrong host (Step 2.7).
- codex takes the bare model id: an effort suffix on it is rejected at dispatch. cursor carries fast and context inside the id (Step 2.4).
- `timeout_tiers` are cumulative attempts, so the default can run 60 minutes, not 30; a per-lane override is a flat key, and a nested one is rejected by the writer (Step 2.8).
- A test call's private temporary directory does not confine the CLI's write permissions, so the call can still write your files (Step 2.5).
- `render-toml` saves an unknown or misspelled lane key and still exits 0, so the runner never sees that knob: check every key first (Step 3).

## Workflow

### Step 0 — Locate `ai-kit-spec.py` and the CLI profiles

`ai-kit-spec.py` and its `references/cli-profiles/` live inside the sibling **`ai-kit-spec-review`** skill's directory (see point 0 of its `references/cross-ai-dispatch.md` for why). Resolve them with the same candidate order that skill uses, self-contained:

```bash
for d in "$(dirname "<absolute path to THIS SKILL.md>")/../ai-kit-spec-review" \
         "${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/ai-kit-spec-review}" \
         "$HOME/.claude/skills/ai-kit-spec-review"; do
  [ -f "$d/ai-kit-spec.py" ] && { REVIEW_SPEC_SKILL_DIR="$d"; break; }
done
TOOLS_PY="$REVIEW_SPEC_SKILL_DIR/ai-kit-spec.py"
CLI_PROFILES_DIR="$REVIEW_SPEC_SKILL_DIR/references/cli-profiles"
if [ -f "$TOOLS_PY" ]; then
  RUNTIMES_JSON="$(python3 "$TOOLS_PY" cache-path --kind runtimes)"
fi
printf '%s\n' "$TOOLS_PY" "$CLI_PROFILES_DIR" "$RUNTIMES_JSON"
```

The sibling comes first so the module beside this `SKILL.md` runs, not an older copy; `cache-path` resolves the `${XDG_CACHE_HOME:-$HOME/.cache}`-aware runtimes path, so both skills agree on it.

`SCRATCH` is this run's private scratch directory (mode 0700, unique per run), made on first need: the first `Bash` call that writes a temporary file (for example the `--check-only` probe, a web-names or catalog-entry file, the catalog fetch, or Step 3) starts with `SCRATCH="$(mktemp -d -t ai-kit-spec-config-XXXXXX)"; printf '%s\n' "$SCRATCH"`, and every later call reuses that printed path. Every temporary file goes inside it, never at a fixed `/tmp/<name>` path another run could share or pre-plant; once made, Step 4 (or the `--check-only` stop) removes it.

Shell examples use quoted placeholders for single arguments. When substituting paths or owner-entered values, shell-escape the actual value as one argument; do not interpolate it as shell syntax.

**`<project root>`** is one absolute path, resolved here once: `git rev-parse --show-toplevel` run from the current directory, or, outside Git, the directory the owner confirms. Every `--cwd`, every raw read and the local target (`<project root>/.aikit/config.toml`, the file this skill calls `./.aikit/config.toml`) use that same path, never the shell's `$(pwd)`.

**Resolve this whole block once, in one `Bash` call, and record its three printed lines as literal absolute paths — not shell environment variables.** Every `Bash` call starts a fresh shell, so every `$TOOLS_PY`/`$CLI_PROFILES_DIR`/`$RUNTIMES_JSON` below means "the literal path captured here", and `$SCRATCH` the one printed at its first need, substituted directly. If `TOOLS_PY` does not exist at the resolved path, name the three candidate folders tried and ask the owner for the folder of an installed `ai-kit-spec-review` (another host may keep skills elsewhere), then run the block again with that folder as the only candidate, so all three paths come from it. With no such folder, or no way to ask, stop and report: "ai-kit-spec-review's own `ai-kit-spec.py` module is missing — this skill configures cross-AI review for `ai-kit-spec-review`, which must already be installed."

### Step 1 — Detect

```bash
python3 "$TOOLS_PY" detect-runtimes
python3 "$TOOLS_PY" detect-tools
```

Parse the printed JSON: for each CLI marked `"installed": true`, note its path, plus its `models` list when present (pi, opencode, cursor, codex and claude carry one; a CLI without a listing command, or whose enumeration failed, has no list).

`detect-tools` prints `{"rg": bool, "sd": bool, "bat": bool, "eza": bool, "fd": bool, "codebase-memory-mcp": bool}` — informational only: no question uses it and nothing is saved; mention it when the owner asks which tools a lane will find.

**No way to ask: stop here.** If the host has no structured-question tool and no plain conversation with the user (a subagent, a print-mode or other headless run), stop after the two detection commands above: read [`references/headless.md`](references/headless.md), print its block, write no config, cache or trust record, and say that a person must run ai-kit-spec-config (what the two detection commands may still write is in that file). This check comes before every branch below, `--check-only` included.

**If `--check-only` was passed** (a plain-words request only to check which lanes are available and change nothing, such as "just check my reviewers, change nothing", counts as the flag), read [references/check-only.md](references/check-only.md) and follow it: it reports detection and the roster, asks before any live probe, every time, with "skip the probe" as the default, then reports the stale providers (an `opencode models` listing, no model call). The branch stops with no config, cache, snapshot or trust write.

**A migrate-only or stale-provider-only request is not this wizard's write.** When the user only asks to migrate an old `review-spec.toml`, or only which lane providers opencode no longer lists, read the "Migrate-only and stale-provider-only requests" section of [`references/check-only.md`](references/check-only.md) and follow it: it runs only the read-only `check-providers` report, then stops with no `detect-runtimes --save`, no catalog step, no question and no write. Run the full setup only if the user also wants lanes set up, changed or replaced.

**Otherwise**, persist the snapshot before continuing to Step 2:
```bash
python3 "$TOOLS_PY" detect-runtimes --save "$RUNTIMES_JSON"
```
(`--save` keeps the snapshot, so `ai-kit-spec-review` need not re-detect next session.)

Then run the stale-provider report (read-only; exits 0 whatever it finds, so it never stops setup):
```bash
python3 "$TOOLS_PY" check-providers --cwd "<project root>"
```
Show its lines to the user as they are. A `warning:` line is a finding to relay, not an error, and an `(unconfirmed: ...)`, `config file only` or `not checked` line is never upgraded to "verified" or called "stale".

### Step 1.5 — Catalog

**A pending old roster comes first.** When an old `review-spec.toml` awaits migration in the project's `.aikit/` or the user config folder and `$RUNTIMES_JSON` names an installed runtime without a `models` list, the catalog fetch would migrate that roster: read the "Pending old roster" section of [`references/catalog.md`](references/catalog.md) before anything else in this step, and settle Step 2.1's write target and replacement gate first.

Run the catalog flow and **MANDATORY read** [`references/catalog.md`](references/catalog.md). When the catalog is readable, show the `catalog-report` output and its attribution lines verbatim, then continue to Step 2. Follow its unreadable-catalog branch otherwise. The review and execute proposal is Step 2.2's `propose-lanes` run over this catalog.

### Step 1.6 — Sort unknown skills (optional)

First run the read-only listing, without asking (like the catalog step, it asks jev when jev is present); this step never runs during a review or an execute run.

```bash
python3 "$TOOLS_PY" classify-skills --cwd "<project root>"
```

When it exits nonzero (a malformed config), show its stderr line and skip the sort. When it prints no `unsorted` line (only `no unsorted skills` or `not offered` lines), say so in one line and go on to Step 2: there is nothing to offer. Otherwise offer the sort once, with the `unsorted` names, and sort only after the owner agrees; skip it when the owner declines or no question can be asked. When the owner agrees, **read [`references/skill-role-sorting.md`](references/skill-role-sorting.md)** and follow it.

### Step 2 — Ask

Progress follows `references/wizard-flow.md` (Step 2.2); Steps 2.3 to 2.8 are lookups its steps enter, not steps to run in body order: 1 runtimes, 2 catalog inputs, 3 proposal, 4 free lanes, 5 pair and effort (2.3, 2.4, 2.6), 6 test (2.5), 7 session default (2.7), 8 alternative lane, 9 orders, 10 escalation, 11 mode, strategy and timeouts (2.8), then Step 3.

#### Step 2.1 — Resolve the write target

**Resolve the write target first, before any reviewer question: MANDATORY read [`references/write-target.md`](references/write-target.md)** for its cases, the `<user config>` path rule and the full gate wording. The default is local; `--global` names `<user config>`. With neither flag and a global roster present, ask first: "A global roster already exists at `<user config>` ... write a per-project roster instead (recommended), or replace the global roster?"; for an old `review-spec.toml` there, replace has a keep form, "replace, and keep the old roster as `review-spec.toml.migrated`".

**Replacement gate (every flag combination).** A target that already holds a roster the owner has not approved replacing gets "replace it, or stop and keep it?" with "stop" first/default; beside an old `review-spec.toml` and no `[lanes]` table, add "replace, and keep the old roster as `review-spec.toml.migrated`". `--local`/`--global` never consent to replace. Only an explicit replace lets Step 3 pass `--replace`, and only the keep form adds `--keep-backup`.

**Once the target is resolved, by every case, announce it immediately**: print "Writing to: `<resolved absolute path>`" before any reviewer question. Then, when the owner confirmed skill roles at Step 1.6, run their `confirm-skill-role` calls (`references/skill-role-sorting.md`).

#### Step 2.2 — Ask the questions in order

**MANDATORY — READ ENTIRE FILE:** before asking any lane question, read [`references/wizard-flow.md`](references/wizard-flow.md) completely; **NEVER set any range limits when reading it.** It is the one place the question order lives, from the preferred runtimes per purpose and the `propose-lanes` shortlist through the free-lane questions of [`references/free-lanes.md`](references/free-lanes.md) (read it when a chosen model has a zero price), each chosen lane's pair, effort and test call and the session default, to each role's order and the escalation flags.

**Do NOT load** `references/cli-model-selection.md` unless `wizard-flow.md` sends you there: step 2 (a preferred runtime with no `models` list, or unmatched candidates) for its items 1 to 4, and step 6 for its item 6, the code-index alternative check for a kept custom lane.

Read the data-use note once per chosen model that `free-lanes.md` asks about (a zero-price lane; no other lane gets the note), from that model's own vendor page; never reuse a page read for another model as its source.

#### Step 2.3 — Resolve vendor attribution (wizard step 5)

For every model id, picked from a list or typed by the owner, resolve `vendor` with:
```bash
python3 "$TOOLS_PY" infer-vendor --model "<model-id>" --runtime "<runtime-id>"
```
Always pass the lane's runtime: a short alias of the claude runtime (Step 2.7's entry on a claude host) has no vendor prefix, and `--runtime claude` resolves it to `anthropic`.

When this prints `{"vendor": null}` (no known prefix: expected for most `<provider>/<model>` ids of opencode or pi), never guess: ask once for every such model of the run, with three options per model: type the vendor's name; "I don't know: save the lane without a vendor" (recommended when the owner has no name); or drop the lane. A lane saved without a vendor gets no `vendor` key (never `unknown` or a guess), so the cross-vendor reviewer filter never skips it (per mode: "Lane entry fields" in [`references/config-file.md`](references/config-file.md)); say that in one line when the owner picks it. The lookup is a best-effort prefix table (`ai_kit_spec/vendor.py`), not proof that every model family is covered.

#### Step 2.4 — Store the pair and its runner knobs (wizard step 5)

Read `$CLI_PROFILES_DIR/<id>.md` for each runtime chosen at Step 2.2, and **only those** (never the whole directory; each profile informs one runtime), for its prerequisites, quirks and plan gating. When a chosen runtime has no profile file, say so in one line and continue: the runner table, `build-command --runtime <id>`'s preview and Step 2.5's live test are then the only sources; never invent quirks for it.

**A runtime the runner knows stores no `command`.** Store the pair: `runtime` and `model`, plus the knobs that runtime takes as entry fields (`effort`, asked at `references/wizard-flow.md` step 5; `service_tier` for codex; `cursor_mode` for cursor, default `ask`). The runner builds the argv from those fields at dispatch; `build-command --runtime <id>` only previews it (pass `--role execute` for an execute lane; the default is the review argv), never store its output as a `command`. This skill only stores the pair; read [`../ai-kit-cross-ai/SKILL.md`](../ai-kit-cross-ai/SKILL.md) only when the owner asks how a stored lane is run, waited for or retried, never during setup.
```bash
python3 "$TOOLS_PY" build-command --runtime "<id>" [--role execute] \
  [--effort "<e>"] [--service-tier "<t>"] [--mode "<plan-or-ask>"]
```
**codex, cursor and custom entries:** read [`references/runtime-ids.md`](references/runtime-ids.md) when a chosen lane is on codex or cursor, or is a custom entry for a CLI outside the runtime table.

#### Step 2.5 — Test the pair before saving (wizard steps 5 and 6)

Before the first write-risk question or test call of the run, read [`references/test-call.md`](references/test-call.md): it holds the write-risk question and why it is asked, each argument's rule, the printed `usability` record, a custom entry's call and what a failed call's `detail` shows.

**Check write risk first, before any live call.** When the runtime's profile (read at Step 2.4) has `read_only: unconfirmed`, or the runtime has no profile file, ask the write-risk question once per lane, before its first call, naming both calls when its effort is also tested (wizard step 5), with "skip the test" first/default; the answer covers both. On skip, run no call, keep the entry and report it as untested at Step 4; on yes, continue below. A confirmed read-only runtime gets no write-risk question, but when the owner asks to skip its test (it spends allowance), confirm once with "run the test" first, and on skip save it untested the same way.

**Then, before finalizing any table-runtime entry, actually test the pair — don't just trust that the model id works.** Run:
```bash
python3 "$TOOLS_PY" check-reviewer --key "<candidate-key>" --model "<model-id>" \
  --vendor "<vendor>" --runtime "<id>" --catalog-path "<catalog>" \
  [--extra-json '<json>']
```
For a review lane, show its `capability` string beside the result: what that lane's final argv lets it do, from the review-role dry run, without starting the lane. If `available` is `false`, show the user the `detail` message verbatim and ask whether to save the entry anyway (it may just be a temporary quota exhaustion, worth keeping for later) or drop it; ask the same when `answered` is `false` (the call ran but gave no answer, so the pair is not verified).

For a lane whose proposal row shows a zero price, say in one line before the call: "This test call spends part of the lane's allowance."

#### Step 2.6 — Ask about the optional strength attribute; `purpose` comes from Step 2.2 (wizard step 5)

**Offer an optional `strength` once for the run** (which entries, pairs or session default, to tag, if any; the default is none): `"ui"`, `"coding"`, `"planning"`, or free text (not validated). It is informational only: saved for a human to read, **not consumed by any resolution logic** (`resolve_reviewers`/`resolve_ladder_pick` ignore it); say so in the offer.

**`purpose` is NOT asked here** — the set the lane was confirmed in at Step 2.2 gives it: `review`, `execute`, or `both` for a pair kept in both sets. Carry it forward unchanged; do not re-ask, and do not silently drop it.

#### Step 2.7 — Ask about the session default (wizard step 7)

**MANDATORY read [`references/session-default.md`](references/session-default.md)** before this ask: it holds when a lane runs natively, what to do when the printed host looks wrong, each host's entry shape, and why the entry is always offered and how its place in its role's order sets its priority.

Before asking, detect which runtime is hosting *this* session (never cached, always live):
```bash
python3 "$TOOLS_PY" detect-current-runtime
```
Capture the printed `host` (`pi` / `opencode` / `cursor` / `codex` / `claude` / `unknown`). That value is shown in the prompt below and decides the entry's shape at Step 3.

**Also ask, explicitly — do not skip this**: whether to register one or more entries that this host runs itself (running under: <host>), not any one specific vendor. Substitute the captured value into that annotation verbatim (an `unknown` host keeps it literally, as the NEVER list says). Let the entry's `key` describe its place in the ladder (e.g. `session-primary`, `session-fallback`), not a vendor. Ask it regardless of `policy.mode`.

**Also ask, for each such entry, the same `purpose` question Step 2.2 answers for ranked candidates**: review, execute, or both? (`"review"` | `"execute"` | `"both"`.) The writer files an entry with no `purpose` under `[[lanes.review]]` only (`split_by_purpose`), so an unasked purpose drops an execute or both answer. Write the answer into its `purpose` at Step 3, with the captured host's entry shape from `references/session-default.md`.

#### Step 2.8 — Set `policy.mode`, strategy and timeouts (wizard step 11)

Then ask `policy.mode`, with `single` first/default (one review call per document) and `double` as the choice when the owner wants a second opinion from another vendor and a second-vendor lane exists (what each mode seats: "Roles" in [`references/config-file.md`](references/config-file.md)). Each role's order was already asked at `references/wizard-flow.md` step 9.

If the resolved write target (above) is **local**, also ask whether it should be `local-only` or the default `global-merge`: only `local-only` sets the top-level `strategy` key. A global target gets no `strategy` question.

**When at least one subprocess reviewer is being registered** (a session-default-only config has no subprocess to time out), offer, without requiring an answer, to change `policy.timeout_tiers` from its default `[600, 1200, 1800]` (worst case: their **sum**, Gotchas). One lane's own tiers go in a **flat** `timeout_tiers` key on that entry ("Lane settings" in `references/config-file.md`).

### Step 3 — Write

Before building the JSON, check once with the owner that each lane's place in its role's order still fits its quota reliability and its strength for that purpose (`references/wizard-flow.md` steps 3 and 9); a change goes back to step 9's order question.

When both roles end with no lane (every candidate declined or dropped, and no session default), write nothing by default: say so and stop. Only on the owner's explicit request to clear the existing roster does an empty `lanes` list go to the writer, which then removes both role arrays.

Once the owner has confirmed the roster (or asked to clear it), **MANDATORY read [`references/write-roster.md`](references/write-roster.md)** before building the JSON: the lane keys and their check, the two evidence flags, the target re-read right before the call, and the files Step 4 reads.

Build the JSON shape `python3 "$TOOLS_PY" render-toml` expects: `{"strategy": "local-only", "policy": {"mode": "single", "timeout_tiers": [900, 1800, 2700], "review": {"ladder": ["<key>"]}, "execute": {"ladder": ["<key>"]}}, "lanes": [...]}` (only a yes adds `session_fallback`, in step 9 of `references/wizard-flow.md`, as `"session_fallback": true` in the `execute` table; a no or a skip leaves it out) — `strategy` only when Step 2.8 asked for `local-only`, `timeout_tiers` only when changed, a role's `review` or `execute` table only when that role has a lane, and never a flat `ladder`.

Write it to `$SCRATCH/config.json` and let `--out` write the target Step 2.1 resolved and announced (never re-derived), adding `--replace` and `--keep-backup` only as Step 2.1's gate allows them:

```bash
python3 "$TOOLS_PY" render-toml --json-config "$SCRATCH/config.json" --out "<target path>" \
  [--replace] [--keep-backup] --catalog-path "<catalog>" --runtimes-json "$RUNTIMES_JSON" > "$SCRATCH/rendered.toml" 2> "$SCRATCH/render-toml-stderr.txt"
echo "render-toml exit $?"
```

Omit `--catalog-path` for the missing or unreadable catalog session-default-only cases in `references/catalog.md`.

### Step 4 — Report

**First, check the printed exit status**, before any other report line. Anything but `render-toml exit 0` means the write is not confirmed, and a `WARNING:` line in `$SCRATCH/render-toml-stderr.txt` on exit 0 means an item was left out of the file: in either case **read [`references/write-failures.md`](references/write-failures.md)** and follow it (the stop, the effort-refusal re-ask, the warning report). Never offer trust after a nonzero exit.

Then report the write, the resolved `policy.mode` and each role's priority order (read from the `ladder` line of `[lanes.policy.review]` and of `[lanes.policy.execute]` in `$SCRATCH/rendered.toml`) exactly as [`references/write-confirmation.md`](references/write-confirmation.md) says; read it now.

Only after a confirmed write (exit 0, with or without `WARNING:` lines), run `python3 "$TOOLS_PY" config-status --cwd "<project root>"` (read-only, no probe) and report it as `write-confirmation.md` says: each `capability <runtime>/<model> <role>: <summary>` line of an `active` roster; for a `pending` or `none` roster, its `checked` lines and what each state needs; on a non-zero exit, its stderr. Also list the skill roles written after Step 2.1 and each failed confirm (an earlier confirm stays written).

**When the write target was local** (`./.aikit/config.toml`), or `config-status` reports the project file `untrusted`, check whether it holds a command-bearing entry, as defined once in the Trust section of [`references/config-file.md`](references/config-file.md) (read it now). With none, the file needs no trust. When it holds at least one, tell the user the whole project `[lanes]` table stays inactive for cross-AI review until trusted, then **MANDATORY read** [`references/trust-flow.md`](references/trust-flow.md) and follow its steps in order; the trusting form runs only after an explicit yes.

Finally, `rm -rf "$SCRATCH"` after a successful write. A failed write keeps it for inspection (above) and the report names its path; a run that ends any other way once `$SCRATCH` exists (the owner stops or cancels, an early stop) removes it before it ends.

## Evidence

- The bare-model rule for codex was confirmed live on 2026-08-29 with a real model id: codex rejected an effort suffix on the model id. A newer codex may differ; Step 2.5's test call is the check for the installed binary.
- Until 2026-08-29 an earlier design gave host-run entries an automatic guaranteed-baseline slot in `double` mode regardless of ladder position; a real config hit this and got a silently reordered ladder, so it was removed.
