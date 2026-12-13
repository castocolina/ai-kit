"""Workflow defaults as plan entries, their notes and their refusals."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import (
    apply,
    claude_md_detect,
    cli,
    frontend_detect,
    gsd_catalog,
    inventory,
    plan_edit,
    plan_io,
    presets,
    project_facts,
    recommend,
    workflow_defaults,
)

from tests.test_curated_config_apply import (
    _config_set_keys,
    _decide_all_choices,
    _decided_plan,
    _minimal_plan,
    _mutate_config_file,
    _RecordingRun,
    _run_apply,
    _setup_scratch_project,
    _tables_fake,
    _write_apply,
    scratch_inventory,
)
from tests.test_curated_config_plan_edit import _read_bytes, _run_plan_set, _run_plan_unset
from tests.test_curated_config_recommend import build, entry_map, make_inventory, run_recommend

AGENTS = {"frontend": False, "intel_index_present": False,
          "instruction_files": {"AGENTS.md": True, "CLAUDE.md": False}}


def notes_of(plan, kind):
    return [note for note in plan["notes"] if note["kind"] == kind]


class TestDefaultsTracer(unittest.TestCase):
    def test_defaults_are_entries_with_labels(self):
        em = entry_map(build(make_inventory(host="codex", project=AGENTS)))
        self.assertEqual((em["response_language"]["value"], em["response_language"]["source"]),
                         ("English", "default"))
        self.assertTrue(em["response_language"]["effect"].startswith("installed docs: "))
        self.assertIn("references/planning-config.md:497", em["response_language"]["effect"])
        self.assertEqual((em["claude_md_path"]["value"], em["claude_md_path"]["source"]),
                         ("./AGENTS.md", "default"))
        self.assertTrue(em["claude_md_path"]["effect"].startswith("ai-kit seed: "))
        self.assertEqual(em["git.branching_strategy"]["value"], "phase")
        self.assertTrue(em["git.branching_strategy"]["effect"].startswith("installed docs: "))
        self.assertIn(workflow_defaults.GSD_PHASE_BRANCH_TEMPLATE,
                      em["git.branching_strategy"]["effect"])
        self.assertIs(em["intel.enabled"]["value"], True)
        self.assertIs(entry_map(build(make_inventory(project=AGENTS), rigor="mvp"))
                      ["intel.enabled"]["value"], False)

    def test_worktrees_note_and_never_an_entry(self):
        plans = [build(make_inventory(project=AGENTS), rigor=r) for r in presets.RIGORS]
        plans.append(build(make_inventory(existing={"exists": True, "values": {
            "workflow": {"use_worktrees": False}}})))
        for plan in plans:
            self.assertNotIn("workflow.use_worktrees", entry_map(plan))
            notes = notes_of(plan, "worktrees_note")
            self.assertEqual(len(notes), 1)
            for text in ("references/planning-config.md:42", ":449", "origin/HEAD",
                         "worktree.baseRef", "dispatch.isolation", "W025"):
                self.assertIn(text, notes[0]["text"])

    def test_missing_agents_md_gives_a_note_and_no_entry(self):
        for project in (None, {"instruction_files": {"AGENTS.md": False}}):
            plan = build(make_inventory(project=project))
            self.assertNotIn("claude_md_path", entry_map(plan))
            self.assertEqual(notes_of(plan, "claude_md_note")[0]["text"],
                             "claude_md_path not written: no AGENTS.md in the project")

    def test_custom_branch_template_is_reported_never_rewritten(self):
        def plan_for(values):
            return build(make_inventory(existing={"exists": True, "values": values}))
        expected = ("git.phase_branch_template feature/{phase} differs from GSD's default "
                    "gsd/phase-{phase}-{slug}; kept, never rewritten")
        plan = plan_for({"git": {"phase_branch_template": "feature/{phase}"}})
        self.assertEqual(entry_map(plan)["git.branching_strategy"]["value"], "phase")
        self.assertNotIn("git.phase_branch_template", entry_map(plan))
        self.assertEqual(notes_of(plan, "branch_template_note")[0]["text"], expected)
        plan = plan_for({"git": {
            "phase_branch_template": workflow_defaults.GSD_PHASE_BRANCH_TEMPLATE}})
        self.assertFalse(notes_of(plan, "branch_template_note"))
        plan = plan_for({"phase_branch_template": "flat/{phase}", "git": {
            "phase_branch_template": "feature/{phase}"}})
        self.assertIn("flat/{phase}", notes_of(plan, "branch_template_note")[0]["text"])
        inv = make_inventory(existing={"exists": True, "values": {}})
        inv["existing_config"]["root_values"] = {
            "git": {"phase_branch_template": "feature/{phase}"}}
        plan = build(inv)
        self.assertEqual(notes_of(plan, "branch_template_note")[0]["text"], expected)
        self.assertNotIn("git.phase_branch_template", entry_map(plan))

    def test_root_values_only_for_a_workstream(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, ".planning", "config.json")
            os.makedirs(os.path.dirname(root))
            with open(root, "w", encoding="utf-8") as handle:
                json.dump({}, handle)
            _mutate_config_file(root, "git.phase_branch_template", "feature/{phase}")
            _mutate_config_file(root, "secret_other", 1)
            self.assertIsNone(inventory._root_values(tmp, root))
            ws = os.path.join(tmp, ".planning", "workstreams", "ws", "config.json")
            self.assertEqual(inventory._root_values(tmp, ws),
                             {"git": {"phase_branch_template": "feature/{phase}"}})
            os.remove(root)
            self.assertIsNone(inventory._root_values(tmp, ws))

    def test_real_inventory_reads_a_workstream_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, root = _setup_scratch_project(tmp)
            _mutate_config_file(root, "git.phase_branch_template", "feature/{phase}")
            _mutate_config_file(root, "graphify.enabled", False)
            ws = os.path.join(project, ".planning", "workstreams", "ws", "config.json")
            os.makedirs(os.path.dirname(ws))
            with open(ws, "w", encoding="utf-8") as handle:
                json.dump({}, handle)
            _mutate_config_file(ws, "model_profile", "balanced")
            inv = scratch_inventory(project, env, _tables_fake(ws, env["HOME"]),
                                    os.path.join(tmp, "inventory.json"), host_name="codex")
            self.assertEqual(inv["existing_config"]["path"], ws)
            self.assertNotIn("git", inv["existing_config"]["values"])
            self.assertEqual(inv["existing_config"]["root_values"]["git"],
                             {"phase_branch_template": "feature/{phase}"})
            self.assertEqual(inv["existing_config"]["root_values"]["graphify"], {"enabled": False})
            code, plan, _raw, err = run_recommend(
                inv, "--profile", "adaptive", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            assert plan is not None
            self.assertIn("feature/{phase}", notes_of(plan, "branch_template_note")[0]["text"])
            self.assertNotIn("git.phase_branch_template", entry_map(plan))

    def test_literals_pass_the_strict_encoder(self):
        module = gsd_catalog.load_ai_kit_spec_module("gsd_tools")
        assert module is not None
        encode = module.encode_value_strict
        self.assertEqual(encode("response_language", workflow_defaults.RESPONSE_LANGUAGE),
                         "English")
        self.assertEqual(encode("claude_md_path", workflow_defaults.AGENTS_MD_PATH), "./AGENTS.md")
        self.assertEqual(encode("git.branching_strategy", "phase"), "phase")

    def test_v1_bundle_stays(self):
        self.assertEqual(len(workflow_defaults.WORKFLOW_DEFAULTS), 27)
        self.assertTrue({"ui_phase", "ui_review"} <= workflow_defaults.EXCLUDED_KEYS)

    def test_real_inventory_reads_the_owner_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config = _setup_scratch_project(tmp)
            _mutate_config_file(config, "git.phase_branch_template", "feature/{phase}")
            _mutate_config_file(config, "response_language", "German")
            _mutate_config_file(config, "graphify.enabled", False)
            inv = scratch_inventory(project, env, _tables_fake(config, env["HOME"]),
                                    os.path.join(tmp, "inventory.json"), host_name="codex")
            values = inv["existing_config"]["values"]
            self.assertEqual(values["git"], {"phase_branch_template": "feature/{phase}"})
            self.assertEqual(values["response_language"], "German")
            self.assertEqual(values["graphify"], {"enabled": False})
            self.assertNotIn("root_values", inv["existing_config"])
            code, plan, _raw, err = run_recommend(
                inv, "--profile", "adaptive", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            assert plan is not None
            em = entry_map(plan)
            self.assertEqual(
                (em["response_language"]["value"], em["response_language"]["existing"]),
                ("English", "German"))
            self.assertNotIn("git.phase_branch_template", em)
            self.assertIn("feature/{phase}", notes_of(plan, "branch_template_note")[0]["text"])


class TestUiFlagsAndOwnerChoices(unittest.TestCase):
    def test_ui_and_intel_effects_are_labelled(self):
        entries = entry_map(build(make_inventory(host="codex")))
        for key in ("workflow.ui_phase", "workflow.ui_review", "intel.enabled"):
            with self.subTest(key=key):
                self.assertEqual(entries[key]["effect"], workflow_defaults.PRESET_EFFECTS[key])
                self.assertTrue(entries[key]["effect"].startswith("installed docs: "))

    def test_ui_flags_mirror_detection_in_every_rigor(self):
        for rigor in presets.RIGORS:
            for frontend in (True, False):
                with self.subTest(rigor=rigor, frontend=frontend):
                    entries = entry_map(build(make_inventory(host="codex", project={
                        "frontend": frontend, "intel_index_present": False}), rigor=rigor))
                    for key in ("workflow.ui_phase", "workflow.ui_review"):
                        self.assertIs(entries[key]["value"], frontend)
                        self.assertIn("UI detection", entries[key]["why"])

    def test_docs_only_stylesheet_project_follows_frontend_detect(self):
        project = tempfile.mkdtemp(prefix="aikit-ui-")
        self.addCleanup(shutil.rmtree, project)
        os.makedirs(os.path.join(project, "docs"))
        with open(os.path.join(project, "docs", "site.css"), "w", encoding="utf-8") as handle:
            handle.write("body { color: red; }")
        self.assertFalse(frontend_detect.detect_frontend_present(project))
        facts = project_facts.project_facts(project, None)
        entries = entry_map(build(make_inventory(host="codex", project=facts)))
        for key in ("workflow.ui_phase", "workflow.ui_review"):
            self.assertIs(entries[key]["value"], False)
            self.assertTrue(entries[key]["why"].endswith("(frontend false)"))

    def test_owner_false_plan_check_is_kept(self):
        for value in (False, True):
            entries = entry_map(build(make_inventory(existing={"exists": True, "values": {
                "workflow": {"plan_check": value}}})))
            row = entries["workflow.plan_check"]
            self.assertEqual(row["op"], "set" if value else "keep")
            if not value:
                self.assertIs(row["value"], False)
                self.assertIs(row["existing"], False)
                self.assertEqual(row["why"], recommend.OWNER_FALSE_WHY)

    def test_owner_false_kept_covers_graphify_enabled(self):
        entries = [{"key": "graphify.enabled", "op": "set", "value": True,
                    "existing": value, "source": "default", "why": "x"}
                   for value in (False, None)]
        kept, notes = recommend._owner_false_kept(entries, {})
        self.assertEqual(kept[0], {**entries[0], "op": "keep", "value": False,
                                   "why": recommend.OWNER_FALSE_WHY})
        self.assertEqual(kept[1], entries[1])
        self.assertEqual(notes, [])
        self.assertEqual(recommend.OWNER_FALSE_KEPT,
                         ("workflow.plan_check", "graphify.enabled", "graphify.auto_update"))

    def test_workstream_inherits_a_root_false(self):
        inv = make_inventory(host="codex", existing={"exists": True, "values": {}})
        inv["existing_config"]["root_values"] = {"workflow": {"plan_check": False}}
        plan = build(inv)
        self.assertNotIn("workflow.plan_check", entry_map(plan))
        self.assertEqual(notes_of(plan, "owner_kept_note"), [{
            "kind": "owner_kept_note", "key": "workflow.plan_check",
            "text": "workflow.plan_check not written: the root config sets it false and this "
                    "workstream inherits it"}])
        inv["existing_config"]["root_values"] = {"workflow": {"plan_check": True}}
        plan = build(inv)
        self.assertEqual(entry_map(plan)["workflow.plan_check"]["op"], "set")
        self.assertEqual(notes_of(plan, "owner_kept_note"), [])
        plan = {"entries": [{"key": "workflow.plan_check", "op": "set", "value": True,
                             "source": "default"}]}
        inv = make_inventory(host="codex")
        rows = apply.diff_entries(plan, {}, inv, live_root={"workflow": {"plan_check": False}})
        self.assertEqual((rows[0]["kind"], rows[0]["why"]), ("keep", recommend.OWNER_FALSE_WHY))
        self.assertEqual(apply.diff_entries(plan, {}, inv)[0]["kind"], "add")
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, ".planning", "config.json")
            self.assertEqual(apply._root_live(tmp, root), {})
            os.makedirs(os.path.dirname(root), exist_ok=True)
            with open(root, "w", encoding="utf-8") as handle:
                json.dump({}, handle)
            _mutate_config_file(root, "workflow.plan_check", False)
            self.assertEqual(apply._root_live(tmp, root), {})
            ws = os.path.join(tmp, ".planning", "workstreams", "ws", "config.json")
            self.assertEqual(apply._root_live(tmp, ws), {"workflow": {"plan_check": False}})

    def test_apply_keeps_an_owner_false_set_after_the_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, inv_path, plan_path, config, _inv, fake = _decided_plan(tmp)
            _mutate_config_file(config, "workflow.plan_check", False)
            rec = _RecordingRun(fake, config_path=config)
            code, report, _out, err = _run_apply(
                plan_path, inv_path, project, env, rec, dry_run=False)
            self.assertEqual(code, 0, err)
            assert report is not None
            self.assertNotIn("workflow.plan_check", _config_set_keys(rec.argv_log))
            with open(config, encoding="utf-8") as handle:
                self.assertIs(json.load(handle)["workflow"]["plan_check"], False)
            self.assertEqual(report["owner_kept"],
                             ["workflow.plan_check: kept: the owner set it false"])

    def test_apply_keeps_an_owner_false_copied_into_a_created_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, inv_path, plan_path, config, _inv, fake = _decided_plan(tmp)
            os.remove(config)
            rec = _RecordingRun(fake, config_path=config)
            def run(cmd, **kw):
                row = [str(p) for p in cmd]
                if len(row) >= 3 and row[0] == "node" and row[2] == "config-new-project":
                    with open(config, "w", encoding="utf-8") as handle:
                        json.dump({"workflow": {"plan_check": False}}, handle)
                return rec(cmd, **kw)
            code, report, _out, err = _run_apply(
                plan_path, inv_path, project, env, run, dry_run=False)
            self.assertEqual(code, 0, err)
            assert report is not None
            self.assertIs(report["created_config"], True)
            self.assertNotIn("workflow.plan_check", _config_set_keys(rec.argv_log))
            with open(config, encoding="utf-8") as handle:
                self.assertIs(json.load(handle)["workflow"]["plan_check"], False)
            self.assertIn("workflow.plan_check: kept: the owner set it false", report["owner_kept"])

    def test_apply_writes_an_owner_plan_set_over_a_seen_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config = _setup_scratch_project(tmp)
            _mutate_config_file(config, "workflow.plan_check", False)
            fake = _tables_fake(config, env["HOME"])
            inv_path = os.path.join(tmp, "inventory.json")
            inv = scratch_inventory(project, env, fake, inv_path, host_name="codex")
            code, _plan, raw, err = run_recommend(
                inv, "--profile", "adaptive", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            assert raw is not None
            plan_path = os.path.join(tmp, "plan.json")
            with open(plan_path, "wb") as handle:
                handle.write(raw)
            _decide_all_choices(plan_path, inv_path)
            code, _out, err = _run_plan_set(plan_path, inv_path, "workflow.plan_check", "true")
            self.assertEqual(code, 0, err)
            rec = _RecordingRun(fake, config_path=config)
            code, report, _out, err = _run_apply(
                plan_path, inv_path, project, env, rec, dry_run=False)
            self.assertEqual(code, 0, err)
            assert report is not None
            self.assertIn("workflow.plan_check", _config_set_keys(rec.argv_log))
            self.assertEqual(report["owner_kept"], [])

    def test_tampered_existing_cannot_exempt_a_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, inv_path, plan_path, config, _inv, fake = _decided_plan(tmp)
            plan, _err = plan_io.load_plan(plan_path)
            assert plan is not None
            entry_map(plan)["workflow.plan_check"]["existing"] = False
            plan_io.write_plan(plan_path, plan)
            _mutate_config_file(config, "workflow.plan_check", False)
            rec = _RecordingRun(fake, config_path=config)
            code, report, _out, err = _run_apply(
                plan_path, inv_path, project, env, rec, dry_run=False)
            self.assertEqual(code, 0, err)
            assert report is not None
            self.assertNotIn("workflow.plan_check", _config_set_keys(rec.argv_log))
            with open(config, encoding="utf-8") as handle:
                self.assertIs(json.load(handle)["workflow"]["plan_check"], False)
            self.assertEqual(report["owner_kept"],
                             ["workflow.plan_check: kept: the owner set it false"])
            self.assertIn("ai-kit-gsd-curated-config: note: workflow.plan_check: kept: "
                          "the owner set it false", err)


class TestClaudeMdPathRefusal(unittest.TestCase):
    def test_problem_text(self):
        with tempfile.TemporaryDirectory() as root:
            project = os.path.join(root, "project")
            os.makedirs(os.path.join(project, "docs"))
            for path in (os.path.join(project, "AGENTS.md"), os.path.join(root, "outside.md")):
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write("test")
            for value in ("./AGENTS.md", "AGENTS.md"):
                self.assertIsNone(claude_md_detect.claude_md_problem(project, value))
            for value in ("./MISSING.md", "../outside.md", os.path.join(root, "outside.md"),
                          "docs", 3, "AGENTS.md/", "./AGENTS.md/", "AGENTS.md\\"):
                with self.subTest(value=value):
                    self.assertEqual(claude_md_detect.claude_md_problem(project, value),
                                     f"claude_md_path: {value} is not a file in the project")

    def test_parent_segment_through_a_symlinked_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            project = os.path.join(root, "project")
            elsewhere = os.path.join(root, "elsewhere")
            os.makedirs(project)
            os.makedirs(os.path.join(elsewhere, "sub"))
            for folder in (project, elsewhere):
                with open(os.path.join(folder, "AGENTS.md"), "w", encoding="utf-8") as handle:
                    handle.write("test")
            os.symlink(os.path.join(elsewhere, "sub"), os.path.join(project, "link"))
            for value in ("link/../AGENTS.md", "./docs/../AGENTS.md"):
                self.assertEqual(claude_md_detect.claude_md_problem(project, value),
                                 f"claude_md_path: {value} is not a file in the project")

    def test_symlink_leaving_the_project_is_refused_everywhere(self):
        with tempfile.TemporaryDirectory() as root:
            project = os.path.join(root, "project")
            os.makedirs(project)
            outside = os.path.join(root, "outside.md")
            with open(outside, "w", encoding="utf-8") as handle:
                handle.write("test")
            os.symlink(outside, os.path.join(project, "AGENTS.md"))
            self.assertEqual(claude_md_detect.claude_md_problem(project, "./AGENTS.md"),
                             "claude_md_path: ./AGENTS.md is not a file in the project")
            facts = project_facts.project_facts(project, None)
            self.assertIs(facts["instruction_files"]["AGENTS.md"], False)
            self.assertNotIn("claude_md_path", entry_map(build(make_inventory(
                host="codex", project=facts))))

    def test_project_dir_of(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = os.path.join(tmp, "project")
            store = os.path.join(tmp, "store", ".planning")
            os.makedirs(project)
            os.makedirs(store)
            os.symlink(store, os.path.join(project, ".planning"))
            for suffix in (("config.json",), ("workstreams", "ws", "config.json")):
                path = os.path.join(project, ".planning", *suffix)
                self.assertEqual(plan_io.project_dir_of({"existing_config": {"path": path}}),
                                 os.path.abspath(project))
            elsewhere = os.path.join(tmp, "elsewhere", "config.json")
            for inv in ({"existing_config": {"path": "config.json"}},
                        {"existing_config": {"path": elsewhere}},
                        {"existing_config": {}}, {}):
                self.assertIsNone(plan_io.project_dir_of(inv))

    def test_plan_set_refuses_without_a_project_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            call = plan_edit.EditCall({}, {"existing_config": {
                "path": os.path.join(tmp, "elsewhere", "config.json")}}, True,
                lambda _key, value: str(value))
            with self.assertRaisesRegex(plan_edit.PlanEditError,
                                        "has no .planning folder above it"):
                plan_edit._value_refusal(call, "claude_md_path", "./AGENTS.md")

    def test_plan_set_refuses_a_missing_file_even_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            _project, _env, inv_path, plan_path, _config, _inv, _fake = _decided_plan(tmp)
            before = _read_bytes(plan_path)
            for force in (False, True):
                code, _out, err = _run_plan_set(
                    plan_path, inv_path, "claude_md_path", "./MISSING.md", force=force)
                self.assertEqual(code, 2)
                self.assertIn("claude_md_path: ./MISSING.md is not a file in the project", err)
                self.assertEqual(_read_bytes(plan_path), before)
            code, _out, err = _run_plan_set(plan_path, inv_path, "claude_md_path", "./AGENTS.md")
            self.assertEqual(code, 0, err)

    def test_apply_rechecks_a_hand_edited_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, inv_path, plan_path, _config, _inv, fake = _decided_plan(tmp)
            with open(plan_path, encoding="utf-8") as handle:
                plan = json.load(handle)
            entry_map(plan)["claude_md_path"].update(value="./MISSING.md", op="set")
            plan_io.write_plan(plan_path, plan)
            for dry_run in (False, True):
                rec = _RecordingRun(fake)
                code, _report, _out, err = _run_apply(
                    plan_path, inv_path, project, env, rec, dry_run=dry_run)
                self.assertEqual(code, 2)
                self.assertIn("claude_md_path: ./MISSING.md is not a file in the project", err)
                self.assertEqual(_config_set_keys(rec.argv_log), [])


def _inventory(project: str, env: dict, fake, inv_path: str, *, graphify: bool) -> dict:
    def which(name, **_kw):
        if name == "node":
            return "node"
        return "graphify" if name == "graphify" and graphify else None

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["inventory", "--project-dir", project, "--host", "codex"],
                        which_fn=which, env_fn=lambda: dict(env), run_fn=fake)
    if code != 0:
        raise AssertionError(err.getvalue())
    parsed = json.loads(out.getvalue())
    with open(inv_path, "w", encoding="utf-8") as handle:
        handle.write(plan_io.canonical_json(parsed))
    return parsed


class TestGraphifyTracer(unittest.TestCase):
    def test_installed_graphify_reaches_the_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config_path = _setup_scratch_project(tmp)
            fake = _tables_fake(config_path, env["HOME"])
            inv_path = os.path.join(tmp, "inventory.json")
            inv = _inventory(project, env, fake, inv_path, graphify=True)
            self.assertIs(inv["project"]["graphify_installed"], True)
            code, plan, raw, err = run_recommend(
                inv, "--profile", "balanced", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            assert plan is not None
            assert raw is not None
            entries = {entry["key"]: entry for entry in plan["entries"]}
            for key, effect in (
                ("graphify.enabled", workflow_defaults.GRAPHIFY_ENABLED_EFFECT),
                ("graphify.auto_update", workflow_defaults.GRAPHIFY_AUTO_UPDATE_EFFECT),
            ):
                self.assertEqual(entries[key]["op"], "set")
                self.assertIs(entries[key]["value"], True)
                self.assertEqual(entries[key]["source"], "default")
                self.assertEqual(entries[key]["effect"], effect)
            plan_path = os.path.join(tmp, "plan.json")
            with open(plan_path, "wb") as handle:
                handle.write(raw)
            _decide_all_choices(plan_path, inv_path)
            code, report, _out, err = _run_apply(
                plan_path, inv_path, project, env, fake, dry_run=True)
            self.assertEqual(code, 0, err)
            assert report is not None
            rows = {row["key"]: row for row in report["diff"]}
            for key in ("graphify.enabled", "graphify.auto_update"):
                self.assertEqual(rows[key]["kind"], "add")
                self.assertIs(rows[key]["to"], True)


def _graphify_plan(installed, values=None) -> tuple[dict, dict]:
    project = {"frontend": False, "intel_index_present": False}
    if installed is not None:
        project["graphify_installed"] = installed
    inv = make_inventory(host="codex", project=project,
                         existing={"exists": values is not None, "values": values or {}})
    return recommend.build_plan(inv, recommend.RecommendOpts("balanced", "standard")), inv


class TestGraphifyFlags(unittest.TestCase):
    def _prepared(self, tmp):
        project, env, config = _setup_scratch_project(tmp)
        fake = _tables_fake(config, env["HOME"])
        inv_path = os.path.join(tmp, "inventory.json")
        inv = _inventory(project, env, fake, inv_path, graphify=True)
        code, _plan, raw, err = run_recommend(inv, "--profile", "balanced", "--rigor", "standard")
        self.assertEqual(code, 0, err)
        assert raw is not None
        plan_path = os.path.join(tmp, "plan.json")
        with open(plan_path, "wb") as handle:
            handle.write(raw)
        _decide_all_choices(plan_path, inv_path)
        return project, env, config, fake, inv_path, plan_path

    def test_absent_graphify_writes_nothing_and_says_so(self):
        self.assertEqual(workflow_defaults.GRAPHIFY_NOTE,
                         "graphify not installed: graphify.enabled and graphify.auto_update "
                         "not written")
        self.assertEqual(workflow_defaults.GRAPHIFY_UNCHECKED_NOTE,
                         "graphify not checked; re-run inventory")
        for installed, text in ((False, workflow_defaults.GRAPHIFY_NOTE),
                                (None, workflow_defaults.GRAPHIFY_UNCHECKED_NOTE)):
            with self.subTest(installed=installed):
                plan, _ = _graphify_plan(installed)
                self.assertFalse(any(k.startswith("graphify.") for k in entry_map(plan)))
                self.assertEqual(notes_of(plan, "graphify_note"), [
                    {"kind": "graphify_note", "key": "graphify.enabled", "text": text}])

    def test_installed_effects_quote_the_installed_docs(self):
        plan, _ = _graphify_plan(True)
        entries = entry_map(plan)
        for key in ("graphify.enabled", "graphify.auto_update"):
            row = entries[key]
            self.assertEqual((row["op"], row["value"], row["source"], row["why"]),
                             ("set", True, "default", workflow_defaults.GRAPHIFY_WHY))
            self.assertTrue(row["effect"].startswith("installed docs: "))
        self.assertTrue(entries["graphify.enabled"]["effect"].endswith("(workflows/settings.md:457)"))
        effect = entries["graphify.auto_update"]["effect"]
        self.assertIn("(references/planner-graphify-auto-update.md:9)", effect)
        self.assertTrue(effect.endswith(
            "It takes effect when the runtime's GSD hooks are installed."))
        self.assertFalse(notes_of(plan, "graphify_note"))

    def test_real_inventory_owner_false_enabled_is_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config = _setup_scratch_project(tmp)
            _mutate_config_file(config, "graphify.enabled", False)
            fake = _tables_fake(config, env["HOME"])
            inv = _inventory(project, env, fake, os.path.join(tmp, "inv.json"), graphify=True)
            self.assertEqual(inv["existing_config"]["values"]["graphify"], {"enabled": False})
            code, plan, _raw, err = run_recommend(
                inv, "--profile", "balanced", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            assert plan is not None
            entries = entry_map(plan)
            row = entries["graphify.enabled"]
            self.assertEqual((row["op"], row["value"], row["why"]),
                             ("keep", False, recommend.OWNER_FALSE_WHY))
            self.assertNotIn("graphify.auto_update", entries)

    def test_apply_keeps_a_graphify_false_that_appears_at_apply(self):
        for key in ("graphify.enabled", "graphify.auto_update"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                project, env, config, fake, inv_path, plan_path = self._prepared(tmp)
                _mutate_config_file(config, key, False)
                rec = _RecordingRun(fake, config_path=config)
                code, report, _out, err = _run_apply(plan_path, inv_path, project, env, rec,
                                                       dry_run=False)
                self.assertEqual(code, 0, err)
                assert report is not None
                self.assertNotIn(key, _config_set_keys(rec.argv_log))
                with open(config, encoding="utf-8") as handle:
                    self.assertIs(presets.get_dotted(json.load(handle), key), False)
                note = f"{key}: kept: the owner set it false"
                self.assertIn(note, report["owner_kept"])
                self.assertIn(f"ai-kit-gsd-curated-config: note: {note}", err)
                if key == "graphify.enabled":
                    self.assertNotIn("graphify.auto_update", _config_set_keys(rec.argv_log))
                    note = "graphify.auto_update: not written: graphify.enabled stays false"
                    self.assertIn(note, report["owner_kept"])
                    self.assertIn(f"ai-kit-gsd-curated-config: note: {note}", err)

    def test_plan_unset_enabled_holds_auto_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config, fake, inv_path, plan_path = self._prepared(tmp)
            code, _out, err = _run_plan_unset(plan_path, inv_path, "graphify.enabled")
            self.assertEqual(code, 0, err)
            rec = _RecordingRun(fake, config_path=config)
            code, report, _out, err = _run_apply(plan_path, inv_path, project, env, rec,
                                                   dry_run=False)
            self.assertEqual(code, 0, err)
            assert report is not None
            for key in ("graphify.enabled", "graphify.auto_update"):
                self.assertNotIn(key, _config_set_keys(rec.argv_log))
            self.assertIn("graphify.auto_update: not written: graphify.enabled stays false",
                          report["owner_kept"])
        plan = {"entries": [{"key": "graphify.enabled", "op": "set", "value": False,
                             "source": "user"},
                            {"key": "graphify.auto_update", "op": "set", "value": True,
                             "source": "default"}]}
        rows = {r["key"]: r for r in apply.diff_entries(
            plan, {"graphify": {"enabled": True}}, make_inventory(host="codex"))}
        auto = rows["graphify.auto_update"]
        self.assertEqual((auto["kind"], auto["why"]), ("keep", apply.AUTO_UPDATE_HELD_WHY))

    def test_workstream_without_the_key_inherits_a_root_false(self):
        plan, inv = _graphify_plan(True, {})
        inv["existing_config"]["root_values"] = {"graphify": {"enabled": False}}
        plan = recommend.build_plan(inv, recommend.RecommendOpts("balanced", "standard"))
        self.assertFalse(any(k.startswith("graphify.") for k in entry_map(plan)))
        self.assertEqual(notes_of(plan, "owner_kept_note"), [{
            "kind": "owner_kept_note", "key": "graphify.enabled",
            "text": "graphify.enabled not written: the root config sets it false and this "
                    "workstream inherits it"}])
        entries = [{"key": k, "op": "set", "value": True, "source": "default"}
                   for k in ("graphify.enabled", "graphify.auto_update")]
        rows = {r["key"]: r for r in apply.diff_entries(
            {"entries": entries}, {}, make_inventory(host="codex"),
            live_root={"graphify": {"enabled": False}})}
        self.assertEqual((rows["graphify.enabled"]["kind"], rows["graphify.enabled"]["why"]),
                         ("keep", recommend.OWNER_FALSE_WHY))
        auto = rows["graphify.auto_update"]
        self.assertEqual((auto["kind"], auto["why"]), ("keep", apply.AUTO_UPDATE_HELD_WHY))
        with tempfile.TemporaryDirectory() as tmp:
            project, env, root = _setup_scratch_project(tmp)
            _mutate_config_file(root, "graphify.enabled", False)
            ws = os.path.join(project, ".planning", "workstreams", "ws", "config.json")
            os.makedirs(os.path.dirname(ws), exist_ok=True)
            with open(ws, "w", encoding="utf-8") as handle:
                json.dump({}, handle)
            _mutate_config_file(ws, "model_profile", "balanced")
            inv = _inventory(project, env, _tables_fake(ws, env["HOME"]),
                             os.path.join(tmp, "inventory.json"), graphify=True)
            self.assertEqual(inv["existing_config"]["root_values"]["graphify"], {"enabled": False})
            code, plan, _raw, err = run_recommend(
                inv, "--profile", "balanced", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            assert plan is not None
            self.assertFalse(any(k.startswith("graphify.") for k in entry_map(plan)))
            self.assertTrue(any(n["key"] == "graphify.enabled"
                                for n in notes_of(plan, "owner_kept_note")))

    def test_created_config_with_a_user_default_false_keeps_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config, fake, inv_path, plan_path = self._prepared(tmp)
            os.remove(config)
            rec = _RecordingRun(fake, config_path=config)
            def run(cmd, **kw):
                row = [str(p) for p in cmd]
                if len(row) >= 3 and row[0] == "node" and row[2] == "config-new-project":
                    with open(config, "w", encoding="utf-8") as handle:
                        json.dump({"graphify": {"enabled": False}}, handle)
                return rec(cmd, **kw)
            code, report, _out, err = _run_apply(plan_path, inv_path, project, env, run,
                                                   dry_run=False)
            self.assertEqual(code, 0, err)
            assert report is not None
            self.assertIs(report["created_config"], True)
            for key in ("graphify.enabled", "graphify.auto_update"):
                self.assertNotIn(key, _config_set_keys(rec.argv_log))
            with open(config, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["graphify"], {"enabled": False})
            self.assertIn("graphify.enabled: kept: the owner set it false", report["owner_kept"])

    def test_owner_false_enabled_is_kept_and_auto_update_left_alone(self):
        values = {"graphify": {"enabled": False}}
        plan, inv = _graphify_plan(True, values)
        entries = entry_map(plan)
        row = entries["graphify.enabled"]
        self.assertEqual(recommend.OWNER_FALSE_WHY, "kept: the owner set it false")
        self.assertEqual((row["op"], row["value"], row["existing"], row["why"]),
                         ("keep", False, False, recommend.OWNER_FALSE_WHY))
        self.assertNotIn("graphify.auto_update", entries)
        self.assertFalse(notes_of(plan, "graphify_note"))
        rows = {r["key"]: r for r in apply.diff_entries(plan, values, inv)}
        self.assertEqual(rows["graphify.enabled"]["kind"], "keep")

    def test_owner_false_auto_update_gets_no_entry_and_a_note(self):
        values = {"graphify": {"auto_update": False}}
        plan, inv = _graphify_plan(True, values)
        entries = entry_map(plan)
        self.assertEqual((entries["graphify.enabled"]["op"], entries["graphify.enabled"]["value"]),
                         ("set", True))
        self.assertNotIn("graphify.auto_update", entries)
        self.assertIn({"kind": "graphify_note", "key": "graphify.auto_update",
                       "text": workflow_defaults.GRAPHIFY_AUTO_KEPT_NOTE},
                      notes_of(plan, "graphify_note"))
        self.assertNotIn("graphify.auto_update",
                         {r["key"] for r in apply.diff_entries(plan, values, inv)})

    def test_owner_true_needs_no_write(self):
        values = {"graphify": {"enabled": True, "auto_update": True}}
        plan, inv = _graphify_plan(True, values)
        rows = {r["key"]: r for r in apply.diff_entries(plan, values, inv)}
        for key in ("graphify.enabled", "graphify.auto_update"):
            self.assertEqual(rows[key]["kind"], "keep")

    def test_graphify_keys_are_probed_never_managed(self):
        for key in ("graphify.enabled", "graphify.auto_update"):
            for host in ("claude", "codex"):
                with self.subTest(key=key, host=host):
                    self.assertIn(key, presets.closed_key_set(host))
                    self.assertFalse(presets.is_managed(key, host))
        self.assertEqual(apply.reconcile_writes({"entries": []},
                         {"graphify": {"enabled": True, "auto_update": True}}, "claude"), [])

    def test_inventory_records_graphify_presence(self):
        for graphify in (True, False):
            with self.subTest(graphify=graphify), tempfile.TemporaryDirectory() as tmp:
                project, env, config = _setup_scratch_project(tmp)
                parsed = _inventory(project, env, _tables_fake(config, env["HOME"]),
                                    os.path.join(tmp, "inventory.json"), graphify=graphify)
                self.assertIs(parsed["project"]["graphify_installed"], graphify)
                self.assertIsNone(plan_io._validate_inventory(parsed))

    def test_non_bool_fact_is_refused(self):
        inv = make_inventory(host="codex")
        self.assertIsNone(plan_io._validate_inventory(inv))
        inv["project"]["graphify_installed"] = "yes"
        self.assertEqual(plan_io._validate_inventory(inv),
                         "key project.graphify_installed: expected bool")

    def test_apply_writes_enabled_before_auto_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, env, config = _setup_scratch_project(tmp)
            fake = _tables_fake(config, env["HOME"])
            inv_path = os.path.join(tmp, "inventory.json")
            inv = scratch_inventory(project, env, fake, inv_path, host_name="codex")
            plan = _minimal_plan("codex", inv, [
                {"key": "graphify.auto_update", "op": "set", "value": True, "source": "default"},
                {"key": "graphify.enabled", "op": "set", "value": True, "source": "default"}])
            plan_path = os.path.join(tmp, "plan.json")
            plan_io.write_plan(plan_path, plan)
            rec = _RecordingRun(fake)
            code, report = _write_apply(plan_path, inv_path, project, env, rec)
            self.assertEqual((code, report["applied"]), (0, True))
            keys = _config_set_keys(rec.argv_log)
            self.assertTrue(keys.index("graphify.enabled") < keys.index("graphify.auto_update"))


if __name__ == "__main__":
    unittest.main()
