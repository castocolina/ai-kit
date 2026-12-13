import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Any, NamedTuple

from ai_kit_spec import (
    capability_block,
    catalog_cmds,
    catalog_fetch,
    code_review,
    config_migrate,
    config_status,
    edit_pass,
    effort_probe,
    fold_check,
    jev_names,
    jev_review,
    lane_effort,
    lane_ping,
    lane_settings,
    lane_switch,
    lane_transport,
    optional_sources,
    prompt_guard,
    propose_cmds,
    provider_check,
    review_log,
    role_orders,
    routing,
    runner_facts,
    secret_shapes,
    skill_classify,
    skill_table,
    toml_splice,
    trust,
    usability,
)
from ai_kit_spec.arena_source import fetch_arena
from ai_kit_spec.cache import (
    cache_read_json,
    cache_write_json,
)
from ai_kit_spec.capability_block import LaneRefused
from ai_kit_spec.catalog_attribution import attribution_lines, catalog_sources
from ai_kit_spec.catalog_build import (
    CatalogSources,
    _anthropic_model_ids,
    _runtime_meta_from_snapshot,
    build_model_catalog,
)
from ai_kit_spec.catalog_facts import FactsInputs
from ai_kit_spec.catalog_labels import now_iso
from ai_kit_spec.commands import (
    ResolvedReviewer,
    execute_cli_error,
    render_reviewer_command,
    split_command_template,
)
from ai_kit_spec.config_io import (
    DEFAULT_POLICY,
    ConfigError,
    cfg_combine,
    cfg_folder_lock,
    cfg_lanes_table,
    cfg_lanes_view,
    cfg_local_path,
    cfg_migrate_project,
    cfg_migrate_target,
    cfg_parse_toml_bytes,
    cfg_project_trust_bytes,
    cfg_read_bytes,
    cfg_render_lanes,
    cfg_resolve,
    cfg_trust_store_dir,
    resolve_timeout_tiers,
)
from ai_kit_spec.detection import (
    CLAUDE_MODEL_ALIASES,
    LOOPBACK_URLOPEN,
    RUNTIMES,
    OpencodeSeams,
    advice_line,
    build_runtimes_snapshot,
    cache_runtimes_path,
    detect_current_runtime,
    detect_tool_availability,
    detect_unlisted_runtimes,
    find_code_index_alternative,
    group_models_by_family,
    normalize_runtime_keys,
    removed_runtime_message,
    runtime_id,
)
from ai_kit_spec.execute_dispatch import ExecuteDispatchSpec, dispatch_execute
from ai_kit_spec.local_secrets import load_secret
from ai_kit_spec.model_catalog import (
    CATALOG_SCHEMA_VERSION,
    apply_heuristic_corrections,
    cache_catalog_path,
    canonical_key,
    catalog_schema_is_current,
    join_catalog_meta,
    locked_catalog_update,
    merge_catalog_entry,
    rebase_on_current,
    split_catalog_meta,
)
from ai_kit_spec.model_sources import fetch_artificial_analysis, fetch_models_dev
from ai_kit_spec.models_config import read_models_settings
from ai_kit_spec.quota import (
    QUOTA_TTL_SECONDS,
    ProbeSeams,
    cache_quota_path,
    probe_reviewer_quota,
    refresh_quota_cache,
    resolve_reviewers,
    to_resolved,
)
from ai_kit_spec.review_reports import (
    merge_findings,
    render_merged_report,
    report_status,
)
from ai_kit_spec.reviewer_dispatch import (
    ReviewerDispatchSpec,
    ReviewerSeams,
    dispatch_reviewer,
    row_is_native,
)
from ai_kit_spec.routing import RuntimesSeams
from ai_kit_spec.runner_dispatch import (
    RunnerSpec,
    build_runner_argv,
    preview_model_id,
    print_argv_lines,
    review_spec,
    run_custom_command,
    run_runner,
    run_runner_tiers,
    spec_with_effort,
)
from ai_kit_spec.tooling_guidance import resolve_cross_ai_template_path
from ai_kit_spec.vendor import infer_vendor_from_model


def _default_env_fn():
    return dict(os.environ)


class FetchBuildInputs(NamedTuple):
    discovered: list
    existing_catalog: dict
    catalog_meta: dict
    sources: CatalogSources
    skip_fetch: bool
    runtime_meta: dict
    facts_inputs: object = None


class FetchedSources(NamedTuple):
    sources: CatalogSources
    catalog_meta: dict
    skip_fetch: bool
    results: dict
    settings: object
    source_at: dict
    sidecar: dict | None


class FetchCatalogOutput(NamedTuple):
    catalog: dict
    catalog_meta: dict
    rejections: list
    unmatched: list
    inputs: FetchBuildInputs


class CliDeps(NamedTuple):
    which_fn: Callable[..., str | None] = shutil.which
    run_fn: Callable[..., subprocess.CompletedProcess] = subprocess.run
    dispatch_execute_fn: Callable[..., dict] = dispatch_execute
    dispatch_reviewer_fn: Callable[..., dict] = dispatch_reviewer
    runner_fn: Callable[..., Any] = run_runner
    runner_tiers_fn: Callable[..., Any] = run_runner_tiers
    custom_fn: Callable[..., Any] = run_custom_command
    env_fn: Callable[[], dict[str, str]] = _default_env_fn
    load_secret_fn: Callable[..., Any] = load_secret
    fetch_models_dev_fn: Callable[..., Any] = fetch_models_dev
    fetch_artificial_analysis_fn: Callable[..., Any] = fetch_artificial_analysis
    fetch_arena_fn: Callable[..., Any] = fetch_arena
    popen_fn: Callable[..., Any] = subprocess.Popen  # the opencode 2.x image probe server
    urlopen_fn: Callable[..., Any] = LOOPBACK_URLOPEN  # its loopback API call
    score_judge_fn: Callable[..., Any] = jev_names.score_judge

    def probe_seams(self) -> ProbeSeams:
        """The runner and launcher a probe or a quota refresh spawns through."""
        return ProbeSeams(self.runner_fn, self.custom_fn, self.env_fn)


def _register_cache_detect_parsers(sub: argparse._SubParsersAction) -> None:

    p_cache_path = sub.add_parser("cache-path")
    p_cache_path.add_argument("--kind", choices=["runtimes", "quota", "catalog"], required=True)

    sub.add_parser("detect-tools")
    sub.add_parser("detect-current-runtime")

    p_detect = sub.add_parser("detect-runtimes")
    p_detect.add_argument(
        "--runtime", dest="extra_runtime", action="append", default=[],
        help="a runtime id missing from the table; shown as installed, no listing (35 R1)",
    )
    p_detect.add_argument(
        "--save", default=None, help="write the snapshot to this path via cache_write_json"
    )
    p_detect.add_argument(
        "--if-stale", default=None, metavar="PATH",
        help=(
            "skip detection entirely (print {} and exit 0) when PATH exists, "
            "is fresher than RUNTIMES_TTL_SECONDS, and carries the current "
            "schema_version (a missing or older version always re-detects); "
            "when claude is installed the skip additionally requires the cached "
            "claude model list (aliases/full ids/source) to match what the current "
            "model-catalog.json _meta yields, since those ids are derived from the "
            "catalog; else detect and --save to PATH"
        ),
    )
    p_check_providers = sub.add_parser(
        "check-providers",
        help="report opencode providers configured but no longer served (read-only)")
    p_check_providers.add_argument(
        "--cwd", default=None,
        help="project dir holding .aikit/config.toml; defaults to the process cwd")



def _register_catalog_parsers(sub: argparse._SubParsersAction) -> None:
    p_catalog = sub.add_parser("fetch-model-catalog")
    p_catalog.add_argument(
        "--runtimes-json", required=True,
        help="path to a detect-runtimes snapshot (as saved via --save/--if-stale)")
    p_catalog.add_argument("--catalog-path", required=True)
    p_catalog.add_argument("--cwd", default=None,
                            help="for resolving config.toml's already-registered "
                                 "single-provider-CLI models; defaults to the process cwd")
    p_catalog.add_argument(
        "--extra-candidate", action="append", default=[], metavar="CLI:MODEL_ID",
        help="repeatable; a wizard-typed single-provider-CLI candidate not yet in "
             "the config.toml [lanes] roster (e.g. a first-time codex setup with "
             "nothing registered yet) -- still goes through the same matching/enrichment "
             "path as anything else.")
    p_catalog.add_argument(
        "--jev", action="store_true",
        help=("ask jev-fast-decision, when installed, for unmatched names and unknown classes "
              "(35 D-04, D-06)"),
    )
    p_catalog.add_argument(
        "--if-stale", action="store_true",
        help="gate NETWORK CALLS ONLY: when --catalog-path exists, is fresher than "
             "CATALOG_TTL_SECONDS, and its _meta.schema_version is current (a missing or "
             "older version is always re-fetched), skip fetching models.dev/Artificial "
             "Analysis and reuse "
             "cached fields for every already-known candidate -- candidate DISCOVERY/"
             "RECONCILIATION (runtimes snapshot + registered single-provider-CLI models + "
             "--extra-candidate) always runs regardless of this flag, every invocation, so a "
             "brand-new candidate is never silently missed just because the catalog is fresh "
             "(CRITICAL finding: an earlier draft exited before even building the candidate "
             "list when fresh, which is wrong -- freshness should only ever skip re-fetching, "
             "never skip reconciling what's newly installed).")
    # MEDIUM finding: spec Section 8 names a `fetch-model-catalog --force` flag for manual
    # refresh. This plan deliberately does NOT add a separate `--force` flag: the command's
    # default behavior (no flag at all) already re-fetches both external sources unconditionally
    # -- `skip_fetch` below is only ever true when `--if-stale` is explicitly passed AND the
    # cache is fresh. So "run without `--if-stale`" IS the manual-refresh/force path the spec
    # names; a dedicated `--force` flag would be a same-effect alias, not new behavior, and is
    # intentionally omitted here rather than left as a silent, unrecorded gap.

    p_confirm = sub.add_parser("confirm-catalog-entry")
    p_confirm.add_argument("--catalog-path", required=True)
    p_confirm.add_argument("--entry-json", required=True,
                            help="path to a temp JSON file: {\"model_id\": ..., \"entry\": {...}} "
                                 "-- same JSON-temp-file convention as render-toml's --json-config")

    p_apply_correction = sub.add_parser("apply-heuristic-correction")
    p_apply_correction.add_argument("--catalog-path", required=True)
    p_apply_correction.add_argument("--model-id", required=True)
    p_apply_correction.add_argument(
        "--corrections-json", required=True,
        help="path to a temp JSON file: a flat object of any subset of "
             "is_router/batch_mode/fallback_quota, e.g. {\"is_router\": false}")

    p_quota = sub.add_parser("probe-quota")
    p_quota.add_argument("--cwd", required=True)
    p_quota.add_argument("--quota-path", help="required unless --list-keys")
    p_quota.add_argument(
        "--no-save-runtimes", action="store_true",
        help="route from the runtimes cache but never write it (pair with a throwaway "
             "--quota-path for a run that persists nothing)")
    p_quota.add_argument(
        "--no-migrate", action="store_true",
        help="read an old roster read-only and report the pending migration instead of "
             "migrating it (the --check-only flow)")

    p_quota.add_argument(
        "--role", choices=["review", "execute", "both"], default="review",
        help="which role's lanes to probe: review (default, the review flow), execute, or both "
             "(the review order, then execute lanes not already listed; the --check-only flow); "
             "execute probes its order first, then its other lanes")
    p_quota.add_argument(
        "--list-keys", action="store_true",
        help="print the lanes the probe would call, as one JSON list, and stop: no model call, "
             "no migration, no cache or quota write (the --check-only preflight)")

    p_resolve = sub.add_parser("resolve-reviewers")
    p_resolve.add_argument("--cwd", required=True)
    p_resolve.add_argument("--quota-path", required=True)
    p_resolve.add_argument("--source-vendor", default="")  # "" = no same-vendor skip
    p_resolve.add_argument("--cross-ai", action="store_true")



_EFFORT_HELP = ("the lane's effort level, passed to the runner as --effort; the runner "
                "applies it in the runtime's own form or reports it ignored with a reason")


def _register_report_parsers(sub: argparse._SubParsersAction) -> None:
    p_merge = sub.add_parser("merge-reports")
    p_merge.add_argument("--doc-paths", required=True)
    p_merge.add_argument("reports", nargs="+", help="key=path/to/report.md")
    p_merge.add_argument("--extra-findings", type=fold_check.read_extra_findings, default=None,
                         help="a findings file merged under the reviewer tag fold-check; "
                         "never a lane")
    p_merge.add_argument("--lane-log", default=None,
                         help="the review's round log; with it a failed lane is recorded "
                              "and the other lanes still merge")
    p_merge.add_argument("--round", type=int, default=None,
                         help="the review round of these reports (needs --lane-log)")
    p_merge.add_argument("--cwd", default=None,
                         help="the reviewed project root; its review order sorts the Judged by "
                              "line (needs --lane-log)")

    p_toml = sub.add_parser("render-toml")
    p_toml.add_argument("--catalog-path", default=None, help="model catalog for the effort check")
    p_toml.add_argument("--runtimes-json", default=None,
                        help="runtimes snapshot for the effort check")
    p_toml.add_argument(
        "--json-config", required=True, help="path to a JSON file shaped like the TOML config"
    )
    p_toml.add_argument(
        "--out", default=None,
        help=(
            "also write the rendered TOML to this path (atomic, creating parent dirs) "
            "instead of only printing it"
        ),
    )
    p_toml.add_argument(
        "--replace", action="store_true",
        help="allow --out to replace an existing file (only after the user approved it)",
    )

    p_toml.add_argument(
        "--keep-backup", action="store_true",
        help=f"keep a migrated old roster as a .migrated copy (default: deleted after the value "
             f"check; same as {config_migrate.KEEP_BACKUP_ENV}=1)")

    p_render = sub.add_parser("render-command")
    p_render.add_argument("--reviewers-json", required=True,
                           help="path to resolve-reviewers' saved JSON array output")
    p_render.add_argument("--index", type=int, required=True,
                           help="0 for the primary/only reviewer, 1 for the secondary")
    p_render.add_argument("--prompt-file", required=True)

    p_tiers = sub.add_parser("resolve-timeout-tiers")
    p_tiers.add_argument("--cwd", required=True)
    p_tiers.add_argument("--reviewers-json", required=True,
                          help="path to resolve-reviewers' saved JSON array output")
    p_tiers.add_argument("--index", type=int, required=True)

    p_trust = sub.add_parser("trust-local")
    p_trust.add_argument("--cwd", required=True)
    trust_mode = p_trust.add_mutually_exclusive_group()
    trust_mode.add_argument("--show", action="store_true",
                             help="print each reviewer's exact argv (or its refusal) plus "
                                  "trust status; writes nothing")
    trust_mode.add_argument("--revoke", action="store_true",
                             help="delete this file's trust records (all content hashes)")

    p_vendor = sub.add_parser("infer-vendor")
    p_vendor.add_argument("--model", required=True)
    p_vendor.add_argument("--runtime", default="",
                          help="the lane's runtime; a claude short alias resolves to anthropic")

    p_build_cmd = sub.add_parser("build-command")
    p_build_cmd.add_argument("--runtime", "--cli", dest="runtime", required=True,
                              help="runtime id, e.g. opencode, cursor")
    p_build_cmd.add_argument("--role", choices=["review", "execute"], default="review",
                              help="the lane role; execute builds the exec-mode flags "
                                   "(default review)")
    p_build_cmd.add_argument("--effort", default=None, help=_EFFORT_HELP)
    p_build_cmd.add_argument("--service-tier", default=None)
    p_build_cmd.add_argument("--mode", default=None,
                              help="cursor only: 'plan' or 'ask' (both read-only); "
                                   "omitted, the runner uses ask")

    p_build_model = sub.add_parser("build-model-id")
    p_build_model.add_argument("--runtime", "--cli", dest="runtime", required=True,
                                help="runtime id, e.g. opencode, cursor")
    p_build_model.add_argument("--base-model", required=True)
    p_build_model.add_argument("--effort", default=None)
    p_build_model.add_argument("--fast", choices=["true", "false"], default=None)
    p_build_model.add_argument("--context", default=None)

    p_group = sub.add_parser("group-models")
    p_group.add_argument(
        "--runtimes-json", required=True,
        help="path to a detect-runtimes snapshot (as saved via --save/--if-stale)"
    )
    p_group.add_argument("--runtime", "--cli", dest="runtime", required=True,
                          help="which runtime's models array to group, e.g. opencode, cursor")

    p_alt = sub.add_parser("check-code-index-alternative")
    p_alt.add_argument("--runtime", "--cli", dest="runtime", required=True,
                        help="runtime id, e.g. opencode, cursor")
    p_alt.add_argument("--model", required=True)
    p_alt.add_argument("--runtimes-json", required=True)



def _register_dispatch_parsers(sub: argparse._SubParsersAction) -> None:
    p_dispatch = sub.add_parser("dispatch-execute")
    p_dispatch.add_argument("--runtime", "--cli", dest="runtime", required=True,
                             help="runtime id, e.g. opencode, cursor; never 'native'/None here "
                                  "-- a native candidate executes in-process and never reaches "
                                  "this subcommand at all")
    p_dispatch.add_argument("--model", required=True)
    p_dispatch.add_argument("--effort", default=None, help=_EFFORT_HELP)
    p_dispatch.add_argument("--service-tier", default=None)
    p_dispatch.add_argument("--target-dir", required=True)
    p_dispatch.add_argument("--prompt-file", required=True,
                             help="the phase task prompt -- kept as a file (like render-command's "
                                  "own --prompt-file) since a real prompt can be large; pass '-' "
                                  "to read the prompt from this process's own stdin instead -- "
                                  "the shape needed to drop this subcommand straight into a "
                                  "target framework's own stdin-piping hook (e.g. GSD's "
                                  "workflow.cross_ai_command, which always pipes its task prompt "
                                  "via stdin into whatever command that key names)")
    p_dispatch.add_argument(
        "--heartbeat-interval", type=int, default=30,
        help="accepted for compatibility; the runner prints its own heartbeat",
    )
    p_dispatch.add_argument("--timeout", type=int, required=True)
    p_dispatch.add_argument("--format-block-file", default=None,
                             help="e.g. GSD's own real SUMMARY.md shape -- omit for a dispatch "
                                  "mode whose caller already knows its own output convention")
    p_dispatch.add_argument("--tool-availability-json", default=None)
    p_dispatch.add_argument("--files", nargs="*", default=None,
                            help="every path the prompt embeds; validated; without it no "
                                 "capability block is built (a stderr note says so); pass --files "
                                 "with no "
                                 "value for none")
    p_dispatch.add_argument("--agents-tooling-path", default=None)
    p_dispatch.add_argument("--code-index-registered", action="store_true")
    p_dispatch.add_argument(
        "--stdout-only", action="store_true",
        help="print ONLY the dispatched CLI's own stdout (result['stdout'], verbatim, no JSON "
             "envelope) and exit with its own returncode, instead of printing the full JSON "
             "result and always exiting 0/1 -- the exact contract a caller capturing this "
             "subcommand's stdout as a real artifact needs (e.g. GSD's own cross_ai_delegation "
             "step, which redirects workflow.cross_ai_command's raw stdout straight into a "
             "SUMMARY.md candidate file and inspects the real exit code, never a JSON wrapper)")

    p_dispatch_reviewer = sub.add_parser("dispatch-reviewer")
    p_dispatch_reviewer.add_argument(
        "--reviewers-json", required=True,
        help="path to resolve-reviewers' saved JSON array output -- this subcommand renders "
             "the entry's own command template itself (never take a pre-rendered --command "
             "string: the render must happen AFTER the tooling-guidance prefix is composed, "
             "or a CLI that inlines {prompt} into its command line never receives it)")
    p_dispatch_reviewer.add_argument(
        "--index", type=int, required=True,
        help="0 for the primary/only reviewer, 1 for the secondary")
    p_dispatch_reviewer.add_argument("--prompt-file", required=True,
                                      help="pass '-' to read the prompt from this process's "
                                           "own stdin")
    p_dispatch_reviewer.add_argument(
        "--timeout-tiers", required=True,
        help="comma-separated seconds, e.g. '600,1200,1800' -- escalation order")
    p_dispatch_reviewer.add_argument("--tool-availability-json", default=None)
    p_dispatch_reviewer.add_argument(
        "--files", nargs="*", default=None,
        help="paths embedded in the prompt; omit for no block, or pass --files with no values")
    p_dispatch_reviewer.add_argument("--agents-tooling-path", default=None)
    p_dispatch_reviewer.add_argument(
        "--cwd", default=None,
        help="working directory for the review subprocess; default is the caller's own cwd")
    p_dispatch_reviewer.add_argument(
        "--stdout-only", action="store_true",
        help="print ONLY the dispatched reviewer's own stdout and exit with its real "
             "returncode, same contract as dispatch-execute's own --stdout-only")
    p_dispatch_reviewer.add_argument(
        "--lane-log", default=None,
        help="the review's round log; a failed dispatch is recorded there")
    p_dispatch_reviewer.add_argument("--round", type=int, default=None)
    p_dispatch_reviewer.add_argument(
        "--transport-record", default=None,
        help="the run's lane-transport record; default: transport.json beside --lane-log")

    p_check = sub.add_parser("check-reviewer")
    p_check.add_argument("--key", default="candidate")
    p_check.add_argument("--model", default="")
    p_check.add_argument("--vendor", default="")
    p_check.add_argument("--runtime", "--cli", dest="runtime", default=None,
                          help="runtime id, e.g. opencode, cursor; omit for a native candidate")
    p_check.add_argument("--command", dest="reviewer_command", default=None,
                          help="custom entry only (never with --runtime): the command template")
    p_check.add_argument("--extra-json", default=None,
                          help="JSON object of extra {placeholder} fields the template needs")
    p_check.add_argument("--effort", default=None,
                         help="probe effort with the test call; stores nothing; "
                              "never with --catalog-path")
    p_check.add_argument(
        "--catalog-path", default=None,
        help="record the result as runtimes[<runtime>].usability of this catalog (35 D-10)",
    )



def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="review-spec")
    sub = parser.add_subparsers(dest="command", required=True)
    _register_cache_detect_parsers(sub)
    _register_catalog_parsers(sub)
    _register_report_parsers(sub)
    _register_dispatch_parsers(sub)
    catalog_cmds.register_parsers(sub)
    propose_cmds.register_parsers(sub)
    config_status.register_parsers(sub)
    capability_block.register_parsers(sub)
    edit_pass.register_parsers(sub)
    skill_table.register_parsers(sub)
    skill_classify.register_parsers(sub)
    lane_ping.register_parsers(sub)
    lane_switch.register_parsers(sub)
    jev_review.register_parsers(sub)
    fold_check.register_parsers(sub)
    code_review.register_parsers(sub)
    return parser

def _cmd_cache_path(args: argparse.Namespace, deps: CliDeps) -> int:
    env = dict(os.environ)
    if args.kind == "runtimes":
        print(cache_runtimes_path(env))
    elif args.kind == "catalog":
        print(cache_catalog_path(env))
    else:
        print(cache_quota_path(env))
    return 0

def _cmd_detect_tools(args: argparse.Namespace, deps: CliDeps) -> int:
    print(json.dumps(detect_tool_availability(which_fn=deps.which_fn)))
    return 0

def _cmd_check_providers(args: argparse.Namespace, deps: CliDeps) -> int:
    cwd = args.cwd or os.getcwd()
    for line in provider_check.check_providers_report(deps, deps.env_fn(), cwd):
        print(line)
    return 0


def _cmd_detect_current_runtime(args: argparse.Namespace, deps: CliDeps) -> int:
    print(json.dumps({"host": detect_current_runtime(deps.env_fn())}))
    return 0

def _cmd_detect_runtimes(args: argparse.Namespace, deps: CliDeps) -> int:
    def _read_default_catalog():
        # 16 D-04: detect-runtimes has no catalog-path flag -- it reads the standard
        # cache location derived from deps.env_fn(). A nested def, not an assigned lambda,
        # so ruff's lambda-assignment rule never fires.
        return cache_read_json(cache_catalog_path(deps.env_fn()))

    # 16 D-12: the skip requires a fresh mtime, the current schema_version and a claude
    # entry matching the current catalog. The test lives in routing so this caller and the
    # bounded refresh cannot drift.
    if (args.if_stale and not args.extra_runtime
            and routing.runtimes_cache_is_fresh(args.if_stale, deps.env_fn())):
        cached = cache_read_json(args.if_stale) or {}
        if runner_facts.refresh_fact(cached, deps.which_fn, deps.run_fn):
            cache_write_json(args.if_stale, cached)
        print(json.dumps({}))  # fresh — caller should treat this as "nothing to do"
        return 0
    snapshot = build_runtimes_snapshot(which_fn=deps.which_fn, run_fn=deps.run_fn,
                                        catalog_fn=_read_default_catalog,
                                        opencode=OpencodeSeams(deps.popen_fn, deps.urlopen_fn,
                                                               deps.env_fn()))
    snapshot["clis"].update(detect_unlisted_runtimes(args.extra_runtime, deps.which_fn))
    _drop_removed_runtimes(args.extra_runtime)
    runner_facts.refresh_fact(snapshot, deps.which_fn, deps.run_fn)
    save_path = args.if_stale or args.save
    if save_path:
        cache_write_json(save_path, snapshot)
    print(json.dumps(snapshot))
    return 0



def _drop_removed_runtimes(ids) -> None:
    """Say on stderr, once per id, why a removed runtime id named with --runtime is not detected
    (39.1 D-02); detect_unlisted_runtimes already leaves it out of the snapshot."""
    for rid in dict.fromkeys(ids):
        message = removed_runtime_message(rid)
        if message is not None:
            print(f"detect-runtimes: {message}", file=sys.stderr)


def _custom_entry_runtime(reviewer: dict) -> str | None:
    """The table runtime whose binary a custom entry's `{model}` command launches (a custom
    entry stores a command and no runtime), else None."""
    command = reviewer.get("command")
    if reviewer.get("runtime") or not isinstance(command, str) or "{model}" not in command:
        return None
    try:
        argv = split_command_template(str(reviewer.get("key", "")), command)
    except ValueError:
        return None
    binary = os.path.basename(argv[0]) if argv else ""
    return next((rid for rid, row in RUNTIMES.items() if binary in row.binaries), None)


def _discovered_catalog_candidates(
    runtimes: dict, args: argparse.Namespace, deps: CliDeps
) -> list:
    # A cache written before 39.1 can still hold a removed runtime's row (39.1 D-02).
    clis = {rid: data for rid, data in normalize_runtime_keys(runtimes.get("clis")).items()
            if removed_runtime_message(rid) is None}
    discovered = [
        {"runtime": cli_name, "model_id": model_id}
        for cli_name, cli_data in clis.items()
        for model_id in cli_data.get("models", [])
    ]
    single_provider_clis = {
        name
        for name, data in clis.items()
        if data.get("installed") and "models" not in data
    }
    if single_provider_clis:
        cwd = args.cwd or os.getcwd()
        resolved = cfg_resolve(cwd, deps.env_fn())
        for reviewer in resolved.get("reviewers", []):
            runtime = reviewer.get("runtime") or _custom_entry_runtime(reviewer)
            if runtime in single_provider_clis and reviewer.get("model"):
                discovered.append({"runtime": runtime, "model_id": reviewer["model"]})
    for raw in args.extra_candidate:
        cli_name, _, model_id = raw.partition(":")
        removed = removed_runtime_message(cli_name)
        if removed is not None:
            print(f"fetch-model-catalog: {removed}", file=sys.stderr)
        elif cli_name and model_id:
            discovered.append({"runtime": cli_name, "model_id": model_id})
    return discovered


def _fetch_catalog_external_sources(
    deps: CliDeps, args: argparse.Namespace, catalog_meta: dict
) -> FetchedSources:
    env = deps.env_fn()
    settings = read_models_settings(args.cwd or os.getcwd(), env)
    path = args.catalog_path + ".fetch-meta.json"
    now = time.time()
    meta = catalog_fetch.read_fetch_meta(path, now)
    api_key = deps.load_secret_fn(env, "ARTIFICIAL_ANALYSIS_API_KEY") or ""
    plan = catalog_fetch.source_plan(
        meta, settings,
        catalog_fetch.PlanFlags(bool(args.if_stale), catalog_schema_is_current(catalog_meta)),
        api_key, now,
    )
    raw = catalog_fetch.fetch_sources(deps, plan, api_key, args.catalog_path)
    skip_fetch = not any(result["fetched"] for result in raw.results.values())
    sidecar = catalog_fetch.updated_fetch_meta(meta, raw.results, now) if not skip_fetch else None
    catalog_meta = {**catalog_meta, "schema_version": CATALOG_SCHEMA_VERSION}
    return FetchedSources(raw.sources, catalog_meta, skip_fetch, raw.results, settings,
                          raw.source_at, sidecar)


def _claude_seed_provider() -> str:
    row = next(row for row in optional_sources.SEED_ROWS if row.runtime == "claude")
    provider = row.models_dev_provider
    if provider is None:
        raise ValueError("the claude seed row names no models.dev provider")
    return provider


def _finalize_fetch_catalog_meta(
    catalog: dict,
    catalog_meta: dict,
    anthropic_ids: list,
    materialized: bool,
) -> dict:
    if materialized:
        anthropic_ids = [
            i
            for i in anthropic_ids
            if canonical_key(_claude_seed_provider(), i) in catalog
            and "claude" in catalog[canonical_key(_claude_seed_provider(), i)].get("runtimes", {})
        ]
    if anthropic_ids:
        catalog_meta["anthropic_model_ids"] = anthropic_ids
        catalog_meta["anthropic_model_ids_as_of"] = time.strftime("%Y-%m-%d")
    return catalog_meta


def _write_fetch_catalog_result(args, out: FetchCatalogOutput, fetched: FetchedSources) -> None:
    written = locked_catalog_update(
        args.catalog_path,
        lambda current: join_catalog_meta(
            rebase_on_current(split_catalog_meta(current)[0], out.catalog), out.catalog_meta
        ),
        replace_unreadable=True,
    )
    if fetched.sidecar is not None:
        cache_write_json(args.catalog_path + ".fetch-meta.json", fetched.sidecar)
    print(json.dumps({
        "catalog_path": args.catalog_path,
        "entry_count": len(out.catalog),
        "rejections": out.rejections,
        "unmatched": out.unmatched,
        "discovered": out.inputs.discovered,
        "models_dev_ok": out.inputs.sources.models_dev_ok,
        "artificial_analysis_ok": out.inputs.sources.aa_ok,
        "fetch_skipped": fetched.skip_fetch,
        "arena_ok": fetched.sources.arena_ok,
        "sources": fetched.results,
        "attribution": attribution_lines(catalog_sources(split_catalog_meta(written)[0])),
    }))


def _claude_catalog_candidates(
    discovered: list, anthropic_ids: list, which_fn
) -> tuple[list, bool]:
    if not anthropic_ids or not which_fn("claude"):
        return [], False
    listed = {(c["runtime"], c["model_id"]) for c in discovered}
    claude_candidates = [
        {"runtime": "claude", "model_id": model_id}
        for model_id in anthropic_ids
        if ("claude", model_id) not in listed
    ]
    return claude_candidates, True

def _optional_candidates_for_fetch(inputs, deps, claude_candidates):
    snapshot = inputs.facts_inputs.snapshot if inputs.facts_inputs is not None else {}
    store = cache_read_json(optional_sources.store_path(deps.env_fn())) or {}
    optional = catalog_cmds.optional_fetch_candidates(snapshot, store, inputs.sources)
    taken = {
        (candidate["runtime"], candidate["model_id"])
        for candidate in inputs.discovered + claude_candidates
    }
    return optional, catalog_cmds.builder_candidates(optional, taken)


def _run_fetch_catalog_build(
    inputs: FetchBuildInputs, deps: CliDeps
) -> FetchCatalogOutput:
    anthropic_ids = (
        _anthropic_model_ids(inputs.sources.models_dev_data)
        if (not inputs.skip_fetch and inputs.sources.models_dev_ok)
        else []
    )
    claude_candidates, materialized = _claude_catalog_candidates(
        inputs.discovered, anthropic_ids, deps.which_fn
    )
    optional, for_build = _optional_candidates_for_fetch(inputs, deps, claude_candidates)
    catalog, rejections, unmatched = build_model_catalog(
        inputs.discovered + claude_candidates + for_build,
        inputs.sources,
        inputs.existing_catalog,
        runtime_meta=inputs.runtime_meta,
        facts_inputs=inputs.facts_inputs,
    )
    catalog, extra_rejections = catalog_cmds.attach_listed_from(catalog, optional)
    rejections.extend(extra_rejections)
    extra = {("claude", c["model_id"]) for c in claude_candidates}
    filtered = [
        record
        for record in unmatched
        if (record.get("runtime"), record.get("model_id")) not in extra
    ]
    meta = _finalize_fetch_catalog_meta(
        catalog, inputs.catalog_meta, anthropic_ids, materialized
    )
    return FetchCatalogOutput(catalog, meta, rejections, filtered, inputs)


def _cmd_fetch_model_catalog(args: argparse.Namespace, deps: CliDeps) -> int:
    # MEDIUM finding: cache_is_stale is already imported at module level (`from
    # ai_kit_spec.cache import cache_is_stale, cache_read_json, cache_write_json` --
    # confirmed live in the current cli.py) -- no local re-import needed here.
    # load_secret/fetch_models_dev/fetch_artificial_analysis are now imported at module
    # level too (Important finding, coordinator review: this subcommand's real-I/O calls
    # had no injection hook, so the "no API key" branch below was never actually exercised
    # by the test suite -- every existing test dodged it via `--if-stale`). They're threaded
    # through load_secret_fn/fetch_models_dev_fn/fetch_artificial_analysis_fn on CliDeps,
    # same deps.which_fn/deps.run_fn/deps.env_fn convention this repo
    # already uses everywhere else.
    runtimes = cache_read_json(args.runtimes_json) or {}
    runtime_meta = _runtime_meta_from_snapshot(runtimes)
    discovered = _discovered_catalog_candidates(runtimes, args, deps)

    # 16 D-12: split the reserved `_meta` metadata object off so build_model_catalog and
    # _find_existing_key_for_runtime only ever see real `provider/model` entries (every
    # other top-level key of a catalog file is a model entry; `_meta` never is).
    existing_catalog, catalog_meta = split_catalog_meta(
        cache_read_json(args.catalog_path))
    # Important finding (coordinator review): `cache_is_stale(args.catalog_path, ...)` is
    # mtime-based, but `cache_write_json(args.catalog_path, catalog)` below runs on EVERY
    # invocation -- including a skip_fetch run where nothing external was ever queried.
    # That resets the catalog file's own mtime every run regardless of whether a real fetch
    # happened, so once `--if-stale` is invoked more often than every CATALOG_TTL_SECONDS,
    # the external-source data looks perpetually fresh and never actually re-fetches.
    # Freshness for THIS purpose (should we re-fetch from models.dev/Artificial Analysis?)
    # is tracked via a dedicated sidecar file instead, written ONLY when a fetch actually
    # ran this invocation AND at least one source came back genuinely ok -- never touched
    # on a skipped-fetch run, so its own mtime reflects the last REAL fetch, not the last
    # catalog write.
    fetched = _fetch_catalog_external_sources(deps, args, catalog_meta)
    env = deps.env_fn()
    facts_inputs = FactsInputs(
        snapshot=runtimes, settings=fetched.settings, now=now_iso(),
        name_judge=jev_names.name_judge(env) if args.jev else None,
        class_judge=jev_names.class_judge(env) if args.jev else None,
        source_at=fetched.source_at,
    )
    out = _run_fetch_catalog_build(
        FetchBuildInputs(discovered, existing_catalog, fetched.catalog_meta,
                         fetched.sources, fetched.skip_fetch, runtime_meta, facts_inputs),
        deps,
    )
    try:
        _write_fetch_catalog_result(args, out, fetched)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0

def _cmd_confirm_catalog_entry(args: argparse.Namespace, deps: CliDeps) -> int:
    payload = cache_read_json(args.entry_json) or {}
    # Important finding (coordinator review): every other failure mode across these three
    # subcommands returns structured JSON + exit 1 -- a malformed/empty --entry-json used to
    # raise a bare KeyError traceback here instead, via unguarded payload["model_id"]/
    # payload["entry"] access. Validate the payload's shape before ever touching those keys.
    if (not isinstance(payload, dict) or not isinstance(payload.get("model_id"), str)
            or not isinstance(payload.get("entry"), dict)):
        print(json.dumps({
            "confirmed": False,
            "reason": "--entry-json must be an object with a string 'model_id' and an "
                      "object 'entry'"}))
        return 1
    def update(current):
        entries, meta = split_catalog_meta(current)
        merged, reason = merge_catalog_entry(entries, payload["model_id"], payload["entry"])
        if reason:
            raise catalog_cmds.Refused(1, reason)
        return join_catalog_meta(merged, meta)

    try:
        locked_catalog_update(args.catalog_path, update)
    except catalog_cmds.Refused as error:
        print(json.dumps({"confirmed": False, "reason": error.message}))
        return error.code
    except ValueError as error:
        print(json.dumps({"confirmed": False, "reason": str(error)}))
        return 1
    print(json.dumps({"confirmed": True, "model_id": payload["model_id"]}))
    return 0

def _cmd_apply_heuristic_correction(args: argparse.Namespace, deps: CliDeps) -> int:
    # HIGH finding: a raw json.dump(..., open(path, "w")) bypasses this repo's atomic,
    # validated cache-write path -- a crash mid-write can corrupt the catalog file, and
    # nothing here would ever re-validate the result. cache_write_json (already imported,
    # used by every other catalog-writing subcommand) is the ONE write path for
    # model-catalog.json; this subcommand is the ONLY way a heuristic correction is
    # ever persisted, matching confirm-catalog-entry's contract for unmatched candidates.
    # CRITICAL finding: apply_heuristic_corrections now returns (catalog, reason) -- a
    # correction that would produce a schema-invalid entry is rejected here exactly like
    # confirm-catalog-entry rejects an invalid new entry, never silently written.
    corrections = cache_read_json(args.corrections_json) or {}
    def update(current):
        entries, meta = split_catalog_meta(current)
        catalog, reason = apply_heuristic_corrections(entries, args.model_id, corrections)
        if reason:
            raise catalog_cmds.Refused(1, reason)
        return join_catalog_meta(catalog, meta)

    try:
        locked_catalog_update(args.catalog_path, update)
    except catalog_cmds.Refused as error:
        print(json.dumps({"applied": False, "reason": error.message}))
        return error.code
    except ValueError as error:
        print(json.dumps({"applied": False, "reason": str(error)}))
        return 1
    print(json.dumps({"applied": True, "model_id": args.model_id}))
    return 0

def _role_lanes(config: dict, names: tuple) -> list:
    """Lanes from named roles, first key wins; fall back to the flat view if absent."""
    if not any(isinstance(config.get(name), list) for name in names):
        return [e for e in config.get("reviewers", [])
                if isinstance(e, dict) and isinstance(e.get("key"), str)]
    lanes, seen = [], set()
    for name in names:
        entries = config.get(name)
        if isinstance(entries, list):
            for entry in entries:
                if (isinstance(entry, dict) and isinstance(entry.get("key"), str)
                        and entry["key"] not in seen):
                    seen.add(entry["key"])
                    lanes.append(entry)
    return lanes


def _probe_role_keys(config: dict, role: str) -> list:
    """One role's selectable keys (review: its order; execute: its order, then its other lanes),
    or review then unique execute keys for both."""
    names = ("review", "execute") if role == "both" else (role,)
    keys = []
    for name in names:
        order = role_orders.role_order(config, name)
        if name == "execute":
            order = [lane["key"] for lane in lane_settings.selectable_lanes(
                "execute", _role_lanes(config, ("execute",)), order)]
        for key in order:
            if key not in keys:
                keys.append(key)
    return keys


def _probe_lanes(config: dict, role: str) -> list:
    """Probe role lanes in order; both prefers review, including usage-limited lanes."""
    review = {e["key"]: e for e in _role_lanes(config, ("review",))}
    execute = {e["key"]: e for e in _role_lanes(config, ("execute",))}
    first, second = (execute, review) if role == "execute" else (review, execute)
    lanes = []
    for key in _probe_role_keys(config, role):
        entry = first.get(key) or second.get(key)
        if entry is None:
            continue
        if (role == "both" and key in review and key in execute
                and tuple(review[key].get(k) for k in ("runtime", "model", "command"))
                != tuple(execute[key].get(k) for k in ("runtime", "model", "command"))):
            print(f"ai-kit-spec: key '{key}' names different lanes in the review and execute "
                  "roles; the execute lane is not probed (rename one of them)", file=sys.stderr)
        lanes.append(entry)
    return lanes


def _probe_key_list(lanes: list, ladder: list) -> list:
    """The --list-keys preflight: each lane the probe would call, with its whole effective entry."""
    by_key = {entry["key"]: entry for entry in lanes}
    return [{"key": key, "runtime": by_key[key].get("runtime"),
             "model": by_key[key].get("model", ""), "command": by_key[key].get("command"),
             "custom": "command" in by_key[key], "fields": by_key[key]}
            for key in ladder if key in by_key]


def _cmd_probe_quota(args: argparse.Namespace, deps: CliDeps) -> int:
    listing = args.list_keys
    if not (listing or args.quota_path):
        print("probe-quota: --quota-path is required unless --list-keys", file=sys.stderr)
        return 2
    config = cfg_resolve(args.cwd, deps.env_fn(), migrate=not (args.no_migrate or listing))
    lanes = _probe_lanes(config, args.role)
    routes = _route_reviewers(config, deps, persist=not (args.no_save_runtimes or listing),
                              lanes=lanes)
    ladder = routing.probe_keys([entry["key"] for entry in lanes], routes)
    if listing:
        print(json.dumps(_probe_key_list(lanes, ladder)))
        return 0
    existing = cache_read_json(args.quota_path) or {}
    if args.role == "review":
        # A blocked pool is never probed; an expired pool is tried once now by one lane.
        existing = lane_switch.blocked_cache_entries(
            lanes, ladder, existing, time.time(), lane_switch.blocked_reader(deps))
    updated = refresh_quota_cache(
        {**config, "reviewers": lanes}, ladder, existing, QUOTA_TTL_SECONDS,
        seams=deps.probe_seams()._replace(role=args.role),
    )
    cache_write_json(args.quota_path, updated)
    print(json.dumps(updated))
    return 0

def _review_lanes(config: dict) -> list:
    lanes = config.get("review")
    return lanes if isinstance(lanes, list) else config.get("reviewers", [])


def _route_reviewers(config: dict, deps: CliDeps, persist=True,
                     lanes: list | None = None) -> dict[str, str]:
    """Route supplied lanes, or review lanes by default."""
    if lanes is None:
        lanes = _review_lanes(config)
    env = deps.env_fn()
    seams = RuntimesSeams(deps.which_fn, deps.run_fn, deps.popen_fn, deps.urlopen_fn)
    routes = routing.route_all(
        lanes, routing.host_context("review", env, seams, persist))
    by_key = {entry.get("key"): entry for entry in lanes
              if isinstance(entry, dict)}
    for key, decision in routes.items():
        if decision in routing.SKIP_ROUTES:
            print(routing.skip_note(f"reviewer {key}", decision), file=sys.stderr)
        elif decision == "unverified":
            entry = by_key.get(key, {})
            print(routing.unverified_note(f"reviewer {key}", entry.get("runtime"),
                                          entry.get("model", "")), file=sys.stderr)
    return routes


def _cmd_resolve_reviewers(args: argparse.Namespace, deps: CliDeps) -> int:
    env = deps.env_fn()
    config = cfg_resolve(args.cwd, env)
    routes = _route_reviewers(config, deps)
    quota = routing.unroutable_quota(cache_read_json(args.quota_path) or {}, routes)
    reviewers = resolve_reviewers(config, quota, args.source_vendor, args.cross_ai)
    printed = []
    for reviewer in reviewers:
        row = reviewer._asdict()
        row["route"] = routes.get(reviewer.key, "native")
        printed.append(row)
    print(json.dumps(printed))
    return 0

def _cmd_merge_reports(args: argparse.Namespace, deps: CliDeps) -> int:
    if args.lane_log is not None and (args.round is None or args.round < 1 or args.cwd is None):
        print("merge-reports: --lane-log needs --round <N >= 1> and --cwd", file=sys.stderr)
        return 2
    reports = []
    failing = []
    missing = []
    for item in args.reports:
        key, _, path = item.partition("=")
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):  # A-WR-05: a non-UTF-8 lane is a named Failure
            failing.append(key)
            if not os.path.exists(path):
                missing.append(key)
            continue
        status = report_status(text)
        if status is None or status == "failure":
            failing.append(key)
            continue
        reports.append((key, text))
    if args.lane_log is not None:
        return _merge_with_lane_log(args, reports, failing, missing, deps)
    if failing:
        # D-12/R7: any failing or missing lane fails the merge — the Status line is
        # printed so SKILL.md Step 2's fail-closed rule sees a Failure verdict, and
        # the non-zero exit keeps the merge out of any `&&`-chained pipeline.
        print(f"### Status: Failure — {', '.join(failing)}")
        return 1
    return _print_merged(args, reports)


def _print_merged(args, reports: list, **lane_fields) -> int:
    merged = merge_findings((args.extra_findings or []) + reports)
    any_source_issues = any(report_status(text) == "issues" for _, text in reports)
    print(render_merged_report(merged, args.doc_paths, any_source_issues, **lane_fields))
    return 0


def _merge_with_lane_log(args, reports: list, failing: list, missing: list, deps: CliDeps) -> int:
    given = {key for key, _ in reports} | set(failing)
    states = review_log.round_states(review_log.read_events(args.lane_log), args.round)
    unmerged = [key for key, event in states.items()
                if event["state"] == "judged" and key not in given]
    if unmerged:
        for key in unmerged:
            print(f"merge-reports: lane {key} judged in round {args.round} "
                  "but its report is not given", file=sys.stderr)
        return 2
    judged = review_log.record_merge(args.lane_log, args.round, [key for key, _ in reports],
                                     [(key, key in missing) for key in failing], time.time())
    reports = [(key, text) for key, text in reports if key in judged]
    roster = role_orders.role_order(cfg_resolve(args.cwd, deps.env_fn(), migrate=False), "review")
    outcome = review_log.review_outcome(review_log.read_events(args.lane_log), args.round, roster)
    if outcome.none_judged:
        print("### Status: Failure — not reviewed: " + ", ".join(
            f"{key} ({reason})" for key, reason, _by, rnd in outcome.others if rnd == args.round))
        return 1
    return _print_merged(args, reports, judged_line=review_log.judged_line(outcome),
                         partial=outcome.partial)


def _checked_target(path: str) -> tuple[str, dict]:
    """The text and parsed document of a render-toml target ("" and {} when it is missing).

    A broken or non-UTF-8 file is a ConfigError (exit 2), raised before any write (C1-16)."""
    if not os.path.exists(path):
        return "", {}
    raw = cfg_read_bytes(path)
    doc = cfg_parse_toml_bytes(raw, path)
    return raw.decode("utf-8"), doc


def _render_toml_refusal(out: str, doc: dict, replace: bool) -> str | None:
    """The refusal for a render-toml write that needs --replace (C1-17, C1-18): an existing [lanes]
    table, or an old roster beside the target that would migrate into it. The check runs before the
    migration, so a refusal writes nothing at all."""
    if replace:
        return None
    if "lanes" in doc:
        return (f"render-toml: refusing to replace the [lanes] table in {out} (nothing written); "
                "pass --replace only after the user approved replacing it")
    # Only a config.toml has a sibling old roster that migrates into it (IN-06).
    legacy = config_migrate.pending(out) if os.path.basename(out) == "config.toml" else None
    if legacy is not None:
        return (f"render-toml: refusing to replace the old roster {legacy} that migrates into "
                f"{out} (nothing written); pass --replace only after the user approved "
                "replacing it")
    return None


def _effort_write_problems(config: dict, env: dict, catalog_path: str | None,
                           runtimes_path: str | None) -> list[str]:
    """36 D-05 / SPEC R4: refuse unlisted or unpassable efforts, not unknown support."""
    lanes = config.get("lanes")
    if not isinstance(lanes, list):
        return []
    return lane_effort.write_problems(
        lanes, cache_read_json(catalog_path or cache_catalog_path(env)),
        cache_read_json(runtimes_path or cache_runtimes_path(env)))


def _cmd_render_toml(args: argparse.Namespace, deps: CliDeps) -> int:
    env = deps.env_fn()
    if args.keep_backup:
        env = {**env, config_migrate.KEEP_BACKUP_ENV: "1"}
    with open(args.json_config, encoding="utf-8") as f:
        config = json.load(f)
    for path in (args.catalog_path, args.runtimes_json):
        if path and cache_read_json(path) is None:
            print(f"render-toml: cannot read {path}", file=sys.stderr)
            return 2
    problems = (_effort_write_problems(config, env, args.catalog_path, args.runtimes_json)
                if isinstance(config, dict) else [])
    for problem in problems:
        print(f"render-toml: {problem}", file=sys.stderr)
    if problems:
        return 1
    if not args.out:
        return _render_and_publish(args, config, env)
    # The read-modify-publish holds the folder lock confirm-skill-role takes for [skills.roles].
    with cfg_folder_lock(args.out):
        return _render_and_publish(args, config, env)


def _render_and_publish(args: argparse.Namespace, config, env: dict) -> int:
    existing, doc = _checked_target(args.out) if args.out else ("", {})
    if args.out:
        refusal = _render_toml_refusal(args.out, doc, args.replace)
        if refusal is not None:
            print(refusal, file=sys.stderr)
            return 1
        if os.path.basename(args.out) == "config.toml":
            cfg_migrate_target(args.out, env)
            existing, _ = _checked_target(args.out)  # the migration may have written config.toml
    try:
        rendered = cfg_render_lanes(config, existing)
    except ConfigError:
        raise
    except ValueError as exc:
        message = str(exc)
        print(message if message.startswith("render-toml") else f"render-toml: {message}",
              file=sys.stderr)
        return 1
    if args.out:
        toml_splice.publish(args.out, rendered)
    print(rendered)
    return 0

def _display_spec(entry: dict) -> RunnerSpec:
    # No config here: the entry's own tiers, else the default policy's first tier.
    timeout = resolve_timeout_tiers(entry, DEFAULT_POLICY)[0]
    # A resolve-reviewers row carries `extra`; a raw config entry keeps its knobs top-level.
    extra = entry["extra"] if "extra" in entry else to_resolved(entry).extra
    return review_spec(entry["runtime"], entry.get("model", ""), extra, timeout)


def _preview_notes(entry: dict) -> list[str]:
    if not entry.get("runtime"):
        command = entry.get("command")
        if entry.get("effort") is None or (isinstance(command, str) and "{effort}" in command):
            return []
        return [lane_effort.NO_RUNTIME_IGNORED]
    notes = []
    advice = advice_line(entry["runtime"])
    if advice is not None:
        notes.append(f"advice for {entry['runtime']}: {advice}")
    return notes


def _display_argv(entry: dict, prompt: str, which_fn) -> list[str]:
    """The argv a review would run: the runner's for a table runtime (the prompt goes on
    stdin, never into argv), the custom argv otherwise."""
    if entry.get("runtime"):
        spec = _display_spec(entry)
        node = which_fn("node") or "node"
        return build_runner_argv(spec, resolve_cross_ai_template_path() or "<runner>", node)
    resolved = to_resolved(entry)
    return render_reviewer_command(resolved, prompt)


def _cmd_render_command(args: argparse.Namespace, deps: CliDeps) -> int:
    with open(args.reviewers_json, encoding="utf-8") as f:
        reviewers = json.load(f)
    with open(args.prompt_file, encoding="utf-8") as f:
        prompt = f.read()
    try:
        # argv display: a JSON array, never a shell string, and never the prompt for a runtime
        print(json.dumps(_display_argv(reviewers[args.index], prompt, deps.which_fn)))
        for note in _preview_notes(reviewers[args.index]):
            print(f"render-command: {note}", file=sys.stderr)
    except ValueError as exc:
        # Deliberately no "### Status:" substring — same fail-closed
        # convention as merge-reports: review-spec/SKILL.md's existing
        # "No Status line -> Surface failure" rule catches this
        # without any new special-casing at the dispatch step.
        print(f"render-command: {exc}", file=sys.stderr)
        return 1
    return 0

def _cmd_resolve_timeout_tiers(args: argparse.Namespace, deps: CliDeps) -> int:
    with open(args.reviewers_json, encoding="utf-8") as f:
        reviewers = json.load(f)
    r = reviewers[args.index]
    config = cfg_resolve(args.cwd, dict(os.environ))
    tiers = resolve_timeout_tiers(r, config.get("policy", {}))
    print(",".join(str(t) for t in tiers))
    return 0

def _trust_local_argv_lines(lanes: dict, env: dict) -> list[dict]:
    """One {key, argv} (or {key, error}) per project lane with a command, rendered as
    dispatch would see it once trusted: merged with the user layer per `strategy`, same
    to_resolved split, so every value the file substitutes is visible and only the prompt
    stays symbolic (A-CR-01)."""
    local_keys = {r.get("key") for r in cfg_lanes_view(lanes)["reviewers"]}
    lines = []
    # the parsed project lanes, not cfg_resolve: --show must render a file that is not trusted yet
    for r in cfg_combine(lanes, env)["reviewers"]:
        if not (r.get("runtime") or r.get("command")) or r.get("key") not in local_keys:
            continue
        try:
            argv = _display_argv(r, "<prompt>", shutil.which)
        except ValueError as exc:
            lines.append({"key": r["key"], "error": str(exc)})
            continue
        lines.append({"key": r["key"], "argv": argv})
    return lines

def _cmd_trust_local(args: argparse.Namespace, deps: CliDeps) -> int:
    local_path = cfg_local_path(args.cwd)
    real = os.path.realpath(local_path)
    env = dict(os.environ)
    store = cfg_trust_store_dir(env)
    if args.revoke:  # works after the file was deleted or moved (A-IN-07)
        # Before any migration (C2-3): an old roster's own record goes too, so the next read
        # migrates it untrusted instead of carrying the revoked consent into config-trust/.
        n = trust.revoke_trust(store, real) + config_migrate.revoke_legacy_trust(local_path, store)
        print(f"revoked {n} trust record(s) for {real}")
        return 0
    # The CR-01 guard runs inside the migration, only when an old roster is pending (WR-101):
    # a linked config.toml with nothing to migrate is read, never written, so it can be trusted.
    cfg_migrate_project(args.cwd, env)
    if not os.path.exists(local_path):
        print(f"no project-local config at {local_path}", file=sys.stderr)
        return 1
    raw = cfg_read_bytes(local_path)
    lanes = cfg_lanes_table(cfg_parse_toml_bytes(raw, local_path), local_path)
    if not lanes:
        print(f"no [lanes] table in {local_path}", file=sys.stderr)
        return 1
    canonical = cfg_project_trust_bytes(lanes, env)
    for line in _trust_local_argv_lines(lanes, env):
        if args.show and "argv" in line:
            line.update(trusted=canonical is None or trust.is_trusted(store, real, canonical),
                        path=real)
        print(json.dumps(line))
    if args.show:
        return 0
    # Trust is recorded for the bytes already read and shown above: no second read (WR-03).
    if canonical is None:
        print(f"nothing to trust: {real} has no command-bearing lane entries")
        return 0
    trust.record_trust(store, real, canonical)
    print(f"trusted {real} sha256={trust.content_sha256(canonical)}")
    return 0

def _cmd_infer_vendor(args: argparse.Namespace, deps: CliDeps) -> int:
    vendor = infer_vendor_from_model(args.model)
    # A short alias carries no vendor prefix; on the claude runtime it names an Anthropic model.
    if (vendor is None and runtime_id(args.runtime) == "claude"
            and args.model in CLAUDE_MODEL_ALIASES):
        vendor = "anthropic"
    print(json.dumps({"vendor": vendor}))
    return 0

def _cmd_build_command(args: argparse.Namespace, deps: CliDeps) -> int:
    removed = removed_runtime_message(args.runtime)
    if removed is not None:
        print(f"build-command: {removed}", file=sys.stderr)
        return 1
    rid = runtime_id(args.runtime)
    row = RUNTIMES.get(rid)
    if row is not None:
        spec = spec_with_effort(rid, "{model}",
                                "exec" if args.role == "execute" else "review", 600, {
            "effort": args.effort, "service_tier": args.service_tier,
            "cursor_mode": args.mode if rid == "cursor" else None,
        })
        argv = build_runner_argv(spec, "<runner>", "node")
        print(json.dumps({"kind": "runner", "argv": argv}))
        print(f"build-command: a config.toml lane stores runtime and model for {rid}; "
              f"the runner builds this argv at dispatch", file=sys.stderr)
        return 0
    print(f"build-command: {rid} is not in the runtime table; register it as a custom entry with a "
          f"hand-written command", file=sys.stderr)
    return 1

def _with_fast(base: str, fast: str) -> str:
    # The runner has no fast setting; this is cursor's own bracket key.
    # The runner composes effort and context.
    if base.endswith("]") and "[" in base:
        return f"{base[:-1]},fast={fast}]"
    return f"{base}[fast={fast}]"


def _cmd_build_model_id(args: argparse.Namespace, deps: CliDeps) -> int:
    rid = runtime_id(args.runtime)
    base = args.base_model
    if args.fast is not None:
        if rid == "cursor":
            base = _with_fast(base, args.fast)
        else:
            print("build-model-id: --fast applies to cursor only; ignored", file=sys.stderr)
    lines = print_argv_lines(RunnerSpec(rid, base, "review", 30, effort=args.effort,
                                        context=args.context))
    if lines is None:
        print("build-model-id: the runner preview did not run "
              "(node or the runner template is missing)", file=sys.stderr)
        return 1
    for line in lines:
        if line.startswith("cross-ai: setting "):
            print(f"build-model-id: {line}", file=sys.stderr)
    model = preview_model_id(lines)
    if model is None:
        print("build-model-id: the runner printed no model-id line", file=sys.stderr)
        return 1
    print(model)
    return 0

def _cmd_group_models(args: argparse.Namespace, deps: CliDeps) -> int:
    snapshot = cache_read_json(args.runtimes_json) or {}
    clis = normalize_runtime_keys(snapshot.get("clis"))
    models = clis.get(runtime_id(args.runtime), {}).get("models", [])
    print(json.dumps(group_models_by_family(models)))
    return 0

def _cmd_check_code_index_alternative(args: argparse.Namespace, deps: CliDeps) -> int:
    snapshot = cache_read_json(args.runtimes_json) or {}
    snapshot = {**snapshot, "clis": normalize_runtime_keys(snapshot.get("clis"))}
    alternative = find_code_index_alternative(runtime_id(args.runtime), args.model, snapshot)
    print(json.dumps({"alternative_cli": alternative}))
    return 0

def _cmd_dispatch_execute(args: argparse.Namespace, deps: CliDeps) -> int:
    # 37 R9: a recorded runner fact that says no exec formula fails before the prompt
    # is read or any dispatch function is called.
    rid = runtime_id(args.runtime)
    rejection = execute_cli_error(rid, runner_facts.stored_fact(dict(os.environ)))
    if rejection:
        print(f"ai-kit-spec: {rejection}", file=sys.stderr)
        return 2
    if args.prompt_file == "-":
        prompt = sys.stdin.read()
    else:
        with open(args.prompt_file, encoding="utf-8") as f:
            prompt = f.read()
    format_block = None
    if args.format_block_file:
        with open(args.format_block_file, encoding="utf-8") as f:
            format_block = f.read()
    if args.tool_availability_json is not None:
        print("ai-kit-spec: --tool-availability-json is ignored: the capability block resolves "
              "tools on the lane's own PATH", file=sys.stderr)
    if args.files is None:
        print("ai-kit-spec: no capability block built: no --files given "
              "(pass --files to get the lane's capability block)", file=sys.stderr)
    candidate = {"runtime": rid, "model": args.model, "effort": args.effort,
                 "service_tier": args.service_tier}
    try:
        result = deps.dispatch_execute_fn(
            ExecuteDispatchSpec(
                candidate,
                prompt,
                args.target_dir,
                args.timeout,
                format_block=format_block,
                tool_availability={},
                agents_tooling_path=args.agents_tooling_path,
                code_index_registered=args.code_index_registered,
                files=None if args.files is None else tuple(args.files),
            )
        )
    except LaneRefused as exc:
        print(json.dumps(exc.record, sort_keys=True), file=sys.stderr)
        return prompt_guard.REFUSED_EXIT
    except ValueError as exc:
        print(f"dispatch-execute: {exc}", file=sys.stderr)
        return 1
    if args.stdout_only:
        sys.stdout.write(result["stdout"])
        # Propagate the dispatched CLI's own real returncode (not a collapsed 0/1) -- GSD's
        # own cross_ai_delegation step only ever checks nonzero-vs-zero, but the real code is
        # more diagnosable than a flattened one when things go wrong. A timeout kill can leave
        # returncode negative (signal) or None depending on the platform; 1 covers both, since
        # any nonzero reads as failure either way.
        return result["returncode"] if result["returncode"] is not None else 1
    print(json.dumps(result))
    return 0

def _record_dispatch(args, key: str, state: str, reason: str | None = None) -> None:
    """A failed dispatch records its reason; a successful one (`chosen`) supersedes an earlier
    failed attempt of the same round."""
    if args.lane_log is not None:
        review_log.append_event(args.lane_log,
                                review_log.lane_event(args.round, key, state, time.time(), reason))


def _read_dispatch_inputs(args: argparse.Namespace, reviewers: list) -> tuple | None:
    try:
        if args.prompt_file == "-":
            prompt = sys.stdin.read()
        else:
            with open(args.prompt_file, encoding="utf-8") as f:
                prompt = f.read()
        timeout_tiers = [int(t) for t in args.timeout_tiers.split(",") if t.strip()]
    except (OSError, ValueError) as exc:
        _record_dispatch(args, reviewers[args.index].get("key", ""), "failed", "configuration")
        print(f"dispatch-reviewer: {exc}", file=sys.stderr)
        return None
    return prompt, timeout_tiers


def _reviewer_round_start(args: argparse.Namespace, reviewers: list, deps: CliDeps) -> tuple | None:
    """The review lane's transport round: the record --transport-record names, or
    transport.json beside --lane-log. None when neither path applies, the row routes native or
    names no runtime -- no record is read, written or locked."""
    record = args.transport_record or (
        os.path.join(os.path.dirname(os.path.abspath(args.lane_log)), "transport.json")
        if args.lane_log else None)
    if record is None:
        return None
    row = reviewers[args.index]
    if not row.get("runtime") or row_is_native(row):
        return None
    entry = {**(row.get("extra") or {}), "key": row.get("key", ""),
             "runtime": row.get("runtime"), "model": row.get("model", "")}
    request = lane_transport.lane_request("review", args.index, entry, deps.env_fn(),
                                          deps.which_fn)
    # a spec-review lane's record lives beside a lane log that spec review's own cleanup
    # removes, so a pane is never offered unless --transport-record names the record
    if args.transport_record is None:
        request = request._replace(interactive=False)
    start = lane_transport.RoundStart(record, request, os.getpid())
    choice = lane_transport.try_begin_round(start)
    return None if choice is None else (start, choice)


def _reviewer_seams(args: argparse.Namespace, deps: CliDeps, round_start):
    """The reviewer's seams; an explicit pane record runs the tiers through the reused pane."""
    tiers_fn = deps.runner_tiers_fn
    if round_start is not None and args.transport_record is not None \
            and round_start[1].transport == "pane":
        tiers_fn = lane_transport.pane_runner(
            round_start[0], args.cwd or os.getcwd(), "review", deps.runner_tiers_fn)
    return ReviewerSeams(runner_tiers_fn=tiers_fn, custom_fn=deps.custom_fn,
                         compose_seams=capability_block.DEFAULT_SEAMS)


def _cmd_dispatch_reviewer(args: argparse.Namespace, deps: CliDeps) -> int:
    with open(args.reviewers_json, encoding="utf-8") as f:
        reviewers = json.load(f)
    if not -len(reviewers) <= args.index < len(reviewers):
        print(f"dispatch-reviewer: no reviewer at index {args.index} "
              f"({len(reviewers)} entries)", file=sys.stderr)
        return 1
    if args.lane_log is not None and (args.round is None or args.round < 1):
        print("dispatch-reviewer: --lane-log needs --round <N >= 1>", file=sys.stderr)
        return 2
    inputs = _read_dispatch_inputs(args, reviewers)
    if inputs is None:
        return 1
    prompt, timeout_tiers = inputs
    round_start = _reviewer_round_start(args, reviewers, deps)
    session_id = (round_start[1].session_id
                  if round_start is not None and round_start[1].transport == "resume"
                  else None)
    if args.tool_availability_json is not None:
        print("ai-kit-spec: --tool-availability-json is ignored: the capability block resolves "
              "tools on the lane's own PATH", file=sys.stderr)
    if args.files is None:
        print("ai-kit-spec: no capability block built: no --files given "
              "(pass --files to get the lane's capability block)", file=sys.stderr)
    try:
        result = deps.dispatch_reviewer_fn(
            ReviewerDispatchSpec(
                reviewers[args.index],
                prompt,
                timeout_tiers,
                {},
                args.agents_tooling_path,
                cwd=args.cwd,
                files=None if args.files is None else tuple(args.files),
                session_id=session_id,
            ),
            seams=_reviewer_seams(args, deps, round_start),
        )
    except LaneRefused as exc:
        _record_dispatch(args, reviewers[args.index].get("key", ""), "failed", "configuration")
        print(json.dumps(exc.record, sort_keys=True), file=sys.stderr)
        return prompt_guard.REFUSED_EXIT
    except ValueError as exc:
        _record_dispatch(args, reviewers[args.index].get("key", ""), "failed", "configuration")
        # Deliberately no "### Status:" substring -- same fail-closed convention
        # render-command uses: a malformed reviewer entry (bad/missing command template,
        # empty timeout tiers) leaves this reviewer's report file absent/statusless, which
        # ai-kit-spec-review/SKILL.md's existing "No Status line -> Surface failure" rule
        # already handles with no new special-casing.
        print(f"dispatch-reviewer: {exc}", file=sys.stderr)
        return 1
    if round_start is not None:
        lane_transport.try_end_round(round_start[0], round_start[1], result.get("status"))
    return _finish_dispatch(args, reviewers[args.index].get("key", ""), result)


def _finish_dispatch(args: argparse.Namespace, key: str, result: dict) -> int:
    if result.get("reason") is not None:
        _record_dispatch(args, key, "failed", result["reason"])
    else:
        _record_dispatch(args, key, "chosen")
    if args.stdout_only:
        sys.stdout.write(result["stdout"])
        return result["returncode"] if result["returncode"] is not None else 1
    print(json.dumps(result))
    return 0

def _capability_key(args, rid, extra, deps) -> str:
    knobs = {**(extra if isinstance(extra, dict) else {}),
             **({"effort": args.effort} if args.effort is not None else {})}
    entry = {"model": args.model, "command": args.reviewer_command, "key": args.key,
             "extra": knobs}
    if rid is not None:
        entry["runtime"] = rid
    rt, model, text = capability_block.lane_summary(
        entry, "review", os.getcwd(), deps.env_fn(), capability_block.DEFAULT_SEAMS)
    return f"capability {rt}/{model} review: {text}"


def _cmd_check_reviewer(args: argparse.Namespace, deps: CliDeps) -> int:
    extra = json.loads(args.extra_json) if args.extra_json else {}
    if args.catalog_path and (args.effort is not None or
                              (isinstance(extra, dict) and "effort" in extra)):
        print("check-reviewer: an effort probe cannot be combined with --catalog-path",
              file=sys.stderr)
        return 2
    rid = None if args.runtime is None else runtime_id(args.runtime)
    resolved = ResolvedReviewer(key=args.key, model=args.model, vendor=args.vendor,
                                 runtime=rid, command=args.reviewer_command, extra=extra)
    if args.effort is not None:
        outcome = effort_probe.probe_effort(
            resolved, args.effort, now_iso()[:10], deps.probe_seams())
        result = dict(outcome.pop("probe") or {})
        result["effort_probe"] = outcome
    else:
        result = probe_reviewer_quota(resolved, seams=deps.probe_seams())
    if args.catalog_path and rid:
        record = usability.record_for(result, rid, now_iso())
        if record is not None:
            key, problem = usability.record_usability(args.catalog_path, rid, args.model, record)
            result["usability"] = {"recorded": key is not None, "key": key,
                                   "problem": problem, "state": record["state"]}
    result["capability"] = _capability_key(args, rid, extra, deps)
    for field in ("detail", "reason"):
        value = result.get(field)
        if isinstance(value, str):
            result[field] = secret_shapes.redact(value, "[redacted]")
    print(json.dumps(result))
    return 0
_COMMANDS = {
    "cache-path": _cmd_cache_path,
    "detect-tools": _cmd_detect_tools,
    "detect-current-runtime": _cmd_detect_current_runtime,
    "detect-runtimes": _cmd_detect_runtimes,
    "check-providers": _cmd_check_providers,
    "fetch-model-catalog": _cmd_fetch_model_catalog,
    "confirm-catalog-entry": _cmd_confirm_catalog_entry,
    "apply-heuristic-correction": _cmd_apply_heuristic_correction,
    "probe-quota": _cmd_probe_quota,
    "resolve-reviewers": _cmd_resolve_reviewers,
    "merge-reports": _cmd_merge_reports,
    "render-toml": _cmd_render_toml,
    "render-command": _cmd_render_command,
    "resolve-timeout-tiers": _cmd_resolve_timeout_tiers,
    "trust-local": _cmd_trust_local,
    "infer-vendor": _cmd_infer_vendor,
    "build-command": _cmd_build_command,
    "build-model-id": _cmd_build_model_id,
    "group-models": _cmd_group_models,
    "check-code-index-alternative": _cmd_check_code_index_alternative,
    "dispatch-execute": _cmd_dispatch_execute,
    "dispatch-reviewer": _cmd_dispatch_reviewer,
    "check-reviewer": _cmd_check_reviewer,
    **catalog_cmds.COMMANDS,
    **propose_cmds.COMMANDS,
    **config_status.COMMANDS,
    **capability_block.COMMANDS,
    **edit_pass.COMMANDS,
    **skill_table.COMMANDS,
    **skill_classify.COMMANDS,
    **lane_ping.COMMANDS,
    **lane_switch.COMMANDS,
    **jev_review.COMMANDS,
    **fold_check.COMMANDS,
    **code_review.COMMANDS,
}

def _dispatch(argv: list, deps: CliDeps) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    handler = _COMMANDS.get(args.command)
    if handler is None:
        return 1
    return handler(args, deps)


def main(argv: list, deps: CliDeps | None = None, **overrides) -> int:
    """Wrapper around dispatch that turns ConfigError (D-11/R13) into exit 2."""
    merged = (deps or CliDeps())._replace(**overrides)
    try:
        return _dispatch(argv, merged)
    except ConfigError as exc:
        print(f"ai-kit-spec: config error: {exc}", file=sys.stderr)
        return 2
