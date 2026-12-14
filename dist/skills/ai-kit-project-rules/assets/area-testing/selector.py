"""Standalone dependency selector for generated test runners."""
import ast
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

DOC_SUFFIXES = {".md", ".rst", ".txt"}
SOURCE_SUFFIXES = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}
JS_IMPORT = re.compile(
    r"""(?:import\s+(?:[^'";\n]+from\s+)?|export\s+[^'";\n]+from\s+)\s*['"]([^'"]+)['"]"""
    r"""|\brequire\s*\(\s*['"]([^'"]+)['"]\s*\)"""
)
DYNAMIC = re.compile(r"__import__\s*\(|importlib|import\s*\(")
TOOL_DIRS = {".aikit", ".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
DEPENDENCY_DIRS = {".venv", "venv", "node_modules"}
INVENTORY_PATHS = ["--", ".", *(
    f":(exclude,glob)**/{name}/**" for name in sorted(TOOL_DIRS | DEPENDENCY_DIRS)
)]


def project_files(root: Path):
    """Yield project files without following symlinks or scanning dependencies."""
    tracked = _git_paths(root, ["ls-files", "--cached", "-z"])
    untracked = _git_paths(root, ["ls-files", "--others", "--exclude-standard", "-z",
                                   *INVENTORY_PATHS])
    if tracked is not None and untracked is not None:
        for rel in sorted(set(tracked + untracked)):
            path = root / rel
            if (not TOOL_DIRS.intersection(Path(rel).parts) and not path.is_symlink()
                    and path.is_file()
                    and not any((root / parent).is_symlink() for parent in Path(rel).parents)):
                yield path
        return
    try:
        probe = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root,
                               capture_output=True, check=False)
    except OSError as exc:
        raise OSError("git inventory failed") from exc
    if probe.returncode == 0 or (root / ".git").exists():
        raise OSError("git inventory failed")
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name not in TOOL_DIRS | DEPENDENCY_DIRS
                         and not (Path(directory) / name).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            if not path.is_symlink() and path.is_file():
                yield path


def _changed(root: Path, kwargs: dict) -> list[str] | None:
    if _diff_blocked(kwargs) or _multi_ref(kwargs):
        return None
    if "changed" in kwargs:
        return list(kwargs["changed"])
    if kwargs.get("scope") == "staged":
        return _git_paths(root, ["diff", "--cached", "--name-only", "-z", "--no-renames"])
    if kwargs.get("scope") == "push" and kwargs.get("push_range"):
        return _push_paths(root, kwargs["push_range"])
    return []


def _multi_ref(kwargs: dict) -> bool:
    refs = kwargs.get("push_refs")
    return bool(refs) and len(refs) > 1


def _diff_blocked(kwargs: dict) -> bool:
    if kwargs.get("git_status") not in (None, 0):
        return True
    refs = kwargs.get("push_refs") or []
    return kwargs.get("scope") == "push" and len(refs) != 1 and "push_range" not in kwargs


def _push_paths(root: Path, push_range: tuple[str, str]) -> list[str] | None:
    start, end = push_range
    if str(start).startswith("-") or str(end).startswith("-"):
        return None
    return _git_paths(root, ["diff", "--name-only", "-z", "--no-renames", f"{start}...{end}"])


def _git_paths(root: Path, args: list[str]) -> list[str] | None:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, check=False
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return [os.fsdecode(raw) for raw in proc.stdout.split(b"\0") if raw]


def _select(root: Path, changed: list[str] | None, kwargs: dict, graph_note: str | None) -> dict:
    tests = _test_files(root)
    total = len(tests)
    forced = _forced_full(changed, kwargs, graph_note)
    if not forced and kwargs.get("scope") in {"staged", "push"}:
        forced = _tree_mismatch(root, kwargs)
    if forced:
        return _full(tests, total, forced)
    if not changed:
        return {"mode": "empty", "tests": [], "reason": "no changes", "selected": 0, "total": total}
    return _select_mapped(root, changed, tests, total)


def _select_mapped(root: Path, changed: list[str], tests: list[str], total: int) -> dict:
    classified = _classify_changes(root, changed, total, tests)
    if classified is not None:
        return classified
    graph, reason = _graph_or_error(root)
    if reason:
        return _full(tests, total, reason)
    missing = [
        path for path in changed if path not in graph and Path(path).suffix in SOURCE_SUFFIXES
    ]
    if missing:
        return _full(tests, total, f"unmapped file: {missing[0]}")
    reverse: dict[str, set[str]] = {node: set() for node in graph}
    for node, deps in graph.items():
        for dep in deps:
            reverse.setdefault(dep, set()).add(node)
    selected = set()
    for path in changed:
        if Path(path).suffix not in SOURCE_SUFFIXES:
            continue
        dependents = _dependents(reverse, path)
        if not dependents:
            return _full(tests, total, f"unmapped file: {path}")
        selected.update(dependents)
    selected = sorted(selected)
    return {
        "mode": "subset",
        "tests": selected,
        "reason": "mapped",
        "selected": len(selected),
        "total": total,
    }


def _graph_or_error(root: Path) -> tuple[dict[str, set[str]], str | None]:
    try:
        return _graph(root)
    except (OSError, UnicodeError, ValueError) as exc:
        return {}, f"graph error: {exc}"


def _tree_mismatch(root: Path, kwargs: dict) -> str | None:
    try:
        def git(*args):
            return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout

        if kwargs.get("scope") == "push":
            note = _push_tree(git, kwargs)
            if note:
                return note
        return _index_tree(git)
    except (OSError, subprocess.CalledProcessError, KeyError, IndexError, TypeError):
        return "git tree verification failed"


def _push_tree(git, kwargs: dict) -> str | None:
    base, tip = kwargs["push_range"]
    if str(base).startswith("-"):
        return "invalid push base"
    git("merge-base", "--is-ancestor", base, tip)
    if git("diff", "--name-only", "-z", "--diff-filter=D", "--no-renames", base, tip):
        return "deletion or rename in push range"
    head = git("rev-parse", "--verify", "HEAD^{commit}")
    if str(tip).startswith("-") or git("rev-parse", "--verify", f"{tip}^{{commit}}") != head:
        return "push tip differs from HEAD"
    if git("diff", "--cached", "--name-only", "-z", "--no-renames"):
        return "index differs from HEAD"
    return None


def _index_tree(git) -> str | None:
    if git("diff", "--cached", "--name-only", "-z", "--diff-filter=D", "--no-renames"):
        return "deletion or rename in index"
    if git("diff", "--name-only", "-z", "--no-renames"):
        return "worktree differs from index"
    untracked = git("ls-files", "--others", "--exclude-standard", "-z",
                    *INVENTORY_PATHS).split(b"\0")
    if any(_outside_tooling(p) for p in untracked):
        return "untracked worktree files"
    ignored = git("ls-files", "--others", "--ignored", "--exclude-standard", "-z",
                  *INVENTORY_PATHS).split(b"\0")
    if any(_ignored_source(p) for p in ignored):
        return "ignored worktree source files"
    return None


def _outside_tooling(path: bytes) -> bool:
    if not path:
        return False
    parts = set(os.fsdecode(path).split("/"))
    return not parts.intersection(TOOL_DIRS | DEPENDENCY_DIRS)


def _ignored_source(path: bytes) -> bool:
    if not _outside_tooling(path):
        return False
    return Path(os.fsdecode(path)).suffix in SOURCE_SUFFIXES | {".go", ".rs", ".java"}


def _forced_full(changed: list[str] | None, kwargs: dict, graph_note: str | None) -> str | None:
    if graph_note:
        return f"graph error: {graph_note}"
    refs = kwargs.get("push_refs") or []
    if changed is None and len(refs) > 1:
        return "ambiguous multi-ref push"
    if kwargs.get("git_status") not in (None, 0) or changed is None:
        return "git diff failed"
    if kwargs.get("fingerprint_stale"):
        return "stale fingerprint"
    if kwargs.get("unresolved_renames"):
        return "rename not resolved by the map"
    return None


def _classify_changes(root: Path, changed: list[str], total: int, tests: list[str]) -> dict | None:
    if any(_shared(path) for path in changed):
        return _full(tests, total, "shared machinery")
    unsupported = [path for path in changed if Path(path).suffix in {".go", ".rs", ".java"}]
    if unsupported:
        return _full(tests, total, f"unsupported stack: {unsupported[0]}")
    docs = [path for path in changed if Path(path).suffix in DOC_SUFFIXES]
    if docs and len(docs) == len(changed):
        return {"mode": "docs", "tests": [], "reason": "docs-only", "selected": 0, "total": total}
    absent = [
        path for path in changed
        if Path(path).suffix in SOURCE_SUFFIXES and not (root / path).is_file()
    ]
    if absent:
        return _full(tests, total, f"unmapped file: {absent[0]}")
    unknown = [path for path in changed if Path(path).suffix not in SOURCE_SUFFIXES | DOC_SUFFIXES]
    if unknown:
        return _full(tests, total, f"unmapped file: {unknown[0]}")
    return None


def _full(tests: list[str], total: int, reason: str) -> dict:
    return {"mode": "full", "tests": tests, "reason": reason, "selected": total, "total": total}


def _test_files(root: Path) -> list[str]:
    return sorted(path.relative_to(root).as_posix() for path in project_files(root)
                  if _is_test(path.name))


def _shared(path: str) -> bool:
    name = Path(path).name
    return path.startswith("shared/") or name in {
        "Makefile", "pyproject.toml", "package.json", "__init__.py"
    }


def _graph(root: Path) -> tuple[dict[str, set[str]], str | None]:
    """path -> modules it imports (repo-relative). Empty reason means the graph is complete."""
    all_files = list(project_files(root))
    unsupported = next((path for path in all_files if path.suffix in {".go", ".rs", ".java"}), None)
    if unsupported:
        return {}, f"unsupported stack: {unsupported.relative_to(root)}"
    files = [path for path in all_files if path.suffix in SOURCE_SUFFIXES]
    by_module: dict[str, str] = {}
    for path in files:
        rel = path.relative_to(root).as_posix()
        by_module[_module_key(rel)] = rel
        if path.suffix == ".py":
            by_module[rel[:-3].replace("/", ".")] = rel
    edges: dict[str, set[str]] = {path.relative_to(root).as_posix(): set() for path in files}
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        if DYNAMIC.search(text):
            return {}, f"unresolved dynamic import: {rel}"
        if path.suffix == ".py":
            try:
                tree = ast.parse(text)
            except SyntaxError:
                return {}, f"graph error: {rel}"
            note = _py_edges(tree, rel, by_module, edges)
            if note:
                return {}, note
        else:
            note = _js_edges(text, rel, by_module, edges)
            if note:
                return {}, note
    return edges, None


def _py_edges(
    tree: ast.AST, rel: str, by_module: dict[str, str], edges: dict[str, set[str]]
) -> str | None:
    stdlib = sys.stdlib_module_names
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            targets = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                return f"unresolved relative import: {rel}"
            targets = [node.module or ""]
            targets += [f"{node.module}.{alias.name}" for alias in node.names
                        if f"{node.module}.{alias.name}" in by_module]
        else:
            continue
        for target in targets:
            if target in by_module:
                edges[rel].add(by_module[target])
            elif target.split(".")[0] not in stdlib:
                if not any(key.startswith(target + ".") for key in by_module):
                    return f"unresolved import: {target}"
                if isinstance(node, ast.ImportFrom) and len(targets) == 1:
                    return f"unresolved import: {target}"
    return None


def _import_target(node: ast.AST) -> str | None:
    if isinstance(node, ast.Import):
        return node.names[0].name
    if isinstance(node, ast.ImportFrom) and node.module:
        return node.module
    return None


def _js_edges(
    text: str, rel: str, by_module: dict[str, str], edges: dict[str, set[str]]
) -> str | None:
    matches = list(JS_IMPORT.finditer(text))
    remainder = JS_IMPORT.sub("", text)
    remainder = re.sub(r"\bexport\s+(?:const|let|var|function|class)\b", "", remainder)
    if re.search(r"\b(?:import|export|require)\b", remainder):
        return f"unresolved dynamic or unsupported import: {rel}"
    for match in matches:
        statement = match.group()
        if "/*" in statement or "//" in statement or re.search(
            r"\b(?:import|export|require)\b", statement[7:]
        ):
            return f"unresolved dynamic or unsupported import: {rel}"
        spec = match.group(1) or match.group(2)
        if spec.startswith("node:"):
            continue
        if not spec.startswith(("./", "../")):
            return f"unresolved package import: {spec}"
        resolved = _resolve_js(rel, spec, by_module)
        if resolved is None:
            return f"unresolved import: {spec}"
        edges[rel].add(resolved)
    return None


def _module_key(rel: str) -> str:
    stem = rel
    for suffix in (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
    return stem


def _resolve_js(src: str, spec: str, by_module: dict[str, str]) -> str | None:
    raw = posixpath.normpath(posixpath.join(posixpath.dirname(src), spec))
    if raw == ".." or raw.startswith("../") or raw.startswith("/"):
        return None
    candidates = [raw, raw + ".js", raw + ".ts", raw + ".tsx", str(Path(raw).with_suffix(".js"))]
    for cand in candidates:
        if cand in by_module.values():
            return cand
        if _module_key(cand) in by_module:
            return by_module[_module_key(cand)]
    return None


def _dependents(reverse: dict[str, set[str]], origin: str) -> set[str]:
    """Tests that import origin, directly or through something that imports it."""
    seen = {origin}
    stack = [origin]
    while stack:
        current = stack.pop()
        for parent in reverse.get(current, ()):
            if parent not in seen:
                seen.add(parent)
                stack.append(parent)
    return {node for node in seen if _is_test(node)}


def _is_test(rel: str) -> bool:
    name = Path(rel).name
    path = Path(name)
    return (name.startswith("test_") and name.endswith(".py")) or (
        path.suffix in SOURCE_SUFFIXES - {".py"} and path.stem.endswith((".test", ".spec"))
    )


changed_paths = _changed
select = _select
