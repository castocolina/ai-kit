"""Private one-shot capture, separately opted in from the Claude hook registry.

Run this script with enable, revoke, or location. Delete capture.json at the
shown location before enabling another capture. The production evidence adapter
currently returns unknown, so no real event is captured. Synthetic callers can
supply independent evidence; raw payload values are never stored.
"""

import contextlib
import fcntl
import importlib
import json
import os
import secrets
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_wake = importlib.import_module("claude_session_wake")
sys.path.insert(0, str(_wake.wake_skill_dir()))
_state = _wake.wake_module("state")
default_seams, state_dir = _state.default_seams, _state.state_dir

_MAX_EVENT = 65536
_FIELDS = {"error": "error_present", "error_details": "error_details_present"}


def _directory(path, *, create=False):
    """Open every path component without following symlinks."""
    path = os.path.abspath(os.fspath(path))
    fd = os.open(os.path.sep, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in Path(path).parts[1:]:
            if create:
                with contextlib.suppress(FileExistsError):
                    os.mkdir(part, 0o700, dir_fd=fd)
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise OSError("directory is not private")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _lock(directory):
    fd = os.open("capture.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600, dir_fd=directory)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1:
            raise OSError("invalid lock")
        os.fchmod(fd, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _regular(directory, name):
    try:
        info = os.stat(name, dir_fd=directory, follow_symlinks=False)
        return stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1
    except FileNotFoundError:
        return False


def _eligible(evidence, now):
    policy = _wake.wake_module("quota_policy")
    return policy.eligible(evidence, now)


def enable(directory):
    """Enable a single capture if no prior record exists."""
    try:
        with contextlib.ExitStack() as stack:
            dfd = _directory(directory)
            stack.callback(os.close, dfd)
            lock = _lock(dfd)
            stack.callback(os.close, lock)
            try:
                os.stat("capture.json", dir_fd=dfd, follow_symlinks=False)
                return False
            except FileNotFoundError:
                pass
            fd = os.open(
                "capture.enabled",
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=dfd,
            )
            os.close(fd)
            return True
    except OSError:
        return False


def revoke(directory):
    """Revoke consent, serialized with any in-flight capture."""
    try:
        with contextlib.ExitStack() as stack:
            dfd = _directory(directory)
            stack.callback(os.close, dfd)
            lock = _lock(dfd)
            stack.callback(os.close, lock)
            with contextlib.suppress(FileNotFoundError):
                os.unlink("capture.enabled", dir_fd=dfd)
            return True
    except OSError:
        return False


def capture_location(env):
    """Location of the optional capture beneath the wake state store."""
    return Path(state_dir(env)) / "capture"


def enable_location(path):
    """Create the private location without traversing symlinks, then consent."""
    try:
        fd = _directory(path, create=True)
        os.close(fd)
        return enable(path)
    except OSError:
        return False


def handle_event(directory, raw, evidence, now):
    """Accept only the expected hook event, with independently supplied evidence."""
    try:
        if not isinstance(raw, bytes) or len(raw) > _MAX_EVENT:
            return False
        event = json.loads(raw)
        if not isinstance(event, dict) or event.get("hook_event_name") != "StopFailure":
            return False
        if event.get("error") != "rate_limit":
            return False
        return capture(directory, raw, evidence, now)
    except (OSError, ValueError, UnicodeError):
        return False


def capture(directory, raw, evidence, now, *, gate=None):
    """Capture one eligible event; never serialize its raw values or evidence."""
    try:
        if not isinstance(raw, bytes) or len(raw) > _MAX_EVENT:
            return False
        data = json.loads(raw)
        record = (
            {output: True for field, output in _FIELDS.items() if field in data}
            if isinstance(data, dict) else {}
        )
        if not record:
            return False
        with contextlib.ExitStack() as stack:
            dfd = _directory(directory)
            stack.callback(os.close, dfd)
            if not _regular(dfd, "capture.enabled"):
                return False
            lock = _lock(dfd)
            stack.callback(os.close, lock)
            if (
                not _regular(dfd, "capture.enabled")
                or (gate or _eligible)(evidence, now) is not True
            ):
                return False
            name = ".capture-" + secrets.token_hex(16)
            fd = os.open(
                name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=dfd
            )
            try:
                with os.fdopen(fd, "wb") as output:
                    output.write(json.dumps(record, sort_keys=True).encode("ascii") + b"\n")
                    output.flush()
                    os.fsync(output.fileno())
                os.link(name, "capture.json", src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
                os.unlink("capture.enabled", dir_fd=dfd)
                return True
            finally:
                os.unlink(name, dir_fd=dfd)
    except (OSError, ValueError, UnicodeError):
        return False


def main(argv=None):
    """Owner controls or silent hook entry, never accepting evidence from input."""
    args = sys.argv[1:] if argv is None else argv
    try:
        seams = default_seams()
        path = capture_location(seams.env)
        if args == ["location"]:
            print(path)
            return 0
        if args == ["enable"]:
            return 0 if enable_location(path) else 1
        if args == ["revoke"]:
            return 0 if revoke(path) else 1
        if args:
            return 1
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        read_stdin = importlib.import_module("claude_session_start").read_stdin
        evidence = seams.quota_evidence()
        if not _eligible(evidence, int(seams.now())):
            return 0
        raw = read_stdin(_MAX_EVENT + 1)
        if _wake.enabled(raw, "wake-capture"):
            handle_event(path, raw, evidence, int(seams.now()))
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, subprocess.SubprocessError):
        # The executable hook must never expose failure details to the host.
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
