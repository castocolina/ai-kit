import contextlib
import importlib.util
import io
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

_TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tools"))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)
import claude_host
import common_config
import config_doctor_checks
import cursor_quota


def load_module():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "tools", "setup.py")
    spec = importlib.util.spec_from_file_location("setup", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


setup = load_module()

try:
    import textual  # noqa: F401
    HAVE_TEXTUAL = True
except ImportError:
    HAVE_TEXTUAL = False


def _import_wizard_app():
    """Import the SAME wizard_app module object setup.launch_wizard imports.

    launch_wizard puts tools/ on sys.path and does ``import wizard_app`` (bare),
    so patching ``tools.wizard_app`` would patch a different module object and the
    real Textual TUI would launch (and hang). Importing the bare name here returns
    exactly the module launch_wizard will reuse from sys.modules."""
    tools_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import wizard_app  # pylint: disable=import-outside-toplevel
    return wizard_app

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "fixtures")

# The preview renders run the status line's git probe, which caches under
# ${XDG_CACHE_HOME:-~/.cache}/ai-kit; keep that out of the caller's real HOME.
_CACHE_HOME = tempfile.TemporaryDirectory()
_CACHE_ENV = mock.patch.dict(os.environ, {"XDG_CACHE_HOME": _CACHE_HOME.name})


def setUpModule():
    _CACHE_ENV.start()


def tearDownModule():
    _CACHE_ENV.stop()
    _CACHE_HOME.cleanup()
SAMPLE_INPUT = os.path.join(FIXTURE_DIR, "sample-input.json")
SAMPLE_INPUT_CURSOR = os.path.join(FIXTURE_DIR, "sample-input-cursor.json")
SAMPLE_RECIPE = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "tools", "claude-statusline.toml.sample")


def _claude_segments():
    """The Claude host's built-in segment defaults, sourced from
    ``claude_host.HOST.config`` — setup.py keeps no copied defaults table
    (ruling Q2), so tests read the same lazily-resolved spec the wizard uses."""
    return dict(claude_host.HOST.config.default_segments)


def _claude_layout():
    """The Claude host's default layout in setup's line-dict shape."""
    return [{"min_rows": ln.min_rows, "segments": list(ln.segments)}
            for ln in claude_host.HOST.config.default_layout]
EDITED_RECIPE = os.path.join(FIXTURE_DIR, "statusline-edited.toml")


class TestFixture(unittest.TestCase):
    def test_sample_input_is_valid_json_with_required_keys(self):
        with open(SAMPLE_INPUT) as f:
            raw = json.load(f)
        for key in ("model", "workspace", "cost", "context_window"):
            self.assertIn(key, raw)
        self.assertIn("display_name", raw["model"])
        self.assertIn("used_percentage", raw["context_window"])


class TestTomlRead(unittest.TestCase):
    def test_read_toml_missing_returns_empty(self):
        self.assertEqual(setup.read_toml("/no/such/file.toml"), {})

    def test_read_toml_malformed_returns_empty(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write("this is = = not toml\n")
            path = f.name
        self.addCleanup(os.unlink, path)
        self.assertEqual(setup.read_toml(path), {})

    def test_current_segments_defaults_on_noop_recipe(self):
        # The shipped sample is all-commented (a no-op) -> pure defaults.
        seg = setup.current_segments(SAMPLE_RECIPE)
        self.assertTrue(seg["path"])
        self.assertFalse(seg["alt_cost"])             # alt_cost OFF by default
        self.assertFalse(seg["alt_term_dimensions"])  # dimensions OFF by default
        self.assertEqual(set(seg), set(_claude_segments()))

    def test_current_segments_merges_file_override(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write("[segments]\nalt_cost = true\nalt_process_memory = false\n")
            path = f.name
        self.addCleanup(os.unlink, path)
        seg = setup.current_segments(path)
        self.assertTrue(seg["alt_cost"])
        self.assertFalse(seg["alt_process_memory"])
        self.assertTrue(seg["path"])         # untouched default survives

    def test_current_layout_default_on_noop_recipe(self):
        layout = setup.current_layout(SAMPLE_RECIPE)
        self.assertEqual([r["segments"] for r in layout],
                         [["path", "git_branch", "alt_git_worktree", "git_dirty"],
                          ["model", "effort", "context", "todo"],
                          ["render_time", "slowest", "alt_term_dimensions",
                           "alt_time_ago", "alt_time_clock", "lines", "alt_cost",
                           "alt_time_session", "alt_time_api", "chat_size",
                           "alt_process_memory",
                           "alt_h_rate_limit", "alt_w_rate_limit"]])

    def test_layout_defaults_match_status_line(self):
        # Drift guard: setup's resolved default layout (what the wizard starts
        # from on a no-op recipe) must mirror the canonical LAYOUT in
        # tools/claude_host.py (the renderer's source of truth), so the
        # wizard's default layout can never silently diverge — e.g. dropping
        # the worktree segment from the identity row (the T4.2 regression).
        expected = [{"min_rows": ln.min_rows, "segments": list(ln.segments)}
                    for ln in claude_host.LAYOUT]
        self.assertEqual(setup.current_layout(SAMPLE_RECIPE), expected)

    def test_current_layout_file_replaces_all(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write('[[line]]\nmin_rows = 0\nsegments = ["path", "context"]\n')
            path = f.name
        self.addCleanup(os.unlink, path)
        layout = setup.current_layout(path)
        self.assertEqual(layout, [{"min_rows": 0, "segments": ["path", "context"]}])

    def test_segment_defaults_match_recipe_drift(self):
        # Drift guard: every [segments] key commented in the recipe must exist in
        # the host's default segment table with the same default bool.
        import re as _re
        defaults = _claude_segments()
        with open(SAMPLE_RECIPE) as f:
            text = f.read()
        in_seg = False
        for line in text.splitlines():
            if line.strip().startswith("# [segments]"):
                in_seg = True
                continue
            if in_seg and _re.match(r"#\s*\[", line):   # next section header
                break
            m = _re.match(r"#\s*(\w+)\s*=\s*(true|false)\b", line)
            if in_seg and m:
                key, val = m.group(1), m.group(2) == "true"
                self.assertIn(key, defaults)
                self.assertEqual(defaults[key], val,
                                 f"{key} default drifted from recipe")


class TestRenderPreview(unittest.TestCase):
    def _status_line(self):
        return os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "tools", "claude-status-line.py")

    def test_preview_renders_and_reflects_toggle_off(self):
        seg = dict(_claude_segments())
        with open(SAMPLE_INPUT) as f:
            sample_json = f.read()
        on = setup.render_preview(self._status_line(), seg, sample_json, {})
        self.assertIn("Opus", on)            # model segment present by default
        seg["model"] = False
        off = setup.render_preview(self._status_line(), seg, sample_json, {})
        self.assertNotIn("Opus", off)        # toggling model off removes it

    def test_preview_passes_env_overrides_for_every_segment(self):
        # alt_cost is OFF by default; turning it on must surface the 🪙 marker.
        seg = dict(_claude_segments())
        seg["alt_cost"] = True
        with open(SAMPLE_INPUT) as f:
            sample_json = f.read()
        out = setup.render_preview(self._status_line(), seg, sample_json, {})
        self.assertIn("🪙", out)

    def test_preview_never_raises_on_renderer_error(self):
        # A bogus interpreter/path must degrade to an empty string, not crash.
        out = setup.render_preview("/no/such/claude-status-line.py",
                                   dict(_claude_segments()), "{}", {})
        self.assertEqual(out, "")

    def test_preview_layout_produces_different_output_no_leak(self):
        """render_preview with a reordered layout yields different output; no temp files leaked."""
        seg = dict(_claude_segments())
        with open(SAMPLE_INPUT) as f:
            sample_json = f.read()
        with open(SAMPLE_RECIPE, encoding="utf-8") as f:
            base_config = f.read()
        default_out = setup.render_preview(self._status_line(), seg, sample_json, {})
        # Reorder layout: swap segments so row 1 has model only (no path)
        reordered = [
            {"min_rows": 0, "segments": ["model"]},
            {"min_rows": 20, "segments": []},
        ]
        reorder_out = setup.render_preview(
            self._status_line(), seg, sample_json, {},
            layout=reordered, base_config=base_config,
        )
        self.assertNotEqual(default_out, reorder_out,
                            "layout reorder must change preview output")
        # No temp files leaked — nothing matching the prefix should exist in /tmp
        import glob as _glob  # pylint: disable=import-outside-toplevel
        leaked = _glob.glob("/tmp/ai_kit_preview_*.toml")
        self.assertEqual(leaked, [], f"temp file(s) leaked: {leaked}")


class TestPreviewFixture(unittest.TestCase):
    """Fixture-shape pin test (Task 3.3 / C.2 #7).

    Asserts that the checked-in sample-input.json fixture is rich enough for
    the real renderer to produce non-empty output that does NOT fall back to
    the "(preview unavailable)" sentinel.  This guards against fixture drift
    that would silently break the live-preview pane.
    """

    _STATUS_LINE = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "tools", "claude-status-line.py")
    _RECIPE = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "tools", "claude-statusline.toml.sample")

    def test_fixture_drives_renderer_without_unavailable(self):
        """sample-input.json must produce a real render (not empty / unavailable)."""
        with open(
            setup._sample_input_path("claude"), encoding="utf-8") as f:  # pylint: disable=protected-access
            sample = f.read()
        out = setup.render_preview(
            self._STATUS_LINE,
            setup.current_segments(self._RECIPE),
            sample,
            {},
        )
        self.assertTrue(out, "render_preview returned empty string — fixture may have drifted")
        self.assertNotIn("(preview unavailable)", out,
                         "render produced the unavailable sentinel — fixture may have drifted")


class TestEnginePreviewCols(unittest.TestCase):
    """The wizard's engine passes the preview width to the renderer env (D-11)."""

    def test_cols_reach_renderer_env_and_absent_cols_pass_empty_env(self):
        with tempfile.TemporaryDirectory() as home:
            engine = setup._engine_ns(setup.resolve_paths({"HOME": home}), "claude", "{}")
            with mock.patch.object(setup, "render_preview", return_value="x") as rec:
                engine.render_preview({"cost": True}, cols=72)
                engine.render_preview({"cost": True})
        self.assertEqual(rec.call_args_list[0].args[3],
                         {"STATUSLINE_COLS": "72", "STATUSLINE_LINES": "60"})
        self.assertEqual(rec.call_args_list[1].args[3], {})


class TestPatchSegments(unittest.TestCase):
    def test_uncomments_and_sets_single_key(self):
        text = ("# [segments]\n"
                "# path = true          # 📂 working directory\n"
                "# cost = false         # 🪙 session cost\n")
        out = setup.patch_segments(text, {"cost": True})
        self.assertIn("[segments]\n", out)              # header uncommented
        self.assertIn("cost = true", out)               # key flipped + live
        self.assertIn("# 🪙 session cost", out)          # trailing comment kept
        self.assertIn("# path = true", out)             # untouched key still commented

    def test_only_changed_key_touched(self):
        text = ("# [segments]\n"
                "# cost = false\n"
                "# memory = true\n")
        out = setup.patch_segments(text, {"cost": True})
        self.assertIn("cost = true", out)
        self.assertIn("# memory = true", out)           # memory untouched

    def test_set_false_writes_live_false(self):
        text = "# [segments]\n# memory = true\n"
        out = setup.patch_segments(text, {"memory": False})
        self.assertIn("memory = false", out)

    def test_appends_missing_key_with_note(self):
        text = "# [segments]\n# path = true\n"
        out = setup.patch_segments(text, {"alt_time_clock": False})
        self.assertIn("alt_time_clock = false", out)
        self.assertIn("⏰", out)                          # the clock note glyph

    def test_no_changes_returns_text_unchanged(self):
        text = "# [segments]\n# cost = false\n"
        self.assertEqual(setup.patch_segments(text, {}), text)

    def test_preserves_lines_outside_segments(self):
        text = ("# version = 1\n"
                "# [segments]\n# cost = false\n"
                "# [palette]\n# RED = \"31\"\n")
        out = setup.patch_segments(text, {"cost": True})
        self.assertIn("# version = 1\n", out)
        self.assertIn("# [palette]\n# RED = \"31\"\n", out)

    def test_result_parses_as_valid_toml(self):
        text = ("# [segments]\n"
                "# path = true\n# cost = false\n")
        out = setup.patch_segments(text, {"cost": True})
        import tomllib
        parsed = tomllib.loads(out)
        self.assertEqual(parsed["segments"]["cost"], True)


class TestPatchLayout(unittest.TestCase):
    LINES = [
        {"min_rows": 0, "segments": ["path", "branch"]},
        {"min_rows": 20, "segments": ["model", "clock"]},
    ]

    def test_writes_all_blocks_live(self):
        text = ("# [[line]]\n# min_rows = 0\n"
                '# segments = ["path", "branch", "dirty", "todo"]\n'
                "# [[line]]\n# min_rows = 20\n"
                '# segments = ["model", "clock"]\n')
        out = setup.patch_layout(text, self.LINES)
        import tomllib
        parsed = tomllib.loads(out)
        self.assertEqual([r["segments"] for r in parsed["line"]],
                         [["path", "branch"], ["model", "clock"]])
        self.assertEqual([r["min_rows"] for r in parsed["line"]], [0, 20])

    def test_preserves_surrounding_sections(self):
        text = ("# [segments]\n# cost = false\n"
                "# [[line]]\n# min_rows = 0\n# segments = [\"path\"]\n"
                "# [palette]\n# RED = \"31\"\n")
        out = setup.patch_layout(text, self.LINES)
        self.assertIn("# [segments]\n# cost = false\n", out)
        self.assertIn("# [palette]\n# RED = \"31\"\n", out)

    def test_roundtrip_parses(self):
        text = "# [[line]]\n# min_rows = 0\n# segments = [\"path\"]\n"
        out = setup.patch_layout(text, self.LINES)
        import tomllib
        tomllib.loads(out)          # must not raise

    def test_idempotent_no_accumulation(self):
        # Running patch_layout twice must produce byte-identical output (no ##
        # header lines or other material accumulates on re-runs).
        text = ("# [[line]]\n# min_rows = 0\n"
                '# segments = ["path", "branch", "dirty", "todo"]\n'
                "# [[line]]\n# min_rows = 20\n"
                '# segments = ["model", "clock"]\n')
        first = setup.patch_layout(text, self.LINES)
        second = setup.patch_layout(first, self.LINES)
        self.assertEqual(first, second)


class TestWritePreserving(unittest.TestCase):
    def _statusline_doctor(self):
        return os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "tools", "statusline-doctor.py")

    def test_writes_valid_toml_and_validates(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "claude-statusline.toml")
            ok = setup.write_toml_preserving(
                path, "[segments]\nalt_cost = true\n", self._statusline_doctor())
            self.assertTrue(ok)
            with open(path) as f:
                self.assertIn("alt_cost = true", f.read())

    def test_rejects_broken_output_and_reverts(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "claude-statusline.toml")
            with open(path, "w") as f:
                f.write("# good original\n")
            # An unknown segment key fails the doctor.
            ok = setup.write_toml_preserving(
                path, "[segments]\nbogus_key = true\n", self._statusline_doctor())
            self.assertFalse(ok)
            with open(path) as f:
                self.assertEqual(f.read(), "# good original\n")   # reverted

    def test_reject_surfaces_doctor_reason(self):
        # The doctor's actual complaint must reach stderr — a swallowed reason
        # left users unable to tell WHY the config was rejected.
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "claude-statusline.toml")
            with open(path, "w") as f:
                f.write("# good original\n")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                ok = setup.write_toml_preserving(
                    path, "[segments]\nbogus_key = true\n", self._statusline_doctor())
            self.assertFalse(ok)
            out = err.getvalue()
            self.assertIn("doctor rejected", out)
            self.assertIn("bogus_key", out)   # the specific offending key is shown


def _diff_lines(a, b):
    al, bl = a.splitlines(), b.splitlines()
    return [(i, x, y) for i, (x, y) in enumerate(zip(al, bl, strict=False)) if x != y] + \
           [("len", len(al), len(bl))] if len(al) != len(bl) else \
           [(i, x, y) for i, (x, y) in enumerate(zip(al, bl, strict=False)) if x != y]


class TestGoldenPreservation(unittest.TestCase):
    def test_one_segment_toggle_changes_only_that_line(self):
        with open(EDITED_RECIPE) as f:
            before = f.read()
        after = setup.patch_segments(before, {"cost": True})
        diffs = _diff_lines(before, after)
        self.assertEqual(len(diffs), 1, diffs)               # exactly one line changed
        _, old, new = diffs[0]
        assert isinstance(old, str) and isinstance(new, str)
        self.assertIn("cost = false", old)
        self.assertIn("cost = true", new)
        # palette / ramp / external / version / comment all intact
        for marker in ('RED = "38;5;196"', "hand-tuned brighter red",
                       "[ramp.context]", "[external]", "# version = 1",
                       "my own note"):
            self.assertIn(marker, after)

    def test_palette_and_ramp_blocks_byte_for_byte(self):
        with open(EDITED_RECIPE) as f:
            before = f.read()
        after = setup.patch_segments(before, {"memory": False})
        for block in ("[palette]\nRED = \"38;5;196\"      # hand-tuned brighter red\n"
                      "BLUE = \"38;5;33\"\n",
                      "[ramp.context]\n10 = \"WHITE\"\n50 = \"RED+bold\"\n"
                      "inf = \"MAGENTA_DARK+bold\"\n"):
            self.assertIn(block, after)


class TestExternalSeam(unittest.TestCase):
    def test_external_block_survives_segment_patch(self):
        with open(EDITED_RECIPE) as f:
            before = f.read()
        after = setup.patch_segments(before, {"cost": True})
        self.assertIn("[external]\nttl = 60\n"
                      'dir = "~/.config/ai-kit/segments"\n', after)

    def test_external_block_survives_layout_patch(self):
        with open(EDITED_RECIPE) as f:
            before = f.read()
        after = setup.patch_layout(before, [{"min_rows": 0, "segments": ["path"]}])
        self.assertIn("[external]\nttl = 60\n", after)


class TestDiscoverExampleSegments(unittest.TestCase):
    """T5.1: scan examples/segments/, parse the '# ai-kit-segment:' header for
    id=, and offer every example pre-checked (default ON)."""

    _HEADER = ("#!/usr/bin/env python3\n"
               "# ai-kit-segment: line=1 after=context id=system_memory ttl=10\n"
               "import sys\n")

    def _mk(self, body, name="system_memory"):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write(body)
        return d, p

    def test_parse_segment_header_extracts_fields(self):
        fields = setup._parse_segment_header(self._HEADER)
        self.assertEqual(fields["id"], "system_memory")
        self.assertEqual(fields["ttl"], "10")
        self.assertEqual(fields["after"], "context")

    def test_parse_segment_header_none_when_absent(self):
        self.assertIsNone(setup._parse_segment_header("#!/bin/sh\necho hi\n"))

    def test_parse_segment_header_mirrors_renderer_whitespace(self):
        # T5.5 (G5 M1): must accept EXACTLY the forms the renderer's _SEG_HEADER_RE
        # (^#\s*ai-kit-segment:\s*(.*?)\s*$) accepts — extra spaces after '#', no
        # space at all, and extra spaces after the colon — so setup and
        # claude-status-line.py never disagree on which files are valid providers.
        for hdr in ("#  ai-kit-segment: id=x ttl=5\n",
                    "#ai-kit-segment: id=x\n",
                    "# ai-kit-segment:   id=x\n"):
            fields = setup._parse_segment_header(hdr)
            self.assertIsNotNone(fields, hdr)
            self.assertEqual(fields["id"], "x", hdr)
        # ...and REJECTS a leading-indented marker, exactly as the renderer does
        # (the marker sits at column 0) — no inverted installer/renderer drift.
        self.assertIsNone(setup._parse_segment_header("   # ai-kit-segment: id=x\n"))

    def test_seg_header_regex_literal_matches_renderer(self):
        # C3a (C3 review M1): drift guard — setup and claude-status-line.py cannot import
        # each other (hyphenated filename), so the `# ai-kit-segment:` matcher is
        # duplicated. Pin the two compiled-pattern LITERALS byte-identical so a
        # future edit to one regex can't silently diverge installer from renderer
        # (the behavioral test above only checks fixed example strings).
        sl_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                               "tools", "claude-status-line.py")
        spec = importlib.util.spec_from_file_location("status_line_hdr_drift", sl_path)
        assert spec is not None and spec.loader is not None
        sl = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = sl       # register so @dataclass can resolve cls.__module__
        spec.loader.exec_module(sl)
        self.assertEqual(setup._SEG_HEADER_RE.pattern, common_config.SEG_HEADER_RE.pattern)

    def test_discover_finds_system_memory_pre_checked(self):
        d, _ = self._mk(self._HEADER)
        found = setup.discover_example_segments(d)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["id"], "system_memory")
        self.assertTrue(found[0]["default_on"])           # offered pre-checked

    def test_discover_skips_files_without_marker(self):
        d, _ = self._mk("#!/bin/sh\necho plain\n", name="plain")
        self.assertEqual(setup.discover_example_segments(d), [])

    def test_discover_missing_dir_is_empty(self):
        self.assertEqual(
            setup.discover_example_segments("/no/such/dir/xyz"), [])

    def test_discover_real_examples_dir(self):
        # Integration: the shipped examples/segments/ must expose system_memory.
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        found = setup.discover_example_segments(
            os.path.join(repo, "examples", "segments"))
        self.assertIn("system_memory", {e["id"] for e in found})

    def test_discover_surfaces_ui_metadata_with_fallbacks(self):
        full = ("#!/usr/bin/env python3\n"
                "# ai-kit-segment: id=full line=1 icon=💻 name=Full "
                "description=desc sample=9G\n")
        d, _ = self._mk(full)
        e = setup.discover_example_segments(d)[0]
        self.assertEqual(e["name"], "Full")
        self.assertEqual(e["description"], "desc")
        self.assertEqual(e["icon"], "💻")
        self.assertEqual(e["sample"], "9G")
        self.assertEqual(e["line"], 1)

    def test_discover_applies_fallbacks_for_id_only(self):
        d, _ = self._mk("# ai-kit-segment: id=bare\n")
        e = setup.discover_example_segments(d)[0]
        self.assertEqual(e["name"], "bare")          # id-as-name
        self.assertEqual(e["description"], "")       # blank
        self.assertEqual(e["icon"], setup.DEFAULT_SEGMENT_ICON)
        self.assertEqual(e["line"], len(_claude_layout()) - 1)  # last line

    def test_parse_quoted_values(self):
        """T0.1: quoted values with spaces parse to the full phrase."""
        hdr = ('# ai-kit-segment: id=system_memory name="System memory" '
               'description="System available RAM" sample="12.0 GiB free" '
               'icon=💻 line=1 after=context ttl=10\n')
        fields = setup._parse_segment_header(hdr)
        self.assertEqual(fields["name"], "System memory")
        self.assertEqual(fields["description"], "System available RAM")
        self.assertEqual(fields["sample"], "12.0 GiB free")
        # Unquoted tokens still parse correctly
        self.assertEqual(fields["id"], "system_memory")
        self.assertEqual(fields["line"], "1")
        self.assertEqual(fields["ttl"], "10")

    def test_parse_quoted_value_with_apostrophe(self):
        """T0.2: values with apostrophe/punctuation inside double quotes."""
        hdr = "# ai-kit-segment: id=x description=\"don't panic\" sample=ok\n"
        fields = setup._parse_segment_header(hdr)
        self.assertEqual(fields["description"], "don't panic")
        self.assertEqual(fields["sample"], "ok")

    def test_parse_id_only_header_unchanged(self):
        """T0.3: bare id-only header still parses (regression guard)."""
        hdr = "# ai-kit-segment: id=foo\n"
        fields = setup._parse_segment_header(hdr)
        self.assertEqual(fields, {"id": "foo"})

    def test_discover_real_examples_surfaces_quoted_description(self):
        """T0.5: shipped system_memory header uses quoted values; discover returns
        the real-space strings (not underscore-escaped)."""
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        found = setup.discover_example_segments(
            os.path.join(repo, "examples", "segments"))
        sm = next((e for e in found if e["id"] == "system_memory"), None)
        self.assertIsNotNone(sm, "system_memory not found in examples/segments/")
        assert sm is not None
        self.assertEqual(sm["name"], "System memory")
        self.assertEqual(sm["description"], "System available RAM")
        self.assertEqual(sm["sample"], "12.0 GiB free")


class TestSelfDescribingHeader(unittest.TestCase):
    def test_parses_optional_ui_keys(self):
        text = ("#!/usr/bin/env python3\n"
                "# ai-kit-segment: id=demo line=2 icon=💻 name=DemoSeg "
                "description=shows_a_demo sample=42units\n")
        f = setup._parse_segment_header(text)
        self.assertEqual(f["id"], "demo")
        self.assertEqual(f["icon"], "💻")
        self.assertEqual(f["name"], "DemoSeg")
        self.assertEqual(f["description"], "shows_a_demo")
        self.assertEqual(f["sample"], "42units")

    def test_id_only_header_has_no_ui_keys(self):
        f = setup._parse_segment_header("# ai-kit-segment: id=bare\n")
        self.assertEqual(f["id"], "bare")
        self.assertNotIn("name", f)
        self.assertNotIn("description", f)


class TestInstallExampleSegments(unittest.TestCase):
    """T5.2: copy chosen examples into the XDG-aware segments dir, chmod +x,
    enable segments.<id>, idempotent."""

    _BODY = ("#!/usr/bin/env python3\n"
             "# ai-kit-segment: line=1 after=context id=system_memory ttl=10\n"
             "print('hi')\n")

    def setUp(self):
        self.src_dir = tempfile.mkdtemp()
        self.cfg_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.src_dir, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.cfg_dir, ignore_errors=True)
        src = os.path.join(self.src_dir, "system_memory")
        with open(src, "w") as f:
            f.write(self._BODY)
        self.examples = [{"id": "system_memory", "filename": "system_memory",
                          "name": "system_memory", "path": src, "default_on": True}]

    def _dest(self):
        return os.path.join(self.cfg_dir, "segments", "system_memory")

    def test_install_copies_chmods_and_enables(self):
        seg = {}
        ids = setup.install_example_segments(self.examples, self.cfg_dir, seg)
        self.assertEqual(ids, ["system_memory"])
        self.assertTrue(os.path.isfile(self._dest()))
        self.assertTrue(os.access(self._dest(), os.X_OK))     # executable
        with open(self._dest()) as f:
            self.assertEqual(f.read(), self._BODY)            # content copied
        self.assertTrue(seg["system_memory"])                 # toggle flipped on

    def test_install_is_idempotent(self):
        setup.install_example_segments(self.examples, self.cfg_dir, {})
        setup.install_example_segments(self.examples, self.cfg_dir, {})
        seg_dir = os.path.join(self.cfg_dir, "segments")
        self.assertEqual(os.listdir(seg_dir), ["system_memory"])  # no duplicate
        self.assertTrue(os.access(self._dest(), os.X_OK))

    def test_install_refreshes_changed_file(self):
        # A stale copy already present is updated to the source bytes.
        os.makedirs(os.path.join(self.cfg_dir, "segments"))
        with open(self._dest(), "w") as f:
            f.write("#!/bin/sh\necho OLD\n")
        setup.install_example_segments(self.examples, self.cfg_dir, {})
        with open(self._dest()) as f:
            self.assertEqual(f.read(), self._BODY)

    def test_install_skips_bad_dest_without_aborting(self):
        # T5.5 (G5 H1): a destination that already exists as a directory (an
        # unwritable/blocked dest) must NOT crash the whole install — that one
        # provider is skipped and the others still install.
        seg_dir = os.path.join(self.cfg_dir, "segments")
        os.makedirs(os.path.join(seg_dir, "system_memory"))  # dest name pre-exists as a dir
        good_src = os.path.join(self.src_dir, "other")
        with open(good_src, "w") as f:
            f.write(self._BODY)
        examples = [self.examples[0],
                    {"id": "other", "filename": "other", "name": "other",
                     "path": good_src, "default_on": True}]
        ids = setup.install_example_segments(examples, self.cfg_dir, {})
        self.assertEqual(ids, ["other"])                # bad skipped, good kept
        self.assertTrue(os.path.isfile(os.path.join(seg_dir, "other")))
        self.assertTrue(os.access(os.path.join(seg_dir, "other"), os.X_OK))

    def test_install_is_xdg_aware(self):
        # config_dir comes from resolve_paths → XDG_CONFIG_HOME/ai-kit; the copy
        # must land under $XDG_CONFIG_HOME/ai-kit/segments/, not a hardcoded ~.
        xdg = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, xdg, ignore_errors=True)
        paths = setup.resolve_paths({"XDG_CONFIG_HOME": xdg, "HOME": xdg})
        setup.install_example_segments(self.examples, paths.config_dir, {})
        landed = os.path.join(xdg, "ai-kit", "segments", "system_memory")
        self.assertTrue(os.path.isfile(landed))


class TestDiscoverInstallFilenameVsId(unittest.TestCase):
    """E2E: a segment whose filesystem filename differs from its header id/name
    must install to the filesystem filename, expose id for toggle, and name for UI.
    This tests the filename/id/name separation added in the Task-4 review fix."""

    _BODY = ("#!/usr/bin/env python3\n"
             "# ai-kit-segment: line=1 after=context id=cpu name=CPU_load ttl=10\n"
             "print('cpu')\n")

    def setUp(self):
        self.src_dir = tempfile.mkdtemp()
        self.cfg_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.src_dir, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.cfg_dir, ignore_errors=True)
        # Filesystem filename ("my_cpu_seg") differs from header id ("cpu") and name ("CPU_load")
        src = os.path.join(self.src_dir, "my_cpu_seg")
        with open(src, "w") as f:
            f.write(self._BODY)

    def test_discover_install_uses_filesystem_filename_not_id_or_name(self):
        examples = setup.discover_example_segments(self.src_dir)
        self.assertEqual(len(examples), 1)
        ex = examples[0]
        # id comes from header
        self.assertEqual(ex["id"], "cpu")
        # name (UI label) comes from header name=
        self.assertEqual(ex["name"], "CPU_load")
        # filename (copy destination) is the real filesystem filename
        self.assertEqual(ex["filename"], "my_cpu_seg")

        seg_state = {}
        ids = setup.install_example_segments(examples, self.cfg_dir, seg_state)

        # installed file lands at <segdir>/my_cpu_seg (filesystem filename)
        installed = os.path.join(self.cfg_dir, "segments", "my_cpu_seg")
        self.assertTrue(os.path.isfile(installed),
                        "file should be at my_cpu_seg, not cpu or CPU_load")
        # NOT at the id path
        self.assertFalse(os.path.isfile(os.path.join(self.cfg_dir, "segments", "cpu")))
        # NOT at the name path
        self.assertFalse(os.path.isfile(os.path.join(self.cfg_dir, "segments", "CPU_load")))
        # toggle uses id
        self.assertTrue(seg_state.get("cpu"), "toggle should be keyed on id=cpu")
        # return list uses id
        self.assertEqual(ids, ["cpu"])


class TestSelectExamples(unittest.TestCase):
    """T5.3: headless flag contract `--examples=all|none|<ids>`. Headless/flag
    paths NEVER prompt; flags/defaults govern selection."""

    def _ex(self, *ids):
        # Minimal dict for selection-only tests. Intentionally omits `filename`,
        # `description`, `icon`, `sample`, `line`, and `provenance` — those fields
        # are not consulted by select_examples / resolve_example_selection.
        return [{"id": i, "name": i, "path": f"/x/{i}", "default_on": True}
                for i in ids]

    def _ids(self, chosen):
        return [e["id"] for e in chosen]

    # ---- pure resolver ----
    def test_resolve_default_none_is_all(self):
        ex = self._ex("system_memory", "cost")
        self.assertEqual(self._ids(setup.resolve_example_selection(None, ex)),
                         ["system_memory", "cost"])

    def test_resolve_all_and_none(self):
        ex = self._ex("system_memory", "cost")
        self.assertEqual(self._ids(setup.resolve_example_selection("all", ex)),
                         ["system_memory", "cost"])
        self.assertEqual(setup.resolve_example_selection("none", ex), [])
        self.assertEqual(setup.resolve_example_selection("ALL", ex), ex)   # case-insens
        self.assertEqual(setup.resolve_example_selection("None", ex), [])

    def test_resolve_explicit_ids(self):
        ex = self._ex("system_memory", "cost", "weather")
        self.assertEqual(self._ids(setup.resolve_example_selection("system_memory,weather", ex)),
                         ["system_memory", "weather"])
        # space/comma tolerant, unknown ids ignored
        self.assertEqual(self._ids(setup.resolve_example_selection("cost nope", ex)),
                         ["cost"])

    # ---- select_examples: headless / flag never prompts ----
    def test_select_headless_no_flag_is_all(self):
        ex = self._ex("system_memory")
        self.assertEqual(setup.select_examples(ex, None, tty=None), ex)

    def test_select_headless_flag_governs(self):
        ex = self._ex("system_memory", "cost")
        self.assertEqual(setup.select_examples(ex, "none", tty=None), [])
        self.assertEqual(self._ids(setup.select_examples(ex, "cost", tty=None)),
                         ["cost"])

    def test_main_parses_examples_flag(self):
        # --examples is accepted by the CLI and reaches cmd_install.
        fake_tty = io.StringIO()
        # The ambient real-home guard returns before cmd_install; this test is the flag.
        with mock.patch.dict(os.environ, {"AI_KIT_REFUSE_REAL_HOME": "0"}), \
             mock.patch.object(setup, "ensure_rich_runtime"), \
             mock.patch.object(setup, "cmd_install", return_value=0) as ci, \
             mock.patch.object(setup, "open_tty", return_value=fake_tty), \
             mock.patch.object(fake_tty, "close", return_value=None):
            setup.main(["install", "--examples=none"])
        self.assertEqual(ci.call_args.kwargs.get("examples_flag"), "none")


class TestWizardLoop(unittest.TestCase):
    def _state(self):
        return {"segments": dict(_claude_segments()),
                "layout": [{"min_rows": 0,
                            "segments": ["path", "git_branch", "git_dirty"]},
                           {"min_rows": 20, "segments": ["model", "alt_time_clock"]}],
                "dirty": False}

    def test_toggle_by_number_flips_segment(self):
        st = self._state()
        order = setup._wizard_order(st)         # numbering is display order
        idx = order.index("alt_cost") + 1
        st2, err = setup._apply_wizard_command(st, str(idx))
        self.assertIsNone(err)
        self.assertTrue(st2["segments"]["alt_cost"])
        self.assertTrue(st2["dirty"])

    def test_move_up_reorders_within_line(self):
        st, err = setup._apply_wizard_command(self._state(), "move git_branch up")
        self.assertIsNone(err)
        self.assertEqual(st["layout"][0]["segments"][:2], ["git_branch", "path"])

    def test_move_down_reorders_within_line(self):
        st, err = setup._apply_wizard_command(self._state(), "move path down")
        self.assertIsNone(err)
        self.assertEqual(st["layout"][0]["segments"][:2], ["git_branch", "path"])

    def test_move_across_lines(self):
        st, err = setup._apply_wizard_command(self._state(), "move alt_time_clock line 1")
        self.assertIsNone(err)
        self.assertIn("alt_time_clock", st["layout"][0]["segments"])
        self.assertNotIn("alt_time_clock", st["layout"][1]["segments"])

    def test_worktree_is_a_normal_segment(self):
        # worktree migrated from the [git] knob to a regular segment toggle: it
        # appears in the host's default segment table (OFF by default — opt-in)
        # and flips like any other segment.
        self.assertFalse(_claude_segments().get("alt_git_worktree"))
        st = self._state()
        order = setup._wizard_order(st)
        idx = order.index("alt_git_worktree") + 1
        st2, err = setup._apply_wizard_command(st, str(idx))
        self.assertIsNone(err)
        self.assertTrue(st2["segments"]["alt_git_worktree"])    # was OFF, toggled ON
        self.assertTrue(st2["dirty"])

    def test_worktree_command_no_longer_special(self):
        # The dedicated `worktree` wizard command is gone.
        _, err = setup._apply_wizard_command(self._state(), "worktree")
        self.assertIsNotNone(err)

    def test_unknown_command_returns_error(self):
        _st, err = setup._apply_wizard_command(self._state(), "frobnicate")
        self.assertIsNotNone(err)

    def test_move_unknown_segment_errors(self):
        _, err = setup._apply_wizard_command(self._state(), "move nope up")
        self.assertIsNotNone(err)

    def test_save_writes_only_diff_from_recipe(self):
        # Integration: a save against the shipped recipe writes a valid file that
        # toggles alt_cost on and preserves the palette section.
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "claude-statusline.toml")
            with open(SAMPLE_RECIPE) as f:
                original = f.read()
            with open(path, "w") as f:
                f.write(original)
            statusline_doctor = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), "tools", "statusline-doctor.py")
            ok = setup.save_statusline_config(
                path, {"alt_cost": True}, None, statusline_doctor)
            self.assertTrue(ok)
            import tomllib
            with open(path, "rb") as f:
                parsed = tomllib.load(f)
            self.assertTrue(parsed["segments"]["alt_cost"])
            with open(path) as f:
                self.assertIn("# [palette]", f.read())   # palette comments intact


class TestResolvePaths(unittest.TestCase):
    def test_defaults(self):
        env = {"HOME": "/home/u"}
        p = setup.resolve_paths(env)
        repo = os.path.realpath(_REPO_ROOT)
        self.assertEqual(p.install_dir, repo)
        self.assertEqual(p.claude_dir, "/home/u/.claude")
        self.assertEqual(p.settings, "/home/u/.claude/settings.json")
        self.assertEqual(p.config_dir, "/home/u/.config/ai-kit")
        self.assertEqual(p.config_toml, "/home/u/.config/ai-kit/claude-statusline.toml")
        self.assertEqual(
            p.sample, os.path.join(repo, "tools", "claude-statusline.toml.sample"))
        self.assertEqual(p.status_line, os.path.join(repo, "tools", "claude-status-line.py"))
        self.assertEqual(p.statusline_doctor,
                         os.path.join(repo, "tools", "statusline-doctor.py"))

    def test_env_overrides(self):
        env = {
            "HOME": "/home/u",
            "AI_KIT_DIR": "/opt/kit",
            "CLAUDE_CONFIG_DIR": "/cfg/claude",
            "XDG_DATA_HOME": "/xdg/data",
            "XDG_CONFIG_HOME": "/xdg/config",
        }
        p = setup.resolve_paths(env)
        # AI_KIT_DIR wins over XDG_DATA_HOME
        self.assertEqual(p.install_dir, "/opt/kit")
        self.assertEqual(p.claude_dir, "/cfg/claude")
        self.assertEqual(p.config_dir, "/xdg/config/ai-kit")

    def test_xdg_data_home_does_not_move_the_kit(self):
        # A checkout run uses its own checkout; XDG_DATA_HOME only locates the bootstrap clone.
        env = {"HOME": "/home/u", "XDG_DATA_HOME": "/xdg/data"}
        p = setup.resolve_paths(env)
        self.assertEqual(p.install_dir, os.path.realpath(_REPO_ROOT))

    def test_categories_constant(self):
        self.assertEqual(setup.CATEGORIES, ("agents", "commands", "skills"))


class TestEnumerate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "skills", "alpha"))
        os.makedirs(os.path.join(self.tmp, "skills", "nope"))  # no SKILL.md
        os.makedirs(os.path.join(self.tmp, "commands"))
        os.makedirs(os.path.join(self.tmp, "agents"))
        with open(os.path.join(self.tmp, "skills", "alpha", "SKILL.md"), "w") as f:
            f.write("---\nname: alpha\n---\nbody\n")
        with open(os.path.join(self.tmp, "commands", "doit.md"), "w") as f:
            f.write("---\nname: doit\n---\nbody\n")
        with open(os.path.join(self.tmp, "commands", "bad.md"), "w") as f:
            f.write("no front matter here\n")
        with open(os.path.join(self.tmp, "commands", "notmd.txt"), "w") as f:
            f.write("---\n")
        with open(os.path.join(self.tmp, "agents", "helper.md"), "w") as f:
            f.write("---\nname: helper\n---\nbody\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_validate_skill_needs_dir_and_skill_md(self):
        self.assertTrue(setup.validate_entry("skills", os.path.join(self.tmp, "skills", "alpha")))
        self.assertFalse(setup.validate_entry("skills", os.path.join(self.tmp, "skills", "nope")))

    def test_validate_command_needs_md_with_front_matter(self):
        self.assertTrue(setup.validate_entry(
            "commands", os.path.join(self.tmp, "commands", "doit.md")))
        self.assertFalse(setup.validate_entry(
            "commands", os.path.join(self.tmp, "commands", "bad.md")))
        self.assertFalse(setup.validate_entry(
            "commands", os.path.join(self.tmp, "commands", "notmd.txt")))

    def test_validate_unknown_category_is_false(self):
        self.assertFalse(setup.validate_entry("widgets", self.tmp))

    def test_enumerate_returns_only_valid_entries(self):
        entries = setup.enumerate_entries(self.tmp)
        self.assertEqual([n for n, _ in entries["skills"]], ["alpha"])
        self.assertEqual([n for n, _ in entries["commands"]], ["doit.md"])
        self.assertEqual([n for n, _ in entries["agents"]], ["helper.md"])

    def test_enumerate_missing_category_dir_is_empty_list(self):
        empty = tempfile.mkdtemp()
        try:
            entries = setup.enumerate_entries(empty)
            self.assertEqual(entries, {"agents": [], "commands": [], "skills": []})
        finally:
            shutil.rmtree(empty, ignore_errors=True)


class TestInstalledLinks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "skills", "alpha"))
        os.makedirs(os.path.join(self.claude, "skills"))
        os.makedirs(os.path.join(self.claude, "commands"))
        os.makedirs(os.path.join(self.claude, "agents"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_picks_up_ai_kit_symlinks_only(self):
        # ai-kit symlink (target inside install dir)
        tgt = os.path.join(self.install, "skills", "alpha")
        os.symlink(tgt, os.path.join(self.claude, "skills", "alpha"))
        # foreign symlink (target elsewhere)
        os.symlink("/tmp/elsewhere", os.path.join(self.claude, "skills", "foreign"))
        # a real directory (not a symlink)
        os.makedirs(os.path.join(self.claude, "skills", "realdir"))
        links = setup.installed_links(self.claude, self.install)
        self.assertEqual(links["skills"], {"alpha": tgt})
        self.assertEqual(links["commands"], {})
        self.assertEqual(links["agents"], {})

    def test_missing_category_dir_is_empty(self):
        shutil.rmtree(os.path.join(self.claude, "agents"))
        links = setup.installed_links(self.claude, self.install)
        self.assertEqual(links["agents"], {})


class TestTty(unittest.TestCase):
    def test_is_interactive_none_is_false(self):
        self.assertFalse(setup.is_interactive(None))

    def test_is_interactive_stream_is_true(self):
        self.assertTrue(setup.is_interactive(io.StringIO()))

    def test_ask_yes_no_default_on_blank(self):
        tty = io.StringIO("\n")
        self.assertTrue(setup.ask_yes_no(tty, "ok? ", default=True))
        tty = io.StringIO("\n")
        self.assertFalse(setup.ask_yes_no(tty, "ok? ", default=False))

    def test_ask_yes_no_explicit_yes_no(self):
        self.assertTrue(setup.ask_yes_no(io.StringIO("y\n"), "?", default=False))
        self.assertTrue(setup.ask_yes_no(io.StringIO("Y\n"), "?", default=False))
        self.assertTrue(setup.ask_yes_no(io.StringIO("yes\n"), "?", default=False))
        self.assertFalse(setup.ask_yes_no(io.StringIO("n\n"), "?", default=True))
        self.assertFalse(setup.ask_yes_no(io.StringIO("no\n"), "?", default=True))

    def test_ask_yes_no_eof_returns_default(self):
        self.assertTrue(setup.ask_yes_no(io.StringIO(""), "?", default=True))
        self.assertFalse(setup.ask_yes_no(io.StringIO(""), "?", default=False))


class TestLinkOne(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.dest = os.path.join(self.tmp, ".claude", "skills")
        os.makedirs(os.path.join(self.install, "skills", "alpha"))
        os.makedirs(self.dest)
        self.target = os.path.join(self.install, "skills", "alpha")
        self.link = os.path.join(self.dest, "alpha")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def counts(self):
        return setup.new_counts()

    def test_link_one_creates(self):
        c = self.counts()
        setup.link_one(self.link, self.target, dry=False, counts=c)
        self.assertEqual(os.readlink(self.link), self.target)
        self.assertEqual(c["linked"], 1)

    def test_link_one_idempotent(self):
        c = self.counts()
        os.symlink(self.target, self.link)
        setup.link_one(self.link, self.target, dry=False, counts=c)
        self.assertEqual(c["linked"], 0)
        self.assertEqual(c["relinked"], 0)

    def test_link_one_relinks_drifted_ai_kit_link(self):
        c = self.counts()
        drift = os.path.join(self.install, "skills", "old")
        os.makedirs(drift)
        os.symlink(drift, self.link)
        setup.link_one(self.link, self.target, dry=False, counts=c)
        self.assertEqual(os.readlink(self.link), self.target)
        self.assertEqual(c["relinked"], 1)

    def test_link_one_leaves_foreign_symlink(self):
        c = self.counts()
        os.symlink("/tmp/elsewhere", self.link)
        setup.link_one(self.link, self.target, dry=False, counts=c)
        self.assertEqual(os.readlink(self.link), "/tmp/elsewhere")
        self.assertEqual(c["skip_foreign"], 1)

    def test_link_one_leaves_real_file(self):
        c = self.counts()
        os.makedirs(self.link)
        setup.link_one(self.link, self.target, dry=False, counts=c)
        self.assertTrue(os.path.isdir(self.link) and not os.path.islink(self.link))
        self.assertEqual(c["skip_real"], 1)

    def test_link_one_dry_run_mutates_nothing(self):
        c = self.counts()
        setup.link_one(self.link, self.target, dry=True, counts=c)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(c["linked"], 1)  # still counted as intended

    def test_unlink_one_removes_link(self):
        c = self.counts()
        os.symlink(self.target, self.link)
        setup.unlink_one(self.link, dry=False, counts=c)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(c["unlinked"], 1)

    def test_unlink_one_dry_run(self):
        c = self.counts()
        os.symlink(self.target, self.link)
        setup.unlink_one(self.link, dry=True, counts=c)
        self.assertTrue(os.path.lexists(self.link))
        self.assertEqual(c["unlinked"], 1)


class TestResolveSkillsFlag(unittest.TestCase):
    def setUp(self):
        self.entries = {"skills": [("alpha", "/repo/skills/alpha"),
                                    ("beta", "/repo/skills/beta")],
                         "agents": [], "commands": []}

    def test_all_returns_every_skill_name(self):
        chosen, unknown = setup.resolve_skills_flag("all", self.entries)
        self.assertEqual(chosen, {"alpha", "beta"})
        self.assertEqual(unknown, [])

    def test_specific_list_returns_only_named(self):
        chosen, unknown = setup.resolve_skills_flag("alpha", self.entries)
        self.assertEqual(chosen, {"alpha"})
        self.assertEqual(unknown, [])

    def test_unknown_name_reported_not_silently_dropped(self):
        chosen, unknown = setup.resolve_skills_flag("alpha,ghost", self.entries)
        self.assertEqual(chosen, {"alpha"})
        self.assertEqual(unknown, ["ghost"])

    def test_all_unknown_returns_empty_chosen_and_reports_all(self):
        chosen, unknown = setup.resolve_skills_flag("ghost1,ghost2", self.entries)
        self.assertEqual(chosen, set())
        self.assertEqual(unknown, ["ghost1", "ghost2"])

    def test_none_flag_returns_none_and_no_unknowns(self):
        chosen, unknown = setup.resolve_skills_flag(None, self.entries)
        self.assertIsNone(chosen)
        self.assertEqual(unknown, [])

    def test_all_is_case_insensitive_and_whitespace_tolerant(self):
        # Parity with resolve_example_selection, which does
        # flag.strip().lower() == "all" (tools/setup.py:815-817).
        for flag in ("ALL", "All", " all ", "\tALL\n"):
            chosen, unknown = setup.resolve_skills_flag(flag, self.entries)
            self.assertEqual(chosen, {"alpha", "beta"}, flag)
            self.assertEqual(unknown, [], flag)

    def test_space_separated_list_is_accepted_like_examples(self):
        # resolve_example_selection splits on re.split(r"[,\s]+", ...)
        # (tools/setup.py:820); --skills must accept the same spellings, so a
        # space-separated value is a list of names, not one unknown name.
        chosen, unknown = setup.resolve_skills_flag("alpha beta", self.entries)
        self.assertEqual(chosen, {"alpha", "beta"})
        self.assertEqual(unknown, [])
        chosen, unknown = setup.resolve_skills_flag("alpha,  beta", self.entries)
        self.assertEqual(chosen, {"alpha", "beta"})
        self.assertEqual(unknown, [])

    def test_none_literal_is_not_a_keyword_just_an_unknown_name(self):
        # --skills has no `none` value (bare --headless already means nothing),
        # so the literal string is treated as an ordinary unknown skill name.
        chosen, unknown = setup.resolve_skills_flag("none", self.entries)
        self.assertEqual(chosen, set())
        self.assertEqual(unknown, ["none"])


class TestApplyAdditiveSkills(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install_dir = os.path.join(self.tmp, "install")
        self.claude_dir = os.path.join(self.tmp, "claude")
        for name in ("alpha", "beta"):
            skill_dir = os.path.join(self.install_dir, "skills", name)
            os.makedirs(skill_dir)
            open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8").close()
        self.entries = setup.enumerate_entries(self.install_dir)

    def test_links_only_requested_names(self):
        counts = setup.new_counts()
        setup.apply_additive_skills({"alpha"}, self.entries, self.claude_dir, False, counts)
        self.assertTrue(os.path.islink(os.path.join(self.claude_dir, "skills", "alpha")))
        self.assertFalse(os.path.exists(os.path.join(self.claude_dir, "skills", "beta")))
        self.assertEqual(counts["linked"], 1)

    def test_never_unlinks_an_out_of_band_existing_link(self):
        # 'beta' already linked from some prior run — requesting only 'alpha' must
        # leave 'beta' untouched, unlike apply_selection's reconcile-and-deselect.
        beta_link = os.path.join(self.claude_dir, "skills", "beta")
        os.makedirs(os.path.dirname(beta_link))
        os.symlink(dict(self.entries["skills"])["beta"], beta_link)
        counts = setup.new_counts()
        setup.apply_additive_skills({"alpha"}, self.entries, self.claude_dir, False, counts)
        self.assertTrue(os.path.islink(beta_link))
        self.assertEqual(counts["unlinked"], 0)

    def test_dry_run_makes_no_filesystem_changes(self):
        counts = setup.new_counts()
        setup.apply_additive_skills({"alpha"}, self.entries, self.claude_dir, True, counts)
        self.assertFalse(os.path.exists(os.path.join(self.claude_dir, "skills", "alpha")))
        self.assertEqual(counts["linked"], 1)  # counted, not applied

    def test_link_one_oserror_propagates_to_caller(self):
        # apply_additive_skills does NOT swallow link_one failures — Task 3's
        # cmd_install_headless is what catches this and maps it to exit 1.
        counts = setup.new_counts()
        with mock.patch.object(setup, "link_one", side_effect=OSError("permission denied")), \
             self.assertRaises(OSError):
            setup.apply_additive_skills({"alpha"}, self.entries, self.claude_dir,
                                         False, counts)


class TestPruneStale(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "skills"))
        os.makedirs(os.path.join(self.claude, "skills"))
        os.makedirs(os.path.join(self.claude, "commands"))
        os.makedirs(os.path.join(self.claude, "agents"))
        # 'gone' was linked but the repo entry is deleted (dangling target)
        self.gone = os.path.join(self.claude, "skills", "gone")
        os.symlink(os.path.join(self.install, "skills", "gone"), self.gone)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def counts(self):
        return setup.new_counts()

    def test_interactive_prunes_on_yes(self):
        c = self.counts()
        tty = io.StringIO("y\n")
        stale = setup.prune_stale(self.claude, self.install, present={}, tty=tty,
                                  dry=False, counts=c)
        self.assertEqual(stale, ["skills/gone"])
        self.assertFalse(os.path.lexists(self.gone))
        self.assertEqual(c["pruned"], 1)

    def test_interactive_keeps_on_no(self):
        c = self.counts()
        tty = io.StringIO("n\n")
        setup.prune_stale(self.claude, self.install, present={}, tty=tty, dry=False, counts=c)
        self.assertTrue(os.path.lexists(self.gone))
        self.assertEqual(c["pruned"], 0)

    def test_headless_auto_removes_and_warns(self):
        c = self.counts()
        stale = setup.prune_stale(self.claude, self.install, present={}, tty=None,
                                  dry=False, counts=c)
        self.assertEqual(stale, ["skills/gone"])
        self.assertFalse(os.path.lexists(self.gone))
        self.assertEqual(c["pruned"], 1)

    def test_legacy_skill_without_marker_is_stale_but_foreign_link_is_not(self):
        legacy = os.path.join(self.install, "skills", "jev-fast-decision")
        os.makedirs(os.path.join(legacy, "scripts"))
        link = os.path.join(self.claude, "skills", "jev-fast-decision")
        os.symlink(legacy, link)
        foreign = os.path.join(self.claude, "skills", "foreign")
        os.symlink(os.path.join(self.tmp, "other", "jev-fast-decision"), foreign)
        stale = setup.stale_link_candidates(self.claude, self.install, present={})
        self.assertIn("skills/jev-fast-decision", stale)
        self.assertNotIn("skills/foreign", stale)
        setup.apply_stale_prune(self.claude, stale, dry=False, counts=self.counts())
        self.assertFalse(os.path.lexists(link))
        self.assertTrue(os.path.isdir(os.path.join(legacy, "scripts")))
        self.assertTrue(os.path.lexists(foreign))

    def test_present_entry_is_not_stale(self):
        # 'gone' is in the present set for skills → not pruned
        c = self.counts()
        present = {"skills": {"gone"}}
        stale = setup.prune_stale(self.claude, self.install, present, tty=None, dry=False, counts=c)
        self.assertEqual(stale, [])
        self.assertTrue(os.path.lexists(self.gone))


class TestStaleLinkCandidatesPure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "skills"))
        os.makedirs(os.path.join(self.claude, "skills"))
        self.gone = os.path.join(self.claude, "skills", "gone")
        os.symlink(os.path.join(self.install, "skills", "gone"), self.gone)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_detects_without_mutating(self):
        stale = setup.stale_link_candidates(self.claude, self.install, present={})
        self.assertEqual(stale, ["skills/gone"])
        self.assertTrue(os.path.lexists(self.gone))   # detection never mutates

    def test_apply_removes_and_counts(self):
        c = setup.new_counts()
        setup.apply_stale_prune(self.claude, ["skills/gone"], dry=False, counts=c)
        self.assertFalse(os.path.lexists(self.gone))
        self.assertEqual(c["pruned"], 1)

    def test_apply_dry_run_leaves_link_but_counts(self):
        c = setup.new_counts()
        setup.apply_stale_prune(self.claude, ["skills/gone"], dry=True, counts=c)
        self.assertTrue(os.path.lexists(self.gone))
        self.assertEqual(c["pruned"], 1)


class TestAdoptPredecessorLinks(unittest.TestCase):
    """Links left behind by a PREVIOUS ai-kit install (e.g. a renamed repo:
    uz-kit -> ai-kit). They are foreign to the current install_dir but carry the
    ai-kit <root>/<cat>/<name> shape, so the wizard can re-point or drop them."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")        # current install
        self.old = os.path.join(self.tmp, "uz-kit")            # previous install
        self.claude = os.path.join(self.tmp, ".claude")
        for root in (self.install, self.old):
            os.makedirs(os.path.join(root, "skills"))
        for cat in setup.CATEGORIES:
            os.makedirs(os.path.join(self.claude, cat))
        # a link from the OLD install still in ~/.claude
        self.link = os.path.join(self.claude, "skills", "alpha")
        os.symlink(os.path.join(self.old, "skills", "alpha"), self.link)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def entries(self):
        # 'alpha' is a current repo entry, so it can be re-pointed
        return {"skills": [("alpha", os.path.join(self.install, "skills", "alpha"))],
                "commands": [], "agents": []}

    def test_detects_predecessor_link(self):
        cands = setup.predecessor_candidates(self.claude, self.install, self.entries())
        self.assertEqual([(c, n) for c, n, _, _ in cands], [("skills", "alpha")])

    def test_ignores_link_into_current_install(self):
        os.remove(self.link)
        os.symlink(os.path.join(self.install, "skills", "alpha"), self.link)
        self.assertEqual(
            setup.predecessor_candidates(self.claude, self.install, self.entries()), [])

    def test_ignores_unrelated_foreign_symlink(self):
        # user's own symlink, not ai-kit-shaped (basename mismatch) -> left alone
        weird = os.path.join(self.claude, "skills", "mine")
        os.symlink("/somewhere/else/notes.md", weird)
        cands = setup.predecessor_candidates(self.claude, self.install, self.entries())
        self.assertNotIn("mine", [n for _, n, _, _ in cands])

    def test_ignores_predecessor_with_no_current_entry(self):
        # link from old install whose name is NOT a current repo entry -> can't re-point
        orphan = os.path.join(self.claude, "skills", "ghost")
        os.symlink(os.path.join(self.old, "skills", "ghost"), orphan)
        cands = setup.predecessor_candidates(self.claude, self.install, self.entries())
        self.assertNotIn("ghost", [n for _, n, _, _ in cands])

    def test_interactive_repoint_default(self):
        c = setup.new_counts()
        tty = io.StringIO("\n")                # blank = accept default (re-point)
        setup.adopt_predecessor_links(self.claude, self.install, self.entries(),
                                      tty=tty, dry=False, counts=c)
        self.assertEqual(os.readlink(self.link), os.path.join(self.install, "skills", "alpha"))
        self.assertEqual(c["relinked"], 1)

    def test_interactive_drop_on_no(self):
        c = setup.new_counts()
        tty = io.StringIO("n\n")
        setup.adopt_predecessor_links(self.claude, self.install, self.entries(),
                                      tty=tty, dry=False, counts=c)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(c["pruned"], 1)

    def test_prompt_emphasizes_that_no_deletes(self):
        # The banner/prompt must make the destructive choice unmissable: state
        # that No DELETES the stale links, and reassure that files are untouched.
        c = setup.new_counts()
        tty = io.StringIO("n\n")
        setup.adopt_predecessor_links(self.claude, self.install, self.entries(),
                                      tty=tty, dry=False, counts=c)
        shown = tty.getvalue()
        self.assertIn("DELETE", shown)
        self.assertIn("left untouched", shown)
        # io.StringIO is not a tty → emphasis stays plain (no raw ANSI codes).
        self.assertNotIn("\033[", shown)

    def test_headless_leaves_links_untouched(self):
        c = setup.new_counts()
        items = setup.adopt_predecessor_links(self.claude, self.install, self.entries(),
                                              tty=None, dry=False, counts=c)
        self.assertEqual(items, ["skills/alpha"])
        self.assertEqual(os.readlink(self.link), os.path.join(self.old, "skills", "alpha"))
        self.assertEqual(c["relinked"], 0)
        self.assertEqual(c["pruned"], 0)

    def test_dry_run_mutates_nothing(self):
        c = setup.new_counts()
        tty = io.StringIO("\n")
        setup.adopt_predecessor_links(self.claude, self.install, self.entries(),
                                      tty=tty, dry=True, counts=c)
        self.assertEqual(os.readlink(self.link), os.path.join(self.old, "skills", "alpha"))


class TestApplyPredecessorLinksPure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.old = os.path.join(self.tmp, "uz-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        for root in (self.install, self.old):
            os.makedirs(os.path.join(root, "skills"))
        os.makedirs(os.path.join(self.claude, "skills"))
        self.link = os.path.join(self.claude, "skills", "alpha")
        os.symlink(os.path.join(self.old, "skills", "alpha"), self.link)
        self.new_target = os.path.join(self.install, "skills", "alpha")
        self.cands = [("skills", "alpha",
                       os.path.join(self.old, "skills", "alpha"), self.new_target)]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_repoint_true_relinks_to_new_target(self):
        c = setup.new_counts()
        setup.apply_predecessor_links(self.claude, self.cands, repoint=True,
                                      dry=False, counts=c)
        self.assertEqual(os.readlink(self.link), self.new_target)
        self.assertEqual(c["relinked"], 1)

    def test_repoint_false_deletes_link(self):
        c = setup.new_counts()
        setup.apply_predecessor_links(self.claude, self.cands, repoint=False,
                                      dry=False, counts=c)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(c["pruned"], 1)

    def test_dry_run_mutates_nothing(self):
        c = setup.new_counts()
        setup.apply_predecessor_links(self.claude, self.cands, repoint=True,
                                      dry=True, counts=c)
        self.assertEqual(os.readlink(self.link), os.path.join(self.old, "skills", "alpha"))
        self.assertEqual(c["relinked"], 1)   # still counted as intended


class TestReplaceAndBackupAndLink(unittest.TestCase):
    """replace_candidates + backup_and_link: the confirmed backup flow
    (D-15/D-16)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, "claude")
        self.pi = os.path.join(self.tmp, "pi")
        os.makedirs(os.path.join(self.install, "skills", "jev-fast-decision"))
        os.makedirs(os.path.join(self.install, "skills", "other-skill"))
        for _name in ("jev-fast-decision", "other-skill"):
            with open(os.path.join(self.install, "skills", _name, "SKILL.md"),
                      "w", encoding="utf-8") as f:
                f.write(f"---\nname: {_name}\n---\nbody\n")
        os.makedirs(os.path.join(self.claude, "skills"))
        os.makedirs(os.path.join(self.pi, "skills"))
        self.paths = setup.resolve_paths({
            "HOME": self.tmp, "AI_KIT_DIR": self.install,
            "CLAUDE_CONFIG_DIR": self.claude, "PI_CODING_AGENT_DIR": self.pi})
        self.jev_target = os.path.join(self.install, "skills", "jev-fast-decision")
        self.entries = {"skills": [("jev-fast-decision", self.jev_target),
                                   ("other-skill",
                                    os.path.join(self.install, "skills", "other-skill"))],
                        "commands": [], "agents": []}
        self.names = {"jev-fast-decision"}

    def test_replace_candidates(self):
        claude_jev = os.path.join(self.claude, "skills", "jev-fast-decision")
        # a real dir, a live foreign link and a dangling link are candidates
        os.makedirs(claude_jev)
        cands = setup.replace_candidates(self.paths, self.entries, self.names)
        self.assertEqual([(l, n) for l, _p, _t, n in cands],
                         [("claude", "jev-fast-decision")])
        shutil.rmtree(claude_jev)
        live = os.path.join(self.tmp, "elsewhere")
        os.makedirs(live)
        os.symlink(live, claude_jev)
        cands = setup.replace_candidates(self.paths, self.entries, self.names)
        self.assertEqual(len(cands), 1)
        shutil.rmtree(live)
        os.remove(claude_jev)
        os.symlink(os.path.join(self.tmp, "gone", "jev-fast-decision"), claude_jev)
        cands = setup.replace_candidates(self.paths, self.entries, self.names)
        self.assertEqual(len(cands), 1)
        # an ai-kit link is not; a name outside `names` is not
        os.remove(claude_jev)
        os.symlink(self.jev_target, claude_jev)
        other = os.path.join(self.claude, "skills", "other-skill")
        os.makedirs(other)
        self.assertEqual(
            setup.replace_candidates(self.paths, self.entries,
                                     {"jev-fast-decision", "other-skill"}),
            [("claude", other,
              os.path.join(self.install, "skills", "other-skill"), "other-skill")])
        # the backup path never sits inside a skills root
        backups = setup.resolve_paths({
            "HOME": self.tmp, "AI_KIT_DIR": self.install,
            "CLAUDE_CONFIG_DIR": self.claude, "PI_CODING_AGENT_DIR": self.pi,
            "XDG_STATE_HOME": os.path.join(self.tmp, "state")}).backups_dir
        for root in (self.claude, self.pi):
            self.assertFalse(setup._is_inside(backups, root))

    def test_backup_and_link_restores_on_link_failure(self):
        claude_jev = os.path.join(self.claude, "skills", "jev-fast-decision")
        marker = os.path.join(claude_jev, "marker")
        os.makedirs(claude_jev)
        with open(marker, "w") as f:
            f.write("precious")
        cands = setup.replace_candidates(self.paths, self.entries, self.names)
        c = setup.new_counts()
        err = io.StringIO()

        def raising_link_one(link_path, target, dry, counts):
            raise OSError("no space left on device")

        with mock.patch.object(setup, "link_one", raising_link_one), \
                contextlib.redirect_stderr(err):
            setup.backup_and_link(cands, self.paths, False, c)
        # the original dir and its marker are back at the path
        self.assertTrue(os.path.isfile(marker))
        with open(marker, encoding="utf-8") as f:
            self.assertEqual(f.read(), "precious")
        # the claimed backup dir is gone
        self.assertEqual(os.listdir(
            os.path.join(self.tmp, ".local", "state", "ai-kit", "backups",
                         "claude")), [])
        self.assertIn("restored it from the backup", err.getvalue())
        self.assertEqual(c["skip_real"], 1)

    def test_headless_replace_move_failure_exits_1(self):
        claude_jev = os.path.join(self.claude, "skills", "jev-fast-decision")
        marker = os.path.join(claude_jev, "marker")
        os.makedirs(claude_jev)
        with open(marker, "w") as f:
            f.write("x")

        def partial_move(_src, dst):
            os.makedirs(dst)
            with open(os.path.join(dst, "partial"), "w") as f:
                f.write("partial")
            raise OSError("cross-device link")

        err = io.StringIO()
        with mock.patch.object(setup.shutil, "move", partial_move), \
                contextlib.redirect_stderr(err):
            rc = setup.cmd_install_headless(
                {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                 "CLAUDE_CONFIG_DIR": self.claude,
                 "PI_CODING_AGENT_DIR": self.pi},
                False, "jev-fast-decision", False, False,
                replace_existing=True)
        self.assertEqual(rc, 1)
        self.assertTrue(os.path.isfile(marker))
        backups = os.path.join(self.tmp, ".local", "state", "ai-kit", "backups",
                               "claude")
        claims = os.listdir(backups)
        self.assertEqual(len(claims), 1)
        self.assertTrue(os.path.exists(os.path.join(
            backups, claims[0], "jev-fast-decision", "partial")))
        out = err.getvalue()
        self.assertIn(claude_jev, out)
        self.assertIn(backups, out)


class TestResolvePathsPiDir(unittest.TestCase):
    """D-14: the pi agent dir, resolved with the claude-dir idiom."""

    def test_resolve_paths_pi_dir(self):
        p = setup.resolve_paths({"HOME": "/home/u"})
        self.assertEqual(p.pi_dir, "/home/u/.pi/agent")
        p = setup.resolve_paths({"HOME": "/home/u",
                                 "PI_CODING_AGENT_DIR": "/pi/agent"})
        self.assertEqual(p.pi_dir, "/pi/agent")


class TestSyncPiLinks(unittest.TestCase):
    """The derived pi link root (D-14): sync_pi_links mirrors the claude
    selection into <pi_dir>/skills for PI_SKILLS names only."""

    def test_decision_skills_are_pi_eligible(self):
        self.assertTrue({"decisions-advisor", "decisions-classifier"} <= setup.PI_SKILLS)

    def test_modern_pi_selection_excludes_legacy_name(self):
        names = {"decisions-advisor", "decisions-classifier", "jev-fast-decision"}
        selected = setup._dist_selection(names, ["pi", "claude"])
        self.assertEqual(set(selected["pi"]), names - {"jev-fast-decision"})
        self.assertEqual(set(selected["claude"]), names)

    def test_modern_pi_inventory_preserves_closure(self):
        names = {"decisions-advisor", "decisions-classifier", "jev-fast-decision", "provider"}
        groups = {"decisions-advisor": ["provider"]}
        with mock.patch.object(setup, "dist_inventory", return_value=(names, None)), \
                mock.patch.object(setup, "_dist_groups", return_value=groups):
            context = setup._dist_sync_context(self.paths, {"HOME": self.tmp})
        self.assertEqual(context.inventory("pi"), names - {"jev-fast-decision"})
        self.assertEqual(context.inventory("claude"), names)

    def test_modern_pi_inventory_rejects_retired_dependency(self):
        names = {"decisions-advisor", "jev-fast-decision"}
        groups = {"decisions-advisor": ["jev-fast-decision"]}
        with mock.patch.object(setup, "dist_inventory", return_value=(names, None)), \
                mock.patch.object(setup, "_dist_groups", return_value=groups):
            context = setup._dist_sync_context(self.paths, {"HOME": self.tmp})
        with self.assertRaises(ValueError):
            context.inventory("pi")
        self.assertEqual(context.inventory("claude"), names)

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, "claude")
        self.pi = os.path.join(self.tmp, "pi")
        os.makedirs(os.path.join(self.install, "skills", "jev-fast-decision"))
        os.makedirs(os.path.join(self.install, "skills", "other-skill"))
        os.makedirs(os.path.join(self.claude, "skills"))
        os.makedirs(os.path.join(self.pi, "skills"))
        self.paths = setup.resolve_paths({
            "HOME": self.tmp, "AI_KIT_DIR": self.install,
            "CLAUDE_CONFIG_DIR": self.claude, "PI_CODING_AGENT_DIR": self.pi})
        self.jev_target = os.path.join(self.install, "skills", "jev-fast-decision")
        self.other_target = os.path.join(self.install, "skills", "other-skill")
        self.entries = {"skills": [("jev-fast-decision", self.jev_target),
                                   ("other-skill", self.other_target)],
                        "commands": [], "agents": []}

    def pi_link(self):
        return os.path.join(self.pi, "skills", "jev-fast-decision")

    def claude_link(self):
        return os.path.join(self.claude, "skills", "jev-fast-decision")

    def _link_claude_jev(self):
        os.symlink(self.jev_target, self.claude_link())

    def test_claude_ai_kit_link_gives_pi_link(self):
        self._link_claude_jev()
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, self.entries, False, c,
                            names={"jev-fast-decision"})
        self.assertEqual(os.readlink(self.pi_link()), self.jev_target)
        self.assertEqual(c["linked"], 1)

    def test_name_outside_pi_skills_gives_none(self):
        os.symlink(self.other_target,
                   os.path.join(self.claude, "skills", "other-skill"))
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, self.entries, False, c,
                            names={"other-skill"})
        self.assertFalse(os.path.lexists(self.pi_link()))
        self.assertEqual(c["linked"], 0)

    def test_mirror_false_never_unlinks(self):
        os.symlink(self.jev_target, self.pi_link())
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, self.entries, False, c,
                            names=set(), mirror=False)
        self.assertEqual(os.readlink(self.pi_link()), self.jev_target)
        self.assertEqual(c["unlinked"], 0)

    def test_foreign_pi_link_left_alone(self):
        self._link_claude_jev()
        foreign = os.path.join(self.tmp, "elsewhere")
        os.makedirs(foreign)
        os.symlink(foreign, self.pi_link())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            c = setup.new_counts()
            setup.sync_pi_links(self.paths, self.entries, False, c,
                                names={"jev-fast-decision"})
        self.assertEqual(os.readlink(self.pi_link()), foreign)
        self.assertEqual(c["skip_foreign"], 1)
        self.assertIn("leaving it alone", err.getvalue())

    def test_missing_pi_dir_note_and_no_creation(self):
        self._link_claude_jev()
        missing = os.path.join(self.tmp, "no-pi")
        paths = setup.resolve_paths({
            "HOME": self.tmp, "AI_KIT_DIR": self.install,
            "CLAUDE_CONFIG_DIR": self.claude, "PI_CODING_AGENT_DIR": missing})
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            c = setup.new_counts()
            setup.sync_pi_links(paths, self.entries, False, c,
                                names={"jev-fast-decision"})
        self.assertFalse(os.path.exists(missing))
        self.assertIn("not found", err.getvalue())
        self.assertIn("jev-fast-decision", err.getvalue())
        self.assertEqual(c["linked"], 0)

    def test_mirror_unlinks_deselected_pi_skills_name(self):
        os.symlink(self.jev_target, self.pi_link())
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, self.entries, False, c,
                            names=set(), mirror=True)
        self.assertFalse(os.path.lexists(self.pi_link()))
        self.assertEqual(c["unlinked"], 1)

    def test_sync_pi_links_mirror_scope(self):
        # selected, but the claude path holds a real dir (no claude ai-kit
        # link): the pi link survives — the selection decides, never the
        # claude path's state.
        os.symlink(self.jev_target, self.pi_link())
        real_dir = os.path.join(self.claude, "skills", "jev-fast-decision")
        os.makedirs(real_dir)
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, self.entries, False, c,
                            names={"jev-fast-decision"}, mirror=True)
        self.assertEqual(os.readlink(self.pi_link()), self.jev_target)
        self.assertEqual(c["unlinked"], 0)

        # a stale pi ai-kit link (repo entry gone) survives: stale gate's job
        stale = os.path.join(self.pi, "skills", "ghost")
        os.symlink(os.path.join(self.install, "skills", "ghost"), stale)
        # an ai-kit pi link for a name outside PI_SKILLS survives
        outside = os.path.join(self.pi, "skills", "other-skill")
        os.symlink(self.other_target, outside)
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, self.entries, False, c,
                            names={"jev-fast-decision"}, mirror=True)
        self.assertEqual(os.readlink(stale),
                         os.path.join(self.install, "skills", "ghost"))
        self.assertEqual(os.readlink(outside), self.other_target)
        self.assertEqual(c["unlinked"], 0)

    def test_cross_ai_skill_links_on_pi(self):
        # ai-kit-cross-ai is a PI_SKILLS name: a repo entry plus a claude link
        # mirrors into the pi skills dir, pointing at the kit.
        target = os.path.join(self.install, "skills", "ai-kit-cross-ai")
        os.makedirs(target)
        os.symlink(target, os.path.join(self.claude, "skills", "ai-kit-cross-ai"))
        entries = {"skills": [("ai-kit-cross-ai", target)],
                   "commands": [], "agents": []}
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, entries, False, c,
                            names={"ai-kit-cross-ai"})
        link = os.path.join(self.pi, "skills", "ai-kit-cross-ai")
        self.assertEqual(os.readlink(link), target)
        self.assertEqual(c["linked"], 1)

    def test_session_wake_skill_links_on_pi(self):
        # 26-10: ai-kit-session-wake is a PI_SKILLS name, so the claude selection mirrors it
        # into the pi skills dir, pointing at the kit; a name outside the set stays out.
        target = os.path.join(self.install, "skills", "ai-kit-session-wake")
        os.makedirs(target)
        os.symlink(target, os.path.join(self.claude, "skills", "ai-kit-session-wake"))
        entries = {"skills": [("ai-kit-session-wake", target),
                              ("other-skill", self.other_target)],
                   "commands": [], "agents": []}
        c = setup.new_counts()
        setup.sync_pi_links(self.paths, entries, False, c,
                            names={"ai-kit-session-wake", "other-skill"})
        link = os.path.join(self.pi, "skills", "ai-kit-session-wake")
        self.assertEqual(os.readlink(link), target)
        self.assertFalse(os.path.lexists(os.path.join(self.pi, "skills", "other-skill")))
        self.assertEqual(c["linked"], 1)
        self.assertIn("ai-kit-session-wake", setup.PI_SKILLS)
        self.assertIn("ai-kit-project-rules", setup.PI_SKILLS)


class TestBackupEntry(unittest.TestCase):
    """_backup_entry: the exclusive, numbered claim dir (D-15/T-21.1-23)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_backup_claim_numbered(self):
        backups = os.path.join(self.tmp, "backups")
        stamp = "20260101T000000Z"
        pre = os.path.join(backups, f"alpha.bak-{stamp}")
        os.makedirs(pre)
        with open(os.path.join(pre, "marker"), "w") as f:
            f.write("keep")
        src = os.path.join(self.tmp, "alpha")
        os.makedirs(src)
        with mock.patch.object(setup, "_backup_stamp", return_value=stamp):
            dest = setup._backup_entry(src, backups, "alpha")
        self.assertEqual(dest, os.path.join(backups, f"alpha.bak-{stamp}-1", "alpha"))
        self.assertTrue(os.path.isdir(dest))
        self.assertTrue(os.path.exists(os.path.join(pre, "marker")))

    def test_backup_move_failure_keeps_partial_claim(self):
        backups = os.path.join(self.tmp, "backups")
        os.makedirs(backups)
        src = os.path.join(self.tmp, "alpha")
        os.makedirs(src)
        with open(os.path.join(src, "marker"), "w") as f:
            f.write("x")

        def partial_move(_src, dst):
            os.makedirs(dst)
            with open(os.path.join(dst, "partial"), "w") as f:
                f.write("partial")
            raise OSError("cross-device link")

        err = io.StringIO()
        with mock.patch.object(setup.shutil, "move", partial_move), \
                contextlib.redirect_stderr(err), \
                self.assertRaises(OSError):
            setup._backup_entry(src, backups, "alpha")
        claim = sorted(p for p in os.listdir(backups) if p.startswith("alpha.bak-"))[0]
        claim = os.path.join(backups, claim)
        self.assertTrue(os.path.exists(os.path.join(claim, "alpha", "partial")),
                        "a non-empty claim must be kept (the only full copy)")
        self.assertTrue(os.path.exists(os.path.join(src, "marker")))
        out = err.getvalue()
        self.assertEqual(out.count("warn:"), 1)
        self.assertIn(src, out)
        self.assertIn(claim, out)

    def test_backup_move_failure_empty_claim_removed(self):
        backups = os.path.join(self.tmp, "backups")
        os.makedirs(backups)
        src = os.path.join(self.tmp, "alpha")
        os.makedirs(src)

        def failing_move(_src, dst):
            raise OSError("boom")

        err = io.StringIO()
        with mock.patch.object(setup.shutil, "move", failing_move), \
                contextlib.redirect_stderr(err), \
                self.assertRaises(OSError):
            setup._backup_entry(src, backups, "alpha")
        self.assertEqual(os.listdir(backups), [],
                         "an empty claim is removed after a failed move")
        self.assertIn("nothing was moved", err.getvalue())


class TestPredecessorDanglingOnly(unittest.TestCase):
    """A predecessor is a DANGLING ai-kit-shaped link; a live one is foreign
    content for the replace path (T-21.1-24)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, "claude")
        os.makedirs(os.path.join(self.install, "skills", "alpha"))
        os.makedirs(os.path.join(self.claude, "skills"))
        self.entries = {"skills": [("alpha", os.path.join(self.install, "skills", "alpha"))],
                        "commands": [], "agents": []}
        self.link = os.path.join(self.claude, "skills", "alpha")

    def test_predecessor_requires_dangling(self):
        live_target = os.path.join(self.tmp, "elsewhere", "skills", "alpha")
        os.makedirs(live_target)
        os.symlink(live_target, self.link)
        self.assertEqual(
            setup.predecessor_candidates(self.claude, self.install, self.entries), [])
        shutil.rmtree(live_target)
        cands = setup.predecessor_candidates(self.claude, self.install, self.entries)
        self.assertEqual([n for _c, n, _o, _t in cands], ["alpha"])


class TestPredecessorBackup(unittest.TestCase):
    """apply_predecessor_links(backup_dir=...): every answer keeps the old
    link in the backups dir (SPEC R8)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, "claude")
        self.old = os.path.join(self.tmp, "uz-kit")
        self.backups = os.path.join(self.tmp, "backups")
        os.makedirs(os.path.join(self.install, "skills"))
        os.makedirs(os.path.join(self.claude, "skills"))
        self.link = os.path.join(self.claude, "skills", "alpha")
        self.old_target = os.path.join(self.old, "skills", "alpha")
        os.symlink(self.old_target, self.link)
        self.cands = [("skills", "alpha", self.old_target,
                       os.path.join(self.install, "skills", "alpha"))]

    def _backup_copy(self):
        import glob
        return glob.glob(os.path.join(self.backups, "alpha.bak-*", "alpha"))

    def test_predecessor_backup(self):
        # removal answer: nothing at the link path, old link in the backup
        c = setup.new_counts()
        setup.apply_predecessor_links(self.claude, self.cands, False, False, c,
                                      backup_dir=self.backups)
        self.assertFalse(os.path.lexists(self.link))
        backed = self._backup_copy()
        self.assertEqual(len(backed), 1)
        self.assertEqual(os.readlink(backed[0]), self.old_target)

        # repoint answer: new link at the path AND the old link in the backup
        os.symlink(self.old_target, self.link)
        c = setup.new_counts()
        setup.apply_predecessor_links(self.claude, self.cands, True, False, c,
                                      backup_dir=self.backups)
        self.assertEqual(os.readlink(self.link),
                         os.path.join(self.install, "skills", "alpha"))
        self.assertEqual(len(self._backup_copy()), 2)

    def test_without_backup_dir_removal_stays(self):
        c = setup.new_counts()
        setup.apply_predecessor_links(self.claude, self.cands, False, False, c)
        self.assertFalse(os.path.lexists(self.link))
        self.assertFalse(os.path.exists(self.backups))


class TestSelectionModel(unittest.TestCase):
    """The shared in-memory pick model behind the install skill-picker and the
    status-line segment toggle: ordered (category, name) items + per-item
    enabled flag + a cursor. It owns ONLY what is on and where the cursor sits
    — never layout, dirtiness, or persistence."""

    def _sel(self):
        return setup.Selection([
            ("skills", "alpha", True),
            ("skills", "beta", False),
            ("commands", "doit.md", True),
        ])

    def test_len_and_initial_cursor(self):
        sel = self._sel()
        self.assertEqual(len(sel), 3)
        self.assertEqual(sel.cursor, 0)

    def test_toggle_flips_one_item(self):
        sel = self._sel()
        sel.toggle(1)
        self.assertTrue(sel.enabled_map()["beta"])
        sel.toggle(1)
        self.assertFalse(sel.enabled_map()["beta"])

    def test_toggle_cursor_flips_item_under_cursor(self):
        sel = self._sel()
        sel.cursor = 2
        sel.toggle_cursor()
        self.assertFalse(sel.enabled_map()["doit.md"])

    def test_set_all_true_then_false(self):
        sel = self._sel()
        sel.set_all(True)
        self.assertEqual(set(sel.enabled_map().values()), {True})
        sel.set_all(False)
        self.assertEqual(set(sel.enabled_map().values()), {False})

    def test_move_cursor_clamps_both_ends(self):
        sel = self._sel()
        sel.move_cursor(-5)
        self.assertEqual(sel.cursor, 0)
        sel.move_cursor(99)
        self.assertEqual(sel.cursor, 2)

    def test_category_sets_only_enabled(self):
        cats = self._sel().category_sets()
        self.assertEqual(cats["skills"], {"alpha"})
        self.assertEqual(cats["commands"], {"doit.md"})

    def test_enabled_map_covers_every_item(self):
        self.assertEqual(self._sel().enabled_map(),
                         {"alpha": True, "beta": False, "doit.md": True})

    def test_empty_selection_is_safe(self):
        sel = setup.Selection([])
        self.assertEqual(len(sel), 0)
        sel.toggle_cursor()          # no-op, must not raise
        sel.move_cursor(1)
        self.assertEqual(sel.cursor, 0)
        self.assertEqual(sel.enabled_map(), {})
        self.assertEqual(sel.category_sets(), {})

    def test_set_category_false_flips_only_target_category(self):
        sel = self._sel()
        sel.set_category("skills", False)
        self.assertFalse(sel.items[0][2])  # alpha: True → False
        self.assertFalse(sel.items[1][2])  # beta: False → stays False
        self.assertTrue(sel.items[2][2])   # doit.md: True → unchanged

    def test_set_category_true_flips_only_target_category(self):
        sel = self._sel()
        sel.set_category("skills", True)
        self.assertTrue(sel.items[0][2])   # alpha: True → stays True
        self.assertTrue(sel.items[1][2])   # beta: False → True
        self.assertTrue(sel.items[2][2])   # doit.md: True → unchanged


class TestSelectSkills(unittest.TestCase):
    def entries(self):
        # (name, dummy path) tuples; path unused by select_skills
        return {
            "skills": [("alpha", "/i/skills/alpha"), ("beta", "/i/skills/beta"),
                       ("gamma", "/i/skills/gamma")],
            "commands": [("doit.md", "/i/commands/doit.md")],
            "agents": [],
        }

    def test_first_run_defaults_all_on(self):
        # installed is empty for every category → first-ever install
        installed = {"skills": {}, "commands": {}, "agents": {}}
        sel = setup.select_skills(self.entries(), installed, tty=None)
        self.assertEqual(sel["skills"], {"alpha", "beta", "gamma"})
        self.assertEqual(sel["commands"], {"doit.md"})

    def test_headless_keeps_existing_selection_new_stays_off(self):
        # alpha+beta linked previously; gamma is NEW upstream → stays OFF headless
        installed = {"skills": {"alpha": "x", "beta": "x"}, "commands": {}, "agents": {}}
        sel = setup.select_skills(self.entries(), installed, tty=None)
        self.assertEqual(sel["skills"], {"alpha", "beta"})


class TestApplySelection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        for n in ("alpha", "beta"):
            os.makedirs(os.path.join(self.install, "skills", n))
        os.makedirs(os.path.join(self.claude, "skills"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_links_selected_unlinks_deselected(self):
        entries = {"skills": [("alpha", os.path.join(self.install, "skills", "alpha")),
                              ("beta", os.path.join(self.install, "skills", "beta"))],
                   "commands": [], "agents": []}
        # pre-link beta so it can be deselected
        os.symlink(os.path.join(self.install, "skills", "beta"),
                   os.path.join(self.claude, "skills", "beta"))
        c = setup.new_counts()
        setup.apply_selection({"skills": {"alpha"}, "commands": set(), "agents": set()},
                              entries, self.claude, dry=False, counts=c)
        self.assertTrue(os.path.islink(os.path.join(self.claude, "skills", "alpha")))
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "skills", "beta")))
        self.assertEqual(c["linked"], 1)
        self.assertEqual(c["unlinked"], 1)


class TestStatuslineCommandClassifier(unittest.TestCase):
    def test_unset_shapes_return_empty_string(self):
        for value in (None, {}, {"type": "command"}):
            self.assertEqual(setup._statusline_command(value), "")

    def test_string_and_dict_command_return_the_command(self):
        self.assertEqual(setup._statusline_command("/usr/bin/mybar"), "/usr/bin/mybar")
        self.assertEqual(
            setup._statusline_command({"command": "/usr/bin/mybar"}), "/usr/bin/mybar")

    def test_unsupported_shapes_return_none(self):
        for value in (["/usr/bin/mybar"], 42, True, {"command": 1}, {"command": None},
                      {"command": ["x"]}):
            self.assertIsNone(setup._statusline_command(value))


class TestWireStatusline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.settings = os.path.join(self.tmp, "settings.json")
        self.sl = os.path.join(self.tmp, "ai-kit", "tools", "claude-status-line.py")
        os.makedirs(os.path.dirname(self.sl))
        open(self.sl, "w").close()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def read(self):
        with open(self.settings) as f:
            return json.load(f)

    def test_legacy_entry_of_this_install_is_ours_in_a_dry_run(self):
        # A dry run reads settings before the migration rewrote them: the pre-rename
        # entry must not be reported as foreign (live check, 2026-10-24).
        legacy = os.path.join(os.path.dirname(self.sl), "status-line.py")
        command = f"python3 -S {shlex.quote(legacy)}"
        with open(self.settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": command}}, f)
        err, out = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=True)
        self.assertTrue(ok)
        self.assertNotIn("foreign", err.getvalue())
        self.assertIn("would set statusLine", out.getvalue())
        self.assertIn(legacy, self.read()["statusLine"]["command"])  # dry run wrote nothing

    def test_legacy_suffix_copy_stays_foreign(self):
        backup = os.path.join(os.path.dirname(self.sl), "status-line.py.bak")
        command = f"python3 -S {shlex.quote(backup)}"
        with open(self.settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": command}}, f)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertFalse(setup.wire_statusline(self.settings, self.sl, tty=None, dry=True))

    def test_absent_sets_silently(self):
        ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertTrue(ok)
        cmd = self.read()["statusLine"]["command"]
        self.assertIn(self.sl, cmd)
        self.assertIn("python3 -S", cmd)

    def test_a_status_line_path_with_a_space_is_written_as_one_argument(self):
        spaced = os.path.join(os.path.dirname(self.sl), "with space", "claude-status-line.py")
        self.assertTrue(setup.wire_statusline(self.settings, spaced, tty=None, dry=False))
        self.assertEqual(shlex.split(self.read()["statusLine"]["command"]),
                         ["python3", "-S", spaced])

    def test_already_ai_kit_refreshes_silently(self):
        with open(self.settings, "w") as f:
            json.dump({"statusLine": {"type": "command",
                                      "command": "python3 -S " + shlex.quote(self.sl)}}, f)
        ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertTrue(ok)

    def test_foreign_requires_confirm_yes_overwrites(self):
        with open(self.settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": "/usr/bin/mybar"}}, f)
        tty = io.StringIO("y\n")
        ok = setup.wire_statusline(self.settings, self.sl, tty=tty, dry=False)
        self.assertTrue(ok)
        self.assertIn(self.sl, self.read()["statusLine"]["command"])

    def test_foreign_decline_leaves_untouched(self):
        with open(self.settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": "/usr/bin/mybar"}}, f)
        tty = io.StringIO("n\n")
        ok = setup.wire_statusline(self.settings, self.sl, tty=tty, dry=False)
        self.assertFalse(ok)
        self.assertEqual(self.read()["statusLine"]["command"], "/usr/bin/mybar")

    def test_foreign_headless_does_not_overwrite(self):
        with open(self.settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": "/usr/bin/mybar"}}, f)
        ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        self.assertEqual(self.read()["statusLine"]["command"], "/usr/bin/mybar")

    def test_preserves_other_keys(self):
        with open(self.settings, "w") as f:
            json.dump({"theme": "dark", "model": "opus"}, f)
        setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        data = self.read()
        self.assertEqual(data["theme"], "dark")
        self.assertEqual(data["model"], "opus")

    def test_dry_run_does_not_write(self):
        setup.wire_statusline(self.settings, self.sl, tty=None, dry=True)
        self.assertFalse(os.path.exists(self.settings))

    def test_unparseable_settings_is_refused_not_clobbered(self):
        with open(self.settings, "w", encoding="utf-8") as f:
            f.write("{ this is not json KEEP-ME-12345\n")
        with open(self.settings, "rb") as f:
            before = f.read()
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        self.assertIn(self.settings, buf.getvalue())
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_non_dict_settings_is_refused_not_clobbered(self):
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump(["not", "a", "dict"], f)
        with open(self.settings, "rb") as f:
            before = f.read()
        ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_atomic_write_failure_leaves_target_byte_identical(self):
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"theme": "dark"}, f)
        with open(self.settings, "rb") as f:
            before = f.read()
        listing = sorted(os.listdir(self.tmp))

        def _boom(*_args, **_kwargs):
            raise OSError("injected replace failure")

        buf = io.StringIO()
        with mock.patch.object(os, "replace", side_effect=_boom), \
             contextlib.redirect_stderr(buf):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        self.assertTrue(buf.getvalue())
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(sorted(os.listdir(self.tmp)), listing)

    def test_created_settings_file_is_mode_0600(self):
        self.assertFalse(os.path.isfile(self.settings))
        self.assertTrue(
            setup.wire_statusline(self.settings, self.sl, tty=None, dry=False))
        mode = stat.S_IMODE(os.stat(self.settings).st_mode)
        self.assertEqual(mode, 0o600)

    def test_foreign_string_form_headless_refuses_and_preserves(self):
        # detect_statusline (tools/setup.py:1614-1637) already treats a bare
        # string statusLine as foreign; wire_statusline must match that, not
        # just handle the dict form.
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": "/usr/bin/mybar"}, f)
        with open(self.settings, "rb") as f:
            before = f.read()
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        self.assertIn("mybar", buf.getvalue())
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_foreign_string_form_assume_overwrite_still_overwrites(self):
        # assume_overwrite must short-circuit the string-form guard exactly
        # like it already does for the dict-form guard. (Regression guard: this
        # one already passes pre-implementation — see Step 2.)
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": "/usr/bin/mybar"}, f)
        ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False,
                                    assume_overwrite=True)
        self.assertTrue(ok)
        with open(self.settings, encoding="utf-8") as f:
            data = json.load(f)
        self.assertIn(self.sl, data["statusLine"]["command"])

    def test_non_string_command_is_refused_not_a_traceback(self):
        # {"command": 1} currently raises TypeError out of `status_line not in
        # cur_cmd`. It must refuse cleanly and preserve the file instead.
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": 1}}, f)
        with open(self.settings, "rb") as f:
            before = f.read()
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        self.assertIn(self.settings, buf.getvalue())
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_list_shaped_statusline_is_refused_not_overwritten(self):
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": ["/usr/bin/mybar"]}, f)
        with open(self.settings, "rb") as f:
            before = f.read()
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        self.assertTrue(buf.getvalue())
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_numeric_statusline_is_refused_not_overwritten(self):
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": 42}, f)
        with open(self.settings, "rb") as f:
            before = f.read()
        with contextlib.redirect_stderr(io.StringIO()):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False)
        self.assertFalse(ok)
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_unsupported_shape_is_refused_even_with_assume_overwrite(self):
        # assume_overwrite means "the user already said yes to replacing the
        # command we showed them" — an unsupported shape was never shown to
        # anyone, so there is no consent to act on.
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": ["/usr/bin/mybar"]}, f)
        with open(self.settings, "rb") as f:
            before = f.read()
        with contextlib.redirect_stderr(io.StringIO()):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=False,
                                        assume_overwrite=True)
        self.assertFalse(ok)
        with open(self.settings, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_unsupported_shape_refused_before_dry_run_short_circuit(self):
        # dry must not report "would set" for a file it would actually refuse.
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": ["/usr/bin/mybar"]}, f)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            ok = setup.wire_statusline(self.settings, self.sl, tty=None, dry=True)
        self.assertFalse(ok)
        self.assertNotIn("would set", out.getvalue())

    def test_dict_without_command_key_is_treated_as_unset(self):
        # Nothing to preserve: an object with no "command" is not a foreign
        # status line, so it is set silently like an absent one.
        with open(self.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command"}, "theme": "dark"}, f)
        self.assertTrue(
            setup.wire_statusline(self.settings, self.sl, tty=None, dry=False))
        with open(self.settings, encoding="utf-8") as f:
            data = json.load(f)
        self.assertIn(self.sl, data["statusLine"]["command"])
        self.assertEqual(data["theme"], "dark")


class TestRecipeAndUnwire(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.sample = os.path.join(self.tmp, "sample.toml")
        self.cfg = os.path.join(self.tmp, "ai-kit", "claude-statusline.toml")
        with open(self.sample, "w") as f:
            f.write("# recipe\nrender_time = true\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_copy_when_absent(self):
        setup.copy_recipe_if_absent(self.sample, self.cfg, dry=False)
        with open(self.cfg) as f:
            self.assertIn("recipe", f.read())

    def test_skip_when_present(self):
        os.makedirs(os.path.dirname(self.cfg))
        with open(self.cfg, "w") as f:
            f.write("# user edited\n")
        setup.copy_recipe_if_absent(self.sample, self.cfg, dry=False)
        with open(self.cfg) as f:
            self.assertIn("user edited", f.read())

    def test_unwire_only_when_ai_kit(self):
        settings = os.path.join(self.tmp, "settings.json")
        install_dir = os.path.join(self.tmp, "ai-kit")
        status_line = os.path.join(install_dir, "tools", "claude-status-line.py")
        command = "python3 -S " + shlex.quote(status_line)
        with open(settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": command},
                       "theme": "dark"}, f)
        setup.unwire_statusline(settings, install_dir, dry=False)
        with open(settings) as f:
            data = json.load(f)
        self.assertNotIn("statusLine", data)
        self.assertEqual(data["theme"], "dark")

    def test_unwire_leaves_foreign(self):
        settings = os.path.join(self.tmp, "settings.json")
        install_dir = os.path.join(self.tmp, "ai-kit")
        with open(settings, "w") as f:
            json.dump({"statusLine": {"type": "command", "command": "/usr/bin/mybar"}}, f)
        setup.unwire_statusline(settings, install_dir, dry=False)
        with open(settings) as f:
            data = json.load(f)
        self.assertEqual(data["statusLine"]["command"], "/usr/bin/mybar")

    # --- D-22: uninstall writes atomically, never clobbers unreadable files ---

    def _ai_kit_settings(self, settings, install_dir, extra=None):
        status_line = os.path.join(install_dir, "tools", "claude-status-line.py")
        command = "python3 -S " + shlex.quote(status_line)
        data = {"statusLine": {"type": "command", "command": command}}
        if extra:
            data.update(extra)
        with open(settings, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def test_unwire_atomic_replace_and_byte_format(self):
        settings = os.path.join(self.tmp, "settings.json")
        install_dir = os.path.join(self.tmp, "ai-kit")
        self._ai_kit_settings(settings, install_dir, extra={"theme": "x"})
        with mock.patch.object(setup.os, "replace",
                                        wraps=os.replace) as spy:
            setup.unwire_statusline(settings, install_dir, dry=False)
        self.assertEqual(spy.call_count, 1)
        self.assertEqual(spy.call_args[0][1], os.path.realpath(settings))
        with open(settings, "rb") as f:
            self.assertEqual(f.read(),
                             json.dumps({"theme": "x"}, indent=2).encode("utf-8")
                             + b"\n")

    def test_unwire_absent_settings_writes_nothing(self):
        settings = os.path.join(self.tmp, "settings.json")
        install_dir = os.path.join(self.tmp, "ai-kit")
        with mock.patch.object(setup.os, "replace", wraps=os.replace) as spy:
            setup.unwire_statusline(settings, install_dir, dry=False)
        spy.assert_not_called()
        self.assertFalse(os.path.exists(settings))

    def test_unwire_unparseable_or_nonobject_writes_nothing(self):
        install_dir = os.path.join(self.tmp, "ai-kit")
        cases = [b"", b"{not json", b"[1, 2]"]
        for raw in cases:
            settings = os.path.join(self.tmp, "s.json")
            with open(settings, "wb") as f:
                f.write(raw)
            with mock.patch.object(setup.os, "replace",
                                            wraps=os.replace) as spy:
                setup.unwire_statusline(settings, install_dir, dry=False)
            spy.assert_not_called()
            with open(settings, "rb") as f:
                self.assertEqual(f.read(), raw)

    def test_detect_statusline_unset_for_absent_and_unreadable(self):
        from types import SimpleNamespace
        absent = SimpleNamespace(settings=os.path.join(self.tmp, "nope.json"),
                                 status_line="sl.py")
        self.assertEqual(setup.detect_statusline(absent)["state"], "unset")
        bad = os.path.join(self.tmp, "bad.json")
        with open(bad, "w") as f:
            f.write("{not json")
        unreadable = SimpleNamespace(settings=bad, status_line="sl.py")
        self.assertEqual(setup.detect_statusline(unreadable)["state"], "unset")

    def test_non_atomic_json_helpers_are_gone(self):
        self.assertFalse(hasattr(setup, "_write_json"))
        self.assertFalse(hasattr(setup, "_read_json"))


class TestCmdInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "skills", "alpha"))
        os.makedirs(os.path.join(self.install, "tools"))
        with open(os.path.join(self.install, "skills", "alpha", "SKILL.md"), "w") as f:
            f.write("---\nname: alpha\n---\n")
        open(os.path.join(self.install, "tools", "claude-status-line.py"), "w").close()
        with open(os.path.join(self.install, "tools", "claude-statusline.toml.sample"), "w") as f:
            f.write("# recipe\n")
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": self.claude,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_headless_first_run_links_all_and_wires_statusline(self):
        # launch_wizard is patched to apply the default selection AND adopt the
        # status line (matching first-run all-on + adopt behaviour) WITHOUT the
        # Textual TUI. After Task 10 the statusLine wiring + recipe copy are gated
        # on the wizard's adopt decision via persist_statusline — not pre-wizard.
        def _apply_defaults(paths, entries, installed, tty, dry, counts, examples_flag=None,
                            env=None):
            del examples_flag, env
            default = setup._default_selection(entries, installed)
            setup.apply_selection(default, entries, paths.claude_dir, dry, counts)
            state = {"segments": dict(_claude_segments()),
                     "layout": [dict(r) for r in _claude_layout()],
                     "dirty": False, "adopt": True}
            setup.persist_statusline(paths, state, adopt=True, dry=dry, tty=tty)

        with mock.patch.object(setup, "launch_wizard", side_effect=_apply_defaults):
            rc = setup.cmd_install(self.env, tty=None, dry=False)
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.islink(os.path.join(self.claude, "skills", "alpha")))
        with open(os.path.join(self.claude, "settings.json")) as f:
            self.assertIn("claude-status-line.py", f.read())

    def test_components_only_run_does_not_wire_statusline(self):
        # Task 10 constraint 1: a wizard run that does NOT adopt (components-only)
        # must write no claude-statusline.toml and never touch settings.json statusLine —
        # because cmd_install no longer wires the status line pre-wizard.
        def _components_only(paths, entries, installed, tty, dry, counts, examples_flag=None,
                             env=None):
            del examples_flag, env
            default = setup._default_selection(entries, installed)
            setup.apply_selection(default, entries, paths.claude_dir, dry, counts)
            # no persist_statusline call — adopt is implicitly False

        with mock.patch.object(setup, "launch_wizard", side_effect=_components_only):
            rc = setup.cmd_install(self.env, tty=None, dry=False)
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.islink(os.path.join(self.claude, "skills", "alpha")))
        self.assertFalse(os.path.isfile(
            os.path.join(self.tmp, ".config", "ai-kit", "claude-statusline.toml")))
        settings = os.path.join(self.claude, "settings.json")
        if os.path.isfile(settings):
            with open(settings) as f:
                self.assertNotIn("statusLine", json.load(f))

    def test_dry_run_mutates_nothing(self):
        # launch_wizard patched to no-op so plain python3 never imports textual.
        with mock.patch.object(setup, "launch_wizard"):
            rc = setup.cmd_install(self.env, tty=None, dry=True)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "skills", "alpha")))


class TestCmdUninstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "skills", "alpha"))
        os.makedirs(os.path.join(self.claude, "skills"))
        os.symlink(os.path.join(self.install, "skills", "alpha"),
                   os.path.join(self.claude, "skills", "alpha"))
        os.symlink("/tmp/elsewhere", os.path.join(self.claude, "skills", "foreign"))
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": self.claude}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_selective_hook_uninstall_preserves_claude_and_pi_skills(self):
        pi = os.path.join(self.tmp, ".pi", "agent", "skills")
        os.makedirs(pi)
        os.makedirs(os.path.join(self.install, "skills", "beta"))
        os.symlink(os.path.join(self.install, "skills", "alpha"),
                   os.path.join(pi, "alpha"))
        os.symlink(os.path.join(self.install, "skills", "beta"),
                   os.path.join(self.claude, "skills", "beta"))
        self.env["PI_CODING_AGENT_DIR"] = os.path.dirname(os.path.dirname(pi))
        rc = setup.cmd_uninstall(self.env, dry=False, hooks=[])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.islink(os.path.join(self.claude, "skills", "alpha")))
        self.assertTrue(os.path.islink(os.path.join(self.claude, "skills", "beta")))
        self.assertTrue(os.path.islink(os.path.join(pi, "alpha")))

    def test_removes_ai_kit_links_keeps_foreign_and_install(self):
        rc = setup.cmd_uninstall(self.env, dry=False)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "skills", "alpha")))
        self.assertTrue(os.path.lexists(os.path.join(self.claude, "skills", "foreign")))
        self.assertTrue(os.path.isdir(self.install))


    def test_unreadable_settings_or_failed_write_exits_nonzero(self):
        settings = os.path.join(self.claude, "settings.json")
        with open(settings, "w", encoding="utf-8") as f:
            f.write("{not json")
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = setup.cmd_uninstall(self.env, dry=False)
        self.assertEqual(rc, 1)
        self.assertIn(settings, err.getvalue())
        self.assertIn("statusLine left as is", err.getvalue())
        with open(settings, "w", encoding="utf-8") as f:
            command = "python3 " + shlex.quote(self.install + "/tools/claude-status-line.py")
            json.dump({"statusLine": {"type": "command", "command": command}}, f)
        err = io.StringIO()
        with mock.patch.object(setup.os, "replace", side_effect=OSError("boom")), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = setup.cmd_uninstall(self.env, dry=False)
        self.assertEqual(rc, 1)
        self.assertIn("failed to write", err.getvalue())


class TestCmdDelegation(unittest.TestCase):
    def test_doctor_shells_out_to_status_line(self):
        env = {"HOME": "/h", "AI_KIT_DIR": "/i"}
        with mock.patch.object(setup.subprocess, "call", return_value=0) as call:
            rc = setup.cmd_doctor(env)
        self.assertEqual(rc, 0)
        args = call.call_args[0][0]
        self.assertIn("/i/tools/statusline-doctor.py", args)
        self.assertIn("--doctor", args)
        # Validate under the SAME interpreter the wizard writes/validates with,
        # not a bare "python3" that PATH might resolve to a different venv.
        self.assertEqual(args[0], sys.executable)

    def test_check_shells_out_with_check_flag(self):
        env = {"HOME": "/h", "AI_KIT_DIR": "/i"}
        with mock.patch.object(setup.subprocess, "call", return_value=2) as call:
            rc = setup.cmd_check(env)
        self.assertEqual(rc, 2)
        self.assertIn("--check", call.call_args[0][0])
        self.assertEqual(call.call_args[0][0][0], sys.executable)


class TestOpenTty(unittest.TestCase):
    def test_dev_tty_opened_getpass_style(self):
        # /dev/tty must be opened via os.open + FileIO/TextIOWrapper (NOT
        # builtin open("r+"), which raises "not seekable" on every terminal).
        sentinel = object()
        with mock.patch.object(setup.os, "open", return_value=7) as osopen, \
             mock.patch.object(setup.io, "FileIO") as fileio, \
             mock.patch.object(setup.io, "TextIOWrapper",
                               return_value=sentinel) as wrapper:
            self.assertIs(setup.open_tty(), sentinel)
            osopen.assert_called_once_with(
                "/dev/tty", setup.os.O_RDWR | setup.os.O_NOCTTY
            )
            fileio.assert_called_once_with(7, "r+")
            self.assertIs(wrapper.call_args.args[0], fileio.return_value)

    def test_falls_back_to_std_streams_when_both_are_ttys(self):
        with mock.patch.object(setup.os, "open",
                               side_effect=OSError(6, "No such device")), \
             mock.patch.object(setup.sys, "stdin")  as si, \
             mock.patch.object(setup.sys, "stdout") as so:
            si.isatty.return_value = True
            so.isatty.return_value = True
            tty = setup.open_tty()
            self.assertIsNotNone(tty)            # a usable interactive stream
            self.assertTrue(setup.is_interactive(tty))

    def test_none_when_dev_tty_fails_and_stdin_is_pipe(self):
        # curl | bash WITHOUT a controlling terminal: /dev/tty open fails and
        # stdin is the script pipe → not interactive → fail closed.
        with mock.patch.object(setup.os, "open",
                               side_effect=OSError(6, "No such device")), \
             mock.patch.object(setup.sys, "stdin")  as si, \
             mock.patch.object(setup.sys, "stdout") as so:
            si.isatty.return_value = False
            so.isatty.return_value = True
            self.assertIsNone(setup.open_tty())

    def test_none_when_nothing_is_a_tty(self):
        with mock.patch.object(setup.os, "open",
                               side_effect=OSError(6, "No such device")), \
             mock.patch.object(setup.sys, "stdin")  as si, \
             mock.patch.object(setup.sys, "stdout") as so:
            si.isatty.return_value = False
            so.isatty.return_value = False
            self.assertIsNone(setup.open_tty())


class TestStdinOnTty(unittest.TestCase):
    """stdin_on_tty() points fd 0 at /dev/tty when stdin is not a TTY
    (the curl | bash shape), and restores it afterwards."""

    def test_noop_when_stdin_already_tty(self):
        # A direct terminal run (or the PTY tests): fd 0 is already a TTY, so
        # the helper must NOT touch the fds at all.
        with mock.patch.object(setup.os, "isatty", return_value=True) as isatty, \
             mock.patch.object(setup.os, "open") as op, \
             mock.patch.object(setup.os, "dup2") as dup2:
            with setup.stdin_on_tty():
                pass
            isatty.assert_called_once_with(0)
            op.assert_not_called()
            dup2.assert_not_called()

    def test_redirects_and_restores_when_stdin_not_tty(self):
        # curl | bash: fd 0 is the script pipe. The helper opens /dev/tty, dup2s
        # it onto fd 0 for the body, then restores the saved fd 0 on exit.
        order = []
        with mock.patch.object(setup.os, "isatty", return_value=False), \
             mock.patch.object(setup.os, "open", return_value=7) as op, \
             mock.patch.object(setup.os, "dup", return_value=9) as dup, \
             mock.patch.object(setup.os, "dup2",
                               side_effect=lambda a, b: order.append((a, b))), \
             mock.patch.object(setup.os, "close",
                               side_effect=lambda fd: order.append(("close", fd))):
            with setup.stdin_on_tty():
                # inside the body: /dev/tty (fd 7) is now fd 0; saved fd is 9.
                self.assertIn((7, 0), order)        # redirected before yield
                self.assertNotIn((9, 0), order)     # not yet restored
            op.assert_called_once_with("/dev/tty", os.O_RDWR | os.O_NOCTTY)
            dup.assert_called_once_with(0)          # saved the original fd 0
            self.assertEqual(order[-2:], [(9, 0), ("close", 9)])  # restore + close saved

    def test_restores_on_exception(self):
        # The finally must restore fd 0 even when the body raises.
        order = []
        with mock.patch.object(setup.os, "isatty", return_value=False), \
             mock.patch.object(setup.os, "open", return_value=7), \
             mock.patch.object(setup.os, "dup", return_value=9), \
             mock.patch.object(setup.os, "dup2",
                               side_effect=lambda a, b: order.append((a, b))), \
             mock.patch.object(setup.os, "close",
                               side_effect=lambda fd: order.append(("close", fd))):
            with self.assertRaises(ValueError), setup.stdin_on_tty():
                raise ValueError("boom")
            self.assertEqual(order[-2:], [(9, 0), ("close", 9)])  # restored despite raise

    def test_proceeds_when_dev_tty_unavailable(self):
        # No controlling terminal at all (require_tty fails closed upstream):
        # the helper must not crash — it yields without redirecting.
        with mock.patch.object(setup.os, "isatty", return_value=False), \
             mock.patch.object(setup.os, "open",
                               side_effect=OSError(6, "No such device")), \
             mock.patch.object(setup.os, "dup2") as dup2:
            with setup.stdin_on_tty():
                pass
            dup2.assert_not_called()


class TestFailClosed(unittest.TestCase):
    def test_install_exits_nonzero_when_no_tty(self):
        # The ambient real-home guard returns 2 before the tty check this test owns.
        with mock.patch.dict(os.environ, {"AI_KIT_REFUSE_REAL_HOME": "0"}), \
             mock.patch.object(setup, "ensure_rich_runtime"), \
             mock.patch.object(setup, "open_tty", return_value=None), \
             mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            with self.assertRaises(SystemExit) as cm:
                setup.main(["install"])
            self.assertEqual(cm.exception.code, 2)
            self.assertIn("terminal", err.getvalue().lower())

    def test_reconfigure_exits_nonzero_when_no_tty(self):
        with mock.patch.dict(os.environ, {"AI_KIT_REFUSE_REAL_HOME": "0"}), \
             mock.patch.object(setup, "ensure_rich_runtime"), \
             mock.patch.object(setup, "open_tty", return_value=None), \
             mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            with self.assertRaises(SystemExit) as cm:
                setup.main(["reconfigure"])
            self.assertEqual(cm.exception.code, 2)
            self.assertIn("terminal", err.getvalue().lower())


class TestHeadlessSummary(unittest.TestCase):
    def test_nothing_requested_message(self):
        msg = setup._headless_summary(False, False, setup.new_counts())
        self.assertIn("nothing requested", msg)

    def test_skills_matched_nothing_is_distinct_from_nothing_requested(self):
        msg = setup._headless_summary(True, True, setup.new_counts())
        self.assertIn("matched no valid names", msg)
        self.assertNotIn("nothing requested", msg)

    def test_counts_summary_reports_every_counter(self):
        counts = setup.new_counts()
        counts.update({"linked": 2, "relinked": 1, "skip_foreign": 1, "skip_real": 3})
        msg = setup._headless_summary(True, False, counts)
        for token in ("2 linked", "1 relinked", "1 foreign-skipped", "3 real-skipped"):
            self.assertIn(token, msg)


class TestHeadlessInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install_dir = os.path.join(self.tmp, "install")
        self.claude_dir = os.path.join(self.tmp, "claude")
        self.cursor_dir = os.path.join(self.tmp, "cursor")
        skill_dir = os.path.join(self.install_dir, "skills", "alpha")
        os.makedirs(skill_dir)
        open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8").close()
        os.makedirs(os.path.join(self.install_dir, "tools", "hooks"), exist_ok=True)
        for hook in ("claude_session_start.py", "cursor_session_start.py",
                     "claude_tool_advisor.py", "claude_tool_reminder.py",
                     "claude_decision_probe.py"):
            open(os.path.join(self.install_dir, "tools", "hooks", hook),
                 "w", encoding="utf-8").close()
        pi_hooks = os.path.join(self.install_dir, "tools", "hooks", "pi")
        os.makedirs(pi_hooks, exist_ok=True)
        for hook in ("ai-kit-tool-advisor.ts", "ai-kit-tool-reminder.ts"):
            open(os.path.join(pi_hooks, hook), "w", encoding="utf-8").close()
        open(os.path.join(self.install_dir, "tools", "claude-status-line.py"),
             "w", encoding="utf-8").close()
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install_dir,
                    "CLAUDE_CONFIG_DIR": self.claude_dir,
                    "CURSOR_CONFIG_DIR": self.cursor_dir,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}

    def test_bare_headless_links_and_wires_nothing(self):
        rc = setup.cmd_install_headless(self.env, False, None, False, False)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.isdir(os.path.join(self.claude_dir, "skills")))

    def test_headless_with_skills_all_links_everything(self):
        rc = setup.cmd_install_headless(self.env, False, "all", False, False)
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.islink(os.path.join(self.claude_dir, "skills", "alpha")))

    def test_headless_unknown_skill_warns_but_exits_zero(self):
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, "ghost", False, False)
        self.assertEqual(rc, 0)
        self.assertIn("ghost", buf.getvalue())

    def test_setup_links_no_typesafe_ai_skill(self):
        # SPEC R8 / D-09: ai-kit never installs the official skill, so the entries built from
        # this repo's skills/ hold no typesafe-ai name, and a headless --skills typesafe-ai
        # warns about an unknown skill and exits 0.
        entries = setup.enumerate_entries(_REPO_ROOT)
        self.assertNotIn("typesafe-ai", {name for name, _ in entries["skills"]})
        self.assertEqual(setup.resolve_skills_flag("typesafe-ai", entries),
                         (set(), ["typesafe-ai"]))
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, "typesafe-ai", False, False)
        self.assertEqual(rc, 0)
        self.assertIn("typesafe-ai", buf.getvalue())

    def test_headless_all_unknown_skills_is_not_reported_as_bare(self):
        # --skills ghost (no valid names at all) must say so distinctly, not
        # print the same "nothing requested" line bare --headless prints.
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            rc = setup.cmd_install_headless(self.env, False, "ghost", False, False)
        self.assertEqual(rc, 0)
        self.assertNotIn("nothing requested", buf_out.getvalue())

    def test_requested_skill_blocked_by_foreign_symlink_is_nonzero(self):
        # link_one reports this through counts["skip_foreign"], never by raising.
        # The skill WAS requested and is NOT linked → exit 1 per the contract.
        link = os.path.join(self.claude_dir, "skills", "alpha")
        os.makedirs(os.path.dirname(link))
        os.symlink(os.path.join(self.tmp, "somewhere-else"), link)
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, "alpha", False, False)
        self.assertEqual(rc, 1)
        self.assertEqual(os.readlink(link), os.path.join(self.tmp, "somewhere-else"))
        self.assertIn("foreign", buf.getvalue())

    def test_requested_skill_blocked_by_real_file_is_nonzero(self):
        link = os.path.join(self.claude_dir, "skills", "alpha")
        os.makedirs(os.path.dirname(link))
        with open(link, "w", encoding="utf-8") as f:
            f.write("KEEP-ME\n")
        with contextlib.redirect_stderr(io.StringIO()):
            rc = setup.cmd_install_headless(self.env, False, "alpha", False, False)
        self.assertEqual(rc, 1)
        self.assertFalse(os.path.islink(link))
        with open(link, encoding="utf-8") as f:
            self.assertEqual(f.read(), "KEEP-ME\n")

    def test_unrequested_skill_conflict_does_not_affect_exit_code(self):
        # A conflict on a skill nobody asked for must not turn into exit 1: only
        # REQUESTED-and-unlinked is a failure. 'alpha' is requested and links
        # fine; the blocked path belongs to a skill outside the request.
        other = os.path.join(self.install_dir, "skills", "beta")
        os.makedirs(other)
        open(os.path.join(other, "SKILL.md"), "w", encoding="utf-8").close()
        link = os.path.join(self.claude_dir, "skills", "beta")
        os.makedirs(os.path.dirname(link))
        with open(link, "w", encoding="utf-8") as f:
            f.write("KEEP-ME\n")
        rc = setup.cmd_install_headless(self.env, False, "alpha", False, False)
        self.assertEqual(rc, 0)

    def test_headless_with_statusline_wires_and_renders_new_entry(self):
        os.makedirs(self.claude_dir, exist_ok=True)
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        render_env = {**self.env, "AI_KIT_DIR": repo}
        rc = setup.cmd_install_headless(render_env, False, None, True, False)
        self.assertEqual(rc, 0)
        with open(os.path.join(self.claude_dir, "settings.json"), encoding="utf-8") as f:
            data = json.load(f)
        command = data["statusLine"]["command"]
        self.assertIn("claude-status-line.py", command)
        with open(SAMPLE_INPUT, encoding="utf-8") as handle:
            payload = handle.read()
        proc = subprocess.run(
            [sys.executable, "-S", setup.resolve_paths(render_env).status_line],
            input=payload, text=True, capture_output=True,
            env={**os.environ, "HOME": self.tmp,
                 "XDG_CACHE_HOME": os.path.join(self.tmp, ".cache")}, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.strip())

    def test_headless_statusline_absent_claude_dir_skips_and_creates_nothing(self):
        # self.claude_dir is NOT created: Claude Code is not installed here, so
        # --with-statusline is a benign exit-0 skip that must NOT materialize
        # ~/.claude/settings.json — parity with wire_hook_claude's documented
        # "never materializes settings.json when the parent dir is absent"
        # (guard at tools/setup.py:1511-1513). Without _headless_wire_statusline's
        # guard, _atomic_write_json's os.makedirs(os.path.dirname(path) or ".",
        # exist_ok=True) (tools/setup.py:1395) would create the whole tree.
        self.assertFalse(os.path.exists(self.claude_dir))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = setup.cmd_install_headless(self.env, False, None, True, False)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.claude_dir))
        self.assertIn("no claude dir", out.getvalue())

    def test_headless_statusline_and_hooks_agree_on_absent_host(self):
        # The two wiring flags must classify host absence identically: both are
        # benign exit-0 skips that create nothing.
        self.assertFalse(os.path.exists(self.claude_dir))
        with contextlib.redirect_stdout(io.StringIO()):
            rc = setup.cmd_install_headless(self.env, False, None, True, True)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.claude_dir))

    def test_headless_statusline_refusal_on_foreign_command_is_nonzero(self):
        os.makedirs(self.claude_dir, exist_ok=True)
        settings = os.path.join(self.claude_dir, "settings.json")
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": "/usr/bin/mybar"}}, f)
        rc = setup.cmd_install_headless(self.env, False, None, True, False)
        self.assertEqual(rc, 1)
        with open(settings, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["statusLine"]["command"], "/usr/bin/mybar")

    def test_headless_statusline_refusal_on_foreign_string_command_is_nonzero(self):
        # Foreign statusLine as a bare string (the other shape Claude Code
        # supports, per detect_statusline) must be refused too, not overwritten.
        os.makedirs(self.claude_dir, exist_ok=True)
        settings = os.path.join(self.claude_dir, "settings.json")
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": "/usr/bin/mybar"}, f)
        rc = setup.cmd_install_headless(self.env, False, None, True, False)
        self.assertEqual(rc, 1)
        with open(settings, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["statusLine"], "/usr/bin/mybar")

    def test_headless_statusline_unsupported_shape_is_nonzero(self):
        # Task 1's unsupported-shape refusal, seen through the exit code.
        os.makedirs(self.claude_dir, exist_ok=True)
        settings = os.path.join(self.claude_dir, "settings.json")
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": 1}}, f)
        with contextlib.redirect_stderr(io.StringIO()):
            rc = setup.cmd_install_headless(self.env, False, None, True, False)
        self.assertEqual(rc, 1)
        with open(settings, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["statusLine"]["command"], 1)

    def test_headless_statusline_unparseable_settings_is_nonzero(self):
        os.makedirs(self.claude_dir, exist_ok=True)
        with open(os.path.join(self.claude_dir, "settings.json"), "w",
                  encoding="utf-8") as f:
            f.write("{ not json\n")
        rc = setup.cmd_install_headless(self.env, False, None, True, False)
        self.assertEqual(rc, 1)

    def test_headless_bare_with_hooks_wires_the_defaults(self):
        os.makedirs(self.claude_dir, exist_ok=True)
        os.makedirs(os.path.join(self.tmp, ".cursor"), exist_ok=True)
        rc = setup.cmd_install_headless(self.env, False, None, False, True)
        self.assertEqual(rc, 0)
        with open(os.path.join(self.claude_dir, "settings.json"), encoding="utf-8") as f:
            data = json.load(f)
        events = data["hooks"]
        self.assertEqual(set(events), {"SessionStart", "PreToolUse", "PostToolUse",
                                       "PostToolUseFailure", "Stop", "SubagentStop"})
        self.assertFalse(any(entry.get("matcher") == "startup" for entry in
                             events["SessionStart"]))
        with open(os.path.join(self.tmp, ".cursor", "hooks.json"), encoding="utf-8") as f:
            cdata = json.load(f)
        self.assertEqual(len(cdata["hooks"]["sessionStart"]), 1)
        pi = setup.resolve_paths(self.env).pi_dir
        os.makedirs(pi)
        rc = setup.cmd_install_headless(self.env, False, None, False, True)
        self.assertEqual(rc, 0)
        for link in ("ai-kit-tool-advisor.ts", "ai-kit-tool-reminder.ts"):
            self.assertTrue(os.path.islink(os.path.join(pi, "extensions", link)))

    def test_headless_with_hooks_missing_host_dirs_is_still_exit_zero(self):
        # Neither self.claude_dir nor self.cursor_dir is created — both hosts
        # "not installed on this machine" is an expected skip, not a failure.
        rc = setup.cmd_install_headless(self.env, False, None, False, True)
        self.assertEqual(rc, 0)

    def test_headless_with_hooks_malformed_claude_settings_is_nonzero(self):
        os.makedirs(self.claude_dir, exist_ok=True)
        os.makedirs(self.cursor_dir, exist_ok=True)
        with open(os.path.join(self.claude_dir, "settings.json"), "w",
                  encoding="utf-8") as f:
            f.write("{ not json\n")
        rc = setup.cmd_install_headless(self.env, False, None, False, True)
        self.assertEqual(rc, 1)

    def test_one_failure_does_not_skip_the_other_requested_work(self):
        # A refused statusLine must not short-circuit --skills: both are
        # attempted, the skill links, and the run still exits 1.
        os.makedirs(self.claude_dir, exist_ok=True)
        with open(os.path.join(self.claude_dir, "settings.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"statusLine": "/usr/bin/mybar"}, f)
        with contextlib.redirect_stderr(io.StringIO()):
            rc = setup.cmd_install_headless(self.env, False, "all", True, False)
        self.assertEqual(rc, 1)
        self.assertTrue(os.path.islink(os.path.join(self.claude_dir, "skills", "alpha")))

    def test_dry_run_makes_no_filesystem_changes(self):
        rc = setup.cmd_install_headless(self.env, True, "all", False, False)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.lexists(os.path.join(self.claude_dir, "skills", "alpha")))

    def test_resolve_paths_failure_is_reported_and_nonzero(self):
        # Defensive-boundary test only: resolve_paths (tools/setup.py:49-77) is
        # pure env.get + os.path.join and cannot raise OSError for real, so this
        # asserts the shape of the try/except, not a reachable failure mode. The
        # reachable one is the enumerate_entries test below (os.path.isdir /
        # os.listdir, tools/setup.py:605-606). Keep both: this one pins that
        # resolve_paths stays INSIDE the boundary if it ever grows I/O.
        buf = io.StringIO()
        with mock.patch.object(setup, "resolve_paths", side_effect=OSError("boom")), \
             contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, None, False, False)
        self.assertEqual(rc, 1)
        self.assertIn("boom", buf.getvalue())

    def test_enumerate_entries_failure_is_reported_and_nonzero(self):
        buf = io.StringIO()
        with mock.patch.object(setup, "enumerate_entries", side_effect=OSError("boom")), \
             contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, None, False, False)
        self.assertEqual(rc, 1)
        self.assertIn("boom", buf.getvalue())

    def test_headless_skill_link_failure_is_reported_and_nonzero(self):
        buf = io.StringIO()
        with mock.patch.object(setup, "apply_additive_skills",
                                side_effect=OSError("permission denied")), \
             contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, "all", False, False)
        self.assertEqual(rc, 1)
        self.assertIn("permission denied", buf.getvalue())

    def test_headless_with_examples_installs_segments(self):
        with mock.patch.object(setup, "discover_example_segments",
                                return_value=[{"id": "system_memory",
                                               "filename": "system_memory",
                                               "path": "/x"}]), \
             mock.patch.object(setup, "install_example_segments",
                                return_value=["system_memory"]) as install_mock:
            rc = setup.cmd_install_headless(self.env, False, None, False, False,
                                             examples_flag="all")
        self.assertEqual(rc, 0)
        install_mock.assert_called_once()

    def test_headless_examples_makedirs_oserror_is_reported_and_nonzero(self):
        # install_example_segments' own os.makedirs(seg_dir) can raise — an
        # explicitly requested install that did not happen is exit 1.
        buf = io.StringIO()
        with mock.patch.object(setup, "discover_example_segments",
                                return_value=[{"id": "system_memory",
                                               "filename": "system_memory",
                                               "path": "/x"}]), \
             mock.patch.object(setup, "install_example_segments",
                                side_effect=OSError("read-only file system")), \
             contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, None, False, False,
                                             examples_flag="all")
        self.assertEqual(rc, 1)
        self.assertIn("read-only file system", buf.getvalue())

    def test_headless_examples_partial_install_is_nonzero(self):
        # Two picked, one installed: install_example_segments skips a provider
        # it cannot read or write and returns only the ids it managed.
        buf = io.StringIO()
        picked = [{"id": "a", "filename": "a", "path": "/x/a"},
                  {"id": "b", "filename": "b", "path": "/x/b"}]
        with mock.patch.object(setup, "discover_example_segments", return_value=picked), \
             mock.patch.object(setup, "install_example_segments", return_value=["a"]), \
             contextlib.redirect_stderr(buf):
            rc = setup.cmd_install_headless(self.env, False, None, False, False,
                                             examples_flag="all")
        self.assertEqual(rc, 1)
        self.assertIn("skipped", buf.getvalue())

    def test_headless_examples_none_installs_nothing_and_exits_zero(self):
        with mock.patch.object(setup, "discover_example_segments",
                                return_value=[{"id": "a", "filename": "a",
                                               "path": "/x/a"}]), \
             mock.patch.object(setup, "install_example_segments") as install_mock:
            rc = setup.cmd_install_headless(self.env, False, None, False, False,
                                             examples_flag="none")
        self.assertEqual(rc, 0)
        install_mock.assert_not_called()

    def test_headless_examples_dry_run_does_not_install(self):
        with mock.patch.object(setup, "discover_example_segments",
                                return_value=[{"id": "a", "filename": "a",
                                               "path": "/x/a"}]), \
             mock.patch.object(setup, "install_example_segments") as install_mock:
            rc = setup.cmd_install_headless(self.env, True, None, False, False,
                                             examples_flag="all")
        self.assertEqual(rc, 0)
        install_mock.assert_not_called()

    def test_headless_bare_examples_counts_as_requested_not_bare_noop(self):
        buf = io.StringIO()
        with mock.patch.object(setup, "discover_example_segments", return_value=[]), \
             contextlib.redirect_stdout(buf):
            rc = setup.cmd_install_headless(self.env, False, None, False, False,
                                             examples_flag="none")
        self.assertEqual(rc, 0)
        self.assertNotIn("nothing requested", buf.getvalue())


class TestHeadlessMainDispatch(unittest.TestCase):
    """Exercises --headless through main(), not cmd_install_headless() directly --
    this is what actually proves the CLI bypasses ensure_rich_runtime/open_tty/
    require_tty, which calling cmd_install_headless() in isolation cannot show."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install_dir = os.path.join(self.tmp, "install")
        self.claude_dir = os.path.join(self.tmp, "claude")
        skill_dir = os.path.join(self.install_dir, "skills", "alpha")
        os.makedirs(skill_dir)
        open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8").close()
        self.env_patch = mock.patch.dict(
            os.environ,
            {"HOME": self.tmp, "AI_KIT_DIR": self.install_dir,
             "CLAUDE_CONFIG_DIR": self.claude_dir},
            clear=True)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)

    def test_refuse_real_home_guard_blocks_writes_only_on_the_real_home(self):
        real = os.path.join(self.tmp, "realhome")
        os.makedirs(real)
        fake_pw = mock.MagicMock(pw_dir=real)
        with mock.patch("pwd.getpwuid", return_value=fake_pw), \
             mock.patch.object(setup, "cmd_install_headless", return_value=0) as run:
            with mock.patch.dict(os.environ, {"AI_KIT_REFUSE_REAL_HOME": "1", "HOME": real}), \
                 contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(setup.main(["install", "--headless", "--skills", "all"]), 2)
            self.assertIn("AI_KIT_REFUSE_REAL_HOME", err.getvalue())
            run.assert_not_called()
            # A dry run, a scratch HOME, or the guard unset still proceed.
            with mock.patch.dict(os.environ, {"AI_KIT_REFUSE_REAL_HOME": "1", "HOME": real}):
                self.assertEqual(setup.main(["install", "--headless", "--skills", "all",
                                             "--dry-run"]), 0)
            with mock.patch.dict(os.environ, {"AI_KIT_REFUSE_REAL_HOME": "1"}):
                self.assertEqual(setup.main(["install", "--headless", "--skills", "all"]), 0)
            with mock.patch.dict(os.environ, {"HOME": real}):
                self.assertEqual(setup.main(["install", "--headless", "--skills", "all"]), 0)
        self.assertEqual(run.call_count, 3)

    def test_headless_install_skips_ensure_rich_runtime_and_tty(self):
        with mock.patch.object(setup, "ensure_rich_runtime") as ensure_rt, \
             mock.patch.object(setup, "open_tty") as open_tty, \
             mock.patch.object(setup, "require_tty") as require_tty:
            rc = setup.main(["install", "--headless", "--skills", "all"])
        self.assertEqual(rc, 0)
        ensure_rt.assert_not_called()
        open_tty.assert_not_called()
        require_tty.assert_not_called()
        self.assertTrue(os.path.islink(os.path.join(self.claude_dir, "skills", "alpha")))

    def test_headless_reconfigure_also_bypasses_tty(self):
        with mock.patch.object(setup, "ensure_rich_runtime") as ensure_rt, \
             mock.patch.object(setup, "require_tty") as require_tty:
            rc = setup.main(["reconfigure", "--headless"])
        self.assertEqual(rc, 0)
        ensure_rt.assert_not_called()
        require_tty.assert_not_called()

    def test_skills_flag_without_headless_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            setup.main(["install", "--skills", "all"])
        self.assertEqual(ctx.exception.code, 2)

    def test_with_statusline_flag_without_headless_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            setup.main(["install", "--with-statusline"])
        self.assertEqual(ctx.exception.code, 2)

    def test_with_hooks_flag_without_headless_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            setup.main(["install", "--with-hooks"])
        self.assertEqual(ctx.exception.code, 2)

    def test_headless_examples_flag_threads_through(self):
        with mock.patch.object(setup, "cmd_install_headless", return_value=0) as headless_mock:
            rc = setup.main(["install", "--headless", "--examples", "all"])
        self.assertEqual(rc, 0)
        headless_mock.assert_called_once_with(
            mock.ANY, False, None, False, False, examples_flag="all",
            replace_existing=False, with_global_rules=False)

    def test_headless_propagates_the_nonzero_exit_code(self):
        with mock.patch.object(setup, "cmd_install_headless", return_value=1):
            rc = setup.main(["install", "--headless", "--with-statusline"])
        self.assertEqual(rc, 1)

    def test_headless_on_doctor_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            setup.main(["doctor", "--headless"])
        self.assertEqual(ctx.exception.code, 2)

    def test_headless_with_config_doctor_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            setup.main(["install", "--headless", "--config-doctor"])
        self.assertEqual(ctx.exception.code, 2)

    def test_runtime_gate_still_runs_before_the_tty_gate_without_headless(self):
        # ensure_rich_runtime MUST be mocked out (as TestFailClosed does): main()
        # calls it first, and under the system python3 that `make test` uses
        # textual is absent, so a real call would sys.exit(3) or re-exec under uv
        # and never reach the TTY gate. open_tty MUST be mocked too, for the same
        # reason TestFailClosed and test_main_parses_examples_flag mock it: an
        # unmocked call opens a real /dev/tty when the suite runs in a terminal,
        # and the mocked-out require_tty would never close the handle.
        order = []
        with mock.patch.object(setup, "ensure_rich_runtime",
                                side_effect=lambda *_a: order.append("runtime")), \
             mock.patch.object(setup, "open_tty",
                                side_effect=lambda: order.append("tty") or None), \
             contextlib.redirect_stderr(io.StringIO()), \
             self.assertRaises(SystemExit):
            setup.main(["install"])
        self.assertEqual(order, ["runtime", "tty"])


class TestUvBootstrap(unittest.TestCase):
    def test_returns_quietly_when_textual_importable(self):
        with mock.patch.object(setup, "_textual_importable", return_value=True), \
             mock.patch.object(setup, "_reexec_under_uv") as rx:
            setup.ensure_rich_runtime({"AI_KIT_UV_REEXEC": "1"})
            rx.assert_not_called()

    def test_reexecs_once_when_uv_present_and_textual_missing(self):
        with mock.patch.object(setup, "_textual_importable", return_value=False), \
             mock.patch.object(setup, "_have_uv", return_value="/usr/bin/uv"), \
             mock.patch.object(setup, "_reexec_under_uv", side_effect=SystemExit(0)) as rx:
            with self.assertRaises(SystemExit):
                setup.ensure_rich_runtime({})        # marker absent → may re-exec
            rx.assert_called_once_with("/usr/bin/uv")

    def test_no_reexec_loop_when_marker_already_set(self):
        # Under uv (marker set) but textual STILL missing → fail closed, never loop.
        with mock.patch.object(setup, "_textual_importable", return_value=False), \
             mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            with self.assertRaises(SystemExit) as cm:
                setup.ensure_rich_runtime({"AI_KIT_UV_REEXEC": "1"})
            self.assertEqual(cm.exception.code, 3)
            self.assertIn("textual", err.getvalue().lower())

    def test_exits_when_uv_missing_and_consent_declined(self):
        with mock.patch.object(setup, "_textual_importable", return_value=False), \
             mock.patch.object(setup, "_have_uv", return_value=None), \
             mock.patch.object(setup, "open_tty", return_value=io.StringIO("n\n")), \
             mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as cm:
                setup.ensure_rich_runtime({})
            self.assertEqual(cm.exception.code, 3)

    def test_exits_3_when_uv_missing_and_no_tty(self):
        # No tty available → fail closed with uv-specific message, not generic require_tty.
        with mock.patch.object(setup, "_textual_importable", return_value=False), \
             mock.patch.object(setup, "_have_uv", return_value=None), \
             mock.patch.object(setup, "open_tty", return_value=None), \
             mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            with self.assertRaises(SystemExit) as cm:
                setup.ensure_rich_runtime({})
            self.assertEqual(cm.exception.code, 3)
            self.assertIn("uv", err.getvalue().lower())
            self.assertIn("terminal", err.getvalue().lower())

    def test_reexecs_once_after_successful_install(self):
        # uv absent → _install_uv returns True → re-resolve finds uv → reexec called once.
        uv_after_install = "/home/user/.local/bin/uv"
        have_uv_calls = iter([None, uv_after_install])
        with mock.patch.object(setup, "_textual_importable", return_value=False), \
             mock.patch.object(setup, "_have_uv", side_effect=have_uv_calls), \
             mock.patch.object(setup, "open_tty", return_value=io.StringIO("y\n")), \
             mock.patch.object(setup, "_install_uv", return_value=True), \
             mock.patch.object(setup, "_reexec_under_uv", side_effect=SystemExit(0)) as rx:
            with self.assertRaises(SystemExit):
                setup.ensure_rich_runtime({})
            rx.assert_called_once_with(uv_after_install)


class TestLayoutModel(unittest.TestCase):
    """T3.1: layout-model adapters — off_tray and layout_move."""

    def _state(self):
        # Three layout lines; "cost" is OFF and not in any line (off-tray).
        return {
            "segments": {"path": True, "model": True, "cost": False},
            "layout": [
                {"min_rows": 0,  "segments": ["path"]},
                {"min_rows": 20, "segments": ["model"]},
            ],
            "dirty": False,
        }

    # ---- off_tray --------------------------------------------------------

    def test_off_tray_returns_toggled_off_segments(self):
        st = self._state()
        tray = setup.off_tray(st)
        self.assertIn("cost", tray)
        self.assertNotIn("path", tray)
        self.assertNotIn("model", tray)

    def test_off_tray_stable_order(self):
        # off_tray returns a list (stable order; repeated calls agree)
        st = self._state()
        self.assertEqual(setup.off_tray(st), setup.off_tray(st))

    def test_off_tray_empty_when_all_on(self):
        st = self._state()
        st["segments"]["cost"] = True
        self.assertEqual(setup.off_tray(st), [])

    # ---- brief's three pinned tests ---------------------------------------

    def test_left_right_reorders_within_line(self):
        st = self._state()
        st["layout"][0]["segments"] = ["path", "model"]
        st2, err = setup.layout_move(st, "model", "left")
        self.assertIsNone(err)
        self.assertEqual(st2["layout"][0]["segments"], ["model", "path"])

    def test_up_from_top_line_sends_to_off_tray(self):
        st2, err = setup.layout_move(self._state(), "path", "up")
        self.assertIsNone(err)
        self.assertIn("path", setup.off_tray(st2))
        self.assertFalse(st2["segments"]["path"])

    def test_min_width_gate_preserved_on_move(self):
        # "model" is on line 2 (index 1); moving up lands on line 1 (index 0).
        st2, _ = setup.layout_move(self._state(), "model", "up")
        self.assertEqual([ln["min_rows"] for ln in st2["layout"]], [0, 20])

    # ---- additional coverage ----------------------------------------------

    def test_up_from_middle_line_lands_on_previous_not_tray(self):
        # "model" is on line index 1; moving up → line index 0, still on.
        st2, err = setup.layout_move(self._state(), "model", "up")
        self.assertIsNone(err)
        self.assertIn("model", st2["layout"][0]["segments"])
        self.assertNotIn("model", st2["layout"][1]["segments"])
        self.assertNotIn("model", setup.off_tray(st2))
        self.assertTrue(st2["segments"]["model"])
        self.assertTrue(st2["dirty"])

    def test_down_from_off_tray_reactivates_onto_line_1(self):
        # "cost" is OFF (off-tray). Moving it down should re-activate it on line 0.
        st2, err = setup.layout_move(self._state(), "cost", "down")
        self.assertIsNone(err)
        self.assertIn("cost", st2["layout"][0]["segments"])
        self.assertTrue(st2["segments"]["cost"])
        self.assertNotIn("cost", setup.off_tray(st2))
        self.assertTrue(st2["dirty"])

    def test_down_from_non_last_line_moves_to_next_line(self):
        # "path" is on line 0; moving down → line 1.
        st2, err = setup.layout_move(self._state(), "path", "down")
        self.assertIsNone(err)
        self.assertIn("path", st2["layout"][1]["segments"])
        self.assertNotIn("path", st2["layout"][0]["segments"])
        self.assertTrue(st2["dirty"])

    def test_down_from_last_line_is_noop_or_error(self):
        # "model" is on line 1 (the last line). down must return an error.
        import copy
        base = self._state()
        original = copy.deepcopy(base)
        st, err = setup.layout_move(base, "model", "down")
        self.assertIsNotNone(err)
        self.assertEqual(st, original)

    def test_right_at_end_of_line_is_noop_or_error(self):
        # "path" is the only segment on line 0; moving right must return an error.
        import copy
        base = self._state()
        original = copy.deepcopy(base)
        st, err = setup.layout_move(base, "path", "right")
        self.assertIsNotNone(err)
        self.assertEqual(st, original)

    def test_left_at_start_of_line_is_noop_or_error(self):
        # "path" is at position 0 on line 0; moving left must return an error.
        import copy
        base = self._state()
        original = copy.deepcopy(base)
        st, err = setup.layout_move(base, "path", "left")
        self.assertIsNotNone(err)
        self.assertEqual(st, original)

    def test_layout_move_down_from_tray_does_not_mutate_input(self):
        # Pure-function guard: down-from-tray path must not mutate the input state.
        import copy
        st = self._state()
        original = copy.deepcopy(st)
        setup.layout_move(st, "cost", "down")  # "cost" is OFF (off-tray)
        self.assertEqual(st, original)

    def test_round_trip_up_to_tray_then_down_restores_membership(self):
        # path: up → tray; then down → back on line 0.
        st1, _ = setup.layout_move(self._state(), "path", "up")
        self.assertIn("path", setup.off_tray(st1))
        st2, err = setup.layout_move(st1, "path", "down")
        self.assertIsNone(err)
        self.assertIn("path", st2["layout"][0]["segments"])
        self.assertTrue(st2["segments"]["path"])
        self.assertNotIn("path", setup.off_tray(st2))

    def test_layout_move_does_not_mutate_input(self):
        # Pure function: original state must be unchanged.
        import copy
        st = self._state()
        original = copy.deepcopy(st)
        setup.layout_move(st, "path", "up")
        self.assertEqual(st, original)

    def test_dirty_set_on_success(self):
        st = self._state()
        self.assertFalse(st["dirty"])
        st2, err = setup.layout_move(st, "model", "up")
        self.assertIsNone(err)
        self.assertTrue(st2["dirty"])

    def test_invalid_direction_returns_error(self):
        _, err = setup.layout_move(self._state(), "path", "sideways")
        self.assertIsNotNone(err)

    # ---- layout_toggle -------------------------------------------------------

    def test_toggle_on_to_off_seg_leaves_line(self):
        # "path" is ON (line 0). Toggle → moves to tray.
        st2, err = setup.layout_toggle(self._state(), "path")
        self.assertIsNone(err)
        self.assertNotIn("path", st2["layout"][0]["segments"])
        self.assertFalse(st2["segments"]["path"])
        self.assertIn("path", setup.off_tray(st2))
        self.assertTrue(st2["dirty"])

    def test_toggle_off_to_on_seg_appears_on_line_0(self):
        # "cost" is OFF (tray). Toggle → re-activates on line 0.
        st2, err = setup.layout_toggle(self._state(), "cost")
        self.assertIsNone(err)
        self.assertIn("cost", st2["layout"][0]["segments"])
        self.assertTrue(st2["segments"]["cost"])
        self.assertNotIn("cost", setup.off_tray(st2))
        self.assertTrue(st2["dirty"])

    def test_toggle_round_trip_restores_state(self):
        # Toggle "path" OFF then ON; membership should be restored (on line 0).
        base = self._state()
        st1, _ = setup.layout_toggle(base, "path")
        self.assertIn("path", setup.off_tray(st1))
        st2, err = setup.layout_toggle(st1, "path")
        self.assertIsNone(err)
        self.assertIn("path", st2["layout"][0]["segments"])
        self.assertTrue(st2["segments"]["path"])
        self.assertNotIn("path", setup.off_tray(st2))

    def test_toggle_preserves_min_rows(self):
        # min_rows must survive a toggle cycle.
        base = self._state()
        st1, _ = setup.layout_toggle(base, "model")   # ON→OFF
        self.assertEqual([ln["min_rows"] for ln in st1["layout"]], [0, 20])
        st2, _ = setup.layout_toggle(st1, "model")    # OFF→ON
        self.assertEqual([ln["min_rows"] for ln in st2["layout"]], [0, 20])

    def test_toggle_unknown_seg_returns_error(self):
        _, err = setup.layout_toggle(self._state(), "nonexistent")
        self.assertIsNotNone(err)
        self.assertIn("nonexistent", err)

    def test_toggle_does_not_mutate_input(self):
        # Pure function: original state must be unchanged after toggle.
        import copy
        st = self._state()
        original = copy.deepcopy(st)
        setup.layout_toggle(st, "path")
        self.assertEqual(st, original)

    def test_toggle_on_from_non_first_line(self):
        # "model" is ON on line 1 (not line 0). Toggle → tray regardless of line.
        st2, err = setup.layout_toggle(self._state(), "model")
        self.assertIsNone(err)
        self.assertNotIn("model", st2["layout"][1]["segments"])
        self.assertFalse(st2["segments"]["model"])
        self.assertIn("model", setup.off_tray(st2))


class TestRecoverIncompatibleConfig(unittest.TestCase):
    """_recover_incompatible_config backs up + regenerates a doctor-rejected config
    (e.g. a pre-rename ai-kit config with stale segment keys), and leaves a valid
    config untouched."""

    _REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _paths(self, cfg):
        import types as _types
        return _types.SimpleNamespace(
            config_toml=cfg,
            sample=os.path.join(self._REPO, "tools", "claude-statusline.toml.sample"),
            status_line=os.path.join(self._REPO, "tools", "claude-status-line.py"),
            settings=os.path.join(os.path.dirname(cfg), "settings.json"),
            statusline_doctor=os.path.join(self._REPO, "tools", "statusline-doctor.py"),
        )

    def _tmp_cfg(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        return os.path.join(d, "claude-statusline.toml")

    @staticmethod
    def _read(path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def _write(path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_valid_config_is_left_untouched(self):
        cfg = self._tmp_cfg()
        shutil.copy(self._paths(cfg).sample, cfg)
        before = self._read(cfg)
        self.assertFalse(setup._recover_incompatible_config(self._paths(cfg), dry=False))
        self.assertFalse(os.path.exists(cfg + ".bak"))
        self.assertEqual(self._read(cfg), before)

    def test_incompatible_config_backed_up_and_regenerated(self):
        import subprocess
        cfg = self._tmp_cfg()
        stale = "[segments]\nbranch = true\ndirty = false\n"   # pre-rename keys
        self._write(cfg, stale)
        self.assertTrue(setup._recover_incompatible_config(self._paths(cfg), dry=False))
        self.assertEqual(self._read(cfg + ".bak"), stale)     # original preserved
        rc = subprocess.run([sys.executable, "-S", self._paths(cfg).statusline_doctor,
                             "--check", cfg], check=False).returncode
        self.assertEqual(rc, 0)   # regenerated config is valid

    def test_missing_config_is_noop(self):
        cfg = self._tmp_cfg()
        self.assertFalse(setup._recover_incompatible_config(self._paths(cfg), dry=False))

    def test_dry_run_does_not_mutate(self):
        cfg = self._tmp_cfg()
        self._write(cfg, "[segments]\nbranch = true\n")
        self.assertTrue(setup._recover_incompatible_config(self._paths(cfg), dry=True))
        self.assertFalse(os.path.exists(cfg + ".bak"))     # dry: no write
        self.assertIn("branch", self._read(cfg))           # unchanged

    def test_live_file_is_never_written_in_place(self):
        # D-09: the regenerated recipe is published by rename; the live file is never the
        # destination of a copy or an in-place write.
        cfg = self._tmp_cfg()
        self._write(cfg, "[segments]\nbranch = true\n")
        real_copyfile = shutil.copyfile

        def guarded_copyfile(src, dst, *args, **kwargs):
            if os.path.realpath(dst) == os.path.realpath(cfg):
                raise AssertionError("live config written in place")
            return real_copyfile(src, dst, *args, **kwargs)

        with mock.patch.object(shutil, "copyfile", side_effect=guarded_copyfile):
            self.assertTrue(setup._recover_incompatible_config(self._paths(cfg), dry=False))
        rc = subprocess.run([sys.executable, "-S", self._paths(cfg).statusline_doctor,
                             "--check", cfg], check=False).returncode
        self.assertEqual(rc, 0)

    def test_interrupted_replace_keeps_the_live_file(self):
        cfg = self._tmp_cfg()
        stale = "[segments]\nbranch = true\n"
        self._write(cfg, stale)
        with mock.patch.object(os, "replace", side_effect=OSError("interrupted")), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertFalse(setup._recover_incompatible_config(self._paths(cfg), dry=False))
        self.assertEqual(self._read(cfg), stale)                 # live file unchanged
        self.assertTrue(os.path.exists(cfg + ".bak"))            # backup kept
        self.assertIn("warn: could not reset incompatible config", err.getvalue())
        leftovers = [name for name in os.listdir(os.path.dirname(cfg))
                     if name.endswith(".candidate")]
        self.assertEqual(leftovers, [])                          # no temp file left behind

    def test_recovery_keeps_the_file_mode(self):
        cfg = self._tmp_cfg()
        self._write(cfg, "[segments]\nbranch = true\n")
        os.chmod(cfg, 0o644)
        self.assertTrue(setup._recover_incompatible_config(self._paths(cfg), dry=False))
        self.assertEqual(stat.S_IMODE(os.stat(cfg).st_mode), 0o644)


class TestExternalSegmentToggle(unittest.TestCase):
    """User drop-in externals: discovered default-ON (mirroring the renderer),
    disable persists `<id> = false`, bundled-not-installed never written."""

    _REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    @staticmethod
    def _write(path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def _paths_with_user_ext(self):
        home = tempfile.mkdtemp()
        xdg = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        self.addCleanup(shutil.rmtree, xdg, ignore_errors=True)
        paths = setup.resolve_paths({"HOME": home, "AI_KIT_DIR": self._REPO,
                                     "XDG_CONFIG_HOME": xdg})
        os.makedirs(paths.segments_dir, exist_ok=True)
        prov = os.path.join(paths.segments_dir, "weather")
        self._write(prov, '#!/usr/bin/env bash\n'
                          '# ai-kit-segment: id=weather name="Weather" line=1\necho x\n')
        os.chmod(prov, 0o755)
        return paths

    def test_enabled_in_toml_respects_default_on(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = os.path.join(d, "s.toml")
            self._write(cfg, "")
            self.assertTrue(setup._external_enabled_in_toml(cfg, "x", default_on=True))
            self.assertFalse(setup._external_enabled_in_toml(cfg, "x", default_on=False))
            self._write(cfg, "[segments]\nx = false\n")
            self.assertFalse(setup._external_enabled_in_toml(cfg, "x", default_on=True))
            self._write(cfg, "[segments]\nx = true\n")
            self.assertTrue(setup._external_enabled_in_toml(cfg, "x", default_on=False))

    @unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
    def test_user_external_defaults_on_bundled_off_in_context(self):
        wa = _import_wizard_app()
        paths = self._paths_with_user_ext()
        entries = setup.enumerate_entries(paths.install_dir)
        # hosts=("claude",) keeps the test hermetic — detection would otherwise
        # depend on claude being on the test machine's PATH.
        ctx = setup._build_wizard_context(
            paths, entries, {c: set() for c in setup.CATEGORIES}, wa,
            hosts=("claude",))
        host_view = ctx.hosts[0]
        by_id = {e["id"]: (e["provenance"], host_view.state["segments"][e["id"]])
                 for e in host_view.external_segments}
        self.assertEqual(by_id.get("weather"), ("user", True))   # on disk → ON
        if "system_memory" in by_id:                              # bundled offer → OFF
            self.assertEqual(by_id["system_memory"][1], False)

    def test_disable_user_external_persists_false(self):
        paths = self._paths_with_user_ext()
        setup.copy_recipe_if_absent(paths.sample, paths.config_toml, False)
        st = {"segments": dict(setup.current_segments(paths.config_toml)),
              "layout": setup.current_layout(paths.config_toml), "dirty": True}
        st["segments"]["weather"] = False
        with mock.patch.dict(os.environ,
                             {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            self.assertTrue(setup._persist_layout(paths, st, dry=False))
        self.assertFalse(
            setup._external_enabled_in_toml(paths.config_toml, "weather", default_on=True))

    def test_bundled_not_installed_external_never_written(self):
        paths = self._paths_with_user_ext()
        setup.copy_recipe_if_absent(paths.sample, paths.config_toml, False)
        st = {"segments": dict(setup.current_segments(paths.config_toml)),
              "layout": setup.current_layout(paths.config_toml), "dirty": True}
        st["segments"]["system_memory"] = False     # a bundled offer, not on disk
        with mock.patch.dict(os.environ,
                             {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            self.assertTrue(setup._persist_layout(paths, st, dry=False))
        self.assertNotIn("system_memory", setup.current_segments(paths.config_toml))

    # ------------------------------------------------------------------
    # CR-01/WR-01 regression: _make_wizard_commit's commit-time example
    # install must still install every discovered example (doctor's
    # structural [[line]] check needs the file to physically exist), but
    # must NOT silently override a user's explicit decline (or a fresh
    # `--examples=none` install) by leaving no explicit `false` behind.
    # ------------------------------------------------------------------

    def _paths_for_wizard_commit(self):
        """A fresh, empty install/config tree pointed at this repo's real
        examples/segments dir (so `system_memory` is discoverable), with no
        pre-existing user segments and no pre-existing claude-statusline.toml."""
        home = tempfile.mkdtemp()
        xdg = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        self.addCleanup(shutil.rmtree, xdg, ignore_errors=True)
        self.enterContext(contextlib.chdir(home))
        return setup.resolve_paths(
            {"HOME": home, "AI_KIT_DIR": self._REPO, "XDG_CONFIG_HOME": xdg})

    def test_wizard_commit_hook_failure_remains_failed_after_statusline_persist(self):
        paths = self._paths_for_wizard_commit()
        foreign = os.path.join(paths.pi_dir, "extensions", "ai-kit-precompact.ts")
        os.makedirs(os.path.dirname(foreign), exist_ok=True)
        with open(foreign, "w", encoding="utf-8") as handle:
            handle.write("foreign")
        state = {
            "adopt": True,
            "segments": dict(setup.current_segments(paths.sample)),
            "layout": setup.current_layout(paths.sample),
            "dirty": True,
        }
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        with mock.patch.object(setup, "apply_hook_selection", return_value=False), \
                mock.patch.dict(os.environ,
                                {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            outcome = commit(setup.Selection([]), {"claude": state})
        self.assertIs(outcome["ok"], False)

    def test_wizard_commit_declined_example_installed_but_explicitly_off(self):
        """CR-01 regression: a bundled example the user explicitly turned OFF
        in the Arrange board (state["segments"][id] = False, not-yet-installed)
        must still be installed to disk (the doctor's structural check needs
        it present), but the write must include an explicit `<id> = false` —
        it must NOT be left to the renderer's present-on-disk-defaults-to-True
        behavior, which would silently re-enable it."""
        paths = self._paths_for_wizard_commit()
        state = {
            "adopt": True,
            "segments": dict(setup.current_segments(paths.sample)),
            "layout": setup.current_layout(paths.sample),
            "dirty": True,
        }
        state["segments"]["system_memory"] = False   # explicit decline
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        # The doctor runs as a SUBPROCESS that inherits the real os.environ,
        # not this test's paths — without this override it would validate
        # against the real machine's ${XDG_CONFIG_HOME:-~/.config}/ai-kit/
        # segments instead of this test's tmp dir (exactly the same
        # test-isolation leak ce62d63 fixed for test_wizard_pty.py).
        with mock.patch.object(setup, "_modern_skills", return_value=False), \
                mock.patch.dict(os.environ,
                                {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            result = commit(setup.Selection([]), {"claude": state})
        self.assertTrue(result["ok"], result["log"])

        installed_path = os.path.join(paths.segments_dir, "system_memory")
        self.assertTrue(
            os.path.isfile(installed_path),
            "declined example must still be installed (doctor structural check)")
        self.assertFalse(
            setup._external_enabled_in_toml(paths.config_toml, "system_memory",
                                            default_on=True),
            "declined example must have an explicit `false` written, not be "
            "left to silently render on by the present-on-disk default")

    def test_wizard_commit_accepted_example_installed_and_no_explicit_write(self):
        """Companion to the decline-path regression above: an example the
        user left/turned ON keeps the original behavior — installed, and NO
        explicit boolean write (it renders on by the present-on-disk
        default, exactly as before this fix)."""
        paths = self._paths_for_wizard_commit()
        state = {
            "adopt": True,
            "segments": dict(setup.current_segments(paths.sample)),
            "layout": setup.current_layout(paths.sample),
            "dirty": True,
        }
        state["segments"]["system_memory"] = True   # explicit accept
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        with mock.patch.object(setup, "_modern_skills", return_value=False), \
                mock.patch.dict(os.environ,
                                {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            result = commit(setup.Selection([]), {"claude": state})
        self.assertTrue(result["ok"], result["log"])

        installed_path = os.path.join(paths.segments_dir, "system_memory")
        self.assertTrue(os.path.isfile(installed_path))
        self.assertNotIn("system_memory", setup.current_segments(paths.config_toml),
                         "accepted-by-default example must not get an explicit "
                         "boolean write — it renders on via the disk-present default")

    # ------------------------------------------------------------------
    # WR-06/WR-07/WR-08 regression: the wizard commit re-validates the exact
    # wiring value approved at the adoption gate, one host's filesystem
    # failure never aborts the other hosts' commits, and the offline dry
    # render refuses a candidate whose RENDER reports failures (the normal
    # renderer deliberately exits 0 even while printing its error line).
    # ------------------------------------------------------------------

    def _adopt_state(self, paths, host="claude"):
        sample = paths.sample if host == "claude" else paths.cursor_sample
        return {
            "adopt": True,
            "segments": dict(setup.current_segments(sample, host)),
            "layout": setup.current_layout(sample, host),
            "dirty": True,
        }

    def test_wizard_commit_refuses_wiring_changed_after_gate_approval(self):
        paths = self._paths_for_wizard_commit()
        os.makedirs(paths.claude_dir, exist_ok=True)
        approved = "/usr/bin/mybar-a"
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": approved}}, handle)
        state = self._adopt_state(paths)
        state["adopt_command"] = approved
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        # Another process swaps the command between the gate answer and the
        # commit: the stored approval covers command A only.
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": "/usr/bin/mybar-b"}},
                      handle)
        result = commit(setup.Selection([]), {"claude": state})
        self.assertFalse(result["ok"])
        self.assertIn("changed after approval", result["hosts"]["claude"]["log"])
        with open(paths.settings, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["statusLine"]["command"], "/usr/bin/mybar-b")
        self.assertFalse(os.path.exists(paths.config_toml),
                         "a refused approval must not publish the host's config either")

    def test_wizard_commit_auto_adopted_host_refuses_foreign_command(self):
        # U1: a host already ai-kit's when the wizard opens is adopted with no
        # interactive gate; the pane pins the shown command (as the gate does)
        # and the commit must therefore refuse a foreign statusLine written
        # while the wizard session is open.
        paths = self._paths_for_wizard_commit()
        os.makedirs(paths.claude_dir, exist_ok=True)
        shown = "/usr/bin/mybar-a"
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": shown}}, handle)
        state = self._adopt_state(paths)
        # Exactly the state _host_pane builds for an already-ours host: adopt
        # with the shown command pinned, no gate answer involved.
        state["adopt_command"] = shown
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        # A foreign process swaps the command while the wizard session is open.
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command",
                                      "command": "/usr/bin/foreign"}}, handle)
        result = commit(setup.Selection([]), {"claude": state})
        self.assertFalse(result["ok"])
        self.assertIn("changed after approval", result["hosts"]["claude"]["log"])
        with open(paths.settings, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["statusLine"]["command"],
                             "/usr/bin/foreign")

    def test_wizard_commit_publishes_the_approved_wiring_value(self):
        paths = self._paths_for_wizard_commit()
        os.makedirs(paths.claude_dir, exist_ok=True)
        approved = "/usr/bin/mybar-a"
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": approved}}, handle)
        state = self._adopt_state(paths)
        state["adopt_command"] = approved
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        with mock.patch.object(setup, "_modern_skills", return_value=False), \
                mock.patch.dict(os.environ,
                                {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            result = commit(setup.Selection([]), {"claude": state})
        self.assertTrue(result["ok"], result["log"])
        with open(paths.settings, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["statusLine"]["command"],
                             "python3 -S " + shlex.quote(paths.status_line))

    def test_wizard_commit_first_host_filesystem_failure_still_commits_second(self):
        paths = self._paths_for_wizard_commit()
        os.makedirs(os.path.dirname(paths.cursor_cli_config), exist_ok=True)
        entries = {cat: [] for cat in setup.CATEGORIES}
        commit = setup._make_wizard_commit(paths, entries, dry=False,
                                           counts=setup.new_counts())
        real_candidate = setup._candidate_file

        def _flaky_candidate(path, text):
            if os.path.normpath(path) == os.path.normpath(paths.config_toml):
                # _candidate_file's makedirs/mkstemp failure mode: an existing
                # but unwritable target directory for the FIRST host only.
                raise OSError("simulated unwritable claude config directory")
            return real_candidate(path, text)

        with mock.patch.object(setup, "_candidate_file", side_effect=_flaky_candidate), \
                mock.patch.dict(os.environ,
                                {"CC_AI_KIT_EXTERNAL_DIR": paths.segments_dir}):
            claude_state = self._adopt_state(paths, "claude")
            claude_state["segments"]["alt_git_worktree"] = True  # force a config write
            result = commit(setup.Selection([]),
                            {"claude": claude_state,
                             "cursor": self._adopt_state(paths, "cursor")})
        self.assertFalse(result["ok"])
        self.assertFalse(result["hosts"]["claude"]["ok"])
        self.assertIn("commit failed", result["hosts"]["claude"]["log"])
        self.assertTrue(result["hosts"]["cursor"]["ok"], result["hosts"]["cursor"]["log"])
        with open(paths.cursor_cli_config, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["statusLine"]["command"],
                             "python3 -S " + shlex.quote(paths.cursor_status_line))

    def test_offline_dry_render_rejects_renderer_reported_failures(self):
        paths = self._paths_for_wizard_commit()
        with open(paths.sample, encoding="utf-8") as handle:
            base_text = handle.read()
        # A [[line]] block with a non-integer min_rows parses as TOML but makes
        # the render pipeline raise; the renderer deliberately catches it,
        # prints its "run the doctor" error line and STILL exits 0.
        candidate_text = '[[line]]\nmin_rows = "x"\nsegments = ["path"]\n'
        healthy = setup._candidate_file(paths.config_toml, base_text)
        broken = setup._candidate_file(paths.config_toml, candidate_text)
        try:
            sample_json = setup._read_sample_json("claude")
            self.assertTrue(setup._offline_dry_render(
                paths.status_line, healthy, sample_json, "claude"))
            # Check mode must surface the renderer-reported failure as a
            # rejection instead of accepting the exit-code-0 render (WR-08).
            self.assertFalse(setup._offline_dry_render(
                paths.status_line, broken, sample_json, "claude"))
        finally:
            for tmp in (healthy, broken):
                if tmp is not None:
                    with contextlib.suppress(OSError):
                        os.unlink(tmp)



class TestPersistRoundTrip(unittest.TestCase):
    """T3.4: _persist_layout writes the minimal diff through save_statusline_config
    (doctor-validated path), and the written result round-trips correctly."""

    _REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _statusline_doctor(self):
        return os.path.join(self._REPO, "tools", "statusline-doctor.py")

    def _sample_recipe(self):
        return os.path.join(self._REPO, "tools", "claude-statusline.toml.sample")

    def _paths(self, cfg_path):
        """Minimal Paths-like namespace pointing at the temp config."""
        import types as _types
        return _types.SimpleNamespace(
            config_toml=cfg_path,
            sample=self._sample_recipe(),
            status_line=os.path.join(self._REPO, "tools", "claude-status-line.py"),
            settings=os.path.join(os.path.dirname(cfg_path), "settings.json"),
            statusline_doctor=self._statusline_doctor(),
            config_dir=os.path.dirname(cfg_path),
            # _persist_layout scans config_dir/segments for on-disk externals.
            segments_dir=os.path.join(os.path.dirname(cfg_path), "segments"),
        )

    def _seed_recipe(self):
        """Copy claude-statusline.toml.sample to a tempfile; return its path."""
        with tempfile.NamedTemporaryFile(
            "w", suffix=".toml", delete=False, dir=tempfile.gettempdir()
        ) as tmp:
            tmp_name = tmp.name
        shutil.copy(self._sample_recipe(), tmp_name)
        self.addCleanup(os.unlink, tmp_name)
        return tmp_name

    # ------------------------------------------------------------------
    # 1. Layout change round-trips and doctor passes
    # ------------------------------------------------------------------

    def test_layout_change_round_trips_and_doctor_passes(self):
        cfg = self._seed_recipe()
        state = {
            "segments": setup.current_segments(cfg),
            "layout": setup.current_layout(cfg),
            "dirty": True,
        }
        # Make a real layout change: reverse line 0's segment list.
        state["layout"][0]["segments"].reverse()
        expected_line0 = list(state["layout"][0]["segments"])

        ok = setup._persist_layout(self._paths(cfg), state, dry=False)
        self.assertTrue(ok)

        # Re-read and assert round-trip.
        actual_layout = setup.current_layout(cfg)
        self.assertEqual(actual_layout[0]["segments"], expected_line0)

    def test_doctor_passes_after_persist(self):
        """The doctor must exit 0 on the written config."""
        import subprocess
        cfg = self._seed_recipe()
        state = {
            "segments": setup.current_segments(cfg),
            "layout": setup.current_layout(cfg),
            "dirty": True,
        }
        state["layout"][0]["segments"].reverse()

        ok = setup._persist_layout(self._paths(cfg), state, dry=False)
        self.assertTrue(ok)

        env = dict(os.environ, CC_AI_KIT_CONFIG_FILE=cfg)
        proc = subprocess.run(
            [sys.executable, "-S", self._statusline_doctor(), "--check"],
            env=env, capture_output=True,
        )
        self.assertEqual(proc.returncode, 0,
                         f"doctor failed:\n{proc.stdout.decode()}\n{proc.stderr.decode()}")

    def test_external_keys_excluded_from_segment_patch(self):
        """External segment keys (not in the recipe) must never be written into
        the [segments] table — the doctor rejects unknown keys there. They live
        in state['segments'] only for the examples installer."""
        import subprocess
        cfg = self._seed_recipe()
        segs = dict(setup.current_segments(cfg))
        builtin = next(iter(segs))
        segs[builtin] = not segs[builtin]      # a real built-in change
        segs["system_memory"] = True           # external — must be ignored here

        changes = setup._segment_changes_vs_recipe(cfg, segs)
        self.assertIn(builtin, changes)
        self.assertNotIn("system_memory", changes)

        # And the full persist still produces a doctor-valid file.
        ok = setup._persist_layout(
            self._paths(cfg),
            {"segments": segs, "layout": setup.current_layout(cfg), "dirty": True},
            dry=False)
        self.assertTrue(ok)
        proc = subprocess.run(
            [sys.executable, "-S", self._statusline_doctor(), "--check", cfg],
            capture_output=True, check=False)
        self.assertEqual(proc.returncode, 0,
                         f"doctor failed:\n{proc.stdout.decode()}\n{proc.stderr.decode()}")
        # system_memory must not be an active [segments] KEY (the recipe only
        # mentions it in comments / the [external] docs).
        self.assertNotIn("system_memory", setup.current_segments(cfg))

    # ------------------------------------------------------------------
    # 2. Dry-run writes nothing
    # ------------------------------------------------------------------

    def test_dry_run_writes_nothing(self):
        cfg = self._seed_recipe()
        with open(cfg, "rb") as f:
            before = f.read()

        state = {
            "segments": setup.current_segments(cfg),
            "layout": setup.current_layout(cfg),
            "dirty": True,
        }
        state["layout"][0]["segments"].reverse()

        ok = setup._persist_layout(self._paths(cfg), state, dry=True)
        self.assertTrue(ok)

        with open(cfg, "rb") as f:
            after = f.read()
        self.assertEqual(before, after, "dry-run must not modify the file")

    # ------------------------------------------------------------------
    # 3. No-op returns True without writing
    # ------------------------------------------------------------------

    def test_noop_returns_true(self):
        cfg = self._seed_recipe()
        state = {
            "segments": setup.current_segments(cfg),
            "layout": setup.current_layout(cfg),
            "dirty": False,
        }
        # Nothing changed — _persist_layout should return True immediately.
        ok = setup._persist_layout(self._paths(cfg), state, dry=False)
        self.assertTrue(ok)

    # ------------------------------------------------------------------
    # 4. Segment toggle round-trips
    # ------------------------------------------------------------------

    def test_segment_toggle_round_trips(self):
        cfg = self._seed_recipe()
        segs = setup.current_segments(cfg)
        # Find a segment that is currently False and flip it.
        target = next(k for k, v in segs.items() if not v)
        segs[target] = True
        state = {
            "segments": segs,
            "layout": setup.current_layout(cfg),
            "dirty": True,
        }

        ok = setup._persist_layout(self._paths(cfg), state, dry=False)
        self.assertTrue(ok)

        reread = setup.current_segments(cfg)
        self.assertTrue(reread[target], f"{target} should now be True on disk")

    # ------------------------------------------------------------------
    # 5. Drift guard: patch_layout round-trip preserves membership + min_rows
    # ------------------------------------------------------------------

    def test_patch_layout_round_trip_preserves_membership_and_min_rows(self):
        """Extend the drift guard: a layout retrieved from the sample, mutated,
        written via patch_layout, then re-read via current_layout must preserve
        all original segments (just reordered) and min_rows values."""
        original_layout = setup.current_layout(self._sample_recipe())
        # Reverse line 0's segments (a structural mutation, not a content loss).
        mutated = [dict(row, segments=list(row["segments"])) for row in original_layout]
        mutated[0]["segments"].reverse()

        cfg = self._seed_recipe()
        with open(cfg, encoding="utf-8") as f:
            text = f.read()
        patched = setup.patch_layout(text, mutated)
        with open(cfg, "w", encoding="utf-8") as f:
            f.write(patched)

        reread = setup.current_layout(cfg)
        for i, (orig, rr) in enumerate(zip(original_layout, reread, strict=True)):
            self.assertEqual(orig["min_rows"], rr["min_rows"],
                             f"line {i} min_rows changed")
            self.assertEqual(set(orig["segments"]), set(rr["segments"]),
                             f"line {i} segment membership changed")


class TestLaunchWizardCrash(unittest.TestCase):
    """Task 4.1 — launch_wizard converts WizardCrash to non-zero exit; clean
    abort still returns normally (exit 0 / no SystemExit).

    launch_wizard does a lazy ``import wizard_app`` inside the function body,
    so we inject a fake module into sys.modules to control its behaviour
    without importing Textual (which requires uv).
    """

    def _make_fake_wizard_module(self):
        """Return a mock module that looks enough like wizard_app to satisfy
        launch_wizard: WizardCrash, WizardContext, and run_wizard."""
        mod = mock.MagicMock()

        class WizardCrash(Exception):
            pass

        mod.WizardCrash = WizardCrash
        mod.WizardContext = mock.MagicMock  # not called in these paths
        return mod

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.install = os.path.join(self.tmp, "ai-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "tools"))
        # Stub a sample-input file so _sample_input_path() resolves.
        os.makedirs(os.path.join(self.install, "tools"), exist_ok=True)
        sample = os.path.join(self.install, "tools", "sample-input.json")
        with open(sample, "w") as f:
            f.write("{}")
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": self.claude,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}
        self._orig_sample_path = setup._sample_input_path  # type: ignore[attr-defined]
        setup._sample_input_path = lambda host="claude": sample           # type: ignore[assignment]

    def tearDown(self):
        setup._sample_input_path = self._orig_sample_path  # type: ignore[assignment]
        shutil.rmtree(self.tmp, ignore_errors=True)
        # Remove any injected fake wizard_app so later tests start clean.
        sys.modules.pop("wizard_app", None)

    def _make_paths(self):
        """Return a minimal paths object that satisfies launch_wizard."""
        paths = setup.resolve_paths(self.env)
        # Ensure config_toml exists so current_segments/current_layout don't crash.
        os.makedirs(os.path.dirname(paths.config_toml), exist_ok=True)
        with open(paths.config_toml, "w") as f:
            f.write("")
        return paths

    def test_wizard_crash_exits_nonzero(self):
        """If run_wizard raises WizardCrash, launch_wizard must sys.exit(2)."""
        fake_mod = self._make_fake_wizard_module()

        def _crashing_run_wizard(_ctx):
            raise fake_mod.WizardCrash(RuntimeError("boom"))

        fake_mod.run_wizard = _crashing_run_wizard
        sys.modules["wizard_app"] = fake_mod  # type: ignore[assignment]

        paths = self._make_paths()
        entries = {cat: [] for cat in setup.CATEGORIES}
        installed = {cat: set() for cat in setup.CATEGORIES}
        fake_tty = mock.MagicMock()
        fake_tty.isatty.return_value = True

        with mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err, \
             self.assertRaises(SystemExit) as cm:
            setup.launch_wizard(paths, entries, installed, fake_tty, False,
                                setup.new_counts())

        self.assertEqual(cm.exception.code, 2)
        self.assertIn("error", err.getvalue().lower())

    def test_crash_after_the_commit_keeps_the_log_and_the_result(self):
        fake_mod = self._make_fake_wizard_module()
        result = mock.MagicMock()
        result.state = {"claude": {"_commit_ok": True, "_commit_log": "wired claude"}}

        def _crash_after_commit(_ctx):
            crash = fake_mod.WizardCrash(KeyError("id"))
            crash.result = result
            raise crash

        fake_mod.run_wizard = _crash_after_commit
        sys.modules["wizard_app"] = fake_mod
        paths = self._make_paths()
        entries = {cat: [] for cat in setup.CATEGORIES}
        installed = {cat: set() for cat in setup.CATEGORIES}
        fake_tty = mock.MagicMock()
        fake_tty.isatty.return_value = True
        with mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            returned = setup.launch_wizard(paths, entries, installed, fake_tty, False,
                                           setup.new_counts())
        self.assertIs(returned, result)
        self.assertIn("wired claude", err.getvalue())
        self.assertIn("failed after the install", err.getvalue())

    def test_hook_only_failure_terminal_warning(self):
        fake_mod = self._make_fake_wizard_module()
        result = mock.MagicMock()
        # Per-host outcome keys land under each host's serialized state; the
        # refused-hook log is what launch_wizard surfaces after the run.
        result.state = {"claude": {"_commit_ok": False,
                                   "_commit_log": "refused hooks.PreToolUse"}}
        fake_mod.run_wizard = lambda _ctx: result
        sys.modules["wizard_app"] = fake_mod
        paths = self._make_paths()
        entries = {cat: [] for cat in setup.CATEGORIES}
        installed = {cat: set() for cat in setup.CATEGORIES}
        fake_tty = mock.MagicMock()
        fake_tty.isatty.return_value = True
        with mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            returned = setup.launch_wizard(paths, entries, installed, fake_tty, False,
                                           setup.new_counts())
        self.assertIs(returned, result)
        self.assertIn("refused hooks.PreToolUse", err.getvalue())
        self.assertIn("some settings could not be written", err.getvalue())
        self.assertNotIn("status-line", err.getvalue())

    def test_clean_abort_does_not_exit(self):
        """If run_wizard returns None (user aborted), launch_wizard must return
        normally — no SystemExit, no error message."""
        fake_mod = self._make_fake_wizard_module()
        fake_mod.run_wizard = lambda _ctx: None          # clean abort
        sys.modules["wizard_app"] = fake_mod             # type: ignore[assignment]

        paths = self._make_paths()
        entries = {cat: [] for cat in setup.CATEGORIES}
        installed = {cat: set() for cat in setup.CATEGORIES}
        fake_tty = mock.MagicMock()
        fake_tty.isatty.return_value = True

        # Should return without raising and print nothing to stderr.
        with mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            setup.launch_wizard(paths, entries, installed, fake_tty, False,
                                setup.new_counts())
        self.assertEqual(err.getvalue(), "")


class TestDoctorDryRunWrapper(unittest.TestCase):
    def test_dry_apply_marks_the_shown_value_as_not_written(self):
        import collections

        ctx_type = collections.namedtuple("Ctx", "catalog apply")
        seen = []

        def base(row_id, dry):
            seen.append((row_id, dry))
            if row_id == "bad":
                return {"ok": False, "reason": "refused"}
            return {"ok": True, "after": 3650} if row_id == "after" else \
                {"ok": True, "current_display": "3650"}
        ctx = setup._as_dry_run(ctx_type({}, base))
        self.assertEqual(ctx.apply("a", False)["current_display"], "3650 (dry run, not written)")
        self.assertEqual(ctx.apply("after", False)["current_display"],
                         "3650 (dry run, not written)")
        self.assertEqual(ctx.apply("bad", False), {"ok": False, "reason": "refused"})
        self.assertTrue(all(dry for _row, dry in seen))      # every call was forced dry


class TestUserSegmentDiscovery(unittest.TestCase):
    def _seg(self, d, fname, header):
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, fname)
        with open(p, "w", encoding="utf-8") as f:
            f.write(header)
        os.chmod(p, 0o755)
        return p

    def test_segments_dir_resolves_under_config(self):
        paths = setup.resolve_paths({"HOME": "/home/x"})
        self.assertEqual(paths.segments_dir,
                         os.path.join("/home/x", ".config", "ai-kit", "segments"))

    def test_segments_dir_respects_xdg(self):
        paths = setup.resolve_paths({"HOME": "/home/x", "XDG_CONFIG_HOME": "/cfg"})
        self.assertEqual(paths.segments_dir, "/cfg/ai-kit/segments")

    def test_merges_bundled_and_user_tagged_by_provenance(self):
        home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        examples = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, examples, ignore_errors=True)
        self._seg(examples, "b", "# ai-kit-segment: id=bundled_one line=1\n")
        userdir = os.path.join(home, ".config", "ai-kit", "segments")
        self._seg(userdir, "u", "# ai-kit-segment: id=user_one line=2\n")
        paths = setup.resolve_paths({"HOME": home})
        found = setup.discover_external_segments(paths, examples)
        by_id = {e["id"]: e for e in found}
        self.assertEqual(by_id["bundled_one"]["provenance"], "bundled")
        self.assertEqual(by_id["user_one"]["provenance"], "user")

    def test_user_wins_on_id_collision(self):
        home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        examples = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, examples, ignore_errors=True)
        self._seg(examples, "dup", "# ai-kit-segment: id=dup name=Bundled line=1\n")
        userdir = os.path.join(home, ".config", "ai-kit", "segments")
        self._seg(userdir, "dup", "# ai-kit-segment: id=dup name=User line=2\n")
        paths = setup.resolve_paths({"HOME": home})
        found = setup.discover_external_segments(paths, examples)
        dup = [e for e in found if e["id"] == "dup"]
        self.assertEqual(len(dup), 1)
        self.assertEqual(dup[0]["provenance"], "user")
        self.assertEqual(dup[0]["name"], "User")

    def test_missing_user_dir_no_crash(self):
        home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        examples = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, examples, ignore_errors=True)
        self._seg(examples, "b", "# ai-kit-segment: id=only_bundled line=1\n")
        # user segments dir does NOT exist
        paths = setup.resolve_paths({"HOME": home})
        found = setup.discover_external_segments(paths, examples)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["provenance"], "bundled")


class TestSystemMemoryCanonicalHeader(unittest.TestCase):
    def test_shipped_example_is_self_describing(self):
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        found = setup.discover_example_segments(
            os.path.join(repo, "examples", "segments"))
        e = next(x for x in found if x["id"] == "system_memory")
        self.assertTrue(e["name"])
        self.assertTrue(e["description"])
        self.assertEqual(e["icon"], "💻")
        self.assertTrue(e["sample"])


class TestStatusLineDetection(unittest.TestCase):
    def _paths(self, settings_payload):
        home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        paths = setup.resolve_paths({"HOME": home})
        os.makedirs(os.path.dirname(paths.settings), exist_ok=True)
        if settings_payload is not None:
            with open(paths.settings, "w", encoding="utf-8") as f:
                json.dump(settings_payload, f)
        return paths

    def test_unset_when_absent(self):
        paths = self._paths({})
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "unset")
        self.assertIsNone(d["current_command"])

    def test_ours_when_command_invokes_resolved_status_line(self):
        paths = self._paths(None)
        cmd = "python3 -S " + shlex.quote(paths.status_line)
        with open(paths.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": cmd}}, f)
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "ours")
        self.assertEqual(d["current_command"], cmd)

    def test_foreign_when_other_command(self):
        paths = self._paths({"statusLine": {"type": "command", "command": "/usr/bin/mybar"}})
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "foreign")
        self.assertEqual(d["current_command"], "/usr/bin/mybar")

    def test_string_form_statusline_ours(self):
        paths = self._paths(None)
        cmd = "python3 -S " + shlex.quote(paths.status_line)
        with open(paths.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": cmd}, f)
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "ours")
        self.assertEqual(d["current_command"], cmd)

    def test_string_form_statusline_foreign(self):
        paths = self._paths({"statusLine": "/usr/bin/mybar"})
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "foreign")
        self.assertEqual(d["current_command"], "/usr/bin/mybar")

    def test_missing_settings_file_returns_unset(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        paths = setup.resolve_paths({"HOME": home})
        # Do NOT create the settings file
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "unset")
        self.assertIsNone(d["current_command"])

    def test_malformed_settings_file_returns_unset(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        paths = setup.resolve_paths({"HOME": home})
        os.makedirs(os.path.dirname(paths.settings), exist_ok=True)
        with open(paths.settings, "w", encoding="utf-8") as f:
            f.write("{ not valid json }")
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "unset")
        self.assertIsNone(d["current_command"])

    def test_non_string_command_returns_unset_not_a_traceback(self):
        # Today this raises TypeError: argument of type 'int' is not a container
        # or iterable at tools/setup.py:1635 — cur.get("command", "") yields the
        # TRUTHY 1 at :1628, so the `if not cur_cmd` guard at :1633 is passed and
        # `paths.status_line in cur_cmd` explodes. detect_statusline runs in the
        # interactive wizard (tools/setup.py:2248, :2288), so that is a startup
        # crash, not a headless-only concern.
        paths = self._paths({"statusLine": {"type": "command", "command": 1}})
        d = setup.detect_statusline(paths)
        self.assertEqual(d["state"], "unset")
        self.assertIsNone(d["current_command"])

    def test_truthy_non_string_command_shapes_all_return_unset(self):
        for command in (1, True, ["x"], {"nested": "x"}):
            with self.subTest(command=command):
                paths = self._paths({"statusLine": {"command": command}})
                d = setup.detect_statusline(paths)
                self.assertEqual(d["state"], "unset")
                self.assertIsNone(d["current_command"])

    def test_list_number_and_bool_statusline_still_return_unset(self):
        # Regression guard, NOT a red test: these three already return "unset"
        # today via the `else: cur_cmd = ""` collapse at tools/setup.py:1631-1632.
        # Routing detect_statusline through _statusline_command must not change
        # them. See Step 2.
        for value in (["/usr/bin/mybar"], 42, True):
            with self.subTest(value=value):
                paths = self._paths({"statusLine": value})
                d = setup.detect_statusline(paths)
                self.assertEqual(d["state"], "unset")
                self.assertIsNone(d["current_command"])


class TestSegmentInventoryLoader(unittest.TestCase):
    def test_loads_shipped_inventory_shape(self):
        inv = setup.load_segment_inventory(setup.INVENTORY_PATH)
        self.assertIn("path", inv)
        entry = inv["alt_process_memory"]
        self.assertEqual(entry["icon"], "🧮")
        self.assertEqual(entry["line"], 2)
        self.assertEqual(set(entry), {"description", "sample", "icon", "line"})

    def test_missing_file_yields_empty(self):
        self.assertEqual(setup.load_segment_inventory("/no/such/inv.toml"), {})


class TestConditionalPersistence(unittest.TestCase):
    def _paths(self):
        home = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        paths = setup.resolve_paths({"HOME": home})
        os.makedirs(paths.config_dir, exist_ok=True)
        os.makedirs(os.path.dirname(paths.settings), exist_ok=True)
        # seed a real claude-status-line.py + doctor + recipe so writes can doctor-validate
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return paths, repo

    def _state(self):
        return {"segments": dict(_claude_segments()),
                "layout": [dict(r) for r in _claude_layout()], "dirty": False}

    def test_skip_writes_nothing(self):
        paths, _ = self._paths()
        ok = setup.persist_statusline(paths, self._state(), adopt=False, dry=False)
        self.assertTrue(ok)
        self.assertFalse(os.path.exists(paths.config_toml))
        self.assertFalse(os.path.exists(paths.settings))

    def test_adopt_sets_settings_statusline(self):
        paths, repo = self._paths()
        # point resolved status_line/doctor at the real repo tools so the doctor runs
        paths = paths._replace(
            status_line=os.path.join(repo, "tools", "claude-status-line.py"),
            statusline_doctor=os.path.join(repo, "tools", "statusline-doctor.py"),
            sample=os.path.join(repo, "tools", "claude-statusline.toml.sample"))
        # seed the recipe so save_statusline_config has a base file
        import shutil as _sh
        _sh.copy(paths.sample, paths.config_toml)
        ok = setup.persist_statusline(paths, self._state(), adopt=True, dry=False)
        self.assertTrue(ok)
        with open(paths.settings, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertIn(paths.status_line, data["statusLine"]["command"])
        self.assertTrue(data["statusLine"]["command"].startswith("python3 -S "))

    def test_reconfigure_leaves_existing_ours_statusline(self):
        paths, repo = self._paths()
        paths = paths._replace(
            status_line=os.path.join(repo, "tools", "claude-status-line.py"),
            statusline_doctor=os.path.join(repo, "tools", "statusline-doctor.py"),
            sample=os.path.join(repo, "tools", "claude-statusline.toml.sample"))
        import shutil as _sh
        _sh.copy(paths.sample, paths.config_toml)
        # already ours, possibly hand-edited
        ours_cmd = "python3 -S " + shlex.quote(paths.status_line)
        with open(paths.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": ours_cmd},
                       "other": 1}, f)
        ok = setup.persist_statusline(paths, self._state(), adopt=True, dry=False)
        self.assertTrue(ok)
        with open(paths.settings, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["statusLine"]["command"], ours_cmd)  # untouched
        self.assertEqual(data["other"], 1)


class TestBuildSegmentMeta(unittest.TestCase):
    def test_inventory_defaults_with_toml_overrides(self):
        inv = setup.load_segment_inventory(setup.INVENTORY_PATH)
        # no overrides -> inventory defaults pass through
        meta = setup.build_segment_meta(inv, {})
        self.assertEqual(meta["alt_process_memory"]["icon"], "🧮")
        self.assertEqual(meta["context"]["line"], 1)
        # toml override wins for icon + line
        meta = setup.build_segment_meta(inv, {"context": {"icon": "X", "line": 0}})
        self.assertEqual(meta["context"]["icon"], "X")
        self.assertEqual(meta["context"]["line"], 0)
        # description/sample never come from overrides
        self.assertEqual(meta["context"]["description"], inv["context"]["description"])

    def test_icon_line_overrides_read_from_statusline_toml(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        paths = setup.resolve_paths({"HOME": home})
        os.makedirs(paths.config_dir, exist_ok=True)
        with open(paths.config_toml, "w", encoding="utf-8") as f:
            f.write('[segments.context]\nicon = "Z"\nline = 1\n'
                    '[segments.path]\nenabled = true\n')   # no icon/line -> ignored
        ov = setup._statusline_icon_line_overrides(paths.config_toml)
        self.assertEqual(ov["context"], {"icon": "Z", "line": 1})
        self.assertNotIn("path", ov)

    def test_overrides_missing_file_is_empty(self):
        self.assertEqual(setup._statusline_icon_line_overrides("/no/such.toml"), {})


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestWizardContextPopulation(unittest.TestCase):
    """Task 10: launch_wizard builds a context whose new fields have the right
    shapes, and a freshly-discovered external NOT in claude-statusline.toml is OFF
    (externals default OFF — never pre-checked via default_on)."""

    def _env(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = {"HOME": home, "AI_KIT_DIR": repo}
        return env, setup.resolve_paths(env)

    def test_context_shape_and_user_external_on_by_default(self):
        _env, paths = self._env()
        os.makedirs(paths.segments_dir, exist_ok=True)
        # a fresh user external segment NOT mentioned in claude-statusline.toml
        with open(os.path.join(paths.segments_dir, "freshseg"), "w",
                  encoding="utf-8") as f:
            f.write("#!/bin/sh\n# ai-kit-segment: id=freshseg name=Fresh\necho hi\n")
        # capture the context that launch_wizard would build by stubbing run_wizard
        captured = {}

        wa = _import_wizard_app()

        def _fake_run(ctx):
            captured["ctx"] = ctx
            return None   # abort -> launch_wizard returns without persisting

        entries = setup.enumerate_entries(paths.install_dir)
        installed = {cat: set() for cat in setup.CATEGORIES}

        class _FakeTty:
            def isatty(self):
                return True

        import contextlib
        with mock.patch.object(wa, "run_wizard", _fake_run), \
             mock.patch.object(setup, "_statusline_hosts_present",
                               return_value=("claude",)), \
             mock.patch.object(setup, "stdin_on_tty",
                               return_value=contextlib.nullcontext()):
            setup.launch_wizard(paths, entries, installed, _FakeTty(), True,
                                setup.new_counts())

        ctx = captured["ctx"]
        self.assertEqual([h.id for h in ctx.hosts], ["claude"])
        host_view = ctx.hosts[0]
        # status_line is now a live callable on the host view, not a frozen dict
        sl_state = host_view.status_line()
        self.assertIn("state", sl_state)
        self.assertIn("current_command", sl_state)
        self.assertEqual(sl_state["state"], "unset")
        # adopt derived from detection (unset -> False)
        self.assertFalse(host_view.state["adopt"])
        # segment_meta carries built-in inventory keys
        self.assertIn("context", host_view.segment_meta)
        self.assertEqual(set(host_view.segment_meta["context"]),
                         {"description", "sample", "icon", "line"})
        # external discovered with provenance
        ids = {e["id"]: e for e in host_view.external_segments}
        self.assertIn("freshseg", ids)
        self.assertEqual(ids["freshseg"]["provenance"], "user")
        # A user drop-in present in the segments dir renders by default, so the
        # wizard shows it ON (mirroring the renderer) unless claude-statusline.toml
        # disables it. (Bundled-but-not-installed examples stay OFF — they are
        # offers.)
        self.assertIn("freshseg", host_view.state["segments"])
        self.assertTrue(host_view.state["segments"]["freshseg"])


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestWizardHousekeeping(unittest.TestCase):
    """launch_wizard surfaces stale/predecessor link candidates via
    ctx.housekeeping and an apply_housekeeping callable, instead of
    prune_stale/adopt_predecessor_links running raw-terminal prompts
    pre-wizard."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.enterContext(contextlib.chdir(self.tmp))
        self.install = os.path.join(self.tmp, "ai-kit")
        self.old = os.path.join(self.tmp, "uz-kit")
        self.claude = os.path.join(self.tmp, ".claude")
        os.makedirs(os.path.join(self.install, "skills"))
        os.makedirs(os.path.join(self.install, "tools"))
        os.makedirs(os.path.join(self.old, "skills"))
        skill_dir = os.path.join(self.install, "skills", "alpha")
        os.makedirs(skill_dir)
        with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
            f.write("---\nname: alpha\n---\n")
        # the pi-root skill (D-14): a repo entry in PI_SKILLS
        jev_dir = os.path.join(self.install, "skills", "jev-fast-decision")
        os.makedirs(jev_dir)
        with open(os.path.join(jev_dir, "SKILL.md"), "w") as f:
            f.write("---\nname: jev-fast-decision\n---\n")
        open(os.path.join(self.install, "tools", "claude-status-line.py"), "w").close()
        with open(os.path.join(self.install, "tools", "claude-statusline.toml.sample"), "w") as f:
            f.write("# recipe\n")
        for cat in setup.CATEGORIES:
            os.makedirs(os.path.join(self.claude, cat), exist_ok=True)
        self.pi = os.path.join(self.tmp, "pi-agent")
        os.makedirs(os.path.join(self.pi, "skills"))
        # predecessor link: 'alpha' installed from the OLD (renamed) repo
        os.symlink(os.path.join(self.old, "skills", "alpha"),
                  os.path.join(self.claude, "skills", "alpha"))
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": self.claude,
                    "PI_CODING_AGENT_DIR": self.pi,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}

    def _paths(self):
        return setup.resolve_paths(self.env)

    def _launch(self, dry):
        """launch_wizard with run_wizard captured (never actually runs the TUI).
        Returns (ctx, counts)."""
        paths = self._paths()
        entries = setup.enumerate_entries(paths.install_dir)
        installed = setup.installed_links(paths.claude_dir, paths.install_dir)
        wa = _import_wizard_app()
        captured = {}

        def _fake_run(ctx):
            captured["ctx"] = ctx
            return None

        class _FakeTty:
            def isatty(self):
                return True

        with mock.patch.object(wa, "run_wizard", _fake_run), \
                mock.patch.object(setup, "stdin_on_tty",
                                  return_value=contextlib.nullcontext()):
            setup.launch_wizard(paths, entries, installed, _FakeTty(), dry,
                                setup.new_counts())
        return captured["ctx"], setup.new_counts()

    def _capture(self, dry=False, examples_flag=None):
        """launch_wizard with the scratch env passed and run_wizard captured."""
        paths = self._paths()
        entries = setup.enumerate_entries(paths.install_dir)
        installed = setup.installed_links(paths.claude_dir, paths.install_dir)
        wa = _import_wizard_app()
        captured = {}

        def _fake_run(ctx):
            captured["ctx"] = ctx
            return None

        class _FakeTty:
            def isatty(self):
                return True

        with mock.patch.object(wa, "run_wizard", _fake_run), \
                mock.patch.object(setup, "stdin_on_tty",
                                  return_value=contextlib.nullcontext()):
            setup.launch_wizard(paths, entries, installed, _FakeTty(), dry,
                                setup.new_counts(), examples_flag=examples_flag,
                                env=self.env)
        return captured["ctx"]

    def test_launch_wizard_hands_over_doctor_and_foreign_callables(self):
        ctx = self._capture()
        self.assertTrue(callable(ctx.doctor))
        self.assertTrue(callable(ctx.prepare_foreign))
        self.assertIs(ctx.state["_examples_forced"], False)
        self.assertIn("error", ctx.prepare_foreign("claude"))

    def test_launch_wizard_examples_flag_sets_examples_forced(self):
        self.assertIs(self._capture(examples_flag=True).state["_examples_forced"], True)

    def test_dry_launch_foreign_prepare_takes_no_backup(self):
        paths = self._paths()
        os.makedirs(paths.claude_dir, exist_ok=True)
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": "my-line.sh"}}, handle)
        out = self._capture(dry=True).prepare_foreign("claude")
        self.assertEqual(out["entry"], "my-line.sh")
        self.assertEqual(out["backup"], "")
        self.assertFalse(os.path.exists(paths.backups_dir))

    def test_doctor_factory_builds_a_fresh_screen_and_dry_apply_writes_nothing(self):
        paths = self._paths()
        os.makedirs(paths.claude_dir, exist_ok=True)
        with open(paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"cleanupPeriodDays": 5}, handle)
        with open(paths.settings, "rb") as handle:
            before = handle.read()
        first = self._capture().doctor()
        second = self._capture().doctor()
        self.assertIsNot(first, second)
        dry_screen = self._capture(dry=True).doctor()
        dry_screen.ctx.apply("claude-retention", False)
        with open(paths.settings, "rb") as handle:
            self.assertEqual(handle.read(), before)
        self.assertFalse(os.path.exists(paths.backups_dir))

    def _make_selection(self, skills_on, skills_off):
        return setup.Selection(
            [("skills", n, True) for n in skills_on]
            + [("skills", n, False) for n in skills_off]
            + [("commands", "x", False), ("agents", "x", False)])

    def _pi_link(self):
        return os.path.join(self.pi, "skills", "jev-fast-decision")

    def test_housekeeping_lists_predecessor_candidate(self):
        paths = self._paths()
        entries = setup.enumerate_entries(paths.install_dir)
        installed = setup.installed_links(paths.claude_dir, paths.install_dir)
        wa = _import_wizard_app()
        captured = {}

        def _fake_run(ctx):
            captured["ctx"] = ctx
            return None

        class _FakeTty:
            def isatty(self):
                return True

        import contextlib
        with mock.patch.object(wa, "run_wizard", _fake_run), \
             mock.patch.object(setup, "stdin_on_tty", return_value=contextlib.nullcontext()):
            setup.launch_wizard(paths, entries, installed, _FakeTty(), True,
                                setup.new_counts())

        ctx = captured["ctx"]
        self.assertEqual(ctx.housekeeping["predecessors"], ["skills/alpha"])
        self.assertEqual(ctx.housekeeping["stale"], [])

    def test_apply_housekeeping_repoints_and_refreshes_selection(self):
        paths = self._paths()
        entries = setup.enumerate_entries(paths.install_dir)
        installed = setup.installed_links(paths.claude_dir, paths.install_dir)
        wa = _import_wizard_app()
        captured = {}

        def _fake_run(ctx):
            captured["ctx"] = ctx
            return None

        class _FakeTty:
            def isatty(self):
                return True

        import contextlib
        with mock.patch.object(wa, "run_wizard", _fake_run), \
             mock.patch.object(setup, "stdin_on_tty", return_value=contextlib.nullcontext()):
            setup.launch_wizard(paths, entries, installed, _FakeTty(), False,
                                setup.new_counts())

        ctx = captured["ctx"]
        outcome = ctx.apply_housekeeping(False, True)   # decline prune (none), repoint yes
        link = os.path.join(self.claude, "skills", "alpha")
        self.assertEqual(os.readlink(link), os.path.join(self.install, "skills", "alpha"))
        # repointed link now counts as installed -> alpha defaults ON
        self.assertTrue(outcome["initial_enabled"][("skills", "alpha")])

    def test_pi_deselect(self):
        # the commit's mirror (D-14/D-17): deselecting jev-fast-decision on
        # Choose removes BOTH its links through one selection.
        claude_jev = os.path.join(self.claude, "skills", "jev-fast-decision")
        os.symlink(os.path.join(self.install, "skills", "jev-fast-decision"),
                   claude_jev)
        os.symlink(os.path.join(self.install, "skills", "jev-fast-decision"),
                   self._pi_link())
        ctx, _counts = self._launch(dry=False)
        sel = self._make_selection(["alpha"], ["jev-fast-decision"])
        ctx.commit(sel, {"adopt": False})
        self.assertFalse(os.path.lexists(claude_jev))
        self.assertFalse(os.path.lexists(self._pi_link()))
        self.assertTrue(os.path.islink(
            os.path.join(self.claude, "skills", "alpha")))

    def test_pi_stale_prune(self):
        ghost = os.path.join(self.install, "skills", "ghost")
        claude_ghost = os.path.join(self.claude, "skills", "ghost")
        pi_ghost = os.path.join(self.pi, "skills", "ghost")
        os.symlink(ghost, claude_ghost)
        os.symlink(ghost, pi_ghost)
        ctx, _counts = self._launch(dry=False)
        self.assertIn("skills/ghost", ctx.housekeeping["stale"])
        self.assertIn("skills/ghost (pi)", ctx.housekeeping["stale"])
        ctx.apply_housekeeping(True, True)
        self.assertFalse(os.path.lexists(claude_ghost))
        self.assertFalse(os.path.lexists(pi_ghost))

    def test_pi_stale_declined_kept_through_commit(self):
        # a pi-only stale link survives a declined prune AND the wizard commit
        # that follows: the mirror leaves it (T-21.1-30).
        ghost = os.path.join(self.install, "skills", "ghost")
        pi_ghost = os.path.join(self.pi, "skills", "ghost")
        os.symlink(ghost, pi_ghost)
        ctx, _counts = self._launch(dry=False)
        outcome = ctx.apply_housekeeping(False, False)   # decline the prune
        self.assertTrue(os.path.islink(pi_ghost))
        ctx.commit(outcome["selection"], {"adopt": False})
        self.assertEqual(os.readlink(pi_ghost), ghost)

    def test_pi_predecessor(self):
        # a dangling pi link shaped like an earlier install: listed, repointed
        # with its claude twin on yes, removed with it on no — either answer
        # leaves the old link in the backups dir (SPEC R8).
        old_target = os.path.join(self.old, "skills", "jev-fast-decision")
        claude_jev = os.path.join(self.claude, "skills", "jev-fast-decision")
        os.symlink(old_target, claude_jev)
        os.symlink(old_target, self._pi_link())
        ctx, _counts = self._launch(dry=False)
        self.assertEqual(ctx.housekeeping["predecessors"],
                         ["skills/alpha", "skills/jev-fast-decision",
                          "skills/jev-fast-decision (pi)"])
        new_target = os.path.join(self.install, "skills", "jev-fast-decision")

        ctx.apply_housekeeping(False, True)   # repoint yes
        self.assertEqual(os.readlink(claude_jev), new_target)
        self.assertEqual(os.readlink(self._pi_link()), new_target)
        import glob
        pi_baks = glob.glob(os.path.join(
            self.tmp, ".local", "state", "ai-kit", "backups", "pi",
            "jev-fast-decision.bak-*", "jev-fast-decision"))
        self.assertEqual(len(pi_baks), 1)
        self.assertEqual(os.readlink(pi_baks[0]), old_target)

        # re-create the predecessors; the No answer backs them up too
        os.remove(claude_jev)
        os.remove(self._pi_link())
        os.symlink(old_target, claude_jev)
        os.symlink(old_target, self._pi_link())
        ctx, _counts = self._launch(dry=False)
        ctx.apply_housekeeping(False, False)   # remove
        self.assertFalse(os.path.lexists(claude_jev))
        self.assertFalse(os.path.lexists(self._pi_link()))
        pi_baks = glob.glob(os.path.join(
            self.tmp, ".local", "state", "ai-kit", "backups", "pi",
            "jev-fast-decision.bak-*", "jev-fast-decision"))
        self.assertEqual(len(pi_baks), 2)
        self.assertTrue(any(os.readlink(b) == old_target for b in pi_baks))

    def test_pi_predecessor_only_survives_commit(self):
        # not a first run, dangling pi predecessor, no claude link for jev:
        # the repoint pre-checks the skill, so the commit links the claude
        # path and keeps the repointed pi link (T-21.1-30).
        old_target = os.path.join(self.old, "skills", "jev-fast-decision")
        os.symlink(old_target, self._pi_link())
        ctx, _counts = self._launch(dry=False)
        outcome = ctx.apply_housekeeping(False, True)
        self.assertIn("jev-fast-decision",
                      outcome["selection"].category_sets(setup.CATEGORIES)["skills"])
        ctx.commit(outcome["selection"], {"adopt": False})
        self.assertEqual(os.readlink(self._pi_link()),
                         os.path.join(self.install, "skills", "jev-fast-decision"))
        self.assertEqual(
            os.readlink(os.path.join(self.claude, "skills", "jev-fast-decision")),
            os.path.join(self.install, "skills", "jev-fast-decision"))

    def test_pi_repoint_kept_when_claude_blocked(self):
        # the conflict contract: the accepted pi link survives a claude path
        # link_one leaves alone, byte-identical, with the warning in the log.
        for blocked in ("real dir", "foreign link"):
            old_target = os.path.join(self.old, "skills", "jev-fast-decision")
            claude_jev = os.path.join(self.claude, "skills", "jev-fast-decision")
            if blocked == "real dir":
                os.makedirs(claude_jev)
                marker = os.path.join(claude_jev, "marker")
                with open(marker, "w") as f:
                    f.write("keep")
            else:
                elsewhere = os.path.join(self.tmp, "elsewhere")
                os.makedirs(elsewhere)
                os.symlink(elsewhere, claude_jev)
            os.symlink(old_target, self._pi_link())
            ctx, _counts = self._launch(dry=False)
            outcome = ctx.apply_housekeeping(False, True)
            result = ctx.commit(outcome["selection"], {"adopt": False})
            self.assertEqual(os.readlink(self._pi_link()),
                             os.path.join(self.install, "skills",
                                          "jev-fast-decision"))
            if blocked == "real dir":
                self.assertTrue(os.path.isfile(marker))
            else:
                self.assertEqual(os.readlink(claude_jev),
                                 os.path.join(self.tmp, "elsewhere"))
            self.assertIn("leaving it alone", result["log"])
            self.assertIn(claude_jev, result["log"])
            # reset for the second case
            if blocked == "real dir":
                shutil.rmtree(claude_jev)
            else:
                os.remove(claude_jev)
            os.remove(self._pi_link())

    def test_pi_housekeeping_quiet(self):
        # apply_housekeeping runs on a Textual worker thread: nothing may
        # reach the real stdout/stderr; diagnostics land in the log (D-17).
        old_target = os.path.join(self.old, "skills", "jev-fast-decision")
        os.symlink(old_target, self._pi_link())
        ctx, _counts = self._launch(dry=False)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            outcome = ctx.apply_housekeeping(False, True)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")
        self.assertIn("moved ", outcome["log"])
        self.assertIn(self._pi_link(), outcome["log"])

    def _real_dir_at(self, path):
        """Replace whatever stands at `path` with a real dir holding a marker."""
        if os.path.lexists(path):
            os.remove(path)
        os.makedirs(path)
        with open(os.path.join(path, "marker"), "w") as f:
            f.write("user content")

    def _repo_entry(self, name):
        """Create repo skill `name` in the fake install dir (pre-enumeration)."""
        d = os.path.join(self.install, "skills", name)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w") as f:
            f.write(f"---\nname: {name}\n---\n")

    def _backups(self, root, name):
        import glob
        return glob.glob(os.path.join(self.tmp, ".local", "state", "ai-kit",
                                      "backups", root, f"{name}.bak-*", name))

    def test_housekeeping_lists_replace_candidates(self):
        alpha = os.path.join(self.claude, "skills", "alpha")
        os.remove(alpha)   # drop setUp's dangling predecessor link
        self._real_dir_at(alpha)
        ctx, _counts = self._launch(dry=False)
        self.assertEqual(ctx.housekeeping["replace"], ["skills/alpha (claude)"])
        # a current ai-kit link is never a replace candidate
        shutil.rmtree(alpha)
        os.symlink(os.path.join(self.install, "skills", "alpha"), alpha)
        ctx, _counts = self._launch(dry=False)
        self.assertEqual(ctx.housekeeping["replace"], [])

    def test_apply_housekeeping_replace(self):
        alpha = os.path.join(self.claude, "skills", "alpha")
        os.remove(alpha)
        self._real_dir_at(alpha)
        ctx, _counts = self._launch(dry=False)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            outcome = ctx.apply_housekeeping(False, True, replace=True)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")   # worker thread: never the real stderr
        link = alpha
        self.assertEqual(os.readlink(link),
                         os.path.join(self.install, "skills", "alpha"))
        baks = self._backups("claude", "alpha")
        self.assertEqual(len(baks), 1)
        self.assertTrue(os.path.isfile(os.path.join(baks[0], "marker")))
        self.assertIn("moved ", outcome["log"])
        self.assertIn(alpha, outcome["log"])
        # without replace=True the same situation is left alone
        os.remove(link)
        self._real_dir_at(alpha)
        ctx, _counts = self._launch(dry=False)
        ctx.apply_housekeeping(False, True)
        self.assertTrue(os.path.isfile(os.path.join(alpha, "marker")))

    def test_housekeeping_gates_disjoint(self):
        self._repo_entry("beta")
        self._repo_entry("gamma")
        elsewhere = os.path.join(self.tmp, "elsewhere", "skills", "beta")
        os.makedirs(elsewhere)
        beta = os.path.join(self.claude, "skills", "beta")
        os.symlink(elsewhere, beta)          # live ai-kit-shaped foreign link
        gamma = os.path.join(self.claude, "skills", "gamma")
        self._real_dir_at(gamma)
        ctx, _counts = self._launch(dry=False)
        self.assertEqual(ctx.housekeeping["predecessors"], ["skills/alpha"])
        self.assertEqual(ctx.housekeeping["replace"],
                         ["skills/beta (claude)", "skills/gamma (claude)"])
        ctx.apply_housekeeping(False, True)  # repoint yes, replace No (default)
        self.assertEqual(os.readlink(beta), elsewhere)   # byte-identical, untouched
        self.assertTrue(os.path.isfile(os.path.join(gamma, "marker")))

    def test_launch_wizard_prints_housekeeping_log(self):
        alpha = os.path.join(self.claude, "skills", "alpha")
        os.remove(alpha)
        self._real_dir_at(alpha)
        paths = self._paths()
        entries = setup.enumerate_entries(paths.install_dir)
        installed = setup.installed_links(paths.claude_dir, paths.install_dir)
        wa = _import_wizard_app()

        def _fake_run(ctx):
            ctx.apply_housekeeping(False, True, replace=True)
            return None   # abort AFTER the accepted replace

        class _FakeTty:
            def isatty(self):
                return True

        with mock.patch.object(wa, "run_wizard", _fake_run), \
                mock.patch.object(setup, "stdin_on_tty",
                                  return_value=contextlib.nullcontext()), \
                mock.patch.object(setup.sys, "stderr", new_callable=io.StringIO) as err:
            setup.launch_wizard(paths, entries, installed, _FakeTty(), False,
                                setup.new_counts())
        text = err.getvalue()
        self.assertIn("moved ", text)
        self.assertIn(alpha, text)
        self.assertIn(".bak-", text)

    def test_housekeeping_log_survives_failure(self):
        self._repo_entry("beta")
        alpha = os.path.join(self.claude, "skills", "alpha")
        beta = os.path.join(self.claude, "skills", "beta")
        os.remove(alpha)
        self._real_dir_at(alpha)
        self._real_dir_at(beta)
        paths = self._paths()
        entries = setup.enumerate_entries(paths.install_dir)
        real_move = shutil.move
        calls = {"n": 0}

        def flaky_move(src, dst, *a, **k):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("second move exploded")
            return real_move(src, dst, *a, **k)

        sink: list[str] = []
        callable_hk = setup._make_apply_housekeeping(
            paths, entries, [], [], False, setup.new_counts(),
            replace_cands=[
                ("claude", alpha, os.path.join(self.install, "skills", "alpha"), "alpha"),
                ("claude", beta, os.path.join(self.install, "skills", "beta"), "beta")],
            log_sink=sink)
        with mock.patch.object(setup.shutil, "move", side_effect=flaky_move), \
                self.assertRaises(OSError):
            callable_hk(False, True, replace=True)
        self.assertEqual(len(sink), 1)
        self.assertIn("moved ", sink[0])
        self.assertEqual(sink[0].count("moved "), 1)
        self.assertIn(alpha, sink[0])       # the first move reached the sink
        baks = self._backups("claude", "alpha")
        self.assertEqual(len(baks), 1)      # its backup exists at that dest

    def test_pi_replace_survives_commit(self):
        # not a first run (an ai-kit link for another skill exists), a real dir
        # at the pi skill path and no claude link for jev: the accepted replace
        # pre-checks the skill, so the commit links its claude path and keeps
        # the new pi link instead of the mirror removing it right after.
        alpha = os.path.join(self.claude, "skills", "alpha")
        os.remove(alpha)
        os.symlink(os.path.join(self.install, "skills", "alpha"), alpha)
        pi_jev = self._pi_link()
        self._real_dir_at(pi_jev)
        ctx, _counts = self._launch(dry=False)
        outcome = ctx.apply_housekeeping(False, True, replace=True)
        self.assertIn("jev-fast-decision",
                      outcome["selection"].category_sets(setup.CATEGORIES)["skills"])
        ctx.commit(outcome["selection"], {"adopt": False})
        new_target = os.path.join(self.install, "skills", "jev-fast-decision")
        self.assertEqual(os.readlink(pi_jev), new_target)
        self.assertEqual(
            os.readlink(os.path.join(self.claude, "skills", "jev-fast-decision")),
            new_target)
        baks = self._backups("pi", "jev-fast-decision")
        self.assertEqual(len(baks), 1)
        self.assertTrue(os.path.isfile(os.path.join(baks[0], "marker")))


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestCmdInstallSkipNoStatusline(unittest.TestCase):
    """Task 10 constraint 1: the REAL install flow routes status-line persistence
    through persist_statusline gated on the wizard's adopt decision. A wizard run
    that does NOT adopt must write no claude-statusline.toml and leave settings.json's
    statusLine untouched — proving the production wiring, not just a unit."""

    def test_no_adopt_writes_no_statusline_and_no_settings(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = {"HOME": home, "AI_KIT_DIR": repo}
        paths = setup.resolve_paths(env)

        wa = _import_wizard_app()
        import contextlib

        def _fake_run(ctx):
            # confirm install but DO NOT adopt the status line
            st = dict(ctx.state)
            st["adopt"] = False
            return wa.WizardResult(selection=ctx.selection, state=st)

        class _FakeTty:
            def isatty(self):
                return True

        with mock.patch.object(wa, "run_wizard", _fake_run), \
             mock.patch.object(setup, "stdin_on_tty",
                               return_value=contextlib.nullcontext()), \
             mock.patch.object(setup, "apply_selection"):
            entries = setup.enumerate_entries(paths.install_dir)
            installed = {cat: set() for cat in setup.CATEGORIES}
            setup.launch_wizard(paths, entries, installed, _FakeTty(), False,
                                setup.new_counts())

        self.assertFalse(os.path.exists(paths.config_toml),
                         "components-only run must not write claude-statusline.toml")
        # settings.json statusLine must be untouched (file may not even exist)
        if os.path.exists(paths.settings):
            with open(paths.settings, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertNotIn("statusLine", data)


class TestStatuslineMigration(unittest.TestCase):
    def test_command_ownership_is_exact_and_shell_free(self):
        old = "/tmp/install with spaces/tools/" + setup._LEGACY_ENTRY
        new = "/tmp/install with spaces/tools/claude-status-line.py"
        rewrite = setup._command_ownership().rewrite_owned_command
        # The rewrite must round-trip through the shell untouched: parse the
        # RESULT (never assert on quote style) and compare parsed argv.
        self.assertEqual(shlex.split(rewrite(f'python3 -S "{old}"', old, new)),
                         ["python3", "-S", new])
        # Literal `$` and `$(...)` directory names are data, not substitutions:
        # shlex.join's single quotes keep them literal on re-execution.
        for marker in ("$", "$(id)"):
            old_lit = f"/data/{marker} kit/tools/" + setup._LEGACY_ENTRY
            new_lit = f"/data/{marker} kit/tools/claude-status-line.py"
            with self.subTest(marker=marker):
                rewritten = rewrite(f"python3 -S {shlex.quote(old_lit)}", old_lit, new_lit)
                self.assertEqual(shlex.split(rewritten), ["python3", "-S", new_lit])
                self.assertNotIn('"', rewritten)
        q = shlex.quote(old)  # the script path as a shell argument: a space must not split it
        for command in (f"python3 {q}.backup", f"python3 {q}.bak",
                        f"python3 -c 'print({old})'", f"bash -c '{old}'",
                        f"python3 /other/script.py {q}",
                        # Option values are not the script: -X/-W consume the
                        # next token, -c/-m run no file at all, and any option
                        # outside the no-argument allowlist is foreign.
                        f"python3 -X {q} -c 'print(123)'",
                        f"python3 -W ignore {q}",
                        f"python3 -m mod {q}", f"python3 --check {q}",
                        f"python3 -v {q}", f"python3 - {q}",
                        "python3 -S"):
            self.assertIsNone(rewrite(command, old, new), command)


    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = setup.resolve_paths({"HOME": self.temp.name,
                                         "AI_KIT_DIR": os.path.join(self.temp.name, "kit"),
                                         "XDG_CONFIG_HOME": os.path.join(self.temp.name, "config")})
        os.makedirs(self.paths.config_dir)
        os.makedirs(self.paths.claude_dir)
        os.makedirs(os.path.join(self.paths.install_dir, "tools"))

    def test_rewrites_owned_command_and_moves_config_idempotently(self):
        old = os.path.join(self.paths.install_dir, "tools", setup._LEGACY_ENTRY)
        with open(self.paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"other": 4, "statusLine": {"type": "command",
                      "command": f'python3 -S "{old}"'}}, handle)
        source = os.path.join(self.paths.config_dir, setup._LEGACY_TOML)
        with open(source, "wb") as handle:
            handle.write(b"# legacy config\n")
        self.assertTrue(setup.migrate_statusline(self.paths, False))
        self.assertEqual(setup.detect_statusline(self.paths)["state"], "ours")
        with open(self.paths.config_toml, "rb") as handle:
            self.assertEqual(handle.read(), b"# legacy config\n")
        with open(self.paths.settings, "rb") as handle:
            state = handle.read()
        with open(self.paths.config_toml, "rb") as handle:
            config = handle.read()
        self.assertFalse(setup.migrate_statusline(self.paths, False))
        with open(self.paths.settings, "rb") as handle:
            self.assertEqual(handle.read(), state)
        with open(self.paths.config_toml, "rb") as handle:
            self.assertEqual(handle.read(), config)

    def test_foreign_command_and_both_configs_are_untouched(self):
        old = os.path.join(self.paths.install_dir, "tools", setup._LEGACY_ENTRY)
        with open(self.paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"command": f"bash -c '{old}'"}}, handle)
        source = os.path.join(self.paths.config_dir, setup._LEGACY_TOML)
        with open(source, "wb") as handle:
            handle.write(b"old")
        with open(self.paths.config_toml, "wb") as handle:
            handle.write(b"new")
        with open(self.paths.settings, "rb") as handle:
            before = handle.read()
        warning = io.StringIO()
        with contextlib.redirect_stderr(warning):
            setup.migrate_statusline(self.paths, False)
        with open(self.paths.settings, "rb") as handle:
            self.assertEqual(handle.read(), before)
        with open(source, "rb") as handle:
            self.assertEqual(handle.read(), b"old")
        with open(self.paths.config_toml, "rb") as handle:
            self.assertEqual(handle.read(), b"new")
        self.assertIn(source, warning.getvalue())
        self.assertIn(self.paths.config_toml, warning.getvalue())

    def test_unreadable_settings_warns_and_still_moves_config(self):
        old_config = os.path.join(self.paths.config_dir, setup._LEGACY_TOML)
        with open(self.paths.settings, "wb") as handle:
            handle.write(b"not json\n")
        with open(old_config, "wb") as handle:
            handle.write(b"legacy\n")
        with open(self.paths.settings, "rb") as handle:
            settings_before = handle.read()
        warning = io.StringIO()
        with contextlib.redirect_stderr(warning):
            self.assertTrue(setup.migrate_statusline(self.paths, False))
        with open(self.paths.settings, "rb") as handle:
            self.assertEqual(handle.read(), settings_before)
        self.assertFalse(os.path.exists(old_config))
        with open(self.paths.config_toml, "rb") as handle:
            self.assertEqual(handle.read(), b"legacy\n")
        self.assertIn("cannot parse", warning.getvalue())

    def test_dry_run_reports_both_actions_without_mutation(self):
        old = os.path.join(self.paths.install_dir, "tools", setup._LEGACY_ENTRY)
        with open(self.paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": f"python3 {shlex.quote(old)}"}, handle)
        old_config = os.path.join(self.paths.config_dir, setup._LEGACY_TOML)
        with open(old_config, "wb") as handle:
            handle.write(b"legacy\n")
        with open(self.paths.settings, "rb") as handle:
            settings_before = handle.read()
        warning = io.StringIO()
        with contextlib.redirect_stdout(warning):
            self.assertTrue(setup.migrate_statusline(self.paths, True))
        with open(self.paths.settings, "rb") as handle:
            self.assertEqual(handle.read(), settings_before)
        with open(old_config, "rb") as handle:
            self.assertEqual(handle.read(), b"legacy\n")
        self.assertFalse(os.path.exists(self.paths.config_toml))
        self.assertIn("would migrate statusLine", warning.getvalue())
        self.assertIn(old_config, warning.getvalue())

    def test_publication_failure_keeps_source_and_command_write_precedes_it(self):
        old = os.path.join(self.paths.install_dir, "tools", setup._LEGACY_ENTRY)
        with open(self.paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"command": f"python3 {shlex.quote(old)}", "keep": 1}},
                      handle)
        old_config = os.path.join(self.paths.config_dir, setup._LEGACY_TOML)
        with open(old_config, "wb") as handle:
            handle.write(b"legacy\n")
        with open(self.paths.settings, "rb") as handle:
            settings_before = handle.read()
        with mock.patch.object(setup, "create_if_absent", side_effect=OSError("publish failed")):
            warning = io.StringIO()
            with contextlib.redirect_stderr(warning):
                self.assertTrue(setup.migrate_statusline(self.paths, False))
        with open(self.paths.settings, encoding="utf-8") as handle:
            rewritten = json.load(handle)
        self.assertIn(self.paths.status_line, rewritten["statusLine"]["command"])
        self.assertEqual(rewritten["statusLine"]["keep"], 1)
        with open(self.paths.settings, "rb") as handle:
            self.assertNotEqual(handle.read(), settings_before)
        with open(old_config, "rb") as handle:
            self.assertEqual(handle.read(), b"legacy\n")
        self.assertFalse(os.path.exists(self.paths.config_toml))
        self.assertIn("publish failed", warning.getvalue())

    def test_lost_publication_race_preserves_source_and_winner(self):
        old_config = os.path.join(self.paths.config_dir, setup._LEGACY_TOML)
        with open(old_config, "wb") as handle:
            handle.write(b"legacy\n")
        def publish_race(dest, data):
            with open(dest, "xb") as winner:
                winner.write(b"winner\n")
            return False
        with mock.patch.object(setup, "create_if_absent", side_effect=publish_race):
            warning = io.StringIO()
            with contextlib.redirect_stderr(warning):
                self.assertFalse(setup.migrate_statusline(self.paths, False))
        with open(old_config, "rb") as handle:
            self.assertEqual(handle.read(), b"legacy\n")
        with open(self.paths.config_toml, "rb") as handle:
            self.assertEqual(handle.read(), b"winner\n")
        self.assertIn(old_config, warning.getvalue())
        self.assertIn(self.paths.config_toml, warning.getvalue())


class TestCreateIfAbsent(unittest.TestCase):
    def test_sixteen_processes_publish_one_file_without_temps(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = os.path.join(directory, "shared")
            tools = _TOOLS_DIR
            code = ("import sys; sys.path.insert(0, sys.argv[1]); import setup; "
                    "print(setup.create_if_absent(sys.argv[2], b'data'))")
            pid_path = os.path.join(os.getcwd(), "tmp", "p23", "08", "children.pids")
            os.makedirs(os.path.dirname(pid_path), exist_ok=True)
            children = []
            with open(pid_path, "a", encoding="utf-8") as handle:
                for _ in range(16):
                    child = subprocess.Popen([sys.executable, "-c", code, tools, dest],
                                             stdout=subprocess.PIPE, text=True)
                    children.append(child)
                    handle.write(f"{child.pid}\n")
                    handle.flush()
            winners = [child.communicate(timeout=20)[0].strip() for child in children]
            self.assertEqual(winners.count("True"), 1)
            with open(dest, "rb") as handle:
                self.assertEqual(handle.read(), b"data")
            self.assertEqual(os.listdir(directory), ["shared"])

    def test_existing_destination_wins_and_temp_is_removed(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = os.path.join(directory, "config")
            self.assertTrue(setup.create_if_absent(dest, b"first"))
            self.assertFalse(setup.create_if_absent(dest, b"second"))
            with open(dest, "rb") as handle:
                self.assertEqual(handle.read(), b"first")
            self.assertEqual(os.listdir(directory), ["config"])

    def test_link_permission_failure_falls_back_to_exclusive_create(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = os.path.join(directory, "config")
            with mock.patch.object(setup.os, "link", side_effect=PermissionError):
                self.assertTrue(setup.create_if_absent(dest, b"published"))
            with open(dest, "rb") as handle:
                self.assertEqual(handle.read(), b"published")
            self.assertEqual(os.listdir(directory), ["config"])

    def test_fsync_failure_leaves_no_destination_or_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = os.path.join(directory, "config")
            with mock.patch.object(setup.os, "fsync", side_effect=OSError("sync failed")), \
                    self.assertRaisesRegex(OSError, "sync failed"):
                setup.create_if_absent(dest, b"partial")
            self.assertFalse(os.path.exists(dest))
            self.assertEqual(os.listdir(directory), [])


class TestCmdInstallExternalReconcile(unittest.TestCase):
    """I-1: wizard result drives external-segment install; no double-prompt."""

    def _fake_result(self, seg_state):
        """Build a minimal WizardResult-shaped object (NamedTuple) with the
        given segments state under the Claude host's id (WizardResult.state
        is host-keyed since 23-16); adopt=True so the post-wizard example
        pass runs for that host."""
        import types
        return types.SimpleNamespace(
            selection=None,
            state={"claude": {"segments": seg_state, "layout": [],
                              "dirty": False, "adopt": True}}
        )

    @mock.patch.object(setup, "install_example_segments", return_value=["system_memory"])
    @mock.patch.object(setup, "select_examples")
    @mock.patch.object(setup, "discover_example_segments")
    def test_interactive_install_uses_wizard_state_not_select_examples(
        self, mock_discover, mock_select, mock_install
    ):
        """When wizard returned a result, install_example_segments is called
        with exactly the wizard-enabled segments; select_examples is NOT called."""
        mock_discover.return_value = [
            {"id": "system_memory", "name": "System memory",
             "path": "/fake/system_memory", "filename": "system_memory",
             "default_on": True, "description": "", "icon": "\U0001f4bb",
             "sample": "", "line": 0, "provenance": "bundled"},
        ]
        # Simulate wizard: user ENABLED system_memory.
        fake_result = self._fake_result({"system_memory": True})

        # Invoke just the post-wizard example block logic. We call it via
        # cmd_install with launch_wizard mocked to return our fake result.
        with mock.patch.object(setup, "launch_wizard", return_value=fake_result), \
             mock.patch.object(setup, "resolve_paths", return_value=mock.MagicMock(
                 install_dir="/fake", config_dir="/fake/cfg",
                 claude_dir="/fake/.claude",
                 settings="/fake/.claude/settings.json")), \
             mock.patch.object(setup, "enumerate_entries", return_value={
                 "agents": [], "commands": [], "skills": []}), \
             mock.patch.object(setup, "new_counts",
                               return_value=setup.new_counts()), \
             mock.patch.object(setup, "prune_stale"), \
             mock.patch.object(setup, "adopt_predecessor_links"), \
             mock.patch.object(setup, "installed_links", return_value={}), \
             mock.patch("builtins.print"):
            setup.cmd_install(os.environ.copy(), tty=mock.MagicMock(isatty=lambda: True),
                              dry=False, examples_flag=None)

        # select_examples must NOT have been called (no double-prompt).
        mock_select.assert_not_called()
        # install_example_segments IS called with the wizard-enabled segment.
        mock_install.assert_called_once()
        chosen_arg = mock_install.call_args[0][0]
        self.assertEqual([e["id"] for e in chosen_arg], ["system_memory"])

    @mock.patch.object(setup, "install_example_segments", return_value=[])
    @mock.patch.object(setup, "select_examples", return_value=[])
    @mock.patch.object(setup, "discover_example_segments")
    def test_abort_installs_no_examples(
        self, mock_discover, mock_select, mock_install
    ):
        """When the wizard is aborted (result=None), nothing further is
        installed: neither select_examples nor install_example_segments runs
        (abort is a full no-op for example segments too)."""
        mock_discover.return_value = [
            {"id": "system_memory", "name": "System memory",
             "path": "/fake/system_memory", "filename": "system_memory",
             "default_on": True, "description": "", "icon": "\U0001f4bb",
             "sample": "", "line": 0, "provenance": "bundled"},
        ]
        with mock.patch.object(setup, "launch_wizard", return_value=None), \
             mock.patch.object(setup, "resolve_paths", return_value=mock.MagicMock(
                 install_dir="/fake", config_dir="/fake/cfg",
                 claude_dir="/fake/.claude",
                 settings="/fake/.claude/settings.json")), \
             mock.patch.object(setup, "enumerate_entries", return_value={
                 "agents": [], "commands": [], "skills": []}), \
             mock.patch.object(setup, "new_counts",
                               return_value=setup.new_counts()), \
             mock.patch.object(setup, "prune_stale"), \
             mock.patch.object(setup, "adopt_predecessor_links"), \
             mock.patch.object(setup, "installed_links", return_value={}), \
             mock.patch("builtins.print"):
            setup.cmd_install(os.environ.copy(), tty=mock.MagicMock(isatty=lambda: True),
                              dry=False, examples_flag="none")

        # Abort = no-op: neither path runs.
        mock_select.assert_not_called()
        mock_install.assert_not_called()

    @mock.patch.object(setup, "install_example_segments", return_value=["system_memory"])
    @mock.patch.object(setup, "select_examples", return_value=[])
    @mock.patch.object(setup, "discover_example_segments")
    def test_examples_flag_overrides_wizard_selection_on_confirm(
        self, mock_discover, mock_select, mock_install
    ):
        """On a confirmed install, an explicit --examples flag overrides the
        wizard's toggles via select_examples (no prompt — the flag is set)."""
        mock_discover.return_value = [
            {"id": "system_memory", "name": "System memory",
             "path": "/fake/system_memory", "filename": "system_memory",
             "default_on": True, "description": "", "icon": "\U0001f4bb",
             "sample": "", "line": 0, "provenance": "bundled"},
        ]
        # Wizard confirmed with system_memory toggled OFF; --examples=all must
        # override and select_examples governs the result.
        fake_result = self._fake_result({"system_memory": False})
        with mock.patch.object(setup, "launch_wizard", return_value=fake_result), \
             mock.patch.object(setup, "resolve_paths", return_value=mock.MagicMock(
                 install_dir="/fake", config_dir="/fake/cfg",
                 claude_dir="/fake/.claude",
                 settings="/fake/.claude/settings.json")), \
             mock.patch.object(setup, "enumerate_entries", return_value={
                 "agents": [], "commands": [], "skills": []}), \
             mock.patch.object(setup, "new_counts",
                               return_value=setup.new_counts()), \
             mock.patch.object(setup, "prune_stale"), \
             mock.patch.object(setup, "adopt_predecessor_links"), \
             mock.patch.object(setup, "installed_links", return_value={}), \
             mock.patch("builtins.print"):
            setup.cmd_install(os.environ.copy(), tty=mock.MagicMock(isatty=lambda: True),
                              dry=False, examples_flag="all")

        # Explicit flag → select_examples governs the override path.
        mock_select.assert_called_once()


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestReadComponentDesc(unittest.TestCase):
    """_read_component_desc parses description: from YAML frontmatter."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_file(self, relpath, content):
        p = os.path.join(self.tmp, relpath)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        return p

    def test_reads_description_from_md_file(self):
        p = self._make_file("my-cmd.md",
                            "---\nname: my-cmd\ndescription: Does the thing\n---\n")
        self.assertEqual(setup._read_component_desc(p), "Does the thing")

    def test_reads_description_from_skill_directory(self):
        self._make_file("my-skill/SKILL.md",
                        "---\nname: my-skill\ndescription: Skill description here\n---\n")
        skill_dir = os.path.join(self.tmp, "my-skill")
        self.assertEqual(setup._read_component_desc(skill_dir), "Skill description here")

    def test_returns_empty_string_when_no_frontmatter(self):
        p = self._make_file("bare.md", "# Just a heading\nNo frontmatter here.\n")
        self.assertEqual(setup._read_component_desc(p), "")

    def test_returns_empty_string_when_file_missing(self):
        self.assertEqual(
            setup._read_component_desc(os.path.join(self.tmp, "nonexistent.md")), "")

    def test_folds_block_scalar_into_one_line(self):
        # `description: >-` with the text on the following indented lines must
        # be joined, not returned as ">-" (the original bug).
        p = self._make_file("blk.md",
                            "---\nname: blk\ndescription: >-\n"
                            "  First line of the block\n"
                            "  and the second line.\n"
                            "tools: Read\n---\n")
        self.assertEqual(setup._read_component_desc(p),
                         "First line of the block and the second line.")

    def test_folds_literal_block_scalar(self):
        p = self._make_file("lit.md",
                            "---\ndescription: |\n  line one\n  line two\n---\n")
        self.assertEqual(setup._read_component_desc(p), "line one line two")

    def test_block_scalar_stops_at_next_key(self):
        # A following less-indented key terminates the block.
        p = self._make_file("stop.md",
                            "---\ndescription: >-\n  only this line\n"
                            "name: stop\n---\n")
        self.assertEqual(setup._read_component_desc(p), "only this line")

    def test_strips_quotes_on_inline_value(self):
        p = self._make_file("q.md",
                            '---\ndescription: "Quoted value"\n---\n')
        self.assertEqual(setup._read_component_desc(p), "Quoted value")

    def test_caps_long_description_at_max(self):
        long = "word " * 100  # 500 chars
        p = self._make_file("long.md",
                            f"---\ndescription: {long}\n---\n")
        out = setup._read_component_desc(p)
        self.assertLessEqual(len(out), setup._DESC_MAX)
        self.assertTrue(out.endswith("…"))

    def test_returns_empty_when_description_absent(self):
        p = self._make_file("nodesc.md", "---\nname: nodesc\ntools: Read\n---\n")
        self.assertEqual(setup._read_component_desc(p), "")

    def test_real_block_scalar_skill_is_folded(self):
        # Ground against a real bundled skill that uses `description: >-`.
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        skill = os.path.join(repo, "skills", "markdown-to-pdf")
        if not os.path.isdir(skill):
            self.skipTest("bundled skill markdown-to-pdf not present")
        out = setup._read_component_desc(skill)
        self.assertTrue(out, "expected a non-empty description")
        self.assertNotIn(">-", out)
        self.assertNotIn("\n", out)
        self.assertLessEqual(len(out), setup._DESC_MAX)


_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestReadFrontmatter(unittest.TestCase):
    """_read_frontmatter: name + description in every scalar shape components use, and the
    real skills/ and agents/ entries all carry a name and a non-empty description."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _front(self, body):
        path = os.path.join(self.tmp, "c.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"---\n{body}---\n# body\n")
        return setup._read_frontmatter(path)

    def test_each_scalar_shape(self):
        cases = (
            ("description: plain text\n", "plain text"),
            ('description: "say \\"hi\\": now \\u00e9"\n', 'say "hi": now é'),
            ("description: 'it''s: fine'\n", "it's: fine"),
            ('description: "first line\n  second line"\n', "first line second line"),
            ("description: plain start\n  and more\n", "plain start and more"),
            ("description: >-\n  folded one\n  folded two\n", "folded one folded two"),
            ("description: |\n  literal one\n\n  literal two\n", "literal one literal two"),
            ("description: >2\n    indented marker\n", "indented marker"),
            ("description:\n  value on the next line\n", "value on the next line"),
        )
        for body, want in cases:
            with self.subTest(body=body):
                front = self._front(f"name: shown-name\n{body}tools: Read\n")
                self.assertEqual(front["description"], want)
                self.assertEqual(front["name"], "shown-name")
                self.assertEqual(front["tools"], "Read")

    def test_comments_and_a_missing_name(self):
        front = self._front("# a comment\ndescription: d\n")
        self.assertEqual(front, {"description": "d"})

    def test_no_frontmatter_or_unreadable_gives_empty(self):
        path = os.path.join(self.tmp, "bare.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write("# no frontmatter\n")
        self.assertEqual(setup._read_frontmatter(path), {})
        self.assertEqual(setup._read_frontmatter(os.path.join(self.tmp, "absent.md")), {})
        self.assertEqual(setup._read_frontmatter(""), {})


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestComponentMetaInContext(unittest.TestCase):
    """_build_wizard_context populates component_meta from real frontmatter."""

    def _ctx(self):
        wa = _import_wizard_app()
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, ignore_errors=True)
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = {"HOME": home, "AI_KIT_DIR": repo}
        paths = setup.resolve_paths(env)
        entries = setup.enumerate_entries(paths.install_dir)
        installed = {cat: set() for cat in setup.CATEGORIES}
        return setup._build_wizard_context(paths, entries, installed, wa,
                                           hosts=("claude",))

    def test_component_meta_is_dict(self):
        ctx = self._ctx()
        self.assertIsInstance(ctx.component_meta, dict)

    def test_component_meta_keys_match_selection_names(self):
        ctx = self._ctx()
        sel_names = {name for _, name, _ in ctx.selection.items}
        for name in sel_names:
            self.assertIn(name, ctx.component_meta,
                          f"component {name!r} missing from component_meta")

    def test_component_meta_values_are_strings(self):
        ctx = self._ctx()
        for name, desc in ctx.component_meta.items():
            self.assertIsInstance(desc, str,
                                  f"component_meta[{name!r}] must be str, got {type(desc)}")

    def test_component_titles_come_from_frontmatter_names(self):
        ctx = self._ctx()
        self.assertEqual(ctx.component_titles.get("ai-kit-judge.md"), "ai-kit-judge")
        self.assertEqual(ctx.component_titles.get("cst-refactor"), "cst-refactor")
        self.assertEqual(ctx.component_titles.get("ai-kit-project-rules"), "ai-kit-project-rules")
        self.assertTrue(ctx.component_meta["ai-kit-project-rules"].strip())
        self.assertNotIn("ai-kit-project-rules-agents", ctx.component_meta)


CURSOR_PAYLOAD = os.path.join(FIXTURE_DIR, "cursor", "payload_synthetic.json")


class TestCursorConfigPathResolver(unittest.TestCase):
    """D-21: one shared Cursor path resolver, non-blank precedence, no platform gate.

    These rows pin the EXPECTED precedence (what the Cursor CLI itself does), not
    parity between two implementations: `Paths.cursor_config_dir` comes from
    `config_doctor_checks.resolve_runtime_config_paths()` and nothing else, while
    `cursor_dir` keeps its older two-step rule and hooks use the home directory.
    """

    def test_shared_resolver_nonblank_precedence(self):
        cases = [
            ({"HOME": "/h", "CURSOR_CONFIG_DIR": "/cc"}, "/cc/cli-config.json"),
            ({"HOME": "/h", "CURSOR_CONFIG_DIR": "", "XDG_CONFIG_HOME": "/xd"},
             "/xd/cursor/cli-config.json"),
            # a whitespace-only override is blank: it falls through, not "/cli-config.json"
            ({"HOME": "/h", "CURSOR_CONFIG_DIR": "   ", "XDG_CONFIG_HOME": "/xd"},
             "/xd/cursor/cli-config.json"),
            ({"HOME": "/h", "CURSOR_CONFIG_DIR": "", "XDG_CONFIG_HOME": ""},
             "/h/.cursor/cli-config.json"),
            ({"HOME": "/h", "XDG_CONFIG_HOME": "  "}, "/h/.cursor/cli-config.json"),
            ({"HOME": "/h"}, "/h/.cursor/cli-config.json"),
        ]
        for env, expected in cases:
            with self.subTest(env=env):
                self.assertEqual(
                    config_doctor_checks.resolve_runtime_config_paths(env)["cursor"], expected)
                self.assertEqual(setup.resolve_paths(env).cursor_cli_config, expected)

    def test_paths_gains_the_five_cursor_fields(self):
        paths = setup.resolve_paths({"HOME": "/h", "AI_KIT_DIR": "/kit",
                                     "XDG_CONFIG_HOME": "/xd"})
        self.assertEqual(paths.cursor_config_dir, "/xd/cursor")
        self.assertEqual(paths.cursor_cli_config, "/xd/cursor/cli-config.json")
        self.assertEqual(paths.cursor_status_line, "/kit/tools/cursor-status-line.py")
        self.assertEqual(paths.cursor_config_toml, "/xd/ai-kit/cursor-statusline.toml")
        self.assertEqual(paths.cursor_sample, "/kit/tools/cursor-statusline.toml.sample")

    def test_hooks_cursor_dir_is_unchanged_by_xdg(self):
        # Hooks use HOME while CLI config follows its own override precedence.
        paths = setup.resolve_paths({"HOME": "/h", "XDG_CONFIG_HOME": "/xd"})
        self.assertEqual(paths.cursor_dir, "/h/.cursor")
        self.assertEqual(paths.cursor_hooks, "/h/.cursor/hooks.json")
        self.assertEqual(paths.cursor_config_dir, "/xd/cursor")
        with_home = setup.resolve_paths({"HOME": "/h", "CURSOR_CONFIG_DIR": "/cc"})
        self.assertEqual(with_home.cursor_dir, "/cc")
        self.assertEqual(with_home.cursor_hooks, "/h/.cursor/hooks.json")


class TestHeadlessCursorStatusline(unittest.TestCase):
    """SPEC R11 Cursor side: a detected install gets ai-kit's status line, in the
    CLI's own schema, written through the shared atomic primitives — from a
    scratch HOME only."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install_dir = os.path.join(self.tmp, "install")
        self.claude_dir = os.path.join(self.tmp, "claude")
        self.cursor_dir = os.path.join(self.tmp, "cursor")
        skill = os.path.join(self.install_dir, "skills", "alpha")
        os.makedirs(skill)
        open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8").close()
        os.makedirs(os.path.join(self.install_dir, "tools"))
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install_dir,
                    "CLAUDE_CONFIG_DIR": self.claude_dir,
                    "CURSOR_CONFIG_DIR": self.cursor_dir,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}

    def _paths(self, **extra):
        return setup.resolve_paths({**self.env, **extra})

    def _headless(self, hosts, **extra):
        env = {**self.env, **extra}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = setup.cmd_install_headless(env, False, None, list(hosts), False)
        return rc, out.getvalue(), err.getvalue()

    def _config(self):
        with open(os.path.join(self.cursor_dir, "cli-config.json"), encoding="utf-8") as f:
            return json.load(f)

    def _raw(self):
        with open(os.path.join(self.cursor_dir, "cli-config.json"), "rb") as f:
            return f.read()

    def test_detected_cursor_dir_gets_the_exact_two_key_entry(self):
        os.makedirs(self.cursor_dir)
        rc, _, _ = self._headless(["cursor"])
        self.assertEqual(rc, 0)
        entry = self._config()["statusLine"]
        self.assertEqual(set(entry), {"type", "command"})
        self.assertEqual(entry["type"], "command")
        status_line = os.path.join(self.install_dir, "tools", "cursor-status-line.py")
        self.assertEqual(entry["command"], f"python3 -S {shlex.quote(status_line)}")
        # SPEC R11 encoding edge: re-serialized with 2-space indent.
        self.assertEqual(self._raw(), json.dumps({"statusLine": entry}, indent=2).encode() + b"\n")

    def test_adjacency_existing_dir_without_config_file_is_detected(self):
        os.makedirs(self.cursor_dir)
        with open(os.path.join(self.cursor_dir, "hooks.json"), "w", encoding="utf-8") as f:
            f.write("{}\n")
        self.assertFalse(os.path.exists(os.path.join(self.cursor_dir, "cli-config.json")))
        detected = setup.statusline_hosts_detected(self._paths())
        self.assertEqual(detected, ["cursor"])
        rc, _, _ = self._headless(["cursor"])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.isfile(os.path.join(self.cursor_dir, "cli-config.json")))
        with open(os.path.join(self.cursor_dir, "hooks.json"), "rb") as f:
            self.assertEqual(f.read(), b"{}\n")

    def test_absent_cursor_dir_is_never_materialized(self):
        # SPEC R11 adjacency edge, other half: no dir means no file, and the
        # bare form reports the skip rather than silently creating ~/.cursor.
        os.makedirs(self.claude_dir)
        self.assertFalse(os.path.exists(self.cursor_dir))
        rc, out, _ = self._headless(setup.STATUSLINE_HOSTS)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.cursor_dir))
        self.assertIn("skipped ai-kit status line — no cursor dir", out)
        with open(os.path.join(self.claude_dir, "settings.json"), encoding="utf-8") as f:
            self.assertIn("statusLine", json.load(f))

    def test_no_host_detected_reports_nothing_to_wire_and_exits_zero(self):
        # SPEC R11 empty edge.
        rc, out, _ = self._headless(setup.STATUSLINE_HOSTS)
        self.assertEqual(rc, 0)
        self.assertIn("nothing to wire", out)
        self.assertFalse(os.path.exists(self.cursor_dir))
        self.assertFalse(os.path.exists(self.claude_dir))

    def test_install_dir_with_space_quotes_the_entry_path(self):
        spaced = os.path.join(self.tmp, "install dir with spaces")
        os.makedirs(os.path.join(spaced, "skills", "alpha"))
        os.makedirs(os.path.join(spaced, "tools"))
        shutil.copy(os.path.join(self.install_dir, "skills", "alpha", "SKILL.md"),
                    os.path.join(spaced, "skills", "alpha", "SKILL.md"))
        os.makedirs(self.cursor_dir)
        rc, _, _ = self._headless(["cursor"], AI_KIT_DIR=spaced)
        self.assertEqual(rc, 0)
        command = self._config()["statusLine"]["command"]
        expected_entry = os.path.join(spaced, "tools", "cursor-status-line.py")
        self.assertTrue(command.startswith("python3 -S '"), command)
        self.assertEqual(command, f"python3 -S '{expected_entry}'")
        # and the quoted form is still recognized as ai-kit's own
        quoted_paths = self._paths(AI_KIT_DIR=spaced)
        self.assertEqual(setup.detect_statusline_cursor(quoted_paths)["state"], "ours")

    def test_wired_command_renders_a_line_from_the_synthetic_payload(self):
        # The whole point of wiring: the command setup wrote actually runs. Uses
        # the real checkout entry (AI_KIT_DIR) against a scratch HOME/cache — the
        # same synthetic fixture and fresh cache tests/test_cursor_status_line.py uses.
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        os.makedirs(self.cursor_dir)
        rc, _, err = self._headless(["cursor"], AI_KIT_DIR=repo)
        self.assertEqual(rc, 0, err)
        command = self._config()["statusLine"]["command"]
        argv = shlex.split(command)
        self.assertEqual(argv[0], "python3")
        cache = os.path.join(self.tmp, "cache")
        cache_path, _lock = cursor_quota.probe_cache_paths(os.path.join(cache, "ai-kit"))
        self.assertTrue(cursor_quota.probe_write_cache(
            cache_path, cursor_quota.core_synthetic_cache(time.time())))
        with open(CURSOR_PAYLOAD, encoding="utf-8") as handle:
            payload = handle.read()
        proc = subprocess.run(
            [sys.executable, *argv[1:]], input=payload, text=True,
            capture_output=True, check=False, timeout=30,
            env={"HOME": self.tmp, "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config"),
                 "XDG_CACHE_HOME": cache, "CURSOR_CONFIG_DIR": self.cursor_dir,
                 "PATH": os.defpath})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.strip())

    def test_unparseable_cli_config_is_refused_and_left_byte_identical(self):
        os.makedirs(self.cursor_dir)
        config = os.path.join(self.cursor_dir, "cli-config.json")
        with open(config, "w", encoding="utf-8") as f:
            f.write("{ not json KEEP-ME\n")
        with open(config, "rb") as f:
            before = f.read()
        rc, _, err = self._headless(["cursor"])
        self.assertEqual(rc, 1)
        self.assertIn("cannot parse", err)
        with open(config, "rb") as f:
            self.assertEqual(f.read(), before)

    _JSONC = ('{\n  // Cursor keeps comments in some configs\n'
              '  "padding": 2,\n  "statusLine": {"type": "command", "command": "/usr/bin/mybar"}'
              '\n}\n')

    def test_jsonc_commented_config_is_never_rewritten(self):
        # A commented file is valid JSONC that Cursor itself can read, but ai-kit's
        # writer emits plain JSON: rewriting would silently delete the comments, so
        # the file stays byte-for-byte identical and the warning says why.
        os.makedirs(self.cursor_dir)
        config = os.path.join(self.cursor_dir, "cli-config.json")
        with open(config, "w", encoding="utf-8") as f:
            f.write(self._JSONC)
        with open(config, "rb") as f:
            before = f.read()
        rc, _, err = self._headless(["cursor"])
        self.assertEqual(rc, 1)
        self.assertIn("JSONC", err)
        self.assertIn("comments", err)
        with open(config, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_detection_reads_through_comments_but_the_writer_still_refuses(self):
        # Detection is comment-tolerant so it never reports "unset" for a file that
        # holds a foreign entry; refusal happens at the WRITE, with the reason.
        os.makedirs(self.cursor_dir)
        config = os.path.join(self.cursor_dir, "cli-config.json")
        with open(config, "w", encoding="utf-8") as f:
            f.write(self._JSONC)
        state = setup.detect_statusline_cursor(self._paths())
        self.assertEqual(state["state"], "foreign")
        self.assertEqual(state["current_command"], "/usr/bin/mybar")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            wired = setup.wire_statusline_cursor(config, "tools/cursor-status-line.py",
                                                 io.StringIO("y\n"), False)
        self.assertFalse(wired)
        self.assertIn("JSONC", err.getvalue())
        with open(config, "rb") as f:
            self.assertEqual(f.read(), self._JSONC.encode())

    def test_unwire_refuses_a_commented_config_naming_the_reason(self):
        os.makedirs(self.cursor_dir)
        config = os.path.join(self.cursor_dir, "cli-config.json")
        entry = self._paths().cursor_status_line
        ours = json.dumps({"type": "command", "command": f"python3 -S {shlex.quote(entry)}"})
        with open(config, "w", encoding="utf-8") as f:
            f.write(f'{{\n  // keep me\n  "statusLine": {ours}\n}}\n')
        with open(config, "rb") as f:
            before = f.read()
        self.assertEqual(setup._cursor_config_read(config)[0], "jsonc")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertFalse(setup.unwire_statusline_cursor(config, entry, False))
        self.assertIn("JSONC", err.getvalue())
        with open(config, "rb") as f:
            self.assertEqual(f.read(), before)


class TestStatuslineOwnershipCounterexamples(unittest.TestCase):
    """D-23: the shared exact-argv parser, not a substring, decides ownership.

    Every row is checked on both hosts where the host has the shape, across
    migration, detection, refresh and uninstall: a `.backup`/`.bak` copy of our
    own script, and a foreign script that merely receives our path as an
    argument, must never be mistaken for ai-kit's entry.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = os.path.join(self.tmp, "home")
        self.install = os.path.join(self.tmp, "install")
        self.env = {"HOME": self.home, "AI_KIT_DIR": self.install,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}
        self.paths = setup.resolve_paths(self.env)
        self.legacy = os.path.join(self.install, "tools", setup._LEGACY_ENTRY)
        os.makedirs(self.paths.claude_dir, exist_ok=True)
        os.makedirs(self.paths.cursor_config_dir, exist_ok=True)

    def _claude(self, command):
        with open(self.paths.settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": command}}, f)

    def _cursor(self, command):
        with open(self.paths.cursor_cli_config, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": command}}, f)

    def _counterexamples(self):
        ours = self.paths.status_line
        return [f"python3 -S {ours}.backup", f"python3 -S {ours}.bak",
                f"python3 -S /usr/bin/other.py {ours}",
                f"bash -c 'python3 -S {ours}'", f"cd /x && python3 -S {ours}",
                # Interpreter-option forms the ownership parser must reject on
                # BOTH hosts: an option value is not the script argument.
                f"python3 -X {ours} -c 'print(123)'", f"python3 -W ignore {ours}",
                f"python3 -m mod {ours}", f"python3 --check {ours}",
                f"python3 -v {ours}"]

    def test_alias_spelled_line_stays_ours_on_both_hosts(self):
        """A line written through an alias spelling of the kit (symlinked HOME) is ours."""
        os.makedirs(os.path.join(self.install, "tools"), exist_ok=True)
        alias = os.path.join(self.tmp, "alias")
        os.symlink(self.install, alias)
        command = f"python3 -S {shlex.quote(os.path.join(alias, 'tools', 'claude-status-line.py'))}"
        self._claude(command)
        self.assertEqual(setup.detect_statusline(self.paths)["state"], "ours")
        self._cursor(command.replace("claude-status-line", "cursor-status-line"))
        self.assertEqual(setup.detect_statusline_cursor(self.paths)["state"], "ours")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertTrue(setup.unwire_statusline(
                self.paths.settings, self.paths.install_dir, False))
        with open(self.paths.settings, encoding="utf-8") as f:
            self.assertNotIn("statusLine", json.load(f))

    def test_counterexamples_are_foreign_on_both_hosts(self):
        for command in self._counterexamples():
            with self.subTest(command=command):
                self._claude(command)
                self.assertEqual(setup.detect_statusline(self.paths)["state"], "foreign")
                self._cursor(command)
                self.assertEqual(
                    setup.detect_statusline_cursor(self.paths)["state"], "foreign")

    def test_headless_refresh_refuses_and_leaves_both_files(self):
        for command in self._counterexamples():
            with self.subTest(command=command):
                self._claude(command)
                self._cursor(command)
                with open(self.paths.settings, "rb") as f:
                    claude_before = f.read()
                with open(self.paths.cursor_cli_config, "rb") as f:
                    cursor_before = f.read()
                with contextlib.redirect_stderr(io.StringIO()):
                    claude_ok = setup.wire_statusline(
                        self.paths.settings, self.paths.status_line, None, False)
                    cursor_ok = setup.wire_statusline_cursor(
                        self.paths.cursor_cli_config, self.paths.cursor_status_line, None, False)
                self.assertFalse(claude_ok)
                self.assertFalse(cursor_ok)
                with open(self.paths.settings, "rb") as f:
                    self.assertEqual(f.read(), claude_before)
                with open(self.paths.cursor_cli_config, "rb") as f:
                    self.assertEqual(f.read(), cursor_before)

    def test_uninstall_leaves_them_and_removes_the_real_entry(self):
        for command in self._counterexamples():
            with self.subTest(command=command):
                self._claude(command)
                self._cursor(command)
                with open(self.paths.settings, "rb") as f:
                    claude_before = f.read()
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    rc = setup.cmd_uninstall(self.env, dry=False)
                self.assertEqual(rc, 0)
                with open(self.paths.settings, "rb") as f:
                    self.assertEqual(f.read(), claude_before)
                with open(self.paths.cursor_cli_config, encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["statusLine"]["command"], command)
        self._claude(f"python3 -S {shlex.quote(self.paths.status_line)}")
        self._cursor(f"python3 -S {shlex.quote(self.paths.cursor_status_line)}")
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(setup.cmd_uninstall(self.env, dry=False), 0)
        with open(self.paths.settings, encoding="utf-8") as f:
            self.assertNotIn("statusLine", json.load(f))
        with open(self.paths.cursor_cli_config, encoding="utf-8") as f:
            self.assertNotIn("statusLine", json.load(f))

    def test_migration_leaves_a_legacy_named_counterexample_alone(self):
        # Migration is the fourth path the shared parser governs: only an argv
        # whose script IS the legacy entry moves.
        for command in (f"python3 -S {self.legacy}.backup",
                        f"python3 -S /usr/bin/other.py {self.legacy}"):
            with self.subTest(command=command):
                self._claude(command)
                with open(self.paths.settings, "rb") as f:
                    before = f.read()
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    self.assertFalse(setup.migrate_statusline(self.paths, False))
                with open(self.paths.settings, "rb") as f:
                    self.assertEqual(f.read(), before)
        self._claude(f"python3 -S {shlex.quote(self.legacy)}")
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertTrue(setup.migrate_statusline(self.paths, False))
        self.assertEqual(setup.detect_statusline(self.paths)["state"], "ours")

    def test_ownership_helper_is_the_parser_not_a_substring(self):
        quoted = shlex.quote(self.paths.cursor_status_line)
        self.assertTrue(setup._command_is_ours(
            f"python3 -S {quoted}", self.paths.cursor_status_line))
        self.assertTrue(setup._command_is_ours(
            f"python3 -S '{self.paths.cursor_status_line}'", self.paths.cursor_status_line))
        self.assertFalse(setup._command_is_ours(
            f"python3 -S {self.paths.cursor_status_line}-extra", self.paths.cursor_status_line))
        self.assertFalse(setup._command_is_ours(
            f"python3 -S /x/{os.path.basename(self.paths.cursor_status_line)}",
            self.paths.cursor_status_line))


class TestStatuslineHostMatrix(unittest.TestCase):
    """SPEC R11 acceptance: 2 hosts x 3 states x 3 modes, one table.

    Claude's file is settings.json, Cursor's is cli-config.json; the states are
    unset / ours / foreign; the modes are the two interactive answers and
    headless (tty=None, exactly what _headless_wire_statusline passes). Every row
    runs against a scratch HOME with CLAUDE_CONFIG_DIR/CURSOR_CONFIG_DIR inside
    it, and every row checks the same two invariants: unrelated keys keep their
    parsed values AND their order, and a foreign entry is only ever replaced by a
    human 'y'.
    """

    HOSTS = ("claude", "cursor")
    STATES = ("unset", "ours", "foreign")
    MODES = ("interactive-yes", "interactive-no", "headless")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": os.path.join(self.tmp, "install"),
                    "CLAUDE_CONFIG_DIR": os.path.join(self.tmp, ".claude"),
                    "CURSOR_CONFIG_DIR": os.path.join(self.tmp, ".cursor"),
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}
        self.paths = setup.resolve_paths(self.env)
        for directory in (self.paths.claude_dir, self.paths.cursor_config_dir):
            os.makedirs(directory, exist_ok=True)

    def _file(self, host):
        return self.paths.settings if host == "claude" else self.paths.cursor_cli_config

    def _entry(self, host):
        return self.paths.status_line if host == "claude" else self.paths.cursor_status_line

    def _command(self, host, entry=None):
        entry = self._entry(host) if entry is None else entry
        quoted = shlex.quote(entry)
        return f"python3 -S {quoted}"

    def _ours(self, host):
        """ai-kit's own entry, with the optional Cursor knobs the user set."""
        if host == "claude":
            return {"type": "command", "command": self._command(host)}
        return {"type": "command", "command": self._command(host), "padding": 1,
                "updateIntervalMs": 500, "timeoutMs": 3000}

    def _seed(self, host, state):
        data = {"theme": "dark", "unrelated": {"nested": [1, 2]}}
        if state != "unset":
            data["statusLine"] = (self._ours(host) if state == "ours"
                                  else {"type": "command", "command": "/usr/bin/mybar"})
        with open(self._file(host), "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.write("\n")

    def _wire(self, host, mode):
        answer = "y\n" if mode == "interactive-yes" else "n\n"
        tty = None if mode == "headless" else io.StringIO(answer)
        if host == "claude":
            return setup.wire_statusline(self._file(host), self._entry(host), tty, False)
        return setup.wire_statusline_cursor(self._file(host), self._entry(host), tty, False)

    def _load(self, host):
        with open(self._file(host), encoding="utf-8") as handle:
            return json.load(handle)

    def _raw(self, host):
        with open(self._file(host), "rb") as handle:
            return handle.read()

    def test_matrix_two_hosts_three_states_three_modes(self):
        rows = 0
        for host in self.HOSTS:
            for state in self.STATES:
                for mode in self.MODES:
                    with self.subTest(host=host, state=state, mode=mode):
                        rows += 1
                        self._seed(host, state)
                        before = self._raw(host)
                        out, err = io.StringIO(), io.StringIO()
                        with contextlib.redirect_stdout(out), \
                                contextlib.redirect_stderr(err):
                            ok = self._wire(host, mode)
                        replaced = state != "foreign" or mode == "interactive-yes"
                        self.assertEqual(ok, replaced)
                        data = self._load(host)
                        if replaced:
                            self.assertEqual(data["statusLine"]["command"], self._command(host))
                        else:
                            self.assertEqual(self._raw(host), before)
                        self.assertEqual(data["theme"], "dark")
                        self.assertEqual(data["unrelated"], {"nested": [1, 2]})
                        self.assertEqual([k for k in data if k != "statusLine"],
                                         ["theme", "unrelated"])
                        if state != "unset":
                            self.assertIn("statusLine", list(data))
        self.assertGreaterEqual(rows, 18)

    def test_matrix_foreign_headless_exits_one_on_both_hosts(self):
        # T-23-46 at the command level: the prohibition is enforced end to end,
        # the file stays byte-identical and the run fails loudly.
        for host in self.HOSTS:
            with self.subTest(host=host):
                self._seed(host, "foreign")
                with open(self._file(host), "rb") as handle:
                    before = handle.read()
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = setup.cmd_install_headless(self.env, False, None, True, False)
                self.assertEqual(rc, 1)
                self.assertIn("foreign", err.getvalue())
                with open(self._file(host), "rb") as handle:
                    self.assertEqual(handle.read(), before)

    def test_cursor_ours_refresh_changes_only_command(self):
        # A command the parser owns but renders differently (quoted path): the
        # refresh normalizes `command` and touches nothing else in the object.
        entry = self._entry("cursor")
        seeded = f'python3 -S "{entry}"'  # the same argv as the canonical form, another rendering
        with open(self.paths.cursor_cli_config, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": seeded,
                                      "padding": 1, "updateIntervalMs": 500,
                                      "timeoutMs": 3000}}, handle)
        before = self._load("cursor")["statusLine"]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertTrue(setup.wire_statusline_cursor(
                self.paths.cursor_cli_config, entry, None, False))
        after = self._load("cursor")["statusLine"]
        self.assertEqual(after["command"], self._command("cursor"))
        self.assertNotEqual(after["command"], seeded)
        self.assertEqual({k: v for k, v in after.items() if k != "command"},
                         {k: v for k, v in before.items() if k != "command"})
        self.assertEqual(set(after), {"type", "command", "padding",
                                      "updateIntervalMs", "timeoutMs"})

    def test_cursor_new_entry_writes_no_non_default_knob(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertTrue(setup.wire_statusline_cursor(
                self.paths.cursor_cli_config, self._entry("cursor"), None, False))
        self.assertEqual(set(self._load("cursor")["statusLine"]), {"type", "command"})

    def test_cursor_invalid_shapes_refused_by_writer_and_foreign_by_detector(self):
        cases = {
            "bare string": "/usr/bin/mybar",
            "shell type": {"type": "shell", "command": "python3 -S /x"},
            "empty command": {"type": "command", "command": ""},
            "unknown key": {"type": "command", "command": "/usr/bin/mybar", "color": "red"},
            "bool padding": {"type": "command", "command": "/usr/bin/mybar", "padding": True},
            "negative padding": {"type": "command", "command": "/usr/bin/mybar", "padding": -1},
            "zero interval": {"type": "command", "command": "/usr/bin/mybar",
                              "updateIntervalMs": 0},
            "string timeout": {"type": "command", "command": "/usr/bin/mybar",
                               "timeoutMs": "2000"},
            "command not a string": {"type": "command", "command": 7},
            "list shape": ["python3", "-S", "/x"],
        }
        for label, value in cases.items():
            with self.subTest(case=label):
                with open(self.paths.cursor_cli_config, "w", encoding="utf-8") as handle:
                    json.dump({"theme": "dark", "statusLine": value}, handle)
                with open(self.paths.cursor_cli_config, "rb") as handle:
                    before = handle.read()
                self.assertEqual(
                    setup.detect_statusline_cursor(self.paths)["state"], "foreign", label)
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    ok = setup.wire_statusline_cursor(
                        self.paths.cursor_cli_config, self._entry("cursor"), None, False)
                self.assertFalse(ok, label)
                with open(self.paths.cursor_cli_config, "rb") as handle:
                    self.assertEqual(handle.read(), before, label)

    def test_writer_refuses_when_the_entry_changed_before_the_write(self):
        # T-23-47: the CLI rewrites its own file. The writer classifies one read,
        # then re-reads and re-classifies immediately before _atomic_write_json,
        # and aborts unless the file still holds exactly the entry it saw (the
        # one a human may have just approved). The patch target is the Cursor
        # host's own reader, so this proves the re-read ran and acted.
        entry = self._entry("cursor")
        config = self.paths.cursor_cli_config
        ours = {"type": "command", "command": f"python3 -S {shlex.quote(entry)}"}
        other = {"type": "command", "command": "/usr/bin/other"}
        rows = [
            ("unset became foreign", {"theme": "dark"}, {"theme": "dark", "statusLine": other},
             "write aborted"),
            ("ours became foreign", {"theme": "dark", "statusLine": ours},
             {"theme": "dark", "statusLine": other}, "write aborted"),
            ("ours became unreadable", {"theme": "dark", "statusLine": ours}, ("bad", None),
             "cannot parse"),
        ]
        for label, first, second, expect in rows:
            with self.subTest(case=label):
                first_state, first_data = first if isinstance(first, tuple) else ("json", first)
                second_state, second_data = (second if isinstance(second, tuple)
                                             else ("json", second))
                with open(config, "w", encoding="utf-8") as handle:
                    json.dump(first_data, handle)
                with open(config, "rb") as handle:
                    before = handle.read()
                with mock.patch.object(
                        setup, "_cursor_config_read",
                        side_effect=[(first_state, first_data),
                                     (second_state, second_data)]) as reads, \
                        contextlib.redirect_stderr(io.StringIO()) as err:
                    ok = setup.wire_statusline_cursor(config, entry, None, False)
                self.assertFalse(ok, label)
                self.assertEqual(reads.call_count, 2, label)
                self.assertIn(expect, err.getvalue(), label)
                with open(config, "rb") as handle:
                    self.assertEqual(handle.read(), before, label)

    def test_unparseable_host_file_is_never_rewritten_by_wire(self):
        # T-23-48: a file neither host can parse stays byte-identical on both
        # hosts, headless and interactive-yes alike (a human 'y' approves
        # replacing a foreign statusLine, not inventing a config from garbage).
        for host in self.HOSTS:
            self._seed(host, "unset")
            path = self._file(host)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{ this is not json KEEP-ME\n")
            with open(path, "rb") as handle:
                before = handle.read()
            for mode in self.MODES:
                with self.subTest(host=host, mode=mode):
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), \
                            contextlib.redirect_stderr(err):
                        ok = self._wire(host, mode)
                    self.assertFalse(ok)
                    self.assertIn("parse", err.getvalue())
                    with open(path, "rb") as handle:
                        self.assertEqual(handle.read(), before)

    def test_dry_run_writes_nothing_on_both_hosts(self):
        for host in self.HOSTS:
            with self.subTest(host=host):
                self._seed(host, "unset")
                before = self._raw(host)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    if host == "claude":
                        self.assertTrue(setup.wire_statusline(
                            self._file(host), self._entry(host), None, True))
                    else:
                        self.assertTrue(setup.wire_statusline_cursor(
                            self._file(host), self._entry(host), None, True))
                self.assertIn("would set", out.getvalue())
                with open(self._file(host), "rb") as handle:
                    self.assertEqual(handle.read(), before)


class TestStatuslineUninstallPerHost(unittest.TestCase):
    """SPEC R11/D-23: `uninstall` unwires each host's statusLine independently."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "install")
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": os.path.join(self.tmp, ".claude"),
                    "CURSOR_CONFIG_DIR": os.path.join(self.tmp, ".cursor"),
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}
        self.paths = setup.resolve_paths(self.env)
        for directory in (self.paths.claude_dir, self.paths.cursor_config_dir,
                          self.paths.config_dir):
            os.makedirs(directory, exist_ok=True)
        for toml in (self.paths.config_toml, self.paths.cursor_config_toml):
            with open(toml, "w", encoding="utf-8") as handle:
                handle.write("# user edited recipe\n")

    def _write(self, host, payload):
        path = self.paths.settings if host == "claude" else self.paths.cursor_cli_config
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        return path

    def _ours(self, host):
        entry = (self.paths.status_line if host == "claude"
                 else self.paths.cursor_status_line)
        return {"theme": "dark",
                "statusLine": {"type": "command", "command": f"python3 -S {shlex.quote(entry)}"}}

    def _foreign(self, host):
        return {"theme": "dark", "statusLine": {"type": "command", "command": "/usr/bin/mybar"}}

    def _uninstall(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = setup.cmd_uninstall(self.env, dry=False)
        return rc, err.getvalue()

    def test_removes_ai_kit_entry_on_both_hosts_and_keeps_tomls(self):
        self._write("claude", self._ours("claude"))
        self._write("cursor", self._ours("cursor"))
        rc, _ = self._uninstall()
        self.assertEqual(rc, 0)
        for host in ("claude", "cursor"):
            path = self.paths.settings if host == "claude" else self.paths.cursor_cli_config
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
            self.assertNotIn("statusLine", data)
            self.assertEqual(data["theme"], "dark")
        for toml in (self.paths.config_toml, self.paths.cursor_config_toml):
            with open(toml, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "# user edited recipe\n")

    def test_each_host_is_independent(self):
        # A foreign (or unreadable) entry on one host never stops the other host
        # from being unwired, and unwiring one never touches the other's bytes.
        for ours_host, other_host in (("claude", "cursor"), ("cursor", "claude")):
            with self.subTest(ours=ours_host):
                self._write(ours_host, self._ours(ours_host))
                self._write(other_host, self._foreign(other_host))
                other_path = (self.paths.settings if other_host == "claude"
                              else self.paths.cursor_cli_config)
                with open(other_path, "rb") as handle:
                    other_before = handle.read()
                rc, _ = self._uninstall()
                self.assertEqual(rc, 0)
                with open(other_path, "rb") as handle:
                    self.assertEqual(handle.read(), other_before)
                ours_path = (self.paths.settings if ours_host == "claude"
                             else self.paths.cursor_cli_config)
                with open(ours_path, encoding="utf-8") as handle:
                    self.assertNotIn("statusLine", json.load(handle))

    def test_unparseable_host_file_is_skipped_with_a_warning_and_exit_one(self):
        self._write("claude", self._ours("claude"))
        cursor = self._write("cursor", {})
        with open(cursor, "w", encoding="utf-8") as handle:
            handle.write("{ not json KEEP-ME\n")
        with open(cursor, "rb") as handle:
            before = handle.read()
        rc, err = self._uninstall()
        self.assertEqual(rc, 1)
        self.assertIn("statusLine left as is", err)
        with open(cursor, "rb") as handle:
            self.assertEqual(handle.read(), before)
        with open(self.paths.settings, encoding="utf-8") as handle:
            self.assertNotIn("statusLine", json.load(handle))

    def test_missing_host_file_is_skipped_and_never_materialized(self):
        self._write("claude", self._ours("claude"))
        self.assertFalse(os.path.exists(self.paths.cursor_cli_config))
        rc, err = self._uninstall()
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.paths.cursor_cli_config))
        self.assertEqual(err, "")

    def test_wired_cursor_entry_survives_a_dry_run(self):
        self._write("cursor", self._ours("cursor"))
        with open(self.paths.cursor_cli_config, "rb") as handle:
            before = handle.read()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(setup.cmd_uninstall(self.env, dry=True), 0)
        self.assertIn("would clear ai-kit Cursor statusLine", out.getvalue())
        with open(self.paths.cursor_cli_config, "rb") as handle:
            self.assertEqual(handle.read(), before)


def _tree_snapshot(root):
    """Every path under `root` with its content: bytes for a file, target for a
    symlink, a marker for a directory. Used to prove a run wrote NOTHING at all
    (a settings.json diff alone would miss a new link or an added directory).
    Paths are relative to `root`, so the snapshot never holds a machine path."""
    tree = {}
    for current, dirs, files in os.walk(root):
        for name in dirs:
            path = os.path.join(current, name)
            key = os.path.relpath(path, root)
            tree[key] = "link:" + os.readlink(path) if os.path.islink(path) else "dir"
        for name in files:
            path = os.path.join(current, name)
            key = os.path.relpath(path, root)
            if os.path.islink(path):
                tree[key] = "link:" + os.readlink(path)
            else:
                with open(path, "rb") as handle:
                    tree[key] = "file:" + handle.read().hex()
    return tree


class TestStatuslineHostSelection(unittest.TestCase):
    """SPEC R11/D-23: the bare form wires every detected host (Claude first),
    `=<hosts>` selects, and a second run changes no byte."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "install")
        self.claude_dir = os.path.join(self.tmp, ".claude")
        self.cursor_dir = os.path.join(self.tmp, ".cursor")
        skill = os.path.join(self.install, "skills", "alpha")
        os.makedirs(skill)
        open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8").close()
        os.makedirs(os.path.join(self.install, "tools"))
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": self.claude_dir,
                    "CURSOR_CONFIG_DIR": self.cursor_dir,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config")}
        self.paths = setup.resolve_paths(self.env)

    def _run(self, with_statusline):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = setup.cmd_install_headless(self.env, False, None, with_statusline, False)
        return rc, out.getvalue(), err.getvalue()

    def test_parse_statusline_hosts_selection_table(self):
        cases = [
            ("claude", ["claude"], ["claude"]),
            ("cursor", ["claude", "cursor"], ["cursor"]),
            # detection order wins over the typed order: Claude stays first
            ("cursor,claude", ["claude", "cursor"], ["claude", "cursor"]),
            ("  Cursor , CLAUDE ", ["claude", "cursor"], ["claude", "cursor"]),
            ("claude,claude", ["claude", "cursor"], ["claude"]),
            ("claude cursor", ["claude", "cursor"], ["claude", "cursor"]),
        ]
        for value, detected, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(setup.parse_statusline_hosts(value, detected), expected)

    def test_parse_names_unknown_and_undetected_hosts(self):
        with self.assertRaises(ValueError) as ctx:
            setup.parse_statusline_hosts("bogus", ["claude"])
        self.assertIn("bogus", str(ctx.exception))
        self.assertNotIsInstance(ctx.exception, setup.UndetectedStatuslineHost)
        with self.assertRaises(setup.UndetectedStatuslineHost) as ctx:
            setup.parse_statusline_hosts("cursor", ["claude"])
        self.assertIn("cursor", str(ctx.exception))
        # an unknown name is the usage error even when a valid name is missing too
        with self.assertRaises(ValueError) as ctx:
            setup.parse_statusline_hosts("cursor,bogus", [])
        self.assertNotIsInstance(ctx.exception, setup.UndetectedStatuslineHost)

    def test_detection_is_claude_first_and_dir_only(self):
        self.assertEqual(setup.statusline_hosts_detected(self.paths), [])
        os.makedirs(self.cursor_dir)
        self.assertEqual(setup.statusline_hosts_detected(self.paths), ["cursor"])
        os.makedirs(self.claude_dir)
        self.assertEqual(setup.statusline_hosts_detected(self.paths), ["claude", "cursor"])
        # the Cursor dir was detected with NO cli-config.json in it (adjacency edge)
        self.assertFalse(os.path.exists(self.paths.cursor_cli_config))

    def test_bare_form_wires_claude_before_cursor(self):
        order = []

        def _record(name):
            def _fake(*_args, **_kwargs):
                order.append(name)
                return True
            return _fake

        os.makedirs(self.claude_dir)
        os.makedirs(self.cursor_dir)
        with mock.patch.object(setup, "wire_statusline", side_effect=_record("claude")), \
             mock.patch.object(setup, "wire_statusline_cursor", side_effect=_record("cursor")), \
             contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            rc = setup.cmd_install_headless(self.env, False, None, True, False)
        self.assertEqual(rc, 0)
        self.assertEqual(order, ["claude", "cursor"])

    def test_second_headless_run_changes_no_byte(self):
        # SPEC R11 idempotency edge, over the WHOLE scratch tree.
        os.makedirs(self.claude_dir)
        os.makedirs(self.cursor_dir)
        first, _, _ = self._run(True)
        after_first = _tree_snapshot(self.tmp)
        second, _, _ = self._run(True)
        self.assertEqual((first, second), (0, 0))
        self.assertEqual(after_first, _tree_snapshot(self.tmp))
        entry = self.paths.cursor_status_line
        expected = f"python3 -S {shlex.quote(entry)}"
        with open(self.paths.cursor_cli_config, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["statusLine"]["command"], expected)

    def test_explicit_selection_wires_only_that_host(self):
        os.makedirs(self.claude_dir)
        os.makedirs(self.cursor_dir)
        rc, _, _ = self._run(["cursor"])
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.paths.settings))
        self.assertTrue(os.path.isfile(self.paths.cursor_cli_config))


class TestStatuslineSelectionBeforeAnyWrite(unittest.TestCase):
    """SPEC R11/D-23: host selection is validated at COMMAND ENTRY.

    Each row combines an invalid or undetected selection with everything else the
    same run would have done — a legacy owned command plus a legacy TOML that
    `migrate_statusline` rewrites, a requested skill, requested hooks and a
    requested example segment — and compares a full scratch-tree snapshot. Not a
    byte of it may move: `--with-statusline=bogus` exits 2 (argparse usage) and an
    undetected name exits 1, both before migration, replacement, linking, hooks,
    examples or any config write.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.install = os.path.join(self.tmp, "install")
        self.claude_dir = os.path.join(self.tmp, ".claude")
        self.cursor_dir = os.path.join(self.tmp, ".cursor")  # deliberately not created
        skill = os.path.join(self.install, "skills", "alpha")
        os.makedirs(skill)
        with open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8") as handle:
            handle.write("---\nname: alpha\n---\n")
        tools = os.path.join(self.install, "tools")
        os.makedirs(tools)
        os.makedirs(os.path.join(self.install, "examples", "segments"))
        with open(os.path.join(self.install, "examples", "segments", "demo"),
                  "w", encoding="utf-8") as handle:
            handle.write('# ai-kit-segment: id=demo_seg name="Demo"\nprint("x")\n')
        os.makedirs(self.claude_dir)
        self.env = {"HOME": self.tmp, "AI_KIT_DIR": self.install,
                    "CLAUDE_CONFIG_DIR": self.claude_dir,
                    "CURSOR_CONFIG_DIR": self.cursor_dir,
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, ".config"),
                    "XDG_STATE_HOME": os.path.join(self.tmp, ".state"),
                    "XDG_CACHE_HOME": os.path.join(self.tmp, ".cache")}
        self.paths = setup.resolve_paths(self.env)
        os.makedirs(self.paths.config_dir, exist_ok=True)
        legacy = os.path.join(tools, setup._LEGACY_ENTRY)
        command = f"python3 -S {shlex.quote(legacy)}"
        with open(self.paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"theme": "dark",
                       "statusLine": {"type": "command", "command": command}},
                      handle)
        with open(os.path.join(self.paths.config_dir, setup._LEGACY_TOML), "w",
                  encoding="utf-8") as handle:
            handle.write("# legacy recipe\n")

    def _main(self, selection):
        argv = ["install", "--headless", "--skills", "alpha", "--with-hooks",
                "--examples", "all", f"--with-statusline={selection}"]
        with mock.patch.dict(os.environ, self.env, clear=True), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            try:
                return setup.main(argv)
            except SystemExit as exc:
                return exc.code

    def test_invalid_or_undetected_host_snapshot_is_unchanged(self):
        cases = [("bogus", 2), ("claude,bogus", 2), ("cursor", 1), ("cursor,claude", 1)]
        for selection, expected in cases:
            with self.subTest(selection=selection):
                before = _tree_snapshot(self.tmp)
                self.assertEqual(self._main(selection), expected)
                self.assertEqual(_tree_snapshot(self.tmp), before,
                                 f"--with-statusline={selection} wrote to the scratch tree")

    def test_a_valid_selection_does_change_the_tree(self):
        # Non-vacuity for the snapshot above: the same argv with a detected host
        # must move it, or that equality check would prove nothing.
        before = _tree_snapshot(self.tmp)
        self.assertEqual(self._main("claude"), 0)
        self.assertNotEqual(_tree_snapshot(self.tmp), before)


class TestWizardCommitPerHost(unittest.TestCase):
    """23-16 Task 3: the wizard's per-host COMMIT. Cursor gets its OWN TOML and its
    OWN cli-config.json wiring, each candidate validated OFFLINE before publication
    (the host's structural doctor check plus an offline dry render against a
    synthetic quota cache), one independent outcome per host so a rejected Cursor
    write never blocks Claude (T-23-53), a declined host left byte-identical, and a
    failed publish leaving no partial file (D-19/D-22/D-24).

    The real primitives run on purpose — the doctor and both entries as children
    against a scratch HOME — so what is verified is the actual save path, not a
    mock of it. Nothing here reads or writes a real user config directory."""

    _REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self._children = []
        self.addCleanup(self._reap_children)
        self.env = {
            "HOME": self.tmp,
            "AI_KIT_DIR": self._REPO,
            "CLAUDE_CONFIG_DIR": os.path.join(self.tmp, ".claude"),
            "CURSOR_CONFIG_DIR": os.path.join(self.tmp, ".cursor"),
            "XDG_CONFIG_HOME": os.path.join(self.tmp, "config"),
            "XDG_CACHE_HOME": os.path.join(self.tmp, "cache"),
            "XDG_STATE_HOME": os.path.join(self.tmp, "state"),
        }
        # Both host dirs exist: each writer refuses to materialize an absent one,
        # so a missing dir would turn a real write into a silent skip.
        for key in ("CLAUDE_CONFIG_DIR", "CURSOR_CONFIG_DIR"):
            os.makedirs(self.env[key], exist_ok=True)
        self.paths = setup.resolve_paths(self.env)
        # Children inherit the PROCESS env: pin it to the scratch tree so no
        # doctor or render pass can resolve a real HOME, cache or auth path.
        patcher = mock.patch.dict(os.environ, self.env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _cfg(self, host):
        return setup._statusline_paths(self.paths, host)[0]

    def _state(self, host, adopt=True, **over):
        """What one HostPane serializes: that host's live segments with `over`
        applied, its live layout, and its own adopt decision."""
        segments = setup.current_segments(self._cfg(host), host)
        segments.update(over)
        return {"segments": segments,
                "layout": setup.current_layout(self._cfg(host), host),
                "dirty": True, "adopt": adopt}

    def _commit(self, states):
        commit = setup._make_wizard_commit(self.paths,
                                           {cat: [] for cat in setup.CATEGORIES},
                                           dry=False, counts=setup.new_counts())
        buf = io.StringIO()
        with contextlib.chdir(self.tmp), contextlib.redirect_stdout(buf), \
                contextlib.redirect_stderr(buf):
            return commit(setup.Selection([]), states)

    @staticmethod
    def _text(path):
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def _json(self, path):
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)

    def _watch_children(self):
        """Watch every process the save/preview paths spawn: record (argv, child
        env) plus the file list of each Cursor render child's private cache dir,
        and flag any detached spawn (start_new_session, the shape
        `probe_spawn_detached` uses). Callers own the returned patchers."""
        calls, detached, child_caches = [], [], []
        real_run, real_popen = subprocess.run, subprocess.Popen

        def _run(argv, *args, **kwargs):
            argv_s = [str(a) for a in argv]
            child_env = dict(kwargs.get("env") or {})
            result = real_run(argv, *args, **kwargs)
            calls.append((argv_s, child_env))
            if any(a.endswith("cursor-status-line.py") for a in argv_s):
                seed = child_env.get("XDG_CACHE_HOME", "")
                # Read while the render child's private cache dir still exists
                # (its caller removes it the moment this call returns).
                child_caches.append((argv_s, [
                    name for _c, _d, files in os.walk(seed) for name in files]))
            return result

        def _popen(args, *rest, **kwargs):
            if kwargs.get("start_new_session"):
                detached.append([str(a) for a in (args or [])])
            proc = real_popen(args, *rest, **kwargs)
            self._children.append(proc)
            return proc

        patchers = [mock.patch.object(subprocess, "run", side_effect=_run),
                    mock.patch.object(subprocess, "Popen", side_effect=_popen)]
        return calls, detached, child_caches, patchers

    def _scratch_procs(self):
        """Every live process whose environment names this test's scratch tree —
        i.e. a child this test spawned, detached or not. The leak check the plan
        asks for: a Cursor render child that ever decided to schedule its own
        refresher would outlive the commit and show up here. /proc is Linux-only;
        returns [] where it is absent."""
        out = []
        if not os.path.isdir("/proc"):
            return out
        marker = self.tmp.encode()
        for pid in [p for p in os.listdir("/proc") if p.isdigit()]:
            try:
                with open(f"/proc/{pid}/environ", "rb") as handle:
                    blob = handle.read()
            except OSError:
                continue
            if marker not in blob:
                continue
            with contextlib.suppress(OSError):
                with open(f"/proc/{pid}/cmdline", "rb") as handle:
                    cmdline = handle.read().replace(b"\0", b" ").decode("utf-8", "replace")
                out.append((pid, " ".join(cmdline.split())))
        return out

    def _reap_children(self):
        """Kill + reap anything this test left running, so a failed assertion can
        never orphan a child onto the machine."""
        for proc in self._children:
            if proc.poll() is None:
                proc.kill()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    proc.wait(timeout=5)

    def test_adopting_cursor_writes_its_own_toml_and_wires_cli_config(self):
        result = self._commit({"cursor": self._state("cursor", cursor_api=True)})
        self.assertTrue(result["hosts"]["cursor"]["ok"])
        self.assertIn("cursor_api = true", self._text(self.paths.cursor_config_toml))
        wired = self._json(self.paths.cursor_cli_config)["statusLine"]["command"]
        self.assertEqual(wired, f"python3 -S {shlex.quote(self.paths.cursor_status_line)}")
        # Claude was not part of this commit, so Claude saw nothing at all: no
        # Claude TOML, no settings.json, and no Claude-only host outcome invented.
        self.assertNotIn("claude", result["hosts"])
        self.assertFalse(os.path.exists(self.paths.config_toml))
        self.assertFalse(os.path.exists(self.paths.settings))
        self.assertNotIn(self.paths.status_line, wired)

    def test_save_and_preview_never_fetch_or_spawn_detached(self):
        calls, detached, child_caches, patchers = self._watch_children()
        with contextlib.ExitStack() as stack:
            for patcher in patchers:
                stack.enter_context(patcher)
            self._commit({"cursor": self._state("cursor", cursor_api=True)})
            setup.render_preview(self.paths.cursor_status_line,
                                 setup.current_segments(self._cfg("cursor"), "cursor"),
                                 setup._read_sample_json("cursor"), {}, host="cursor")
        doctor = [(argv, env) for argv, env in calls
                  if any("statusline-doctor.py" in a for a in argv)]
        renders = [(argv, env) for argv, env in calls
                   if any(a.endswith("cursor-status-line.py") for a in argv)]
        self.assertTrue(doctor and renders,
                        f"the save path ran no offline check/render: {calls}")
        for argv, _env in doctor + renders:
            self.assertNotIn("--doctor", argv, f"a fetch-capable run: {argv}")
            self.assertNotIn("--refresh", argv, f"a fetch request: {argv}")
        self.assertIn("--check", doctor[0][0], "the structural step ran no --check")
        self.assertEqual(detached, [], "a save/preview path spawned something detached")
        # Every Cursor render child was inspected while its private cache dir was
        # still on disk: usage.json proves the synthetic seed was really there (so
        # the lock check is not an empty-directory pass) and usage.lock proves no
        # detached refresher was ever scheduled.
        self.assertTrue(child_caches,
                        "no Cursor render child was inspected for a refresher lock")
        seen = [name for _argv, listing in child_caches for name in listing]
        self.assertIn("usage.json", seen)
        self.assertNotIn("usage.lock", seen)
        for _argv, env in renders:
            # D-24: the child never saw this tree's (or a real) config/cache — an
            # auth path cannot resolve inside the private seed dir.
            for var in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME"):
                self.assertTrue(env.get(var, "").startswith(tempfile.gettempdir()),
                                f"{var} was not redirected: {env.get(var)}")

    def _assert_rejection_isolated(self, target, label, side_effect):
        """One host's OFFLINE rejection must not touch the other host: Cursor stays
        at its untouched recipe copy while Claude's own write still lands."""
        with mock.patch.object(setup, target, side_effect=side_effect):
            result = self._commit({"claude": self._state("claude", alt_cost=True),
                                   "cursor": self._state("cursor", cursor_api=True)})
        self.assertTrue(result["hosts"]["claude"]["ok"], f"{label}: Claude was blocked")
        self.assertFalse(result["hosts"]["cursor"]["ok"], label)
        self.assertFalse(result["ok"], label)
        self.assertIn(label, result["hosts"]["cursor"]["log"],
                      f"{label}: the reason never reached the log")
        # Unpublished: still byte-equal to the recipe, and the wiring was never
        # attempted — a rejected candidate never reaches Cursor's cli-config.json.
        self.assertEqual(self._text(self.paths.cursor_config_toml),
                         self._text(self.paths.cursor_sample))
        self.assertFalse(os.path.exists(self.paths.cursor_cli_config))
        # Non-vacuity: the same commit wrote Claude's OWN two files.
        self.assertIn("alt_cost = true", self._text(self.paths.config_toml))
        self.assertIn(self.paths.status_line,
                      self._json(self.paths.settings)["statusLine"]["command"])

    def test_offline_dry_render_rejection_leaves_cursor_unpublished(self):
        def refuse(*args):
            return args[-1] != "cursor"

        self._assert_rejection_isolated("_offline_dry_render",
                                        "dry render rejected", refuse)

    def test_offline_structural_rejection_leaves_cursor_unpublished(self):
        def refuse(*args):
            host = args[-1]
            return (True, "") if host != "cursor" else (
                False, "unknown segment key: cursor_api")

        self._assert_rejection_isolated("_doctor_structural_ok",
                                        "doctor rejected", refuse)

    def test_declining_a_host_leaves_its_files_byte_identical(self):
        os.makedirs(self.paths.config_dir, exist_ok=True)
        for path, text in ((self.paths.cursor_config_toml, "[segments]\ncursor_api = true\n"),
                           (self.paths.config_toml, "[segments]\ncost = true\n")):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        for path in (self.paths.cursor_cli_config, self.paths.settings):
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"statusLine": {"type": "command", "command": "echo mine"}},
                          handle)
        before = _tree_snapshot(self.tmp)
        result = self._commit({"claude": self._state("claude", alt_cost=True),
                               "cursor": self._state("cursor", adopt=False)})
        self.assertTrue(result["hosts"]["cursor"]["ok"], "a decline is not a failure")
        self.assertFalse(result["hosts"]["cursor"]["adopt"])
        self.assertTrue(result["hosts"]["claude"]["ok"])
        after = _tree_snapshot(self.tmp)
        for key in (os.path.relpath(self.paths.cursor_config_toml, self.tmp),
                    os.path.relpath(self.paths.cursor_cli_config, self.tmp)):
            self.assertEqual(before[key], after[key],
                             f"a declined Cursor path changed: {key}")
        # Not even Cursor's provider dir is materialized for a declined host.
        self.assertFalse(os.path.exists(
            os.path.join(self.paths.config_dir, "segments-cursor")))
        self.assertIn("alt_cost = true", self._text(self.paths.config_toml))
        self.assertIn(self.paths.status_line,
                      self._json(self.paths.settings)["statusLine"]["command"])

    def test_declining_claude_leaves_its_files_byte_identical(self):
        # The mirror case: Cursor adopts, Claude declines.
        os.makedirs(self.paths.config_dir, exist_ok=True)
        with open(self.paths.config_toml, "w", encoding="utf-8") as handle:
            handle.write("[segments]\ncost = true\n")
        with open(self.paths.settings, "w", encoding="utf-8") as handle:
            json.dump({"statusLine": {"type": "command", "command": "echo mine"}}, handle)
        before = _tree_snapshot(self.tmp)
        result = self._commit({"claude": self._state("claude", adopt=False),
                               "cursor": self._state("cursor", cursor_api=True)})
        self.assertTrue(result["hosts"]["cursor"]["ok"])
        self.assertIn("cursor_api = true", self._text(self.paths.cursor_config_toml))
        after = _tree_snapshot(self.tmp)
        for key in (os.path.relpath(self.paths.config_toml, self.tmp),
                    os.path.relpath(self.paths.settings, self.tmp)):
            self.assertEqual(before[key], after[key],
                             f"a declined Claude path changed: {key}")

    def test_publish_failure_leaves_no_partial_cursor_file(self):
        os.makedirs(self.paths.config_dir, exist_ok=True)
        real_replace = os.replace

        def refuse(src, dst):
            if str(src).endswith(".candidate"):
                raise OSError("injected: publish failed")
            return real_replace(src, dst)

        with mock.patch.object(setup.os, "replace", side_effect=refuse):
            result = self._commit({"cursor": self._state("cursor", cursor_api=True)})
        self.assertFalse(result["hosts"]["cursor"]["ok"])
        self.assertTrue(result["hosts"]["cursor"]["adopt"], "the host really was adopted")
        self.assertIn("could not publish", result["hosts"]["cursor"]["log"])
        self.assertIn("injected: publish failed", result["hosts"]["cursor"]["log"])
        # The live file is the untouched recipe copy — never half a candidate —
        # and the candidate temp is cleaned up instead of left beside it.
        self.assertEqual(self._text(self.paths.cursor_config_toml),
                         self._text(self.paths.cursor_sample))
        self.assertEqual([name for name in os.listdir(self.paths.config_dir)
                          if name.endswith(".candidate") or name.startswith(".ai-kit-")],
                         [])
        self.assertFalse(os.path.exists(self.paths.cursor_cli_config))

    def test_no_child_of_the_save_path_outlives_it(self):
        """The leak check: every process the Cursor save/preview path spawns is a
        synchronous, already-reaped one — none detached, none still alive."""
        _calls, detached, _caches, patchers = self._watch_children()
        with contextlib.ExitStack() as stack:
            for patcher in patchers:
                stack.enter_context(patcher)
            self._commit({"cursor": self._state("cursor", cursor_api=True)})
            setup.render_preview(self.paths.cursor_status_line,
                                 setup.current_segments(self._cfg("cursor"), "cursor"),
                                 setup._read_sample_json("cursor"), {}, host="cursor")
        survivors = self._scratch_procs()
        self.assertEqual(detached, [])
        self.assertEqual(survivors, [], f"orphans outlived the save path: {survivors}")
        self.assertEqual([p for p in self._children if p.poll() is None], [],
                         "a spawned child was never reaped")

    def test_survivor_scan_and_detached_watch_are_not_vacuous(self):
        """Non-vacuity for both halves of the check above: a real detached child
        carrying this scratch env must be seen by the scan and by the watcher, and
        the reap must actually clear it."""
        _calls, detached, _caches, patchers = self._watch_children()
        with contextlib.ExitStack() as stack:
            for patcher in patchers:
                stack.enter_context(patcher)
            proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                                    start_new_session=True, env=dict(os.environ))
            deadline = time.time() + 5
            seen = []
            while time.time() < deadline and not seen:
                seen = [pid for pid, _cmd in self._scratch_procs() if pid == str(proc.pid)]
        argv = [sys.executable, "-c", "import time; time.sleep(30)"]
        self.assertEqual(seen, [str(proc.pid)], "the survivor scan saw nothing")
        self.assertEqual(detached, [argv],
                         "the detached watch never flagged a start_new_session spawn")
        proc.kill()
        proc.wait(timeout=5)
        self.assertEqual([pid for pid, _c in self._scratch_procs()
                          if pid == str(proc.pid)], [], "the reap left the child alive")

    def test_write_toml_preserving_validates_for_the_named_host(self):
        os.makedirs(self.paths.config_dir, exist_ok=True)
        claude_only = "[segments]\nalt_cost = true\n"    # a key only Claude owns
        calls, _detached, _caches, patchers = self._watch_children()
        err = io.StringIO()
        with contextlib.ExitStack() as stack, contextlib.redirect_stderr(err):
            for patcher in patchers:
                stack.enter_context(patcher)
            rejected = setup.write_toml_preserving(
                self.paths.cursor_config_toml, claude_only,
                (self.paths.statusline_doctor, self.paths.cursor_status_line),
                host="cursor")
            accepted = setup.write_toml_preserving(
                self.paths.config_toml, claude_only,
                (self.paths.statusline_doctor, self.paths.status_line), host="claude")
        self.assertFalse(rejected, "the Cursor check accepted a Claude-only segment key")
        self.assertTrue(accepted)
        self.assertFalse(os.path.exists(self.paths.cursor_config_toml))
        self.assertIn("alt_cost = true", self._text(self.paths.config_toml))
        self.assertIn("alt_cost", err.getvalue(), "the rejection reason was swallowed")
        prefixes = {key for _argv, env in calls for key in env
                    if key.endswith("CONFIG_FILE")}
        self.assertEqual(prefixes, {"AI_KIT_CURSOR_CONFIG_FILE", "CC_AI_KIT_CONFIG_FILE"},
                         "a host's validation ran without its own config-file variable")

    def test_incompatible_config_recovery_is_host_threaded(self):
        os.makedirs(self.paths.config_dir, exist_ok=True)
        stale = "[segments]\ncost = true\n"          # Claude keys in Cursor's file
        with open(self.paths.cursor_config_toml, "w", encoding="utf-8") as handle:
            handle.write(stale)
        result = self._commit({"cursor": self._state("cursor", cursor_api=True)})
        self.assertTrue(result["hosts"]["cursor"]["ok"])
        self.assertIn("cursor status-line config was incompatible",
                      result["hosts"]["cursor"]["log"])
        self.assertEqual(self._text(self.paths.cursor_config_toml + ".bak"), stale)
        # Regenerated from THIS host's recipe, then patched with this host's edit:
        # the Claude-only key is gone and Cursor's own change is in.
        published = self._text(self.paths.cursor_config_toml)
        self.assertIn("cursor_api = true", published)
        self.assertNotIn("cost = true", published)


# patch_host_keys is generic over bool and number scalars; `budget_usd` is a synthetic number key.
_KEYS_ON = {"extra_alert": True, "budget_usd": 5.0}


class TestPatchHostKeys(unittest.TestCase):
    """D-03 / D-12: the [cursor] keys are patched surgically, every other byte kept."""

    def test_missing_table_is_appended_once_and_stable(self):
        text = "[segments]\nalt_cost = true\n"
        out = setup.patch_host_keys(text, "cursor", _KEYS_ON)
        self.assertEqual(out, text + "\n[cursor]\nextra_alert = true\nbudget_usd = 5.00\n")
        self.assertEqual(setup.patch_host_keys(out, "cursor", _KEYS_ON), out)

    def test_live_table_rewrites_key_lines_in_place(self):
        text = ("[cursor]\n# keep me\nextra_alert = false  # note\n"
                "# budget_usd = 0.0\nother = 1\n")
        out = setup.patch_host_keys(text, "cursor", {"extra_alert": True, "budget_usd": 5.5})
        self.assertEqual(out, "[cursor]\n# keep me\nextra_alert = true  # note\n"
                              "budget_usd = 5.50\nother = 1\n")

    def test_commented_header_and_sample_keys_are_uncommented_in_place(self):
        text = "# [cursor]\n# extra_alert = true\n# budget_usd = 20.0\n\n[segments]\n"
        out = setup.patch_host_keys(text, "cursor", {"extra_alert": False, "budget_usd": 5.5})
        self.assertEqual(out, "[cursor]\nextra_alert = false\nbudget_usd = 5.50\n\n"
                              "[segments]\n")

    def test_a_live_header_wins_over_an_earlier_commented_one(self):
        # The shipped sample ends with a commented `# [cursor]` block (review WR-01).
        text = "# [cursor]\n# extra_alert = true\n\n[cursor]\nextra_alert = true\n"
        out = setup.patch_host_keys(text, "cursor", {"extra_alert": False})
        self.assertEqual(out, "# [cursor]\n# extra_alert = true\n\n[cursor]\nextra_alert = false\n")
        import tomllib  # pylint: disable=import-outside-toplevel
        self.assertEqual(tomllib.loads(out)["cursor"], {"extra_alert": False})

    def test_none_comments_out_a_live_line_and_never_appends(self):
        text = "[cursor]\nextra_alert = true\nbudget_usd = 5.00\n"
        out = setup.patch_host_keys(text, "cursor", {"extra_alert": True, "budget_usd": None})
        self.assertEqual(out, "[cursor]\nextra_alert = true\n# budget_usd = 5.00\n")
        absent = "[cursor]\nextra_alert = true\n"
        self.assertEqual(
            setup.patch_host_keys(absent, "cursor", {"extra_alert": True, "budget_usd": None}),
            absent)

    def test_equal_values_return_the_input_unchanged(self):
        text = "[cursor]\nextra_alert = false\nbudget_usd = 5.50\n"
        self.assertEqual(
            setup.patch_host_keys(text, "cursor", {"extra_alert": False, "budget_usd": 5.5}),
            text)


class TestDropHostKeys(unittest.TestCase):
    """A retired host key's live and commented lines go from its own table only."""

    def test_live_and_commented_lines_under_live_or_commented_headers(self):
        keys = frozenset({"extra_alert_usd"})
        for head in ("[cursor]", "# [cursor]"):
            with self.subTest(head=head):
                text = (f"{head}\nextra_alert = true\n  extra_alert_usd = 5  # cap\n"
                        "# extra_alert_usd = 20.0\n[segments]\nextra_alert_usd = 1\n")
                self.assertEqual(setup.drop_host_keys(text, "cursor", keys),
                                 f"{head}\nextra_alert = true\n[segments]\nextra_alert_usd = 1\n")

    def test_nothing_to_drop_returns_the_input(self):
        text = "[cursor]\nextra_alert = true\n## extra_alert_usd was removed\n"
        self.assertEqual(setup.drop_host_keys(text, "cursor", {"extra_alert_usd"}), text)


class TestCurrentHostKeys(unittest.TestCase):

    def test_defaults_missing_file_claude_invalid_values_and_a_stored_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cursor-statusline.toml")
            defaults = {"cursor": {"extra_alert": True}}
            self.assertEqual(setup.current_host_keys(path, "cursor"), defaults)
            self.assertEqual(setup.current_host_keys(path, "claude"), {})
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('[cursor]\nextra_alert = "yes"\nextra_alert_usd = 7\n')
            self.assertEqual(setup.current_host_keys(path, "cursor"), defaults)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('[cursor]\nextra_alert = false\nextra_alert_usd = 7\n')
            self.assertEqual(setup.current_host_keys(path, "cursor"),
                             {"cursor": {"extra_alert": False}})


class TestCursorLimitText(unittest.TestCase):
    """D-12: the limit is read from ai-kit's own Cursor cache only, nothing created."""

    NOW = 1_700_000_000.0

    def _env(self, tmp):
        return {"XDG_CACHE_HOME": tmp, "HOME": tmp}

    def _write_cache(self, tmp, cache):
        cq = setup._sibling("cursor_quota")
        path = cq.probe_cache_paths(common_config.cfg_cache_base(self._env(tmp)))[0]
        cq.probe_write_cache(path, cache)

    def test_fixed_limit_names_source_and_age(self):
        cq = setup._sibling("cursor_quota")
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(subprocess, "Popen") as popen:
            self._write_cache(tmp, cq.core_synthetic_cache(self.NOW - 120))
            text = setup.cursor_limit_text(self._env(tmp), self.NOW)
            popen.assert_not_called()
        # fmt_ago already ends in "ago" ("2m 0s ago"), so nothing is appended after it.
        self.assertEqual(text, "Cursor spend limit: $20.00 (from Cursor, read 2m 0s ago; "
                               "inferred ≈)")

    def test_unlimited_and_disabled_texts(self):
        cq = setup._sibling("cursor_quota")
        for kind, expected in (
            ("unlimited", "Cursor spend limit: none (unlimited on Cursor; no alert)"),
            ("disabled", "Cursor spend limit: none (extra spend is off on Cursor)"),
        ):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                cache = cq.core_synthetic_cache(self.NOW)
                cache["data"]["od_kind"] = kind
                self._write_cache(tmp, cache)
                self.assertEqual(setup.cursor_limit_text(self._env(tmp), self.NOW), expected)

    def test_no_cache_says_unknown_and_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = setup.cursor_limit_text(self._env(tmp), self.NOW)
            self.assertEqual(text, "Cursor spend limit: unknown (not read from Cursor yet; "
                                   "no ai-kit quota cache)")
            self.assertNotIn("override", text)
            self.assertFalse(os.path.isdir(os.path.join(tmp, "ai-kit", "cursor")))


class TestHostKeysPersist(unittest.TestCase):
    """The host keys ride the one atomic config write, and an unchanged save writes nothing."""

    def test_save_patches_host_keys_before_the_single_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cursor-statusline.toml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("# [cursor]\n# extra_alert = true\n")
            with mock.patch.object(setup, "write_toml_preserving", return_value=True) as write:
                setup.save_statusline_config(
                    path, {}, None, None, host="cursor",
                    host_keys={"cursor": {"extra_alert": False}})
            written_text = write.call_args.args[1]
            self.assertEqual(write.call_count, 1)
            self.assertEqual("[cursor]\nextra_alert = false\n", written_text)

    def test_the_next_write_drops_a_stored_override_and_keeps_every_other_byte(self):
        text = ("[segments]\nalt_cost = true  # mine\n\n[cursor]\n# my note\n"
                "extra_alert = true\nextra_alert_usd = 20  # my cap\n# extra_alert_usd = 5.0\n"
                "\n[palette]\nextra_alert_usd = 1\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cursor-statusline.toml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            with mock.patch.object(setup, "write_toml_preserving", return_value=True) as write:
                setup.save_statusline_config(path, {"alt_cost": False}, None, None, host="cursor")
        # Only the [cursor] table's override lines go; the same name elsewhere is not ours.
        self.assertEqual(write.call_args.args[1],
                         "[segments]\nalt_cost = false  # mine\n\n[cursor]\n# my note\n"
                         "extra_alert = true\n\n[palette]\nextra_alert_usd = 1\n")

    def test_claude_save_drops_nothing(self):
        text = "[cursor]\nextra_alert_usd = 20\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "claude-statusline.toml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            with mock.patch.object(setup, "write_toml_preserving", return_value=True) as write:
                setup.save_statusline_config(path, {}, None, None, host="claude")
        self.assertEqual(write.call_args.args[1], text)

    _REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _CURSOR_SAMPLE = os.path.join(_REPO, "tools", "cursor-statusline.toml.sample")

    def _cursor_seed(self, tmp):
        """A scratch Cursor config seeded from the shipped sample (synthetic, under tmp)."""
        cfg = os.path.join(tmp, "cursor-statusline.toml")
        with open(self._CURSOR_SAMPLE, encoding="utf-8") as handle:
            seed = handle.read()
        with open(cfg, "w", encoding="utf-8") as handle:
            handle.write(seed)
        return cfg

    def _cursor_paths(self, tmp):
        import types as _types  # pylint: disable=import-outside-toplevel
        return _types.SimpleNamespace(
            cursor_config_toml=os.path.join(tmp, "cursor-statusline.toml"),
            cursor_sample=self._CURSOR_SAMPLE,
            cursor_status_line=os.path.join(self._REPO, "tools", "cursor-status-line.py"),
            cursor_cli_config=os.path.join(tmp, "cli-config.json"),
            statusline_doctor=os.path.join(self._REPO, "tools", "statusline-doctor.py"),
            config_dir=tmp,
        )

    def test_torn_write_spy_sees_old_target_and_complete_candidate(self):
        """At the moment of os.replace the target still holds the old values and the
        candidate already holds the complete new ones (R12 concurrency backstop)."""
        import tomllib  # pylint: disable=import-outside-toplevel
        real_replace = os.replace
        seen = []

        def spy(src, dst):
            with open(dst, "rb") as handle:
                old = tomllib.load(handle)["cursor"]
            with open(src, "rb") as handle:
                new = tomllib.load(handle)["cursor"]
            seen.append((old, new))
            return real_replace(src, dst)

        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cursor_seed(tmp)
            doctor = os.path.join(self._REPO, "tools", "statusline-doctor.py")
            self.assertTrue(setup.save_statusline_config(
                cfg, {}, None, doctor, host="cursor",
                host_keys={"cursor": {"extra_alert": True}}))
            with mock.patch.object(setup.os, "replace", side_effect=spy):
                self.assertTrue(setup.save_statusline_config(
                    cfg, {}, None, doctor, host="cursor",
                    host_keys={"cursor": {"extra_alert": False}}))
        self.assertEqual(seen, [({"extra_alert": True}, {"extra_alert": False})])

    def test_a_stored_override_passes_the_real_doctor_and_is_dropped(self):
        """End to end with the real doctor: an older config validates and loses the override."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cursor_seed(tmp)
            with open(cfg, "a", encoding="utf-8") as handle:
                handle.write("\n[cursor]\nextra_alert = true\nextra_alert_usd = 20  # my cap\n")
            doctor = os.path.join(self._REPO, "tools", "statusline-doctor.py")
            self.assertTrue(setup.save_statusline_config(
                cfg, {}, None, doctor, host="cursor",
                host_keys={"cursor": {"extra_alert": False}}))
            with open(cfg, encoding="utf-8") as handle:
                published = handle.read()
            self.assertFalse(os.path.exists(cfg + ".bak"))
        self.assertNotIn("extra_alert_usd", published)
        self.assertIn("[cursor]\nextra_alert = false\n", published)

    def test_second_save_of_the_same_values_is_byte_identical(self):
        values = {"cursor": {"extra_alert": False}}
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cursor_seed(tmp)
            doctor = os.path.join(self._REPO, "tools", "statusline-doctor.py")
            self.assertTrue(setup.save_statusline_config(
                cfg, {}, None, doctor, host="cursor", host_keys=values))
            with open(cfg, "rb") as handle:
                first = handle.read()
            self.assertTrue(setup.save_statusline_config(
                cfg, {}, None, doctor, host="cursor", host_keys=values))
            with open(cfg, "rb") as handle:
                second = handle.read()
        self.assertEqual(first, second)

    def test_unchanged_state_writes_nothing(self):
        """_persist_layout returns before any write when the host keys match the file."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cursor_seed(tmp)
            state = {
                "segments": setup.current_segments(cfg, "cursor"),
                "layout": setup.current_layout(cfg, "cursor"),
                "dirty": False,
                "host_keys": setup.current_host_keys(cfg, "cursor"),
            }
            with mock.patch.object(setup, "save_statusline_config") as save:
                ok = setup._persist_layout(self._cursor_paths(tmp), state, dry=False,  # pylint: disable=protected-access
                                           host="cursor")
        self.assertTrue(ok)
        save.assert_not_called()

    def test_only_the_changed_key_is_handed_to_the_save(self):
        """A stored override is never read back as a wizard key: only the toggle goes."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cursor_seed(tmp)
            with open(cfg, "a", encoding="utf-8") as handle:
                handle.write("\n[cursor]\nextra_alert = true\nextra_alert_usd = 20  # my cap\n")
            keys = setup.current_host_keys(cfg, "cursor")
            self.assertEqual(keys, {"cursor": {"extra_alert": True}})
            keys["cursor"]["extra_alert"] = False
            state = {
                "segments": setup.current_segments(cfg, "cursor"),
                "layout": setup.current_layout(cfg, "cursor"),
                "dirty": False,
                "host_keys": keys,
            }
            with mock.patch.object(setup, "save_statusline_config", return_value=True) as save:
                setup._persist_layout(self._cursor_paths(tmp), state, dry=False,  # pylint: disable=protected-access
                                      host="cursor")
        self.assertEqual(save.call_args.kwargs["host_keys"], {"cursor": {"extra_alert": False}})


class TestInventoryCursorKeys(unittest.TestCase):
    """D-01: a Cursor entry's own wording (cursor_description, cursor_sample) reaches the wizard."""

    _INVENTORY = (
        '[alt_time_ago]\nhosts = ["claude", "cursor"]\ndescription = "claude wording"\n'
        'sample = "claude sample"\nline = 1\ncursor_description = "cursor wording"\n'
        'cursor_sample = "3m ago"\n\n'
        '[shared]\nhosts = ["claude", "cursor"]\ndescription = "shared wording"\n'
        'sample = "shared sample"\nline = 2\n'
    )

    def test_cursor_view_uses_cursor_keys_and_claude_view_keeps_shared_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "inventory.toml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(self._INVENTORY)
            cursor = setup.load_segment_inventory(path, "cursor")
            claude = setup.load_segment_inventory(path, "claude")
        self.assertEqual(cursor["alt_time_ago"]["description"], "cursor wording")
        self.assertEqual(cursor["alt_time_ago"]["sample"], "3m ago")
        self.assertEqual(claude["alt_time_ago"]["description"], "claude wording")
        self.assertEqual(claude["alt_time_ago"]["sample"], "claude sample")
        self.assertEqual(cursor["shared"]["description"], "shared wording")

    def test_real_inventory_labels_cursor_sources_as_unverified_or_inferred(self):
        # T-30.2-10: no wizard text claims more than its source (AGENTS.md rule).
        path = os.path.join(os.path.dirname(__file__), "..", "tools", "segments_inventory.toml")
        cursor = setup.load_segment_inventory(path, "cursor")
        for key in ("alt_time_ago", "alt_process_memory"):
            with self.subTest(key=key):
                self.assertIn("unverified on Cursor", cursor[key]["description"])
        for key in ("cursor_included", "cursor_api", "cursor_extra", "cursor_reset"):
            with self.subTest(key=key):
                self.assertIn("inferred, ≈", cursor[key]["description"])

    def test_wording_note_for_the_transcript_age_segment(self):
        self.assertEqual(setup._SEGMENT_NOTES["alt_time_ago"],  # pylint: disable=protected-access
                         "time since the last transcript write")


class TestCursorSampleFallback(unittest.TestCase):
    """D-08 / D-13: the Cursor sample render goes through the real renderer and needs no Cursor
    binary. This is not evidence about Cursor detection or a live run."""

    def test_sample_render_needs_no_cursor_binary_and_shows_the_quota_line(self):
        import re  # pylint: disable=import-outside-toplevel
        with tempfile.TemporaryDirectory() as home:
            path_dir = os.path.join(home, "no-bin")
            os.makedirs(path_dir)
            for name in ("agent", "cursor-agent"):
                self.assertIsNone(shutil.which(name, path=path_dir))
            env = {"HOME": home, "XDG_CACHE_HOME": os.path.join(home, ".cache"),
                   "XDG_CONFIG_HOME": os.path.join(home, ".config"), "PATH": path_dir}
            entry = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                 "tools", "cursor-status-line.py")
            with open(setup._sample_input_path("cursor"),  # pylint: disable=protected-access
                      encoding="utf-8") as handle:
                sample = handle.read()
            segments = setup.current_segments(os.path.join(home, "absent.toml"), "cursor")
            out = setup.render_preview(entry, segments, sample, env, host="cursor")
        plain = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", out)
        self.assertIn("⚡️ inc: ", plain)
        self.assertIn("🪙 extra: ", plain)
        self.assertNotIn("\x1b[1m", out)   # the sample's $2.50 of $20.00 does not alert (D-12)


class TestPreviewTitle(unittest.TestCase):
    """D-13: the preview title says it is the real renderer on sample data."""

    def test_title_text_and_no_live_preview_wording(self):
        try:
            from tools import wizard_app  # pylint: disable=import-outside-toplevel
        except ImportError:
            self.skipTest("textual not installed (run under uv)")
        self.assertEqual(wizard_app.PREVIEW_TITLE,
                         "preview — {host} (real renderer, sample data)")
        self.assertEqual(wizard_app.PREVIEW_TITLE.format(host="Cursor CLI"),
                         "preview — Cursor CLI (real renderer, sample data)")


_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KIT_ITEMS = ("agents", "commands", "skills", "tools", "examples", "cursor-agents")
_KIT_IGNORE = ("__pycache__", "dist_manifest.json")


def _copy_kit(dest):
    """A legacy kit copy without the modern dist manifest or dist tree."""
    os.makedirs(dest)
    for name in _KIT_ITEMS:
        src = os.path.join(_REPO_ROOT, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dest, name), symlinks=True,
                            ignore=shutil.ignore_patterns(*_KIT_IGNORE))


class TestIsInsidePathComponents(unittest.TestCase):
    def test_compares_path_components_and_keeps_the_leaf(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = os.path.join(tmp, "ai-kit")
            old = os.path.join(tmp, "ai-kit-old")
            os.makedirs(os.path.join(kit, "skills", "x"))
            os.makedirs(os.path.join(old, "skills", "x"))
            outside = os.path.join(tmp, "outside")
            os.makedirs(outside)
            os.symlink(outside, os.path.join(kit, "skills", "ext"))
            self.assertTrue(setup._is_inside(os.path.join(kit, "skills", "x"), kit))
            self.assertTrue(setup._is_inside(kit, kit))
            self.assertFalse(setup._is_inside(os.path.join(old, "skills", "x"), kit))
            # the symlinked leaf is not followed out of the kit
            self.assertTrue(setup._is_inside(os.path.join(kit, "skills", "ext"), kit))

    def test_alias_of_the_root_and_dangling_leaf_are_inside(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = os.path.join(tmp, "kit")
            os.makedirs(os.path.join(kit, "skills"))
            alias = os.path.join(tmp, "alias")
            os.symlink(kit, alias)
            self.assertTrue(setup._is_inside(os.path.join(alias, "skills", "x"), kit))
            self.assertTrue(setup._is_inside(os.path.join(alias, "skills", "gone"), kit))
            self.assertTrue(setup._is_inside(os.path.join(kit, "skills", "x"), alias))

    def test_relative_link_target_resolves_against_the_link_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = os.path.join(tmp, "kit")
            os.makedirs(os.path.join(kit, "skills", "alpha"))
            claude = os.path.join(tmp, "claude")
            os.makedirs(os.path.join(claude, "skills"))
            os.symlink(os.path.relpath(os.path.join(kit, "skills", "alpha"),
                                       os.path.join(claude, "skills")),
                       os.path.join(claude, "skills", "alpha"))
            self.assertIn("alpha", setup.installed_links(claude, kit)["skills"])


class TestResolvedKitPaths(unittest.TestCase):
    """An alias spelling of the kit or of the home is the same folder (SPEC R8, D-05)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ai-kit-p31-")
        cls.kit = os.path.join(cls.tmp, "kit")
        _copy_kit(cls.kit)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _case_dir(self):
        return tempfile.mkdtemp(prefix="case-", dir=self.tmp)

    def _install(self, script, kit_dir, home):
        env = {"PATH": os.environ.get("PATH", ""), "HOME": home,
               "AI_KIT_DIR": kit_dir, "AI_KIT_REFUSE_REAL_HOME": "1",
               "XDG_CACHE_HOME": os.path.join(home, ".cache"),
               "XDG_CONFIG_HOME": os.path.join(home, ".config")}
        return subprocess.run(
            [sys.executable, script, "install", "--headless", "--skills", "all"],
            env=env, capture_output=True, text=True, check=False)

    def test_alias_reinstall_finds_no_foreign_links_and_links_pi_skills(self):
        base = self._case_dir()
        home = os.path.join(base, "home")
        os.makedirs(os.path.join(home, ".pi", "agent"))
        kit_alias = os.path.join(base, "kit-alias")
        os.symlink(self.kit, kit_alias)
        home_alias = os.path.join(base, "home-alias")
        os.symlink(home, home_alias)
        script = os.path.join(self.kit, "tools", "setup.py")
        first = self._install(script, kit_alias, home)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self._install(script, self.kit, home_alias)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertNotIn("points outside ai-kit", second.stderr)
        pi_skills = os.path.join(home, ".pi", "agent", "skills")
        for name in ("ai-kit-cross-ai", "ai-kit-session-wake", "decisions-classifier"):
            self.assertEqual(
                os.path.realpath(os.path.join(pi_skills, name)),
                os.path.realpath(os.path.join(self.kit, "skills", name)), name)


class TestCheckoutRun(unittest.TestCase):
    """A run of a checkout's setup.py without AI_KIT_DIR links that checkout (SPEC R8)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ai-kit-p31-")
        cls.kit = os.path.join(cls.tmp, "kit")
        _copy_kit(cls.kit)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _env(self, home):
        return {"PATH": os.environ.get("PATH", ""), "HOME": home,
                "AI_KIT_REFUSE_REAL_HOME": "1",
                "XDG_CACHE_HOME": os.path.join(home, ".cache"),
                "XDG_CONFIG_HOME": os.path.join(home, ".config")}

    def test_checkout_run_links_into_its_own_checkout(self):
        home = tempfile.mkdtemp(prefix="home-", dir=self.tmp)
        script = os.path.join(self.kit, "tools", "setup.py")
        proc = subprocess.run([sys.executable, script, "install", "--headless",
                               "--skills", "all"],
                              env=self._env(home), capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        skills = os.path.join(home, ".claude", "skills")
        links = [n for n in os.listdir(skills) if os.path.islink(os.path.join(skills, n))]
        self.assertTrue(links)
        kit_real = os.path.realpath(self.kit)
        for name in links:
            target = os.path.realpath(os.path.join(skills, name))
            self.assertTrue(target == kit_real or target.startswith(kit_real + os.sep), name)

    def test_empty_or_unset_home_fails_first_with_its_own_message(self):
        base = tempfile.mkdtemp(prefix="home-", dir=self.tmp)
        script = os.path.join(self.kit, "tools", "setup.py")
        for env in ({**self._env(""), "HOME": ""},
                    {k: v for k, v in self._env("").items() if k != "HOME"}):
            proc = subprocess.run([sys.executable, script, "install", "--headless",
                                   "--skills", "all"],
                                  env=env, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertEqual(proc.stderr.strip(),
                             "error: HOME is unset or empty; set HOME to your home directory")
            self.assertNotIn("AI_KIT_REFUSE_REAL_HOME", proc.stderr)
        self.assertEqual(os.listdir(base), [])


# Synthetic names for links whose skill no longer exists in the kit (no real skill is named).
_DEAD_NAMES = ("ai-kit-retired-alpha", "ai-kit-retired-beta", "ai-kit-retired-gamma")


def _prune_warns(stderr):
    return [ln for ln in stderr.splitlines() if "removing dead ai-kit link" in ln]


class TestHeadlessPrune(unittest.TestCase):
    """Headless install and reconfigure remove dead ai-kit links, one warning each (R6, D-04)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ai-kit-p31-")
        cls.kit = os.path.join(cls.tmp, "kit")
        _copy_kit(cls.kit)
        cls.script = os.path.join(cls.kit, "tools", "setup.py")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="home-", dir=self.tmp)
        self.claude = os.path.join(self.home, ".claude", "skills")
        self.pi = os.path.join(self.home, ".pi", "agent", "skills")
        os.makedirs(self.claude)

    def _seed_dead(self, root):
        os.makedirs(root, exist_ok=True)
        for name in _DEAD_NAMES:
            os.symlink(os.path.join(self.kit, "skills", name), os.path.join(root, name))

    def _run(self, *args):
        env = {"PATH": os.environ.get("PATH", ""), "HOME": self.home,
               "AI_KIT_REFUSE_REAL_HOME": "1", "AI_KIT_DIR": self.kit,
               "XDG_CACHE_HOME": os.path.join(self.home, ".cache"),
               "XDG_CONFIG_HOME": os.path.join(self.home, ".config")}
        return subprocess.run([sys.executable, self.script, *args], env=env,
                              capture_output=True, text=True, check=False)

    def _expected(self):
        return [f"warn: removing dead ai-kit link skills/{n} (entry removed upstream)"
                for n in sorted(_DEAD_NAMES)]

    def test_bare_install_prunes_claude_then_pi_dead_links(self):
        self._seed_dead(self.claude)
        self._seed_dead(self.pi)
        proc = self._run("install", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr), self._expected() * 2)
        for root in (self.claude, self.pi):
            for name in _DEAD_NAMES:
                self.assertFalse(os.path.lexists(os.path.join(root, name)), name)

    def test_skills_all_install_prunes_the_same_links(self):
        self._seed_dead(self.claude)
        self._seed_dead(self.pi)
        proc = self._run("install", "--headless", "--skills", "all")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr), self._expected() * 2)

    def test_reconfigure_prunes_the_same_links(self):
        self._seed_dead(self.claude)
        proc = self._run("reconfigure", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr), self._expected())
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "ai-kit-retired-gamma")))

    def test_neighbours_of_a_dead_link_survive(self):
        self._seed_dead(self.claude)
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(outside, exist_ok=True)
        os.symlink(outside, os.path.join(self.claude, "foreign-thing"))
        os.makedirs(os.path.join(self.claude, "realdir"))
        live = os.path.join(self.claude, "ai-kit-cross-ai")
        os.symlink(os.path.join(self.kit, "skills", "ai-kit-cross-ai"), live)
        proc = self._run("install", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr), self._expected())
        self.assertEqual(os.readlink(os.path.join(self.claude, "foreign-thing")), outside)
        self.assertTrue(os.path.isdir(os.path.join(self.claude, "realdir")))
        self.assertFalse(os.path.islink(os.path.join(self.claude, "realdir")))
        self.assertEqual(os.path.realpath(live),
                         os.path.realpath(os.path.join(self.kit, "skills", "ai-kit-cross-ai")))

    def test_bytecode_only_skill_folder_counts_as_removed(self):
        stub = os.path.join(self.kit, "skills", "ai-kit-bytecode-only")
        os.makedirs(os.path.join(stub, "__pycache__"))
        self.addCleanup(shutil.rmtree, stub, ignore_errors=True)
        with open(os.path.join(stub, "__pycache__", "x.pyc"), "wb") as fh:
            fh.write(b"\0")
        os.symlink(stub, os.path.join(self.claude, "ai-kit-bytecode-only"))
        proc = self._run("install", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            _prune_warns(proc.stderr),
            ["warn: removing dead ai-kit link skills/ai-kit-bytecode-only"
             " (entry removed upstream)"])
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "ai-kit-bytecode-only")))

    def test_no_dead_links_prints_no_warning(self):
        os.symlink(os.path.join(self.kit, "skills", "ai-kit-cross-ai"),
                   os.path.join(self.claude, "ai-kit-cross-ai"))
        proc = self._run("install", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr), [])

    def test_missing_pi_dir_is_skipped_and_never_created(self):
        self._seed_dead(self.claude)
        proc = self._run("install", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr), self._expected())
        self.assertFalse(os.path.exists(os.path.join(self.home, ".pi")))

    def test_odd_link_name_is_removed_and_printed_as_stored(self):
        odd = "odd name é"
        os.symlink(os.path.join(self.kit, "skills", odd), os.path.join(self.claude, odd))
        proc = self._run("install", "--headless")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_prune_warns(proc.stderr),
                         [f"warn: removing dead ai-kit link skills/{odd} (entry removed upstream)"])
        self.assertFalse(os.path.lexists(os.path.join(self.claude, odd)))

    def test_link_vanishing_before_removal_counts_as_gone(self):
        self._seed_dead(self.claude)
        env = {"PATH": os.environ.get("PATH", ""), "HOME": self.home,
               "AI_KIT_DIR": self.kit, "AI_KIT_REFUSE_REAL_HOME": "1",
               "XDG_CACHE_HOME": os.path.join(self.home, ".cache"),
               "XDG_CONFIG_HOME": os.path.join(self.home, ".config")}
        real_remove = os.remove

        def vanishing(path, *args, **kwargs):
            if os.path.basename(path) == "ai-kit-retired-gamma":
                real_remove(path)  # gone between detection and removal
                raise FileNotFoundError(path)
            return real_remove(path, *args, **kwargs)

        with mock.patch.object(setup.os, "remove", side_effect=vanishing):
            rc = setup.cmd_install_headless(env, False, None, False, False)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.lexists(os.path.join(self.claude, "ai-kit-retired-gamma")))

    def test_unremovable_link_warns_and_the_run_goes_on(self):
        self._seed_dead(self.claude)
        env = {"PATH": os.environ.get("PATH", ""), "HOME": self.home,
               "AI_KIT_DIR": self.kit, "AI_KIT_REFUSE_REAL_HOME": "1",
               "XDG_CACHE_HOME": os.path.join(self.home, ".cache"),
               "XDG_CONFIG_HOME": os.path.join(self.home, ".config")}
        real_remove = os.remove

        def denied(path, *args, **kwargs):
            if os.path.basename(path) == "ai-kit-retired-beta":
                raise PermissionError(13, "Permission denied", path)
            return real_remove(path, *args, **kwargs)

        err = io.StringIO()
        with mock.patch.object(setup.os, "remove", side_effect=denied), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = setup.cmd_install_headless(env, False, None, False, False)
        self.assertEqual(rc, 1)
        self.assertIn("warn: could not remove dead ai-kit link skills/ai-kit-retired-beta",
                      err.getvalue())
        self.assertTrue(os.path.lexists(os.path.join(self.claude, "ai-kit-retired-beta")))
        for name in ("ai-kit-retired-alpha", "ai-kit-retired-gamma"):
            self.assertFalse(os.path.lexists(os.path.join(self.claude, name)), name)

    def test_dry_run_says_would_remove(self):
        self._seed_dead(self.claude)
        proc = self._run("install", "--headless", "--dry-run")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("warn: would remove dead ai-kit link skills/ai-kit-retired-alpha",
                      proc.stderr)
        self.assertTrue(os.path.lexists(os.path.join(self.claude, "ai-kit-retired-alpha")))


if __name__ == "__main__":
    unittest.main()
