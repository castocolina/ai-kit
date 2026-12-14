"""Install wizard view tests (tools/wizard_app.py), part 2 of 3.

Covers external segments, writeback, Review and Done, the in-UI commit and the chrome.

The wizard is a faithful port of docs/wizard-redesign/prototypes/mockup-textual.py. The three
parts run in parallel; the Textual guard and the Static helper live in
tests/wizard_app_common.py.
"""
import threading
import types
import unittest

from tests.wizard_app_common import HAVE_TEXTUAL, query_static
from tools import wizard_app as wa

if HAVE_TEXTUAL:
    from tests.wizard_fixtures import make_ctx


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestExternal(unittest.IsolatedAsyncioTestCase):
    """External segment distinction + persistence."""

    async def test_external_starts_in_tray(self):
        app = wa.WizardApp(make_ctx(with_external=True, sl_state="ours"))
        self.assertIn("system_memory", app.board.tray)

    async def test_external_toggle_on_persists(self):
        app = wa.WizardApp(make_ctx(with_external=True, sl_state="ours"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange
            app.board.focus_zp = (3, app.board.tray.index("system_memory"))
            await pilot.press("space")
            self.assertNotIn("system_memory", app.board.tray)
            placed = any("system_memory" in ln for ln in app.board.lines)
            self.assertTrue(placed)
            self.assertIs(
                app._serialize_state()["segments"]["system_memory"], True)

    async def test_external_moved_line_wins_over_header_fallback(self):
        # The user drags system_memory's chip off its inventory "home" line
        # onto Line 1 — that explicit arrangement must be written into the
        # persisted layout's row 0, not silently dropped (which would leave
        # only the segment's own header line=/after= fallback in force).
        app = wa.WizardApp(make_ctx(with_external=True, sl_state="ours"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange
            app.board.focus_zp = (3, app.board.tray.index("system_memory"))
            await pilot.press("space")          # tray -> its home line
            home = next(i for i in range(3) if "system_memory" in app.board.lines[i])
            app.board.lines[home].remove("system_memory")
            app.board.lines[0].append("system_memory")
            app.board.focus_zp = (0, len(app.board.lines[0]) - 1)
            st = app._serialize_state()
            self.assertIn("system_memory", st["layout"][0]["segments"])
            for i in range(1, 3):
                self.assertNotIn("system_memory", st["layout"][i]["segments"])

    async def test_external_chip_has_diamond_marker(self):
        app = wa.WizardApp(make_ctx(with_external=True, sl_state="ours"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # render arrange
            await pilot.pause()
            tray_text = str(query_static(app, "#tray").content)
            self.assertIn("◆", tray_text)
            self.assertIn("system_memory", tray_text)


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestWriteback(unittest.IsolatedAsyncioTestCase):
    """_serialize_state preserves keys; off built-ins stay listed (off-home)."""

    async def test_toggle_builtin_off_keeps_layout_listing(self):
        app = wa.WizardApp(make_ctx(sl_state="ours"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            seg = app.board.lines[0][0]               # a built-in on Line 1 (home 0)
            app.board.focus_zp = (0, 0)
            await pilot.press("space")          # → tray (off)
            st = app._serialize_state()
            self.assertIs(st["segments"][seg], False)
            # not in any row's ON portion, but still listed via off-home
            self.assertIn(seg, st["layout"][0]["segments"])
            # every original segment key survives
            self.assertEqual(set(st["segments"]), set(app.model.state["segments"]))


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestReviewDone(unittest.IsolatedAsyncioTestCase):
    """Review confirm → serialize → WizardResult → Done."""

    async def test_arrange_enter_to_review(self):
        app = wa.WizardApp(make_ctx(sl_state="ours"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange
            await pilot.press("enter")          # arrange → review
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)

    async def test_review_enter_commits_and_done(self):
        app = wa.WizardApp(make_ctx(sl_state="unset"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange
            await pilot.press("o")              # band toggle: adopt
            await pilot.press("enter")          # arrange → review
            await pilot.press("enter")          # review → commit
            self.assertEqual(app.flow.step, wa.STEP_DONE)
            result = app.flow.result
            self.assertIsInstance(result, wa.WizardResult)
            assert result is not None
            self.assertIs(result.state["claude"]["adopt"], True)

    async def test_q_before_confirm_leaves_no_result(self):
        app = wa.WizardApp(make_ctx(sl_state="ours"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange
            await pilot.press("q")              # abort
        self.assertIsNone(app.flow.result)

    async def test_review_enter_no_change_blocks(self):
        app = wa.WizardApp(make_ctx(sl_state="unset"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("N")              # all components off == initial
            await pilot.press("enter")          # choose → arrange (toggle off)
            await pilot.press("enter")          # arrange → review
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            await pilot.press("enter")          # review → blocked (no net change)
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            self.assertIn("Nothing to write",
                          str(query_static(app, "#cta").content))

    async def test_adopted_first_host_commits_even_when_last_host_declined(self):
        # Components exactly equal to _initial_enabled; Claude's band turned on,
        # Cursor left off (every pane is visited; Cursor's pane stays the active one).
        # The earlier adoption is a net change on its own and must commit —
        # the off active pane must not strand it (D-22).
        commits = []
        ctx = make_ctx(host_ids=("claude", "cursor"))._replace(
            commit=lambda selection, states: commits.append(states)
            or {"ok": True, "adopt": True, "log": "", "hosts": {}})
        app = wa.WizardApp(ctx)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("N")              # components == _initial_enabled
            await pilot.press("enter")          # choose → claude pane
            await pilot.press("o")              # turn Claude on
            await pilot.press("enter")          # claude pane → cursor pane
            await pilot.press("enter")          # cursor pane → Review
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            await pilot.press("enter")          # review → must commit, not block
            self.assertEqual(app.flow.step, wa.STEP_DONE)
            self.assertEqual(len(commits), 1)
            self.assertIs(commits[0]["claude"]["adopt"], True)
            self.assertIs(commits[0]["cursor"]["adopt"], False)

    async def test_decline_omits_status_line_on_review_and_done(self):
        app = wa.WizardApp(make_ctx(sl_state="foreign"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange (foreign: keep)
            await pilot.press("enter")          # arrange → review
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            # status-line preview panel is hidden; CTA & "what" omit segments
            self.assertFalse(query_static(app, "#rev-preview").display)
            self.assertNotIn("segments", str(query_static(app, "#cta").content))
            self.assertIn("keep its current status line",
                          str(query_static(app, "#rev-what").content))
            await pilot.press("enter")          # commit (components are a net change)
            self.assertEqual(app.flow.step, wa.STEP_DONE)
            result = app.flow.result
            assert result is not None
            self.assertIs(result.state["claude"]["adopt"], False)
            sub = str(query_static(app, "#step-sub").content)
            self.assertNotIn("status line is ready", sub)
            self.assertNotIn("segments", sub)
            self.assertIn("left unchanged", sub)

    async def test_review_counts_components_without_hooks(self):
        ctx = make_ctx()
        ctx.selection.items.append(("hooks", "tool-advisor", True))
        ctx.state["_initial_enabled"][("hooks", "tool-advisor")] = False
        ctx.component_meta["tool-advisor"] = "Advisor description"
        app = wa.WizardApp(ctx)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter", "enter")  # skills card -> hooks card -> Arrange
            await pilot.press("o")
            await pilot.press("enter")
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            self.assertIn("3[/] components", str(query_static(app, "#rev-what").content))
            self.assertIn("3 components", str(query_static(app, "#cta").content))

    async def test_accept_shows_status_line_on_review(self):
        app = wa.WizardApp(make_ctx(sl_state="unset"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # choose → arrange
            await pilot.press("o")              # accept: band on
            await pilot.press("enter")          # arrange → review
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            self.assertTrue(query_static(app, "#rev-preview").display)
            self.assertIn("segments", str(query_static(app, "#cta").content))


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestInUICommit(unittest.IsolatedAsyncioTestCase):
    """Review-confirm runs the injected commit IN-UI (worker), and the Done screen
    reflects the real outcome."""

    async def _confirm(self, commit, *, accept=True, sl_state="unset"):
        """Drive Choose→(band toggle)→Review→confirm, wait for the commit worker,
        and return a snapshot dict (widgets only live inside run_test)."""
        ctx = make_ctx(sl_state=sl_state)._replace(commit=commit)
        app = wa.WizardApp(ctx)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")              # choose → arrange
            if accept:
                await pilot.press("o")              # turn the status line on
            await pilot.press("enter")              # arrange → review
            await pilot.press("enter")              # review → commit
            await app.workers.wait_for_complete()   # let the worker finish
            await pilot.pause()
            return {
                "step": app.flow.step,
                "committing": app.commit.committing,
                "outcome": app.commit.outcome,
                "result": app.flow.result,
                "sel": app.model.sel,
                "art": str(query_static(app, "#done-art").content),
                "next": str(query_static(app, "#done-next").content),
                "title": str(query_static(app, "#step-title").content),
                "sub": str(query_static(app, "#step-sub").content),
            }

    async def test_commit_invoked_with_host_keyed_states(self):
        """The commit payload is the host-keyed WizardResult.state: each host's
        own segments/layout/adopt, with the component-level outcome shape
        ({"ok", "adopt", "log"}) kept for the single-host caller."""
        seen = {}

        def commit(selection, states):
            seen["selection"] = selection
            seen["states"] = states
            return {"ok": True, "adopt": states["claude"]["adopt"], "log": ""}

        snap = await self._confirm(commit, accept=True)
        self.assertIs(seen["selection"], snap["sel"])
        self.assertEqual(list(seen["states"]), ["claude"])   # one host, keyed by id
        self.assertIs(seen["states"]["claude"]["adopt"], True)     # accepted at gate
        self.assertIn("segments", seen["states"]["claude"])
        self.assertIn("layout", seen["states"]["claude"])
        self.assertEqual(snap["step"], wa.STEP_DONE)
        self.assertFalse(snap["committing"])

    async def test_success_outcome_shows_success_done(self):
        snap = await self._confirm(
            lambda s, st: {"ok": True, "adopt": True, "log": "",
                           "hosts": {"claude": {"ok": True, "adopt": True,
                                                "log": ""}}}, accept=True)
        self.assertIs(snap["result"].state["claude"]["_commit_ok"], True)
        self.assertIn("─kit", snap["art"])              # success art, not "Installing…"
        self.assertIn("your status line is ready", snap["sub"])

    async def test_failure_outcome_shows_failure_done_with_reason(self):
        snap = await self._confirm(
            lambda s, st: {"ok": False, "adopt": True,
                           "log": "unknown [git] key: worktree",
                           "hosts": {"claude": {"ok": False, "adopt": True,
                                                "log": "unknown [git] key: worktree"}}},
            accept=True)
        self.assertIs(snap["result"].state["claude"]["_commit_ok"], False)
        self.assertIn("incomplete", snap["title"])
        self.assertIn("Some install operations could not complete", snap["next"])
        self.assertIn("worktree", snap["next"])         # the doctor reason, escaped

    async def test_hook_only_failure_done_wording(self):
        snap = await self._confirm(
            lambda s, st: {"ok": False, "adopt": False,
                           "log": "refused hooks.PreToolUse"}, accept=True)
        self.assertIn("Some install operations could not complete", snap["next"])
        self.assertIn("PreToolUse", snap["next"])
        self.assertNotIn("status line could not", snap["next"] + snap["sub"])

    async def test_foreign_keep_still_commits_in_ui(self):
        seen = {}

        def commit(selection, states):
            seen["adopt"] = states["claude"]["adopt"]
            seen["foreign_choice"] = states["claude"]["foreign_choice"]
            return {"ok": True, "adopt": states["claude"]["adopt"], "log": ""}

        snap = await self._confirm(commit, accept=False, sl_state="foreign")
        self.assertIs(seen["adopt"], False)             # left at keep: nothing adopted
        self.assertEqual(seen["foreign_choice"], "keep")
        self.assertEqual(snap["step"], wa.STEP_DONE)
        self.assertIs(snap["result"].state["claude"]["_commit_ok"], True)

    async def test_no_commit_injected_falls_back_to_legacy(self):
        # make_ctx leaves commit=None → old behavior: result set, Done shown,
        # no worker / outcome.
        app = wa.WizardApp(make_ctx(sl_state="unset"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.press("o")
            await pilot.press("enter")
            await pilot.press("enter")
            await pilot.pause()
            self.assertEqual(app.flow.step, wa.STEP_DONE)
            self.assertIsInstance(app.flow.result, wa.WizardResult)
            self.assertIsNone(app.commit.outcome)
            self.assertFalse(app.commit.committing)


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestChrome(unittest.IsolatedAsyncioTestCase):
    """Header pips + footer key bar."""

    async def test_header_three_pips(self):
        app = wa.WizardApp(make_ctx())
        async with app.run_test() as pilot:
            await pilot.pause()
            right = str(query_static(app, "#header-right").content)
            self.assertEqual(right.count("●") + right.count("○"), 3)

    async def test_done_header_all_green(self):
        app = wa.WizardApp(make_ctx())
        async with app.run_test() as pilot:
            app.flow.step = wa.STEP_DONE
            app._render()
            await pilot.pause()
            right = str(query_static(app, "#header-right").content)
            self.assertEqual(right.count("●"), 3)
            self.assertIn(wa.GREEN, right)

    async def test_footer_matches_step(self):
        app = wa.WizardApp(make_ctx())
        async with app.run_test() as pilot:
            await pilot.pause()
            left = str(query_static(app, "#footer-left").content)
            for _label, cap, _primary in wa.FOOTERS[wa.STEP_CHOOSE]:
                self.assertIn(cap, left)


def _render_fake(calls):
    """A renderer stand-in: SGR-red RED plus the sorted on-segment keys."""
    def fake(segments, layout=None, cols=None):  # pylint: disable=unused-argument
        calls.append(cols)
        on = ",".join(sorted(k for k, v in segments.items() if v))
        return "\x1b[31mRED\x1b[0m " + on
    return types.SimpleNamespace(render_preview=fake)


def _preview_title(app):
    return query_static(app, "#preview").border_title or ""


def _preview_plain(app, wid="#preview"):
    """A preview's text without markup, whether Textual kept a Text or the markup str."""
    content = query_static(app, wid).content
    return content.plain if hasattr(content, "plain") else str(content)


async def _settle(app, pilot):
    """Let the refresh-deferred schedule, the debounce timer and the render worker finish."""
    for _ in range(3):
        await pilot.pause()
        await app.workers.wait_for_complete()


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestRealPreview(unittest.IsolatedAsyncioTestCase):
    """Arrange's preview is the host renderer's output, titled for the host (D-10..D-12)."""

    def _app(self, engine, host_ids=("claude",)):
        app = wa.WizardApp(make_ctx(sl_state="ours", host_ids=host_ids, engine=engine))
        app.preview.debounce_s = 0.01
        return app

    async def test_claude_pane_shows_render_and_host_title(self):
        calls = []
        app = self._app(_render_fake(calls))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            preview = query_static(app, "#preview")
            self.assertIn("RED", _preview_plain(app))
            self.assertIn("model", _preview_plain(app))  # an on-segment of the default layout
            self.assertEqual(preview.border_title,
                             "preview — Claude Code (real renderer, sample data)")
            self.assertEqual(query_static(app, "#tray").border_title,
                             wa.TRAY_TITLE)

    async def test_board_change_updates_the_render(self):
        calls = []
        app = self._app(_render_fake(calls))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            await pilot.press("space")          # the focused chip goes to the tray
            await _settle(app, pilot)
            expected = ",".join(sorted(k for k, v in app._serialize_state()["segments"].items()
                                       if v))
            self.assertIn(expected, _preview_plain(app))
            self.assertGreaterEqual(len(calls), 2)

    async def test_enter_moves_to_cursor_pane_title(self):
        app = self._app(_render_fake([]), host_ids=("claude", "cursor"))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # Claude's pane
            await _settle(app, pilot)
            await pilot.press("enter")          # Cursor's pane
            await _settle(app, pilot)
            self.assertIn(app.hosts[1].label, _preview_title(app))
            self.assertNotIn("Claude Code", _preview_title(app))
            for widget in app.query("*"):
                self.assertNotIn("disabled", str(getattr(widget, "border_title", "") or ""))

    async def test_no_engine_shows_samples_and_fallback_note(self):
        app = self._app(None)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            plain = _preview_plain(app)
            self.assertIn(wa.PREVIEW_FALLBACK_NOTE, plain)

    async def test_raising_engine_shows_fallback_note(self):
        def boom(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            raise RuntimeError("renderer down")
        app = self._app(types.SimpleNamespace(render_preview=boom))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            self.assertIn(wa.PREVIEW_FALLBACK_NOTE, _preview_plain(app))

    async def test_host_change_never_shows_previous_host_render(self):
        release = threading.Event()

        def cursor_render(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            release.wait(5)  # Cursor's render stays in flight until the test releases it
            return "CURSOR-RENDER"
        ctx = make_ctx(sl_state="ours", host_ids=("claude", "cursor"))
        claude_host, cursor_host = ctx.hosts
        ctx = ctx._replace(hosts=(
            claude_host._replace(engine=types.SimpleNamespace(
                render_preview=lambda segments, layout=None, cols=None: "CLAUDE-RENDER")),
            cursor_host._replace(engine=types.SimpleNamespace(render_preview=cursor_render)),
        ))
        app = wa.WizardApp(ctx)
        app.preview.debounce_s = 0.01
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")
                await _settle(app, pilot)
                await pilot.press("enter")      # to Cursor's pane; its render blocks
                await pilot.pause()
                self.assertNotIn("CLAUDE-RENDER", _preview_plain(app))
                self.assertIn(app.hosts[1].label, _preview_title(app))
                release.set()
                await _settle(app, pilot)
                self.assertIn("CURSOR-RENDER", _preview_plain(app))
        finally:
            release.set()

    async def test_review_shows_the_real_render_not_samples(self):
        calls = []
        app = self._app(_render_fake(calls))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")          # Arrange
            await _settle(app, pilot)
            await pilot.press("enter")          # Review
            await _settle(app, pilot)
            self.assertEqual(app.flow.step, wa.STEP_REVIEW)
            plain = _preview_plain(app, "#rev-preview")
            self.assertIn("RED", plain)
            self.assertNotIn(wa.PREVIEW_FALLBACK_NOTE, plain)
            sample = app._sample(app.board.lines[0][0], app.model)
            self.assertNotIn(sample, plain)     # the static inventory sample is gone
            before = len(calls)
            app._render_review()                # an unchanged board renders no second time
            await _settle(app, pilot)
            self.assertEqual(len(calls), before, calls)

    async def test_review_says_rendering_while_the_render_runs(self):
        release = threading.Event()
        arrange_done = []

        def slow(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            if arrange_done:
                release.wait(5)                     # Review's render blocks
            return "RED"
        app = self._app(types.SimpleNamespace(render_preview=slow))
        app.preview.debounce_s = 0.01
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")          # Arrange
                await _settle(app, pilot)
                arrange_done.append(1)
                await pilot.press("enter")          # Review
                await pilot.pause()
                plain = _preview_plain(app, "#rev-preview")
                self.assertIn(wa.PREVIEW_RENDERING_NOTE, plain)
                self.assertNotIn(wa.PREVIEW_FALLBACK_NOTE, plain)
                release.set()
                await _settle(app, pilot)
                self.assertNotIn(wa.PREVIEW_RENDERING_NOTE, _preview_plain(app, "#rev-preview"))
        finally:
            release.set()

    async def test_review_without_renderer_shows_samples_and_note(self):
        app = self._app(None)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            await pilot.press("enter")
            await _settle(app, pilot)
            self.assertIn(wa.PREVIEW_FALLBACK_NOTE, _preview_plain(app, "#rev-preview"))

    async def test_resize_rerenders_at_new_width(self):
        calls = []
        app = self._app(_render_fake(calls))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            first = calls[0]
            await pilot.resize_terminal(140, 40)
            await pilot.pause(0.2)  # the resize settles, then the deferred re-key fires
            await _settle(app, pilot)
            self.assertGreater(calls[-1], first)


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestPreviewEscapes(unittest.TestCase):
    """Renderer output keeps SGR colour and drops OSC, other CSI and control bytes."""

    def test_escape_sequences_are_stripped_except_sgr(self):
        text = wa.WizardApp._preview_text("\x1b]0;title\x07\x1b[2J\x1b[32mok\x1b[0m 🚀 x\x07")
        self.assertEqual(text.plain, "ok 🚀 x")
        # Rich names ANSI colour 32 "color(2)" (green); a styled span must exist.
        self.assertTrue(any("color(2)" in str(span.style) for span in text.spans))
        self.assertNotIn("\x1b", text.plain)
        self.assertNotIn("\x07", text.plain)

    def test_c1_controls_are_stripped(self):
        text = wa.WizardApp._preview_text("a\x9b2Jb\x9d0;t\x07c\x85d\x9fe")
        self.assertEqual(text.plain, "a2Jb0;tcde")


def _edge_app(engine, debounce_s=0.01, deadline_s=2.0):
    app = wa.WizardApp(make_ctx(sl_state="ours", engine=engine))
    app.preview.debounce_s = debounce_s
    app.preview.deadline_s = deadline_s
    return app


def _all_off(app):
    """Move every chip of the Claude board to the tray (the all-segments-off board)."""
    app.board.tray = app.board.tray + [s for line in app.board.lines for s in line]
    app.board.lines = [[], [], []]


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed (run under uv)")
class TestPreviewEdges(unittest.IsolatedAsyncioTestCase):
    """Preview renders: newest wins, deadline fallback, one in flight, debounce, all-off."""

    async def test_unchanged_board_starts_no_second_render(self):
        calls = []
        app = _edge_app(_render_fake(calls))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            await pilot.press("r")              # reset to the defaults this board already has
            await _settle(app, pilot)
            self.assertEqual(len(calls), 1)

    async def test_newest_board_wins_over_a_blocked_first_render(self):
        release = threading.Event()
        calls = []

        def fake(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            calls.append(segments)
            if len(calls) == 1:
                release.wait(5)
                return "FIRST"
            return "SECOND"
        app = _edge_app(types.SimpleNamespace(render_preview=fake))
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")      # first render blocks
                await pilot.pause()
                await pilot.press("space")      # a board change while it is blocked
                await pilot.pause()
                release.set()
                await _settle(app, pilot)
                self.assertIn("SECOND", _preview_plain(app))
                self.assertNotIn("FIRST", _preview_plain(app))
        finally:
            release.set()

    async def test_deadline_shows_fallback_and_late_result_does_not_replace_it(self):
        release = threading.Event()

        def fake(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            release.wait(5)
            return "LATE"
        app = _edge_app(types.SimpleNamespace(render_preview=fake), deadline_s=0.05)
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")
                await pilot.pause(0.2)          # the 2 s deadline, shortened to 0.05 s
                self.assertIn(wa.PREVIEW_FALLBACK_NOTE, _preview_plain(app))
                release.set()
                await _settle(app, pilot)
                self.assertIn(wa.PREVIEW_FALLBACK_NOTE, _preview_plain(app))
                self.assertNotIn("LATE", _preview_plain(app))
        finally:
            release.set()

    async def test_three_quick_changes_debounce_to_one_render(self):
        import asyncio

        calls = []
        rendered = threading.Event()
        renderer = _render_fake(calls)

        def fake(segments, layout=None, cols=None):
            result = renderer.render_preview(segments, layout=layout, cols=cols)
            rendered.set()
            return result

        app = _edge_app(types.SimpleNamespace(render_preview=fake), debounce_s=0.2)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            self.assertTrue(await asyncio.to_thread(rendered.wait, 5))
            await _settle(app, pilot)
            before = len(calls)
            rendered.clear()
            seq = app.preview.seq
            for _ in range(3):
                app._toggle_chip()
                app._schedule_preview()
            self.assertEqual(app.preview.seq - seq, 3)
            window_closed = asyncio.Event()
            app.set_timer(2 * app.preview.debounce_s, window_closed.set)
            self.assertTrue(await asyncio.to_thread(rendered.wait, 5))
            await asyncio.wait_for(window_closed.wait(), 5)
            await _settle(app, pilot)
            self.assertEqual(len(calls) - before, 1)

    async def test_all_segments_off_shows_note_and_calls_no_engine(self):
        calls = []
        app = _edge_app(_render_fake(calls))
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await _settle(app, pilot)
            before = len(calls)
            _all_off(app)
            app._schedule_preview()
            await _settle(app, pilot)
            self.assertIn("(all segments off)", _preview_plain(app))
            self.assertEqual(len(calls), before)

    async def test_stale_render_never_overwrites_all_off_text(self):
        release = threading.Event()

        def fake(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            release.wait(5)
            return "FIRST"
        app = _edge_app(types.SimpleNamespace(render_preview=fake))
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")      # the render blocks
                await pilot.pause()
                _all_off(app)
                app._schedule_preview()
                await pilot.pause()
                release.set()
                await _settle(app, pilot)
                self.assertIn("(all segments off)", _preview_plain(app))
                self.assertNotIn("FIRST", _preview_plain(app))
        finally:
            release.set()

    async def test_queued_render_gets_its_own_deadline(self):
        release = threading.Event()

        def fake(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            release.wait(5)
            return "FIRST"
        app = _edge_app(types.SimpleNamespace(render_preview=fake), deadline_s=0.05)
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")      # blocked
                await pilot.pause()
                await pilot.press("space")      # queued behind the stuck render
                await pilot.pause(0.2)
                self.assertIn(wa.PREVIEW_FALLBACK_NOTE, _preview_plain(app))
                self.assertNotIn("FIRST", _preview_plain(app))
        finally:
            release.set()

    async def test_at_most_one_render_in_flight(self):
        lock = threading.Lock()
        state = {"now": 0, "max": 0, "calls": 0}
        release = threading.Event()

        def fake(segments, layout=None, cols=None):  # pylint: disable=unused-argument
            with lock:
                state["now"] += 1
                state["max"] = max(state["max"], state["now"])
                state["calls"] += 1
                first = state["calls"] == 1
            try:
                if first:
                    release.wait(5)
                return "OK"
            finally:
                with lock:
                    state["now"] -= 1
        app = _edge_app(types.SimpleNamespace(render_preview=fake))
        try:
            async with app.run_test() as pilot:
                await pilot.pause()
                await pilot.press("enter")      # blocked
                await pilot.pause()
                await pilot.press("space")      # two board changes while it is blocked
                await pilot.press("space")
                await pilot.pause()
                self.assertEqual(state["calls"], 1)
                release.set()
                await _settle(app, pilot)
                self.assertEqual(state["calls"], 2)
                self.assertEqual(state["max"], 1)
        finally:
            release.set()


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
