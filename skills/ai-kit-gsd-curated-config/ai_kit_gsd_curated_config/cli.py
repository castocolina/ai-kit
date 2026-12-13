"""CLI entrypoint for ai-kit-gsd-curated-config. Dependency-injected `main()` (which_fn/run_fn/
env_fn), mirroring the same convention `skills/ai-kit-spec-review/ai_kit_spec/cli.py` uses,
so every subcommand is testable without a real subprocess or real filesystem state."""
import argparse
import functools
import json
import os
import shutil
import socket
import subprocess
import sys
from typing import Any, NamedTuple

from . import (
    apply as apply_mod,
)
from . import (
    cascade,
    changelog,
    claude_md_detect,
    config_backup,
    critical_agents,
    cross_ai,
    cross_ai_build,
    cross_ai_script,
    effort_jev,
    frontend_detect,
    gsd_catalog,
    gsd_docs,
    host,
    inventory,
    model_detect,
    plan_edit,
    plan_header,
    plan_io,
    preference_match,
    presets,
    recommend,
    workflow_defaults,
)
from . import (
    followups as followups_mod,
)

try:
    from ai_kit_spec.runner_dispatch import EXEC_NOTES as _EXEC_NOTES
except ImportError:  # the sibling skill is optional, same as cross_ai_build's import
    _EXEC_NOTES = {}

VALID_MODEL_PROFILES = ("quality", "balanced", "budget", "adaptive")

# This skill's own directory (skills/ai-kit-gsd-curated-config), used by model_detect.
# resolve_ai_kit_spec_path's sibling-of-this-skill fallback candidate. cli.py lives one level
# below the skill root (ai_kit_gsd_curated_config/cli.py), so dirname is applied twice.
_THIS_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _GsdCtx(NamedTuple):
    gsd: Any
    tools: Any
    project_dir: str
    run_fn: Any


def _resolve_node_and_gsd_tools(which_fn, env_fn, project_dir=None):
    """Returns `(gsd, tools, error)`: the shared `ai_kit_spec.gsd_tools` module, a populated
    `GsdTools(node_bin, gsd_tools_path)`, and `error` -- `None` on success, otherwise a
    one-line message naming what is missing (the ai-kit-spec-review sibling, `node`, or an
    installed gsd-core). Never lets a `None` path reach `subprocess.run`. `project_dir`
    seeds the shared resolver's project-local candidates (D-18: a project-local gsd-core
    wins over any global one)."""
    gsd = gsd_catalog.load_gsd_tools()
    if gsd is None:
        return (
            None,
            None,
            f"ai-kit-gsd-curated-config: {gsd_catalog.SIBLING_MISSING}",
        )
    node_bin = gsd_catalog.resolve_node_binary(which_fn)
    if node_bin is None:
        return None, None, "ai-kit-gsd-curated-config: could not resolve 'node' on PATH"
    gsd_tools_path = gsd_catalog.resolve_gsd_tools_path(env_fn(), start=project_dir)
    if gsd_tools_path is None:
        return (
            None,
            None,
            "ai-kit-gsd-curated-config: could not locate an installed gsd-core's gsd-tools.cjs",
        )
    return gsd, gsd.GsdTools(node_bin, gsd_tools_path), None


def _cmd_ensure_project(args, which_fn, run_fn, env_fn):
    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2
    if not os.path.isfile(os.path.join(args.project_dir, ".planning", "config.json")):
        problem = apply_mod.user_defaults_problem(env_fn(), verb="ensure-project")
        if problem:
            print(f"ai-kit-gsd-curated-config: {problem}", file=sys.stderr)
            return 2
    ensured = gsd.ensure_config_exists(tools, args.project_dir, run_fn=run_fn)
    print(json.dumps({"ensured": ensured}))
    return 0 if ensured else 1


def _cmd_apply_profile(args, which_fn, run_fn, env_fn):
    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2
    applied, _output = gsd.config_set(
        tools, args.project_dir, "model_profile", args.profile, run_fn=run_fn
    )
    print(json.dumps({"applied": applied, "key": "model_profile", "value": args.profile}))
    return 0 if applied else 1


def _write_config_pairs(ctx: _GsdCtx, pairs, failure_label):
    """Return `None` on success, else an exit code."""
    for key, value in pairs.items():
        ok, output = ctx.gsd.config_set(
            ctx.tools, ctx.project_dir, key, value, run_fn=ctx.run_fn
        )
        if not ok:
            print(
                f"ai-kit-gsd-curated-config: failed to write {failure_label} key "
                f"'{key}': {output}",
                file=sys.stderr,
            )
            return 1
    return None


def _heavy_sweep_result(ctx: _GsdCtx, unconditional_pairs):
    """Apply tier-dependent overrides when the live catalog query succeeds."""
    model_catalog_path = gsd_catalog.resolve_model_catalog_cjs_path(ctx.tools.gsd_tools_path)
    if model_catalog_path is None:
        return False, 0, "model_catalog_not_found"
    catalog = gsd_catalog.query_agent_catalog(
        ctx.tools.node_bin, model_catalog_path, ctx.run_fn
    )
    if catalog is None:
        return False, 0, "live_query_failed"
    full_overrides = critical_agents.compute_overrides(catalog["tiers"])
    remaining_keys = set(full_overrides) - set(unconditional_pairs)
    heavy_agents_written = 0
    for key in remaining_keys:
        ok, output = ctx.gsd.config_set(
            ctx.tools, ctx.project_dir, key, full_overrides[key], run_fn=ctx.run_fn
        )
        if ok:
            heavy_agents_written += 1
        else:
            print(
                f"ai-kit-gsd-curated-config: failed to write heavy-sweep key "
                f"'{key}': {output}",
                file=sys.stderr,
            )
    return True, heavy_agents_written, None


def _cmd_apply_critical_agents(args, which_fn, run_fn, env_fn):
    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2

    ctx = _GsdCtx(gsd, tools, args.project_dir, run_fn)
    unconditional_pairs = critical_agents.compute_overrides(None)
    fail = _write_config_pairs(ctx, unconditional_pairs, "unconditional")
    if fail is not None:
        return fail

    heavy_sweep_applied, heavy_agents_written, degraded_reason = _heavy_sweep_result(
        ctx, unconditional_pairs
    )

    print(
        json.dumps(
            {
                "unconditional_written": len(unconditional_pairs),
                "heavy_sweep_applied": heavy_sweep_applied,
                "heavy_agents_written": heavy_agents_written,
                "degraded_reason": degraded_reason,
            }
        )
    )
    return 0


def _detect_candidate_pool(run_fn, env_fn):
    """Shared by both detect-*-candidate subcommands: resolves ai_kit_spec's shim, runs
    detect-runtimes (or degrades to an empty snapshot when the shim can't be found), and
    returns the built candidate pool. Never raises -- a missing sibling skill or a failed
    detection subprocess both degrade to an empty pool, which each matcher already handles
    (best_execution_candidate returns None, best_review_candidate returns the native
    last-resort)."""
    ai_kit_spec_path = model_detect.resolve_ai_kit_spec_path(_THIS_SKILL_DIR, env_fn())
    snapshot = None
    if ai_kit_spec_path is not None:
        snapshot = model_detect.detect_runtimes_snapshot(sys.executable, ai_kit_spec_path, run_fn)
    return model_detect.build_candidate_pool(snapshot)


def _cmd_detect_execution_candidate(args, which_fn, run_fn, env_fn):
    pool = _detect_candidate_pool(run_fn, env_fn)
    result = preference_match.best_execution_candidate(pool)
    if result is None:
        print(json.dumps({"cli": None, "model": None, "rule": None}))
        return 0
    cli_name, model, rule = result
    print(json.dumps({"cli": cli_name, "model": model, "rule": rule}))
    return 0


def _cmd_detect_review_candidate(args, which_fn, run_fn, env_fn):
    pool = _detect_candidate_pool(run_fn, env_fn)
    cli_name, model, rule = preference_match.best_review_candidate(pool)
    print(json.dumps({"cli": cli_name, "model": model, "rule": rule}))
    return 0


def _cmd_ensure_runner(args, which_fn, run_fn, env_fn):
    del which_fn, run_fn, env_fn
    result = cross_ai_script.ensure_runner(args.cwd)
    print(json.dumps(result))
    if result.get("error"):
        return 2
    return 0 if result["ready"] else 1


def _cmd_apply_execution(args, which_fn, run_fn, env_fn):
    # D-15 (Phase 16.1): validate `--cli` BEFORE the first config-set, workflow.cross_ai_execution
    # included, so a rejected executor leaves the GSD config untouched. 37 R9: only a recorded
    # runner fact refuses (none is passed here); the runner refuses an unusable runtime itself.
    if args.cli:
        rejection = cross_ai_build.reject_execute_cli(args.cli)
        if rejection:
            print(f"ai-kit-gsd-curated-config: {rejection}", file=sys.stderr)
            return 2

    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2

    ok, output = gsd.config_set(
        tools, args.project_dir, "workflow.cross_ai_execution", True, run_fn=run_fn
    )
    if not ok:
        print(f"ai-kit-gsd-curated-config: failed to write workflow.cross_ai_execution: {output}",
              file=sys.stderr)
        return 1

    degraded_reason, runner_result, command = _execution_hook(args)
    cross_ai_command_written = False
    if command is not None:
        if not _write_execution_command(gsd, tools, args, command, run_fn):
            return 1
        cross_ai_command_written = True

    print(json.dumps({
        "cross_ai_execution_written": True,
        "cross_ai_command_written": cross_ai_command_written,
        "degraded_reason": degraded_reason,
        "runner": None if runner_result is None else runner_result["runner"],
        "notes": _execution_notes(
            runner_result, args.cli if cross_ai_command_written else None
        ),
    }))
    return 0


def _model_refusal(cli_name, model) -> tuple[str, str] | None:
    """`(degraded_reason, message)` for a model no hook may carry, else None."""
    if cross_ai_build.unsafe_hook_token(cli_name, model):
        return "unsafe_hook_token", (
            f"--model {model!r} is not a safe hook token "
            "(GSD splits and globs the hook unquoted)")
    floor = cross_ai.runner_floor_problem("--model", model)
    if floor:
        # The runner exits 2 on every call with this id (25.1 CR-01).
        return "unsupported_model_id", floor
    return None


def _execution_hook(args):
    """`(degraded_reason, runner_result, command)`: the hook to write, or why there is none."""
    if not args.cli:
        return "no_candidate", None, None
    if not args.model:
        # Without --model, build_execution_command would still succeed and interpolate the
        # literal string "None" into the rendered command (str.format has no None guard) --
        # a fabricated, broken command reported as success. Fail closed instead (D-05).
        return "no_model", None, None
    refusal = _model_refusal(args.cli, args.model)
    if refusal:
        # Checked before the runner render so a hook that can never be written renders nothing.
        print(f"ai-kit-gsd-curated-config: {refusal[1]}", file=sys.stderr)
        return refusal[0], None, None
    runner_result = cross_ai_script.ensure_runner(args.project_dir)
    if not runner_result["ready"]:
        return "runner_not_ready", runner_result, None
    command = cross_ai_build.build_execution_command(args.cli, args.model, args.project_dir)
    if command is None:
        return "no_builder", runner_result, None
    return None, runner_result, command


def _exec_note(cli_name) -> str | None:
    """D-35, 25.1 WR-04: pi and copilot exec are not live-verified, so the note is part of
    the result."""
    if cross_ai_build.runtime_id is None:
        return None
    note = _EXEC_NOTES.get(cross_ai_build.runtime_id(cli_name))
    if note:
        print(note, file=sys.stderr)
    return note


def _execution_notes(runner_result, cli_name) -> list[str]:
    """The runner's notes, its read error, and the pi exec note when it applies."""
    if runner_result is None:
        notes: list[str] = []
    else:
        notes = list(runner_result["notes"])
        error = runner_result.get("error")
        if error and error not in notes:
            notes.append(error)
    note = _exec_note(cli_name) if cli_name else None
    if note and note not in notes:
        notes.append(note)
    return notes


def _write_execution_command(gsd, tools, args, command, run_fn) -> bool:
    """Write the hook. False prints the failure; the caller exits 1."""
    ok, output = gsd.config_set(
        tools, args.project_dir, "workflow.cross_ai_command", command, run_fn=run_fn
    )
    if ok:
        return True
    print(
        f"ai-kit-gsd-curated-config: failed to write workflow.cross_ai_command: {output}",
        file=sys.stderr,
    )
    return False


def _config_set_exit(ctx: _GsdCtx, key, value, label):
    """Return an exit code on failure, else `None`."""
    ok, output = ctx.gsd.config_set(
        ctx.tools, ctx.project_dir, key, value, run_fn=ctx.run_fn
    )
    if not ok:
        print(
            f"ai-kit-gsd-curated-config: failed to write {label}: {output}",
            file=sys.stderr,
        )
        return 1
    return None


def _apply_review_writes(ctx: _GsdCtx, args):
    """Return reviewer list on success, else an exit code."""
    slug = cross_ai_build.reviewer_slug(args.cli)
    if slug is None:
        allowed = ", ".join(sorted(cross_ai_build.REVIEWER_SLUGS))
        print(
            f"ai-kit-gsd-curated-config: unrecognized --cli {args.cli!r} "
            f"(expected one of {allowed}; legacy cursor-agent is accepted as cursor)",
            file=sys.stderr,
        )
        return 2
    # Read before any write: a failed read must not overwrite the user's list (B-IN-10).
    got = ctx.gsd.config_get(
        ctx.tools, ctx.project_dir, "review.default_reviewers", run_fn=ctx.run_fn
    )
    if got.error is not None:
        print(
            f"ai-kit-gsd-curated-config: failed to read review.default_reviewers: {got.error}",
            file=sys.stderr,
        )
        return 1
    code = _config_set_exit(
        ctx, "workflow.plan_review_convergence", True, "workflow.plan_review_convergence"
    )
    if code is not None:
        return code
    existing = got.value if got.found else None
    reviewers = list(existing) if isinstance(existing, list) else []
    if slug not in reviewers:
        reviewers.append(slug)
    for key, value, label in (
        ("review.default_reviewers", reviewers, "review.default_reviewers"),
        (f"review.models.{slug}", args.model, f"review.models.{slug}"),
    ):
        code = _config_set_exit(ctx, key, value, label)
        if code is not None:
            return code
    return reviewers


def _cmd_apply_review(args, which_fn, run_fn, env_fn):
    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2

    result = _apply_review_writes(_GsdCtx(gsd, tools, args.project_dir, run_fn), args)
    if not isinstance(result, list):
        return result

    print(
        json.dumps(
            {
                "plan_review_convergence_written": True,
                "default_reviewers": result,
            }
        )
    )
    return 0


def _cmd_detect_claude_md_path(args, which_fn, run_fn, env_fn):
    path = claude_md_detect.detect_claude_md_path(args.project_dir)
    print(json.dumps({"path": path}))
    return 0


def _cmd_detect_frontend(args, which_fn, run_fn, env_fn):
    frontend_present = frontend_detect.detect_frontend_present(args.project_dir)
    print(json.dumps({"frontend_present": frontend_present}))
    return 0


def _cmd_apply_claude_md_path(args, which_fn, run_fn, env_fn):
    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2

    if not args.path:
        print(json.dumps({"applied": False, "key": "claude_md_path", "reason": "empty_path"}))
        return 0

    ok, output = gsd.config_set(
        tools, args.project_dir, "claude_md_path", args.path, run_fn=run_fn
    )
    if not ok:
        print(
            f"ai-kit-gsd-curated-config: failed to write claude_md_path: {output}",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"applied": True, "key": "claude_md_path", "value": args.path}))
    return 0


def _cmd_apply_workflow_defaults(args, which_fn, run_fn, env_fn):
    gsd, tools, error = _resolve_node_and_gsd_tools(
        which_fn, env_fn, project_dir=args.project_dir
    )
    if error or gsd is None or tools is None:
        print(error, file=sys.stderr)
        return 2

    bundle_written = 0
    for key, value in workflow_defaults.WORKFLOW_DEFAULTS.items():
        # the shared _coerce_value maps Python None to gsd-tools' "null" unset sentinel
        ok, output = gsd.config_set(
            tools, args.project_dir, f"workflow.{key}", value, run_fn=run_fn
        )
        if not ok:
            print(
                f"ai-kit-gsd-curated-config: failed to write workflow.{key}: {output}",
                file=sys.stderr,
            )
            return 1
        bundle_written += 1

    ui_phase = args.ui_phase == "true"
    ui_review = args.ui_review == "true"

    ok, output = gsd.config_set(
        tools, args.project_dir, "workflow.ui_phase", ui_phase, run_fn=run_fn
    )
    if not ok:
        print(
            f"ai-kit-gsd-curated-config: failed to write workflow.ui_phase: {output}",
            file=sys.stderr,
        )
        return 1

    ok, output = gsd.config_set(
        tools, args.project_dir, "workflow.ui_review", ui_review, run_fn=run_fn
    )
    if not ok:
        print(
            f"ai-kit-gsd-curated-config: failed to write workflow.ui_review: {output}",
            file=sys.stderr,
        )
        return 1

    print(
        json.dumps(
            {
                "bundle_written": bundle_written,
                "ui_phase": ui_phase,
                "ui_review": ui_review,
            }
        )
    )
    return 0


def _cmd_inventory(args, which_fn, run_fn, env_fn, connect_fn) -> int:
    project_dir = os.path.abspath(args.project_dir)
    if not os.path.isdir(project_dir):
        # A typo must not read as a plausible fresh project (B-WR-02).
        print(
            f"ai-kit-gsd-curated-config: --project-dir {project_dir} is not a directory",
            file=sys.stderr,
        )
        return 2
    deps = host.InventoryDeps(which_fn, run_fn, env_fn, connect_fn)
    inv, error = inventory.build_inventory(
        project_dir,
        inventory.InventoryOpts(args.host, refresh=args.refresh),
        deps,
    )
    if inv is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return 2
    sys.stdout.write(plan_io.canonical_json(inv))
    return 0


def _cmd_recommend(args, which_fn, run_fn, env_fn) -> int:
    """Recommend: load + validate the inventory, build the plan, ask jev for effort advice
    (skipped with `--offline` or without jev), write `--out` atomically. Any load or write
    failure is a one-line stderr message and exit 2; success prints the entry/needs_choice/note
    counts as JSON."""
    del which_fn  # recommend probes nothing; only the jev effort advice may spawn
    loaded, error = plan_io.load_inventory(args.inventory)
    if loaded is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return 2
    affinity_doc, aff_err = plan_io.load_affinity(plan_io.AFFINITY_PATH)
    if affinity_doc is None:
        print(f"ai-kit-gsd-curated-config: {aff_err}", file=sys.stderr)
        return 2
    refusal = plan_io.out_path_problem(args.out, args.inventory, loaded)
    if refusal:
        print(f"ai-kit-gsd-curated-config: {refusal}", file=sys.stderr)
        return 2
    opts = recommend.RecommendOpts(
        profile=args.profile,
        rigor=args.rigor,
        cross_ai_review=args.cross_ai_review,
        cross_ai_exec=args.cross_ai_exec,
        affinity=affinity_doc,
    )
    try:
        plan = recommend.build_plan(loaded, opts)
    except (KeyError, TypeError, ValueError) as exc:
        # Backstop for a shape the validator does not cover: one line, never a traceback.
        print(
            f"ai-kit-gsd-curated-config: inventory {args.inventory}: malformed ({exc}); "
            "rerun inventory",
            file=sys.stderr,
        )
        return 2
    plan = effort_jev.advise_effort(plan, env_fn(), run_fn, offline=args.offline)
    try:
        plan_io.write_plan(args.out, plan)
    except OSError as exc:
        print(f"ai-kit-gsd-curated-config: cannot write {args.out}: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "out": args.out,
                "entries": len(plan["entries"]),
                "needs_choice": sum(
                    1 for e in plan["entries"] if e.get("status") == "needs_choice"
                ),
                "notes": len(plan["notes"]),
                "profile": plan["profile"],
                "rigor": plan["rigor"],
                "cross_ai": plan["cross_ai"],
            }
        )
    )
    return 0


def _load_plan_inputs(args) -> tuple[dict, dict] | None:
    """Load plan and inventory; print refusal and return None on failure."""
    inv_path = args.inventory or plan_io.sibling_inventory_path(args.plan)
    plan, inv, error = plan_io.load_plan_and_inventory(args.plan, inv_path)
    if plan is None or inv is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return None
    refusal = plan_io.out_path_problem(args.plan, inv_path, inv)
    if refusal:
        print(f"ai-kit-gsd-curated-config: {refusal}", file=sys.stderr)
        return None
    return plan, inv


def _gsd_tools_encode():
    gsd_tools = gsd_catalog.load_ai_kit_spec_module("gsd_tools")
    if gsd_tools is None:
        print(f"ai-kit-gsd-curated-config: {gsd_catalog.SIBLING_MISSING}", file=sys.stderr)
        return None
    return gsd_tools.encode_value_strict


def _run_plan_edit(args, edit) -> int:
    """Shared plan-set / plan-unset tail: load, edit, validate, write atomically, report."""
    loaded = _load_plan_inputs(args)
    if loaded is None:
        return 2
    encode = _gsd_tools_encode()
    if encode is None:
        return 2
    plan, inv = loaded
    call = plan_edit.EditCall(plan, inv, force=getattr(args, "force", False), encode=encode)
    try:
        edited, warnings = edit(call)
    except plan_edit.PlanEditError as exc:
        print(f"ai-kit-gsd-curated-config: {exc}", file=sys.stderr)
        return 2
    code = _write_edited_plan(args, edited, warnings)
    if code is not None:
        return code
    entry = next((e for e in edited["entries"] if e["key"] == args.key), None)
    op = entry["op"] if entry is not None else "artifact"
    print(json.dumps({"key": args.key, "op": op, "plan": args.plan, "warnings": warnings}))
    return 0


def _write_edited_plan(args, edited: dict, warnings: list[str]) -> int | None:
    """Validate, write atomically and print warnings; 2 on failure, None on success."""
    problem = plan_io.validate_plan(edited)
    if problem:
        print(f"ai-kit-gsd-curated-config: {problem}", file=sys.stderr)
        return 2
    try:
        plan_io.write_plan(args.plan, edited)
    except OSError as exc:
        print(f"ai-kit-gsd-curated-config: cannot write {args.plan}: {exc}", file=sys.stderr)
        return 2
    for warning in warnings:
        print(f"ai-kit-gsd-curated-config: warning: {warning}", file=sys.stderr)
    return None


def _header_inputs(args) -> plan_header.HeaderEdit | None:
    """Load plan, inventory, affinity and encoder; print a refusal on failure."""
    loaded = _load_plan_inputs(args)
    if loaded is None:
        return None
    encode = _gsd_tools_encode()
    if encode is None:
        return None
    affinity_doc, aff_err = plan_io.load_affinity(plan_io.AFFINITY_PATH)
    if affinity_doc is None:
        print(f"ai-kit-gsd-curated-config: {aff_err}", file=sys.stderr)
        return None
    return plan_header.HeaderEdit(loaded[0], loaded[1], affinity_doc, encode)


def _run_header_edit(args, run_fn, env_fn) -> int:
    """Rebuild and write a header edit, reporting the decisions affected."""
    edit = _header_inputs(args)
    if edit is None:
        return 2
    try:
        edited, warnings = plan_header.rebuild(edit, args.key, args.value, VALID_MODEL_PROFILES)
    except plan_edit.PlanEditError as exc:
        print(f"ai-kit-gsd-curated-config: {exc}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError) as exc:
        print(f"ai-kit-gsd-curated-config: cannot rebuild {args.plan} ({exc}); "
              "re-run inventory and recommend", file=sys.stderr)
        return 2
    edited = effort_jev.advise_effort(edited, env_fn(), run_fn, offline=args.offline)
    code = _write_edited_plan(args, edited, warnings)
    if code is not None:
        return code
    print(json.dumps({"key": args.key, "op": "header", "plan": args.plan, "warnings": warnings}))
    return 0


def _cmd_plan_set(args, which_fn, run_fn, env_fn) -> int:
    del which_fn
    if args.key.startswith(plan_header.HEADER_PREFIX):
        if args.force:
            print("ai-kit-gsd-curated-config: header edits take no --force; re-run each dropped "
                  "forced edit with plan-set <key> <value> --force", file=sys.stderr)
            return 2
        return _run_header_edit(args, run_fn, env_fn)
    return _run_plan_edit(args, lambda call: plan_edit.plan_set(call, args.key, args.value))


def _cmd_plan_unset(args, which_fn, run_fn, env_fn) -> int:
    del which_fn, run_fn, env_fn
    if args.key.startswith(plan_header.HEADER_PREFIX):
        print("ai-kit-gsd-curated-config: header keys take plan-set <key> <value>", file=sys.stderr)
        return 2
    return _run_plan_edit(args, lambda call: plan_edit.plan_unset(call, args.key))


def _apply_dry_run_report(args, deps, encode) -> tuple[dict | None, str | None]:
    inputs, error = apply_mod.load_inputs(args.plan, args.inventory, args.project_dir)
    if inputs is None:
        return None, error
    target, template, error = apply_mod.prepare(inputs, deps, encode)
    if target is None or template is None:
        return None, error
    try:
        live = apply_mod.read_live_config(target.config_path)
    except ValueError as exc:
        return None, str(exc)
    return apply_mod.dry_run_report(inputs, target, live, template), None


def _followup_force_ids(raw: str) -> tuple[tuple[str, ...] | None, list[str] | None]:
    if not raw:
        return (), None
    raw_ids = [part.strip() for part in raw.split(",") if part.strip()]
    allowed = set(followups_mod.REQUIRE_IDS)
    bad = [i for i in raw_ids if i not in allowed]
    if bad:
        return None, bad
    return tuple(raw_ids), None


def _approval_refused(args, config_path: str, block: dict) -> bool:
    """R14: never over a held apply marker (a half-written config) and only for the exact
    rows the user approved."""
    marker = config_backup.read_marker(config_path)
    if marker is not None:
        reason = config_backup.recovery_text(marker, config_path)
    elif not args.fingerprint and any(row["id"] == "effort_sync" for row in block["required"]):
        reason = ("the effort sync needs --fingerprint from approve_with; list the follow-ups "
                  "again and run approve_with unchanged")
    elif args.fingerprint and args.fingerprint != followups_mod.block_fingerprint(
        block["required"]
    ):
        reason = (
            "the follow-ups changed since they were listed (plan, inventory or local "
            "gsd-core); list them again"
        )
    else:
        return False
    print(f"ai-kit-gsd-curated-config: followups --approve refused; {reason}", file=sys.stderr)
    return True


def _cmd_followups(args, which_fn, run_fn, env_fn) -> int:
    deps = apply_mod.ApplyDeps(which_fn, run_fn, env_fn)
    inputs, error = apply_mod.load_inputs(args.plan, args.inventory, args.project_dir)
    if inputs is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return 2
    target, error = apply_mod.resolve_target(inputs, deps)
    if target is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return 2
    force_ids, bad = _followup_force_ids(args.require)
    if bad is not None:
        print(
            "ai-kit-gsd-curated-config: unknown --require id(s) "
            f"{bad!r}; allowed: {list(followups_mod.REQUIRE_IDS)}",
            file=sys.stderr,
        )
        return 2
    inv_deps = host.InventoryDeps(which_fn, run_fn, env_fn)
    ctx = followups_mod.FollowupCtx(
        inputs.plan_path, inputs.inv_path, inputs.project_dir, inv_deps
    )
    block = followups_mod.build_followups(
        inputs.plan, inputs.inv, ctx, force_ids=force_ids or ()
    )
    if not args.approve:
        print(json.dumps(block))
        return 0
    if _approval_refused(args, target.config_path, block):
        return 2
    code, results = followups_mod.run_followups(block, inputs.plan["host"], ctx)
    print(json.dumps(followups_mod.approve_output(results, ctx)))
    return code


def _cmd_apply(args, which_fn, run_fn, env_fn) -> int:
    deps = apply_mod.ApplyDeps(which_fn, run_fn, env_fn)
    encode = _gsd_tools_encode()
    if encode is None:
        return 2
    if args.dry_run:
        report, error = _apply_dry_run_report(args, deps, encode)
        if report is None:
            print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
            return 2
        print(json.dumps(report))
        return 0
    inputs, error = apply_mod.load_inputs(args.plan, args.inventory, args.project_dir)
    if inputs is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return 2
    code, report = apply_mod.run_apply(inputs, deps, encode)
    print(json.dumps(report))
    if report.get("error") and code != 0:
        print(f"ai-kit-gsd-curated-config: {report['error']}", file=sys.stderr)
    return code


# Test seam: tests patch this with a fake fetch; None means the real urllib fetch.
_DOCS_FETCH = None
_UPDATE_ENTRY_CAP = 20


class _DocsRun(NamedTuple):
    project_dir: str
    host: str
    installed: str | None
    offline: bool
    env: dict
    run_fn: Any


def _installed_gsd_core(
    project_dir: str, host_name: str, deps: host.InventoryDeps
) -> tuple[str | None, str | None, str | None]:
    """Return the valid project-local version and root, or None and the reason."""
    core, _error = host.resolve_gsd_core(project_dir, host_name, deps)
    if core is None:
        return None, None, "no gsd-core found"
    if core.scope != "local":
        return None, None, "gsd-core not project-local"
    if not gsd_docs.valid_version(core.version):
        return None, core.root, "VERSION empty or invalid"
    return core.version, core.root, None


def _without_text(row: dict) -> dict:
    return {k: v for k, v in row.items() if k != "text"}


def _update_followup(run: _DocsRun, latest: str) -> dict:
    """The pinned project-local update command as a follow-up row; printed, never run."""
    row = followups_mod.FollowUp(
        id="gsd_core_update", argv=followups_mod.installer_argv(latest, run.host),
        cwd=run.project_dir, purpose=f"update the project-local gsd-core to {latest}",
        alternative=f"keep gsd-core {run.installed}; nothing changes",
        detail=f"pinned to gsd-core {latest} from the npm registry",
    )
    rendered = followups_mod.followup_dict(row)
    rendered["fingerprint"] = followups_mod.block_fingerprint([rendered])
    return rendered


def _update_block(run: _DocsRun, latest: str | None) -> dict:
    """The offer rule over the changelog entries between the installed and latest version."""
    labelled: list[dict] = []
    changelog_row = None
    unread = 0
    not_read = None
    if (run.installed is not None and latest is not None
            and changelog.version_key(latest) > changelog.version_key(run.installed)):
        req = gsd_docs.DocsRequest(run.project_dir, latest, None, run.offline, _DOCS_FETCH)
        row = gsd_docs.read_docs(req, ("CHANGELOG.md",))[0]
        changelog_row = _without_text(row)
        if row["text"] is None:
            # a failed fetch falls back with status no_installed_copy and the cause in the note
            not_read = (row["status"] if row["status"] != "no_installed_copy"
                        else str(row["note"]).split("; ", 1)[0])
        else:
            unread = changelog.unread_headings(row["text"])
            entries = changelog.newer_entries(
                changelog.parse_entries(row["text"]), run.installed, latest
            )
            labelled = changelog.label_entries(
                entries, run.env, run=functools.partial(run.run_fn, cwd=run.project_dir)
            )
    block = changelog.offer_rule(run.installed, latest, labelled, unread)
    if not_read is not None:  # nothing was read, so the range is unknown, not empty
        block["reason"] = f"changelog not read ({not_read})"
    block["unread_headings"] = unread
    block["entries"] = [r for r in labelled if r["label"] in ("high", "medium")][:_UPDATE_ENTRY_CAP]
    block["changelog"] = changelog_row
    block["followup"] = None
    block["followup_reason"] = None
    if block["offer"] and latest is not None:
        if "+" in latest:  # the pinned installer form takes no build suffix
            block["followup_reason"] = "latest version not installable by pinned form"
        else:
            block["followup"] = _update_followup(run, latest)
    block["disclosures"] = followups_mod.disclosures() if block["followup"] is not None else []
    return block


def _docs_and_latest(run: _DocsRun, root: str | None) -> tuple[list[dict], dict]:
    """Docs rows without text and the latest version; skip reads without an installed version."""
    if run.installed is None:
        return [], {"version": None, "source": gsd_docs.SOURCE_UNVERIFIED, "status": "skipped"}
    req = gsd_docs.DocsRequest(run.project_dir, run.installed, root, run.offline, _DOCS_FETCH)
    return ([_without_text(r) for r in gsd_docs.read_docs(req)],
            gsd_docs.latest_version(run.offline, _DOCS_FETCH))


def _cmd_gsd_docs(args, which_fn, run_fn, env_fn) -> int:
    """Print docs sources and the update check as JSON; never run an installer."""
    project_dir = os.path.abspath(args.project_dir)
    if not os.path.isdir(project_dir):
        print(f"ai-kit-gsd-curated-config: --project-dir {project_dir} is not a directory",
              file=sys.stderr)
        return 2
    env = env_fn()
    host_name, host_source = host.detect_host(env, args.host)
    if host_name is None:
        print(f"ai-kit-gsd-curated-config: {host_source}", file=sys.stderr)
        return 2
    installed, root, reason = _installed_gsd_core(
        project_dir, host_name, host.InventoryDeps(which_fn, run_fn, env_fn)
    )
    run = _DocsRun(project_dir, host_name, installed, args.offline, env, run_fn)
    docs, latest = _docs_and_latest(run, root)
    print(json.dumps({"installed": installed, "installed_reason": reason, "host": host_name,
                      "docs": docs, "latest": latest,
                      "update": _update_block(run, latest["version"]),
                      "gitignore_hint": gsd_docs.GITIGNORE_HINT}))
    return 0


def _cmd_cascade(args, which_fn, run_fn, env_fn) -> int:
    """Print the cascade's facts for one inventory and project."""
    project_dir = os.path.abspath(args.project_dir)
    if not os.path.isdir(project_dir):
        print(f"ai-kit-gsd-curated-config: --project-dir {project_dir} is not a directory",
              file=sys.stderr)
        return 2
    inv, error = plan_io.load_inventory(args.inventory)
    if inv is None:
        print(f"ai-kit-gsd-curated-config: {error}", file=sys.stderr)
        return 2
    print(json.dumps(cascade.cascade_report(
        inv, project_dir, host.InventoryDeps(which_fn, run_fn, env_fn), args.offline
    )))
    return 0


def _register_ensure_runner_parser(sub) -> None:
    parser = sub.add_parser("ensure-runner")
    parser.add_argument("--cwd", required=True)


def _register_followups_parser(sub) -> None:
    p_followups = sub.add_parser("followups")
    p_followups.add_argument("--plan", required=True)
    p_followups.add_argument("--inventory", required=True)
    p_followups.add_argument("--project-dir", required=True)
    p_followups.add_argument("--approve", action="store_true")
    p_followups.add_argument("--require", default="")
    p_followups.add_argument(
        "--fingerprint",
        default=None,
        help="from approve_with; refuses when the rebuilt follow-ups differ from the listed ones",
    )


def _register_gsd_docs_parser(sub) -> None:
    parser = sub.add_parser(
        "gsd-docs", help="read the installed gsd-core's docs at its version tag (cached under "
        "the project's .aikit/gsd-docs/) and check for an update; prints the update command, "
        "never runs it; --offline reads nothing from the network",
    )
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--host", choices=host.HOSTS, default=None)
    parser.add_argument("--offline", action="store_true")


def _register_cascade_parser(sub) -> None:
    parser = sub.add_parser(
        "cascade", help="the cascade's facts: runtime question, base branch from the project's "
        "gsd-tools, MVP-to-rigor mapping and each key's source; --offline spawns nothing, "
        "since the base-branch read can ask the git remote",
    )
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--offline", action="store_true")


def _register_read_parsers(sub) -> None:
    """Register read subcommands outside the main parser to keep its statement count down."""
    _register_ensure_runner_parser(sub)
    _register_gsd_docs_parser(sub)
    _register_cascade_parser(sub)


def _register_plan_edit_parsers(sub) -> None:
    """Register the plan-writing subcommands: recommend, plan-set, plan-unset."""
    p_recommend = sub.add_parser("recommend")
    p_recommend.add_argument("--inventory", required=True)
    p_recommend.add_argument(
        "--profile", required=True, choices=VALID_MODEL_PROFILES, help="balanced recommended"
    )
    p_recommend.add_argument("--rigor", required=True, choices=presets.RIGORS)
    p_recommend.add_argument("--cross-ai-review", choices=("y", "n"), default=None)
    p_recommend.add_argument("--cross-ai-exec", choices=("y", "n"), default=None)
    p_recommend.add_argument(
        "--offline", action="store_true", help="no jev effort advice; the preset efforts stay"
    )
    p_recommend.add_argument(
        "--out", required=True,
        help="written atomically into an existing directory; refused inside the project's "
        ".planning/ (the resolved config's dir when outside one) or onto an input/config file",
    )
    p_plan_set = sub.add_parser("plan-set")
    p_plan_set.add_argument("key")
    p_plan_set.add_argument("value")
    p_plan_set.add_argument("--plan", required=True)
    p_plan_set.add_argument("--inventory", default=None)
    p_plan_set.add_argument("--force", action="store_true")
    p_plan_set.add_argument("--offline", action="store_true")

    p_plan_unset = sub.add_parser("plan-unset")
    p_plan_unset.add_argument("key")
    p_plan_unset.add_argument("--plan", required=True)
    p_plan_unset.add_argument("--inventory", default=None)


def _build_parser():
    parser = argparse.ArgumentParser(prog="ai-kit-gsd-curated-config")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ensure-project").add_argument("--project-dir", required=True)

    p_profile = sub.add_parser("apply-profile")
    p_profile.add_argument("--project-dir", required=True)
    p_profile.add_argument("--profile", required=True, choices=VALID_MODEL_PROFILES)

    p_critical = sub.add_parser("apply-critical-agents")
    p_critical.add_argument("--project-dir", required=True)

    _register_read_parsers(sub)

    sub.add_parser("detect-execution-candidate")
    sub.add_parser("detect-review-candidate")

    p_apply_execution = sub.add_parser("apply-execution")
    p_apply_execution.add_argument("--project-dir", required=True)
    p_apply_execution.add_argument("--cli", default=None)
    p_apply_execution.add_argument("--model", default=None)

    p_apply_review = sub.add_parser("apply-review")
    p_apply_review.add_argument("--project-dir", required=True)
    p_apply_review.add_argument("--cli", required=True)
    p_apply_review.add_argument("--model", required=True)

    p_detect_claude_md_path = sub.add_parser("detect-claude-md-path")
    p_detect_claude_md_path.add_argument("--project-dir", required=True)

    p_detect_frontend = sub.add_parser("detect-frontend")
    p_detect_frontend.add_argument("--project-dir", required=True)

    p_apply_claude_md_path = sub.add_parser("apply-claude-md-path")
    p_apply_claude_md_path.add_argument("--project-dir", required=True)
    p_apply_claude_md_path.add_argument("--path", required=True)

    p_inventory = sub.add_parser(
        "inventory",
        help="read-only snapshot; runs the project's own gsd-core (node), so only use it "
        "on trusted checkouts",
    )
    p_inventory.add_argument("--project-dir", required=True)
    p_inventory.add_argument("--host", choices=host.HOSTS, default=None)
    p_inventory.add_argument(
        "--refresh",
        action="store_true",
        help="force detect-runtimes and a full catalog fetch",
    )

    _register_plan_edit_parsers(sub)

    p_apply = sub.add_parser("apply")
    p_apply.add_argument("--plan", required=True)
    p_apply.add_argument("--inventory", required=True)
    p_apply.add_argument("--project-dir", required=True)
    p_apply.add_argument("--dry-run", action="store_true")

    _register_followups_parser(sub)

    p_apply_workflow_defaults = sub.add_parser("apply-workflow-defaults")
    p_apply_workflow_defaults.add_argument("--project-dir", required=True)
    p_apply_workflow_defaults.add_argument(
        "--ui-phase", required=True, choices=("true", "false")
    )
    p_apply_workflow_defaults.add_argument(
        "--ui-review", required=True, choices=("true", "false")
    )
    _register_skill_sort_parsers(sub)
    return parser


def _register_skill_sort_parsers(sub) -> None:
    """Register the review package's flags without loading it, so another command never
    depends on that sibling; the handler loads it and checks the role (SPEC R2, D-09)."""
    sub.add_parser("classify-skills").add_argument("--cwd", default=None)
    confirm = sub.add_parser("confirm-skill-role")
    confirm.add_argument("--name", required=True)
    confirm.add_argument("--role", required=True)
    confirm.add_argument("--global", dest="use_global", action="store_true")
    confirm.add_argument("--cwd", default=None)


def _cmd_skill_sort(args, which_fn, run_fn, env_fn) -> int:
    """Run the review package's skill-sort handlers with this CLI's seams."""
    module = gsd_catalog.load_ai_kit_spec_module("skill_classify")
    if module is None:
        print(f"ai-kit-gsd-curated-config: {gsd_catalog.SIBLING_MISSING}", file=sys.stderr)
        return 2
    try:
        return module.COMMANDS[args.command](args, host.InventoryDeps(which_fn, run_fn, env_fn))
    except ValueError as exc:
        print(f"ai-kit-gsd-curated-config: config error: {exc}", file=sys.stderr)
        return 2


_COMMAND_HANDLERS = {
    "ensure-project": _cmd_ensure_project,
    "ensure-runner": _cmd_ensure_runner,
    "apply-profile": _cmd_apply_profile,
    "apply-critical-agents": _cmd_apply_critical_agents,
    "detect-execution-candidate": _cmd_detect_execution_candidate,
    "detect-review-candidate": _cmd_detect_review_candidate,
    "apply-execution": _cmd_apply_execution,
    "apply-review": _cmd_apply_review,
    "detect-claude-md-path": _cmd_detect_claude_md_path,
    "detect-frontend": _cmd_detect_frontend,
    "apply-claude-md-path": _cmd_apply_claude_md_path,
    "apply-workflow-defaults": _cmd_apply_workflow_defaults,
    "inventory": _cmd_inventory,
    "recommend": _cmd_recommend,
    "plan-set": _cmd_plan_set,
    "plan-unset": _cmd_plan_unset,
    "apply": _cmd_apply,
    "followups": _cmd_followups,
    "gsd-docs": _cmd_gsd_docs,
    "cascade": _cmd_cascade,
    "classify-skills": _cmd_skill_sort,
    "confirm-skill-role": _cmd_skill_sort,
}


def main(
    argv: list,
    which_fn=shutil.which,
    run_fn=subprocess.run,
    env_fn=lambda: dict(os.environ),
    connect_fn=None,
) -> int:
    args = _build_parser().parse_args(argv)
    handler = _COMMAND_HANDLERS.get(args.command)
    if handler is None:
        _build_parser().error(f"unknown command: {args.command}")
    if args.command == "inventory":
        probe = connect_fn or socket.create_connection
        return _cmd_inventory(args, which_fn, run_fn, env_fn, probe)
    return handler(args, which_fn, run_fn, env_fn)
