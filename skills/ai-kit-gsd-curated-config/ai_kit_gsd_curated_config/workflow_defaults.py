"""D-07 workflow-flag defaults bundle (Phase 7). `WORKFLOW_DEFAULTS` is a fixed, literal
dict sourced from THIS project's own `.planning/config.json` `workflow.*` section as it stood on
2026-09-10 (D-07's "point-in-time baseline, not a live lookup" -- re-confirm the literal values
below still match if this plan is re-run later; they are not re-derived from that file at run
time, and no test or production code in this skill ever opens that real path).

EXCLUDES exactly five `workflow.*` keys, on purpose, so this bundle can never double-write a key
another task/plan already owns:
  - `ui_phase`, `ui_review` -- written by THIS plan's own frontend-detection task
    (`cli.py apply-workflow-defaults`'s `--ui-phase`/`--ui-review` flags), from
    `frontend_detect.detect_frontend_present`'s actual boolean result, never a bundle literal.
  - `cross_ai_execution`, `cross_ai_command`, `cross_ai_timeout`, `plan_review_convergence` --
    owned by Plan 02 (`cli.py apply-execution`/`apply-review`).

A future reader must NOT "helpfully" re-add any of these five keys here -- doing so would create
a double-write against the plan/task that already owns it.
The v2 plan defaults below are separate entries that recommend reviews with the user; they never
touch this v1 bundle.
"""

from . import presets

WORKFLOW_DEFAULTS = {
    "research": True,
    "plan_check": True,
    "verifier": True,
    "nyquist_validation": True,
    "auto_advance": False,
    "node_repair": True,
    "node_repair_budget": 2,
    "ui_safety_gate": True,
    "ai_integration_phase": True,
    "tdd_mode": False,
    "human_verify_mode": "end-of-phase",
    "text_mode": False,
    "research_before_questions": False,
    "discuss_mode": "discuss",
    "skip_discuss": False,
    "code_review": True,
    "code_review_depth": "standard",
    "code_review_command": None,
    "pattern_mapper": True,
    "plan_bounce": False,
    "plan_bounce_script": None,
    "plan_bounce_passes": 2,
    "auto_prune_state": False,
    "post_planning_gaps": True,
    "security_enforcement": True,
    "security_asvs_level": 1,
    "security_block_on": "high",
}

# The five keys this bundle deliberately excludes -- owned elsewhere in this phase. Exposed so
# tests (and any future reader) can assert against this list directly rather than re-typing it.
EXCLUDED_KEYS = frozenset(
    {
        "ui_phase",
        "ui_review",
        "cross_ai_execution",
        "cross_ai_command",
        "cross_ai_timeout",
        "plan_review_convergence",
    }
)

# Plan defaults: one entry spec per agreed default, each effect led by its source label.
LABEL_INSTALLED = "installed docs"
LABEL_SEED = "ai-kit seed"
LABEL_UNVERIFIED = "unverified"
DEFAULTS_SOURCE = "default"
RESPONSE_LANGUAGE = "English"
GSD_PHASE_BRANCH_TEMPLATE = "gsd/phase-{phase}-{slug}"
AGENTS_MD_PATH = "./AGENTS.md"
WORKTREES_NOTE = (
    "workflow.use_worktrees not written: GSD's default is true and an owner false is kept. "
    "GSD itself runs without worktrees in two cases (installed docs, "
    "references/planning-config.md:42, :449): a branch ahead of origin/HEAD degrades to "
    "sequential execution with a one-line Worktree base mismatch warning, and worktree.baseRef "
    '"head" in .claude/settings.local.json restores parallel execution; on a runtime whose '
    "dispatch.isolation is none, an explicit true refuses execution (fails closed, warning W025)."
)


PRESET_EFFECTS = {
    "workflow.ui_phase": LABEL_INSTALLED + ": workflow.ui_phase generates UI-SPEC.md for "
    "frontend phases (references/planning-config.md:295)",
    "workflow.ui_review": LABEL_INSTALLED + ": workflow.ui_review runs the visual quality "
    "audit (the gsd-ui-review command) in autonomous mode (workflows/settings.md:55)",
    "intel.enabled": LABEL_INSTALLED + ": intel.enabled enables queryable codebase "
    "intelligence (the gsd-map-codebase --query command) (workflows/settings.md:57)",
}


def defaults_layer(
    project: dict, existing: dict, root_values: dict | None = None
) -> tuple[list[dict], list[dict]]:
    """Entry specs and notes for defaults; recommend turns specs into plan entries.

    root_values is the root config of a workstream (empty otherwise).
    """
    root = root_values or {}
    specs = [{
        "key": "response_language", "value": RESPONSE_LANGUAGE,
        "why": "agreed default: user-facing prompts in English",
        "effect": LABEL_INSTALLED + ': response_language sets the language of user-facing prompts; '
        'English is written "English" (references/planning-config.md:271 and '
        'references/planning-config.md:497)',
    }]
    notes = []
    if (project.get("instruction_files") or {}).get("AGENTS.md") is True:
        specs.append({
            "key": "claude_md_path", "value": AGENTS_MD_PATH,
            "why": "agreed default: GSD's Claude profile output goes to the project's AGENTS.md",
            "effect": LABEL_SEED + ": names the project's AGENTS.md as the file GSD writes its "
            "Claude profile output to (bin/lib/profile-output.cjs:961 reads claude_md_path); "
            "GSD's own default is ./.claude/CLAUDE.md "
            "(bin/shared/config-defaults.manifest.json:16); other runtimes pick their own "
            "instruction file",
        })
    else:
        notes.append({"kind": "claude_md_note", "key": "claude_md_path", "text":
                      "claude_md_path not written: no AGENTS.md in the project"})
    specs.append({
        "key": "git.branching_strategy", "value": "phase",
        "why": "agreed default: one branch per phase",
        "effect": LABEL_INSTALLED + ": phase creates one branch per phase named by "
        "git.phase_branch_template, GSD's default " + GSD_PHASE_BRANCH_TEMPLATE
        + " (references/planning-config.md:34, :39, :435)",
    })
    template = next((value for value in (
        presets.effective_value(existing, root, "phase_branch_template"),
        presets.effective_value(existing, root, "git.phase_branch_template"),
    ) if value is not None), None)
    if isinstance(template, str) and template != GSD_PHASE_BRANCH_TEMPLATE:
        notes.append({"kind": "branch_template_note", "key": "git.phase_branch_template", "text":
                      f"git.phase_branch_template {template} differs from GSD's default "
                      f"{GSD_PHASE_BRANCH_TEMPLATE}; kept, never rewritten"})
    notes.append({"kind": "worktrees_note", "key": "workflow.use_worktrees",
                  "text": WORKTREES_NOTE})
    graphify_entry_specs, graphify_notes = graphify_specs(project, existing, root)
    specs.extend(graphify_entry_specs)
    notes.extend(graphify_notes)
    return specs, notes


GRAPHIFY_ENABLED_EFFECT = (
    f"{LABEL_INSTALLED}: Enable /gsd-graphify commands. Builds and queries a project "
    "knowledge graph. (workflows/settings.md:457)"
)
GRAPHIFY_AUTO_UPDATE_EFFECT = (
    f"{LABEL_INSTALLED}: When graphify.auto_update is true, the bundled "
    "hooks/gsd-graphify-update.sh PostToolUse hook fires after HEAD-advancing git operations "
    "on the default branch and dispatches graphify update . in a detached subprocess. "
    "(references/planner-graphify-auto-update.md:9) It takes effect when the runtime's GSD "
    "hooks are installed."
)
GRAPHIFY_NOTE = "graphify not installed: graphify.enabled and graphify.auto_update not written"
GRAPHIFY_UNCHECKED_NOTE = "graphify not checked; re-run inventory"
GRAPHIFY_AUTO_KEPT_NOTE = "graphify.auto_update not written: the owner set it false"
GRAPHIFY_WHY = "graphify is installed (found on PATH when the inventory ran)"


def graphify_specs(
    project: dict, existing: dict, root_values: dict
) -> tuple[list[dict], list[dict]]:
    """Entry specs for graphify when found at inventory time, else a note.

    An owner false on graphify.enabled is kept by recommend; while it is off, and when
    the owner set graphify.auto_update false, auto_update gets no spec: GSD preserves it
    (workflows/settings.md:141). Owner values use the workstream file, else the root config
    (capability-activation.cjs:81-99).
    """
    if "graphify_installed" not in project:
        return [], [{"kind": "graphify_note", "key": "graphify.enabled",
                     "text": GRAPHIFY_UNCHECKED_NOTE}]
    if project["graphify_installed"] is not True:
        return [], [{"kind": "graphify_note", "key": "graphify.enabled", "text": GRAPHIFY_NOTE}]
    specs = [{"key": "graphify.enabled", "value": True, "why": GRAPHIFY_WHY,
              "effect": GRAPHIFY_ENABLED_EFFECT}]
    if presets.effective_value(existing, root_values, "graphify.enabled") is False:
        return specs, []
    if presets.effective_value(existing, root_values, "graphify.auto_update") is False:
        return specs, [{"kind": "graphify_note", "key": "graphify.auto_update",
                        "text": GRAPHIFY_AUTO_KEPT_NOTE}]
    specs.append({"key": "graphify.auto_update", "value": True, "why": GRAPHIFY_WHY,
                  "effect": GRAPHIFY_AUTO_UPDATE_EFFECT})
    return specs, []
