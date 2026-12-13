# Phase 52: Tracked script inventory

Snapshot: `gsd/v2-integrated`, index at `d7337d5` before these documentation edits.
This is a path-set inventory, not a proof that every path is reachable or useful.
Owner means the maintaining skill or tool workflow, not an identified person.

Selection is every tracked path under `tools/` or `skills/` ending in `.py`,
`.sh`, `.mjs`, `.js`, `.cjs` or `.ts`, plus tracked extensionless files with
a shebang. This includes non-executable modules, `__init__.py`, symlinks,
source assets and script-shaped fixtures; `.py.txt` templates are discussed
below, not counted as `.py` files. Entries are sorted by path within owner
group. The six legacy symlinks are counted as paths, not separate code.
Each `- ` line in the inventory sections is one exact tracked path.

## _shared (2 paths)

Shared primitives: `tools/dist_manifest.json` vendors `atomic_json.py` and `jsonc_scan.py`; setup/config-doctor and spec-review use these shared implementations. The manifest names each generated destination.

- `skills/_shared/atomic_json.py`
- `skills/_shared/jsonc_scan.py`

## ai-kit-gsd-curated-config (34 paths)

Curated-config: `SKILL.md` and its CLI shim drive the package. `gsd_catalog.load_ai_kit_spec_module` dynamically loads spec-review modules; `catalog_adapter.py` loads `model_ranker`.

- `skills/ai-kit-gsd-curated-config/ai-kit-gsd-curated-config.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/__init__.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/apply.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cascade.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/catalog_adapter.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/changelog.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/claude_md_detect.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cli.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/config_backup.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/critical_agents.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cross_ai.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cross_ai_build.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/cross_ai_script.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/effort_jev.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/followups.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/frontend_detect.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/gsd_catalog.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/gsd_docs.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/host.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/inventory.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/model_detect.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_edit.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_header.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_io.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/plan_schema.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/preference_match.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/presets.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/project_facts.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/recommend.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/roles.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skill_scan.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skill_wiring.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/skills.py`
- `skills/ai-kit-gsd-curated-config/ai_kit_gsd_curated_config/workflow_defaults.py`

## ai-kit-gsd-spec-discuss (4 paths)

Spec/discuss workflow: `SKILL.md` names `phase_range.py`, `branch_preflight.py` and `edge_floor.py`; `secret_shapes.py` supports the workflow.

- `skills/ai-kit-gsd-spec-discuss/scripts/branch_preflight.py`
- `skills/ai-kit-gsd-spec-discuss/scripts/edge_floor.py`
- `skills/ai-kit-gsd-spec-discuss/scripts/phase_range.py`
- `skills/ai-kit-gsd-spec-discuss/scripts/secret_shapes.py`

## ai-kit-project-rules (109 paths)

Project-rules skill: `SKILL.md` names `ai-kit-project-rules.py`, `scripts/bootstrap.py` and `scripts/fold.py`; wrappers and packages implement domain checks. `references/area-workflow.md` names playbook drivers; `scripts/playbooks.py` loads `assets/playbooks/post-checkout`; `gsd/ai-kit-commit-fold/capability.json` declares the CJS integration. `assets/area-*` are deployed templates and `fold-evals/` is an evaluation fixture, not production entry points.

- `skills/ai-kit-project-rules/ai-kit-project-rules-agents.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules-all.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules-arch.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules-cicd.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules-docker.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules-makefile.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules-precommit.py`
- `skills/ai-kit-project-rules/ai-kit-project-rules.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_agents/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_agents/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_agents/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_agents/rule_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_agents/rules.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_agents/tool_presence.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_all/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_all/aggregate.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_all/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_all/dispatch.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_arch/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_arch/arch_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_arch/ast_only.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_arch/canonical_tools.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_arch/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_arch/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/ci_parse.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/cicd_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/gradle_tasks.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/package_scripts.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_cicd/reuse_sources.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/compose_parse.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/depends_on.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/docker_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/healthcheck.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/hot_reload.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_docker/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_makefile/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_makefile/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_makefile/makefile_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_makefile/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_makefile/stack_cache.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_makefile/tooling_payload.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/cli.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/config_read.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/enable_everything.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/pair_checks.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/parity_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/precommit_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/ruff_checks.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/stack_cache.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/taxonomy_checker.py`
- `skills/ai-kit-project-rules/ai_kit_project_rules_precommit/tooling_payload.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/__init__.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/classification.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/code_exploration.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/command_text.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/criticality.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/gsd_identity.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/makefile_parse.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/precommit_parse.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/remediation.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/stack_cache.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/stack_detect.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/tool_catalog.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/tool_presence.py`
- `skills/ai-kit-project-rules/ai_kit_rules_common/yaml_text.py`
- `skills/ai-kit-project-rules/assets/area-ci/check-arch.py`
- `skills/ai-kit-project-rules/assets/area-ci/check-ci.py`
- `skills/ai-kit-project-rules/assets/area-container/check-container.py`
- `skills/ai-kit-project-rules/assets/area-testing/selector.py`
- `skills/ai-kit-project-rules/assets/playbooks/post-checkout`
- `skills/ai-kit-project-rules/fold-evals/files/make-fold-repo.sh`
- `skills/ai-kit-project-rules/gsd/ai-kit-commit-fold/ai-kit-fold.cjs`
- `skills/ai-kit-project-rules/scripts/area_ci.py`
- `skills/ai-kit-project-rules/scripts/area_container.py`
- `skills/ai-kit-project-rules/scripts/area_setup.py`
- `skills/ai-kit-project-rules/scripts/area_testing.py`
- `skills/ai-kit-project-rules/scripts/areas.py`
- `skills/ai-kit-project-rules/scripts/bootstrap.py`
- `skills/ai-kit-project-rules/scripts/bootstrap_jsonc.py`
- `skills/ai-kit-project-rules/scripts/flow_boundary.py`
- `skills/ai-kit-project-rules/scripts/flow_brief.py`
- `skills/ai-kit-project-rules/scripts/flow_git.py`
- `skills/ai-kit-project-rules/scripts/flow_index.py`
- `skills/ai-kit-project-rules/scripts/flow_merge.py`
- `skills/ai-kit-project-rules/scripts/flow_mvp.py`
- `skills/ai-kit-project-rules/scripts/flow_pr.py`
- `skills/ai-kit-project-rules/scripts/flow_record.py`
- `skills/ai-kit-project-rules/scripts/flow_stack.py`
- `skills/ai-kit-project-rules/scripts/flow_unit.py`
- `skills/ai-kit-project-rules/scripts/fold.py`
- `skills/ai-kit-project-rules/scripts/fold_adapters.py`
- `skills/ai-kit-project-rules/scripts/fold_engine.py`
- `skills/ai-kit-project-rules/scripts/fold_group.py`
- `skills/ai-kit-project-rules/scripts/generate_cmd.py`
- `skills/ai-kit-project-rules/scripts/generated_rules.py`
- `skills/ai-kit-project-rules/scripts/playbooks.py`
- `skills/ai-kit-project-rules/scripts/playbooks_close.py`
- `skills/ai-kit-project-rules/scripts/playbooks_evidence.py`
- `skills/ai-kit-project-rules/scripts/playbooks_lifecycle.py`
- `skills/ai-kit-project-rules/scripts/rules_audit.py`
- `skills/ai-kit-project-rules/scripts/rules_policy.py`
- `skills/ai-kit-project-rules/scripts/secret_shapes.py`

## ai-kit-session-wake (17 paths)

Session-wake: `SKILL.md` names `ai-kit-session-wake.py`; its CLI drives `ai_kit_session_wake` modules. The distribution manifest supplies `tools/hooks/wake_shared.py` as a vendor.

- `skills/ai-kit-session-wake/ai-kit-session-wake.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/__init__.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/arm.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/cli.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/fire.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/grid.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/hosts.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/liveness.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/matrix.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/network_recovery.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/platform_notice.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/quota_policy.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/quota_schedule.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/reset_parse.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/secret_shapes.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/state.py`
- `skills/ai-kit-session-wake/ai_kit_session_wake/units.py`

## ai-kit-spec-execute (1 paths)

Execution router: `SKILL.md` resolves and invokes `detect_framework.py`.

- `skills/ai-kit-spec-execute/detect_framework.py`

## ai-kit-spec-execute-superpowers (5 paths)

Superpowers executor: `SKILL.md` resolves `ai-kit-spec-superpowers.py`; the shim imports the package CLI and its task and dispatch helpers.

- `skills/ai-kit-spec-execute-superpowers/ai-kit-spec-superpowers.py`
- `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/__init__.py`
- `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/cli.py`
- `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/dispatch_injection.py`
- `skills/ai-kit-spec-execute-superpowers/ai_kit_spec_superpowers/task_classification.py`

## ai-kit-spec-goal-prompt (12 paths)

Goal prompt: `SKILL.md` runs `scripts/goal_prompt.py`; it imports `gp_*` helpers. The two shell paths under `evals/files/` are synthetic project fixtures, not live repository entry points.

- `skills/ai-kit-spec-goal-prompt/evals/files/unrecognized-e2e/project/scripts/smoke.sh`
- `skills/ai-kit-spec-goal-prompt/evals/files/unrecognized-e2e/project/tally.sh`
- `skills/ai-kit-spec-goal-prompt/scripts/goal_prompt.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_common.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_e2e.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_host.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_learned.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_matrix.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_render.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_scope.py`
- `skills/ai-kit-spec-goal-prompt/scripts/gp_sections.py`
- `skills/ai-kit-spec-goal-prompt/scripts/secret_shapes.py`

## ai-kit-spec-review (79 paths)

Spec review and shared runner: `SKILL.md` and `references/cross-ai-dispatch.md` name `ai-kit-spec.py`; its CLI owns `ai_kit_spec`. `references/cross-ai.mjs` is the runner template and `cross-ai-selftest.mjs` its self-test. `cross_ai_catalog.py` is a maintainer-operated compiler, with workflow in the companion audit; test coverage alone is not an owner.

- `skills/ai-kit-spec-review/ai-kit-spec.py`
- `skills/ai-kit-spec-review/ai_kit_spec/__init__.py`
- `skills/ai-kit-spec-review/ai_kit_spec/arena_source.py`
- `skills/ai-kit-spec-review/ai_kit_spec/cache.py`
- `skills/ai-kit-spec-review/ai_kit_spec/capability_block.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_attribution.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_bands.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_build.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_cmds.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_context.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_facts.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_fetch.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_labels.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_report.py`
- `skills/ai-kit-spec-review/ai_kit_spec/catalog_tiers.py`
- `skills/ai-kit-spec-review/ai_kit_spec/cli.py`
- `skills/ai-kit-spec-review/ai_kit_spec/code_review.py`
- `skills/ai-kit-spec-review/ai_kit_spec/commands.py`
- `skills/ai-kit-spec-review/ai_kit_spec/config_io.py`
- `skills/ai-kit-spec-review/ai_kit_spec/config_migrate.py`
- `skills/ai-kit-spec-review/ai_kit_spec/config_status.py`
- `skills/ai-kit-spec-review/ai_kit_spec/cross_ai_catalog.py`
- `skills/ai-kit-spec-review/ai_kit_spec/detection.py`
- `skills/ai-kit-spec-review/ai_kit_spec/dispatch_guidance.py`
- `skills/ai-kit-spec-review/ai_kit_spec/edit_pass.py`
- `skills/ai-kit-spec-review/ai_kit_spec/effort_probe.py`
- `skills/ai-kit-spec-review/ai_kit_spec/error_classifier.py`
- `skills/ai-kit-spec-review/ai_kit_spec/execute_dispatch.py`
- `skills/ai-kit-spec-review/ai_kit_spec/execute_selection.py`
- `skills/ai-kit-spec-review/ai_kit_spec/executor_pick.py`
- `skills/ai-kit-spec-review/ai_kit_spec/fold_check.py`
- `skills/ai-kit-spec-review/ai_kit_spec/gsd_tools.py`
- `skills/ai-kit-spec-review/ai_kit_spec/herdr_pane.py`
- `skills/ai-kit-spec-review/ai_kit_spec/herdr_source.py`
- `skills/ai-kit-spec-review/ai_kit_spec/host_config.py`
- `skills/ai-kit-spec-review/ai_kit_spec/jev_names.py`
- `skills/ai-kit-spec-review/ai_kit_spec/jev_review.py`
- `skills/ai-kit-spec-review/ai_kit_spec/jsonc_read.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_data_use.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_effort.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_order.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_ping.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_pool.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_price.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_settings.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_switch.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lane_transport.py`
- `skills/ai-kit-spec-review/ai_kit_spec/lens_delivery.py`
- `skills/ai-kit-spec-review/ai_kit_spec/local_secrets.py`
- `skills/ai-kit-spec-review/ai_kit_spec/model_catalog.py`
- `skills/ai-kit-spec-review/ai_kit_spec/model_heuristics.py`
- `skills/ai-kit-spec-review/ai_kit_spec/model_matcher.py`
- `skills/ai-kit-spec-review/ai_kit_spec/model_names.py`
- `skills/ai-kit-spec-review/ai_kit_spec/model_ranker.py`
- `skills/ai-kit-spec-review/ai_kit_spec/model_sources.py`
- `skills/ai-kit-spec-review/ai_kit_spec/models_config.py`
- `skills/ai-kit-spec-review/ai_kit_spec/optional_sources.py`
- `skills/ai-kit-spec-review/ai_kit_spec/prompt_guard.py`
- `skills/ai-kit-spec-review/ai_kit_spec/propose_cmds.py`
- `skills/ai-kit-spec-review/ai_kit_spec/provider_check.py`
- `skills/ai-kit-spec-review/ai_kit_spec/quota.py`
- `skills/ai-kit-spec-review/ai_kit_spec/review_log.py`
- `skills/ai-kit-spec-review/ai_kit_spec/review_reports.py`
- `skills/ai-kit-spec-review/ai_kit_spec/review_signals.py`
- `skills/ai-kit-spec-review/ai_kit_spec/reviewer_dispatch.py`
- `skills/ai-kit-spec-review/ai_kit_spec/role_orders.py`
- `skills/ai-kit-spec-review/ai_kit_spec/routing.py`
- `skills/ai-kit-spec-review/ai_kit_spec/runner_dispatch.py`
- `skills/ai-kit-spec-review/ai_kit_spec/runner_facts.py`
- `skills/ai-kit-spec-review/ai_kit_spec/secret_shapes.py`
- `skills/ai-kit-spec-review/ai_kit_spec/skill_classify.py`
- `skills/ai-kit-spec-review/ai_kit_spec/skill_table.py`
- `skills/ai-kit-spec-review/ai_kit_spec/toml_splice.py`
- `skills/ai-kit-spec-review/ai_kit_spec/tooling_guidance.py`
- `skills/ai-kit-spec-review/ai_kit_spec/trust.py`
- `skills/ai-kit-spec-review/ai_kit_spec/usability.py`
- `skills/ai-kit-spec-review/ai_kit_spec/vendor.py`
- `skills/ai-kit-spec-review/references/cross-ai-selftest.mjs`
- `skills/ai-kit-spec-review/references/cross-ai.mjs`

## ai-kit-usage-metrics (18 paths)

Usage metrics: `SKILL.md` names `ai-kit-usage-metrics.py`; the CLI imports capture, refinement and dashboard modules.

- `skills/ai-kit-usage-metrics/ai-kit-usage-metrics.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/__init__.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/capture_claude.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/capture_codex.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/capture_cursor.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/capture_opencode.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/capture_rtk.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/classify_loop.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/cli.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/cwd_state.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/dashboard.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/decomposer.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/family.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/paths.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/pricing.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/raw_store.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/refined_store.py`
- `skills/ai-kit-usage-metrics/ai_kit_usage_metrics/refiner.py`

## decisions-classifier (6 paths)

Decisions classifier: `SKILL.md` invokes `jev_review.py`; `reference.md` documents `eval_cases.py` recording and calibration. Supporting modules are owned by that workflow.

- `skills/decisions-classifier/scripts/eval_cases.py`
- `skills/decisions-classifier/scripts/jev_config.py`
- `skills/decisions-classifier/scripts/jev_ladder.py`
- `skills/decisions-classifier/scripts/jev_learn.py`
- `skills/decisions-classifier/scripts/jev_review.py`
- `skills/decisions-classifier/scripts/secret_shapes.py`

## jev-fast-decision (6 paths)

Compatibility only: all six paths are Git symlinks to their `decisions-classifier/scripts/` counterparts; there is no tracked skill marker here. They are not separate implementations.

- `skills/jev-fast-decision/scripts/eval_cases.py`
- `skills/jev-fast-decision/scripts/jev_config.py`
- `skills/jev-fast-decision/scripts/jev_ladder.py`
- `skills/jev-fast-decision/scripts/jev_learn.py`
- `skills/jev-fast-decision/scripts/jev_review.py`
- `skills/jev-fast-decision/scripts/secret_shapes.py`

## markdown-to-pdf (3 paths)

Markdown conversion: `SKILL.md` invokes `scripts/markdown_to_pdf.py`; it uses backend detection and Mermaid rendering helpers.

- `skills/markdown-to-pdf/scripts/detect_backends.py`
- `skills/markdown-to-pdf/scripts/markdown_to_pdf.py`
- `skills/markdown-to-pdf/scripts/render_mermaid.py`

## tools (61 paths)

Repository tools: `Makefile` names `install.sh`, `setup_dev.py`, `run_unittest_parallel.py`, `env_matrix.py` and `build_dist.py`; `install.sh` calls setup. `setup.py` `_sibling` dynamically loads wizard, config-doctor, `dist_skill_sync`, `cursor_agents` and shared status modules. Status entry points load `common_*` and their host modules; `tools/hooks/README.md` and `setup.py` own hooks. `advisor_core.py` and both session-start hooks dynamically import `detect`; `claude_wake_capture.py` imports `wake_shared`. `flow_live_check.py` has the Phase 29.1 UAT driver. Other development helpers require individual reachability review; listing is not proof of a caller.

- `tools/build_dist.py`
- `tools/check_dogfood.py`
- `tools/claude-status-line.py`
- `tools/claude_host.py`
- `tools/claude_payload.py`
- `tools/claude_probes.py`
- `tools/claude_segments.py`
- `tools/command_ownership.py`
- `tools/common_config.py`
- `tools/common_fmt.py`
- `tools/common_probe.py`
- `tools/common_render.py`
- `tools/common_segments.py`
- `tools/common_types.py`
- `tools/config_doctor_app.py`
- `tools/config_doctor_appliers.py`
- `tools/config_doctor_checks.py`
- `tools/config_doctor_readers.py`
- `tools/cursor-status-line.py`
- `tools/cursor_agents.py`
- `tools/cursor_host.py`
- `tools/cursor_payload.py`
- `tools/cursor_probes.py`
- `tools/cursor_quota.py`
- `tools/cursor_segments.py`
- `tools/dist_skill_sync.py`
- `tools/env_matrix.py`
- `tools/flow_live_check.py`
- `tools/gen_test_groups.py`
- `tools/global_rules.py`
- `tools/hooks/advisor_core.py`
- `tools/hooks/claude_decision_probe.py`
- `tools/hooks/claude_precompact.py`
- `tools/hooks/claude_session_start.py`
- `tools/hooks/claude_session_wake.py`
- `tools/hooks/claude_tool_advisor.py`
- `tools/hooks/claude_tool_reminder.py`
- `tools/hooks/claude_wake_capture.py`
- `tools/hooks/cursor_session_start.py`
- `tools/hooks/detect.py`
- `tools/hooks/dispatcher.py`
- `tools/hooks/guard.py`
- `tools/hooks/hook_settings.py`
- `tools/hooks/opencode/ai-kit-precompact.ts`
- `tools/hooks/pi/ai-kit-precompact.ts`
- `tools/hooks/pi/ai-kit-tool-advisor.ts`
- `tools/hooks/pi/ai-kit-tool-reminder.ts`
- `tools/hooks/precompact_core.py`
- `tools/hooks/session_advice.py`
- `tools/hooks/wake_shared.py`
- `tools/install.sh`
- `tools/judge_loop.py`
- `tools/marked_block.py`
- `tools/record_cli_help.py`
- `tools/run_unittest_parallel.py`
- `tools/setup.py`
- `tools/setup_dev.py`
- `tools/staged_mapper.py`
- `tools/statusline-doctor.py`
- `tools/time_prepush.py`
- `tools/wizard_app.py`

## Boundaries outside the path set

- `skills/cst-refactor/codemod_template.py.txt` is an authored Python template,
  copied by the `cst-refactor` skill; `evals/files/invoice_service.py.txt` is an
  evaluation fixture. Their `.txt` suffix keeps them out of the script count.
- `Makefile` is the repository entry point for setup, test and distribution
  checks; `.planning/scripts/cross-ai.mjs` is a configured live runner render
  named in `.planning/config.json` and checked by `tools/check_dogfood.py`.
  `docs/wizard-redesign/prototypes/_protodata.py` and
  `docs/wizard-redesign/prototypes/mockup-textual.py` are documented prototypes,
  not claimed production entry points. `tests/test_install.sh` is the shell test
  entry point; Makefile names the test runner and e2e tiers. Tests and their
  fixtures have test-suite ownership, not runtime ownership.
- `dist/skills/` is generated, not an independent source owner. The companion
  audit records tracked-file, manifest, hash, mode and declared-vendor comparisons;
  it does not imply public-install verification.
- No tracked GSD core or `gsd-tools.cjs` vendor was found by tracked-path
  search. Some tests reference checkout-local GSD and use synthetic or archived
  fixtures; those are test/upstream inputs, not first-party skill scripts. This
  is not a claim about ignored or externally installed GSD.
- `.planning/research/2026-11-02-next-milestone/13-orphaned-scripts.md`
  describes an older tree. Historical spikes, the old runner prototype and the
  82-file decision scratchpad are research, not runtime. Scratchpad deletion
  remains an unresolved literal DIST-05 and roadmap requirement, not waived
  by this classification. Preserve its plan and review history.

## Limit

Family-level source evidence does not establish an individual runtime caller for
every helper, computed import, external invocation, template or package marker.
See `52-OWNERSHIP.md` for uncertain ownership and verification limits.
