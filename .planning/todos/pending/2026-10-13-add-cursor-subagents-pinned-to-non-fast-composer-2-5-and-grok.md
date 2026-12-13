---
created: 2026-10-13T17:14:21.797Z
title: Add Cursor subagents pinned to non-fast composer-2.5 and grok
area: agents
severity: minor
resolves_phase: 54
files:
  - ~/.cursor/agents/
  - ~/.local/share/cursor-agent/versions/2026.10.01-e373342/1623.index.js
  - skills/ai-kit-spec-review/ai_kit_spec/commands.py:116
---

## Problem

When Cursor (cursor-agent) spawns subagents, only a few agent definitions are available, and they allow only a few models. One of them runs on `composer-2.5-fast`, which the user measured at roughly 5× the token spend of the non-fast model. The user wants subagents that run on the **non-fast** models: `composer-2.5`, and a non-fast grok.

Facts checked on 2026-10-13 (cursor-agent 2026.10.01-e373342):

- **No custom agents exist yet.** `~/.cursor/agents/` and ai-kit's `.cursor/agents/` are both empty.
- **Cursor also reads `~/.claude/agents`,** where the 35 GSD agents live. Per research 07, Cursor's GSD conversion keeps only name and description, so tool lists and models are ignored.
- **The fast default lives inside the cursor-agent bundle,** not in user files. `1623.index.js` maps `composer-2` → `composer-2.5` and `composer-2-fast` → `composer-2.5-fast`.
- **Non-fast models on this account** (`cursor-agent --list-models`):
  - `composer-2.5`
  - `grok-4.7-low` / `-medium` / `-high` / `-xhigh`
  - `cursor-grok-4.6-low` / `-medium` / `-high` / `-xhigh`
  - `cursor-grok-4.5-high`

  Every one of these has a `-fast` twin. `auto` is the account default.
- **The user's interactive shell function `cursor-agent` injects `--model gpt-5.6-sol-high`** when no `--model` is given. Scripts don't see shell functions, so subprocess calls must always pass `--model`.

## Verified 2026-10-13 (live, cursor-agent 2026.10.01, parent `--model auto`)

- **Frontmatter the bundle parses** (`index.js`): `name`, `description`, `model`
  (default `inherit`), `force-default-model`, `readonly: true`, `background`,
  `tools` (comma list). Cursor's own create-subagent skill documents only the
  first two.
- **A per-agent pin works.** `.cursor/agents/composer-worker.md` with
  `model: composer-2.5`: the Task call ran `custom:composer-worker` with
  `"model":"composer-2.5"` and created the file (20 s).
- **A per-call model works too.** An agent with no `model:`, invoked with "set its
  model parameter to grok-4.7": the Task call carried `"model":"grok-4.7-high"`
  and created the file (67 s). The Task tool has a `model` argument, so one
  generic agent can take the model as a parameter.
- **Variant resolution uses `~/.cursor/cli-config.json` `modelParameters`.** The
  user stores `composer-2.5: fast=false` and `grok-4.7: reasoning_effort=high,
  fast=false`; `grok-4.7` resolved to `grok-4.7-high`, with no `-fast`.
  Unconfirmed: the non-fast billing itself. The stream shows no fast flag, so
  check one run in the Cursor usage dashboard.
- **The built-in explore subagent has its own knob:** `cli-config.json`
  `subagentModels.explore` / `exploreSubagentModel` (`default` or `inherit`, or
  a model via `/config`).
- Scratch test workspace:
  `scratchpad/cursor-subagent-test/` (session e987e526).

## Solution

Approach hints (see Verified above):

1. **Confirm the schema.** Check Cursor's custom-subagent frontmatter in the official docs (name, description, `model`, readonly or tools fields, and whether `model` accepts exact ids like `composer-2.5` / `grok-4.7-medium` or only aliases). Also check how Cursor resolves the same name across `~/.cursor/agents`, project `.cursor/agents` and `~/.claude/agents`.
2. **Create a minimal set of user-level agents** in `~/.cursor/agents/*.md`, for example:
   - `composer-worker` (`model: composer-2.5`), general implementation;
   - `grok-worker` (`model: grok-4.7-medium`), an alternative implementer or reviewer;
   - optionally a read-only `composer-explorer` for search and exploration.

   Keep each body short, with no heavy instructions. Verify live that a parent session delegates to them and that each run uses the pinned model and not `-fast` (check usage or the model id in the transcript).
3. **Decide ownership.** These are our own agents, so ai-kit could ship them like its skills, with `tools/setup.py` linking them into `~/.cursor/agents`. Check against the scope split in memory: tools-installer owns third-party sets only.
4. **Coordinate with v1.3 Phase 18.** The curated `cross-ai.mjs` cursor block already pins `--model`. The new agents cover Cursor's *in-session* subagents, which `cross-ai.mjs` does not.
5. **Look for a fast-default override.** Check whether Cursor's built-in subagents (explore and similar) can be overridden to a non-fast model by config, which would be cheaper than custom agents.

- *Note 2026-11-23 (39.1):* the grok half of this todo is a model pin (`cursor-agents/grok-worker.md`, a Cursor subagent pinned to a grok model) and is kept; Phase 39.1 removed only the grok runtime. The rest of this todo stays pending for its own phase.

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY
Items:
1. Confirm the custom-subagent frontmatter schema -- HOLDS -- evidence: todo "Verified 2026-10-13" section (live, recorded); cursor-agents/composer-worker.md:1-5 uses name/description/model; phase/commit: 21-02 (009f1ff, with bundle-rule tests)
2. Create composer-worker (composer-2.5) and grok-worker (grok-4.7-medium) -- HOLDS -- evidence: cursor-agents/composer-worker.md:4, cursor-agents/grok-worker.md:4; phase/commit: 21-02 (009f1ff)
3. Live check that delegation runs the pinned model, not -fast, confirmed in the usage dashboard -- OPEN -- evidence: STATE.md:279 (Phase 21 human_needed, 21-INTERACTIVE-CURSOR.md steps 1-4); REQUIREMENTS.md:909-913 FEAT-02 unchecked (owner confirms one non-fast run)
4a. Ownership decided: ai-kit ships them -- HOLDS -- evidence: README.md:81; cursor-agents/ in the repo (009f1ff)
4b. setup.py links them into ~/.cursor/agents -- DROPPED -- evidence: README.md:81 (Cursor CLI reads only a project's .cursor/agents; "never link the directory; owner decision 2026-10-18")
4c. Automated per-file linking into a project's .cursor/agents -- OPEN -- evidence: README.md:81 (manual `ln -s` until backlog 999.7); FEAT-02 REQUIREMENTS.md:909-913; ROADMAP.md:1510 Phase 54
5. Coordinate with Phase 18 cross-ai.mjs -- HOLDS (note only) -- evidence: README.md:81 places them as in-session subagents, separate from the runner
6. Fast-default override of Cursor's built-in explore subagent -- OPEN -- evidence: rg "exploreSubagentModel|subagentModels" outside .planning and tmp finds nothing; FEAT-02 "explore subagent model knob is checked and recorded"
7. Grok half kept after the grok runtime removal -- HOLDS -- evidence: todo line 70; .planning/phases/39.1-remove-the-grok-runtime-inserted/39.1-CONTEXT.md:26, :93, :110; ROADMAP.md:1014 (39.1 SC3); phase/commit: 39.1 (39.1-10)
Open items: automated per-file linking with selection, explore-knob check, owner's non-fast dashboard confirmation (all FEAT-02, Phase 54).
