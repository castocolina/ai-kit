---
phase: 44-curated-config-writes-the-agreed-settings
plan: 05
subsystem: curated-config skills by role
tags: [skills, role-table, preservation, classify-offer, write-boundary]
requires: [44-04]
provides:
  - "roles.SKILL_ROLE_AGENTS: review_lens -> gsd-code-reviewer; edit_lens -> gsd-planner, gsd-plan-checker; ui_lens -> gsd-ui-researcher, gsd-ui-checker, gsd-ui-auditor (other roles serve no agent)"
  - "inventory fields skill_seed ([{name, role}], skill rows of the shared table in row order) and skill_classifiable (names the shared classifier offers), present only when their modules load (_seed_order, _classifiable)"
  - "skill_wiring.py (pure; imports typing + roles, skills): RoleInputs(seed_order, host, classifiable), WiringResult(adds, kept, notes, classify) with rows {agent, skill, role, ref, root_kind}, MergeLimits(agents_known, cap), MergeResult(lists, keeps, notes, whys, shown=None); ref_name, skill_items, current_lists, role_of, host_rows, role_assignments, merge_wiring, shown_names, classify_note; texts NO_AGENT_TEXT, NO_SKILLS_TEXT, CLASSIFY_TEXT, UNSCREENED_TEXT, UNCARRIED_TEXT, UNKNOWN_AGENT_TEXT, KEEP_WHY"
  - "recommend._role_wiring(ctx, resolved) in _skills_layer: role whys appended to agent_skills entry whys; op keep entries (why KEEP_WHY) for merged.keeps; plan note kinds skill_role_note and classify_offer"
  - "skills.proposals(affinity, inv, allowed=None): a name outside allowed (MergeResult.shown) is never printed"
  - "apply: SKILLS_CHANGED_WHY, _unseen_skills_change(row, inv), _skills_changed_problem(inputs, config_path) in preflight (refusal '<keys>: config changed since the inventory; re-run inventory and recommend'), the hold in diff_entries (created config: copied list kept, listed under owner_kept), _reconcile_candidate never unsets agent_skills.*"
affects: [44-06, 44-08, 44-10, 44-11]
key-files:
  created:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skill_wiring.py
  modified:
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/roles.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/inventory.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skills.py
    - skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py
    - tests/test_curated_config_skills.py
    - tests/test_curated_config_apply.py
    - tests/test_curated_config_recommend.py
    - tests/fixtures/curated_config_v2/golden/*.json (17)
metrics:
  tasks: 3
  commits: 3
---

# Phase 44 Plan 05: skills by role Summary

GSD agents now get skills by responsibility. The inventory records the shared role table's skill rows (`skill_seed`) and
the unsorted names the shared classifier would offer (`skill_classifiable`). The new pure module `skill_wiring.py` lists
the host skills the affinity layer could wire, with their role (host or shared `agents` scan row, then the seed), and
proposes, for each agent a role serves whose current list holds no skill of that role, the first present host skill of
that role in seed row order. A skill absent from the host is never proposed; an unsorted skill appears only in the
`classify_offer` note (`classify-skills --cwd "<target>"`) when the classifier offers it, otherwise in a count note that
prints no name; a role that serves no agent gets a `skill_role_note`; a host with no wireable skill gets
`no host skills found on <host>: no role assignment`. Family wiring from `skill_affinity.json` stays.

Preservation rule (adds only), for every `agent_skills.<agent>` entry the plan writes: the role add first, then every
current item in its order (a string is a one-item list), then the family adds that fit the rigor cap (the cap limits only
family adds). A current list with an item that does not map back to a host skill name (a path such as a project brief, or
a non-string item) becomes an `op: "keep"` entry with no add and, when a role add was refused, a `skill_role_note` naming
the skill only; an agent whose list holds a path item therefore gets no automatic role add. Every current list the plan
would not otherwise write is a keep entry too, so reconcile never unsets it. An agent gsd-core does not know gets no role
add and a note. `skills.proposals` prints only `MergeResult.shown` names when the inventory carries the seed.

At the write boundary, apply compares each `agent_skills.*` write with the value the inventory recorded: on an existing
config a list changed after the inventory refuses the dry run and the apply before any write with
`<keys>: config changed since the inventory; re-run inventory and recommend`; on a config apply creates, a list
`config-new-project` copied from the user defaults is kept (reported under `owner_kept` with `SKILLS_CHANGED_WHY`), and
`reconcile_writes` never unsets an `agent_skills.*` key.

## Commits

- `ee7245c` feat(44-05): assign skills to GSD agents through the role table
- `834d33e` test(44-05): pin role assignments and the classify offer
- `176a7d1` feat(44-05): keep wired skill lists at the write boundary

## Lane history

pi `router-env/my-coding` through the project runner, one fix-up lane per task from the start (anchors checked first,
`tmp/run-2026-11-23/anchors-44-05.md`, one correction: the created-config pattern test lives in
tests/test_curated_config_defaults.py): lane a (Task 1) ok in 459 s, lane b (Task 2) ok in 202 s, lane c (Task 3) ok in
365 s; each `status=ok attempts=1`, committed once (lanes a and c fixed ruff line-length findings before committing;
lane a's first commit attempt was stopped by the hook on four long lines, then committed).

## Checks (run by the chunk agent)

- Plan verification at 176a7d1, in pairs: skills 136, recommend 148, golden 15, inventory 117, apply 138, plan_edit 119,
  defaults 41, ai_kit_gsd_curated_config 106, gsd_curated_eval 319, arch 120, arch_hardcoded_models 23,
  skill_text_history 45, plus curated_config_e2e 21 and curated_config_apply_e2e 12 (the write boundary changed): all ok.
- Every acceptance grep of the three tasks printed its expected count; `skill_wiring.py` imports only `typing` and
  `from . import roles, skills`; each commit subject matches the plan.
- Goldens: the chunk agent's own check (`tmp/run-2026-11-23/c3-44/golden-check-05.py`, the plan's golden_diff rules
  against d7a7b9b) found 17 of 17 files changed only by allowed rows and no `agent_skills` entry lost: the three claude
  goldens gain `agent_skills.gsd-plan-checker = ["ponytail"]` (why `role edit_lens: ponytail`), role whys on the
  reviewer and planner entries (values unchanged) and a `classify_offer` (ponytail-gain, ponytail-help, react-dev); the
  four codex goldens gain a `classify_offer` (react-dev); the ten cursor, opencode and pi goldens gain the
  `no host skills found` note.
- The chunk agent read the Task 2 and Task 3 test bodies against the plan's assertion lists (the eight `TestMergeWiring`
  literals, the full diff-row equalities of the keep tests, the six purity raisers, the refusal test's code 2, text, empty
  config-set list, unchanged config and no backup or marker): none dropped or loosened.
- The write-boundary guard compares with the value the inventory recorded (`existing_config.values`), as SPEC amendment
  12 and the plan say, not with the plan row's `existing` as the cycle-2 review triage worded it.
- Removed test lines: only the three tuple lines the plan extends (`ALLOWED_RELATIVE_IMPORTS`, the purity module tuple,
  `_NO_WRITE_MODULES`); Tasks 2 and 3 removed no line. No extra test path was needed (`extra-paths.txt` empty).
- Scope: `git diff --name-only d7a7b9b HEAD` (the plan base) lists 26 paths, all in `files_modified`.
- Gates at 176a7d1: unit+arch under orch-guard `219/219 modules passed` (peak 7 runner processes, nothing killed);
  `make ruff`, `make pyright`, `make vulture`, `make pylint` Passed; the deferred
  `tests.test_ai_kit_gsd_curated_config_matrix` (the only curated-config e2e module over the 60 s commit budget in
  `E2E_RECORDED_SECS`: 146 s; apply_e2e 29 s and curated_config_e2e 11 s run at commit) was run under the guard at the
  clean HEAD: 35 tests ok in 162.9 s, `1/1 modules passed`; `make check-dogfood` after this SUMMARY.
- SKILL.md is not touched by this plan (ai-kit-gsd-curated-config SKILL.md stays 465 lines, body 461 lines).
- Real-config audit after each lane: only host-session paths (`~/.codex` logs and models cache).

## Deviations

- Lane a removed `tmp/p44-05/` (with `plan-base.txt`) at its end; the chunk agent recreated `plan-base.txt` (d7a7b9b) and
  an empty `extra-paths.txt` for the Task 2 and Task 3 scope checks.
- Module and function docstrings in `skill_wiring.py`, `inventory.py`, `recommend.py`, `skills.py` and `apply.py` are
  shorter than the plan's wording (line length); behaviour is as the plan states.
- The created-config test checks the two copied lists one by one (the plan's assertion form); apply also writes the other
  planned agent lists there.
