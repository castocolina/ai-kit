"""Run each v1 curated-config subcommand once on a scratch fixture project and write 43-V1-RUN.md beside this file. Usage: python3 43-v1-run.py (no arguments)."""

import datetime
import hashlib
import json
import os
import pathlib
import pwd
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
CHECKOUT = HERE.parents[2]
ENTRYPOINT = CHECKOUT / "skills" / "ai-kit-gsd-curated-config" / "ai-kit-gsd-curated-config.py"
GSD_CORE = CHECKOUT / ".claude" / "gsd-core"
RECORD = HERE / "43-V1-RUN.md"
CHECKOUT_CONFIG = CHECKOUT / ".planning" / "config.json"
REAL_HOME_FILES = (
    ".claude/settings.json",
    ".gsd/defaults.json",
    ".config/opencode/opencode.json",
)
V1_ORDER = (
    "ensure-project",
    "apply-profile",
    "apply-critical-agents",
    "detect-execution-candidate",
    "apply-execution",
    "detect-review-candidate",
    "apply-review",
    "detect-claude-md-path",
    "apply-claude-md-path",
    "detect-frontend",
    "apply-workflow-defaults",
)
NO_PROJECT_DIR = ("detect-execution-candidate", "detect-review-candidate")
SKIP_DIRS = ("project/.claude/gsd-core", "project/.git")
TIMEOUT = 45

sys.path.insert(0, str(CHECKOUT / "skills" / "ai-kit-spec-review"))
from ai_kit_spec.detection import run_in_own_group


def stop(message: str):
    """Print a stop line and exit 2."""
    print(f"v1-run: {message}", file=sys.stderr)
    sys.exit(2)


def sha256_file(path) -> str:
    """Hex sha256 of the file's bytes."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(root: pathlib.Path) -> dict:
    """Map each regular non-symlink file under project/ and home/ to its sha256."""
    found = {}
    for top in ("project", "home"):
        for dirpath, dirnames, filenames in os.walk(root / top):
            rel_dir = pathlib.Path(dirpath).relative_to(root).as_posix()
            dirnames[:] = [
                name for name in dirnames if f"{rel_dir}/{name}" not in SKIP_DIRS
            ]
            for name in filenames:
                full = pathlib.Path(dirpath) / name
                if full.is_symlink() or not full.is_file():
                    continue
                found[full.relative_to(root).as_posix()] = sha256_file(full)
    return found


def changed(before: dict, after: dict) -> list:
    """Sorted paths whose hash differs, appeared or disappeared."""
    keys = set(before) | set(after)
    return sorted(key for key in keys if before.get(key) != after.get(key))


def output_keys(stdout: str) -> tuple:
    """Parse stdout into a key summary and the object; values are never kept."""
    stripped = stdout.strip()
    if not stripped:
        return ("empty", {})
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError:
        return ("non-JSON", {})
    if not isinstance(value, dict):
        return ("non-JSON", {})
    if not value:
        return ("no keys", value)
    summary = ", ".join(value.keys())
    if all(item is None for item in value.values()):
        summary += " (all null)"
    return (summary, value)


def text_of(obj: dict, key: str) -> str:
    """Return the string at key, or empty when it is missing or not a string."""
    value = obj.get(key)
    if isinstance(value, str):
        return value
    return ""


def real_home_mtimes(home: str) -> dict:
    """Map existing real-home tripwire files to st_mtime_ns without reading them."""
    found = {}
    for entry in REAL_HOME_FILES:
        path = os.path.join(home, entry)
        if os.path.exists(path):
            found[entry] = os.stat(path).st_mtime_ns
    return found


def fixture_pids(needles: set) -> set:
    """Return pids of this user's processes that still name the fixture."""
    matched = set()
    for name in os.listdir("/proc"):
        if not str.isdigit(name):
            continue
        pid = int(name)
        if pid == os.getpid():
            continue
        try:
            stat = os.stat(f"/proc/{pid}")
        except OSError:
            continue
        if stat.st_uid != os.getuid():
            continue
        try:
            raw = pathlib.Path(f"/proc/{pid}/cmdline").read_bytes()
            cmdline = raw.decode("utf-8", errors="replace").replace("\x00", " ")
        except OSError:
            cmdline = ""
        try:
            cwd = os.readlink(f"/proc/{pid}/cwd")
        except OSError:
            cwd = ""
        for needle in needles:
            if needle in cmdline or cwd == needle or cwd.startswith(needle + os.sep):
                matched.add(pid)
                break
    return matched


def reap_leftovers(root: pathlib.Path) -> int:
    """Stop this user's processes that still name the fixture root; return how many were signalled."""
    needles = {str(root), os.path.realpath(root)}
    pids = fixture_pids(needles)
    if not pids:
        return 0
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    deadline = time.monotonic() + 5
    while pids & fixture_pids(needles) and time.monotonic() < deadline:
        time.sleep(0.1)
    for pid in pids & fixture_pids(needles):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    return len(pids)


def node_binary() -> str:
    """Resolve node to the real executable the scratch HOME can run."""
    # a version-manager shim needs its own home folder, which the scratch HOME lacks, so the fixture links the real executable.
    shim = shutil.which("node")
    if shim is None:
        stop("node is not on PATH")
    try:
        result = run_in_own_group(
            [shim, "-p", "process.execPath"],
            timeout=30,
            capture_output=True,
            text=True,
        )
    except (subprocess.TimeoutExpired, OSError):
        stop("cannot resolve the node executable")
    path = (result.stdout or "").strip()
    if result.returncode != 0 or not os.path.isfile(path):
        stop("cannot resolve the node executable")
    return path


def build_fixture(root: pathlib.Path) -> tuple:
    """Create the scratch home, the host-free PATH and the isolated git project."""
    real_root = os.path.realpath(root)
    real_checkout = os.path.realpath(CHECKOUT)
    if os.path.commonpath([real_root, real_checkout]) == real_checkout:
        stop("fixture inside the checkout; unset TMPDIR or point it outside the repository")
    project = root / "project"
    (root / "home").mkdir()
    (root / "bin").mkdir()
    (project / ".claude").mkdir(parents=True)
    git_which = shutil.which("git")
    if git_which is None:
        stop("git is not on PATH")
    os.symlink(node_binary(), root / "bin" / "node")
    os.symlink(os.path.realpath(git_which), root / "bin" / "git")
    os.symlink(GSD_CORE, project / ".claude" / "gsd-core")
    (project / "package.json").write_text(
        json.dumps({"dependencies": {"react": "0.0.0-fixture"}}),
        encoding="utf-8",
    )
    (project / "AGENTS.md").write_text("# Fixture project\n", encoding="utf-8")
    env = {
        "PATH": str(root / "bin"),
        "HOME": str(root / "home"),
        "GSD_HOME": str(root / "home"),
        "XDG_CACHE_HOME": str(root / "home" / "xdg"),
        "XDG_CONFIG_HOME": str(root / "home" / "xdgc"),
        "AI_KIT_REFUSE_REAL_HOME": "1",
    }
    git = str(root / "bin" / "git")
    try:
        init = run_in_own_group(
            [git, "init", "-q", str(project)],
            timeout=30,
            capture_output=True,
            text=True,
            env=env,
        )
    except (subprocess.TimeoutExpired, OSError):
        stop("git init failed in the fixture")
    if init.returncode != 0:
        stop("git init failed in the fixture")
    try:
        top = run_in_own_group(
            [git, "-C", str(project), "rev-parse", "--show-toplevel"],
            timeout=30,
            capture_output=True,
            text=True,
            env=env,
        )
    except (subprocess.TimeoutExpired, OSError):
        stop("fixture not isolated")
    shown = (top.stdout or "").strip()
    if top.returncode != 0 or os.path.realpath(shown) != os.path.realpath(project):
        stop("fixture not isolated")
    return (project, env)


def _shown_argv(argv: list, project: str) -> str:
    """Render argv with the entrypoint and project path redacted."""
    parts = ["python3", "<entrypoint>", *argv[2:]]
    shown = []
    for part in parts:
        text = part.replace(project, "<project>")
        shown.append('""' if text == "" else text)
    return " ".join(shown)


def run_one(command: str, flags: list, ctx: dict) -> dict:
    """Run one v1 command, reap leftovers, and append its record row."""
    argv = [sys.executable, str(ENTRYPOINT), command, *flags]
    if command not in NO_PROJECT_DIR:
        argv.extend(["--project-dir", str(ctx["project"])])
    before = snapshot(ctx["root"])
    try:
        result = run_in_own_group(
            argv,
            timeout=TIMEOUT,
            capture_output=True,
            text=True,
            cwd=str(ctx["project"]),
            env=ctx["env"],
        )
        exit_text = str(result.returncode)
        stdout = result.stdout or ""
    except subprocess.TimeoutExpired:
        exit_text = "timeout"
        stdout = ""
    except OSError as exc:
        exit_text = "error " + type(exc).__name__
        stdout = ""
    ctx["killed"] += reap_leftovers(ctx["root"])
    after = snapshot(ctx["root"])
    summary, obj = output_keys(stdout)
    diff = changed(before, after)
    ctx["rows"].append(
        {
            "#": str(len(ctx["rows"]) + 1),
            "date": ctx["today"],
            "command": command,
            "argv": _shown_argv(argv, str(ctx["project"])),
            "exit": exit_text,
            "output keys": summary,
            "changed files": ", ".join(diff) if diff else "none",
        }
    )
    return obj


def run_all(ctx: dict) -> None:
    """Run the eleven v1 commands in order, whatever the previous exit was."""
    run_one("ensure-project", [], ctx)
    run_one("apply-profile", ["--profile", "adaptive"], ctx)
    run_one("apply-critical-agents", [], ctx)
    exe = run_one("detect-execution-candidate", [], ctx)
    exe_cli = text_of(exe, "cli")
    exe_model = text_of(exe, "model")
    if exe_cli and exe_model:
        exec_flags = ["--cli", exe_cli, "--model", exe_model]
    else:
        exec_flags = []
    run_one("apply-execution", exec_flags, ctx)
    rev = run_one("detect-review-candidate", [], ctx)
    run_one(
        "apply-review",
        ["--cli", text_of(rev, "cli"), "--model", text_of(rev, "model")],
        ctx,
    )
    md = run_one("detect-claude-md-path", [], ctx)
    run_one("apply-claude-md-path", ["--path", text_of(md, "path")], ctx)
    fe = run_one("detect-frontend", [], ctx)
    flag = "true" if fe.get("frontend_present") is True else "false"
    run_one(
        "apply-workflow-defaults",
        ["--ui-phase", flag, "--ui-review", flag],
        ctx,
    )


def render(rows: list, version: str, today: str, tail: list) -> str:
    """Render the dated record: environment paragraph, table and tail lines."""
    paragraph = (
        "Environment: scratch HOME and GSD_HOME (XDG cache and config folders inside it), "
        "a PATH holding only node and git, AI_KIT_REFUSE_REAL_HOME=1 and nothing else "
        "(no inherited GIT_ variable), and a fixture project in the system temp folder, "
        "outside this checkout, with its own `git init` run in that environment "
        "(its git toplevel checked to be itself), a `package.json` naming react and an "
        "`AGENTS.md`; its `.claude/gsd-core` links this checkout's gsd-core "
        f"{version}. Each command ran once, in the v1 path's order, as "
        "`python3 <entrypoint> ...` in its own process group with a 45 s timeout "
        "(a timed-out command's whole group is killed). That kills only the group the run "
        "started, so after every command the script also stopped any of its own processes "
        "whose command line or working folder still named the fixture; the leftover-processes "
        "line counts them. Output keys are the top-level JSON keys of stdout, never values; "
        "`(all null)` marks an object whose values are all null; changed files are paths under "
        "the fixture (`project/`) or the scratch HOME (`home/`). The real-home line compares "
        "the modification times of three user-level files (the Claude settings, the GSD "
        "defaults and the opencode config) under the passwd home folder: a tripwire, not proof "
        "that no user-level path was read or changed. The checkout-config line compares the "
        "sha256 of this checkout's `.planning/config.json`."
    )
    lines = [
        f"# v1 subcommand run record ({today})",
        "",
        paragraph,
        "",
        "| # | date | command | argv | exit | output keys | changed files |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        cells = [
            row["#"],
            row["date"],
            row["command"],
            row["argv"],
            row["exit"],
            row["output keys"],
            row["changed files"],
        ]
        escaped = [cell.replace("|", "\\|") for cell in cells]
        lines.append("| " + " | ".join(escaped) + " |")
    lines.append("")
    lines.extend(tail)
    return "\n".join(lines) + "\n"


def _home_line(before: dict, after: dict) -> str:
    """Compare real-home tripwire mtimes."""
    if before == after:
        return "real home: unchanged"
    keys = sorted(set(before) | set(after))
    changed_entries = [f"~/{key}" for key in keys if before.get(key) != after.get(key)]
    return "real home: changed: " + ", ".join(changed_entries)


def main() -> int:
    """Run the eleven commands, write the record and remove the scratch folder."""
    today = datetime.date.today().isoformat()
    if not (
        (GSD_CORE / "VERSION").is_file()
        and (GSD_CORE / "bin" / "gsd-tools.cjs").is_file()
        and ENTRYPOINT.exists()
    ):
        stop(
            "no checkout-local gsd-core at .claude/gsd-core; install it in this checkout first"
        )
    version = (GSD_CORE / "VERSION").read_text(encoding="utf-8").strip()
    real_home = pwd.getpwuid(os.getuid()).pw_dir
    home_before = real_home_mtimes(real_home)
    if CHECKOUT_CONFIG.exists():
        config_before = sha256_file(CHECKOUT_CONFIG)
    else:
        config_before = "absent"
    root = pathlib.Path(tempfile.mkdtemp(prefix="aikit-43-v1-"))
    code = 1
    try:
        project, env = build_fixture(root)
        ctx = {
            "root": root,
            "project": project,
            "env": env,
            "today": today,
            "rows": [],
            "killed": 0,
        }
        run_all(ctx)
        commands = [row["command"] for row in ctx["rows"]]
        numbers = [row["#"] for row in ctx["rows"]]
        if commands != list(V1_ORDER) or numbers != [str(i) for i in range(1, 12)]:
            stop("rows do not follow the v1 order")
        home_line = _home_line(home_before, real_home_mtimes(real_home))
        if CHECKOUT_CONFIG.exists():
            config_after = sha256_file(CHECKOUT_CONFIG)
        else:
            config_after = "absent"
        if config_after == config_before:
            config_line = "checkout config: unchanged"
        else:
            config_line = "checkout config: changed"
        if ctx["killed"] == 0:
            leftover_line = "leftover processes: none"
        else:
            leftover_line = f"leftover processes: {ctx['killed']} killed"
        text = render(
            ctx["rows"], version, today, [leftover_line, home_line, config_line]
        )
        banned = (
            str(root),
            os.path.realpath(root),
            str(CHECKOUT),
            real_home,
            os.path.realpath(real_home),
        )
        for item in banned:
            if item and item in text:
                stop("record holds a machine path")
        RECORD.write_text(text, encoding="utf-8")
        print("v1-run: wrote 43-V1-RUN.md")
        if home_line == "real home: unchanged" and config_line == "checkout config: unchanged":
            code = 0
    finally:
        late = reap_leftovers(root)
        if late > 0:
            print(
                f"v1-run: {late} leftover processes killed at cleanup",
                file=sys.stderr,
            )
        shutil.rmtree(root)
        if not root.exists():
            print("v1-run: scratch removed")
    return code


if __name__ == "__main__":
    sys.exit(main())
