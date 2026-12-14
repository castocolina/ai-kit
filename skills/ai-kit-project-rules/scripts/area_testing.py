#!/usr/bin/env python3
"""Project-local testing proposals: selection, pyramid runner, check-testing.

propose() never writes and never runs a command found in the target project.
Generated scripts are stdlib-only and invoked as argument lists.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

_ASSET = Path(__file__).resolve().parents[1] / "assets/area-testing/selector.py"


def _load_selector():
    spec = importlib.util.spec_from_file_location("area_testing_selector", _ASSET)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load selector: {_ASSET}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_selector = _load_selector()

MAX_CPU_SHARE = 0.40
MANAGED = (
    ".aikit/testing.mk",
    ".aikit/testing/check-tests",
    ".aikit/testing/check-testing",
    ".aikit/testing/DELEGATION.md",
    ".aikit/testing/test_concurrency.py",
    ".aikit/testing/project-kind",
)
def propose(root: Path, *, kind: str = "cli", **kwargs) -> dict:
    """Return proposals, checks and unresolved items. Does not mutate root."""
    root = Path(root)
    changed = _selector.changed_paths(root, kwargs)
    graph_note = kwargs.get("graph_error")
    selection = _selector.select(root, changed, kwargs, graph_note)
    if kwargs.get("elapsed_seconds") is not None:
        selection["duration"] = f"{float(kwargs['elapsed_seconds']):.1f}s"
    baseline = kwargs.get("baseline_seconds")
    elapsed = kwargs.get("elapsed_seconds")
    if baseline is not None and elapsed is not None and float(baseline) >= float(elapsed):
        selection["saved"] = f"{float(baseline) - float(elapsed):.1f}s"
    else:
        selection["saved"] = "unknown"
    if kwargs.get("test_exit") is not None:
        selection["exit_code"] = int(kwargs["test_exit"])
    files = {
        ".aikit/testing.mk": _makefile(kind),
        ".aikit/testing/check-tests": _check_tests(list(kwargs.get("serial") or ())),
        ".aikit/testing/selector.py": _ASSET.read_text(encoding="utf-8"),
        **{
            f".aikit/testing/{name}": (Path(__file__).parent / name).read_text(encoding="utf-8")
            for name in ("playbooks_lifecycle.py", "secret_shapes.py")
        },
        ".aikit/testing/check-testing": _CHECK_TESTING,
        ".aikit/testing/DELEGATION.md": _BRIEF,
        ".aikit/testing/test_concurrency.py": _concurrency(kind),
        ".aikit/testing/project-kind": "pending\n" if kind not in {
            "cli", "desktop", "api", "service", "multi-user"
        } else f"{kind}\n",
    }
    proposals = [_proposal(root, path, content) for path, content in files.items()]
    unresolved = _unresolved(root, kind, kwargs)
    checks = ["doc checks", "check-testing"] if selection["mode"] == "docs" else ["check-testing"]
    return {
        "proposals": proposals,
        "checks": checks,
        "unresolved": unresolved,
        "selection": selection,
    }


def _proposal(root: Path, rel: str, content: str) -> dict:
    path = root / rel
    if not path.exists():
        return {"path": rel, "original_sha256": None, "content": content, "owned": True}
    current = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(current.encode()).hexdigest()
    if current == content:
        return {"path": rel, "original_sha256": digest, "content": content, "owned": True}
    return {"path": rel, "original_sha256": digest, "content": content, "owned": False}


def _unresolved(root: Path, kind: str, kwargs: dict) -> list[str]:
    items = []
    if kind not in {"cli", "desktop", "api", "service", "multi-user"}:
        items.append(f"pending project kind: {kind}")
    for path in _selector.project_files(root):
        if path.suffix in {".go", ".rs", ".java"}:
            items.append(f"unsupported stack: {path.suffix.lstrip('.')}")
            break
    if kwargs.get("graph_error"):
        items.append(f"graph error: {kwargs['graph_error']}")
    return items


def _makefile(kind: str) -> str:
    required = "required" if kind in {"api", "service", "multi-user"} else "optional"
    concurrency_check = "\tpython3 .aikit/testing/check-testing\n" if required == "required" else ""
    return (
        "# area-testing include. Root Makefile should add: -include .aikit/testing.mk\n"
        "test-unit:\n\tpython3 .aikit/testing/check-tests --tier unit\n"
        "test-integration:\n\tpython3 .aikit/testing/check-tests --tier integration\n"
        f"{concurrency_check}"
        "test-e2e:\n\tpython3 .aikit/testing/check-tests --tier e2e\n"
        "test-arch:\n\tpython3 .aikit/testing/check-tests --tier arch\n"
        "test: test-unit test-integration test-e2e test-arch\n"
        "check-testing:\n\tpython3 .aikit/testing/check-testing\n"
        f"validate: check-testing\n# concurrency: {required}\n"
    )


def _concurrency(kind: str) -> str:
    if kind in {"api", "service", "multi-user"}:
        mark, note = "PENDING", "required"
    elif kind in {"cli", "desktop"}:
        mark, note = "OPTIONAL", "optional"
    else:
        mark, note = "PENDING", "pending kind"
    return (
        f"# shared-state concurrency template ({kind}, {note}). Status: {mark}\n"
        "import unittest\n\n"
        "class SharedState(unittest.TestCase):\n"
        "    def test_two_users_do_not_clobber(self):\n"
        f"        self.skipTest({note!r} + ': implement a real shared-state concurrency test')\n"
    )


_BRIEF = """# Testing delegation brief

Integrate smart selection with the project's existing runner, pre-commit and
pre-push hooks, and CI jobs; reuse its suites, not a second runner. Acceptance:

- Pre-commit selects from the staged index; pre-push selects from the actual
  pushed base-to-tip range. Exercise both hooks and their exit status in fixtures.
- Build a Python import graph or a JavaScript/TypeScript module graph as appropriate;
  for other stacks, use the detected stack's graph where supported. Dynamic or
  unresolved edges and unsupported stacks fall back conservatively to the full suite.
- A diff touching component A runs only A's tests and the tests of its dependents.
- A shared machinery change runs the full suite.
- An unmapped file runs the full suite.
- A docs-only diff runs no tests beyond the doc checks.
- A graph error, stale fingerprint, unresolved rename, ambiguous multi-ref push
  or failed git diff runs the full suite, never zero tests.
- Selection covers the project's existing architecture tests, real end-to-end
  tests and CI jobs; demonstrate these run through the existing infrastructure.
- Report selected and total tests and measured duration. Report time saved only
  against a comparable measured full-suite baseline; otherwise report unknown.
- For API, service and multi-user projects, implement and run a real integration
  or end-to-end shared-state concurrency test demonstrating that simultaneous
  users do not overwrite each other's data. For CLI and desktop projects it is
  optional. Keep a required template pending until that verification exists.
"""


def _check_tests(serial: list[str] | tuple[str, ...]) -> str:
    lines = ["    # path: reason — these modules never join the worker pool"]
    for rel in serial:
        lines.append(f"    {str(rel)!r}: \"declared serial exception\",")
    body = "\n".join(lines) if serial else "    # none declared"
    return _CHECK_TESTS.replace("    # __SERIAL__", body)


_CHECK_TESTS = r'''#!/usr/bin/env python3
"""Project-local test selector and parallel runner. Stdlib only. Never evals project text."""
import argparse, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import selector

MAX_SHARE = 0.40
# Tests that cannot run beside other modules. Add a path and a reason.
SERIAL = {
    # __SERIAL__
}

def share():
    raw = os.environ.get("AREA_TEST_CPU_SHARE")
    if not raw:
        return MAX_SHARE
    try:
        requested = float(raw)
    except ValueError:
        return MAX_SHARE
    if 0 < requested < MAX_SHARE:
        return requested
    return MAX_SHARE

def cpus():
    process = getattr(os, "process_cpu_count", None)
    if process is not None:
        count = process()
        if isinstance(count, int) and count > 0:
            return count
    affinity = getattr(os, "sched_getaffinity", None)
    if affinity is not None:
        return len(affinity(0)) or 1
    return os.cpu_count() or 1

def workers(n):
    return max(1, min(n, int(share() * cpus())))

def ci_range():
    github = any(key.startswith("GITHUB_") for key in os.environ)
    gitlab = any(key.startswith("GITLAB_") for key in os.environ) or any(
        key in os.environ for key in ("CI_PIPELINE_SOURCE", "CI_COMMIT_BRANCH",
                                      "CI_COMMIT_BEFORE_SHA", "CI_COMMIT_SHA")
    )
    if github == gitlab:
        return None
    if github:
        if (os.environ.get("GITHUB_EVENT_NAME") != "push"
                or not os.environ.get("GITHUB_REF", "").startswith("refs/heads/")
                or os.environ.get("GITHUB_REF") == "refs/heads/"):
            return None
        try:
            with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as event:
                payload = json.load(event)
            base, tip = payload["before"], payload["after"]
        except (OSError, KeyError, ValueError, TypeError):
            return None
    else:
        if os.environ.get("CI_PIPELINE_SOURCE") != "push" or not os.environ.get("CI_COMMIT_BRANCH"):
            return None
        base, tip = os.environ.get("CI_COMMIT_BEFORE_SHA"), os.environ.get("CI_COMMIT_SHA")
    if not all(isinstance(sha, str) and re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", sha)
               and int(sha, 16) for sha in (base, tip)) or len(base) != len(tip):
        return None
    return [base, tip]

def main(argv):
    if "--share-only" in argv:
        print(share())
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("--tier", choices=("unit", "integration", "e2e", "arch"))
    parser.add_argument("--changed", action="append")
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--push", nargs=2, metavar=("BASE", "TIP"))
    parser.add_argument("--ci", action="store_true")
    parser.add_argument("--dry-modules", action="store_true")
    parser.add_argument("--modules", nargs="+")
    args = parser.parse_args(argv)
    root = Path.cwd()
    if args.ci:
        if args.push or args.staged or args.changed is not None or args.modules or args.tier:
            parser.error("--ci cannot be combined with test selection options")
        args.push = ci_range()
    tests = selector._test_files(root)
    selection = None
    if args.modules is not None:
        modules = args.modules
        reason = "explicit modules"
    elif args.staged or args.push or args.changed is not None:
        options = {"scope": "staged"} if args.staged else (
            {"scope": "push", "push_range": args.push} if args.push else {"changed": args.changed}
        )
        selection = selector._select(root, selector._changed(root, options), options, None)
        modules, reason = selection["tests"], selection["reason"]
    else:
        modules, reason = tests, "full suite"
    if args.tier:
        modules = [m for m in modules if tier(m) == args.tier]
        tests = [m for m in tests if tier(m) == args.tier]
    if args.dry_modules:
        if reason not in {"mapped", "no changes", "docs-only", "explicit modules", "full suite"}:
            print(f"full suite: {reason}", file=sys.stderr)
        print("\n".join(modules))
        return 0
    if selection is not None and selection["mode"] == "docs":
        return check_docs(root, args)
    if ((selection is not None and selection["mode"] == "full" and selection["total"] == 0)
            or (args.ci and selection is None and not tests)):
        print(f"full suite unavailable: no tests discovered ({reason})", file=sys.stderr)
        return 1
    if args.ci:
        try:
            arch_code = subprocess.run([sys.executable, "scripts/check-arch.py"], cwd=root,
                                       check=False).returncode
        except OSError as exc:
            print(f"architecture check failed: {exc}", file=sys.stderr)
            return 1
        if arch_code:
            return arch_code
    started = time.monotonic()
    serial = [m for m in modules if m in SERIAL]
    parallel = [m for m in modules if m not in SERIAL]
    code = _run(parallel, workers(len(parallel) or 1))
    serial_code = _run(serial, 1)
    code = code or serial_code
    print(f"selected {len(modules)}/{len(tests)} ({reason}); saved unknown")
    print(f"duration {time.monotonic() - started:.3f}")
    return code

def check_docs(root, args):
    started = time.monotonic()
    try:
        if args.staged:
            commands = [["git", "diff", "--check", "--cached"]]
        elif args.push:
            commands = [["git", "diff", "--check", *args.push, "--"]]
        else:
            commands = []
            for name in args.changed:
                path = root / name
                if Path(name).is_absolute() or path.is_symlink() or not path.is_file():
                    print(f"cannot check document: {name}", file=sys.stderr)
                    return 1
                if not path.resolve().is_relative_to(root.resolve()):
                    print(f"document outside project: {name}", file=sys.stderr)
                    return 1
                commands.append(["git", "diff", "--no-index", "--check", "--", os.devnull, name])
        for command in commands:
            code = subprocess.run(command, cwd=root, check=False).returncode
            if code and not (code == 1 and "--no-index" in command):
                return code
    except OSError as exc:
        print(f"doc check failed: {exc}", file=sys.stderr)
        return 1
    finally:
        tests = selector._test_files(root)
        if args.tier:
            tests = [m for m in tests if tier(m) == args.tier]
        print(f"selected 0/{len(tests)} (docs-only); saved unknown")
        print(f"duration {time.monotonic() - started:.3f}")
    return 0

def tier(module):
    parts = Path(module).parts
    name = Path(module).name
    if "integration" in parts or "integration" in name:
        return "integration"
    if "e2e" in parts or "e2e" in name:
        return "e2e"
    if "arch" in parts or "arch" in name:
        return "arch"
    return "unit"

def _run(modules, count):
    def command(module):
        if module.endswith(".py"):
            parent = Path(module).parent
            return [
                sys.executable, "-m", "unittest", "discover",
                "-s", str(parent), "-p", Path(module).name,
            ]
        return ["node", "--test", module]
    def run(module):
        command_args = command(module)
        try:
            return subprocess.run(command_args, check=False).returncode
        except OSError as exc:
            print(exc, file=sys.stderr)
            return 1
    with ThreadPoolExecutor(max_workers=count) as pool:
        results = list(pool.map(run, modules))
    return next((code for code in results if code), 0)

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
'''


_CHECK_TESTING = r'''#!/usr/bin/env python3
"""Verify runner share, serial exceptions and the concurrency template. Stdlib only."""
import unittest
from pathlib import Path

MAX_SHARE = 0.40

def main():
    here = Path(__file__).resolve().parent
    runner = (here / "check-tests").read_text(encoding="utf-8")
    if "MAX_SHARE = 0.40" not in runner or "SERIAL" not in runner:
        print("runner configuration missing")
        return 1
    mk = (here.parent / "testing.mk").read_text(encoding="utf-8")
    if "check-testing" not in mk or "validate" not in mk:
        print("check-testing is not in validate")
        return 1
    template = (here / "test_concurrency.py").read_text(encoding="utf-8")
    kind_file = here / "project-kind"
    kind = kind_file.read_text(encoding="utf-8").strip() if kind_file.exists() else ""
    if kind not in {"cli", "desktop", "api", "service", "multi-user"}:
        print("pending or unrecognized project kind is not compliant")
        return 1
    required = kind in {"api", "service", "multi-user"}
    kind_line = [line for line in mk.splitlines() if line.startswith("# concurrency:")]
    if kind_line != [f"# concurrency: {'required' if required else 'optional'}"]:
        print("concurrency requirement does not match project kind")
        return 1
    if not required:
        print("optional concurrency template")
        return 0
    if "PENDING" in template:
        print("pending concurrency template is required and not implemented")
        return 1
    if "IMPLEMENTED" not in template:
        print("pending required template")
        return 1
    try:
        suite = unittest.defaultTestLoader.discover(str(here), pattern="test_concurrency.py")
        result = unittest.TextTestRunner().run(suite)
    except SystemExit:
        print("concurrency template exited during discovery or execution")
        return 1
    if not (result.testsRun and result.wasSuccessful()
            and not result.skipped and not result.expectedFailures):
        print("required concurrency template did not pass without skips")
        return 1
    print("ok")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
'''


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[1] if argv and len(argv) > 1 else ".")
    json.dump(propose(root), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
