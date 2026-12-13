"""Layered `[hooks]` settings (Phase 49 D-01..D-04). Scratch HOME and XDG only.

A project file is untrusted data: these tests never execute anything it names.
"""

import importlib.util
import os
import shutil
import stat
import tempfile
import unittest
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hook_settings = _load(
    "hook_settings_under_test", os.path.join(_REPO, "tools", "hooks", "hook_settings.py")
)
setup = _load("setup_hook_settings", os.path.join(_REPO, "tools", "setup.py"))

# The same absolute, relative, empty and whitespace XDG cases as test_config_dir_parity.
_PATH_CASES = (
    ({"XDG_CONFIG_HOME": "/abs/xdg", "HOME": "/srv/u"}, "/abs/xdg/ai-kit/config.toml"),
    ({"XDG_CONFIG_HOME": " /abs/xdg ", "HOME": "/srv/u"}, "/abs/xdg/ai-kit/config.toml"),
    ({"XDG_CONFIG_HOME": "rel/xdg", "HOME": "/srv/u"}, "/srv/u/.config/ai-kit/config.toml"),
    ({"XDG_CONFIG_HOME": "", "HOME": "/srv/u"}, "/srv/u/.config/ai-kit/config.toml"),
    ({"XDG_CONFIG_HOME": "   ", "HOME": "/srv/u"}, "/srv/u/.config/ai-kit/config.toml"),
    ({"HOME": "/srv/u"}, "/srv/u/.config/ai-kit/config.toml"),
    ({"HOME": "rel-home"}, ""),
    ({}, ""),
)


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _read(path, binary=False):
    mode, encoding = ("rb", None) if binary else ("r", "utf-8")
    with open(path, mode, encoding=encoding) as handle:
        return handle.read()


class TestHookSettingsPaths(unittest.TestCase):
    def test_user_path_matches_the_xdg_rule(self):
        with mock.patch("os.path.expanduser", side_effect=AssertionError("ambient home")):
            for env, expected in _PATH_CASES:
                self.assertEqual(hook_settings.user_config_path(env), expected, env)


class TestHookSettingsRead(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.home = os.path.join(self.root, "home")
        self.xdg = os.path.join(self.root, "xdg")
        self.data = os.path.join(self.root, "data")
        self.cwd = os.path.join(self.root, "project")
        os.makedirs(self.cwd)
        self.env = {"HOME": self.home, "XDG_CONFIG_HOME": self.xdg, "XDG_DATA_HOME": self.data}

    def test_missing_files_use_builtin_defaults(self):
        self.assertTrue(hook_settings.enabled("session-briefing", cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.enabled("precompact", cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.enabled("guard", cwd=self.cwd, env=self.env))
        self.assertTrue(hook_settings.enabled("unknown-hook", cwd=self.cwd, env=self.env))
        self.assertFalse(
            hook_settings.enabled("unknown-hook", default=False, cwd=self.cwd, env=self.env)
        )

    def test_absent_project_cwd_keeps_personal_switches(self):
        _write(
            hook_settings.user_config_path(self.env),
            "[hooks.enabled]\nsession-briefing = false\nprecompact = true\n",
        )
        self.assertFalse(hook_settings.enabled("session-briefing", cwd=os.devnull, env=self.env))
        self.assertTrue(hook_settings.enabled("precompact", cwd=os.devnull, env=self.env))

    def test_project_overrides_user_per_key(self):
        _write(
            hook_settings.user_config_path(self.env),
            "[hooks.enabled]\nsession-briefing = false\nprecompact = true\n"
            '# kept\n[lanes]\nstrategy = "global-merge"\n',
        )
        _write(hook_settings.project_config_path(self.cwd), "[hooks.enabled]\nprecompact = false\n")
        self.assertFalse(hook_settings.enabled("session-briefing", cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.enabled("precompact", cwd=self.cwd, env=self.env))
        self.assertTrue(hook_settings.enabled("tool-advisor", cwd=self.cwd, env=self.env))

    def test_malformed_toml_falls_open_and_does_not_write(self):
        user = hook_settings.user_config_path(self.env)
        _write(user, "[hooks\n")
        before = _read(user, binary=True)
        self.assertTrue(hook_settings.enabled("session-briefing", cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.enabled("decision-probe", cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.write_enabled(user, "precompact", True))
        self.assertEqual(_read(user, binary=True), before)

    def test_invalid_utf8_and_malformed_layers_use_defaults(self):
        user = hook_settings.user_config_path(self.env)
        _write(user, '[hooks.enabled]\nsession-briefing = false\nprecompact = true\n')
        project = hook_settings.project_config_path(self.cwd)
        _write(project, '[broken\n')
        self.assertTrue(hook_settings.enabled('session-briefing', cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.enabled('precompact', cwd=self.cwd, env=self.env))
        with open(user, 'wb') as handle:
            handle.write(b'\xff')
        self.assertFalse(hook_settings.write_enabled(user, 'precompact', True))
        self.assertEqual(_read(user, binary=True), b'\xff')

    def test_aikit_directory_symlink_outside_project_is_ignored(self):
        outside = os.path.join(self.root, 'outside', '.aikit')
        _write(os.path.join(outside, 'config.toml'), '[hooks.enabled]\nprecompact = true\n')
        os.symlink(outside, os.path.join(self.cwd, '.aikit'))
        project = hook_settings.project_config_path(self.cwd)
        self.assertFalse(hook_settings.project_config_trusted(project))
        self.assertFalse(hook_settings.write_enabled(project, 'precompact', False))
        self.assertFalse(hook_settings.enabled('precompact', cwd=self.cwd, env=self.env))

    def test_symlink_escaping_aikit_is_ignored(self):
        outside = os.path.join(self.root, "outside.toml")
        _write(outside, "[hooks.enabled]\nsession-briefing = false\nprecompact = true\n")
        link = hook_settings.project_config_path(self.cwd)
        os.makedirs(os.path.dirname(link))
        os.symlink(outside, link)
        self.assertFalse(hook_settings.project_config_trusted(link))
        self.assertTrue(hook_settings.enabled("session-briefing", cwd=self.cwd, env=self.env))
        self.assertFalse(hook_settings.enabled("precompact", cwd=self.cwd, env=self.env))
        self.assertEqual(
            _read(outside), "[hooks.enabled]\nsession-briefing = false\nprecompact = true\n"
        )

    def test_unknown_keys_and_non_bools_are_ignored(self):
        _write(
            hook_settings.project_config_path(self.cwd),
            '[hooks.enabled]\nprecompact = "yes"\nextra = true\n[hooks]\nagentless = ["git"]\n',
        )
        self.assertFalse(hook_settings.enabled("precompact", cwd=self.cwd, env=self.env))

    def test_write_preserves_other_keys_and_a_reread_sees_it(self):
        project = hook_settings.project_config_path(self.cwd)
        _write(
            project,
            '# note\n[lanes]\nstrategy = "local-only"\n\n'
            "[hooks.enabled]\nsession-briefing = true\n",
        )
        self.assertTrue(hook_settings.write_enabled(project, "precompact", True))
        text = _read(project)
        self.assertIn("# note\n", text)
        self.assertIn('strategy = "local-only"\n', text)
        self.assertIn("session-briefing = true\n", text)
        self.assertTrue(hook_settings.enabled("precompact", cwd=self.cwd, env=self.env))
        mode = stat.S_IMODE(os.stat(project).st_mode)
        self.assertTrue(
            hook_settings.write_enabled(hook_settings.user_config_path(self.env), "guard", False)
        )
        fresh = hook_settings.user_config_path(self.env)
        self.assertEqual(stat.S_IMODE(os.stat(fresh).st_mode) & 0o077, 0)
        self.assertEqual(stat.S_IMODE(os.stat(project).st_mode), mode)

    def test_dotted_and_inline_hooks_are_not_rewritten(self):
        for text in (
            "[hooks]\nenabled.precompact = true\n",
            '[hooks]\nhooks.enabled.precompact = true\n',
            "[hooks]\nenabled = { precompact = true }\n",
        ):
            project = hook_settings.project_config_path(self.cwd)
            _write(project, text)
            before = _read(project, binary=True)
            self.assertFalse(hook_settings.write_enabled(project, "precompact", False))
            self.assertEqual(_read(project, binary=True), before)


class TestHookToggleLeavesHostBytes(unittest.TestCase):
    def test_personal_opt_in_with_project_config(self):
        with tempfile.TemporaryDirectory() as root:
            home = os.path.join(root, 'home')
            project = os.path.join(root, 'project')
            os.makedirs(project)
            env = {'HOME': home, 'XDG_CONFIG_HOME': os.path.join(root, 'xdg')}
            paths = setup.resolve_paths(env)
            project_config = hook_settings.project_config_path(project)
            _write(project_config, '[hooks.enabled]\nprecompact = false\ndecision-probe = false\n')
            old = os.getcwd()
            try:
                os.chdir(project)
                for hook_id in ('precompact', 'decision-probe'):
                    self.assertTrue(setup._toggle_hook_setting(paths, hook_id, True, False))
                    self.assertTrue(hook_settings.enabled(hook_id, cwd=project, env=env))
                    self.assertTrue(hook_settings.enabled(hook_id, cwd=root, env=env))
            finally:
                os.chdir(old)

    def test_project_cannot_preselect_personal_opt_in(self):
        with tempfile.TemporaryDirectory() as root:
            home = os.path.join(root, 'home')
            os.makedirs(os.path.join(home, '.claude'))
            project = os.path.join(root, 'project')
            _write(hook_settings.project_config_path(project),
                   '[hooks.enabled]\nprecompact = true\ndecision-probe = true\n')
            paths = setup.resolve_paths(
                {'HOME': home, 'XDG_CONFIG_HOME': os.path.join(root, 'xdg')})
            old = os.getcwd()
            try:
                os.chdir(project)
                items, _ = setup._hook_selection_items(paths)
            finally:
                os.chdir(old)
            selected = {name: on for _, name, on in items}
            self.assertFalse(selected['precompact'])
            self.assertFalse(selected['decision-probe'])

    def test_status_reports_guard_capability_without_claiming_live_enforcement(self):
        import contextlib
        import io

        with tempfile.TemporaryDirectory() as root:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                setup.cmd_hooks_status({'HOME': root, 'XDG_CONFIG_HOME': root})
            text = out.getvalue()
            self.assertIn('guard', text)
            self.assertIn('documented-only', text)
            self.assertIn('fallback to advice', text)

    def test_toggle_leaves_claude_and_cursor_byte_identical(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        home = os.path.join(root, "home")
        xdg = os.path.join(root, "xdg")
        data = os.path.join(root, "data")
        os.makedirs(os.path.join(home, ".claude"))
        os.makedirs(os.path.join(home, ".cursor"))
        claude = os.path.join(home, ".claude", "settings.json")
        cursor = os.path.join(home, ".cursor", "hooks.json")
        claude_bytes = b'{"hooks":{"SessionStart":[{"command":"echo claude"}]}}\n'
        cursor_bytes = b'{"hooks":{"sessionStart":[{"command":"echo cursor"}]}}\n'
        with open(claude, "wb") as handle:
            handle.write(claude_bytes)
        with open(cursor, "wb") as handle:
            handle.write(cursor_bytes)
        env = {
            "HOME": home,
            "XDG_CONFIG_HOME": xdg,
            "XDG_DATA_HOME": data,
            "AI_KIT_DIR": os.path.join(root, "install"),
        }
        paths = setup.resolve_paths(env)
        project = os.path.join(root, "work")
        _write(os.path.join(project, ".aikit", "config.toml"), '[lanes]\nstrategy = "local-only"\n')
        self.assertTrue(setup.wire_hook_rows(
            paths, setup.hook_rows([("session-briefing", None)]), False, setup.new_counts()))
        claude_bytes = _read(claude, binary=True)
        cursor_bytes = _read(cursor, binary=True)
        before_project = os.getcwd()
        os.chdir(project)
        self.addCleanup(os.chdir, before_project)
        self.assertTrue(
            setup.apply_hook_selection(paths, {"session-briefing"}, False, setup.new_counts())
        )
        self.assertEqual(_read(claude, binary=True), claude_bytes)
        self.assertEqual(_read(cursor, binary=True), cursor_bytes)
        self.assertTrue(hook_settings.enabled("session-briefing", cwd=project, env=env))
        self.assertFalse(hook_settings.enabled("tool-advisor", cwd=project, env=env))
        user = hook_settings.user_config_path(env)
        self.assertFalse(os.path.exists(user))
        self.assertTrue(os.path.isfile(hook_settings.project_config_path(project)))


if __name__ == "__main__":
    unittest.main()
