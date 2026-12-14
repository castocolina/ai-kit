"""PTY end-to-end tests for the 4-step install wizard (Choose→Arrange→Review→Done).

These tests spawn ``setup.py`` via ``uv run --script`` — the canonical
invocation — so that ``textual`` resolves (8.2.7, cache is warm) and
``ensure_rich_runtime`` exits cleanly as a no-op, isolating exactly the
fail-closed / interactive-terminal behaviour being exercised.

Scenarios:
  TestPhase1E2E.test_no_tty_exits_nonzero_with_reason         — fail-closed: no tty
  TestPhase1E2E.test_interactive_under_pty_runs_to_completion — Choose screen renders + abort
  TestPhase2E2E.test_pick_skill_and_confirm_copies_dist_skill — full flow: dist copied
  TestPhase3E2E.test_arrange_confirm_skips_statusline_when_not_adopted — adopt=n path
  TestPhase3E2E.test_reconfigure_preloads_saved_arrangement   — reconfigure pre-loads state
  TestCurlBashE2E.test_piped_stdin_wizard_still_driven_via_dev_tty — curl|bash /dev/tty path

The uv-guard re-exec scenario is fully covered by unit tests in ``TestUvBootstrap``
in ``test_setup.py`` and is not duplicated here.
"""

import contextlib
import fcntl
import hashlib
import importlib.util
import json
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
import tty
import unittest

# A roomy PTY window so the full Arrange board (3 lane panels + focused-chip +
# OFF tray + live preview) and the five hook rows with their descriptions render
# without being clipped off a short screen.
# Also needs to fit the whole Choose-screen skills picksbox (grows by ~2-3
# rows per installed skill, plus the "N of M components selected" footer
# below it) — 50 stopped being enough at 13 installed skills (usage-metrics),
# and 100 stopped being enough at 25 (the v1.3 skill set), so size with headroom.
_PTY_ROWS = 160
_PTY_COLS = 120

# Absolute path to the wizard so the tests work from any cwd.
SETUP = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tools", "setup.py"))

# Repo root: one level above tests/
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Prefer the uv on PATH; fall back to the standard astral install location.
_UV_WHICH = shutil.which("uv") or os.path.expanduser("~/.local/bin/uv")

# A known skill copied from dist on a fresh all-ON install.
_KNOWN_SKILL = "ai-kit-spec-review-fixer"


def _fake_npx_path(base):
    """Put an offline dist copier first on PATH."""
    bindir = os.path.join(base, "bin")
    os.makedirs(bindir, exist_ok=True)
    npx = os.path.join(bindir, "npx")
    with open(npx, "w", encoding="utf-8") as f:
        f.write('''#!/bin/sh
set -eu
src=$4
while [ "$1" != "--skill" ]; do shift; done
shift
mkdir -p "$HOME/.claude/skills"
for name do cp -R "$src/$name" "$HOME/.claude/skills/$name"; done
''')
    os.chmod(npx, 0o755)
    return bindir + os.pathsep + os.environ["PATH"]


def _modern_env(base):
    """Isolate the wizard and replace skills-cli with an offline dist copier."""
    home = os.path.join(base, "home")
    config = os.path.join(base, "claude")
    temp = os.path.join(base, "tmp")
    os.makedirs(home)
    os.makedirs(config)
    os.makedirs(temp)
    return dict(os.environ, HOME=home, TMPDIR=temp, CLAUDE_CONFIG_DIR=config,
                AI_KIT_DIR=_REPO_ROOT, AI_KIT_UV_REEXEC="1", UV_OFFLINE="1",
                AI_KIT_SKILL_HOSTS="claude", PATH=_fake_npx_path(base),
                **_scratch_roots(config))


def _assert_dist_copy(test, config):
    installed = os.path.join(config, "skills", _KNOWN_SKILL)
    source = os.path.join(_REPO_ROOT, "dist", "skills", _KNOWN_SKILL)
    test.assertTrue(os.path.isdir(installed))
    test.assertFalse(os.path.islink(installed))
    for root, dirs, files in os.walk(source):
        relative = os.path.relpath(root, source)
        target = os.path.join(installed, relative)
        test.assertEqual(set(os.listdir(target)), set(dirs + files))
        for name in dirs + files:
            test.assertFalse(os.path.islink(os.path.join(target, name)))
        for name in files:
            test.assertTrue(os.path.isfile(os.path.join(target, name)))
            with open(os.path.join(root, name), "rb") as original, open(
                os.path.join(target, name), "rb"
            ) as copy:
                test.assertEqual(copy.read(), original.read())


def _uv_cmd():
    """Return the uv executable path, skipping the test if uv is not found."""
    if _UV_WHICH and os.path.exists(_UV_WHICH):
        return _UV_WHICH
    raise unittest.SkipTest("uv not found — skipping PTY E2E tests")


def _tmp_config_dir():
    """Create and return a fresh temp dir for CLAUDE_CONFIG_DIR."""
    return tempfile.mkdtemp(prefix="ai-kit-test-")


# This module's children copy os.environ. An unattended executor sets
# AI_KIT_REFUSE_REAL_HOME=1, and several of these spawns keep the real HOME while
# redirecting every host root. The guard would return before the tty behavior
# under test. Drop it in this process only (the runner uses one process per module).
os.environ.pop("AI_KIT_REFUSE_REAL_HOME", None)

# The five host roots every PTY env must point at scratch paths (T-21.1-15):
# without them a wizard commit inheriting the real HOME would rewrite the
# real ~/.cursor/hooks.json (the commit always calls wire_hook_cursor) and
# could touch the real ~/.pi, ~/.config and state dirs.
_HOST_ROOT_KEYS = ("CLAUDE_CONFIG_DIR", "XDG_CONFIG_HOME", "CURSOR_CONFIG_DIR",
                   "PI_CODING_AGENT_DIR", "XDG_STATE_HOME", "OPENCODE_CONFIG_DIR")


def _scratch_roots(config_dir):
    """The four root overrides derived from the test's temp config dir, as an
    explicit-keyword dict for `dict(os.environ, ...)`. CURSOR_CONFIG_DIR and
    PI_CODING_AGENT_DIR point at ABSENT dirs, so the wizard commit prints its
    'skipped ... no cursor dir' line and writes nothing."""
    base = os.path.dirname(config_dir)
    return {
        "XDG_CONFIG_HOME": os.path.join(base, "xdg-config"),
        "CURSOR_CONFIG_DIR": os.path.join(base, "cursor-absent"),
        "PI_CODING_AGENT_DIR": os.path.join(base, "pi-agent-absent"),
        "XDG_STATE_HOME": os.path.join(base, "state"),
        "OPENCODE_CONFIG_DIR": os.path.join(base, "opencode-absent"),
    }


def _env_calls_missing_roots(source):
    """Static AST check over module source: return (lineno, missing_keys) for
    every `dict(os.environ, ...)` call that does not set all five host-root
    overrides. No spawn, no subprocess."""
    import ast
    bad = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name) and node.func.id == "dict"
                and node.args
                and isinstance(node.args[0], ast.Attribute)
                and node.args[0].attr == "environ"):
            continue
        set_keys = {kw.arg for kw in node.keywords if kw.arg}
        # A **_scratch_roots(...) spread satisfies all roots: the helper's
        # return dict is pinned by test_every_pty_env_isolates_host_roots.
        if any(kw.arg is None for kw in node.keywords):
            continue
        missing = [k for k in _HOST_ROOT_KEYS if k not in set_keys]
        if missing:
            bad.append((node.lineno, missing))
    return bad


def warm_setup_env():
    """Build setup.py's ephemeral uv environment once, under a cross-process lock on setup.py.

    Two modules that cold-start `uv run --script tools/setup.py` in the same uv cache at the
    same time race inside uv ("failed to remove directory ... Directory not empty"), which
    fails whichever PTY test lost. The first run after a new checkout path hits it; once the
    environment exists, later runs only read it. Both PTY modules call this from setUpModule.
    """
    uv = _uv_cmd()
    config_dir = _tmp_config_dir()
    try:
        env = dict(
            os.environ, AI_KIT_UV_REEXEC="1", CLAUDE_CONFIG_DIR=config_dir,
            **_scratch_roots(config_dir),
        )
        with open(SETUP, "rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            subprocess.run(
                [uv, "run", "--script", SETUP, "--help"], env=env, stdin=subprocess.DEVNULL,
                capture_output=True, timeout=600, check=False,
            )
    finally:
        shutil.rmtree(config_dir, ignore_errors=True)


def setUpModule():
    warm_setup_env()



# ---------------------------------------------------------------------------
# Shared PTY helpers (seam for both Phase-1 and Phase-2 tests)
# ---------------------------------------------------------------------------

def spawn_pty(args, env):
    """Fork a child process under a PTY, running ``args`` in ``env``.

    Returns ``(pid, master_fd)``.  The child's stdin/stdout/stderr and
    controlling terminal are all the PTY slave by virtue of ``pty.fork()``.

    The caller is responsible for:
      - writing keystrokes to ``master_fd`` (parent side of the PTY),
      - draining output from ``master_fd``,
      - calling ``_close_pty(pid, master_fd)`` when done.

    Uses ``os.execvpe`` in the child so the PATH in ``env`` is honoured.
    On ``execvpe`` failure the child calls ``os._exit(127)`` — bypassing
    atexit handlers — to avoid corrupting the parent's stdio.
    """
    cwd = env["CLAUDE_CONFIG_DIR"]
    pid, master_fd = pty.fork()
    if pid == 0:
        # Child: replace this process image.  contextlib.suppress absorbs the
        # OSError from execvpe on success (never reached) and on the unlikely
        # failure path we fall through to os._exit.
        with contextlib.suppress(OSError):
            os.chdir(cwd)
            os.execvpe(args[0], args, env)
        os._exit(127)
    # Size the PTY before the child queries it (master+slave share the winsize),
    # so Textual lays out at _PTY_ROWS×_PTY_COLS and renders the whole board
    # (3 lane panels + focused-chip + OFF tray + live preview) without clipping.
    with contextlib.suppress(OSError):
        fcntl.ioctl(master_fd, termios.TIOCSWINSZ,
                    struct.pack("HHHH", _PTY_ROWS, _PTY_COLS, 0, 0))
    os.set_blocking(master_fd, False)
    return pid, master_fd


def spawn_pty_piped_stdin(args, env, pipe_data=b"# leftover script bytes\n"):
    """Spawn ``args`` in the exact shape of ``curl … | bash``: the controlling
    terminal is a PTY, but the child's **fd 0 (stdin) is a pipe**, not the PTY.

    ``pty.fork()`` gives the child the PTY slave as fds 0/1/2 *and* as its
    controlling terminal.  We then ``dup2`` a pipe onto fd 0 only, so:
      - ``os.isatty(0)`` is False (stdin is the script pipe, like curl | bash),
      - ``/dev/tty`` still resolves to the PTY (fds 1/2 and the ctty are intact).

    The parent writes ``pipe_data`` then closes the write end (EOF), mimicking
    bash having drained the script before exec.  Keystrokes are driven through
    ``master_fd`` — i.e. only reachable via ``/dev/tty``, never via fd 0 — so a
    wizard that responds to them *proves* it read the controlling terminal.

    Returns ``(pid, master_fd)``.
    """
    cwd = env["CLAUDE_CONFIG_DIR"]
    r, w = os.pipe()
    pid, master_fd = pty.fork()
    if pid == 0:
        os.close(w)
        os.dup2(r, 0)        # stdin ← pipe (NOT the PTY); fds 1/2 stay the PTY
        os.close(r)
        with contextlib.suppress(OSError):
            os.chdir(cwd)
            os.execvpe(args[0], args, env)
        os._exit(127)
    os.close(r)
    # Size the PTY before the child queries it (master+slave share the winsize),
    # so Textual lays out at _PTY_ROWS×_PTY_COLS and renders the whole board.
    with contextlib.suppress(OSError):
        fcntl.ioctl(master_fd, termios.TIOCSWINSZ,
                    struct.pack("HHHH", _PTY_ROWS, _PTY_COLS, 0, 0))
    with contextlib.suppress(OSError):
        os.write(w, pipe_data)
    os.close(w)              # EOF on stdin, as after bash drains the script
    os.set_blocking(master_fd, False)
    return pid, master_fd


def _send_key(fd, key, deadline):
    """Write keystrokes without allowing a full PTY input queue to hang the driver."""
    while key:
        remaining = deadline - time.time()
        if remaining <= 0:
            raise AssertionError("PTY keystroke write timed out")
        _, writable, _ = select.select([], [fd], [], remaining)
        if not writable:
            raise AssertionError("PTY keystroke write timed out")
        try:
            written = os.write(fd, key)
        except BlockingIOError:
            continue
        if not written:
            raise AssertionError("PTY keystroke write made no progress")
        key = key[written:]


def _close_pty(pid, master_fd):
    """Close the PTY and reap its child, terminating the owned process group if needed."""
    with contextlib.suppress(OSError):
        os.close(master_fd)
    for sig in (None, signal.SIGTERM, signal.SIGKILL):
        if sig is not None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(pid, sig)
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            try:
                waited, status = os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                return None
            if waited:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(pid, signal.SIGKILL)
                return os.waitstatus_to_exitcode(status)
            time.sleep(0.01)
    raise AssertionError(f"PTY child {pid} did not exit after SIGKILL")


def drive_until(master_fd, marker, deadline, captured=None):
    """Poll ``master_fd`` for ``marker`` (bytes), reading until found or ``deadline``.

    ``marker``   — bytes substring to search for in the accumulated output.
    ``deadline`` — absolute epoch time (``time.time() + timeout_secs``).
    ``captured`` — if a ``list`` is provided, all chunks are appended to it
                   so the caller can inspect the full output on failure.

    Returns the accumulated bytes up to and including the chunk that
    contained the marker.  Raises ``AssertionError`` (with the raw output
    decoded) when the deadline expires without finding the marker.

    Tolerates ``OSError``/``ValueError`` from ``select`` when the slave fd
    is closed at child exit.
    """
    chunks: list[bytes] = []
    while time.time() < deadline:
        remaining = max(0.05, deadline - time.time())
        try:
            rlist, _, _ = select.select([master_fd], [], [], min(remaining, 0.5))
        except (OSError, ValueError):
            break
        if not rlist:
            continue
        try:
            data = os.read(master_fd, 4096)
        except BlockingIOError:
            continue
        except OSError:
            break
        if not data:
            break
        chunks.append(data)
        if captured is not None:
            captured.append(data)
        so_far = b"".join(chunks)
        if marker in so_far:
            return so_far
    # Deadline expired without finding the marker.
    so_far = b"".join(chunks)
    decoded = so_far.decode("utf-8", errors="replace")
    raise AssertionError(
        f"drive_until: marker {marker!r} not found before deadline.\n"
        f"Captured output ({len(so_far)} bytes):\n{decoded}"
    )


def _drain(fd, deadline):
    """Read all available bytes from ``fd`` until EOF or ``deadline`` (epoch secs).

    Loops ``select.select`` with a short timeout, reading each ready chunk.
    Tolerates ``OSError`` (slave closed at child exit) and treats it as EOF.
    Returns the accumulated bytes.
    """
    chunks = []
    while time.time() < deadline:
        remaining = max(0.05, deadline - time.time())
        try:
            rlist, _, _ = select.select([fd], [], [], min(remaining, 1.0))
        except (OSError, ValueError):
            break
        if not rlist:
            continue
        try:
            data = os.read(fd, 4096)
        except BlockingIOError:
            continue
        except OSError:
            break
        if not data:
            break
        chunks.append(data)
    return b"".join(chunks)


def _settle(fd, deadline, quiet=0.3):
    """Read ``fd`` until it has been quiet for ``quiet`` seconds, EOF, or ``deadline`` (epoch
    secs); the bytes read. A frame still flushing keeps it reading, so a key sent next lands on
    a finished render; it never waits longer than the fixed drain it replaces."""
    chunks = []
    while time.time() < deadline:
        try:
            rlist, _, _ = select.select([fd], [], [], min(quiet, max(0.0, deadline - time.time())))
        except (OSError, ValueError):
            break
        if not rlist:
            break
        try:
            data = os.read(fd, 4096)
        except BlockingIOError:
            continue
        except OSError:
            break
        if not data:
            break
        chunks.append(data)
    return b"".join(chunks)


def _drain_until(fd, done, deadline):
    """Read ``fd`` (so the child never blocks on a full PTY) until ``done()`` holds; raise
    ``AssertionError`` at ``deadline`` (epoch secs). The bytes read."""
    chunks = []
    while not done():
        if time.time() >= deadline:
            raise AssertionError("_drain_until: the condition never held before the deadline")
        chunks.append(_settle(fd, min(deadline, time.time() + 0.1), quiet=0.05))
    return b"".join(chunks)


def _to_last_choose_card(master_fd, captured, deadline):
    """From Choose's first kind card, press Enter until the last card shows. Choose has one
    card per component kind; the header reads "Step i of N" with N = cards + Arrange + Review
    (a host is detected in every caller), so the walk needs no list of kinds."""
    captured.append(_settle(master_fd, min(deadline, time.time() + 1.0)))
    counts = re.findall(rb"Step 1 of (\d+)", b"".join(captured))
    if not counts:
        raise AssertionError("Choose: no 'Step 1 of N' header in the captured output")
    total = int(counts[-1])                 # the newest paint (housekeeping can change N)
    for step in range(2, total - 1):        # the last card is step N - 2
        with contextlib.suppress(OSError):
            _send_key(master_fd, b"\r", deadline)
        drive_until(master_fd, f"Step {step} of {total}".encode(), deadline, captured=captured)
        captured.append(_settle(master_fd, min(deadline, time.time() + 1.0)))


class TestPtyHarness(unittest.TestCase):
    def test_full_input_queue_and_hung_child_are_bounded(self):
        master, slave = pty.openpty()
        tty.setraw(slave)
        os.set_blocking(master, False)
        try:
            with self.assertRaisesRegex(AssertionError, "write timed out"):
                _send_key(master, b"x" * 1_000_000, time.time() + 0.1)
        finally:
            os.close(master)
            os.close(slave)

        pid, master = pty.fork()
        if pid == 0:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            signal.signal(signal.SIGHUP, signal.SIG_IGN)
            os.write(1, b"ready")
            while True:
                signal.pause()
        try:
            drive_until(master, b"ready", time.time() + 5)
        finally:
            status = _close_pty(pid, master)
        self.assertEqual(status, -signal.SIGKILL)
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)


class TestPhase1E2E(unittest.TestCase):
    """End-to-end smoke tests for Phase-1 wizard behaviour under real process spawning."""

    def setUp(self):
        self._tmpdirs = []

    def tearDown(self):
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def _mk_config_dir(self):
        d = _tmp_config_dir()
        self._tmpdirs.append(d)
        return d

    # ------------------------------------------------------------------
    # C.2 #4 — fail-closed: no tty → exit non-zero + "terminal" message
    # ------------------------------------------------------------------

    def test_no_tty_exits_nonzero_with_reason(self):
        """Wizard exits non-zero and prints a 'terminal' message when no tty is available.

        ``start_new_session=True`` calls ``setsid()``, detaching the controlling
        terminal so ``open('/dev/tty')`` fails.  stdin/stdout/stderr are pipes,
        so the std-stream fallback also sees non-ttys.  ``open_tty()`` returns
        None → ``require_tty`` exits 2 with a human-readable message.

        Spawned via ``uv run --script`` so ``textual`` resolves and
        ``ensure_rich_runtime`` is a clean no-op, keeping the fail-closed
        assertion squarely about the tty check.
        """
        uv = _uv_cmd()
        config_dir = self._mk_config_dir()
        env = dict(os.environ, CLAUDE_CONFIG_DIR=config_dir,
                   **_scratch_roots(config_dir))
        result = subprocess.run(
            [uv, "run", "--script", SETUP, "install"],
            env=env,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.assertNotEqual(result.returncode, 0,
                            msg="expected non-zero exit when no tty is available")
        combined = (result.stderr + result.stdout).lower()
        self.assertIn("terminal", combined,
                      msg=f"expected 'terminal' in output; got stderr={result.stderr!r}")

    # ------------------------------------------------------------------
    # C.2 #3 — interactive: wizard runs to completion under a real PTY
    # ------------------------------------------------------------------

    def test_interactive_under_pty_runs_to_completion(self):
        """Wizard runs end-to-end and produces output when stdin/stdout are a real PTY.

        ``pty.fork()`` gives the child process a PTY slave as its controlling
        terminal, satisfying both ``open('/dev/tty')`` (the preferred path in
        ``open_tty``) and the ``sys.stdin.isatty()`` fallback.  ``--dry-run``
        ensures no filesystem mutations; the wizard prints the install summary
        and exits 0.  We assert the drained output is non-empty, proving the
        interactive wizard path ran to completion.

        Uses ``spawn_pty`` + ``drive_until`` shared helpers.  After the picks
        screen is ready (marker: ``◉`` glyph or ``Cancel`` Footer label), we
        send ``q`` to abort; the wizard exits and prints the summary line.
        """
        uv = _uv_cmd()
        config_dir = self._mk_config_dir()
        env = dict(os.environ, CLAUDE_CONFIG_DIR=config_dir,
                   AI_KIT_UV_REEXEC="1", **_scratch_roots(config_dir))
        pid, master_fd = spawn_pty(
            [uv, "run", "--script", SETUP, "--dry-run", "install"],
            env,
        )

        self.addCleanup(_close_pty, pid, master_fd)
        _BOOT_WAIT = 30.0   # generous: uv + textual startup from warm cache ≈ 5-10 s
        _TOTAL_WAIT = 60    # total wall-clock budget for the full run

        startup_output = b""
        all_captured: list[bytes] = []
        try:
            # Wait until the Choose screen is FULLY painted. Panels paint
            # top-to-bottom across frames, so wait for the LAST asserted string —
            # the pick-count line ("components selected"), which renders in the
            # #picksCount widget below the picksbox. Stopping at an earlier marker
            # (◉/ANSI, or even the picksbox border title) can capture an
            # intermediate paint missing the later widgets (flaky).
            boot_deadline = time.time() + _BOOT_WAIT
            try:
                startup_output = drive_until(
                    master_fd, b"components selected", boot_deadline, captured=all_captured
                )
            except AssertionError:
                startup_output = b"".join(all_captured)  # let the assertions report clearly
        except OSError:
            startup_output = b""

        # ── Choose-screen assertions (before any keystrokes) ───────────────
        choose_output = b"".join(all_captured)
        self.assertIn(b"ai-kit install wizard", choose_output,
                      msg="Choose: expected header 'ai-kit install wizard' on first screen")
        self.assertIn(b"Choose skills to install", choose_output,
                      msg="Choose: expected the first kind card's title")
        self.assertIn(b"components selected", choose_output,
                      msg="Choose: expected pick count '... components selected'")
        self.assertNotIn(b"render_time", choose_output,
                         msg="Choose: segment id 'render_time' must not appear on the "
                             "Choose screen (segments only show on the Arrange board)")

        with contextlib.suppress(OSError):
            _send_key(master_fd, b"q", time.time() + 10.0)

        drain_deadline = time.time() + max(10, _TOTAL_WAIT - _BOOT_WAIT)
        tail_output = _drain(master_fd, drain_deadline)

        output = startup_output + tail_output
        self.assertTrue(
            output,
            msg="wizard produced no output under PTY — the interactive path did not run",
        )
        decoded = output.decode("utf-8", errors="replace")
        self.assertIn("summary:", decoded.lower(),
                      msg=f"expected install summary in output; got {decoded!r}")
        # ── Abort: q at Choose must leave the config dir clean ───────────────
        self.assertFalse(
            os.path.isdir(os.path.join(config_dir, "skills")),
            msg=f"Expected no skills/ dir after abort (q at Choose), "
                f"but it exists under {config_dir!r}",
        )


# ---------------------------------------------------------------------------
# Phase-2 E2E: confirm → assert dist copies and legacy replacement
# ---------------------------------------------------------------------------

class TestPhase2E2E(unittest.TestCase):
    """Drive full confirms for modern dist copies and legacy replacement."""

    def setUp(self):
        self._tmpdirs: list[str] = []

    def tearDown(self):
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def _mk_config_dir(self) -> str:
        d = _tmp_config_dir()
        self._tmpdirs.append(d)
        return d

    def test_replace_gate_backs_up_and_links(self):
        """The housekeeping `replace` gate (D-16): a pre-created real directory
        at a skill link path renders the gate; `y` moves it into the XDG-state
        backups dir and links the repo copy; the `moved` backup line reaches
        the user on the PTY output after the wizard exits. The env sets all
        five scratch host roots (T-21.1-15), so the commit's cursor wiring hits
        the absent scratch CURSOR_CONFIG_DIR and never the real hooks file."""
        uv = _uv_cmd()
        # A private base dir: _scratch_roots() derives the cursor/pi/state
        # roots from dirname(config_dir), so the config dir must NOT sit
        # directly in a shared parent (e.g. /tmp) or every run would share
        # one backups dir.
        base = self._mk_config_dir()
        config_dir = os.path.join(base, "claude")
        os.makedirs(config_dir)
        xdg_config_home = os.path.join(base, "xdg")
        os.makedirs(xdg_config_home)
        self._tmpdirs.append(config_dir)
        self._tmpdirs.append(xdg_config_home)

        # Real content standing at a link path the repo also ships — the gate
        # must list it and default to leaving it alone.
        real_skill = os.path.join(config_dir, "skills", "markdown-to-pdf")
        os.makedirs(real_skill)
        marker = os.path.join(real_skill, "marker.txt")
        with open(marker, "w") as f:
            f.write("user content")

        legacy = os.path.join(base, "legacy")
        os.makedirs(os.path.join(legacy, "tools"))
        for name in os.listdir(os.path.join(_REPO_ROOT, "tools")):
            if name != "dist_manifest.json":
                os.symlink(os.path.join(_REPO_ROOT, "tools", name),
                           os.path.join(legacy, "tools", name))
        for name in ("agents", "commands", "skills", "examples"):
            os.symlink(os.path.join(_REPO_ROOT, name), os.path.join(legacy, name))
        home = os.path.join(base, "home")
        os.makedirs(home)
        env = dict(
            os.environ,
            HOME=home,
            CLAUDE_CONFIG_DIR=config_dir,
            AI_KIT_DIR=legacy,
            AI_KIT_UV_REEXEC="1",
            UV_OFFLINE="1",
            **_scratch_roots(config_dir),
        )
        # Assigned as an item, not a duplicate kwarg: _scratch_roots already
        # sets XDG_CONFIG_HOME, and a literal keyword collision is a TypeError.
        env["XDG_CONFIG_HOME"] = xdg_config_home
        # All five host roots are scratch overrides (T-21.1-15); the cursor,
        # pi and state roots come from _scratch_roots (outside every scanned
        # dir), XDG_CONFIG_HOME is the isolated temp dir set after the spread.
        for key in _HOST_ROOT_KEYS:
            self.assertIn(key, env)
        self.assertEqual(env["XDG_CONFIG_HOME"], xdg_config_home)
        self.assertEqual(env["CURSOR_CONFIG_DIR"],
                         os.path.join(os.path.dirname(config_dir), "cursor-absent"))

        _BOOT_DEADLINE = 45.0
        _STEP_DEADLINE = 120.0
        _DRAIN_DEADLINE = 30.0

        pid, master_fd = spawn_pty(
            [uv, "run", "--script", SETUP, "install"],
            env,
        )

        def press_until(key: bytes, marker: bytes, deadline: float) -> None:
            """Send `key`, wait for `marker`; re-press every few seconds until
            the deadline (a keypress landing mid-render or mid-apply is
            consumed as a no-op, so the wait must retry)."""
            while True:
                with contextlib.suppress(OSError):
                    _send_key(master_fd, key, deadline)
                try:
                    drive_until(master_fd, marker, min(time.time() + 10.0, deadline),
                                captured=captured)
                    return
                except AssertionError:
                    if time.time() >= deadline:
                        raise

        captured: list[bytes] = []
        try:
            # The housekeeping gate renders before the picks are usable.
            drive_until(
                master_fd,
                b"hold a real directory or a foreign link",
                time.time() + _BOOT_DEADLINE,
                captured=captured,
            )
            # y = back up and link the repo copy (the only path that moves data;
            # the decline path is covered by the Textual + unit tests).
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"y", time.time() + 10.0)

            # Gate resolved -> the Choose picks screen becomes usable.
            drive_until(
                master_fd,
                "\u25c9".encode(),
                time.time() + _STEP_DEADLINE,
                captured=captured,
            )
            # the apply worker has replaced the skill, then its render settles
            _drain_until(master_fd, lambda: os.path.islink(real_skill),
                         time.time() + _STEP_DEADLINE)
            _settle(master_fd, time.time() + 2.0)
            # From here the existing pick test's key sequence:
            # Enter per kind card (the last one -> Arrange) -> o (board) ->
            # Enter (Arrange -> Review) -> Enter (commit -> Done) -> Enter (exit).
            _to_last_choose_card(master_fd, captured, time.time() + _STEP_DEADLINE)
            press_until(b"\r", "●off".encode(), time.time() + _STEP_DEADLINE)
            _settle(master_fd, time.time() + 1.0)
            press_until(b"o", b"git_branch", time.time() + _STEP_DEADLINE)
            _settle(master_fd, time.time() + 1.0)
            press_until(b"\r", b"Review & confirm", time.time() + _STEP_DEADLINE)
            press_until(b"\r", b"ai-kit is installed", time.time() + _STEP_DEADLINE)
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)
            tail = _drain(master_fd, time.time() + _DRAIN_DEADLINE)
            captured.append(tail)
        finally:
            _close_pty(pid, master_fd)

        # The accepted replace: the path is now a repo symlink.
        self.assertTrue(os.path.islink(real_skill),
                        msg=f"{real_skill} must be a repo symlink after `y`")
        self.assertEqual(os.readlink(real_skill),
                         os.path.join(legacy, "skills", "markdown-to-pdf"))
        # The backup holds the original content, under XDG state.
        import glob
        baks = glob.glob(os.path.join(
            os.path.dirname(config_dir), "state", "ai-kit", "backups",
            "claude", "markdown-to-pdf.bak-*"))
        self.assertEqual(len(baks), 1)
        self.assertTrue(os.path.isfile(
            os.path.join(baks[0], "markdown-to-pdf", "marker.txt")))
        # The housekeeping log reached the user AFTER the wizard exited.
        output = b"".join(captured).decode("utf-8", errors="replace")
        self.assertIn("moved ", output)
        self.assertIn("markdown-to-pdf.bak-", output)
        self.assertFalse(os.path.exists(
            os.path.join(config_dir, "cursor-absent")),
            msg="the scratch CURSOR_CONFIG_DIR must never be created")

    def test_pick_skill_and_confirm_copies_dist_skill(self):
        """Fresh install: accept all-ON defaults → confirm → dist skill copied.

        The picks default to all-ON on a first run.  The confirm path in the
        re-ported single-WizardApp flow is:
        Enter per Choose kind card (the last → Arrange, band shown) → o (band on, board shows)
        → Enter (Arrange → Review) → Enter (Review → commit → Done) → Enter
        (Done → exit; setup applies the selection).  We then assert that at least
        one known skill matches dist under the temp CLAUDE_CONFIG_DIR/skills.
        """
        uv = _uv_cmd()
        env = _modern_env(self._mk_config_dir())
        config_dir = env["CLAUDE_CONFIG_DIR"]

        _BOOT_DEADLINE = 45.0   # generous: uv + textual init from warm cache
        _SUMMARY_DEADLINE = 120.0  # widened from 30.0 (RESEARCH.md Pitfall 2: this
        # container's CPU throughput is measurably slower than the host's — the
        # live-reproduced full-suite time here was 75-135s vs. 11.5s on host).
        # Note: the ORIGINAL failure this constant was widened for turned out to
        # have a second, independent cause beyond raw CPU slowness — a real bug
        # in tools/setup.py's _make_wizard_commit (fixed separately this same
        # session: a bundled example segment toggled ON for the first time must
        # be installed to disk before the self-validating doctor call runs, or
        # the doctor rejects it as an unknown [[line]] segment). That bug was
        # masked on dev machines with a pre-existing ~/.config/ai-kit/segments/
        # entry and only surfaced in a genuinely clean container. This deadline
        # widening is kept regardless, as a real, independently-verified margin
        # for genuine container slowness; drive_until polls via select() rather
        # than sleeping, so a wider ceiling costs nothing on a fast host.
        _DRAIN_DEADLINE = 30.0

        # Markers chosen from static text the re-ported app DEFINITELY renders:
        #   Choose screen → ◉ (UTF-8 bytes) — the glyph prepended to every enabled pick
        #   Arrange band  → "●off" — the unset-state band toggle (Claude's pane)
        #   Arrange board → "git_branch" — a default-ON segment chip in Line 1
        #   Review screen → "Review & confirm" — the step title
        #   Done screen   → "ai-kit is installed" — the step title
        _PICKS_MARKER = "◉".encode()         # b'\xe2\x97\x89'

        pid, master_fd = spawn_pty(
            [uv, "run", "--script", SETUP, "install"],
            env,
        )

        captured: list[bytes] = []
        try:
            # ── Step 1: wait for the picks screen ────────────────────────────
            drive_until(
                master_fd,
                _PICKS_MARKER,
                time.time() + _BOOT_DEADLINE,
                captured=captured,
            )

            # Choose shows one kind card per screen: Enter walks to the last card (hooks) so
            # its rows render and the capture below can check them. The walk keeps selection.
            _to_last_choose_card(master_fd, captured, time.time() + _SUMMARY_DEADLINE)

            # ── Step 2: Enter → last Choose card → Arrange (band shown) ──────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)

            # ── Step 2b: wait for the Claude band (its off toggle) ───────────
            drive_until(
                master_fd,
                "●off".encode(),
                time.time() + _SUMMARY_DEADLINE,
                captured=captured,
            )

            # ── Step 2c: settle before the band toggle ───────────────────────
            _settle(master_fd, time.time() + 1.0)

            # ── Step 2d: press o — turn the status line on so the board renders ──
            # (The board is shown either way; this test asserts the on state.)
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"o", time.time() + 10.0)

            # ── Step 2e: wait for the board (a default-ON segment chip) ──────
            drive_until(
                master_fd,
                b"git_branch",
                time.time() + _SUMMARY_DEADLINE,
                captured=captured,
            )

            # ── Step 3: Enter → Arrange → Review ─────────────────────────────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)
            drive_until(
                master_fd,
                b"Review & confirm",
                time.time() + _SUMMARY_DEADLINE,
                captured=captured,
            )

            # ── Step 4: Enter → Review commits (net change) → Done ───────────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)
            drive_until(
                master_fd,
                b"ai-kit is installed",
                time.time() + _SUMMARY_DEADLINE,
                captured=captured,
            )

            # ── Step 5: Enter → Done exits; setup applies the selection ──────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)

            # ── Step 6: drain to completion ──────────────────────────────────
            tail = _drain(master_fd, time.time() + _DRAIN_DEADLINE)
            captured.append(tail)

        finally:
            _close_pty(pid, master_fd)

        # ── Assert screen content from the captured output ───────────────────
        skills_dir = os.path.join(config_dir, "skills")
        all_output = b"".join(captured).decode("utf-8", errors="replace")

        # Choose screen
        self.assertIn("ai-kit install wizard", all_output,
                      msg="Choose: expected header 'ai-kit install wizard' in output")
        self.assertIn("skills ", all_output,
                      msg="Choose: expected the 'skills N/M' tab")
        self.assertIn("hooks ", all_output,
                      msg="Choose: expected the 'hooks N/M' tab")
        hook_ids = ("session-briefing", "tool-advisor", "tool-reminder",
                    "decision-probe", "precompact", "session-wake", "wake-capture")
        # Match only the HOOKS rows (a bullet, then the id): a bare substring also matches the
        # skill row `ai-kit-session-wake` that the skills list renders earlier (26-10).
        plain = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", all_output)
        positions = [
            next((m.start() for m in re.finditer(r"[\u25c9\u25ef]\s+" + re.escape(hook_id) + r"\s",
                                                  plain)), -1)
            for hook_id in hook_ids
        ]
        self.assertTrue(all(position >= 0 for position in positions),
                        msg=f"Choose: missing hook row in {hook_ids!r}: {positions!r}")
        self.assertEqual(positions, sorted(positions),
                         msg=f"Choose: hook rows are out of registry order: {positions!r}")
        for description in ("SessionStart briefing names", "PreToolUse advisor:",
                            "After grep/cat/sed/find", "Reports available decisions-classifier",
                            "PreCompact pre-summary",
                            "Opt-in StopFailure wake refresh only updates an existing, "
                            "separately enrolled",
                            "Optional one-shot structural rate-limit capture; off by default."):
            self.assertIn(description, all_output,
                          msg=f"Choose: missing hook description {description!r}")
        # Arrange board border titles
        self.assertIn("Line 1", all_output,
                      msg="Arrange: expected lane border title 'Line 1'")
        self.assertIn("Line 2", all_output,
                      msg="Arrange: expected lane border title 'Line 2'")
        self.assertIn("Line 3", all_output,
                      msg="Arrange: expected lane border title 'Line 3'")
        self.assertIn("preview — ", all_output,
                      msg="Arrange: expected preview panel")
        # Review screen
        self.assertIn("components to install", all_output,
                      msg="Review: expected 'components to install' panel")
        self.assertIn("status line", all_output,
                      msg="Review: expected 'status line' panel")
        self.assertIn("Install ai-kit", all_output,
                      msg="Review: expected confirm button 'Install ai-kit'")
        # Done screen
        self.assertIn("next", all_output,
                      msg="Done: expected 'next' panel")

        self.assertTrue(
            os.path.isdir(skills_dir),
            msg=(
                f"Expected <cfg>/skills/ to be created after confirm, "
                f"but it does not exist.\n"
                f"config_dir={config_dir}\n"
                f"Captured output:\n{all_output}"
            ),
        )

        _assert_dist_copy(self, config_dir)


# ---------------------------------------------------------------------------
# Phase-3 E2E: arrange layout → confirm → TOML reflects + doctor passes;
# reconfigure pre-loads saved arrangement (Addendum C #1 complete + #2)
# ---------------------------------------------------------------------------

class TestPhase3E2E(unittest.TestCase):
    """Drive the Textual wizard through the 4-step flow (Choose→Arrange→Review→Done)
    with an emphasis on the status-line adoption gate and reconfigure pre-loading.

    Scenario 1 — not-adopted + confirm (Choose→Arrange via gate→Review→Done):
      1. Spawn ``setup.py install`` under a PTY with temp dirs for both
         CLAUDE_CONFIG_DIR (skill copies land there) and XDG_CONFIG_HOME (config_toml
         lands at ``$XDG_CONFIG_HOME/ai-kit/claude-statusline.toml``).
      2. Drive: Choose screen (◉ marker) → Enter per kind card (advance to Arrange) → gate
         "●off" band appears (state=unset) → Enter leaves it off (adopt=False)
         → the segment board is SKIPPED and Review shows directly
         ("Review & confirm") → Enter (Review→Done) → "ai-kit is installed" →
         Enter (Done exits).
      3. Assert NO claude-statusline.toml written (adopt=False skips status-line persist)
         and settings.json has NO statusLine key; skill copies ARE created.

    Scenario 2 — reconfigure pre-loads saved arrangement:
      Pre-seed config_toml with a known non-default layout (path=false / OFF).
      Spawn ``setup.py reconfigure``, drive to the Arrange board, and assert the
      saved arrangement was pre-loaded (path's preview sample '~/proj' is absent
      because path is in the tray, not the default ON position).
      Abort cleanly with ``q``.
    """

    # ------------------------------------------------------------------
    # Timing budgets (generous — Textual init can be slow on CI)
    # ------------------------------------------------------------------
    _BOOT_DEADLINE = 45.0    # wait for the picks screen
    _BOARD_DEADLINE = 20.0   # wait for board after tab
    _TRAY_DEADLINE = 10.0    # wait for OFF-TRAY after space
    _SUMMARY_DEADLINE = 20.0 # wait for SummaryScreen after enter
    _DRAIN_DEADLINE = 30.0   # drain to completion

    def setUp(self) -> None:
        self._tmpdirs: list[str] = []

    def tearDown(self) -> None:
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def _mk_temp_dir(self) -> str:
        d = tempfile.mkdtemp(prefix="ai-kit-p3-")
        self._tmpdirs.append(d)
        return d

    def _base_env(self, claude_dir: str, xdg_config_home: str) -> dict:
        """Build a minimal env with temp dirs, AI_KIT_UV_REEXEC bypass, and
        AI_KIT_DIR pointing at the repo root so enumerate_entries finds skills/."""
        env = dict(
            os.environ,
            CLAUDE_CONFIG_DIR=claude_dir,
            AI_KIT_DIR=_REPO_ROOT,
            AI_KIT_UV_REEXEC="1",
            **_scratch_roots(claude_dir),
        )
        # Assigned as an item, not a duplicate kwarg: _scratch_roots already
        # sets XDG_CONFIG_HOME, and a literal keyword collision is a TypeError.
        env["XDG_CONFIG_HOME"] = xdg_config_home
        return env

    def _config_toml_path(self, xdg_config_home: str) -> str:
        """Compute the config_toml path given XDG_CONFIG_HOME.

        Mirrors ``resolve_paths``: config_toml = XDG_CONFIG_HOME/ai-kit/claude-statusline.toml.
        """
        return os.path.join(xdg_config_home, "ai-kit", "claude-statusline.toml")

    def _seed_config_toml(self, config_toml: str, content: str) -> None:
        """Write ``content`` to ``config_toml``, creating parent dirs."""
        os.makedirs(os.path.dirname(config_toml), exist_ok=True)
        with open(config_toml, "w", encoding="utf-8") as f:
            f.write(content)

    def _run_doctor_check(self, config_toml: str) -> int:
        """Run ``statusline-doctor.py --check <FILE>`` and return the exit code."""
        doctor = os.path.join(_REPO_ROOT, "tools", "statusline-doctor.py")
        result = subprocess.run(
            [sys.executable, "-S", doctor, "--check", config_toml],
            capture_output=True,
            timeout=20,
        )
        return result.returncode

    # ------------------------------------------------------------------
    # Scenario 1
    # ------------------------------------------------------------------

    def test_arrange_confirm_skips_statusline_when_not_adopted(self):
        """n on adoption gate + confirm on a FRESH install (status line "unset")
        → status-line persistence is SKIPPED end-to-end.

        The install flow routes status-line writes through persist_statusline
        gated on the wizard's ``adopt`` decision. Declining the adoption gate
        (``n``) sets adopt False, skips the segment board entirely, and confirms
        WITHOUT adopting: NO claude-statusline.toml is written and settings.json's
        statusLine is left untouched — proving the non-adopting path's wiring
        through a real PTY (skill copies are still created independently)."""
        uv = _uv_cmd()
        env = _modern_env(self._mk_temp_dir())
        claude_dir = env["CLAUDE_CONFIG_DIR"]
        xdg_home = env["XDG_CONFIG_HOME"]
        config_toml = self._config_toml_path(xdg_home)

        pid, master_fd = spawn_pty(
            [uv, "run", "--script", SETUP, "install"],
            env,
        )
        captured: list[bytes] = []
        try:
            # ── Step 1: wait for the picks screen ────────────────────────────
            drive_until(
                master_fd,
                "◉".encode(),
                time.time() + self._BOOT_DEADLINE,
                captured=captured,
            )

            # ── Step 2: Enter per kind card; the last card's Enter → Arrange ──
            # Tab is a no-op on Choose in the re-ported flow; Enter advances.
            _to_last_choose_card(master_fd, captured, time.time() + self._BOARD_DEADLINE)
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)

            # ── Step 2b: wait for the Claude band ────────────────────────────
            # State is "unset" on a fresh install → the band's toggle reads "●off".
            drive_until(
                master_fd,
                "●off".encode(),
                time.time() + self._BOARD_DEADLINE,
                captured=captured,
            )

            # ── Step 2c: settle before moving on ─────────────────────────────
            _settle(master_fd, time.time() + 1.0)

            # ── Step 2d: Enter — leave the band off (state["adopt"] stays False) ─
            # An off host writes nothing for its status line; Enter moves on to Review.
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)

            # ── Step 3: Enter from the pane lands on Review ──────────────────
            drive_until(
                master_fd,
                b"Review & confirm",
                time.time() + self._SUMMARY_DEADLINE,
                captured=captured,
            )

            # ── Step 5: Enter → Review commits → Done ────────────────────────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)
            drive_until(
                master_fd,
                b"ai-kit is installed",
                time.time() + self._SUMMARY_DEADLINE,
                captured=captured,
            )

            # ── Step 6: Enter → Done exits; setup applies the selection ──────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)

            # ── Step 7: drain to completion ───────────────────────────────────
            tail = _drain(master_fd, time.time() + self._DRAIN_DEADLINE)
            captured.append(tail)

        finally:
            _close_pty(pid, master_fd)

        all_output = b"".join(captured).decode("utf-8", errors="replace")

        # ── Assert 1: NO claude-statusline.toml was written (adopt=False no-op) ──────
        self.assertFalse(
            os.path.isfile(config_toml),
            msg=(
                f"Expected NO config_toml at {config_toml!r} after a non-adopting "
                f"confirm (status line was unset, adopt defaults False), but the "
                f"file exists.\nXDG_CONFIG_HOME={xdg_home}\n"
                f"Captured output:\n{all_output}"
            ),
        )

        # ── Assert 2: settings.json statusLine left untouched ────────────────
        settings = os.path.join(claude_dir, "settings.json")
        if os.path.isfile(settings):
            with open(settings, encoding="utf-8") as f:
                data = json.load(f)
            self.assertNotIn(
                "statusLine", data,
                msg=(
                    "Expected settings.json to have NO statusLine after a "
                    f"non-adopting confirm, but it does.\nsettings={settings}\n"
                    f"Captured output:\n{all_output}"
                ),
            )

        # Skills are copied independently of the status-line adoption decision.
        _assert_dist_copy(self, claude_dir)

    def test_fresh_confirm_refuses_foreign_skill(self):
        """A selected foreign skill blocks modern sync without being overwritten."""
        env = _modern_env(self._mk_temp_dir())
        config = env["CLAUDE_CONFIG_DIR"]
        foreign = os.path.join(config, "skills", "markdown-to-pdf")
        os.makedirs(foreign)
        marker = os.path.join(foreign, "marker.txt")
        with open(marker, "w", encoding="utf-8") as f:
            f.write("user content")

        pid, master_fd = spawn_pty([_uv_cmd(), "run", "--script", SETUP, "install"], env)
        captured: list[bytes] = []
        try:
            drive_until(master_fd, "◉".encode(), time.time() + self._BOOT_DEADLINE,
                        captured=captured)
            _to_last_choose_card(master_fd, captured, time.time() + self._BOARD_DEADLINE)
            _send_key(master_fd, b"\r", time.time() + 10.0)
            drive_until(master_fd, "●off".encode(), time.time() + self._BOARD_DEADLINE,
                        captured=captured)
            _settle(master_fd, time.time() + 1.0)
            _send_key(master_fd, b"\r", time.time() + 10.0)
            drive_until(master_fd, b"Review & confirm", time.time() + self._SUMMARY_DEADLINE,
                        captured=captured)
            _send_key(master_fd, b"\r", time.time() + 10.0)
            drive_until(master_fd, b"install incomplete", time.time() + self._SUMMARY_DEADLINE,
                        captured=captured)
            _send_key(master_fd, b"\r", time.time() + 10.0)
            captured.append(_drain(master_fd, time.time() + self._DRAIN_DEADLINE))
        finally:
            _close_pty(pid, master_fd)

        with open(marker, encoding="utf-8") as f:
            self.assertEqual(f.read(), "user content")
        self.assertFalse(os.path.islink(foreign))
        self.assertFalse(os.path.exists(os.path.join(config, "skills", _KNOWN_SKILL)))
        self.assertIn("foreign skill blocks sync", b"".join(captured).decode("utf-8", "replace"))

    # ------------------------------------------------------------------
    # Scenario 2
    # ------------------------------------------------------------------

    # The live preview renders the sample directory of the path segment verbatim: the
    # sample lives outside $HOME, so no "~" abbreviation (probed against the real renderer).
    _PATH_SAMPLE = "/home/dev/project"

    def _capture_reconfigure_board(self, seed_toml):
        """Drive ``reconfigure`` to the Arrange board and return the whole terminal capture.

        ``seed_toml`` is the pre-seeded config text, or None to run on the defaults.
        Aborts with ``q`` once the board has rendered.
        """
        uv = _uv_cmd()
        claude_dir = self._mk_temp_dir()
        xdg_home = self._mk_temp_dir()
        config_toml = self._config_toml_path(xdg_home)
        env = self._base_env(claude_dir, xdg_home)

        if seed_toml is not None:
            self._seed_config_toml(config_toml, seed_toml)
            # Verify the doctor accepts the pre-seeded file before we even run.
            pre_check_rc = self._run_doctor_check(config_toml)
            self.assertEqual(
                pre_check_rc, 0,
                msg=f"Pre-seeded config_toml is not valid; doctor check returned {pre_check_rc}",
            )

        pid, master_fd = spawn_pty(
            [uv, "run", "--script", SETUP, "reconfigure"],
            env,
        )
        captured: list[bytes] = []
        try:
            # ── Step 1: wait for the picks screen ────────────────────────────
            drive_until(
                master_fd,
                "◉".encode(),
                time.time() + self._BOOT_DEADLINE,
                captured=captured,
            )

            # ── Step 2: Enter per kind card; the last card's Enter → Arrange ──
            # Tab is a no-op on Choose in the re-ported flow; Enter advances.
            _to_last_choose_card(master_fd, captured, time.time() + self._BOARD_DEADLINE)
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)

            # ── Step 2b: wait for the Claude band ────────────────────────────
            # State is "unset" here (no statusLine command in settings.json),
            # so the band's toggle reads "●off".
            drive_until(
                master_fd,
                "●off".encode(),
                time.time() + self._BOARD_DEADLINE,
                captured=captured,
            )

            # ── Step 2c: settle before the band toggle ───────────────────────
            _settle(master_fd, time.time() + 1.0)

            # ── Step 2d: press o — turn the band on, proceed to the board ────
            # adopt=True; doesn't affect what the board shows — the pre-seeded
            # off arrangement is visible regardless of the toggle.
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"o", time.time() + 10.0)

            # ── Step 3: wait for the board render (a default-ON segment chip) ─
            # path is OFF (pre-seeded), so git_branch is the first Line-1 chip.
            # The preview is rendered asynchronously after the board.
            drive_until(
                master_fd,
                b"git_branch",
                time.time() + self._BOARD_DEADLINE,
                captured=captured,
            )

            if seed_toml is None:
                if self._PATH_SAMPLE.encode() not in b"".join(captured):
                    drive_until(
                        master_fd,
                        self._PATH_SAMPLE.encode(),
                        time.time() + self._BOARD_DEADLINE,
                        captured=captured,
                    )
            else:
                tail_board = _settle(master_fd, time.time() + 3.0)
                if tail_board:
                    captured.append(tail_board)

            # ── Step 4: abort cleanly ─────────────────────────────────────────
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"q", time.time() + 10.0)

            tail = _drain(master_fd, time.time() + 10.0)
            captured.append(tail)

        finally:
            _close_pty(pid, master_fd)

        return b"".join(captured).decode("utf-8", errors="replace")

    def test_reconfigure_preloads_saved_arrangement(self):
        """reconfigure pre-loads the on-disk arrangement into the Arrange board.

        Pre-seeds config_toml with path=false (path toggled OFF).  The board shows
        ``path`` as a chip, but its live-preview text (the sample directory) must be
        ABSENT: path is OFF (in the tray).  The positive control below proves the
        same text does render when path is ON, so this absence check can fail.
        """
        all_output = self._capture_reconfigure_board("[segments]\npath = false\n")

        # The board rendered: the 'path' segment is present in the UI (as a chip).
        self.assertIn(
            "path",
            all_output,
            msg=(
                f"Expected the 'path' segment chip to appear on the Arrange board "
                f"after reconfigure.\nCaptured output:\n{all_output}"
            ),
        )
        self.assertNotIn(
            self._PATH_SAMPLE,
            all_output,
            msg=(
                f"Expected path's preview text {self._PATH_SAMPLE!r} to be ABSENT (path OFF / "
                "in tray) after reconfigure pre-loaded the saved path=false "
                f"arrangement, but it was rendered.\nCaptured output:\n{all_output}"
            ),
        )

    def test_reconfigure_default_board_previews_path(self):
        """Positive control: on the defaults path is ON, so its preview text renders."""
        all_output = self._capture_reconfigure_board(None)
        self.assertIn(
            self._PATH_SAMPLE,
            all_output,
            msg=(
                f"Expected path's preview text {self._PATH_SAMPLE!r} on the default board "
                f"(path is ON by default), but it was not rendered.\nCaptured output:\n{all_output}"
            ),
        )


class TestCurlBashE2E(unittest.TestCase):
    """The ``curl … | bash`` install shape: stdin is the script pipe (not a
    TTY), but a controlling terminal exists via ``/dev/tty``.

    This is the path the PTY suites above do NOT cover — they hand the child a
    real TTY as stdin.  Without ``stdin_on_tty()`` redirecting fd 0 onto
    ``/dev/tty``, Textual (which reads keys from ``sys.__stdin__.fileno()``)
    sees the pipe and the wizard cannot be driven.  Here keystrokes are sent
    only through the PTY master — reachable solely as the controlling terminal
    — so a wizard that renders and responds proves the redirect works.
    """

    def setUp(self):
        self._tmpdirs = []

    def tearDown(self):
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def _mk_config_dir(self):
        d = _tmp_config_dir()
        self._tmpdirs.append(d)
        return d

    def test_piped_stdin_wizard_still_driven_via_dev_tty(self):
        uv = _uv_cmd()
        config_dir = self._mk_config_dir()
        env = dict(
            os.environ,
            CLAUDE_CONFIG_DIR=config_dir,
            AI_KIT_DIR=_REPO_ROOT,
            AI_KIT_UV_REEXEC="1",
            **_scratch_roots(config_dir),
        )

        # stdin = pipe (curl|bash); ctty + stdout/stderr = PTY.
        pid, master_fd = spawn_pty_piped_stdin(
            [uv, "run", "--script", SETUP, "--dry-run", "install"],
            env,
        )

        exit_codes = []
        self.addCleanup(lambda: exit_codes.append(_close_pty(pid, master_fd)))
        _BOOT_WAIT = 30.0
        _TOTAL_WAIT = 60

        startup_output = b""
        try:
            boot_deadline = time.time() + _BOOT_WAIT
            # Picks screen rendering at all means Textual is reading the PTY —
            # impossible unless fd 0 was redirected off the pipe onto /dev/tty.
            _PICKS_MARKERS = (b"\xe2\x97\x89", b"Cancel", b"\x1b[")  # ◉, footer, ANSI
            all_captured: list[bytes] = []
            found = False
            for marker in _PICKS_MARKERS:
                try:
                    startup_output = drive_until(
                        master_fd, marker, boot_deadline, captured=all_captured
                    )
                    found = True
                    break
                except AssertionError:
                    pass
            if not found:
                startup_output = b"".join(all_captured)
        except OSError:
            startup_output = b""

        # Drive a keystroke through the PTY (i.e. via /dev/tty, never via fd 0):
        # 'q' aborts the wizard.  A clean abort exit proves the key was received.
        with contextlib.suppress(OSError):
            _send_key(master_fd, b"q", time.time() + 10.0)

        drain_deadline = time.time() + max(10, _TOTAL_WAIT - _BOOT_WAIT)
        tail_output = _drain(master_fd, drain_deadline)
        self.doCleanups()
        exit_code = exit_codes[0]

        output = startup_output + tail_output
        decoded = output.decode("utf-8", errors="replace")
        # The wizard rendered under piped stdin — only possible via the /dev/tty
        # redirect.  (ANSI escapes / the picks glyph / the summary all qualify.)
        self.assertTrue(
            output,
            msg="wizard produced no output under piped stdin — the /dev/tty "
                "redirect did not take effect",
        )
        self.assertTrue(
            ("\x1b[" in decoded) or ("◉" in decoded) or ("summary:" in decoded.lower()),
            msg=f"wizard did not render a TUI under piped stdin; got {decoded!r}",
        )
        self.assertIn(
            "skills ", decoded,
            msg="curl|bash path: expected Choose-screen tab row 'skills N/M' "
                f"in piped-stdin output; got {decoded!r}",
        )
        # 'q' abort is a clean exit; a hung/failed driver would not exit 0.
        self.assertEqual(
            exit_code, 0,
            msg=f"expected clean abort exit 0 under piped stdin; got {exit_code}, "
                f"output={decoded!r}",
        )


# ---------------------------------------------------------------------------
# Two-host E2E (SPEC R12 / D-22): the real wizard detects BOTH hosts in a
# scratch HOME and walks Choose -> Claude gate+board -> Cursor gate+board ->
# one Review -> per-host Done.
# ---------------------------------------------------------------------------

def _two_host_env(base):
    """Env for a two-host scratch run: every host root (the T-21.1-15 set)
    points inside ``base``, and BOTH host config dirs exist so the wizard
    detects Claude and Cursor (detection is dir-presence, never a binary)."""
    return dict(
        os.environ,
        HOME=base,
        CLAUDE_CONFIG_DIR=os.path.join(base, "claude"),
        XDG_CONFIG_HOME=os.path.join(base, "xdg-config"),
        CURSOR_CONFIG_DIR=os.path.join(base, "cursor"),
        PI_CODING_AGENT_DIR=os.path.join(base, "pi-absent"),
        XDG_STATE_HOME=os.path.join(base, "state"),
        OPENCODE_CONFIG_DIR=os.path.join(base, "opencode-absent"),
        AI_KIT_DIR=_REPO_ROOT,
        AI_KIT_UV_REEXEC="1",
        PATH=_fake_npx_path(base),
        AI_KIT_SKILL_HOSTS="claude",
    )


def _press_until(master_fd, key, marker, deadline, captured):
    """Send ``key``, wait for ``marker``; re-press every few seconds until the
    deadline (a keypress landing mid-render is consumed as a no-op)."""
    while True:
        with contextlib.suppress(OSError):
            _send_key(master_fd, key, deadline)
        try:
            drive_until(master_fd, marker, min(time.time() + 10.0, deadline),
                        captured=captured)
            return
        except AssertionError:
            if time.time() >= deadline:
                raise


class _TwoHostRunMixin:
    """Spawn, drive bookends, kill-on-failure and cleanup shared by the two-host
    PTY scenarios: the real ``uv run --script tools/setup.py install`` wizard,
    run under a PTY in a scratch HOME with BOTH host config dirs present.
    Each subclass supplies ``_drive`` (the keys that walk the wizard to Done)."""

    _BOOT_DEADLINE = 45.0
    _STEP_DEADLINE = 120.0
    _DRAIN_DEADLINE = 30.0

    def setUp(self):
        self._tmpdirs: list[str] = []

    def tearDown(self):
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def _scratch_base(self):
        base = tempfile.mkdtemp(prefix="ai-kit-two-host-")
        self._tmpdirs.append(base)
        return base

    def _ai_kit_config_dir(self, base):
        return os.path.join(base, "xdg-config", "ai-kit")

    def _drive(self, master_fd, captured, decline_cursor):
        """Walk the wizard from Choose to the Done title (overridden per scenario)."""
        raise NotImplementedError

    def _run_and_exit(self, env, captured, decline_cursor):
        """Spawn the real wizard, drive it to Done and a clean exit; return the
        child's exit code. The child is always waited (never orphaned): a failed
        drive kills it first, so the wait cannot block on a stuck process."""
        uv = _uv_cmd()
        pid, master_fd = spawn_pty(
            [uv, "run", "--script", SETUP, "install"], env)
        exit_code = None
        try:
            drive_until(master_fd, b"components selected",
                        time.time() + self._BOOT_DEADLINE, captured=captured)
            _settle(master_fd, time.time() + 1.0)
            _to_last_choose_card(master_fd, captured, time.time() + self._STEP_DEADLINE)
            self._drive(master_fd, captured, decline_cursor)
            with contextlib.suppress(OSError):
                _send_key(master_fd, b"\r", time.time() + 10.0)                  # Done -> exit
            tail = _drain(master_fd, time.time() + self._DRAIN_DEADLINE)
            captured.append(tail)
        finally:
            exit_code = _close_pty(pid, master_fd)
        return exit_code


class TestTwoHostE2E(_TwoHostRunMixin, unittest.TestCase):
    """The real ``uv run --script tools/setup.py install`` wizard, run under a
    PTY in a scratch HOME with BOTH host config dirs present.

    Scenario A adopts both hosts: after Done, Claude's settings.json points at
    the Claude entry, Cursor's cli-config.json carries a {type: command} entry
    pointing at the Cursor entry, and both host TOMLs exist.
    Scenario B declines Cursor at its gate: every pre-existing Cursor config
    file stays byte-identical and no cursor-statusline.toml is materialized,
    while Claude is wired. Every matcher is an exact screen title or prompt.
    """

    def _drive(self, master_fd, captured, decline_cursor):
        """Walk the last Choose card -> Claude's band (on) -> Cursor's band (on or left off)
        -> Review. Returns when the Done title is on screen; the caller drains/exits."""
        step = self._STEP_DEADLINE
        _press_until(master_fd, b"\r", "●off".encode(),
                     time.time() + step, captured)          # last card -> Claude's pane
        _press_until(master_fd, b"o", b"git_branch",
                     time.time() + step, captured)          # Claude's band on, board shows
        _press_until(master_fd, b"\r", b"Cursor CLI",
                     time.time() + step, captured)          # Claude -> Cursor's pane
        if decline_cursor:
            _press_until(master_fd, b"\r", b"Review & confirm",
                         time.time() + step, captured)      # Cursor left off -> Review
        else:
            # The Cursor board render names its host in the focused-chip panel.
            _press_until(master_fd, b"o", b"Cursor CLI \xc2\xb7 inventory",
                         time.time() + step, captured)      # Cursor's band on
            _press_until(master_fd, b"\r", b"Review & confirm",
                         time.time() + step, captured)      # Cursor pane -> Review
        _press_until(master_fd, b"\r", b"ai-kit is installed",
                     time.time() + step, captured)          # Review -> commit -> Done

    def test_both_hosts_adopted_wire_both(self):
        """Scenario A: adopting both hosts wires both CLI configs and writes
        both host TOMLs; the child exits 0."""
        base = self._scratch_base()
        os.makedirs(os.path.join(base, "claude"))
        cursor_dir = os.path.join(base, "cursor")
        os.makedirs(cursor_dir)
        # A benign, statusLine-free Cursor config: the gate classifies it as
        # "unset" and the writer edits it in place.
        cli_config = os.path.join(cursor_dir, "cli-config.json")
        with open(cli_config, "w", encoding="utf-8") as fh:
            fh.write('{"model": "synthetic"}')

        captured: list[bytes] = []
        exit_code = self._run_and_exit(_two_host_env(base), captured, False)
        output = b"".join(captured).decode("utf-8", errors="replace")

        self.assertEqual(exit_code, 0, msg=f"wizard exit {exit_code}:\n{output}")
        # Both bands and both boards were shown, in Claude-then-Cursor order.
        self.assertIn("[ ●off │on ]", output)            # an unset host's band, off
        self.assertIn("Arrange your Claude Code status line", output)
        self.assertIn("Cursor CLI", output)
        self.assertIn("Arrange your Cursor CLI status line", output)
        # One Review lists each host's outcome.
        self.assertIn("Claude Code: wire ai-kit", output)
        self.assertIn("Cursor CLI: wire ai-kit", output)
        # Claude's settings.json points at the Claude entry.
        with open(os.path.join(base, "claude", "settings.json"),
                  encoding="utf-8") as fh:
            claude_settings = json.load(fh)
        claude_cmd = claude_settings["statusLine"]["command"]
        self.assertTrue(claude_cmd.endswith(
            os.path.join("tools", "claude-status-line.py")), msg=claude_cmd)
        # Cursor's cli-config.json carries the command-shaped entry.
        with open(cli_config, encoding="utf-8") as fh:
            cursor_settings = json.load(fh)
        entry = cursor_settings["statusLine"]
        self.assertEqual(entry["type"], "command")
        self.assertTrue(entry["command"].endswith(
            os.path.join("tools", "cursor-status-line.py")), msg=entry["command"])
        # Both host TOMLs exist.
        cfg_dir = self._ai_kit_config_dir(base)
        self.assertTrue(os.path.isfile(
            os.path.join(cfg_dir, "claude-statusline.toml")))
        self.assertTrue(os.path.isfile(
            os.path.join(cfg_dir, "cursor-statusline.toml")))

    def test_declined_cursor_left_untouched(self):
        """Scenario B: declining the Cursor gate leaves every pre-existing
        Cursor config file byte-identical and never materializes the Cursor
        TOML, while Claude is wired (SPEC R12)."""
        base = self._scratch_base()
        os.makedirs(os.path.join(base, "claude"))
        cursor_dir = os.path.join(base, "cursor")
        os.makedirs(cursor_dir)
        cli_config = os.path.join(cursor_dir, "cli-config.json")
        original = b'{"model": "synthetic", "theme": "dark"}'
        with open(cli_config, "wb") as fh:
            fh.write(original)
        # Every pre-existing Cursor config file, by content hash.
        before = {}
        for name in os.listdir(cursor_dir):
            with open(os.path.join(cursor_dir, name), "rb") as fh:
                before[name] = hashlib.sha256(fh.read()).hexdigest()

        captured: list[bytes] = []
        exit_code = self._run_and_exit(_two_host_env(base), captured, True)
        output = b"".join(captured).decode("utf-8", errors="replace")

        self.assertEqual(exit_code, 0, msg=f"wizard exit {exit_code}:\n{output}")
        self.assertIn("Cursor CLI", output)
        # The off host is named as unchanged on the shared Review.
        self.assertIn("Cursor CLI: unchanged", output)
        # Pre-existing Cursor config files are byte-identical.
        for name, digest in before.items():
            with open(os.path.join(cursor_dir, name), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), digest,
                                 msg=f"{name} changed in the cursor config dir")
        # No Cursor TOML was materialized for the declined host.
        self.assertFalse(os.path.isfile(os.path.join(
            self._ai_kit_config_dir(base), "cursor-statusline.toml")))
        # ...while Claude is wired.
        with open(os.path.join(base, "claude", "settings.json"),
                  encoding="utf-8") as fh:
            claude_settings = json.load(fh)
        self.assertTrue(claude_settings["statusLine"]["command"].endswith(
            os.path.join("tools", "claude-status-line.py")))


def _load_setup_module():
    """Load tools/setup.py by path (stdlib-only) for the pre-wiring writer."""
    spec = importlib.util.spec_from_file_location("setup_for_pty", SETUP)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _statusline_of(path):
    """The parsed ``statusLine`` of a JSON file; absent file or key counts as None."""
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("statusLine")


class TestToggleOffE2E(_TwoHostRunMixin, unittest.TestCase):
    """R3 acceptance through the real installer under a PTY: Cursor's status line
    is wired by ai-kit, the board's toggle is turned off, Review confirms and the
    Done screen reports the removal. Afterwards cli-config.json has no statusLine,
    every other key keeps its value, and Claude's statusLine is unchanged."""

    _CLAUDE_PREVIEW = "preview — Claude Code (real renderer, sample data)".encode()
    _CURSOR_PREVIEW = "preview — Cursor CLI (real renderer, sample data)".encode()
    _OFF_NOTE = b"Off: Review removes ai-kit's entry"
    _REVIEW_LINE = b"Cursor CLI: remove ai-kit's"
    _DONE_LINE = b"Cursor CLI: status line removed"

    def _drive(self, master_fd, captured, decline_cursor):
        step = self._STEP_DEADLINE
        _press_until(master_fd, b"\r", self._CLAUDE_PREVIEW,
                     time.time() + step, captured)          # last card -> Claude's pane
        _press_until(master_fd, b"\r", self._CURSOR_PREVIEW,
                     time.time() + step, captured)          # Claude -> Cursor's pane
        _settle(master_fd, time.time() + 1.0)
        # One keypress, one write: a re-sent "o" would flip the toggle back on.
        _send_key(master_fd, b"o", time.time() + 10.0)
        drive_until(master_fd, self._OFF_NOTE, time.time() + step,
                    captured=captured)                      # Cursor's band is off
        _press_until(master_fd, b"\r", self._REVIEW_LINE,
                     time.time() + step, captured)          # Cursor pane -> Review
        _press_until(master_fd, b"\r", self._DONE_LINE,
                     time.time() + step, captured)          # Review -> commit -> Done

    def test_cursor_toggle_off_removes_ai_kit_entry(self):
        base = self._scratch_base()
        os.makedirs(os.path.join(base, "claude"))
        cursor_dir = os.path.join(base, "cursor")
        os.makedirs(cursor_dir)
        env = _two_host_env(base)
        env["AI_KIT_REFUSE_REAL_HOME"] = "1"
        for key in _HOST_ROOT_KEYS:
            self.assertTrue(env[key].startswith(base + os.sep),
                            msg=f"{key} escapes the scratch HOME: {env[key]}")

        cli_config = os.path.join(cursor_dir, "cli-config.json")
        with open(cli_config, "w", encoding="utf-8") as fh:
            fh.write('{"editor": {"vimMode": true}}')
        # ai-kit's entry comes from the real writer, never hand-copied.
        setup = _load_setup_module()
        paths = setup.resolve_paths(env)
        setup.wire_statusline_cursor(paths.cursor_cli_config,
                                     paths.cursor_status_line, False, False)
        self.assertEqual(setup.detect_statusline_cursor(paths)["state"], "ours")

        claude_path = os.path.join(base, "claude", "settings.json")
        claude_before = _statusline_of(claude_path)

        captured: list[bytes] = []
        exit_code = self._run_and_exit(env, captured, False)
        output = b"".join(captured).decode("utf-8", errors="replace")

        self.assertEqual(exit_code, 0, msg=f"wizard exit {exit_code}:\n{output}")
        self.assertIn("Cursor CLI: remove ai-kit's", output)
        with open(cli_config, encoding="utf-8") as fh:
            config = json.load(fh)
        self.assertNotIn("statusLine", config)
        self.assertEqual(config.get("editor"), {"vimMode": True})
        self.assertEqual(_statusline_of(claude_path), claude_before)


class TestEveryPtyEnvIsolatesHostRoots(unittest.TestCase):
    """Static (no spawn) check: every `dict(os.environ, ...)` in this module
    sets all five host-root overrides, so no PTY run can write the real
    ~/.claude, ~/.pi, ~/.cursor, XDG config or state dirs (T-21.1-15)."""

    def test_scratch_roots_helper_sets_all_non_claude_roots(self):
        roots = _scratch_roots("/tmp/x/cfg")
        for key in ("XDG_CONFIG_HOME", "CURSOR_CONFIG_DIR",
                    "PI_CODING_AGENT_DIR", "XDG_STATE_HOME"):
            self.assertIn(key, roots)

    def test_every_pty_env_isolates_host_roots(self):
        with open(__file__, encoding="utf-8") as f:
            source = f.read()
        bad = _env_calls_missing_roots(source)
        self.assertEqual(bad, [],
                         msg=f"env dicts missing host-root overrides: {bad}")
        # at least five such calls must exist, or the check is vacuous
        import ast
        calls = [
            n for n in ast.walk(ast.parse(source))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id == "dict" and n.args
            and isinstance(n.args[0], ast.Attribute) and n.args[0].attr == "environ"
        ]
        self.assertGreaterEqual(len(calls), 5)

    def test_checker_is_not_vacuous(self):
        synthetic = "env = dict(os.environ, CLAUDE_CONFIG_DIR=x)"
        bad = _env_calls_missing_roots(synthetic)
        self.assertEqual(len(bad), 1)
        self.assertEqual(bad[0][1], [k for k in _HOST_ROOT_KEYS
                                     if k != "CLAUDE_CONFIG_DIR"])


if __name__ == "__main__":
    unittest.main()
