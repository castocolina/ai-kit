"""Read-only session advice; never start an indexer."""

import os
import shutil
import subprocess


def index_line(cwd, env):
    """Advise only when git establishes a worktree or a missing index marker."""
    tools = [name for name in ("codebase-memory-mcp", "graphify")
             if shutil.which(name, path=env.get("PATH", ""))]
    git = shutil.which("git", path=env.get("PATH", ""))
    if not tools or not git:
        return ""
    try:
        root = os.path.realpath(cwd)
        if os.path.commonpath((root, os.path.realpath(git))) == root:
            return ""
        paths = [subprocess.run([git, "rev-parse", flag], cwd=cwd, env=env,
                                capture_output=True, text=True, timeout=1,
                                check=True).stdout.strip()
                 for flag in ("--git-dir", "--git-common-dir")]
        if not all(paths):
            return ""
        git_dir, common_dir = (os.path.realpath(os.path.join(cwd, path)) for path in paths)
        if git_dir == common_dir and os.path.exists(os.path.join(git_dir, "index")):
            return ""
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""
    return f"ai-kit: consider indexing this checkout with {' or '.join(tools)}."


def doc_line():
    """Point to the installed hook's documentation, if it exists."""
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "README.md")
    if not os.path.isfile(path):
        return ""
    return "ai-kit hook usage: " + ("…" + path[-900:] if len(path) > 900 else path)
