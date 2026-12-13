"""Opt-in, project-local Cursor subagent links."""

import os
import sys
from pathlib import Path


def run(selector, uninstall, dry, home):
    """Link or unlink only the selected files from this checkout."""
    try:
        return _run(selector, uninstall, dry, home)
    except OSError as exc:
        print(f"error: Cursor agents: {exc}", file=sys.stderr)
        return 1


def _check_directories(cursor, dest):
    if cursor.is_symlink() or dest.is_symlink():
        print("error: refusing symlinked .cursor or agents directory", file=sys.stderr)
        return False
    for directory in (cursor, dest):
        if directory.exists() and not directory.is_dir():
            print(f"error: not a directory: {directory}", file=sys.stderr)
            return False
    return True


def _run(selector, uninstall, dry, home):
    source = Path(__file__).resolve().parent.parent / "cursor-agents"
    available = {p.stem: p for p in source.glob("*.md") if p.is_file()}
    names = list(available) if selector == "all" else selector.split(",")
    unknown = next((name for name in names if name not in available), None)
    if unknown is not None:
        print(f"error: unknown Cursor agent {unknown!r}", file=sys.stderr)
        return 1
    project = Path.cwd().resolve()
    if project == Path(home).resolve():
        print("error: HOME cannot be the Cursor agent project", file=sys.stderr)
        return 1
    cursor = project / ".cursor"
    dest = cursor / "agents"
    if not _check_directories(cursor, dest):
        return 1
    if not uninstall and not dry:
        dest.mkdir(parents=True, exist_ok=True)
    for name in dict.fromkeys(names):
        link = dest / f"{name}.md"
        target = available[name]
        if uninstall:
            if link.is_symlink() and link.readlink() == target:
                print(f"{'would remove' if dry else 'remove'} {link}")
                if not dry:
                    link.unlink()
        elif os.path.lexists(link):
            print(f"keep existing {link}")
        else:
            print(f"{'would link' if dry else 'link'} {link} -> {target}")
            if not dry:
                link.symlink_to(target)
    return 0
