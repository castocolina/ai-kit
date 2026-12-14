"""Claim the current, due review wake once, without starting its runtime."""

import json
import os
import re
import stat
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path


def read_file(path: Path) -> str:
    """Read a regular file without following a final symlink."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, encoding="utf-8") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("not a regular file")
        return stream.read()


def claim(root: Path, iteration: str, key: str, attempt: str) -> bool:
    """Keep the atomic claim directory for the lifetime of the resume files."""
    try:
        if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value)
                   for value in (iteration, key, attempt)):
            raise ValueError("invalid identity")
        info = root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("not a private run directory")
        if read_file(root / ".aikit-run-id").strip() != str(root.resolve()):
            raise ValueError("run identity mismatch")
        pointer = root / f"resume-{key}-{attempt}.json"
        payload = json.loads(read_file(pointer))
        due = datetime.fromisoformat(payload["not_before"])
        if (payload["status"], payload["iteration"], payload["key"], payload["attempt"]) != (
                "pending", iteration, key, attempt):
            raise ValueError("pointer identity mismatch")
        if due.tzinfo is None or due > datetime.now(UTC):
            raise ValueError("not due")
        prefix = root / f"iter{iteration}-{key}"
        if read_file(Path(f"{prefix}.current")).strip() != attempt:
            return False
        if read_file(Path(f"{prefix}.exit")).strip() != "75":
            return False
        lines = [line for line in read_file(Path(f"{prefix}.err")).splitlines()
                 if line.startswith("AIKIT-XAI ")]
        if not lines or not re.search(r"(?:^|\s)retry_after_s=\d+(?:\s|$)", lines[-1]):
            return False
        pointer.with_suffix(pointer.suffix + ".claimed").mkdir()
        return True
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def launch(root: Path, iteration: str, key: str, attempt: str, expected: list[str]) -> bool:
    """Claim once, then launch only the independently trusted argument array."""
    if not claim(root, iteration, key, attempt):
        return False
    prefix = root / f"iter{iteration}-{key}"
    os.replace(f"{prefix}.exit", f"{prefix}.running")
    with open(f"{prefix}.md", "w", encoding="utf-8") as out, open(
        f"{prefix}.err", "w", encoding="utf-8"
    ) as err:
        try:
            argv = json.loads(read_file(root / f"iter{iteration}-{key}-{attempt}-argv.json"))
            if (not isinstance(argv, list) or not argv
                    or not all(isinstance(arg, str) for arg in argv)
                    or not isinstance(expected, list) or argv != expected):
                raise ValueError("invalid or mismatched dispatch argv")
            rc = subprocess.run(
                expected, stdout=out, stderr=err, check=False, shell=False
            ).returncode
        except (OSError, ValueError, TypeError) as exc:
            print(f"cross-ai: resume launch failed: {exc}", file=err)
            rc = 127
    Path(f"{prefix}.exit").write_text(f"{rc}\n", encoding="utf-8")
    return True


if __name__ == "__main__":
    if len(sys.argv) == 5:
        sys.exit(0 if claim(Path(sys.argv[1]), *sys.argv[2:]) else 1)
    sys.exit(0 if len(sys.argv) > 5 and launch(Path(sys.argv[1]), sys.argv[2], sys.argv[3],
                                               sys.argv[4], sys.argv[5:]) else 1)
