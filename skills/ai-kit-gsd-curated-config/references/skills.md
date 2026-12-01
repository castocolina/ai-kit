# Skill wiring: resolvable references, trusted roots, refusals and limits

Read when a `skill_unwired` note, a trusted-root `needs_choice`, an `agent_skills` refusal, a plugin
skill or `ponytail_visibility` comes up, or for the limits below. SKILL.md's "Skills" section keeps
the bare-name rule, the `--force`-proof refusal, the jev session gate and the skill-role sort.

## Which references resolve

A skill is wired only through a reference gsd-core resolves, one of:

- a contained project copy (`skills/<name>`);
- a global skill inside the host's global skills dir;
- a global skill an already-configured trusted root covers;
- a global skill linked from an ai-kit install or checkout (detected by two marker skills), paired
  with one `needs_choice` trusted root for that install's skills dir in `~/` form. An ai-kit install
  outside `$HOME` gets no such candidate: it gets the unwired note. The route for its root is
  `gsd-settings`, or gsd-tools `config-set agent_skills_security.trusted_global_roots` (the plan
  accepts only `~/` roots, and this skill never hand-writes config); then re-run inventory and
  recommend.

Every other escaping global skill is **noted unwired**: a `skill_unwired` note naming the cause and
the fix (a project `skills/<name>` copy, a real dir in the host's global skills dir, or a configured
trusted root, then re-run inventory and recommend).

**The install root is machine-specific:** it widens gsd-core's trust to every skill in that dir, so
it stays an explicit approval, and the path is wherever ai-kit is installed (gsd-core drops it where
it does not exist).

## Trusted roots

The plan's `agent_skills_security.trusted_global_roots` entry has one candidate whose `value` is the
whole list — already-configured roots first, then the new `~/` roots. Approve it with that list, or
decline with `plan-unset` (`apply` refuses the plan while agents still hold the skills it covers — see
below). The new root is the machine-specific skills dir of the ai-kit install. A list that drops an
already-configured root is refused; the refusal prints the merged list — re-run `plan-set` with it
(entrypoint and `--plan` included).

## Refusal → action

Each refusal prints its fix; re-run it with the entrypoint and `--plan`:

- a **declined** root (`plan-unset` only prints a note; `apply` and `apply --dry-run` refuse) while
  `agent_skills` entries still hold the skills it covers → the refusal offers two fixes joined by
  "or"; declining means the second one, `plan-set agent_skills.<agent> ...`, which drops those
  skills;
- a reference gsd-core would skip → the printed fix keeps every healthy reference whose bare name
  re-resolves to it: a bare name (the form a fresh plan holds), a `skills/<name>`, and a
  `global:<name>` the inventory still resolves to the global copy. Any other healthy reference (a
  namespaced `global:<plugin>:<name>`, a project path outside `skills/`, a `global:<name>` a project
  copy would shadow) is named for an explicit decision, never dropped or switched.

## Other skill rules

- Unknown installed skills get capped proposals (one per name, wireable only) — never auto-install
  or auto-wire them.
- **`ponytail_visibility`** lists the ponytail skills in each host's global skills root only; on
  claude they usually arrive as plugin rows in `skills`. Report what inventory says.
- **Plugin skills** need install plus layered `enabledPlugins` (user, project, local). Per-key
  layering is **unverified**: entries that rely on it carry an `effect` flag.

## Limits

| Topic | Limit |
|---|---|
| pi hosts | **not live-validated** (the interactive run is pending). Verdict **session-steer (static + mock evidence)**: GSD spawns no named agents on pi; only `model_profile_overrides.pi.sonnet`, a bare id the session provider serves, changes the model, for every request of the project's pi session; `pi.opus`, `pi.haiku`, `model_overrides` and `agent_skills` have no effect there |
| cursor host | validated headless from a cursor-agent session (local install, apply, resolve-model-only chain, 420-check matrix); the user's interactive confirmation is **pending** |
| opencode providers | Providers defined only in a project's `opencode.json` are not candidates |
| effort sync | Skipped for workstream configs on claude and opencode (a codex workstream still gets rows) and for a folder that is the home directory; a linked worktree adds a row for the launch directory; `--config-dir <dir>/<host dir>` value **unverified** |
| agent_skills runtime | gsd-core picks the skills dir and the namespaced-skill rule from the config `runtime` (default `claude`); this skill checks against the inventory `host`. On a host the plan writes no `runtime` for (cursor, pi), whether gsd-core resolves the same dir is **unverified** |
| host as review lane | v2 never proposes it (`recommend` never proposes its slug; `plan-set` refuses it in `review.default_reviewers` even with `--force`; a copied default naming the host is flagged for replacement); v1 `detect-review-candidate` can pick it and `apply-review` has no such check. A deliberate host-CLI lane with another provider is a manual, user-owned `review.reviewer_instances` edit; curated-config neither writes nor validates it |
