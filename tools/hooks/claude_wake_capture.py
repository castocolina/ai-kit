"""Private one-shot capture, separately opted in from the Claude hook registry.

Run this script with enable, revoke, location, enroll or revoke-evidence.
Delete capture.json before enabling another capture. Independent exact-session
owner evidence is required; raw payload values are never stored.
"""

import argparse
import contextlib
import fcntl
import importlib
import json
import os
import secrets
import stat
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import claude_session_wake as _wake
from wake_shared import eligible as _eligible
from wake_shared import enroll, matches_event, quota_evidence, revoke_evidence, state_dir


def default_seams():
    """Capture's environment, clock and fail-closed evidence adapter."""
    return SimpleNamespace(env=dict(os.environ), now=time.time, quota_evidence=quota_evidence)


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


def handle_event(directory, raw, evidence, now, *, gate=None):
    """Accept only the expected hook event, with independently supplied evidence."""
    try:
        if not isinstance(raw, bytes) or len(raw) > _MAX_EVENT:
            return False
        event = json.loads(raw)
        if not isinstance(event, dict) or event.get("hook_event_name") != "StopFailure":
            return False
        if not matches_event(event, evidence):
            return False
        return capture(directory, raw, evidence, now, gate=gate)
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
            if isinstance(data, dict)
            else {}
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


def _owner_control(args, seams, path):
    if args and args[0] in ("enroll", "revoke-evidence"):
        parser = argparse.ArgumentParser()
        parser.add_argument("command")
        parser.add_argument("--session-id", required=True)
        if args[0] == "enroll":
            parser.add_argument("--org-id", required=True)
            parser.add_argument("--plan", choices=("Pro", "Max", "Ultra"), required=True)
            parser.add_argument("--observed-at", type=int, required=True)
            parser.add_argument("--reset-at", type=int, required=True)
            parser.add_argument("--deadline", type=int)
        options = parser.parse_args(args)
        if options.command == "revoke-evidence":
            return 0 if revoke_evidence(seams.env, options.session_id) else 1
        return (
            0
            if enroll(
                seams.env,
                options.session_id,
                options.org_id,
                {
                    "plan": options.plan,
                    "observed": options.observed_at,
                    "reset": options.reset_at,
                    "deadline": options.deadline,
                },
                int(seams.now()),
            )
            else 1
        )
    if args == ["location"]:
        print(path)
        return 0
    if args == ["enable"]:
        return 0 if enable_location(path) else 1
    if args == ["revoke"]:
        return 0 if revoke(path) else 1
    return 1


def main(argv=None):
    """Owner controls or silent hook entry, never accepting evidence from input."""
    args = sys.argv[1:] if argv is None else argv
    try:
        seams = default_seams()
        path = capture_location(seams.env)
        if args:
            return _owner_control(args, seams, path)
        read_stdin = importlib.import_module("claude_session_start").read_stdin
        raw = read_stdin(_MAX_EVENT + 1)
        if _wake.enabled(raw, "wake-capture"):
            event = json.loads(raw)
            if (
                not isinstance(event, dict)
                or not event.get("session_id")
                or event.get("session_id") != seams.env.get("CLAUDE_CODE_SESSION_ID")
            ):
                return 0
            sid = event["session_id"]
            gate: Callable[[object, int], bool] | None = None
            if seams.quota_evidence is quota_evidence:
                evidence = quota_evidence("claude", sid, seams.env, int(seams.now()))

                def recheck(original, _now):
                    current = quota_evidence("claude", sid, seams.env, int(seams.now()))
                    return current == original and _eligible(current, int(seams.now()))

                gate = recheck
            else:
                evidence = seams.quota_evidence()
            handle_event(path, raw, evidence, int(seams.now()), gate=gate)
    except (OSError, ValueError, TypeError, RuntimeError, ImportError, subprocess.SubprocessError):
        # The executable hook must never expose failure details to the host.
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
