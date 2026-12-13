"""Stdlib atomic JSON writes shared by tools and skill distributions."""

import contextlib
import json
import os
import stat
import tempfile
from pathlib import Path


def write_json(path, data, *, options=None):
    """Write JSON atomically, preserving the selected caller's file contract."""
    policy = {
        "follow_symlinks": True, "indent": 2, "sort_keys": False, "separators": None,
        "newline": True, "prefix": None, "suffix": None, "create_parents": True,
        "sync": True, "private_mode": False,
    }
    if options:
        unknown = options.keys() - policy.keys()
        if unknown:
            raise TypeError(f"unknown writer options: {', '.join(sorted(unknown))}")
        policy.update(options)
    path = Path(path)
    if policy["create_parents"]:
        path.parent.mkdir(parents=True, exist_ok=True)
    target = Path(os.path.realpath(path)) if policy["follow_symlinks"] else path
    mode = (stat.S_IMODE(target.stat().st_mode)
            if policy["follow_symlinks"] and target.is_file() else 0o600)
    prefix = policy["prefix"]
    if prefix is None:
        prefix = "" if policy["follow_symlinks"] else f".{path.name}."
    suffix = policy["suffix"] if policy["suffix"] is not None else ".tmp"
    fd, temp = tempfile.mkstemp(dir=target.parent, prefix=prefix, suffix=suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            if policy["private_mode"]:
                os.fchmod(handle.fileno(), 0o600)
            json.dump(data, handle, indent=policy["indent"], sort_keys=policy["sort_keys"],
                      separators=policy["separators"])
            if policy["newline"]:
                handle.write("\n")
            if policy["sync"]:
                handle.flush()
                os.fsync(handle.fileno())
        if policy["follow_symlinks"]:
            os.chmod(temp, mode)
        os.replace(temp, str(target))
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise
    if policy["follow_symlinks"] and policy["sync"]:
        try:
            dir_fd = os.open(target.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
