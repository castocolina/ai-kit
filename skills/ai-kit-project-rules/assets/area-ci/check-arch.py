#!/usr/bin/env python3
"""AST architecture check: a project module may not import another project module.

Parses source with ast. Never imports the modules it checks.
"""
import ast
import pathlib
import sys

_here = pathlib.Path(__file__).resolve()
ROOT = _here.parents[1] if _here.parent.name == "scripts" else _here.parents[2]
SKIP = {".git", ".venv", "scripts", ".aikit", "tests"}


def modules():
    found = {}
    for path in ROOT.rglob("*.py"):
        if any(part in SKIP for part in path.relative_to(ROOT).parts):
            continue
        name = ".".join(path.relative_to(ROOT).with_suffix("").parts)
        found[name] = path
    return found


def imported(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError) as exc:
        return None, str(exc)
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names, None


def main():
    known = modules()
    violations = []
    for name, path in sorted(known.items()):
        names, error = imported(path)
        if names is None:
            print(f"unparsed: {path.relative_to(ROOT)}: {error}", file=sys.stderr)
            return 1
        for target in names:
            if target in known and target != name:
                violations.append(f"{name} imports {target}")
    if violations:
        print("architecture violation:", "; ".join(violations), file=sys.stderr)
        return 1
    print(f"architecture clean ({len(known)} modules)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
