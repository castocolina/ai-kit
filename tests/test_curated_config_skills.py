"""Skill scan and System One backend detection for curated-config inventory (18-03)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from typing import cast
from unittest import mock

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import apply as apply_mod
from ai_kit_gsd_curated_config import cli as curated_cli
from ai_kit_gsd_curated_config import (
    gsd_catalog,
    host,
    inventory,
    plan_io,
    recommend,
    skill_scan,
    skill_wiring,
    skills,
)
from ai_kit_spec import cli as spec_cli
from ai_kit_spec import skill_table

from tests.test_curated_config_golden import tables_answer
from tests.test_curated_config_inventory import (
    FakeRun,
    _inventory_env,
    make_gsd_install,
    run_inventory,
)
from tests.test_curated_config_recommend import entry_map, make_inventory, run_recommend

FROZEN_VISIBILITY = (
    '{"claude": ["ponytail", "ponytail-gain", "ponytail-help"], '
    '"codex": ["ponytail-audit", "ponytail-debt", "ponytail-review"], '
    '"opencode": ["ponytail"], "cursor": [], "pi": []}'
)


def _fake_jev(answers, calls):
    def run(args, input=None, **kwargs):
        calls.append((input, kwargs.get("cwd")))
        assert input is not None
        items = json.loads(input)["items"]
        rows = {}
        for item in items:
            name = item["context"][len("Skill name: "):].split(".", 1)[0]
            if name in answers:
                rows[item["id"]] = {"decided_by": "fake", "fake": answers[name]}
        return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"items": rows}), stderr="")
    return run


def make_home(root: str) -> str:
    os.makedirs(os.path.join(root, ".claude", "skills"), exist_ok=True)
    os.makedirs(os.path.join(root, ".claude", "plugins"), exist_ok=True)
    return root


def add_skill(skill_dir: str, name: str, description: str = "") -> str:
    path = os.path.join(skill_dir, name)
    os.makedirs(path, exist_ok=True)
    body = "---\n"
    if description:
        body += f"description: {description}\n"
    body += "---\n# skill\n"
    with open(os.path.join(path, "SKILL.md"), "w", encoding="utf-8") as handle:
        handle.write(body)
    return path


def add_plugin(
    home: str,
    plugin: str,
    marketplace: str,
    skills: list[str],
    scope: str = "user",
    project_path: str | None = None,
    enabled: bool = True,
) -> str:
    plugin_id = f"{plugin}@{marketplace}"
    version_dir = os.path.join(
        home, ".claude", "plugins", "cache", plugin, marketplace, "5.1.0"
    )
    os.makedirs(os.path.join(version_dir, ".claude-plugin"), exist_ok=True)
    with open(
        os.path.join(version_dir, ".claude-plugin", "plugin.json"),
        "w",
        encoding="utf-8",
    ) as handle:
        json.dump({"name": plugin}, handle)
    for skill_name in skills:
        add_skill(os.path.join(version_dir, "skills"), skill_name)
    manifest = {
        "version": 2,
        "plugins": {
            plugin_id: [
                {
                    "scope": scope,
                    "installPath": version_dir,
                    **({"projectPath": project_path} if project_path else {}),
                }
            ]
        },
    }
    with open(
        os.path.join(home, ".claude", "plugins", "installed_plugins.json"),
        "w",
        encoding="utf-8",
    ) as handle:
        json.dump(manifest, handle)
    settings_path = os.path.join(home, ".claude", "settings.json")
    with open(settings_path, "w", encoding="utf-8") as handle:
        json.dump({"enabledPlugins": {plugin_id: enabled}}, handle)
    return version_dir


class TestSkillInventoryEndToEnd(unittest.TestCase):
    def _node_answer(self, home):
        def _answer(cmd):
            keys = json.loads(cmd[6])
            return json.dumps(tables_answer(keys, home))

        return _answer

    def test_claude_host_lists_global_project_and_plugin_skills(self):
        root = tempfile.mkdtemp()
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        add_skill(os.path.join(home, ".claude", "skills"), "plain")
        vault_parent = os.path.join(home, "vault")
        add_skill(vault_parent, "linked")
        os.symlink(
            os.path.join(vault_parent, "linked"),
            os.path.join(home, ".claude", "skills", "linked"),
        )
        add_skill(os.path.join(project, "skills"), "projskill")
        add_plugin(home, "ponytail", "ponytail", ["ponytail", "ponytail-review"])
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        env = _inventory_env(home)
        fake = FakeRun(node_stdout=self._node_answer(home))
        code, parsed, _err = run_inventory(project, env, fake, "--host", "claude")
        self.assertEqual(code, 0)
        assert parsed is not None
        names = [row["name"] for row in parsed["skills"]]
        self.assertEqual(names, ["linked", "plain", "ponytail", "ponytail-review", "projskill"])
        linked = parsed["skills"][0]
        self.assertTrue(linked["escapes_root"])
        self.assertEqual(linked["real_dir_home"], "~/vault/linked")
        plain = parsed["skills"][1]
        self.assertFalse(plain["escapes_root"])
        plugin_row = parsed["skills"][2]
        self.assertEqual(plugin_row["root_kind"], "plugin")
        self.assertEqual(plugin_row["root"], "ponytail@ponytail")
        self.assertEqual(plugin_row["plugin"], "ponytail")
        proj = parsed["skills"][-1]
        self.assertEqual(proj["root"], "skills")
        ponytail_vis = parsed["ponytail_visibility"]
        self.assertEqual(set(ponytail_vis.keys()), set(host.HOSTS))
        self.assertTrue(all(not names for names in ponytail_vis.values()))

    def test_inventory_carries_skill_roles_with_copilot(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        add_skill(os.path.join(home, ".copilot", "skills"), "lens-a")
        code, parsed, _err = run_inventory(
            project, _inventory_env(home), FakeRun(node_stdout=self._node_answer(home)),
            "--host", "claude",
        )
        self.assertEqual(code, 0)
        assert parsed is not None
        self.assertEqual(set(parsed["skill_roles"]),
                         {"claude", "codex", "opencode", "cursor", "copilot", "pi", "agents"})
        rows = parsed["skill_roles"]["copilot"]["skills"]
        self.assertEqual([row["name"] for row in rows], ["lens-a"])
        self.assertEqual(rows[0]["role"], "unsorted")
        self.assertEqual(set(parsed["ponytail_visibility"]), set(host.HOSTS))
        self.assertEqual(parsed["skill_roles"]["cursor"]["skills"], [])
        self.assertIsNone(plan_io._validate_inventory(parsed))

    def test_skill_under_two_hosts_once_per_host_in_skill_roles_and_visibility(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        add_skill(os.path.join(home, ".claude", "skills"), "ponytail")
        add_skill(os.path.join(home, ".config", "opencode", "skills"), "ponytail")
        code, parsed, _err = run_inventory(
            project, _inventory_env(home), FakeRun(node_stdout=self._node_answer(home)),
            "--host", "claude",
        )
        self.assertEqual(code, 0)
        assert parsed is not None
        for name in ("claude", "opencode"):
            self.assertEqual([r["name"] for r in parsed["skill_roles"][name]["skills"]].count(
                "ponytail"), 1)
            self.assertEqual(parsed["ponytail_visibility"][name], ["ponytail"])

    def test_missing_skill_table_module(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        add_skill(os.path.join(home, ".claude", "skills"), "ponytail")
        real = gsd_catalog.load_ai_kit_spec_module
        with mock.patch.object(
            gsd_catalog, "load_ai_kit_spec_module",
            side_effect=lambda name: None if name == "skill_table" else real(name),
        ):
            code, parsed, _err = run_inventory(
                project, _inventory_env(home), FakeRun(node_stdout=self._node_answer(home)),
                "--host", "claude",
            )
        self.assertEqual(code, 0)
        assert parsed is not None
        self.assertNotIn("skill_roles", parsed)
        self.assertNotIn("skill_seed", parsed)
        self.assertNotIn("skill_classifiable", parsed)
        self.assertIn(inventory._SKILL_TABLE_MISSING_WARN, parsed["warnings"])
        self.assertEqual(parsed["ponytail_visibility"]["claude"], ["ponytail"])
        self.assertIsNone(plan_io._validate_inventory(parsed))

    def test_malformed_roles_config_warns(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(os.path.join(project, ".aikit"))
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        with open(os.path.join(project, ".aikit", "config.toml"), "w", encoding="utf-8") as fh:
            fh.write("[skills.roles")
        code, parsed, _err = run_inventory(
            project, _inventory_env(home), FakeRun(node_stdout=self._node_answer(home)),
            "--host", "claude",
        )
        self.assertEqual(code, 0)
        assert parsed is not None
        self.assertTrue(parsed["skill_roles"]["claude"]["notes"][0].startswith(
            "skills.roles ignored: "
        ))
        warnings = [w for w in parsed["warnings"] if w.startswith(
            "skill_roles: skills.roles ignored: "
        )]
        self.assertEqual(len(warnings), 1)
        self.assertIsNone(plan_io._validate_inventory(parsed))

    def test_missing_sibling_fails_as_before(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        with mock.patch.object(
            gsd_catalog, "load_ai_kit_spec_module", side_effect=lambda name: None
        ):
            code, _parsed, err = run_inventory(
                project, _inventory_env(home), FakeRun(node_stdout=self._node_answer(home)),
                "--host", "claude",
            )
        self.assertNotEqual(code, 0)
        self.assertIn(gsd_catalog.SIBLING_MISSING, err)

    def test_host_list_passed_and_null_current_root_warns(self):
        """C-IN-07: the node query reads host.HOSTS; a null root for this host warns."""
        root = tempfile.mkdtemp()
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        seen_hosts: list = []

        def answer(cmd):
            seen_hosts.append(json.loads(cmd[7]))
            body = tables_answer(json.loads(cmd[6]), home)
            body["skills_roots"]["codex"] = None
            return json.dumps(body)

        code, parsed, _err = run_inventory(
            project, _inventory_env(home), FakeRun(node_stdout=answer), "--host", "codex"
        )
        self.assertEqual(code, 0)
        assert parsed is not None
        self.assertEqual(seen_hosts, [list(host.HOSTS)])
        self.assertTrue(any("codex" in w and "global skills" in w for w in parsed["warnings"]))

    def test_codex_host_skips_plugin_skills(self):
        root = tempfile.mkdtemp()
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        add_plugin(home, "ponytail", "ponytail", ["ponytail"])
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        env = _inventory_env(home)
        fake = FakeRun(node_stdout=self._node_answer(home))
        code, parsed, _err = run_inventory(project, env, fake, "--host", "codex")
        self.assertEqual(code, 0)
        assert parsed is not None
        self.assertEqual(parsed["skills"], [])


def write_enabled_layers(home, project, plugin_id, user=None, project_val=None, local=None):
    if user is not None:
        os.makedirs(os.path.join(home, ".claude"), exist_ok=True)
        with open(os.path.join(home, ".claude", "settings.json"), "w", encoding="utf-8") as fh:
            json.dump({"enabledPlugins": {plugin_id: user}}, fh)
    if project_val is not None:
        os.makedirs(os.path.join(project, ".claude"), exist_ok=True)
        with open(
            os.path.join(project, ".claude", "settings.json"), "w", encoding="utf-8"
        ) as fh:
            json.dump({"enabledPlugins": {plugin_id: project_val}}, fh)
    if local is not None:
        os.makedirs(os.path.join(project, ".claude"), exist_ok=True)
        with open(
            os.path.join(project, ".claude", "settings.local.json"), "w", encoding="utf-8"
        ) as fh:
            json.dump({"enabledPlugins": {plugin_id: local}}, fh)


class TestScanSkills(unittest.TestCase):
    def test_adjacent_same_name_in_global_and_project(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        gdir = os.path.join(home, ".claude", "skills")
        add_skill(gdir, "dup")
        add_skill(os.path.join(project, "skills"), "dup")
        roots = {"claude": gdir, "codex": None}
        rows = skill_scan.scan_skills(project, "claude", roots, home)
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["root_kind"] for r in rows}, {"global", "project"})
        self.assertNotEqual(rows[0]["real_dir"], rows[1]["real_dir"])

    def test_symlinked_project_skills_root_outside_escapes(self):
        """C-CR-1: gsd-core confines skills/<name> to the project root, not to skills/."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        shared = os.path.join(home, "shared", "skills")
        add_skill(shared, "foo")
        os.symlink(shared, os.path.join(project, "skills"))
        rows = skill_scan.scan_skills(project, "codex", {"codex": None}, home)
        self.assertEqual([r["name"] for r in rows], ["foo"])
        self.assertTrue(rows[0]["escapes_root"])
        self.assertIsNone(skills.locate("foo", _inv(skills=rows)))

    def test_in_project_links_do_not_escape(self):
        """C-CR-1: a link that stays inside the project is accepted, as gsd-core does."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        add_skill(os.path.join(project, "vendor"), "foo")
        os.makedirs(os.path.join(project, "skills"))
        os.symlink(
            os.path.join(project, "vendor", "foo"), os.path.join(project, "skills", "foo")
        )
        bar_dir = os.path.join(project, "skills", "bar")
        os.makedirs(bar_dir)
        docs = os.path.join(project, "docs")
        os.makedirs(docs)
        with open(os.path.join(docs, "bar.md"), "w", encoding="utf-8") as fh:
            fh.write("---\ndescription: x\n---\n")
        os.symlink(os.path.join(docs, "bar.md"), os.path.join(bar_dir, "SKILL.md"))
        rows = {r["name"]: r for r in skill_scan.scan_skills(project, "codex", {}, home)}
        self.assertFalse(rows["foo"]["escapes_root"])
        self.assertFalse(rows["bar"]["escapes_root"])
        row = skills.locate("foo", _inv(skills=list(rows.values())))
        assert row is not None
        self.assertEqual(skills.reference_for(row), "skills/foo")

    def test_empty_roots_and_missing_dirs(self):
        project = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        rows = skill_scan.scan_skills(project, "codex", {"codex": None}, "/tmp/home")
        self.assertEqual(rows, [])

    def test_encoding_and_symlink_escape(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        gdir = os.path.join(home, ".claude", "skills")
        for name in ("bad name", "dot.name"):
            add_skill(gdir, name)
        add_skill(gdir, "in")
        outer = os.path.join(root, "outside")
        add_skill(outer, "link-out")
        os.symlink(os.path.join(outer, "link-out"), os.path.join(gdir, "link-out"))
        rows = {r["name"]: r for r in skill_scan.scan_root(gdir, "global", gdir, home)}
        self.assertFalse(rows["bad name"]["addressable"])
        self.assertFalse(rows["dot.name"]["addressable"])
        self.assertTrue(rows["link-out"]["escapes_root"])
        self.assertFalse(rows["in"]["escapes_root"])

    def test_ai_kit_skills_dir_detection(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        gdir = os.path.join(home, ".claude", "skills")
        install = os.path.join(home, ".local", "share", "ai-kit", "skills")
        bare = os.path.join(home, "other", "skills")
        outside = os.path.join(root, "outside", "skills")
        for tree, markers in ((install, True), (bare, False), (outside, True)):
            add_skill(tree, "linked")
            if markers:
                add_skill(tree, "ai-kit-gsd-curated-config")
                add_skill(tree, "ai-kit-spec-review")
        os.makedirs(gdir, exist_ok=True)
        os.symlink(os.path.join(install, "linked"), os.path.join(gdir, "from-install"))
        os.symlink(os.path.join(bare, "linked"), os.path.join(gdir, "from-bare"))
        os.symlink(os.path.join(outside, "linked"), os.path.join(gdir, "from-outside"))
        add_skill(gdir, "plain")
        rows = {r["name"]: r for r in skill_scan.scan_root(gdir, "global", gdir, home)}
        self.assertEqual(rows["from-install"]["ai_kit_skills_dir"], "~/.local/share/ai-kit/skills")
        self.assertIsNone(rows["from-bare"]["ai_kit_skills_dir"])
        self.assertIsNone(rows["from-outside"]["ai_kit_skills_dir"])
        self.assertIsNone(rows["plain"]["ai_kit_skills_dir"])
        proj = skill_scan.scan_root(install, "project", "skills", home)
        self.assertTrue(all(r["ai_kit_skills_dir"] is None for r in proj))

    def test_skill_md_symlink_outside_root(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        gdir = os.path.join(home, ".claude", "skills")
        skill_dir = os.path.join(gdir, "inner")
        os.makedirs(skill_dir)
        outside = os.path.join(home, "vault", "desc.md")
        os.makedirs(os.path.dirname(outside), exist_ok=True)
        with open(outside, "w", encoding="utf-8") as fh:
            fh.write("---\ndescription: x\n---\n")
        os.symlink(outside, os.path.join(skill_dir, "SKILL.md"))
        row = skill_scan.scan_root(gdir, "global", gdir, home)[0]
        self.assertTrue(row["escapes_root"])
        self.assertTrue(row["real_dir"].endswith("vault"))
        self.assertEqual(row["real_dir_home"], "~/vault")

    def test_ordering_by_root_kind_root_name(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        gdir = os.path.join(home, ".claude", "skills")
        for name in ("z-skill", "a-skill"):
            add_skill(gdir, name)
        add_skill(os.path.join(project, "skills"), "m-skill")
        rows = skill_scan.scan_skills(project, "claude", {"claude": gdir}, home)
        self.assertEqual([r["name"] for r in rows], ["a-skill", "z-skill", "m-skill"])

    def test_ignores_non_skill_dirs_and_truncates_description(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        gdir = os.path.join(root, "skills")
        os.makedirs(gdir)
        add_skill(gdir, "keep", "x" * 500)
        os.makedirs(os.path.join(gdir, "empty"), exist_ok=True)
        with open(os.path.join(gdir, "plain.txt"), "w", encoding="utf-8") as fh:
            fh.write("n")
        row = skill_scan.scan_root(gdir, "project", "skills", root)[0]
        self.assertEqual(len(row["description"]), skill_scan.DESCRIPTION_MAX)

    def test_dangling_skill_md_link_not_inventoried(self):
        """C-W4: a SKILL.md link to nothing is not an installed skill (D-32)."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        gdir = os.path.join(root, "skills")
        os.makedirs(os.path.join(gdir, "ghost"))
        os.symlink(os.path.join(root, "missing.md"), os.path.join(gdir, "ghost", "SKILL.md"))
        add_skill(gdir, "real")
        rows = skill_scan.scan_root(gdir, "global", gdir, root)
        self.assertEqual([r["name"] for r in rows], ["real"])

    def test_block_scalar_descriptions(self):
        """C-W2: chomping and indent indicators start a block, not a literal value."""
        for indicator in (">", "|", ">-", "|-", ">+", "|+", ">2", "|2-", ">-2"):
            with self.subTest(indicator=indicator):
                text = f"---\nname: x\ndescription: {indicator}\n  Draws\n  charts\n---\n"
                self.assertEqual(skill_scan._parse_description(text), "Draws charts")
        self.assertEqual(
            skill_scan._parse_description("---\ndescription: >-x\n---\n"), ">-x"
        )

    def test_unreadable_skill_md_keeps_entry(self):
        if os.geteuid() == 0:
            self.skipTest("chmod 000 ineffective as root")
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        gdir = os.path.join(root, "skills")
        add_skill(gdir, "locked")
        skill_md = os.path.join(gdir, "locked", "SKILL.md")
        os.chmod(skill_md, 0)
        self.addCleanup(os.chmod, skill_md, 0o644)
        row = skill_scan.scan_root(gdir, "project", "skills", root)[0]
        self.assertEqual(row["description"], "")


class TestPluginSkills(unittest.TestCase):
    def test_project_scope_and_enabled_layers(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        other = os.path.join(root, "other")
        os.makedirs(project)
        os.makedirs(other)
        plugin_id = "p@m"
        add_plugin(home, "p", "m", ["s1"], scope="project", project_path=other, enabled=True)
        claude_dir = os.path.join(home, ".claude")
        rows = skill_scan.plugin_skills(claude_dir, project, home)
        self.assertEqual(rows, [])
        add_plugin(home, "p", "m", ["s1"], scope="project", project_path=project, enabled=True)
        rows = skill_scan.plugin_skills(claude_dir, project, home)
        self.assertEqual(len(rows), 1)
        write_enabled_layers(home, project, plugin_id, user=True, local=False)
        rows = skill_scan.plugin_skills(claude_dir, project, home)
        self.assertEqual(rows, [])
        write_enabled_layers(home, project, plugin_id, local=True)
        rows = skill_scan.plugin_skills(claude_dir, project, home)
        self.assertEqual(len(rows), 1)

    def test_bad_plugin_name_not_addressable(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        version_dir = add_plugin(home, "bad.plugin", "m", ["ok"], enabled=True)
        with open(
            os.path.join(version_dir, ".claude-plugin", "plugin.json"), "w", encoding="utf-8"
        ) as fh:
            json.dump({"name": "bad.plugin"}, fh)
        rows = skill_scan.plugin_skills(os.path.join(home, ".claude"), root, home)
        self.assertFalse(rows[0]["addressable"])

    def test_trailing_newline_names_not_addressable(self):
        """C-IN-01: ``$`` accepted ``foo\\n``; gsd-core's regex and plan_io's fullmatch do not."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        gdir = os.path.join(root, "skills")
        add_skill(gdir, "ok")
        add_skill(gdir, "nl\n")
        rows = {r["name"]: r for r in skill_scan.scan_root(gdir, "global", gdir, root)}
        self.assertTrue(rows["ok"]["addressable"])
        self.assertFalse(rows["nl\n"]["addressable"])
        plugin_rows = skill_scan.scan_root(gdir, "plugin", "p@m", root, plugin="ponytail\n")
        self.assertFalse(any(r["addressable"] for r in plugin_rows))

    def test_missing_install_and_nonstandard_layout(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        version_dir = add_plugin(home, "p", "m", ["s1"], enabled=True)
        shutil.rmtree(version_dir)
        rows = skill_scan.plugin_skills(os.path.join(home, ".claude"), root, home)
        self.assertEqual(rows, [])
        version_dir = add_plugin(home, "p2", "m", [], enabled=True)
        add_skill(version_dir, "root-skill")
        with open(os.path.join(version_dir, "SKILL.md"), "w", encoding="utf-8") as fh:
            fh.write("---\n---\n")
        with open(
            os.path.join(version_dir, ".claude-plugin", "plugin.json"), "w", encoding="utf-8"
        ) as fh:
            json.dump({"name": "p2", "skills": ["../outside"]}, fh)
        rows = skill_scan.plugin_skills(os.path.join(home, ".claude"), root, home)
        self.assertEqual(rows, [])


class TestReadJson(unittest.TestCase):
    def test_deep_nesting_reads_as_empty(self):
        """PT-12: like plan_io's loader, a RecursionError is a bad file, not a traceback."""
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write("[" * 100000 + "]" * 100000)
        self.addCleanup(os.unlink, handle.name)
        self.assertEqual(skill_scan._read_json(handle.name), {})


class TestPonytailVisibility(unittest.TestCase):
    def test_table_unavailable_keeps_five_hosts(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        expected = {h: [] for h in host.HOSTS}
        missing_roots = cast(dict, None)
        self.assertEqual(skill_scan.ponytail_visibility(missing_roots, home, skill_table), expected)
        self.assertEqual(skill_scan.ponytail_visibility(missing_roots, home, None), expected)

    def test_byte_equal_with_old_output(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        roots = {
            "claude": os.path.join(home, ".claude", "skills"),
            "codex": os.path.join(home, ".agents", "skills"),
            "opencode": os.path.join(home, ".config", "opencode", "skills"),
            "cursor": None,
            "pi": os.path.join(home, ".pi", "agent", "skills"),
        }
        for name in ("ponytail", "ponytail-gain", "ponytail-help", "reducing-entropy", "other-a"):
            add_skill(roots["claude"], name)
        for name in ("ponytail-review", "ponytail-audit", "ponytail-debt", "lens-a"):
            add_skill(roots["codex"], name)
        for name in ("ponytail", "lens-b"):
            add_skill(roots["opencode"], name)
        self.assertEqual(
            json.dumps(skill_scan.ponytail_visibility(roots, home, skill_table)), FROZEN_VISIBILITY
        )
        self.assertEqual(
            json.dumps(skill_scan.ponytail_visibility(roots, home, None)), FROZEN_VISIBILITY
        )

    def test_per_host_global_roots_only(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        codex_root = os.path.join(home, ".agents", "skills")
        os.makedirs(codex_root, exist_ok=True)
        add_skill(codex_root, "ponytail")
        add_skill(codex_root, "ponytail-review")
        roots = {
            "claude": os.path.join(home, ".claude", "skills"),
            "codex": codex_root,
            "opencode": None,
            "cursor": None,
            "pi": None,
        }
        cwd_reads: list[str] = []
        real = os.path.realpath

        def spy(path, *args, **kwargs):
            if path == "":
                cwd_reads.append(path)
            return real(path, *args, **kwargs)

        with mock.patch.object(skill_scan.os.path, "realpath", spy):
            vis = skill_scan.ponytail_visibility(roots, home, skill_table)
        # C-IN-04: the real home is used, never realpath("") (the process cwd).
        self.assertEqual(cwd_reads, [])
        self.assertEqual(vis["codex"], ["ponytail", "ponytail-review"])
        for host_name in host.HOSTS:
            if host_name != "codex":
                self.assertEqual(vis[host_name], [])


    def test_tuple_removed(self):
        self.assertFalse(hasattr(skill_scan, "PONYTAIL_SKILLS"))

    def test_family_rule_lists_new_ponytail_names(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        claude = os.path.join(home, ".claude", "skills")
        add_skill(claude, "ponytail-extra")
        add_skill(claude, "ponytailx")
        self.assertEqual(
            skill_scan.ponytail_visibility({"claude": claude}, home, skill_table)["claude"],
            ["ponytail-extra"],
        )


class _FakeSocket:
    def close(self) -> None:
        return None


class TestSystemOneBackend(unittest.TestCase):
    def _recorder(self):
        calls: list = []

        def connect(endpoint, timeout=None):
            calls.append((endpoint, timeout))
            return _FakeSocket()

        return connect, calls

    def test_empty_url_never_connects(self):
        connect, calls = self._recorder()
        out = skill_scan.system_one_backend({}, connect)
        self.assertEqual(out, {"detected": False, "via": [], "note": ""})
        self.assertEqual(calls, [])

    def test_url_ports_and_schemes(self):
        connect, calls = self._recorder()
        env = {"JEV_API_URL": "https://jev.example:8443/v1"}
        out = skill_scan.system_one_backend(env, connect)
        self.assertEqual(calls, [(("jev.example", 8443), skill_scan.CONNECT_TIMEOUT_S)])
        self.assertEqual(out["via"], ["url_reachable"])
        connect, calls = self._recorder()
        skill_scan.system_one_backend({"JEV_API_URL": "http://h/x"}, connect)
        self.assertEqual(calls[0][0], ("h", 80))
        connect, calls = self._recorder()
        skill_scan.system_one_backend({"JEV_API_URL": "https://h"}, connect)
        self.assertEqual(calls[0][0], ("h", 443))
        connect, calls = self._recorder()
        skill_scan.system_one_backend({"JEV_API_URL": "ftp://h"}, connect)
        skill_scan.system_one_backend({"JEV_API_URL": "https://h:notaport"}, connect)
        self.assertEqual(calls, [])

    def test_connect_errors_and_success_note(self):
        def refuse(endpoint, timeout=None):
            raise OSError("refused")

        out = skill_scan.system_one_backend({"JEV_API_URL": "https://h/"}, refuse)
        self.assertFalse(out["detected"])
        self.assertEqual(out["via"], [])
        connect, _calls = self._recorder()
        out = skill_scan.system_one_backend({"JEV_API_URL": "https://h/"}, connect)
        self.assertEqual(out["note"], skill_scan.URL_NOTE)

    def test_slow_connect_times_out(self):
        import threading
        import time

        gate = threading.Event()

        def slow(endpoint, timeout=None):
            gate.wait()
            return _FakeSocket()  # C-IN-05: the leaked worker closes a real-shaped socket

        env = {"JEV_API_URL": "https://slow.example/"}
        start = time.monotonic()
        with mock.patch.object(skill_scan, "CONNECT_TIMEOUT_S", 0.2):
            out = skill_scan.system_one_backend(env, slow)
        self.addCleanup(gate.set)
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, 1.0)
        self.assertNotIn("url_reachable", out["via"])

    def test_invalid_idna_host_is_unreachable_without_thread_traceback(self):
        """C-IN-05: UnicodeError (a ValueError) from IDNA encoding stays in the worker."""
        import threading

        def bad_idna(endpoint, timeout=None):
            raise UnicodeError("label empty or too long")

        leaked: list = []
        with mock.patch.object(threading, "excepthook", leaked.append):
            out = skill_scan.system_one_backend({"JEV_API_URL": "http://a..b/"}, bad_idna)
        self.assertEqual(out["via"], [])
        self.assertEqual(leaked, [])

    def test_key_present_env_and_secrets(self):
        connect, _calls = self._recorder()
        out = skill_scan.system_one_backend({"JEV_API_KEY": "set"}, connect)
        self.assertIn("key_present", out["via"])
        root = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, root, True)
        cfg = os.path.join(root, ".config", "ai-kit")
        os.makedirs(cfg, exist_ok=True)
        with open(os.path.join(cfg, "secrets.env"), "w", encoding="utf-8") as fh:
            fh.write("JEV_API_KEY=from-file\n")
        out = skill_scan.system_one_backend({"HOME": root}, connect)
        self.assertIn("key_present", out["via"])

    def test_unset_home_never_reads_a_cwd_relative_secrets_file(self):
        """C-IN-11: without HOME only the env var counts, never ./.config/ai-kit/."""
        cwd_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, cwd_root, True)
        cfg = os.path.join(cwd_root, ".config", "ai-kit")
        os.makedirs(cfg)
        with open(os.path.join(cfg, "secrets.env"), "w", encoding="utf-8") as fh:
            fh.write("JEV_API_KEY=planted-in-cwd\n")
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(cwd_root)
        connect, _calls = self._recorder()
        out = skill_scan.system_one_backend({}, connect)
        self.assertNotIn("key_present", out["via"])
        out = skill_scan.system_one_backend({"JEV_API_KEY": "k"}, connect)
        self.assertIn("key_present", out["via"])

    def test_url_and_key_together(self):
        connect, _calls = self._recorder()
        env = {"JEV_API_URL": "https://h/", "JEV_API_KEY": "x"}
        out = skill_scan.system_one_backend(env, connect)
        self.assertEqual(out["via"], ["url_reachable", "key_present"])

    def test_key_value_never_in_output(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = make_home(os.path.join(root, "home"))
        project = os.path.join(root, "project")
        os.makedirs(project)
        make_gsd_install(os.path.join(project, ".claude", "gsd-core"))
        cfg = os.path.join(home, ".config", "ai-kit")
        os.makedirs(cfg, exist_ok=True)
        with open(os.path.join(cfg, "secrets.env"), "w", encoding="utf-8") as fh:
            fh.write("JEV_API_KEY=sk-SENTINEL-18-03\n")
        env = _inventory_env(home)
        env["JEV_API_URL"] = "https://user:pw-SENTINEL@h:1/"
        connect, calls = self._recorder()

        def node_answer(cmd):
            keys = json.loads(cmd[6])
            return json.dumps(tables_answer(keys, home))

        stdout = __import__("io").StringIO()
        stderr = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(stdout), __import__(
            "contextlib"
        ).redirect_stderr(stderr):
            code = __import__("ai_kit_gsd_curated_config.cli", fromlist=["cli"]).main(
                ["inventory", "--project-dir", project, "--host", "codex"],
                which_fn=lambda name, **_kw: "node" if name == "node" else None,
                env_fn=lambda: dict(env),
                run_fn=FakeRun(node_stdout=node_answer),
                connect_fn=connect,
            )
        self.assertEqual(code, 0)
        blob = stdout.getvalue() + stderr.getvalue()
        self.assertNotIn("sk-SENTINEL-18-03", blob)
        self.assertNotIn("pw-SENTINEL", blob)
        self.assertNotIn("https://user:", blob)
        # C-W1: the injected connect_fn reaches the probe (no real network I/O).
        self.assertTrue(calls)
        self.assertEqual(calls[0][0], ("h", 1))

    def test_missing_spec_sibling_env_key_only(self):
        connect, _calls = self._recorder()
        with mock.patch.object(
            skill_scan.gsd_catalog, "load_ai_kit_spec_module", return_value=None
        ):
            out = skill_scan.system_one_backend({"JEV_API_KEY": "x"}, connect)
        self.assertIn("key_present", out["via"])
        with mock.patch.object(
            skill_scan.gsd_catalog, "load_ai_kit_spec_module", return_value=None
        ):
            out = skill_scan.system_one_backend({}, connect)
        self.assertEqual(out["via"], [])


def _inv(
    host="claude",
    skills=None,
    project=None,
    backend=None,
    existing=None,
    extra_accepted=(),
) -> dict:
    inv = make_inventory(
        host=host,
        project=project,
        existing=existing,
        extra_accepted=extra_accepted,
    )
    if skills is not None:
        inv["skills"] = skills
    if backend is not None:
        inv["system_one_backend"] = backend
    return inv


def _skill_row(
    name: str,
    root_kind: str,
    *,
    plugin: str | None = None,
    addressable: bool = True,
    root: str | None = None,
    escapes_root: bool = False,
    real_dir_home: str | None = None,
    real_dir: str | None = None,
    ai_kit_skills_dir: str | None = None,
    description: str = "",
) -> dict:
    label = root or ("skills" if root_kind == "project" else "~/.claude/skills")
    row = {
        "name": name,
        "root_kind": root_kind,
        "root": label,
        "plugin": plugin,
        "escapes_root": escapes_root,
        "addressable": addressable,
        "description": description,
    }
    if real_dir_home is not None:
        row["real_dir_home"] = real_dir_home
    if real_dir is not None:
        row["real_dir"] = real_dir
    if ai_kit_skills_dir is not None:
        row["ai_kit_skills_dir"] = ai_kit_skills_dir
    return row


def _inv_existing_roots(roots: list[str], **kwargs) -> dict:
    existing = {
        "exists": True,
        "values": {"agent_skills_security": {"trusted_global_roots": roots}},
    }
    return _inv(existing=existing, **kwargs)


def _escaping_global(
    name: str,
    home_rel: str,
    *,
    real_dir: str | None = None,
    ai_kit_skills_dir: str | None = None,
) -> dict:
    return _skill_row(
        name,
        "global",
        escapes_root=True,
        real_dir_home=home_rel,
        real_dir=real_dir or home_rel.replace("~/", "home/user/"),
        ai_kit_skills_dir=ai_kit_skills_dir,
    )


AI_KIT_DIR = "~/.local/share/ai-kit/skills"


def _ai_kit_row(name: str) -> dict:
    """An escaping global skill linked into an ai-kit install's skills dir."""
    return _escaping_global(name, f"{AI_KIT_DIR}/{name}", ai_kit_skills_dir=AI_KIT_DIR)


def _shipped_affinity() -> dict:
    doc, err = plan_io.load_affinity(plan_io.AFFINITY_PATH)
    assert doc is not None and err is None
    return doc


def _plan_with_affinity(inv: dict, rigor: str = "standard", affinity: dict | None = None) -> dict:
    aff = affinity if affinity is not None else _shipped_affinity()
    return recommend.build_plan(
        inv,
        recommend.RecommendOpts("adaptive", rigor, affinity=aff),
    )


class TestAffinityValidation(unittest.TestCase):
    def test_validate_affinity_refuses_bad_schema_version(self):
        bad = {"schema_version": 2, "as_of": "x", "families": []}
        self.assertIsNotNone(skills.validate_affinity(bad))

    def test_validate_affinity_refuses_bool_schema_version(self):
        bad = {"schema_version": True, "as_of": "x", "families": []}
        self.assertIsNotNone(skills.validate_affinity(bad))

    def test_validate_affinity_refuses_bad_when(self):
        doc = {
            "schema_version": 1,
            "as_of": "2026-01-01",
            "families": [{"id": "x", "skills": [], "agents": [], "when": "nope"}],
        }
        self.assertIsNotNone(skills.validate_affinity(doc))

    def test_validate_affinity_refuses_non_list_skills(self):
        doc = {
            "schema_version": 1,
            "as_of": "2026-01-01",
            "families": [{"id": "x", "skills": "bad", "agents": [], "when": None}],
        }
        self.assertIsNotNone(skills.validate_affinity(doc))

    def test_validate_affinity_refuses_duplicate_family_id(self):
        fam = {"id": "dup", "skills": ["a"], "agents": ["gsd-planner"], "when": None}
        doc = {"schema_version": 1, "as_of": "2026-01-01", "families": [fam, fam]}
        self.assertIsNotNone(skills.validate_affinity(doc))

    def test_validate_affinity_refuses_family_id_equal_to_skill_name(self):
        """C-W5: a family id that is also a skill name would name that skill in notes."""
        doc = {
            "schema_version": 1,
            "as_of": "2026-01-01",
            "families": [
                {"id": "a", "skills": ["b"], "agents": ["gsd-planner"], "when": None},
                {"id": "b", "skills": ["c"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        problem = skills.validate_affinity(doc)
        self.assertIsNotNone(problem)
        self.assertIn("'b'", problem or "")
        self.assertIsNone(skills.validate_affinity(_shipped_affinity()))

    def test_load_affinity_invalid_file_suffix(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"schema_version": 2, "as_of": "x", "families": []}, handle)
            path = handle.name
        try:
            _doc, err = plan_io.load_affinity(path)
            self.assertIsNone(_doc)
            self.assertTrue(err is not None and err.endswith("; fix skill_affinity.json"))
        finally:
            os.unlink(path)


class TestAffinityResolve(unittest.TestCase):
    def test_reference_for_encoding(self):
        self.assertEqual(skills.reference_for(_skill_row("x", "project")), "skills/x")
        self.assertEqual(skills.reference_for(_skill_row("x", "global")), "global:x")
        row = _skill_row("ponytail-review", "plugin", plugin="ponytail")
        self.assertEqual(skills.reference_for(row), "global:ponytail:ponytail-review")

    def test_dotted_plugin_not_addressable(self):
        row = _skill_row("s", "plugin", plugin="bad.name", addressable=False)
        inv = _inv(skills=[row])
        self.assertIsNone(skills.locate("s", inv))

    def test_cap_boundary_standard_drops_fourth(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f1", "skills": ["a"], "agents": ["gsd-planner"], "when": None},
                {"id": "f2", "skills": ["b"], "agents": ["gsd-planner"], "when": None},
                {"id": "f3", "skills": ["c"], "agents": ["gsd-planner"], "when": None},
                {"id": "f4", "skills": ["d"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[_skill_row(n, "global") for n in ("a", "b", "c", "d")],
        )
        facts = skills.skill_facts(inv, [], {})
        resolved, _notes = skills.resolve(affinity, inv, facts, "standard")
        self.assertEqual(resolved.get("gsd-planner"), ["a", "b", "c"])

    def test_cap_rigorous_keeps_four(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f1", "skills": ["a"], "agents": ["gsd-planner"], "when": None},
                {"id": "f2", "skills": ["b"], "agents": ["gsd-planner"], "when": None},
                {"id": "f3", "skills": ["c"], "agents": ["gsd-planner"], "when": None},
                {"id": "f4", "skills": ["d"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[_skill_row(n, "global") for n in ("a", "b", "c", "d")],
        )
        resolved, _ = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "rigorous")
        self.assertEqual(resolved.get("gsd-planner"), ["a", "b", "c", "d"])

    def test_empty_agent_no_entry(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f1", "skills": ["a"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[])
        resolved, _ = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertNotIn("gsd-planner", resolved)  # C-IN-06: the family's own agent
        inv = _inv(skills=[_skill_row("a", "global")])
        resolved, _ = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertEqual(resolved, {"gsd-planner": ["a"]})

    def test_dedupe_same_skill_two_families(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f1", "skills": ["shared"], "agents": ["gsd-executor"], "when": None},
                {"id": "f2", "skills": ["shared"], "agents": ["gsd-executor"], "when": None},
            ],
        }
        inv = _inv(skills=[_skill_row("shared", "global")])
        resolved, _ = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertEqual(resolved["gsd-executor"], ["shared"])

    def test_unknown_agent_note(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "fam-x", "skills": ["a"], "agents": ["not-a-real-agent"], "when": None},
            ],
        }
        inv = _inv(skills=[_skill_row("a", "global")])
        facts = skills.skill_facts(inv, [], {})
        _resolved, notes = skills.resolve(affinity, inv, facts, "standard")
        self.assertEqual(len(notes), 1)
        self.assertIn("not-a-real-agent", notes[0]["text"])
        self.assertIn("fam-x", notes[0]["text"])

    def test_unknown_agent_note_needs_a_wireable_family_skill(self):
        """C-W5: no drop note (naming the family) when the family would wire nothing."""
        inv = _inv(host="codex", skills=[])
        plan = _plan_with_affinity(inv)
        agent_notes = [n for n in plan["notes"] if n["kind"] == "affinity_agent"]
        self.assertEqual(agent_notes, [])
        self.assertNotIn("ponytail", json.dumps(plan["notes"]))
        inv = _inv(host="codex", skills=[_skill_row("ponytail-review", "global")])
        plan = _plan_with_affinity(inv)
        texts = [n["text"] for n in plan["notes"] if n["kind"] == "affinity_agent"]
        self.assertIn(
            "dropped unknown agent gsd-security-auditor from family ponytail-reviewers", texts
        )

    def test_precedence_project_over_global_and_plugin(self):
        inv = _inv(skills=[
                _skill_row("dup", "plugin", plugin="ponytail"),
                _skill_row("dup", "global"),
                _skill_row("dup", "project"),
            ],
        )
        row = skills.locate("dup", inv)
        assert row is not None
        self.assertEqual(row["root_kind"], "project")

    def test_global_beats_plugin(self):
        inv = _inv(skills=[
                _skill_row("dup", "plugin", plugin="ponytail"),
                _skill_row("dup", "global"),
            ],
        )
        row = skills.locate("dup", inv)
        assert row is not None
        self.assertEqual(row["root_kind"], "global")

    def test_frontend_gate(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {
                    "id": "frontend",
                    "skills": ["react-dev"],
                    "agents": ["gsd-executor"],
                    "when": "frontend",
                },
            ],
        }
        inv = _inv(skills=[_skill_row("react-dev", "global")])
        facts_off = skills.skill_facts(inv, [], {})
        resolved_off, _ = skills.resolve(affinity, inv, facts_off, "standard")
        self.assertNotIn("gsd-executor", resolved_off)
        inv_on = _inv(
            project={"frontend": True, "intel_index_present": False, "db": False},
            skills=[_skill_row("react-dev", "global")],
        )
        facts_on = skills.skill_facts(inv_on, [], {})
        resolved_on, _ = skills.resolve(affinity, inv_on, facts_on, "standard")
        self.assertEqual(resolved_on.get("gsd-executor"), ["react-dev"])

    def test_tdd_gate_from_prior_entry(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {
                    "id": "tdd",
                    "skills": ["test-driven-development"],
                    "agents": ["gsd-planner"],
                    "when": "tdd_mode",
                },
            ],
        }
        inv = _inv(skills=[_skill_row("test-driven-development", "global")])
        prior = [{"key": "workflow.tdd_mode", "value": True}]
        facts = skills.skill_facts(inv, prior, {})
        resolved, _ = skills.resolve(affinity, inv, facts, "rigorous")
        self.assertEqual(resolved.get("gsd-planner"), ["test-driven-development"])

    def test_db_gate(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {
                    "id": "db",
                    "skills": ["database-schema-designer"],
                    "agents": ["gsd-planner"],
                    "when": "db",
                },
            ],
        }
        inv = _inv(
            project={"frontend": False, "intel_index_present": False, "db": True},
            skills=[_skill_row("database-schema-designer", "global")],
        )
        resolved, _ = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertEqual(resolved.get("gsd-planner"), ["database-schema-designer"])

    def test_jev_once_with_backend(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {
                    "id": "system-one",
                    "skills": ["jev-fast-decision"],
                    "agents": ["gsd-advisor-researcher", "gsd-assumptions-analyzer"],
                    "when": "system_one_backend",
                },
            ],
        }
        inv = _inv(
            skills=[_skill_row("jev-fast-decision", "global")],
            backend={"detected": True, "via": ["url_reachable", "key_present"], "note": ""},
        )
        inv["gsd_core"]["agent_to_phase_type"]["gsd-advisor-researcher"] = "research"
        inv["gsd_core"]["agent_to_phase_type"]["gsd-assumptions-analyzer"] = "research"
        resolved, _ = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertEqual(resolved["gsd-advisor-researcher"], ["jev-fast-decision"])
        self.assertEqual(resolved["gsd-assumptions-analyzer"], ["jev-fast-decision"])

    def _jev_inv(self, rows, backend=None) -> dict:
        """C-W13: both system-one agents known, so only the gate or the skill can stop it."""
        inv = _inv(
            skills=rows,
            backend=backend,
            extra_accepted=[
                "agent_skills.gsd-advisor-researcher",
                "agent_skills.gsd-assumptions-analyzer",
            ],
        )
        inv["gsd_core"]["agent_to_phase_type"].update({
            "gsd-advisor-researcher": "research",
            "gsd-assumptions-analyzer": "research",
        })
        return inv

    def _assert_jev_silent(self, plan: dict) -> None:
        self.assertNotIn("jev-fast-decision", json.dumps(plan))
        agent_notes = [n for n in plan["notes"] if n["kind"] == "affinity_agent"]
        self.assertFalse(any("advisor" in n["text"] or "assumptions" in n["text"]
                             for n in agent_notes))

    def test_jev_without_backend_not_wired(self):
        jev = [_skill_row("jev-fast-decision", "global")]
        self._assert_jev_silent(_plan_with_affinity(self._jev_inv(jev)))
        backend = {"detected": True, "via": ["key_present"], "note": ""}
        wired = entry_map(_plan_with_affinity(self._jev_inv(jev, backend)))
        self.assertEqual(
            wired["agent_skills.gsd-advisor-researcher"]["value"], ["jev-fast-decision"]
        )

    def test_jev_backend_without_skill_silent(self):
        backend = {"detected": True, "via": ["key_present"], "note": ""}
        self._assert_jev_silent(_plan_with_affinity(self._jev_inv([], backend)))
        jev = [_skill_row("jev-fast-decision", "global")]
        wired = entry_map(_plan_with_affinity(self._jev_inv(jev, backend)))
        self.assertIn("agent_skills.gsd-assumptions-analyzer", wired)


class TestTrustedRoots(unittest.TestCase):
    def _candidates(self, names, inv=None):
        inv = inv or _inv(skills=[_ai_kit_row(n) for n in names])
        wired = {n: skills.locate(n, inv) for n in names}
        return skills.trusted_roots(wired, inv), inv

    def test_two_skills_one_install_one_root(self):
        candidates, _ = self._candidates(["z-skill", "a-skill"])
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["value"], AI_KIT_DIR)
        self.assertEqual(candidates[0]["skills"], ["a-skill", "z-skill"])
        self.assertIn("machine-specific", candidates[0]["why"])

    def test_per_skill_dir_is_not_proposed(self):
        """An escaping skill outside an ai-kit install is not wired and gets no root."""
        row = _escaping_global("vaulted", "~/.vault/vaulted")
        inv = _inv(skills=[row])
        self.assertEqual(skills.trusted_roots({"vaulted": row}, inv), [])
        reason = skills.unwired_reason("vaulted", inv)
        assert reason
        self.assertIn("no trusted root covers", reason)
        self.assertIn("skills/vaulted", reason)
        self.assertIn("re-run inventory and recommend", reason)

    def test_usable_project_copy_suppresses_candidate(self):
        inv = _inv(skills=[_skill_row("react-dev", "project"), _ai_kit_row("react-dev")])
        wired = {"react-dev": skills.locate("react-dev", inv)}
        self.assertEqual(skills.trusted_roots(wired, inv), [])
        self.assertIsNone(skills.skip_reason("react-dev", inv, []))

    def test_existing_roots_cover_all_proposed(self):
        for root in (AI_KIT_DIR, "~/.local/share"):
            with self.subTest(root=root):
                inv = _inv_existing_roots([root], skills=[_ai_kit_row("react-dev")])
                wired = {"react-dev": skills.locate("react-dev", inv)}
                self.assertEqual(skills.trusted_roots(wired, inv), [])
                self.assertIsNone(skills.unwired_reason("react-dev", inv))
                self.assertIsNone(skills.skip_reason("react-dev", inv, [root]))

    def test_partial_existing_trust_merged_why(self):
        inv = _inv_existing_roots(["~/vault"], skills=[_ai_kit_row("react-dev")])
        candidates, _ = self._candidates(["react-dev"], inv)
        self.assertEqual(candidates[0]["value"], AI_KIT_DIR)
        why = skills.merged_trusted_roots_why(candidates, inv)
        self.assertIn(f'["~/vault","{AI_KIT_DIR}"]', why)
        self.assertIn("machine-specific", why)
        self.assertIn("plan-unset", why)

    def test_absolute_existing_root_kept_in_merged_why(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        vault = os.path.join(root, "vault")
        inv = _inv_existing_roots([vault], skills=[_ai_kit_row("react-dev")])
        candidates, _ = self._candidates(["react-dev"], inv)
        why = skills.merged_trusted_roots_why(candidates, inv)
        self.assertTrue(why.startswith("approve with plan-set"))
        self.assertIn(vault, why)
        self.assertIn(AI_KIT_DIR, why)

    def test_merged_why_command_is_shell_quoted(self):
        """C-W9: a root holding a quote still yields one runnable plan-set argument."""
        inv = _inv_existing_roots(["~/Bob's skills/x"], skills=[_ai_kit_row("react-dev")])
        candidates, _ = self._candidates(["react-dev"], inv)
        why = skills.merged_trusted_roots_why(candidates, inv)
        command = why.split("; the root is machine-specific", 1)[0]
        argv = shlex.split(command.removeprefix("approve with "))
        self.assertEqual(argv[:2], ["plan-set", "agent_skills_security.trusted_global_roots"])
        self.assertEqual(json.loads(argv[2]), ["~/Bob's skills/x", AI_KIT_DIR])

    def test_absolute_ancestor_covers(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        parent = os.path.join(root, "ai-kit", "skills")
        row = _escaping_global(
            "react-dev", f"{AI_KIT_DIR}/react-dev",
            real_dir=os.path.join(parent, "react-dev"), ai_kit_skills_dir=AI_KIT_DIR,
        )
        inv = _inv_existing_roots([parent], skills=[row])
        self.assertEqual(skills.trusted_roots({"react-dev": row}, inv), [])

    def test_similar_prefix_does_not_cover(self):
        inv = _inv_existing_roots(["~/.local/share/ai-kit/skills-other"],
                                  skills=[_ai_kit_row("react-dev")])
        candidates, _ = self._candidates(["react-dev"], inv)
        self.assertEqual(len(candidates), 1)

    def test_too_broad_roots_never_cover(self):
        """C-IN-08: gsd-core drops /, ~ and the home dir itself, so they cover nothing."""
        for root in ("/", "~", "~/", "/home/user", "/home/user/"):
            with self.subTest(root=root):
                self.assertFalse(
                    skills.covered("~/.vault/x", "/home/user/.vault/x", [root])
                )
                self.assertFalse(skills.covered("", "/opt/x", [root]))
        self.assertTrue(skills.covered("~/.vault/x", "/home/user/.vault/x", ["/home/user/.vault"]))

    def test_covered_lexical(self):
        self.assertTrue(
            skills.covered("~/.agents/skills/x", "/any", ["~/.agents/skills"])
        )
        self.assertFalse(
            skills.covered("~/.agents/skills/x", "/any", ["~/.agents/skills-other"])
        )

    def test_escaping_project_skipped_global_wins(self):
        inv = _inv(skills=[
            _skill_row("foo", "project", escapes_root=True),
            _skill_row("foo", "global"),
        ])
        row = skills.locate("foo", inv)
        assert row is not None
        self.assertEqual(row["root_kind"], "global")

    def test_project_only_escaping_unwired_note(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f", "skills": ["foo"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[_skill_row("foo", "project", escapes_root=True)])
        facts = skills.skill_facts(inv, [], {})
        _resolved, notes = skills.resolve(affinity, inv, facts, "standard")
        self.assertEqual(len(notes), 1)
        self.assertIn("outside the project", notes[0]["text"])
        self.assertNotIn("/", notes[0]["text"].split("outside the project")[0])

    def test_outside_home_global_unwired(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f", "skills": ["away"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[
            _skill_row(
                "away",
                "global",
                escapes_root=True,
                real_dir="/outside/away",
                real_dir_home=None,
            ),
        ])
        resolved, notes = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertEqual(resolved, {})
        self.assertEqual(len(notes), 1)
        self.assertIn("outside the home directory", notes[0]["text"])

    def test_outside_home_global_covered_by_absolute_root_wired(self):
        """C-W3: an already-configured absolute trusted root covers an outside-home skill."""
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f", "skills": ["away"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv_existing_roots(["/opt/skills"], skills=[
            _skill_row(
                "away",
                "global",
                escapes_root=True,
                real_dir="/opt/skills/away",
                real_dir_home=None,
            ),
        ])
        resolved, notes = skills.resolve(affinity, inv, skills.skill_facts(inv, [], {}), "standard")
        self.assertEqual(resolved, {"gsd-planner": ["away"]})
        self.assertEqual(notes, [])
        candidates = skills.trusted_roots(skills.wired_skills(resolved, inv), inv)
        self.assertEqual(candidates, [])

    def test_project_outside_home_still_wired(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "f", "skills": ["local"], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[
            _skill_row(
                "local",
                "project",
                real_dir="/outside/local",
                real_dir_home=None,
            ),
        ])
        resolved, _notes = skills.resolve(
            affinity, inv, skills.skill_facts(inv, [], {}), "standard",
        )
        self.assertEqual(resolved.get("gsd-planner"), ["local"])


class TestProposals(unittest.TestCase):
    def test_proposals_skip_names_outside_allowed(self):
        inv = _inv(skills=[_skill_row("chart", "global", description="Draws charts")])
        affinity = _shipped_affinity()
        self.assertEqual(skills.proposals(affinity, inv, frozenset()), [])
        shown = skills.proposals(affinity, inv, frozenset({"chart"}))
        self.assertEqual(shown[0]["key"], "chart")
        self.assertEqual(skills.proposals(affinity, inv), shown)

    def test_unknown_skill_with_description(self):
        inv = _inv(skills=[_skill_row("chart", "global", description="Draws charts")])
        notes = skills.proposals(_shipped_affinity(), inv)
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["kind"], "skill_proposal")
        self.assertIn("Draws charts", notes[0]["text"])

    def test_proposal_shows_runnable_json_list(self):
        """C-W7: the proposal's plan-set value is the JSON list plan-set parses."""
        inv = _inv(skills=[_skill_row("chart", "global", description="Draws charts")])
        text = skills.proposals(_shipped_affinity(), inv)[0]["text"]
        command = text.split("wire with ", 1)[1].split(" (", 1)[0]
        argv = shlex.split(command)
        self.assertEqual(argv[:2], ["plan-set", "agent_skills.<agent>"])
        self.assertEqual(json.loads(argv[2]), ["chart"])
        self.assertIn("whole list", text)

    def test_empty_description_skipped(self):
        inv = _inv(skills=[_skill_row("quiet", "global", description="")])
        self.assertEqual(skills.proposals(_shipped_affinity(), inv), [])

    def test_gsd_prefix_skipped(self):
        inv = _inv(skills=[_skill_row("gsd-foo", "global", description="x")])
        self.assertEqual(skills.proposals(_shipped_affinity(), inv), [])

    def test_family_skill_skipped(self):
        inv = _inv(skills=[_skill_row("ponytail", "global", description="x")])
        self.assertEqual(skills.proposals(_shipped_affinity(), inv), [])

    def test_only_wireable_skills_once_per_name(self):
        """C-W6: no proposal plan-set would refuse or gsd-core would skip; one per name."""
        inv = _inv(skills=[
            _skill_row("esc", "project", escapes_root=True, description="d"),
            _skill_row(
                "away", "global", escapes_root=True, real_dir="/outside/away",
                real_dir_home=None, description="d",
            ),
            _skill_row("dup", "global", description="global copy"),
            _skill_row("dup", "plugin", plugin="p", description="plugin copy"),
        ])
        notes = skills.proposals(_shipped_affinity(), inv)
        self.assertEqual([n["key"] for n in notes], ["dup"])
        self.assertIn("global copy", notes[0]["text"])

    def test_cap_and_more_note(self):
        rows = [
            _skill_row(f"skill-{idx:02d}", "global", description="d")
            for idx in range(12)
        ]
        inv = _inv(skills=rows)
        notes = skills.proposals(_shipped_affinity(), inv)
        proposals_only = [n for n in notes if n["kind"] == "skill_proposal"]
        self.assertEqual(len(proposals_only), skills.PROPOSAL_CAP)
        self.assertEqual(proposals_only[0]["key"], "skill-00")
        more = [n for n in notes if n["kind"] == "skill_proposal_more"]
        self.assertEqual(len(more), 1)
        self.assertIn("2 more", more[0]["text"])


class TestSkillNotes(unittest.TestCase):
    def test_jev_wired_session_gate_note(self):
        inv = _inv(
            skills=[_skill_row("jev-fast-decision", "global")],
            backend={"detected": True, "via": ["key_present"], "note": ""},
            extra_accepted=[
                "agent_skills.gsd-advisor-researcher",
                "agent_skills.gsd-assumptions-analyzer",
            ],
        )
        inv["gsd_core"]["agent_to_phase_type"]["gsd-advisor-researcher"] = "research"
        inv["gsd_core"]["agent_to_phase_type"]["gsd-assumptions-analyzer"] = "research"
        plan = _plan_with_affinity(inv)
        kinds = [n["kind"] for n in plan["notes"]]
        self.assertIn("jev_session_gate", kinds)
        gate = next(n for n in plan["notes"] if n["kind"] == "jev_session_gate")
        self.assertIn("GSD_PATH_JEV=1", gate["text"])
        self.assertIn("GSD_PATH_JEV_TIMEOUT_SECONDS", gate["text"])

    def test_jev_unwired_no_gate_note(self):
        inv = _inv(skills=[_skill_row("jev-fast-decision", "global")])
        plan = _plan_with_affinity(inv)
        self.assertFalse(any(n["kind"] == "jev_session_gate" for n in plan["notes"]))

    def test_pi_agent_skills_effect(self):
        inv = _inv(host="pi", skills=[_skill_row("ponytail", "global")])
        plan = _plan_with_affinity(inv, rigor="mvp")
        skill_entries = [e for e in plan["entries"] if e["key"].startswith("agent_skills.")]
        self.assertTrue(skill_entries)
        for entry in skill_entries:
            self.assertEqual(entry["effect"], "no effect on pi (no GSD agent files installed)")

    def test_plugin_wired_entry_flagged_unverified(self):
        """C-W11: wiring that rests on the assumed enabledPlugins layering says so."""
        inv = _inv(skills=[
            _skill_row("ponytail", "plugin", plugin="ponytail"),
            _skill_row("systematic-debugging", "global"),
        ])
        em = entry_map(_plan_with_affinity(inv))
        self.assertIn("enabledPlugins", em["agent_skills.gsd-planner"]["effect"])
        self.assertIn("unverified", em["agent_skills.gsd-planner"]["effect"])
        inv = _inv(skills=[_skill_row("ponytail", "global")])
        self.assertNotIn("effect", entry_map(_plan_with_affinity(inv))["agent_skills.gsd-planner"])

    def test_url_only_jev_entry_flagged(self):
        """C-W11: a backend seen only by TCP reachability is not presented as System One."""
        for via, flagged in ((["url_reachable"], True), (["url_reachable", "key_present"], False)):
            inv = _inv(
                skills=[_skill_row("jev-fast-decision", "global")],
                backend={"detected": True, "via": via, "note": ""},
                extra_accepted=[
                    "agent_skills.gsd-advisor-researcher",
                    "agent_skills.gsd-assumptions-analyzer",
                ],
            )
            inv["gsd_core"]["agent_to_phase_type"] = {
                **inv["gsd_core"]["agent_to_phase_type"],
                "gsd-advisor-researcher": "research",
                "gsd-assumptions-analyzer": "research",
            }
            entry = entry_map(_plan_with_affinity(inv))["agent_skills.gsd-advisor-researcher"]
            with self.subTest(via=via):
                self.assertEqual(
                    "not verified as System One" in entry.get("effect", ""), flagged
                )

    def test_trusted_root_entry_on_escaping_global(self):
        inv = _inv(
            project={"frontend": True, "intel_index_present": False, "db": False},
            skills=[_ai_kit_row("react-dev")],
        )
        plan = _plan_with_affinity(inv)
        em = entry_map(plan)
        entry = em["agent_skills_security.trusted_global_roots"]
        self.assertEqual(entry["status"], "needs_choice")
        self.assertIsNone(entry["value"])
        self.assertIn("plan-unset", entry["why"])
        self.assertIn("machine-specific", entry["why"])
        self.assertIn("react-dev", em["agent_skills.gsd-ui-researcher"]["value"])

    def test_escaping_global_without_ai_kit_dir_not_wired(self):
        inv = _inv(
            project={"frontend": True, "intel_index_present": False, "db": False},
            skills=[_escaping_global("react-dev", "~/.vault/react-dev")],
        )
        plan = _plan_with_affinity(inv)
        em = entry_map(plan)
        self.assertNotIn("agent_skills_security.trusted_global_roots", em)
        for key, entry in em.items():
            if key.startswith("agent_skills."):
                self.assertNotIn("react-dev", entry["value"])
        notes = [n for n in plan["notes"] if n["kind"] == "skill_unwired"]
        self.assertEqual([n["key"] for n in notes], ["react-dev"])
        self.assertIn("no trusted root covers", notes[0]["text"])
        self.assertIn("project skills/react-dev copy", notes[0]["text"])

    def test_escaping_global_covered_by_configured_root_wired_without_entry(self):
        inv = _inv_existing_roots(
            ["~/.vault"],
            project={"frontend": True, "intel_index_present": False, "db": False},
            skills=[_escaping_global("react-dev", "~/.vault/react-dev")],
        )
        em = entry_map(_plan_with_affinity(inv))
        self.assertNotIn("agent_skills_security.trusted_global_roots", em)
        self.assertIn("react-dev", em["agent_skills.gsd-ui-researcher"]["value"])


class TestTrustedRootCandidate(unittest.TestCase):
    def test_candidate_value_is_the_merged_list(self):
        """C-W8 (proposal side): the one candidate keeps the configured roots."""
        inv = _inv_existing_roots(
            ["~/vault"],
            project={"frontend": True, "intel_index_present": False, "db": False},
            skills=[_ai_kit_row("react-dev")],
        )
        entry = entry_map(_plan_with_affinity(inv))["agent_skills_security.trusted_global_roots"]
        self.assertEqual(len(entry["candidates"]), 1)
        candidate = entry["candidates"][0]
        self.assertEqual(candidate["value"], ["~/vault", AI_KIT_DIR])
        self.assertEqual(candidate["skills"], ["react-dev"])
        self.assertIn("machine-specific", candidate["why"])


class TestSkillsLayer(unittest.TestCase):
    def test_mvp_reviewer_ponytail_not_reducing_entropy(self):
        with tempfile.TemporaryDirectory() as root:
            home = make_home(root)
            add_plugin(
                home,
                "ponytail",
                "ponytail",
                ["ponytail-review", "ponytail-audit", "ponytail"],
            )
            add_skill(os.path.join(home, ".claude", "skills"), "reducing-entropy")
            inv = make_inventory(host="claude")
            inv["skills"] = skill_scan.scan_skills(
                root,
                "claude",
                {"claude": os.path.join(home, ".claude", "skills")},
                home,
            )
            plan = _plan_with_affinity(inv, rigor="mvp")
            em = {e["key"]: e["value"] for e in plan["entries"]}
            self.assertEqual(
                em.get("agent_skills.gsd-code-reviewer"),
                ["ponytail-review", "ponytail-audit"],
            )

    def test_executor_ponytail_once(self):
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "a", "skills": ["ponytail"], "agents": ["gsd-executor"], "when": None},
                {"id": "b", "skills": ["ponytail"], "agents": ["gsd-executor"], "when": None},
            ],
        }
        inv = _inv(skills=[_skill_row("ponytail", "plugin", plugin="ponytail")])
        plan = _plan_with_affinity(inv, rigor="standard", affinity=affinity)
        em = {e["key"]: e["value"] for e in plan["entries"]}
        self.assertEqual(em["agent_skills.gsd-executor"], ["ponytail"])

    def test_no_ponytail_inventory_no_names(self):
        inv = _inv(skills=[])
        plan = _plan_with_affinity(inv, rigor="standard")
        skill_entries = [e for e in plan["entries"] if e["key"].startswith("agent_skills.")]
        self.assertEqual(skill_entries, [])

    def test_missing_skill_never_named(self):
        ghost = "ghost-skill-not-installed"
        affinity = {
            "schema_version": 1,
            "as_of": "t",
            "families": [
                {"id": "g", "skills": [ghost], "agents": ["gsd-planner"], "when": None},
            ],
        }
        inv = _inv(skills=[])
        plan = _plan_with_affinity(inv, rigor="standard", affinity=affinity)
        blob = json.dumps(plan)
        self.assertNotIn(ghost, blob)
        # C-W13: the debugging family's agents are known, so only the install check decides.
        inv["gsd_core"]["agent_to_phase_type"].update(
            {"gsd-debugger": "debug", "gsd-debug-session-manager": "debug"}
        )
        code, _plan, _bytes, err = run_recommend(
            inv, "--profile", "adaptive", "--rigor", "standard"
        )
        self.assertEqual(code, 0)
        self.assertNotIn("systematic-debugging", blob + json.dumps(_plan) + err)
        inv["skills"] = [_skill_row("systematic-debugging", "global")]
        inv["gsd_core"]["valid_keys"]["accepted"] += [
            "agent_skills.gsd-debugger", "agent_skills.gsd-debug-session-manager",
        ]
        wired = entry_map(_plan_with_affinity(inv))
        self.assertEqual(wired["agent_skills.gsd-debugger"]["value"], ["systematic-debugging"])


class TestSkillSortCommands(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = os.path.join(self.temp.name, "home")
        self.project = os.path.join(self.temp.name, "project")
        os.makedirs(self.project)
        self.env = lambda: {"HOME": self.home}
        self.path = os.path.join(self.project, ".aikit", "config.toml")

    def test_classify_skills_same_output_as_review_package(self):
        add_skill(os.path.join(self.home, ".agents", "skills"), "lens-a",
                  "Reviews plans for flaws")
        calls = []
        fake = _fake_jev({"lens-a": {"choice": "review_lens", "top": 0.9}}, calls)
        # Pin discovery to a synthetic client regardless of the checkout's installed skills.
        entry = os.path.join(self.temp.name, "jev_review.py")
        with open(entry, "w", encoding="utf-8") as handle:
            handle.write("# fake client, never run\n")
        outputs = []
        with mock.patch("ai_kit_spec.jev_names.find_jev", return_value=entry):
            for cli in (curated_cli, spec_cli):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = cli.main(["classify-skills", "--cwd", self.project],
                                    run_fn=fake, env_fn=self.env)
                self.assertEqual(code, 0)
                outputs.append(output.getvalue())
        self.assertEqual(outputs[0], outputs[1])
        self.assertIn("proposal lens-a role=review_lens confidence=0.90 advisory", outputs[0])
        self.assertEqual(len(calls), 2)

    def test_confirm_skill_role_writes_same_entry(self):
        args = ["confirm-skill-role", "--name", "lens-a", "--role", "review_lens",
                "--cwd", self.project]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(curated_cli.main(args, env_fn=self.env), 0)
        with open(self.path, "rb") as handle:
            self.assertEqual(tomllib.load(handle), {"skills": {"roles": {"lens-a": "review_lens"}}})
        args[4] = "unsorted"
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            self.assertEqual(curated_cli.main(args, env_fn=self.env), 2)
        self.assertIn("confirm-skill-role: invalid role 'unsorted'", error.getvalue())
        with open(self.path, "rb") as handle:
            self.assertEqual(tomllib.load(handle), {"skills": {"roles": {"lens-a": "review_lens"}}})

    def test_other_commands_never_load_the_sort_module(self):
        def load(name):
            if name == "skill_classify":
                raise SyntaxError("a broken or newer sibling install")
            return real(name)

        real = gsd_catalog.load_ai_kit_spec_module
        with mock.patch.object(gsd_catalog, "load_ai_kit_spec_module", side_effect=load):
            args = curated_cli._build_parser().parse_args(["ensure-project", "--project-dir", "x"])
        self.assertEqual(args.command, "ensure-project")

    def test_missing_module_prints_sibling_note(self):
        real = gsd_catalog.load_ai_kit_spec_module
        commands = (["classify-skills", "--cwd", self.project],
                    ["confirm-skill-role", "--name", "lens-a", "--role", "review_lens",
                     "--cwd", self.project])
        with mock.patch.object(gsd_catalog, "load_ai_kit_spec_module",
                               side_effect=lambda name: None if name == "skill_classify"
                               else real(name)):
            for args in commands:
                error = io.StringIO()
                with contextlib.redirect_stderr(error):
                    self.assertEqual(curated_cli.main(args, env_fn=self.env), 2)
                self.assertEqual(error.getvalue(),
                                 f"ai-kit-gsd-curated-config: {gsd_catalog.SIBLING_MISSING}\n")
        self.assertFalse(os.path.exists(self.path))


class TestRoleWiringTracer(unittest.TestCase):
    def test_role_table_lens_reaches_the_dry_run(self):
        from tests.test_curated_config_apply import (
            _decide_all_choices,
            _run_apply,
            _setup_scratch_project,
            _tables_fake,
            scratch_inventory,
        )

        with tempfile.TemporaryDirectory() as tmp:
            project, env, config_path = _setup_scratch_project(tmp)
            fake = _tables_fake(config_path, env["HOME"])
            inv_path = os.path.join(tmp, "inventory.json")
            inv = scratch_inventory(project, env, fake, inv_path, host_name="claude")
            self.assertEqual(inv["skill_seed"], [
                {"name": row["name"], "role": row["role"]}
                for row in skill_table.load_seed() if row["kind"] == "skill"
            ])
            self.assertIsInstance(inv.get("skill_classifiable"), list)
            code, plan, raw, err = run_recommend(
                inv, "--profile", "balanced", "--rigor", "standard"
            )
            self.assertEqual(code, 0, err)
            entry = entry_map(plan)["agent_skills.gsd-plan-checker"]
            self.assertEqual(entry["value"], ["ponytail"])
            self.assertIn("role edit_lens: ponytail", entry["why"])
            reviewer = entry_map(plan)["agent_skills.gsd-code-reviewer"]["value"]
            self.assertEqual(reviewer[0], "ponytail-review")
            self.assertEqual(reviewer.count("ponytail-review"), 1)
            plan_path = os.path.join(tmp, "plan.json")
            assert raw is not None
            with open(plan_path, "wb") as handle:
                handle.write(raw)
            _decide_all_choices(plan_path, inv_path)
            code, report, _out, err = _run_apply(
                plan_path, inv_path, project, env, fake, dry_run=True
            )
            self.assertEqual(code, 0, err)
            self.assertIsNotNone(report)
            assert report is not None
            rows = {row["key"]: row for row in report["diff"]}
            self.assertEqual(rows["agent_skills.gsd-plan-checker"]["to"],
                             ["global:ponytail:ponytail"])


ROLE_SEED = [
    {"name": "ponytail-review", "role": "review_lens"},
    {"name": "ponytail-audit", "role": "review_lens"},
    {"name": "ponytail", "role": "edit_lens"},
    {"name": "impeccable", "role": "ui_lens"},
    {"name": "graphify", "role": "code_index"},
]


def _wrow(name, role, root_kind="global", ref=None) -> dict:
    return {"name": name, "role": role, "root_kind": root_kind, "ref": ref or f"global:{name}"}


REVIEW_PLUGIN = _wrow("ponytail-review", "review_lens", "plugin", "global:ponytail:ponytail-review")
AUDIT_PLUGIN = _wrow("ponytail-audit", "review_lens", "plugin", "global:ponytail:ponytail-audit")
EDIT_PLUGIN = _wrow("ponytail", "edit_lens", "plugin", "global:ponytail:ponytail")


def _assign(rows, agent_skills=None, host="claude", classifiable=()):
    return skill_wiring.role_assignments(
        rows, agent_skills or {}, skill_wiring.RoleInputs(ROLE_SEED, host, frozenset(classifiable))
    )


class TestRoleAssignments(unittest.TestCase):
    def test_present_tabled_skill_goes_to_its_role_agent(self):
        self.assertEqual(_assign([REVIEW_PLUGIN]).adds, [{
            "agent": "gsd-code-reviewer", "skill": "ponytail-review", "role": "review_lens",
            "ref": "global:ponytail:ponytail-review", "root_kind": "plugin",
        }])

    def test_absent_skill_is_never_proposed(self):
        result = _assign([REVIEW_PLUGIN])
        self.assertFalse(any(row["role"] == "ui_lens" for row in result.adds))
        self.assertNotIn("impeccable", json.dumps(result))

    def test_unsorted_skill_goes_to_classify_only(self):
        result = _assign([_wrow("lens-x", "unsorted")], classifiable=("lens-x",))
        self.assertEqual(result.classify, ["lens-x"])
        self.assertEqual(result.adds, [])
        self.assertEqual(result.kept, [])
        note = skill_wiring.classify_note(result)
        self.assertEqual(note, [{"kind": "classify_offer", "key": "classify-skills",
                                 "text": skill_wiring.CLASSIFY_TEXT.format(names="lens-x")}])
        self.assertIn('classify-skills --cwd "<target>"', note[0]["text"])
        # Backlog 999.51: the note carries Step 0's consent condition, as writes.md does.
        self.assertIn("so run it only after Step 0's yes", note[0]["text"])

    def test_trusted_root_why_says_apply_refuses_not_plan_unset(self):
        """D-09 pre-audit B4: plan-unset of the root only prints a note; apply refuses the plan."""
        from ai_kit_gsd_curated_config import skills as skills_mod
        tail = skills_mod._TRUSTED_ROOTS_WHY_TAIL  # pylint: disable=protected-access
        self.assertIn("declining it with plan-unset makes apply refuse the plan", tail)
        self.assertNotIn("plan-unset is refused", tail)

    def test_unscreened_unsorted_skill_gets_a_count_note(self):
        result = _assign([_wrow("local-x", "unsorted", "project", "skills/local-x")])
        self.assertEqual(result.classify, [])
        self.assertEqual(result.notes, [{"kind": "skill_role_note", "key": "skills",
                                         "text": skill_wiring.UNSCREENED_TEXT.format(count=1)}])
        self.assertNotIn("local-x", json.dumps(result.notes))

    def test_role_without_agent_gets_a_note(self):
        result = _assign([_wrow("graphify", "code_index")])
        self.assertEqual(result.adds, [])
        self.assertEqual(result.classify, [])
        self.assertEqual(result.notes, [{"kind": "skill_role_note", "key": "graphify",
            "text": "graphify: role code_index maps to no GSD agent; not assigned"}])

    def test_host_without_skills_gets_a_note(self):
        self.assertEqual(_assign([], host="codex"), skill_wiring.WiringResult(
            [], [], [{"kind": "skill_role_note", "key": "skills",
                      "text": "no host skills found on codex: no role assignment"}], []))

    def test_held_skill_is_kept_not_proposed(self):
        result = _assign([REVIEW_PLUGIN, AUDIT_PLUGIN], {
            "gsd-code-reviewer": ["global:ponytail:ponytail-audit", "docs/lens-notes"]})
        self.assertFalse(any(row["agent"] == "gsd-code-reviewer" for row in result.adds))
        self.assertEqual(result.kept, [{
            "agent": "gsd-code-reviewer", "skill": "ponytail-audit", "role": "review_lens",
            "ref": "global:ponytail:ponytail-audit", "root_kind": "plugin",
        }])

    def test_string_current_value_is_one_item(self):
        ref = "global:ponytail:ponytail-audit"
        kept = [{"agent": "gsd-code-reviewer", "skill": "ponytail-audit", "role": "review_lens",
                 "ref": ref, "root_kind": "plugin"}]
        for value in (ref, [ref, False]):
            result = _assign([REVIEW_PLUGIN, AUDIT_PLUGIN], {"gsd-code-reviewer": value})
            self.assertFalse(any(row["agent"] == "gsd-code-reviewer" for row in result.adds))
            self.assertEqual(result.kept, kept)
        self.assertEqual(skill_wiring.skill_items("global:x"), ["global:x"])
        self.assertEqual(skill_wiring.skill_items(["a", "b"]), ["a", "b"])
        self.assertEqual(skill_wiring.skill_items([ref, False]), [ref, None])
        self.assertIsNone(skill_wiring.skill_items(True))

    def test_held_but_missing_skill_still_blocks_a_proposal(self):
        result = _assign([REVIEW_PLUGIN], {"gsd-code-reviewer": ["global:ponytail-audit"]})
        self.assertFalse(any(row["agent"] == "gsd-code-reviewer" for row in result.adds))
        self.assertFalse(any(row["agent"] == "gsd-code-reviewer" for row in result.kept))

    def test_seed_order_decides_the_pick(self):
        result = _assign([AUDIT_PLUGIN, REVIEW_PLUGIN])
        row = next(row for row in result.adds if row["agent"] == "gsd-code-reviewer")
        self.assertEqual(row["skill"], "ponytail-review")

    def test_user_sorted_skill_follows_the_seed_rows(self):
        result = _assign([_wrow("my-lens", "review_lens")])
        row = next(row for row in result.adds if row["agent"] == "gsd-code-reviewer")
        self.assertEqual(row["skill"], "my-lens")

    def test_gsd_skills_are_never_offered(self):
        result = _assign([_wrow("gsd-plan-phase", "unsorted")], classifiable=("gsd-plan-phase",))
        self.assertEqual(result.classify, [])
        self.assertEqual(result.notes, [])

    def test_classify_offer_caps_the_list(self):
        names = [f"lens-{i:02d}" for i in range(12)]
        result = _assign([_wrow(name, "unsorted") for name in names], classifiable=names)
        text = skill_wiring.classify_note(result)[0]["text"]
        self.assertIn("and 2 more", text)
        self.assertIn("lens-09", text)
        self.assertNotIn("lens-10", text)

    def test_role_of_reads_the_agents_scan_rows(self):
        inv = {"host": "codex", "skill_roles": {"codex": {"skills": []},
            "agents": {"skills": [{"name": "my-lens", "role": "review_lens"}]}},
            "skill_seed": ROLE_SEED}
        self.assertEqual(skill_wiring.role_of("my-lens", inv), "review_lens")
        self.assertEqual(skill_wiring.role_of("ponytail", inv), "edit_lens")
        self.assertEqual(skill_wiring.role_of("other", inv), "unsorted")


KNOWN = {"gsd-code-reviewer": "verification", "gsd-plan-checker": "verification",
         "gsd-ui-auditor": "verification", "gsd-verifier": "verification",
         "gsd-executor": "execution"}
LIMITS = skill_wiring.MergeLimits(KNOWN, 3)


def _add(agent, row) -> dict:
    return {"agent": agent, "skill": row["name"], "role": row["role"], "ref": row["ref"],
            "root_kind": row["root_kind"]}


def _wiring(adds=(), kept=()):
    return skill_wiring.WiringResult(list(adds), list(kept), [], [])


class TestMergeWiring(unittest.TestCase):
    def test_role_add_leads_and_current_items_follow(self):
        result = skill_wiring.merge_wiring(
            {"gsd-code-reviewer": ["ponytail-audit"]},
            _wiring([_add("gsd-code-reviewer", REVIEW_PLUGIN)]),
            {"gsd-code-reviewer": ["global:chart"]},
            [REVIEW_PLUGIN, AUDIT_PLUGIN, _wrow("chart", "unsorted")], LIMITS)
        self.assertEqual(result, skill_wiring.MergeResult(
            {"gsd-code-reviewer": ["ponytail-review", "chart", "ponytail-audit"]}, [], [],
            {"gsd-code-reviewer": "role review_lens: ponytail-review"}))

    def test_cap_limits_only_family_adds(self):
        ui = _wrow("impeccable", "ui_lens")
        result = skill_wiring.merge_wiring(
            {"gsd-ui-auditor": ["ponytail-review", "ponytail-audit"]},
            _wiring([_add("gsd-ui-auditor", ui)]),
            {"gsd-ui-auditor": ["global:ponytail:ponytail-audit"]},
            [ui, REVIEW_PLUGIN, AUDIT_PLUGIN], skill_wiring.MergeLimits(KNOWN, 2))
        self.assertEqual(result.lists, {"gsd-ui-auditor": ["impeccable", "ponytail-audit"]})
        self.assertEqual(result.keeps, [])

    def test_current_list_over_the_cap_is_never_trimmed(self):
        result = skill_wiring.merge_wiring(
            {}, _wiring([_add("gsd-plan-checker", EDIT_PLUGIN)]),
            {"gsd-plan-checker": ["global:naming-analyzer", "global:reducing-entropy"]},
            [EDIT_PLUGIN, _wrow("naming-analyzer", "review_lens"),
             _wrow("reducing-entropy", "review_lens")], skill_wiring.MergeLimits(KNOWN, 2))
        self.assertEqual(result.lists, {"gsd-plan-checker": [
            "ponytail", "naming-analyzer", "reducing-entropy"]})

    def test_uncarried_item_makes_a_keep(self):
        result = skill_wiring.merge_wiring(
            {"gsd-plan-checker": ["naming-analyzer"]},
            _wiring([_add("gsd-plan-checker", EDIT_PLUGIN)]),
            {"gsd-plan-checker": ["docs/lens-notes", "global:naming-analyzer"]},
            [EDIT_PLUGIN, _wrow("naming-analyzer", "review_lens")], LIMITS)
        self.assertEqual(result.lists, {})
        self.assertEqual(result.keeps, ["gsd-plan-checker"])
        self.assertEqual(result.notes, [{"kind": "skill_role_note",
            "key": "agent_skills.gsd-plan-checker",
            "text": "gsd-plan-checker: ponytail not added: agent_skills.gsd-plan-checker holds "
                    "an item a plan entry cannot carry, so the list is kept as configured"}])
        self.assertNotIn("docs/lens-notes", json.dumps(result.notes))

    def test_untouched_current_lists_are_kept(self):
        result = skill_wiring.merge_wiring({}, _wiring(), {
            "gsd-verifier": ["global:naming-analyzer"], "gsd-executor": "skills/local",
            "gsd-code-fixer": True}, [_wrow("naming-analyzer", "review_lens")], LIMITS)
        self.assertEqual(result.lists, {})
        self.assertEqual(result.keeps, ["gsd-executor", "gsd-verifier"])
        self.assertEqual(result.notes, [])

    def test_mixed_list_is_kept_as_configured(self):
        agent = "gsd-code-reviewer"
        result = skill_wiring.merge_wiring({agent: ["ponytail-review"]},
            _wiring([_add(agent, REVIEW_PLUGIN)]),
            {agent: ["global:ponytail:ponytail-audit", False]},
            [REVIEW_PLUGIN, AUDIT_PLUGIN], LIMITS)
        self.assertEqual(result.lists, {})
        self.assertEqual(result.keeps, [agent])
        self.assertEqual(result.notes, [{"kind": "skill_role_note", "key": f"agent_skills.{agent}",
            "text": skill_wiring.UNCARRIED_TEXT.format(agent=agent, names="ponytail-review")}])

    def test_unknown_agent_gets_no_role_add(self):
        agent = "gsd-ui-checker"
        ui = _wrow("impeccable", "ui_lens")
        result = skill_wiring.merge_wiring({}, _wiring([_add(agent, ui)]), {}, [ui], LIMITS)
        self.assertEqual(result.lists, {})
        self.assertEqual(result.keeps, [])
        self.assertEqual(result.notes, [{"kind": "skill_role_note", "key": f"agent_skills.{agent}",
            "text": "gsd-ui-checker: not a gsd-core agent on this host; impeccable not proposed"}])

    def test_affinity_only_list_is_unchanged(self):
        result = skill_wiring.merge_wiring({"gsd-executor": ["a", "b"]}, _wiring(), {}, [], LIMITS)
        self.assertEqual(result.lists, {"gsd-executor": ["a", "b"]})
        self.assertEqual(result.keeps, [])
        self.assertEqual(result.whys, {})


class TestRoleWiringInPlan(unittest.TestCase):
    def test_no_seed_adds_no_role_row(self):
        inv = _inv(host="claude", skills=[_skill_row("ponytail", "plugin", plugin="ponytail")])
        plan = _plan_with_affinity(inv)
        self.assertFalse(any(n["kind"] in ("skill_role_note", "classify_offer")
                             for n in plan["notes"]))
        self.assertNotIn("agent_skills.gsd-plan-checker", entry_map(plan))

    def test_seed_adds_the_plan_checker_lens(self):
        inv = _inv(host="claude", skills=[_skill_row("ponytail", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        entry = entry_map(_plan_with_affinity(inv))["agent_skills.gsd-plan-checker"]
        self.assertEqual(entry["value"], ["ponytail"])
        self.assertEqual(entry["why"], "role edit_lens: ponytail")

    def test_custom_brief_and_lens_are_kept(self):
        live = {"agent_skills": {"gsd-code-reviewer": ["global:ponytail:ponytail-audit",
                                                       "docs/lens-brief"]}}
        inv = _inv(host="claude", existing={"exists": True, "values": live}, skills=[
            _skill_row("ponytail-review", "plugin", plugin="ponytail"),
            _skill_row("ponytail-audit", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        plan = _plan_with_affinity(inv)
        entry = entry_map(plan)["agent_skills.gsd-code-reviewer"]
        self.assertEqual(entry["op"], "keep")
        self.assertEqual(entry["value"], live["agent_skills"]["gsd-code-reviewer"])
        self.assertEqual(entry["why"], skill_wiring.KEEP_WHY)
        row = {r["key"]: r for r in apply_mod.diff_entries(plan, live, inv)}[entry["key"]]
        self.assertEqual(row, {"key": entry["key"], "kind": "keep",
                               "from": entry["value"], "to": entry["value"]})

    def test_capped_mvp_auditor_keeps_its_lens(self):
        live = {"agent_skills": {"gsd-ui-auditor": ["global:ponytail:ponytail-audit"]}}
        inv = _inv(host="claude",
            project={"frontend": True, "intel_index_present": False, "db": False},
            existing={"exists": True, "values": live}, skills=[_skill_row("impeccable", "global"),
            _skill_row("ponytail-review", "plugin", plugin="ponytail"),
            _skill_row("ponytail-audit", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        rows = {r["key"]: r for r in
                apply_mod.diff_entries(_plan_with_affinity(inv, "mvp"), live, inv)}
        self.assertEqual(rows["agent_skills.gsd-ui-auditor"]["to"],
                         ["global:impeccable", "global:ponytail:ponytail-audit"])

    def test_refused_carry_is_a_keep_not_an_unset(self):
        live = {"agent_skills": {"gsd-verifier": ["docs/brief"]}}
        inv = _inv(host="claude", existing={"exists": True, "values": live},
                   skills=[_skill_row("ponytail", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        plan = _plan_with_affinity(inv)
        self.assertEqual(entry_map(plan)["agent_skills.gsd-verifier"]["op"], "keep")
        rows = {r["key"]: r for r in apply_mod.diff_entries(plan, live, inv)}
        row = rows["agent_skills.gsd-verifier"]
        self.assertEqual((row["kind"], row["to"]), ("keep", ["docs/brief"]))

    def test_mixed_list_is_a_keep_entry(self):
        live = {"agent_skills": {"gsd-code-reviewer": ["global:ponytail:ponytail-audit", False]}}
        inv = _inv(host="claude", existing={"exists": True, "values": live}, skills=[
            _skill_row("ponytail-review", "plugin", plugin="ponytail"),
            _skill_row("ponytail-audit", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        plan = _plan_with_affinity(inv)
        entry = entry_map(plan)["agent_skills.gsd-code-reviewer"]
        self.assertEqual(entry["op"], "keep")
        self.assertEqual(entry["value"], live["agent_skills"]["gsd-code-reviewer"])
        row = {r["key"]: r for r in apply_mod.diff_entries(plan, live, inv)}[entry["key"]]
        self.assertEqual(row, {"key": entry["key"], "kind": "keep",
                               "from": entry["value"], "to": entry["value"]})

    def test_screened_out_names_reach_no_note(self):
        rows = [_skill_row("api-key-helper", "global", description="Helper"),
                _skill_row("chart", "global", description="Draws charts")]
        bare = _inv(host="claude", skills=rows)
        self.assertIn("api-key-helper", json.dumps(_plan_with_affinity(bare)["notes"]))
        inv = _inv(host="claude", skills=rows)
        inv["skill_seed"] = ROLE_SEED
        inv["skill_classifiable"] = ["chart"]
        notes = _plan_with_affinity(inv)["notes"]
        self.assertNotIn("api-key-helper", json.dumps(notes))
        self.assertIn("chart", json.dumps(notes))
        self.assertIn({"kind": "skill_role_note", "key": "skills",
                       "text": skill_wiring.UNSCREENED_TEXT.format(count=1)}, notes)

    def test_family_wired_unsorted_skill_is_offered(self):
        inv = _inv(host="claude",
            project={"frontend": True, "intel_index_present": False, "db": False},
                   skills=[_skill_row("react-dev", "global"),
                           _skill_row("ponytail", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        inv["skill_classifiable"] = ["react-dev"]
        plan = _plan_with_affinity(inv)
        self.assertTrue(any(n["kind"] == "classify_offer" and "react-dev" in n["text"]
                            for n in plan["notes"]))
        self.assertIn("react-dev", entry_map(plan)["agent_skills.gsd-ui-researcher"]["value"])

    def test_build_plan_stays_pure_with_role_wiring(self):
        inv = _inv(host="claude", skills=[_skill_row("ponytail", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        opts = recommend.RecommendOpts("balanced", "standard", affinity=_shipped_affinity())
        raiser = mock.MagicMock(side_effect=AssertionError("purity violation"))
        with mock.patch.object(subprocess, "run", raiser), \
             mock.patch.object(subprocess, "Popen", raiser), \
             mock.patch.object(socket, "socket", raiser), \
             mock.patch.object(time, "time", raiser), \
             mock.patch.object(time, "monotonic", raiser), \
             mock.patch("builtins.open", raiser):
            first = recommend.build_plan(inv, opts)
            second = recommend.build_plan(inv, opts)
        self.assertEqual(plan_io.canonical_json(first), plan_io.canonical_json(second))


LENS_FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures",
                            "curated_config_v2", "lens_wiring_ai_kit.json")


def _table_seed() -> list[dict]:
    return [{"name": row["name"], "role": row["role"]} for row in skill_table.load_seed()
            if row["kind"] == "skill"]


def _ai_kit_fixture_diff() -> tuple[dict, dict, dict]:
    """Return the fixture, agent skill diffs and the plan built over it."""
    with open(LENS_FIXTURE, encoding="utf-8") as handle:
        data = json.load(handle)
    live = {"agent_skills": data["agent_skills"]}
    rows = [_skill_row(row["name"], row["root_kind"],
                       plugin=row["ref"].split(":")[1] if row["root_kind"] == "plugin" else None)
            for row in data["rows"]]
    inv = _inv(host=data["host"], project={"frontend": data["frontend"],
               "intel_index_present": False, "db": False},
               existing={"exists": True, "values": live}, skills=rows,
               extra_accepted=tuple(f"agent_skills.{agent}" for agent in data["agent_skills"]))
    inv["skill_seed"] = _table_seed()
    inv["skill_classifiable"] = []
    plan = _plan_with_affinity(inv)
    diff = {row["key"]: row for row in apply_mod.diff_entries(plan, live, inv)
            if row["key"].startswith("agent_skills.")}
    return data, diff, plan


class TestLensProposalTracer(unittest.TestCase):
    def test_ai_kit_wiring_adds_no_role_item(self):
        data, diff, plan = _ai_kit_fixture_diff()
        brief = data["agent_skills"]["gsd-executor"][1]
        for agent, items in data["agent_skills"].items():
            with self.subTest(agent=agent):
                row = diff[f"agent_skills.{agent}"]
                self.assertEqual(row["to"][:len(items)], items)
                if brief in items:
                    self.assertEqual(row, {"key": f"agent_skills.{agent}", "kind": "keep",
                                           "from": items, "to": items})
                else:
                    allowed = {name for family in _shipped_affinity()["families"]
                               if agent in family["agents"] for name in family["skills"]}
                    self.assertEqual([skill_wiring.ref_name(ref) for ref in row["to"][len(items):]
                                      if skill_wiring.ref_name(ref) not in allowed], [])
        for entry in plan["entries"]:
            if entry["key"].startswith("agent_skills."):
                for part in entry["why"].split("; "):
                    if part.startswith("role "):
                        self.assertTrue(part.endswith("(kept)"))

    def test_ai_kit_lens_proposal_is_empty(self):
        with open(LENS_FIXTURE, encoding="utf-8") as handle:
            data = json.load(handle)
        proposal = _lens(data["rows"], data["agent_skills"], _table_seed(),
                         skill_wiring.LensGate(data["host"], data["frontend"]))
        self.assertEqual(proposal.adds, [])
        self.assertEqual(sorted(row["agent"] for row in proposal.kept),
                         ["gsd-code-reviewer", "gsd-ui-auditor", "gsd-ui-checker",
                          "gsd-ui-researcher"])
        self.assertEqual(proposal.notes, [{"kind": "lens_note", "key": "impeccable",
                         "text": skill_wiring.NO_UI_TEXT.format(name="impeccable")}] + [
            {"kind": "lens_note", "key": f"agent_skills.{agent}",
             "text": skill_wiring.KEPT_UI_TEXT.format(name="impeccable", agent=agent)}
            for agent in ("gsd-ui-researcher", "gsd-ui-checker", "gsd-ui-auditor")])

    def test_fixture_tracks_the_role_table(self):
        with open(LENS_FIXTURE, encoding="utf-8") as handle:
            rows = json.load(handle)["rows"]
        seed = {row["name"]: row["role"] for row in _table_seed()}
        fixture = {row["name"]: row["role"] for row in rows}
        for name, role in seed.items():
            if role in ("review_lens", "edit_lens", "ui_lens"):
                self.assertEqual(fixture.get(name), role)
        for name, role in fixture.items():
            if name in seed:
                self.assertEqual(role, seed[name])

    def test_ui_project_proposes_impeccable(self):
        rows = [_wrow("impeccable", "ui_lens")]
        proposal = _lens(rows, {}, _table_seed(),
                         skill_wiring.LensGate("claude", True))
        self.assertEqual([row["agent"] for row in proposal.adds],
                         ["gsd-ui-researcher", "gsd-ui-checker", "gsd-ui-auditor"])
        proposal = _lens(rows, {}, _table_seed(),
                         skill_wiring.LensGate("claude", False))
        self.assertEqual(proposal.adds, [])
        self.assertEqual(proposal.notes, [{"kind": "lens_note", "key": "impeccable",
                         "text": skill_wiring.NO_UI_TEXT.format(name="impeccable")}])


def _lens(rows, agent_skills, seed, gate):
    """The lens proposal over a fresh role assignment, built the way recommend builds it."""
    pickable, _notes = skill_wiring.eligible_names(rows, gate)
    base = skill_wiring.role_assignments(rows, agent_skills, skill_wiring.RoleInputs(
        seed, gate.runtime, frozenset(), pickable))
    return skill_wiring.lens_proposal(rows, base, gate)


class TestLensGates(unittest.TestCase):
    def test_plugin_skill_on_a_runtime_without_plugins_is_not_proposed(self):
        proposal = _lens(
            [REVIEW_PLUGIN], {}, ROLE_SEED, skill_wiring.LensGate("codex", False))
        self.assertEqual(proposal.adds, [])
        self.assertEqual(proposal.notes, [{"kind": "lens_note", "key": "ponytail-review",
            "text": "ponytail-review: a plugin skill; not proposed: "
                    "plugin skills load on claude only (unverified on codex)"}])
        proposal = _lens(
            [REVIEW_PLUGIN], {}, ROLE_SEED, skill_wiring.LensGate("claude", False))
        self.assertIn(_add("gsd-code-reviewer", REVIEW_PLUGIN), proposal.adds)

    def test_blocked_plugin_falls_back_to_a_loadable_lens(self):
        proposal = _lens(
            [REVIEW_PLUGIN, _wrow("naming-analyzer", "review_lens")], {}, ROLE_SEED,
            skill_wiring.LensGate("codex", False))
        self.assertEqual(proposal.adds, [{"agent": "gsd-code-reviewer", "skill": "naming-analyzer",
            "role": "review_lens", "ref": "global:naming-analyzer", "root_kind": "global"}])

    def test_impeccable_needs_ui_whatever_its_role(self):
        rows = [_wrow("impeccable", "review_lens")]
        proposal = _lens(rows, {}, ROLE_SEED,
                         skill_wiring.LensGate("claude", False))
        self.assertEqual(proposal.adds, [])
        self.assertEqual(proposal.notes, [{"kind": "lens_note", "key": "impeccable",
            "text": skill_wiring.NO_UI_TEXT.format(name="impeccable")}])
        proposal = _lens(rows, {}, ROLE_SEED,
                         skill_wiring.LensGate("claude", True))
        self.assertIn(_add("gsd-code-reviewer", rows[0]), proposal.adds)

    def test_the_proposal_is_the_review_and_ui_slice(self):
        proposal = _lens(
            [REVIEW_PLUGIN, EDIT_PLUGIN, _wrow("impeccable", "ui_lens")], {}, ROLE_SEED,
            skill_wiring.LensGate("claude", True))
        self.assertEqual({row["role"] for row in proposal.adds}, {"review_lens", "ui_lens"})

    def test_plan_skips_plugin_adds_when_the_config_runtime_differs(self):
        live = {"runtime": "codex"}
        inv = _inv(host="claude", existing={"exists": True, "values": live}, skills=[
            _skill_row("ponytail", "plugin", plugin="ponytail"),
            _skill_row("ponytail-review", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        plan = _plan_with_affinity(inv)
        for entry in plan["entries"]:
            if entry["key"].startswith("agent_skills.") and entry["op"] == "set":
                self.assertTrue(entry["value"])
                self.assertNotIn("ponytail", entry["value"])
                self.assertNotIn("ponytail-review", entry["value"])
        self.assertIn({"kind": "lens_note", "key": "ponytail",
            "text": "ponytail: a plugin skill; not proposed: "
                    "plugin skills load on claude only (unverified on codex)"}, plan["notes"])

    def test_plan_proposes_impeccable_only_for_ui(self):
        for frontend in (True, False):
            with self.subTest(frontend=frontend):
                inv = _inv(host="claude", project={"frontend": frontend,
                    "intel_index_present": False, "db": False},
                    skills=[_skill_row("impeccable", "global", description="UI design lens")])
                inv["skill_seed"] = ROLE_SEED
                plan = _plan_with_affinity(inv)
                if frontend:
                    self.assertEqual(entry_map(plan)["agent_skills.gsd-ui-researcher"]["value"][0],
                                     "impeccable")
                else:
                    for entry in plan["entries"]:
                        if entry["key"].startswith("agent_skills."):
                            self.assertNotIn("impeccable", entry["value"])
                    self.assertIn({"kind": "lens_note", "key": "impeccable",
                        "text": skill_wiring.NO_UI_TEXT.format(name="impeccable")}, plan["notes"])
                    self.assertFalse(any(note["kind"] == "skill_proposal"
                                         and note["key"] == "impeccable" for note in plan["notes"]))

    def test_blocked_family_prefix_keeps_a_later_eligible_skill(self):
        inv = _inv(host="claude", project={"frontend": True, "intel_index_present": False,
            "db": False}, existing={"exists": True, "values": {"runtime": "codex"}}, skills=[
            _skill_row("ponytail-review", "plugin", plugin="ponytail"),
            _skill_row("ponytail-audit", "plugin", plugin="ponytail"),
            _skill_row("react-dev", "global")])
        inv["skill_seed"] = ROLE_SEED
        entries = entry_map(_plan_with_affinity(inv, rigor="mvp"))
        value = entries["agent_skills.gsd-ui-auditor"]["value"]
        self.assertIn("react-dev", value)
        self.assertNotIn("ponytail-review", value)
        self.assertNotIn("ponytail-audit", value)

    def test_user_default_runtime_does_not_gate(self):
        inv = _inv(host="claude", skills=[_skill_row("ponytail", "plugin", plugin="ponytail")])
        inv["global_defaults"] = {**(inv.get("global_defaults") or {}),
                                  "values": {"runtime": "codex"}}
        inv["skill_seed"] = ROLE_SEED
        plan = _plan_with_affinity(inv)
        self.assertEqual(entry_map(plan)["agent_skills.gsd-plan-checker"]["value"], ["ponytail"])
        self.assertFalse(any(note["kind"] == "lens_note" for note in plan["notes"]))

    def test_kept_ui_lens_on_a_non_ui_project_is_never_removed(self):
        live = {"agent_skills": {"gsd-ui-auditor": ["global:impeccable"]}}
        inv = _inv(host="claude", project={"frontend": False, "intel_index_present": False,
            "db": False}, existing={"exists": True, "values": live}, skills=[
            _skill_row("impeccable", "global"),
            _skill_row("ponytail-review", "plugin", plugin="ponytail"),
            _skill_row("ponytail-audit", "plugin", plugin="ponytail")])
        inv["skill_seed"] = ROLE_SEED
        plan = _plan_with_affinity(inv)
        self.assertIn({"kind": "lens_note", "key": "agent_skills.gsd-ui-auditor",
            "text": skill_wiring.KEPT_UI_TEXT.format(name="impeccable", agent="gsd-ui-auditor")},
            plan["notes"])
        row = next(row for row in apply_mod.diff_entries(plan, live, inv)
                   if row["key"] == "agent_skills.gsd-ui-auditor")
        self.assertEqual(row["to"][0], "global:impeccable")
        self.assertEqual(row["to"].count("global:impeccable"), 1)
        self.assertTrue(all(item in ("global:ponytail:ponytail-review",
                                     "global:ponytail:ponytail-audit") for item in row["to"][1:]))


if __name__ == "__main__":
    unittest.main()
