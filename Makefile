# ai-kit — thin wrappers over the bootstrapper, the wizard, and the test runners.
# For repo cloners; the curl|bash one-liner carries the same flags (… -s -- --doctor).

INSTALL_SH := tools/install.sh
SETUP_PY   := tools/setup.py
.DEFAULT_GOAL := help

# BEGIN GENERATED test groups
# arch: tests.test_arch tests.test_arch_hardcoded_models tests.test_arch_no_grok_runtime
# unit-uv: tests.test_cst_refactor_codemods tests.test_framework_profiles tests.test_skill_frontmatter_pyyaml
# integration: tests.test_config_doctor tests.test_config_doctor_pty tests.test_doctor_screen tests.test_wizard_app_1 tests.test_wizard_app_2 tests.test_wizard_app_3 tests.test_wizard_app_4 tests.test_wizard_hostpane tests.test_wizard_hostpane_2 tests.test_wizard_pty tests.test_wizard_pty_2
# e2e: tests.test_ai_kit_commit_fold_e2e tests.test_ai_kit_gsd_curated_config_matrix tests.test_ai_kit_gsd_curated_config_matrix_2 tests.test_ai_kit_gsd_spec_discuss_e2e tests.test_ai_kit_project_rules_all_e2e tests.test_ai_kit_spec_e2e tests.test_ai_kit_spec_goal_prompt_e2e tests.test_cross_ai_runner_e2e tests.test_cross_ai_selftest_logic_1_e2e tests.test_cross_ai_selftest_logic_2_e2e tests.test_cross_ai_selftest_logic_3_e2e tests.test_cross_ai_selftest_logic_4_e2e tests.test_cross_ai_selftest_logic_5_e2e tests.test_cross_ai_selftest_runtime_1_e2e tests.test_cross_ai_selftest_runtime_2_e2e tests.test_cross_ai_selftest_runtime_3_e2e tests.test_cross_ai_selftest_runtime_4_e2e tests.test_cross_ai_selftest_runtime_5_e2e tests.test_cross_ai_selftest_runtime_6_e2e tests.test_cross_ai_selftest_runtime_7_e2e tests.test_curated_config_apply_e2e tests.test_curated_config_e2e tests.test_flow_index_e2e tests.test_herdr_pane_sweep_e2e tests.test_hook_registry_e2e tests.test_jev_skill_install_e2e tests.test_markdown_to_pdf_e2e tests.test_precompact_shims_e2e tests.test_staged_commit_e2e tests.test_system_memory_e2e tests.test_worktree_e2e
# unit: tests.test_adapter_escalation_flags tests.test_adapter_executor_switch tests.test_adapter_session_fallback tests.test_adapter_single_definitions tests.test_agents_md_links tests.test_ai_kit_caller_text tests.test_ai_kit_commit_fold tests.test_ai_kit_commit_fold_adapters tests.test_ai_kit_gsd_curated_config tests.test_ai_kit_gsd_spec_discuss tests.test_ai_kit_project_rules_agents tests.test_ai_kit_project_rules_all tests.test_ai_kit_project_rules_arch tests.test_ai_kit_project_rules_cicd tests.test_ai_kit_project_rules_consolidation tests.test_ai_kit_project_rules_docker tests.test_ai_kit_project_rules_makefile tests.test_ai_kit_project_rules_precommit tests.test_ai_kit_rules_common tests.test_ai_kit_session_wake tests.test_ai_kit_session_wake_fire tests.test_ai_kit_session_wake_reset tests.test_ai_kit_spec tests.test_ai_kit_spec_check_providers tests.test_ai_kit_spec_env_scrub tests.test_ai_kit_spec_execute_router tests.test_ai_kit_spec_goal_prompt_cli tests.test_ai_kit_spec_goal_prompt_common tests.test_ai_kit_spec_goal_prompt_evals tests.test_ai_kit_spec_goal_prompt_golden tests.test_ai_kit_spec_goal_prompt_host tests.test_ai_kit_spec_goal_prompt_learned tests.test_ai_kit_spec_goal_prompt_matrix tests.test_ai_kit_spec_goal_prompt_objective tests.test_ai_kit_spec_goal_prompt_pointer tests.test_ai_kit_spec_goal_prompt_render tests.test_ai_kit_spec_goal_prompt_scope tests.test_ai_kit_spec_goal_prompt_signals tests.test_ai_kit_spec_goal_prompt_skilltext tests.test_ai_kit_spec_goal_prompt_strategies tests.test_ai_kit_spec_goal_prompt_variants tests.test_ai_kit_spec_gsd_tools tests.test_ai_kit_spec_jsonc_read tests.test_ai_kit_spec_legacy_config tests.test_ai_kit_spec_review_checklist tests.test_ai_kit_spec_review_fixer tests.test_ai_kit_spec_routing tests.test_ai_kit_spec_runner_dispatch tests.test_ai_kit_spec_runtimes_table tests.test_ai_kit_spec_superpowers tests.test_ai_kit_spec_trust tests.test_ai_kit_usage_metrics tests.test_atomic_json_shared tests.test_banned_tool_mentions tests.test_capability_block tests.test_capability_entry_points tests.test_catalog_arena tests.test_catalog_attribution tests.test_catalog_bands tests.test_catalog_build_sources tests.test_catalog_cmds tests.test_catalog_context tests.test_catalog_fetch tests.test_catalog_herdr tests.test_catalog_jev_names tests.test_catalog_labels tests.test_catalog_listing tests.test_catalog_names tests.test_catalog_optional_sources tests.test_catalog_schema4 tests.test_catalog_stale tests.test_catalog_tiers tests.test_catalog_usability tests.test_cbm_detection tests.test_check_dogfood tests.test_claude_precompact tests.test_claude_session_wake_hook tests.test_cli_help_flags tests.test_code_index_live_set tests.test_code_review tests.test_compose_for_lane tests.test_config_callers tests.test_config_design_record tests.test_config_dir_parity tests.test_config_herdr_identity tests.test_config_layers tests.test_config_migrate tests.test_config_role_write tests.test_config_status tests.test_cross_ai_catalog tests.test_cross_ai_docs_text tests.test_cross_ai_render_sync tests.test_cross_ai_settings_text tests.test_cross_ai_skill_text tests.test_cst_refactor tests.test_curated_config_apply tests.test_curated_config_cascade tests.test_curated_config_changelog tests.test_curated_config_cross_ai tests.test_curated_config_defaults tests.test_curated_config_docs tests.test_curated_config_effort_jev tests.test_curated_config_flow_text tests.test_curated_config_followups tests.test_curated_config_golden tests.test_curated_config_gsd_docs_cli tests.test_curated_config_inventory tests.test_curated_config_plan_edit tests.test_curated_config_recommend tests.test_curated_config_script tests.test_curated_config_skills tests.test_curated_config_v1_records tests.test_cursor_agents tests.test_cursor_agents_cli tests.test_cursor_fakes tests.test_cursor_quota tests.test_cursor_status_line tests.test_decision_probe tests.test_decisions_classifier tests.test_dispatch_guidance_gates tests.test_dist tests.test_dist_closure tests.test_dist_sync tests.test_doctor_apply_safety tests.test_edit_pass tests.test_effort_probe tests.test_env_matrix tests.test_executor_pick tests.test_external_segments tests.test_flow_boundary tests.test_flow_brief tests.test_flow_checkpoint tests.test_flow_checkpoint_2 tests.test_flow_contract tests.test_flow_contract_2 tests.test_flow_contract_3 tests.test_flow_docs tests.test_flow_index tests.test_flow_show_all tests.test_flow_stack tests.test_flow_stack_2 tests.test_flow_stack_3 tests.test_flow_stack_4 tests.test_flow_unit_refusals tests.test_fold_check tests.test_fold_migration tests.test_gate_scope tests.test_global_rules tests.test_gsd_curated_eval tests.test_herdr_pane tests.test_hook_dispatcher tests.test_hook_fire_toggles tests.test_hook_guard tests.test_hook_registry tests.test_hook_settings tests.test_host_config_audit tests.test_jev_config tests.test_jev_config_parity tests.test_jev_fast_decision tests.test_jev_fast_decision_guard tests.test_jev_learn tests.test_jev_review tests.test_jev_typesafe_models tests.test_judge_loop tests.test_lane_data_use tests.test_lane_effort tests.test_lane_failure_text tests.test_lane_order tests.test_lane_ping tests.test_lane_pool tests.test_lane_price tests.test_lane_settings tests.test_lane_switch tests.test_lane_transport tests.test_lens_delivery tests.test_lite_block tests.test_markdown_to_pdf tests.test_marked_block tests.test_models_config tests.test_no_seed_refusal tests.test_opencode_help_flags tests.test_phase26_owner_captures tests.test_pi_live_tools tests.test_plugin_distribution tests.test_precompact_core tests.test_project_rules_area_ci tests.test_project_rules_area_container tests.test_project_rules_area_setup tests.test_project_rules_area_testing tests.test_project_rules_areas tests.test_project_rules_bootstrap tests.test_project_rules_concurrency tests.test_project_rules_content tests.test_project_rules_generated tests.test_project_rules_generated_cli tests.test_project_rules_playbooks tests.test_project_rules_playbooks_close tests.test_project_rules_playbooks_lifecycle tests.test_project_rules_policy tests.test_project_rules_routes tests.test_prompt_guard tests.test_propose_cmds tests.test_quota_policy_text tests.test_readme_contract tests.test_record_cli_help tests.test_removed_runtime tests.test_review_log tests.test_review_signals tests.test_role_orders tests.test_rules_docs tests.test_run_unittest_parallel tests.test_runner_claude_exec tests.test_runner_describe tests.test_runner_facts tests.test_runner_flags tests.test_runner_fork_chain tests.test_runner_host_protocol tests.test_runner_mcp_argv tests.test_runner_preview tests.test_runner_settings_argv tests.test_runner_skills_argv tests.test_runner_status_group tests.test_runtime_list_drift tests.test_secret_shapes tests.test_secret_shapes_copy_install tests.test_setup tests.test_setup_dev tests.test_sibling_resolution tests.test_skill_evals_shape tests.test_skill_frontmatter tests.test_skill_table tests.test_skill_text_history tests.test_spec_chain_text tests.test_spec_config_catalog_text tests.test_spec_config_flow_text tests.test_spec_config_lane_json tests.test_spec_discuss_branch_flow tests.test_staged_mapper tests.test_status_line tests.test_statusline_doctor tests.test_statusline_toggle tests.test_superpowers_reentry tests.test_superpowers_review_reentry tests.test_time_prepush tests.test_toml_splice tests.test_tool_advisor_core tests.test_tool_advisor_state tests.test_tool_substitution_hook tests.test_wake_capture tests.test_wake_cli_integration tests.test_wake_network_recovery tests.test_wake_platform_notice tests.test_wake_quota_grid tests.test_wake_quota_grid_schedule
# END GENERATED test groups

.PHONY: help install reconfigure uninstall doctor check test lint dev setup-env setup-dev validate e2e-docker \
        test-unit test-integration e2e-test arch-test test-env-matrix \
        test-unit-core test-unit-uv e2e-test-modules e2e-test-install \
        py-compile pylint pyright ruff shellcheck vulture unittest unittest-wizard check-dogfood \
        format security-scanner duplicate-code setup-docker \
        container-image check-lint check-format dist-check

# Docker/podman auto-detect — prefers docker, falls back to podman.
CONTAINER_ENGINE := $(shell command -v docker 2>/dev/null || command -v podman 2>/dev/null)

help:
	@printf '%s\n' 'Common targets: make dev, make setup-dev, make test, make lint, make validate' 'Other targets: make install, make doctor, make check, make check-format' 'See README.md for development commands.'

install:
	bash $(INSTALL_SH)

# Compatibility alias for the guarded full setup; use uv sync for the venv alone.
setup-env: setup-dev

# Provision the dev environment and install hooks without installing flow tools.
dev:
	uv sync
	uv run pre-commit install

# uv sync, the flow's missing tools, then the hooks (post-checkout included), each guarded: exits 0 when a step cannot finish.
setup-dev:
	python3 tools/setup_dev.py

# Prefer Docker when installed; otherwise use Podman.
container-image:
	@test -n "$(CONTAINER_ENGINE)" || { echo "err: neither docker nor podman found on PATH" >&2; exit 1; }
	"$(CONTAINER_ENGINE)" build -f tests/e2e/docker/Dockerfile -t ai-kit-e2e .

setup-docker: container-image
	"$(CONTAINER_ENGINE)" info >/dev/null

reconfigure:
	bash $(INSTALL_SH) reconfigure

uninstall:
	bash $(INSTALL_SH) uninstall

doctor:
	bash $(INSTALL_SH) --doctor

check:
	bash $(INSTALL_SH) --check

# In-process modules with no subprocess/PTY/container — the fast, pure-unit tier.
# `unit` runs under bare system python3 (stdlib-only, matching the runtime);
# `unit-uv` needs PyYAML and LibCST from uv. Each group is its own prerequisite target, so
# `make -k` still runs `unit-uv` when `unit` fails (a recipe stops at its first failing line).
test-unit: test-unit-core test-unit-uv

test-unit-core:
	python3 tools/run_unittest_parallel.py --group unit

test-unit-uv:
	uv run python3 tools/run_unittest_parallel.py --group unit-uv

# The `integration` group: Textual app and PTY-driven subprocesses wired
# together, without being a full install/E2E flow.
test-integration:
	uv run python tools/run_unittest_parallel.py --group integration

# The `e2e` group: real git worktrees, memory checks and real `node` runs
# against the checkout-local gsd-core, plus the shell-level install script, each its own
# prerequisite target so `make -k` still runs the install script when the e2e group fails.
e2e-test: e2e-test-modules e2e-test-install

e2e-test-modules:
	uv run python tools/run_unittest_parallel.py --group e2e

e2e-test-install:
	bash tests/test_install.sh

# AST architecture-fitness check (the runner's `arch` group) — no import/execution.
arch-test:
	python3 tools/run_unittest_parallel.py --group arch

# `test` is the aggregate entrypoint: tiers stay single-source-of-truth in
# their own targets above, never duplicated here.
test: dist-check test-unit test-integration e2e-test arch-test

dist-check:
	python3 tools/build_dist.py --check

# shellcheck + py-compile hooks (pre-commit, all files) — aggregate like validate.
lint: shellcheck py-compile
# Single-tool targets — each a thin delegate to its .pre-commit-config.yaml
# hook (never a duplicated file-scope regex) so a dev can run one check alone.
py-compile:
	uv run pre-commit run py-compile --all-files

pylint:
	uv run pre-commit run pylint --all-files

# stages: [pre-push] in .pre-commit-config.yaml — `pre-commit run` defaults to
# the pre-commit stage, so these four need --hook-stage pre-push to fire at all.
pyright:
	uv run pre-commit run pyright --all-files --hook-stage pre-push

ruff:
	uv run pre-commit run ruff --all-files

shellcheck:
	uv run pre-commit run shellcheck --all-files

vulture:
	uv run pre-commit run vulture --all-files --hook-stage pre-push

unittest:
	uv run pre-commit run unittest --all-files --hook-stage pre-push

unittest-wizard:
	uv run pre-commit run unittest-wizard --all-files --hook-stage pre-push

# The live-project check (dogfood runner copy pristine); the only reader of `.planning/`.
check-dogfood:
	uv run pre-commit run check-dogfood --all-files --hook-stage pre-push

# staged-tests, deferred-e2e and ai-kit-index run only with their real Git hook context.

# The six-environment proof (SPEC R7): all four tiers in six environments, compared module by
# module. Slow and not a gate: not part of `test`, `validate` or any hook (test_gate_scope pins it).
test-env-matrix:
	python3 tools/env_matrix.py

# Formatter: dev-only, mutates files — deliberately NOT wired into the
# validate/commit gate (auto-rewriting on every commit is a separate policy
# decision this target does not make for you).
format:
	uv run ruff format .

check-lint: shellcheck py-compile

# Non-gating. Advisory formatting check outside validate.
check-format:
	uv run ruff format --check tools/ skills/ tests/

# Security scanner: ruff's S rule-set only ports a subset of Bandit's AST
# checks (astral-sh/ruff#20129), so this stays a dedicated pass.
# Informational/non-gating — not wired into validate; currently reports pre-existing findings unrelated to this plan.
security-scanner:
	uv run bandit -r tools skills

# Re-enables pylint's duplicate-code/R0801 check (globally disabled in
# pyproject.toml for cross-occurrence false positives on idiomatic blocks)
# as a narrowly-scoped, separate, non-gating invocation.
# Informational/non-gating — not wired into validate; currently reports pre-existing findings unrelated to this plan.
duplicate-code:
	uv run pylint --disable=all --enable=duplicate-code tools skills

# Quality gate. Each hook-backed single-tool target above stays the single
# source of truth for its own invocation/file-scoping (.pre-commit-config.yaml);
# this is a pure aggregate via Make prerequisites, never a duplicated command.
validate: ruff pylint pyright vulture shellcheck py-compile unittest unittest-wizard check-dogfood

# Clean-room E2E: builds a fresh container (no cached uv/textual, no
# pre-existing ~/.claude/~/.cursor/~/.config/opencode/~/.codex) and runs the
# full `make test`+`make lint` suite inside it — see tests/e2e/docker/.
e2e-docker: container-image
	"$(CONTAINER_ENGINE)" run --rm ai-kit-e2e
