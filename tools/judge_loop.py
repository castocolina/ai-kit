#!/usr/bin/env python3
"""Skill-judge loop: build judge prompts, record lane verdicts, check the records.

Usage (from a git checkout, or pass --root):
  judge_loop.py prompt --loop L --round N --judge J --skill S [--skill S ...] --out DIR
                [--judge-package DIR]
  judge_loop.py ingest --lane-dir DIR --records DIR
  judge_loop.py check RECORDS [--skills S ...] [--judges J ...] [--gate] [--require-current]
  judge_loop.py report RECORDS (also writes RECORDS/facts.json, the evals and test-module
                snapshot the report reads)
  judge_loop.py pool --loop L --probe-dir DIR --records DIR [--judges J ...] [--native ID]
                (the first two usable judges in list order, or one with a note; no usable
                judge exits 1; --native ID keeps the old native fallback for old loops)
  judge_loop.py count --loop L --records DIR [--skill S ...] [--no-jev] [--client PATH]
                [--judge-package DIR]
  count bases each skill on its latest prior loop's lowest valid percent and worst verdict
  (inputs.json only when no earlier loop judged it); report and check --gate fail a round whose
  lowest percent is more than 7.0 points under that base.
Exit codes: 0 ok, 1 an invalid, missing or mis-pinned verdict or a refused ingest, 2 usage.
Stdlib only; the staged-test mapper is loaded beside this file by path.
"""

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, NamedTuple

PREFIX = "judge-loop:"
DIMS = tuple(f"D{i}" for i in range(1, 9))
VERDICT_KEYS = frozenset({"skill", "judge", "rubric_version", "spec_sha", "scores", "max",
                          "total", "max_total", "percent", "grade", "findings"})
FINDING_KEYS = frozenset({"id", "dimension", "severity", "file", "line", "evidence", "fix"})
SEVERITIES = frozenset({"critical", "high", "medium", "low"})
STATUS_PREFIX = "AIKIT-XAI "
CODE_SUFFIXES = (".py", ".mjs", ".cjs", ".js", ".sh")
NON_PACKAGE_DIRS = frozenset({"scripts", "references", "evals"})
NO_TEST_LINE = "no script test found"
SAFE_SKILL = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LOOP_RE = re.compile(r"\d+(?:\.\d+)*")
ROUND_DIR_RE = re.compile(r"r\d+")
SHA40 = re.compile(r"[0-9a-f]{40}")
JEV_ENTRY_REL = os.path.join("jev-fast-decision", "scripts", "jev_review.py")
CLASSIFIER_ENTRY_REL = os.path.join("decisions-classifier", "scripts", "jev_review.py")
JUDGE_SKILL = "skill-judge"
# Installed-skill lookup copy (29 D-13); tests/test_arch.py compares it with jev's reference.md.
SKILLS_ROOTS = (
    ("CLAUDE_CONFIG_DIR", ".claude", "skills"),
    (None, ".agents", "skills"),
    ("XDG_CONFIG_HOME", ".config", "opencode/skills"),
    ("CURSOR_CONFIG_DIR", ".cursor", "skills"),
    ("PI_CODING_AGENT_DIR", ".pi/agent", "skills"),
)


class JudgeLoopError(Exception):
    """A refusal or a bad input; main prints it and returns 1."""


class NoTrackedSkillFiles(JudgeLoopError):
    """Git successfully found no indexed files for a skill."""


class PromptRequest(NamedTuple):
    loop: str
    number: int
    judge: str
    skill: str
    out: Path


class CheckOptions(NamedTuple):
    skills: tuple[str, ...] = ()
    judges: tuple[str, ...] = ()
    gate: bool = False
    require_current: bool = False


# ─── roots and the installed skill-judge ──────────────────────────────────────

def find_root(override, cwd=None):
    """The repository root: `override` when given, else git's toplevel of `cwd`."""
    if override is not None:
        return Path(override).resolve()
    try:
        proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd,
                              capture_output=True, text=True, check=False)
    except OSError as exc:
        raise JudgeLoopError(f"cannot run git: {exc}") from exc
    if proc.returncode != 0:
        raise JudgeLoopError("not inside a git repository; pass --root")
    return Path(proc.stdout.strip()).resolve()


def skills_roots(env, own_root):
    """Skills dirs to search, in lookup order: `own_root` first, then the SKILLS_ROOTS rows."""
    home = env.get("HOME", "~")
    roots = [own_root] if own_root else []
    for variable, fallback, suffix in SKILLS_ROOTS:
        base = (env.get(variable, "").strip() if variable else "") or os.path.join(home, fallback)
        roots.append(os.path.join(base, suffix))
    return [os.path.expanduser(root) for root in roots]


def find_judge_package(root, env, override):
    """The skill-judge package: `override` when given, else the first installed copy found."""
    if override is not None:
        return Path(override).resolve()
    for base in skills_roots(env, str(root / "skills")):
        candidate = Path(base) / JUDGE_SKILL
        if (candidate / "references" / "rubric.md").is_file():
            return candidate
    raise JudgeLoopError("no installed skill-judge found; pass --judge-package")


def read_pin(package):
    """(rubric_version, spec_sha) from the first two lines of references/rubric.md."""
    lines = (Path(package) / "references" / "rubric.md").read_text(encoding="utf-8").splitlines()
    version = re.fullmatch(r"rubric_version: (\d+)", lines[0]) if lines else None
    sha = re.fullmatch(r"spec_sha: ([0-9a-f]{40})", lines[1]) if len(lines) > 1 else None
    if version is None or sha is None:
        raise JudgeLoopError("rubric has no rubric_version/spec_sha pin lines")
    return int(version.group(1)), sha.group(1)


def embedded_files(package):
    """SKILL.md, the rubric, the spec files its source column cites, then the verdict schema."""
    package = Path(package)
    rubric = (package / "references" / "rubric.md").read_text(encoding="utf-8")
    sources = []
    for line in rubric.splitlines():
        if re.match(r"\| D\d+ \|", line):
            for part in line.split("|")[4].split(";"):
                rel = part.strip().split("#", 1)[0]
                if rel and rel not in sources:
                    sources.append(rel)
    files = ["SKILL.md", "references/rubric.md", *sources, "references/verdict.schema.json"]
    for rel in files:
        if not (package / rel).is_file():
            raise JudgeLoopError(f"embedded file missing from the skill-judge package: {rel}")
    return files


# ─── the skill under judgment ─────────────────────────────────────────────────

def skill_files(root, name):
    """The git-tracked files under skills/<name>/, sorted, as root-relative POSIX paths."""
    if not SAFE_SKILL.fullmatch(name):
        raise JudgeLoopError(f"bad skill name {name!r}")
    proc = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", f"skills/{name}/"],
                          capture_output=True, check=False)
    if proc.returncode != 0:
        raise JudgeLoopError(f"git ls-files failed for skill {name}")
    files = sorted(os.fsdecode(raw) for raw in proc.stdout.split(b"\0") if raw)
    if not files:
        raise NoTrackedSkillFiles(f"no tracked files for skill {name}")
    return files


def _digest_lines(pairs):
    """sha256 over `<sha256 of file bytes>  <path>\\n` of each (path, bytes) pair, in order."""
    lines = "".join(hashlib.sha256(data).hexdigest() + "  " + rel + "\n" for rel, data in pairs)
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def skill_digest(root, name):
    """sha256 over `<sha256 of file bytes>  <path>\\n` of each tracked file of the skill."""
    return _digest_lines((rel, (Path(root) / rel).read_bytes()) for rel in skill_files(root, name))


def ships_code(root, name):
    """True when the skill has runnable code at its root or under scripts/, or a package folder."""
    prefix = f"skills/{name}/"
    for part in (rel[len(prefix):] for rel in skill_files(root, name)):
        pieces = part.split("/")
        if part.endswith(CODE_SUFFIXES) and (len(pieces) == 1 or pieces[0] == "scripts"):
            return True
        if len(pieces) == 2 and pieces[1] == "__init__.py" and pieces[0] not in NON_PACKAGE_DIRS:
            return True
    return False


def _load_mapper():
    """tools/staged_mapper.py, loaded beside this file by path (never from the repo root)."""
    path = Path(__file__).resolve().with_name("staged_mapper.py")
    spec = importlib.util.spec_from_file_location("staged_mapper", path)
    if spec is None or spec.loader is None:
        raise JudgeLoopError(f"cannot load {path.name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_module_index(root):
    """The staged-mapper index of the root's tests/ folder; building it is the slow part."""
    mapper = _load_mapper()
    try:
        return mapper.build_index(Path(root))
    except mapper.MapperError as exc:
        raise JudgeLoopError(str(exc)) from exc


def module_list(root, name, index=None):
    """The test modules the commit hook runs when the skill changes, as sorted tests/<stem>.py."""
    if index is None:
        index = build_module_index(root)
    mapper = _load_mapper()
    try:
        found = mapper.covering_modules(index, f"skills/{name}/SKILL.md")
    except mapper.MapperError as exc:
        raise JudgeLoopError(str(exc)) from exc
    return sorted("tests/" + module.removeprefix("tests.") + ".py" for module in found)


def _json_file(root, rel):
    """The parsed JSON of a repo-relative file, None when absent; malformed JSON is named."""
    path = Path(root) / rel
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise JudgeLoopError(f"{rel}: malformed eval file") from exc


def _queries_ok(queries):
    return isinstance(queries, list) and all(
        isinstance(item, dict) and isinstance(item.get("should_trigger"), bool)
        for item in queries)


def tree_facts(root, name, index):
    """One skill's eval and test facts as the working tree holds them now."""
    evals_rel = f"skills/{name}/evals/evals.json"
    queries_rel = f"skills/{name}/evals/trigger-queries.json"
    evals = _json_file(root, evals_rel)
    queries = _json_file(root, queries_rel)
    evals_ok = isinstance(evals, dict) and isinstance(evals.get("evals"), list)
    if evals is not None and not evals_ok:
        raise JudgeLoopError(f"{evals_rel}: malformed eval file")
    if queries is not None and not _queries_ok(queries):
        raise JudgeLoopError(f"{queries_rel}: malformed eval file")
    return {
        "evals": None if evals is None else len(evals["evals"]),
        "queries": None if queries is None else len(queries),
        "near_misses": None if queries is None else sum(not q["should_trigger"] for q in queries),
        "modules": module_list(root, name, index=index),
    }


def facts_snapshot(root, inputs):
    """The facts of every judged skill, read once from the tree; report writes them beside it."""
    index = build_module_index(root)
    return {"schema": 1, "skills": {name: tree_facts(root, name, index)
                                    for name in _report_order(inputs)}}


def load_facts(records):
    """The facts snapshot beside the records, or None when report has not written one."""
    path = Path(records) / FACTS_NAME
    if not path.is_file():
        return None
    data = _load_json(path)
    if not (isinstance(data, dict) and isinstance(data.get("skills"), dict)):
        raise JudgeLoopError(f"{FACTS_NAME}: malformed; {REPORT_HINT}")
    return data


# ─── the prompt ───────────────────────────────────────────────────────────────

def judge_slug(judge):
    """A file-name-safe form of a judge id (`cli-a:model-a` becomes `cli-a_model-a`)."""
    slug = re.sub(r"[^A-Za-z0-9._-]", "_", judge or "")
    if not re.search(r"[A-Za-z0-9]", slug):
        raise JudgeLoopError(f"bad judge id {judge!r}")
    return slug


def text_sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _rule_1():
    return ("1. The skill-judge package is embedded below, byte for byte: its SKILL.md, "
            "references/rubric.md, every spec file the rubric's source column cites, and "
            "references/verdict.schema.json. These copies replace every step that says to read "
            "a file under references/; do not open those files.")


def _rule_2(skill):
    return (f"2. The skill to judge is the directory skills/{skill}/ under the repository root. "
            "Read its SKILL.md and any other file in that directory the rubric needs, with "
            "read-only tools only; never modify a file.")


def _rule_3():
    return ("3. Script tests live flat in tests/test_*.py, not in tests/skills/<name>/. This "
            "reading replaces every mention of tests/skills/<name>/ in the embedded files.")


def _rule_5():
    return ("5. A skill ships runnable code when it has a tracked .py, .mjs, .cjs, .js or .sh "
            "file at its root or under scripts/, or a top-level folder holding __init__.py; .txt "
            "templates and references/ do not count. Score D7 of a skill that ships runnable code "
            "with the 5/5/5 split (output evals, trigger queries, a script test), the script-test "
            "part on the modules in rule 4. Score D7 of a skill with no runnable code with the "
            "8/7 split; the modules in rule 4 are then context only and not scored.")


def _rule_6():
    return ("6. Attribution is required content: lines that credit an original author, an "
            "upstream source, an inspiration or a license never count against any dimension, "
            "and no finding may propose removing or shortening them.")


def _rule_7(judge, skill):
    return ("7. Output: print exactly one verdict JSON object on one line and nothing else (no "
            "Markdown, no code fence, no commentary). Set \"judge\" to "
            f"\"{judge}\" and \"skill\" to \"{skill}\". Set \"file\" in each finding to a path "
            "relative to the repository root.")


def _embed(rel, text, after_end=""):
    """One embedded block: the file text between its markers, then `after_end` and a blank line."""
    body = text if text.endswith("\n") else text + "\n"
    return (f"===== BEGIN EMBEDDED FILE skill-judge/{rel} sha256={text_sha(text)} =====\n"
            f"{body}===== END EMBEDDED FILE skill-judge/{rel} =====\n{after_end}\n")


def _read_blocks(package):
    """(rel, text) for every embedded file, each decoded from its exact bytes."""
    return [(rel, (Path(package) / rel).read_bytes().decode("utf-8"))
            for rel in embedded_files(package)]


def build_probe(judge, codes, blocks):
    """The probe prompt: one `PROBE PART <n>: <code>` line after each embedded file. Pure."""
    head = (
        f"You are judge `{judge}`. This is a probe, not a judging run.\n"
        "The skill-judge package is embedded below. Do not judge anything and do not open any "
        "file.\n"
        "Right after each END EMBEDDED FILE marker there is one line PROBE PART <n>: <code>. "
        "Reply with exactly one word: AIKIT-SENTINEL, then a hyphen and each code in order "
        "(AIKIT-SENTINEL-<code 1>-<code 2>-...). Print nothing else.\n\n"
    )
    parts = [head]
    for number, ((rel, text), code) in enumerate(zip(blocks, codes, strict=True), start=1):
        parts.append(_embed(rel, text, f"PROBE PART {number}: {code}\n"))
    parts.append("Reply now with only that word.\n")
    return "".join(parts)


def write_probe(package, judge, out):
    """Write the probe prompt and its one-word expected answer; returns the lane folder."""
    blocks = _read_blocks(package)
    codes = [secrets.token_hex(4) for _ in blocks]
    lane = Path(out) / judge_slug(judge)
    lane.mkdir(parents=True, exist_ok=True)
    (lane / "prompt.md").write_bytes(build_probe(judge, codes, blocks).encode("utf-8"))
    (lane / "token").write_text("AIKIT-SENTINEL-" + "-".join(codes) + "\n", encoding="utf-8")
    return lane


def build_prompt(judge, skill, modules, blocks):
    """The judge prompt: the rules, then each (rel, text) block byte for byte. Pure."""
    head = [
        f"You are judge `{judge}`. Judge this skill: {skill}",
        "",
        "Rules for this run. They replace the matching steps of the embedded skill-judge files:",
        _rule_1(),
        _rule_2(skill),
        _rule_3(),
        f"4. Script test modules for this skill: {', '.join(modules) or NO_TEST_LINE}",
        _rule_5(),
        _rule_6(),
        _rule_7(judge, skill),
        "",
    ]
    return "\n".join(head) + "\n" + "".join(_embed(rel, text) for rel, text in blocks)


def write_lane_prompt(root, package, request):
    """Write prompt.md and manifest.json for one judge and one skill; returns the lane folder."""
    skill_files(root, request.skill)  # validates the skill name before any path is built
    if not LOOP_RE.fullmatch(request.loop):
        raise JudgeLoopError(f"bad loop id {request.loop!r}")
    if request.number < 1:
        raise JudgeLoopError("round must be 1 or more")
    blocks = _read_blocks(package)
    modules = module_list(root, request.skill)
    prompt = build_prompt(request.judge, request.skill, modules, blocks)
    rubric_version, spec_sha = read_pin(package)
    manifest = {
        "schema": 1,
        "loop": request.loop,
        "skill": request.skill,
        "round": request.number,
        "judge": request.judge,
        "digest": skill_digest(root, request.skill),
        "rubric_version": rubric_version,
        "spec_sha": spec_sha,
        "embedded": [{"path": rel, "sha256": text_sha(text)} for rel, text in blocks],
        "modules": modules,
        "ships_code": ships_code(root, request.skill),
        "prompt_sha256": text_sha(prompt),
    }
    lane = (Path(request.out) / request.loop / request.skill / f"r{request.number}"
            / judge_slug(request.judge))
    lane.mkdir(parents=True, exist_ok=True)
    (lane / "prompt.md").write_bytes(prompt.encode("utf-8"))
    atomic_write_json(lane / "manifest.json", manifest)
    return lane


# ─── lane output and verdicts ─────────────────────────────────────────────────

def parse_status_line(line):
    """The `key=value` tokens of an `AIKIT-XAI ` line, or None for anything else."""
    if not line.startswith(STATUS_PREFIX):
        return None
    return dict(token.split("=", 1) for token in line.split() if "=" in token)


def last_status_line(text):
    """The last `AIKIT-XAI ` line of a lane's stderr, or None."""
    found = [line.rstrip() for line in text.splitlines() if line.startswith(STATUS_PREFIX)]
    return found[-1] if found else None


def lane_ok(fields):
    """True for a status line that reports a finished, clean review lane."""
    return bool(fields) and (fields.get("status") == "ok" and fields.get("exit") == "0"
                             and fields.get("tree") == "clean")


def verdict_lines(text):
    """The stripped lines of a lane's stdout that hold a verdict object, in any key order.

    A line that starts with {"skill" but does not parse still counts, so ingest reports it as
    "not JSON" instead of "no verdict line".
    """
    found = []
    for line in (raw.strip() for raw in text.splitlines()):
        if line.startswith('{"skill"'):
            found.append(line)
        elif line.startswith("{"):
            with contextlib.suppress(ValueError):
                obj = json.loads(line)
                if isinstance(obj, dict) and "skill" in obj and "judge" in obj:
                    found.append(line)
    return found


def grade_of(pct):
    for floor, grade in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if pct >= floor:
            return grade
    return "F"


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _shape_error(v):
    for name in ("scores", "max"):
        d = v[name]
        if not isinstance(d, dict) or set(d) != set(DIMS) or not all(
                _is_int(x) and x >= 0 for x in d.values()):
            return name + " is not exactly D1..D8 integers"
    if not all(_is_int(v[key]) for key in ("total", "max_total", "rubric_version")):
        return "total, max_total and rubric_version must be integers"
    return None


def _arith_errors(v):
    errs = []
    scored, maxed = sum(v["scores"].values()), sum(v["max"].values())
    if scored != v["total"]:
        errs.append(f"sum(scores) {scored} != total {v['total']}")
    if maxed != v["max_total"]:
        errs.append(f"sum(max) {maxed} != max_total {v['max_total']}")
    if any(v["scores"][d] > v["max"][d] for d in DIMS):
        errs.append("a score exceeds its max")
    return errs


def _grade_errors(v):
    if not isinstance(v["percent"], (int, float)) or v["max_total"] <= 0:
        return ["percent or max_total unusable"]
    pct = round(v["total"] / v["max_total"] * 100, 1)
    errs = []
    if v["percent"] != pct:
        errs.append(f"percent {v['percent']} != {pct}")
    if v["grade"] != grade_of(pct):
        errs.append(f"grade {v['grade']} != {grade_of(pct)}")
    return errs


def _finding_ok(f):
    return (isinstance(f, dict) and set(f) == FINDING_KEYS
            and f["severity"] in SEVERITIES and f["dimension"] in DIMS
            and (f["line"] is None or (_is_int(f["line"]) and f["line"] >= 1))
            and all(isinstance(f[key], str) and f[key]
                    for key in ("id", "file", "evidence", "fix")))


def _finding_errors(v):
    findings = v["findings"]
    if not isinstance(findings, list):
        return ["findings is not a list"]
    if not all(_finding_ok(f) for f in findings):
        return ["a finding is malformed"]
    ids = [f["id"] for f in findings]
    errs = [f"duplicate finding id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    covered = {f["dimension"] for f in findings}
    errs += [f"{d} is below its max but has no finding" for d in DIMS
             if v["scores"][d] < v["max"][d] and d not in covered]
    return errs


def validate_verdict(v, pin):
    """Errors of one verdict object: its exact keys, arithmetic, grade, pin and findings."""
    if not isinstance(v, dict) or set(v) != VERDICT_KEYS:
        return ["keys are not exactly the schema's"]
    shape = _shape_error(v)
    if shape:
        return [shape]
    errs = []
    if not isinstance(v["spec_sha"], str) or not SHA40.fullmatch(v["spec_sha"]):
        errs.append("spec_sha is not 40 hex")
    if (v["rubric_version"], v["spec_sha"]) != tuple(pin):
        errs.append("rubric_version/spec_sha differ from the manifest")
    return errs + _arith_errors(v) + _grade_errors(v) + _finding_errors(v)


def atomic_write_json(path, data):
    """Write `data` as JSON through a temp file and os.replace; the temp file goes on failure."""
    atomic_write_text(path, json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def atomic_write_text(path, text):
    """Write `text` through a temp file and os.replace; the temp file goes on failure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        # any failure (an unencodable character, an interrupt) must not leave the temp file
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def record_path(records, loop, skill, number, judge):
    return Path(records) / "verdicts" / loop / skill / f"r{number}" / f"{judge_slug(judge)}.json"


def _text_or_empty(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def finding_path_errors(verdict, root):
    """Each finding's file must sit under the root and exist; each line must be inside the file."""
    base = Path(root).resolve()
    errs = []
    for finding in verdict["findings"]:
        target = (base / finding["file"]).resolve()
        if not target.is_relative_to(base):
            errs.append(f"finding {finding['id']} file escapes the repository: {finding['file']}")
        elif not target.is_file():
            errs.append(f"finding {finding['id']} file does not exist: {finding['file']}")
        elif finding["line"] is not None:
            count = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
            if finding["line"] > count:
                errs.append(f"finding {finding['id']} line {finding['line']} is beyond the "
                            f"file's {count} lines")
    return errs


def _refuse_mismatch(verdict, manifest):
    """Refusals that stop an ingest before anything is written: another judge, skill or pin."""
    if verdict.get("judge") != manifest["judge"]:
        raise JudgeLoopError(f"verdict judge {verdict.get('judge')!r} is not the lane's judge "
                             f"{manifest['judge']!r}")
    if verdict.get("skill") != manifest["skill"]:
        raise JudgeLoopError(f"verdict skill {verdict.get('skill')!r} is not the lane's skill "
                             f"{manifest['skill']!r}")
    pin = (verdict.get("rubric_version"), verdict.get("spec_sha"))
    if pin != (manifest["rubric_version"], manifest["spec_sha"]):
        raise JudgeLoopError("verdict rubric_version/spec_sha differ from the manifest pin")


def _read_verdict(lane, manifest, root):
    """(verdict line, verdict, error) of a usable lane; refusals raise before any write."""
    verdicts = verdict_lines(_text_or_empty(lane / "lane.out"))
    if len(verdicts) != 1:
        return None, None, ("no verdict line" if not verdicts else "more than one verdict line")
    try:
        verdict = json.loads(verdicts[0])
    except json.JSONDecodeError:
        return verdicts[0], None, "verdict line is not JSON"
    _refuse_mismatch(verdict, manifest)
    errors = validate_verdict(verdict, (manifest["rubric_version"], manifest["spec_sha"]))
    errors = errors or finding_path_errors(verdict, root)
    return verdicts[0], verdict, (errors[0] if errors else None)


def _lane_usable(lane, status, native_note):
    """(usable, error): a native lane needs its lane.out; any other lane needs a clean status."""
    if native_note is not None:
        if (lane / "lane.out").is_file():
            return True, None
        return False, "native lane has no lane.out"
    if lane_ok(parse_status_line(status) if status else None):
        return True, None
    return False, f"lane is not usable: {status or 'no AIKIT-XAI line'}"


def _new_record(manifest):
    record: dict[str, Any] = dict(manifest)
    record.update(substitute=None, attempts=[], verdict=None)
    return record


def _load_record(path, manifest):
    """The record to extend, or a new one; a record with a verdict or another judge is refused."""
    if not path.is_file():
        return _new_record(manifest)
    record = _load_record_file(path)
    if record.get("verdict") is not None:
        raise JudgeLoopError("a verdict is already recorded for this round; "
                             "a re-judge adds a round")
    if record.get("judge") != manifest["judge"]:
        raise JudgeLoopError(f"record {path.name} belongs to judge {record.get('judge')!r}, "
                             f"not {manifest['judge']!r}")
    if (record.get("digest"), record.get("prompt_sha256")) != (manifest["digest"],
                                                               manifest["prompt_sha256"]):
        raise JudgeLoopError("the lane's prompt or skill digest differs from the recorded round; "
                             "a changed skill is judged in a new round")
    return record


def ingest(lane_dir, records, root, native_note=None, substitute=None):
    """Record one lane's outcome with its manifest, status line and verdict; returns the message.

    A usable lane whose verdict passes is recorded with the verdict. Any other lane is recorded
    as an attempt with its error and no verdict. The refusals raise before anything is written.
    """
    lane = Path(lane_dir)
    manifest = json.loads((lane / "manifest.json").read_text(encoding="utf-8"))
    status = None if native_note is not None else last_status_line(
        _text_or_empty(lane / "lane.err"))
    usable, error = _lane_usable(lane, status, native_note)
    verdict_line, verdict = None, None
    if usable:
        verdict_line, verdict, error = _read_verdict(lane, manifest, root)
    path = record_path(records, manifest["loop"], manifest["skill"], manifest["round"],
                       manifest["judge"])
    record = _load_record(path, manifest)
    record["attempts"].append({"status_line": status, "note": native_note, "lane_ok": usable,
                               "verdict_line": verdict_line, "error": error})
    if error is None:
        record["verdict"] = verdict
    if substitute is not None:
        record["substitute"] = substitute
    atomic_write_json(path, record)
    if error is None:
        return f"verdict recorded: {path}"
    return f"attempt recorded without a verdict ({error}): {path}"


# ─── the checker ──────────────────────────────────────────────────────────────

def loop_key(name):
    """Sort key of a loop name: '32' < '32.1' < '32.2' < '33'."""
    return tuple(int(part) for part in name.split("."))


ROUND_CAP = 3
RECORD_KEYS = frozenset({"schema", "loop", "skill", "round", "judge", "digest", "rubric_version",
                         "spec_sha", "embedded", "modules", "ships_code", "prompt_sha256",
                         "substitute", "attempts", "verdict"})
# the record fields check, report and ingest read as these types
RECORD_TYPES = (("skill", str), ("judge", str), ("digest", str), ("round", int),
                ("prompt_sha256", str), ("attempts", list))
REFUTATION_FIELDS = ("finding", "location", "command", "output")
SERIOUS = ("critical", "high")
REPORT_NAME = "REJUDGE.md"
FACTS_NAME = "facts.json"
EVALS_HEADER = ["Skill", "evals.json", "Trigger queries", "Near-misses", "Test modules",
                "Brought to the bar by"]
REPORT_HINT = "run: python3 tools/judge_loop.py report <records>"
REPORT_HEADER = "\n".join([
    "# Re-judge report",
    "",
    "Generated by `python3 tools/judge_loop.py report`; never edit it by hand. "
    "`python3 tools/judge_loop.py check` regenerates it from the records beside it and compares "
    "the bytes.",
    "",
    "Each judged skill's verdict here is its base for the batch phases' regression check; older "
    "bases are history (32 D-12).",
])
JUDGED_HEADER = ["Skill", "Batch", "Loop", "Round", "Rounds", "Judges", "Why this many",
                 "Worst percent", "Worst grade", "Critical", "High", "Refuted", "Bar", "Spread",
                 "Digest"]
VERDICT_HEADER = ["Skill", "Loop", "Round", "Judge", "Lane status", "Substitute", "Score",
                  "Percent", "Grade", "Critical", "High"]
COUNT_HEADER = ["Skill", "Loop", "Last v4 percent", "Critical", "High", "Base commit", "Source",
                "jev", "Count", "Reasons"]
PROBE_HEADER = ["Judge", "Probe", "Status line", "Reason"]
REFUTED_HEADER = ["Loop", "Skill", "Round", "Judge", "Finding", "Location", "Command",
                  "Observed output", "Counted"]


class _Latest(NamedTuple):
    """The latest loop's last round, as the skill line and the bar gate need it."""
    loop: str
    number: int
    rounds: int
    valid: list
    order: list
    worst: dict
    bar: tuple


def _skill_dir(records, loop, skill):
    return Path(records) / "verdicts" / loop / skill


def _loop_names(records):
    """The loop folder names under verdicts/, in loop order."""
    top = Path(records) / "verdicts"
    if not top.is_dir():
        return []
    names = [p.name for p in top.iterdir() if p.is_dir() and LOOP_RE.fullmatch(p.name)]
    return sorted(names, key=loop_key)


def _loop_skills(records, loop):
    return sorted(p.name for p in (Path(records) / "verdicts" / loop).iterdir() if p.is_dir())


def _loop_files(records):
    """(loop, loop record) for each loops/<loop>.json, in loop order."""
    top = Path(records) / "loops"
    if not top.is_dir():
        return []
    stems = [p.stem for p in top.glob("*.json") if LOOP_RE.fullmatch(p.stem)]
    return [(loop, read_loop_file(records, loop)) for loop in sorted(stems, key=loop_key)]


def latest_loop(records, skill):
    """The highest loop folder that holds the skill, or None."""
    loops = [name for name in _loop_names(records) if _skill_dir(records, name, skill).is_dir()]
    return loops[-1] if loops else None


def round_numbers(records, loop, skill):
    """The N of every r<N> folder of the skill in the loop, sorted."""
    folder = _skill_dir(records, loop, skill)
    if not folder.is_dir():
        return []
    return sorted(int(p.name[1:]) for p in folder.iterdir()
                  if p.is_dir() and ROUND_DIR_RE.fullmatch(p.name))


def _record_files(records, loop, skill, number):
    folder = _skill_dir(records, loop, skill) / f"r{number}"
    return sorted(folder.glob("*.json")) if folder.is_dir() else []


def _load_record_file(path):
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise JudgeLoopError(f"{path}: cannot read a judge record ({exc})") from exc
    missing = RECORD_KEYS - set(record) if isinstance(record, dict) else RECORD_KEYS
    if missing:
        raise JudgeLoopError(f"{path}: not a judge record "
                             f"(missing {', '.join(sorted(missing))})")
    wrong = [key for key, kind in RECORD_TYPES
             if not isinstance(record[key], kind) or isinstance(record[key], bool)]
    wrong += [key for key in ("verdict", "substitute")
              if record[key] is not None and not isinstance(record[key], dict)]
    if isinstance(record["attempts"], list) and not all(
            isinstance(item, dict) for item in record["attempts"]):
        wrong.append("attempts item")
    if wrong:
        raise JudgeLoopError(f"{path}: not a judge record (wrong type: {', '.join(wrong)})")
    return record


def load_round(records, loop, skill, number):
    """The records of one round in file-name order; a file that is not a judge record raises."""
    return [_load_record_file(path) for path in _record_files(records, loop, skill, number)]


def load_refutations(records, loop):
    """The refutation entries of a loop, or [] when the loop has none."""
    path = Path(records) / "refutations" / f"{loop}.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise JudgeLoopError(f"{path}: not valid JSON ({exc})") from exc
    if not isinstance(data, list):
        raise JudgeLoopError(f"{path}: refutations must be a JSON list")
    return data


def refuted_ids(refutations, skill, number, judge, verdict):
    """Finding ids that complete refutation entries name for this judge's round."""
    own = {finding["id"] for finding in verdict["findings"]}
    refuted = set()
    for entry in refutations:
        if not isinstance(entry, dict):
            continue
        if (entry.get("skill"), entry.get("round"), entry.get("judge")) != (skill, number, judge):
            continue
        if not all(isinstance(entry.get(key), str) and entry[key] for key in REFUTATION_FIELDS):
            continue
        if entry["finding"] in own:
            refuted.add(entry["finding"])
    return refuted


def judge_bar(verdict, refuted):
    """(rank, clause): 2 with no critical or high finding left, 1 at grade B or better, else 0."""
    open_serious = [f for f in verdict["findings"]
                    if f["severity"] in SERIOUS and f["id"] not in refuted]
    if not open_serious:
        return 2, "met: no critical or high finding"
    if round(verdict["percent"] * 10) >= BAR_TENTHS:
        return 1, "met: grade B or better"
    return 0, "not met"


def judge_order(pool, judges):
    """The one judge order: pool members, pool judges, the native id, then other judges sorted."""
    named = [*pool.get("members", []), *pool.get("judges", []), pool.get("native")]
    order = []
    for judge in named:
        if isinstance(judge, str) and judge not in order:
            order.append(judge)
    order += sorted(j for j in set(judges) if j not in order)
    return order


def _record_bar(record, refutations):
    """(rank, clause) of one scored record, with its complete refutations applied."""
    refuted = refuted_ids(refutations, record["skill"], record["round"], record["judge"],
                          record["verdict"])
    return judge_bar(record["verdict"], refuted)


def worst_record(recs, refutations, order):
    """The worst scored record: lowest bar rank, then lowest percent, then earliest in `order`."""
    scored = [r for r in recs if r.get("verdict") is not None]
    if not scored:
        return None

    def key(record):
        return (_record_bar(record, refutations)[0], round(record["verdict"]["percent"] * 10),
                order.index(record["judge"]))

    return min(scored, key=key)


def _count(verdict, severity):
    return sum(f["severity"] == severity for f in verdict["findings"])


def _max_count(scored, severity):
    return max((_count(r["verdict"], severity) for r in scored), default=None)


def _refuted_serious(record, refutations):
    verdict = record["verdict"]
    serious = {f["id"] for f in verdict["findings"] if f["severity"] in SERIOUS}
    found = refuted_ids(refutations, record["skill"], record["round"], record["judge"], verdict)
    return len(serious & found)


def _spread(scored):
    """The gap between two judges' percents to one decimal; None unless exactly two judged."""
    if len(scored) != 2:
        return None
    first, second = (round(r["verdict"]["percent"] * 10) for r in scored)
    return f"{abs(first - second) / 10:.1f}"


def _pct(value):
    return None if value is None else f"{float(value):.1f}"


def _cell(value):
    text = "-" if value is None or value == "" else str(value)
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def _table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(_cell(cell) for cell in row) + " |" for row in rows]
    return lines


def _report_order(inputs):
    """The judged skills in report order: batch number tuple, then name."""
    return sorted(inputs["skills"], key=lambda n: (loop_key(inputs["skills"][n]["batch"]), n))


def _round_state(records, loop, skill):
    """The skill's last round in one loop, with its order, valid verdicts and worst record.

    Only verdicts that validate are ranked (`valid`, `worst`); `scored` holds every verdict.
    None when the loop has no round for the skill.
    """
    numbers = round_numbers(records, loop, skill)
    if not numbers:
        return None
    data = read_loop_file(records, loop)
    recs = load_round(records, loop, skill, numbers[-1])
    order = judge_order(data.get("pool") or {}, [r["judge"] for r in recs])
    recs.sort(key=lambda r: order.index(r["judge"]))
    refutations = load_refutations(records, loop)
    scored = [r for r in recs if r.get("verdict") is not None]
    valid = [r for r in scored if not _verdict_errors(r)]
    return {"loop": loop, "numbers": numbers, "data": data, "recs": recs, "order": order,
            "refutations": refutations, "scored": scored, "valid": valid,
            "worst": worst_record(valid, refutations, order)}


def _last_round(records, skill):
    """The skill's latest loop and last round, shared by report and check; None without one."""
    loop = latest_loop(records, skill)
    return None if loop is None else _round_state(records, loop, skill)


def _loop_pin(records, loop, skill):
    """The (rubric_version, spec_sha) pin of the skill's last round in a loop, or None."""
    numbers = round_numbers(records, loop, skill)
    recs = load_round(records, loop, skill, numbers[-1]) if numbers else []
    return (recs[0]["rubric_version"], recs[0]["spec_sha"]) if recs else None


def prior_worst(records, skill, loop, pin=None):
    """(prior loop, round state) of the newest loop below `loop` that ranked the skill, or None.

    Only a loop judged on the same rubric pin gives a base: percents from another rubric
    version are not comparable. `pin` is the rubric's own pin (count runs before the loop has
    records); without it the loop's records give it."""
    pin = pin or _loop_pin(records, loop, skill)
    for prior in reversed(_loop_names(records)):
        if loop_key(prior) >= loop_key(loop) or not _skill_dir(records, prior, skill).is_dir():
            continue
        state = _round_state(records, prior, skill)
        if state is None or state["worst"] is None:
            continue
        worst = state["worst"]
        if pin is None or (worst["rubric_version"], worst["spec_sha"]) == pin:
            return prior, state
    return None


def lowest_percent(valid):
    """The lowest percent of a non-empty list of valid scored records."""
    return min(r["verdict"]["percent"] for r in valid)


# the count base fields check compares; judged_at is provenance only
BASE_COMPARED = ("percent", "critical", "high", "source")


def _base_signals(skill, prior_loop, state):
    """The count base a prior loop's round gives: its lowest percent and its worst verdict."""
    worst = state["worst"]
    source = (f"verdicts/{prior_loop}/{skill}/r{state['numbers'][-1]}/"
              f"{judge_slug(worst['judge'])}.json")
    return {"percent": lowest_percent(state["valid"]),
            "critical": _count(worst["verdict"], "critical"),
            "high": _count(worst["verdict"], "high"), "source": source}


def _git_bytes(root, args, data=None):
    """The stdout bytes of one git call, or None on a non-zero exit."""
    proc = subprocess.run(["git", "-C", str(root), *args], input=data, capture_output=True,
                          check=False)
    return proc.stdout if proc.returncode == 0 else None


def _blob_entries(listing):
    """(path, sha) of each blob in a NUL-separated `git ls-tree -z` listing, in order."""
    entries = []
    for entry in listing.split(b"\0"):
        meta, _tab, path = entry.partition(b"\t")
        fields = meta.split()
        if path and len(fields) == 3 and fields[1] == b"blob":
            entries.append((os.fsdecode(path), fields[2].decode("ascii")))
    return entries


def _batch_bodies(out, count):
    """The `count` object bodies of a `git cat-file --batch` output, or None when malformed."""
    bodies, pos = [], 0
    for _ in range(count):
        end = out.find(b"\n", pos)
        header = out[pos:end].split() if end >= 0 else []
        if len(header) != 3 or header[1] != b"blob":
            return None
        size = int(header[2])
        bodies.append(out[end + 1:end + 1 + size])
        pos = end + 2 + size
    return bodies


def digest_at(root, commit, name):
    """The skill digest of skills/<name>/ as committed at `commit`, or None when unreadable."""
    if not (BASE_RE.fullmatch(commit) and SAFE_SKILL.fullmatch(name)):
        return None
    listing = _git_bytes(root, ["ls-tree", "-r", "-z", commit, "--", f"skills/{name}/"])
    entries = _blob_entries(listing) if listing is not None else []
    if not entries:
        return None
    request = "".join(sha + "\n" for _path, sha in entries).encode("ascii")
    out = _git_bytes(root, ["cat-file", "--batch"], request)
    bodies = _batch_bodies(out, len(entries)) if out is not None else None
    if bodies is None:
        return None
    return _digest_lines(sorted(zip((path for path, _sha in entries), bodies, strict=True)))


def base_commit(root, digest, name):
    """The newest commit touching skills/<name>/ whose skill digest is `digest`, or None."""
    if digest is None or not SAFE_SKILL.fullmatch(name):
        return None
    log = _git_bytes(root, ["log", "--format=%H", "--", f"skills/{name}/"]) or b""
    for sha in log.decode("ascii", "replace").split():
        if digest_at(root, sha, name) == digest:
            return sha
    return None


def prior_base(root, records, skill, loop, pin=None):
    """The count base for `skill` at `loop` from its prior loop's worst round, or None."""
    found = prior_worst(records, skill, loop, pin)
    if found is None:
        return None
    prior_loop, state = found
    judged_at = base_commit(root, state["worst"]["digest"], skill)
    return {**_base_signals(skill, prior_loop, state), "judged_at": judged_at}


def with_base(entry, base):
    """The skill's inputs entry, with last_v4 replaced by its prior loop's base when one exists."""
    return entry if base is None else {**entry, "last_v4": base}


def _judged_state(records, name, inputs):
    """One judged skill's latest loop, last round, count record and worst record."""
    last = _last_round(records, name)
    if last is None:
        raise JudgeLoopError(f"{name}: no verdict records")
    if len(last["valid"]) != len(last["scored"]):
        raise JudgeLoopError(f"{name}: an invalid verdict in loop {last['loop']}; run check")
    counts = last["data"].get("counts") or {}
    if name not in counts:
        raise JudgeLoopError(f"{name}: no count record in loops/{last['loop']}.json")
    return {"name": name, "batch": inputs["skills"][name]["batch"], "loop": last["loop"],
            "rounds": len(last["numbers"]), "number": last["numbers"][-1], "recs": last["recs"],
            "scored": last["valid"], "refutations": last["refutations"],
            "count": counts[name], "worst": last["worst"],
            "prior": prior_worst(records, name, last["loop"])}


def _judged_row(state):
    scored, worst, count = state["scored"], state["worst"], state["count"]
    judged = len({r["judge"] for r in scored})
    judges = str(judged)
    if count["count"] == 2 and judged == 1:
        judges += " (second judge unavailable)"
    pct = grade = digest = None
    bar = "not judged"
    if worst is not None:
        pct, grade = worst["verdict"]["percent"], worst["verdict"]["grade"]
        digest = worst["digest"][:12]
        bar = bar_with_base(worst, state["refutations"], scored, state["prior"])[1]
    reasons = "; ".join(count["reasons"])
    refuted = sum(_refuted_serious(r, state["refutations"]) for r in scored)
    return [state["name"], state["batch"], state["loop"], state["number"], state["rounds"],
            judges, f"{count['count']}: {reasons}", _pct(pct), grade,
            _max_count(scored, "critical"), _max_count(scored, "high"), refuted, bar,
            _spread(scored), digest]


def _verdict_row(state, record):
    attempts = record.get("attempts") or []
    last = attempts[-1] if attempts else {}
    status = last.get("status_line") or last.get("note")
    verdict = record.get("verdict")
    if verdict is None and last.get("error"):
        # a clean lane whose verdict failed ingest shows status=ok; the error is the failure
        status = f"{status or '-'}; error: {last['error']}"
    sub = record.get("substitute")
    substitute = f"replaces {sub.get('replaces')}: {sub.get('reason')}" if sub else None
    score = "not judged" if verdict is None else f"{verdict['total']}/{verdict['max_total']}"
    pct = grade = crit = high = None
    if verdict is not None:
        pct, grade = verdict["percent"], verdict["grade"]
        crit, high = _count(verdict, "critical"), _count(verdict, "high")
    return [state["name"], state["loop"], state["number"], record["judge"], status, substitute,
            score, _pct(pct), grade, crit, high]


def _count_row(state):
    count = state["count"]
    last = count["last_v4"]
    jev = count.get("jev") or {}
    pct = crit = high = base = source = None
    if last is not None:
        pct, crit, high = last["percent"], last["critical"], last["high"]
        base, source = last["judged_at"], last["source"]
    return [state["name"], state["loop"], _pct(pct), crit, high, base, source, jev.get("note"),
            count["count"], "; ".join(count["reasons"])]


def _pin_lines(records):
    lines = []
    for loop in _loop_names(records):
        pins = set()
        for skill in _loop_skills(records, loop):
            for number in round_numbers(records, loop, skill):
                pins |= {(r["rubric_version"], r["spec_sha"])
                         for r in load_round(records, loop, skill, number)}
        lines += [f"Rubric: loop {loop}: version {version}, spec_sha {sha}"
                  for version, sha in sorted(pins)]
    return lines


def _pool_lines(records):
    lines = ["## Judge pool"]
    for loop, data in _loop_files(records):
        pool = data.get("pool")
        if not isinstance(pool, dict):
            continue
        entries = [*pool.get("probes", []), *pool.get("substitutes", [])]
        if not all(isinstance(e, dict) and "judge" in e for e in entries):
            raise JudgeLoopError(f"loops/{loop}.json: a pool probe or substitute has no judge")
        probes = [[p["judge"], "usable" if p.get("usable") else "unusable", p.get("status_line"),
                   p.get("reason")] for p in pool.get("probes", [])]
        subs = [f"{s['judge']}: {s.get('reason')}" for s in pool.get("substitutes", [])]
        members = ", ".join(pool.get("members", []))
        lines += ["", f"### Loop {loop}", "", *_table(PROBE_HEADER, probes), "",
                  f"Members: {members}", f"Substitutes: {'; '.join(subs) or 'none'}"]
        if pool.get("notes"):
            lines.append(f"Notes: {'; '.join(pool['notes'])}")
    return lines


def _history_lines(states, inputs):
    rows = []
    for state in states:
        old = inputs["skills"][state["name"]]["old_score"]
        rows.append([state["name"], old["value"] if old else "none on record",
                     old["source"] if old else None])
    return ["## History: last 120-point results", "",
            "The 120-point rubric is retired; these results are history only and enter no grade "
            "or bar column.", "", *_table(["Skill", "Last result", "Source"], rows)]


def _refutation_entries(records):
    """(loop, entry) for every refutation file, in loop order, entries in file order."""
    top = Path(records) / "refutations"
    if not top.is_dir():
        return []
    stems = []
    for path in top.glob("*.json"):
        if not LOOP_RE.fullmatch(path.stem):
            raise JudgeLoopError(f"refutations/{path.name}: the file name is not a loop id")
        stems.append(path.stem)
    return [(loop, entry) for loop in sorted(stems, key=loop_key)
            for entry in load_refutations(records, loop)]


def _counted(records, loop, entry):
    """True when the entry's refutation applies to a finding of its judge's verdict."""
    skill, number, judge = entry.get("skill"), entry.get("round"), entry.get("judge")
    if not (isinstance(skill, str) and SAFE_SKILL.fullmatch(skill) and isinstance(number, int)
            and isinstance(judge, str)):
        return False
    for record in load_round(records, loop, skill, number):
        if (record["judge"] == judge and record.get("verdict") is not None
                and not _verdict_errors(record)):
            return bool(refuted_ids([entry], skill, number, judge, record["verdict"]))
    return False


def _refuted_lines(records):
    entries = _refutation_entries(records)
    if not entries:
        return ["## Refuted findings", "", "None."]
    rows = [[loop, entry.get("skill"), entry.get("round"), entry.get("judge"),
             entry.get("finding"), entry.get("location"), entry.get("command"),
             entry.get("output"), "yes" if _counted(records, loop, entry) else "no"]
            for loop, entry in entries]
    rows.sort(key=lambda row: (loop_key(row[0]), *(str(cell) for cell in row[1:5])))
    return ["## Refuted findings", *_table(REFUTED_HEADER, rows)]


def _brought_by(name, inputs, state, has_evals):
    """The phase that brings a skill to the bar: '-' when it has evals and meets the bar."""
    worst = state["worst"]
    meets = worst is not None and bar_with_base(
        worst, state["refutations"], state["scored"], state["prior"])[0] != 0
    if has_evals and meets:
        return "-"
    return (inputs["skills"][name].get("deferred") or {}).get("text") or "not named"


def _evals_row(name, row, deferred):
    evals, queries, near_misses = row["evals"], row["queries"], row["near_misses"]
    return [name,
            "none" if evals is None else f"{evals} evals",
            str(queries) if queries is not None else "none",
            str(near_misses) if near_misses is not None else "none",
            len(row["modules"]), deferred]


def _evals_lines(records, states, inputs):
    """The Evals and tests section, read from the facts snapshot beside the records."""
    facts = load_facts(records)
    if facts is None:
        return ["## Evals and tests", "", f"No facts snapshot; {REPORT_HINT}"]
    rows, module_lines = [], []
    for state in states:
        name = state["name"]
        if name not in facts["skills"]:
            raise JudgeLoopError(f"{FACTS_NAME} has no entry for {name}; {REPORT_HINT}")
        row = facts["skills"][name]
        deferred = _brought_by(name, inputs, state, row["evals"] is not None)
        rows.append(_evals_row(name, row, deferred))
        module_lines.append(f"- {name}: {', '.join(row['modules']) or NO_TEST_LINE}")
    return ["## Evals and tests", *_table(EVALS_HEADER, rows), "", *module_lines]


def render_report(records):
    """The report text, a pure function of the records folder (no git, no clock, no path)."""
    records = Path(records)
    inputs = load_inputs(records)
    states = [_judged_state(records, name, inputs) for name in _report_order(inputs)]
    verdict_rows = [_verdict_row(s, record) for s in states for record in s["recs"]]
    count_rows = [_count_row(s) for s in states]
    excluded = [[name, reason] for name, reason in sorted(inputs["excluded"].items())]
    sections = [
        REPORT_HEADER,
        "\n".join(_pin_lines(records)),
        "\n".join(["## Judged skills",
                   *_table(JUDGED_HEADER, [_judged_row(s) for s in states])]),
        "\n".join(["## Verdicts", *_table(VERDICT_HEADER, verdict_rows)]),
        "\n".join(["## Judge count inputs", *_table(COUNT_HEADER, count_rows)]),
        "\n".join(_evals_lines(records, states, inputs)),
        "\n".join(_pool_lines(records)),
        "\n".join(["## Excluded skills", *_table(["Skill", "Reason"], excluded)]),
        "\n".join(_history_lines(states, inputs)),
        "\n".join(_refuted_lines(records)),
    ]
    return "\n\n".join(section for section in sections if section) + "\n"


def _default_judges(records):
    """Every loop's pool judges plus its native id, first-seen order."""
    judges = []
    for _loop, data in _loop_files(records):
        pool = data.get("pool")
        if not isinstance(pool, dict):
            continue
        for judge in [*pool.get("judges", []), pool.get("native")]:
            if isinstance(judge, str) and judge not in judges:
                judges.append(judge)
    return judges


def _verdict_errors(record):
    """The validator's errors for a record's verdict, plus a judge or skill that differs."""
    verdict = record["verdict"]
    errors = validate_verdict(verdict, (record["rubric_version"], record["spec_sha"]))
    if not errors and (verdict.get("judge"), verdict.get("skill")) != (record["judge"],
                                                                       record["skill"]):
        errors.append("verdict judge or skill differs from the record")
    return errors


def _record_problems(path, record, skill, number, judges):
    judge = record["judge"]
    tag = f"{skill} r{number} {judge}"
    problems = []
    if path.name != f"{judge_slug(judge)}.json":
        problems.append(f"{tag}: file {path.name} is not {judge_slug(judge)}.json")
    if judge not in judges:
        problems.append(f"{tag}: judge {judge} is not in the judge list")
    if record.get("verdict") is not None:
        problems += [f"{tag}: {error}" for error in _verdict_errors(record)]
    return problems


def _round_problems(records, loop, skill, number, judges):
    paths = _record_files(records, loop, skill, number)
    recs = load_round(records, loop, skill, number)
    problems = []
    for path, record in zip(paths, recs, strict=True):
        problems += _record_problems(path, record, skill, number, judges)
    if len({r["digest"] for r in recs}) > 1:
        problems.append(f"{skill}: loop {loop} round {number} records judged different skill text")
    return problems


def _loop_problems(records, loop, skill, judges):
    """The round folders of one loop run r1..rN, and every record of every round is valid."""
    numbers = round_numbers(records, loop, skill)
    last = numbers[-1] if numbers else 0
    problems = []
    if numbers != list(range(1, last + 1)):
        problems.append(f"{skill}: loop {loop} rounds are not r1..r{last}")
    for number in numbers:
        problems += _round_problems(records, loop, skill, number, judges)
    return problems


def _count_problems(records, loop, skill, inputs):
    """The loop's count record matches its base and the rule reproduces it. Git-free by design."""
    counts = read_loop_file(records, loop).get("counts") or {}
    if skill not in counts:
        return [f"{skill}: no count record in loops/{loop}.json"]
    record = counts[skill]
    found = prior_worst(records, skill, loop)
    if found is None:
        last = inputs["skills"][skill]["last_v4"]
        if record.get("last_v4") != last:
            return [f"{skill}: count inputs differ from inputs.json"]
    else:
        expected_base = _base_signals(skill, *found)
        last = record.get("last_v4") or {}
        if any(last.get(key) != expected_base[key] for key in BASE_COMPARED):
            return [f"{skill}: count inputs differ from the prior loop's base"]
    jev = record.get("jev") or {}
    expected = final_count(deterministic_count(last), jev.get("level"), jev.get("note", ""))
    if expected != (record.get("count"), record.get("reasons")):
        return [f"{skill}: recorded count differs from the rule's output"]
    return []


def _check_latest(records, inputs, skill):
    """(latest, problems): the latest loop's last round, or None when it gives no line."""
    last = _last_round(records, skill)
    if last is None:
        return None, [f"{skill}: no verdict records"]
    loop, numbers = last["loop"], last["numbers"]
    problems = _count_problems(records, loop, skill, inputs)
    if not last["scored"]:
        problems.append(f"{skill}: not judged (no verdict in loop {loop} round {numbers[-1]})")
        return None, problems
    worst = last["worst"]
    if worst is None:
        return None, problems
    bar = bar_with_base(worst, last["refutations"], last["valid"],
                        prior_worst(records, skill, loop))
    latest = _Latest(loop, numbers[-1], len(numbers), last["valid"], last["order"], worst, bar)
    return latest, problems


def _retired_skill(root, skill):
    """Recognize a committed deletion only when HEAD and the working tree have no skill."""
    if os.path.lexists(Path(root) / "skills" / skill / "SKILL.md"):
        return False
    tree = _git_bytes(root, ["ls-tree", "-r", "HEAD", "--", f"skills/{skill}/"])
    if tree is None:
        raise JudgeLoopError(f"git ls-tree failed for skill {skill}")
    if tree:
        return False
    log = _git_bytes(root, ["log", "HEAD", "--full-history", "--no-renames", "--diff-filter=D",
                            "-1", "--format=%H", "--", f"skills/{skill}/SKILL.md"])
    if log is None:
        raise JudgeLoopError(f"git log failed for skill {skill}")
    return bool(SHA40.fullmatch(log.decode("ascii", "replace").strip()))


def _latest_line(root, skill, latest, opts):
    """(line, problems, notes): the skill line, the bar gate and the digest state."""
    problems, notes = [], []
    if latest.bar[0] == 0 and opts.gate:
        problems.append(f"{skill}: bar not met")
    try:
        try:
            current = latest.worst["digest"] == skill_digest(root, skill)
            digest_state = "current" if current else "stale"
        except NoTrackedSkillFiles:
            if not _retired_skill(root, skill):
                raise
            digest_state = "archived (no live digest)"
    except JudgeLoopError as exc:
        return None, [*problems, str(exc)], notes
    if digest_state == "archived (no live digest)" and opts.require_current:
        problems.append(f"{skill}: no live digest (skill retired)")
    elif digest_state == "stale" and opts.require_current:
        problems.append(f"{skill}: stale digest")
    elif digest_state == "stale":
        notes.append(f"{skill}: stale digest (the skill changed after loop {latest.loop} "
                     f"round {latest.number})")
    valid = sorted(latest.valid, key=lambda r: latest.order.index(r["judge"]))
    worst = latest.worst["verdict"]
    line = (f"{skill}: loop {latest.loop} round {latest.number} (rounds {latest.rounds}); "
            f"judges {', '.join(r['judge'] for r in valid)}; "
            f"worst {worst['percent']:.1f} {worst['grade']}; "
            f"critical {_max_count(valid, 'critical')}; high {_max_count(valid, 'high')}; "
            f"bar {latest.bar[1]}; digest {digest_state}")
    if latest.rounds > ROUND_CAP:
        line += "; over the cap"
    return line, problems, notes


def _check_skill(root, records, inputs, skill, opts):
    """(line, problems, notes) for one skill: every loop's rounds, then the latest loop's line."""
    if skill not in inputs["skills"]:
        return None, [f"{skill}: not in inputs.json"], []
    problems, notes = [], []
    for loop in _loop_names(records):
        if not _skill_dir(records, loop, skill).is_dir():
            continue
        problems += _loop_problems(records, loop, skill, opts.judges)
        rounds = len(round_numbers(records, loop, skill))
        if rounds > ROUND_CAP:
            text = f"{skill}: loop {loop} ran {rounds} rounds, over the cap of {ROUND_CAP}"
            (problems if opts.gate else notes).append(text)
    latest, found = _check_latest(records, inputs, skill)
    problems += found
    if latest is None:
        return None, problems, notes
    line, more, noted = _latest_line(root, skill, latest, opts)
    return line, problems + more, notes + noted


def _report_problems(records, problems):
    """The committed REJUDGE.md must equal a fresh render byte for byte."""
    path = Path(records) / REPORT_NAME
    if not path.is_file():
        problems.append(f"REJUDGE.md not found; {REPORT_HINT}")
        return
    try:
        fresh = render_report(records)
    except JudgeLoopError as exc:
        problems.append(f"REJUDGE.md not checked: {exc}")
        return
    except (KeyError, TypeError, ValueError) as exc:
        # a last guard: a field shape no loader check covers is still a problem line
        problems.append(f"REJUDGE.md not checked: {type(exc).__name__}: {exc}")
        return
    if path.read_bytes() != fresh.encode("utf-8"):
        problems.append(f"REJUDGE.md differs from the records; {REPORT_HINT}")


def _facts_drift(root, records, names):
    """(problems, notes): a moved tree is a note; a malformed eval file is a problem."""
    try:
        recorded = load_facts(records)
        if recorded is None:
            return [], []
        index = build_module_index(root)
        notes = []
        for name in names:
            if name not in recorded["skills"]:
                continue  # a missing entry is a problem of the report check, not a drift note
            if recorded["skills"][name] != tree_facts(root, name, index):
                notes.append(f"{name}: facts drift (evals, trigger queries or test modules "
                             f"changed after the last report; {REPORT_HINT})")
        return [], notes
    except JudgeLoopError as exc:
        return [str(exc)], []


def check(root, records, opts):
    """(lines, problems, notes) for the records: every round, each bar and digest, the report."""
    records = Path(records)
    inputs = load_inputs(records)
    judges = tuple(opts.judges) or tuple(_default_judges(records))
    opts = opts._replace(judges=judges)
    names = tuple(opts.skills) or tuple(_report_order(inputs))
    lines, problems, notes = [], [], []
    for skill in names:
        line, found, noted = _check_skill(root, records, inputs, skill, opts)
        if line is not None:
            lines.append(line)
        problems += found
        notes += noted
    _report_problems(records, problems)
    drift_problems, drift_notes = _facts_drift(root, records, names)
    return lines, problems + drift_problems, notes + drift_notes


# ─── the judge pool ───────────────────────────────────────────────────────────

POOL_SIZE = 2
SUBSTITUTE_ONE = "only one configured judge passed its probe"
SUBSTITUTE_NONE = "no configured judge passed its probe"
SUBSTITUTE_EMPTY = "judge list empty"
SINGLE_JUDGE = "only one judge passed its probe"


def _probe_files(lane):
    """(token, lane.out, lane.err) texts of a probe lane, or None when one of them is missing."""
    names = ("token", "lane.out", "lane.err")
    if not all((lane / name).is_file() for name in names):
        return None
    return tuple((lane / name).read_text(encoding="utf-8", errors="replace") for name in names)


def _probe_verdict(judge, usable, status, reason):
    return {"judge": judge, "usable": usable, "status_line": status, "reason": reason}


def probe_result(probe_dir, judge):
    """One judge's probe: usable only on a clean exit with the exact expected answer."""
    files = _probe_files(Path(probe_dir) / judge_slug(judge))
    if files is None:
        return _probe_verdict(judge, False, None, "no probe output")
    token, out, err = files
    status = last_status_line(err)
    fields = parse_status_line(status) if status else None
    if not fields:
        return _probe_verdict(judge, False, None, "no AIKIT-XAI line")
    if not lane_ok(fields):
        reason = (f"status {fields.get('status')} exit {fields.get('exit')} "
                  f"tree {fields.get('tree')}")
        return _probe_verdict(judge, False, status, reason)
    if out.strip() != token.strip():
        return _probe_verdict(judge, False, status, "answer is not the sentinel")
    return _probe_verdict(judge, True, status, "")


def _judge_pool(pool, judges, usable, results):
    """No native judge: the first two usable judges in list order; one alone is valid."""
    if not judges:
        raise JudgeLoopError(f"{SUBSTITUTE_EMPTY}; a pool needs at least one judge")
    if not usable:
        probes = "; ".join(f"{r['judge']} ({r['reason']})" for r in results)
        raise JudgeLoopError(f"no judge passed its probe: {probes}")
    members = usable[:POOL_SIZE]
    failed = [judge for judge in judges[:POOL_SIZE] if judge not in members]
    extras = [judge for judge in members if judge not in judges[:POOL_SIZE]]
    pool["members"] = members
    pool["substitutes"] = [{"judge": extra, "reason": f"replaces {down}, which failed its probe"}
                           for extra, down in zip(extras, failed, strict=False)]
    if len(members) == 1:
        pool["notes"] = [SINGLE_JUDGE]
    return pool


def choose_pool(judges, native, results):
    """The pool: the first two usable judges. With a native id (old loops), one usable judge plus
    native, else native alone; without one, a single usable judge, else a refusal."""
    if native is not None and native in judges:
        raise JudgeLoopError("the native id must not be in the judge list")
    if len(set(judges)) != len(judges):
        raise JudgeLoopError("a judge appears twice in the judge list")
    usable = [result["judge"] for result in results if result["usable"]]
    pool = {"judges": list(judges), "native": native, "probes": list(results),
            "members": [], "substitutes": []}
    if native is None:
        return _judge_pool(pool, judges, usable, results)
    if len(usable) >= POOL_SIZE:
        pool["members"] = usable[:POOL_SIZE]
        return pool
    if usable:
        reason = SUBSTITUTE_ONE
        pool["members"] = [usable[0], native]
    else:
        reason = SUBSTITUTE_EMPTY if not judges else SUBSTITUTE_NONE
        pool["members"] = [native]
    pool["substitutes"] = [{"judge": native, "reason": reason}]
    return pool


def _load_json(path):
    """The JSON value in a file; unreadable or invalid JSON raises JudgeLoopError."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise JudgeLoopError(f"{path}: not valid JSON ({exc})") from exc


def read_loop_file(records, loop):
    """The loop record <records>/loops/<loop>.json as a dict ({"loop": loop} when absent)."""
    if not LOOP_RE.fullmatch(loop):
        raise JudgeLoopError(f"bad loop id {loop!r}")
    path = Path(records) / "loops" / f"{loop}.json"
    if not path.is_file():
        return {"loop": loop}
    return _load_json(path)


def update_loop_file(records, loop, key, value):
    """Set `key` in the loop record, keeping its other keys; returns the record's path."""
    data = read_loop_file(records, loop)
    data[key] = value
    path = Path(records) / "loops" / f"{loop}.json"
    atomic_write_json(path, data)
    return path


def _cmd_pool(args, root):
    probe_dir = _abs(root, args.probe_dir)
    results = [probe_result(probe_dir, judge) for judge in args.judges]
    pool = choose_pool(args.judges, args.native, results)
    update_loop_file(_abs(root, args.records), args.loop, "pool", pool)
    for result in results:
        state = "usable" if result["usable"] else f"unusable ({result['reason']})"
        print(f"{PREFIX} probe {result['judge']}: {state}")
    for substitute in pool["substitutes"]:
        print(f"{PREFIX} substitute {substitute['judge']}: {substitute['reason']}")
    for note in pool.get("notes", []):
        print(f"{PREFIX} note: {note}")
    print(f"{PREFIX} pool {args.loop}: {', '.join(pool['members'])}")
    return 0


# ─── the judge count ──────────────────────────────────────────────────────────

JEV_INSTRUCTIONS = ("How likely is it that the change since the last judged version moves a "
                    "skill-judge score past normal run-to-run variation?")
JEV_LEVELS = ("no change likely to move the score",
              "a small move within run-to-run variation is possible",
              "a move past run-to-run variation is likely",
              "a move past run-to-run variation is near certain")
BAR_TENTHS = 800
BAND_TENTHS = 70
REGRESSION_TENTHS = 70  # a lowest percent more than 7.0 points under the prior base fails


def bar_with_base(worst, refutations, valid, prior):
    """(rank, clause) of a round's bar, with the regression limit when a prior loop judged it.

    `valid` holds the round's valid verdicts; the limit compares the lowest of them with the
    prior loop's lowest, in tenths.
    """
    rank, clause = _record_bar(worst, refutations)
    if prior is None:
        return rank, clause
    prior_loop, state = prior
    base = lowest_percent(state["valid"])
    low = lowest_percent(valid)
    if round(low * 10) < round(base * 10) - REGRESSION_TENTHS:
        return 0, (f"not met: lowest percent {low:.1f} is more than "
                   f"{REGRESSION_TENTHS / 10:.1f} points under the loop {prior_loop} "
                   f"base {base:.1f}")
    return rank, (f"{clause}; lowest percent {low:.1f}, "
                  f"loop {prior_loop} base {base:.1f}")


class JevUnavailable(Exception):
    """The jev client could not answer; the count keeps one judge and records why."""


JEV_ITEM_ID = "judge-count"
# Must exceed jev_ladder's wait for its client, CALL_TIMEOUT_SECONDS * (items + 3) + 10 = 130 s for
# one item, or a late valid answer is dropped and the client it started is orphaned.
JEV_CALL_TIMEOUT = 30 * (1 + 3) + 10 + 20
BASE_RE = re.compile(r"[0-9a-f]{7,40}")


def deterministic_count(last_v4):
    """(count, reasons) from the deterministic triggers alone: two when one applies, else one."""
    if last_v4 is None:
        return 2, ["no rubric-v4 verdict"]
    reasons = []
    if last_v4["critical"] or last_v4["high"]:
        reasons.append("last verdict had a critical or high finding")
    if abs(round(last_v4["percent"] * 10) - BAR_TENTHS) <= BAND_TENTHS:
        reasons.append(f"last percent {last_v4['percent']:.1f} is within "
                       f"{BAND_TENTHS / 10:.1f} points of {BAR_TENTHS / 10:.0f}")
    if reasons:
        return 2, reasons
    return 1, ["no deterministic trigger"]


def percent_words(percent):
    """A fixed phrase for how far the last percent sat from the pass mark, never the number."""
    distance = abs(round(percent * 10) - BAR_TENTHS)
    side = "above" if percent >= BAR_TENTHS / 10 else "below"
    if distance <= 100:
        return f"the last score sat just outside judge variation, {side} the pass mark"
    if distance <= 150:
        return f"the last score sat moderately far {side} the pass mark"
    return f"the last score sat far {side} the pass mark"


def _lines_word(count):
    if count == 0:
        return "SKILL.md unchanged"
    if count <= 10:
        return "a few SKILL.md lines changed"
    if count <= 50:
        return "a moderate SKILL.md change"
    return "a large SKILL.md change"


def _files_word(count):
    if count == 0:
        return "none"
    return "one or two files" if count <= 2 else "several files"


def change_words(rows):
    """Fixed words for the change since the judged commit; rows are (added, deleted, path)."""
    paths = [path for _added, _deleted, path in rows]
    lines = sum((added or 0) + (deleted or 0) for added, deleted, path in rows
                if path.endswith("/SKILL.md"))
    references = [p for p in paths if "/references/" in p]
    evals = [p for p in paths if "/evals/" in p and p not in references]
    scripts = [p for p in paths if p.endswith(CODE_SUFFIXES)
               and p not in references and p not in evals]
    return {"skill_md": _lines_word(lines), "references": _files_word(len(references)),
            "scripts": _files_word(len(scripts)), "evals": _files_word(len(evals))}


def jev_item(pct_word, words):
    """The one score item sent to jev: fixed instructions, levels and words; no path or name."""
    context = (f"{pct_word}; no critical or high findings; {words['skill_md']}; "
               f"reference files: {words['references']}; script files: {words['scripts']}; "
               f"eval files: {words['evals']}.")
    return {"id": JEV_ITEM_ID, "type": "score", "instructions": JEV_INSTRUCTIONS,
            "context": context, "criteria": list(JEV_LEVELS)}


def jev_level(result, item):
    """(level index, note) from a ladder document; the index is None without a usable answer."""
    items = result.get("items") if isinstance(result, dict) else None
    entry = items.get(item["id"]) if isinstance(items, dict) else None
    if not isinstance(entry, dict):
        return None, "jev gave no answer"
    decided_by = entry.get("decided_by")
    if not isinstance(decided_by, str) or decided_by == "own_reasoning":
        return None, "jev needs_fallback (own reasoning)"
    column = entry.get(decided_by)
    choice = column.get("choice") if isinstance(column, dict) else None
    if choice not in item["criteria"]:
        return None, "jev answer is not one of the levels"
    index = item["criteria"].index(choice)
    return index, f"jev level {index} ({choice}) from {decided_by}"


def final_count(det, level, note):
    """The count after jev: a deterministic two stays; level 2 or more raises one to two."""
    count, reasons = det
    if count == 2:
        return 2, list(reasons)
    if level is None:
        return 1, [*reasons, note]
    if level >= 2:
        return 2, [*reasons, f"{note}: asks for two"]
    return 1, [*reasons, f"{note}: keeps one"]


def ask_jev(item, client, run=subprocess.run):
    """Send one score item to the jev client's ladder; JevUnavailable when it cannot answer."""
    # GSD_PATH_JEV reaches the client only as the user's own session override (34 D-01); the
    # ladder sets the per-call timeout and JEV_CALLER for its client itself.
    env = dict(os.environ)
    try:
        proc = run([sys.executable, "-B", str(client), "ladder"],
                   input=json.dumps({"items": [item]}), capture_output=True, text=True,
                   timeout=JEV_CALL_TIMEOUT, check=False, env=env)
    except (OSError, subprocess.SubprocessError) as exc:
        raise JevUnavailable(f"cannot run the jev client: {exc}") from exc
    if proc.returncode != 0:
        raise JevUnavailable(f"jev client exited {proc.returncode}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise JevUnavailable("jev client output is not JSON") from exc


def find_jev_client(root, env, override):
    """The jev client: `override` when it is a file, else the first installed copy found."""
    if override is not None:
        return str(override) if Path(override).is_file() else None
    for base in skills_roots(env, str(root / "skills")):
        for relative in (CLASSIFIER_ENTRY_REL, JEV_ENTRY_REL):
            candidate = os.path.join(base, relative)
            if os.path.isfile(candidate):
                return candidate
    return None


def numstat(root, base, skill):
    """(added, deleted, path) rows of the skill's working tree since `base` (the digest hashes
    the working tree, so uncommitted edits count); None when `base` is no commit."""
    if not SAFE_SKILL.fullmatch(skill):
        raise JudgeLoopError(f"bad skill name {skill!r}")
    if not BASE_RE.fullmatch(base):
        return None
    probe = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet",
                            f"{base}^{{commit}}"], capture_output=True, text=True, check=False)
    if probe.returncode != 0:
        return None
    diff = subprocess.run(["git", "-C", str(root), "diff", "--numstat", base, "--",
                           f"skills/{skill}/"], capture_output=True, text=True, check=False)
    rows = []
    for line in diff.stdout.splitlines():
        added, deleted, path = line.split("\t", 2)
        rows.append((None if added == "-" else int(added),
                     None if deleted == "-" else int(deleted), path))
    return rows


def _ask_jev_level(root, name, last, ask, jev):
    """Fill `jev` (item, asked, level, note) for a skill whose judged commit is known."""
    rows = numstat(root, last["judged_at"], name)
    if rows is None:
        jev["note"] = f"jev input absent: base commit {last['judged_at']} not found"
        return
    item = jev_item(percent_words(last["percent"]), change_words(rows))
    jev["item"] = item
    jev["asked"] = True
    try:
        answer = ask(item)
    except (JevUnavailable, OSError, subprocess.SubprocessError, ValueError) as exc:
        jev["note"] = f"jev unavailable: {exc}"
        return
    jev["level"], jev["note"] = jev_level(answer, item)


def count_skill(root, name, entry, ask):
    """One skill's count record: the deterministic triggers, then the jev item when it applies."""
    last = entry["last_v4"]
    det = deterministic_count(last)
    jev = {"asked": False, "item": None, "level": None, "note": ""}
    if det[0] == 2:
        jev["note"] = "not asked (deterministic two)"
    elif ask is None:
        jev["note"] = "jev not asked (--no-jev)"
    elif last["judged_at"] is None:
        jev["note"] = "jev input absent: no base commit recorded"
    else:
        _ask_jev_level(root, name, last, ask, jev)
    count, reasons = final_count(det, jev["level"], jev["note"])
    return {"count": count, "reasons": reasons, "last_v4": last, "jev": jev}


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _last_ok(last):
    return (isinstance(last, dict) and _is_number(last.get("percent"))
            and _is_int(last.get("critical")) and _is_int(last.get("high"))
            and (last.get("judged_at") is None or isinstance(last.get("judged_at"), str))
            and isinstance(last.get("source"), str))


def _old_ok(old):
    return (isinstance(old, dict) and isinstance(old.get("value"), str)
            and isinstance(old.get("source"), str))


def _deferred_ok(deferred):
    return (isinstance(deferred, dict)
            and all(isinstance(deferred.get(key), str) and deferred[key]
                    for key in ("text", "source")))


def _entry_error(name, entry):
    """The shape problem of one skills entry, or None."""
    batch = entry.get("batch") if isinstance(entry, dict) else None
    if not isinstance(batch, str) or not LOOP_RE.fullmatch(batch):
        return f"skill {name} has no valid batch"
    missing = {"last_v4", "old_score"} - set(entry)
    if missing:
        return f"skill {name} lacks {', '.join(sorted(missing))}"
    if entry.get("last_v4") is not None and not _last_ok(entry["last_v4"]):
        return f"skill {name} has a malformed last_v4"
    if entry.get("old_score") is not None and not _old_ok(entry["old_score"]):
        return f"skill {name} has a malformed old_score"
    if entry.get("deferred") is not None and not _deferred_ok(entry["deferred"]):
        return f"skill {name} has a malformed deferred"
    return None


def load_inputs(records):
    """inputs.json: the skills to count and the excluded names, shape-checked; raises otherwise."""
    path = Path(records) / "inputs.json"
    if not path.is_file():
        raise JudgeLoopError(f"inputs.json is missing in {records}")
    data = _load_json(path)
    skills = data.get("skills") if isinstance(data, dict) else None
    excluded = data.get("excluded", {}) if isinstance(data, dict) else None
    if not isinstance(skills, dict) or not isinstance(excluded, dict):
        raise JudgeLoopError("inputs.json: skills and excluded must be objects")
    for name in sorted(skills):
        problem = _entry_error(name, skills[name])
        if problem:
            raise JudgeLoopError(f"inputs.json: {problem}")
    for name in sorted(excluded):
        if not isinstance(excluded[name], str) or not excluded[name]:
            raise JudgeLoopError(f"inputs.json: excluded {name} needs a reason")
    both = sorted(set(skills) & set(excluded))
    if both:
        raise JudgeLoopError(f"inputs.json: {both[0]} is in both skills and excluded")
    return {"skills": skills, "excluded": excluded}


def _chosen_skills(inputs, requested):
    """The skills to count: the requested ones (each must be a skill), else all, in batch order."""
    names = list(requested) or list(inputs["skills"])
    for name in names:
        if name not in inputs["skills"]:
            raise JudgeLoopError(f"inputs.json: no skill {name}")
    return sorted(set(names), key=lambda n: (loop_key(inputs["skills"][n]["batch"]), n))


def _ask_for(client):
    """The ask callable for count_skill: the jev client, or a refusal when none was found."""
    if client is None:
        def unavailable(_item):
            raise JevUnavailable("no jev client found")
        return unavailable
    return lambda item: ask_jev(item, client)


def _cmd_count(args, root):
    records = _abs(root, args.records)
    inputs = load_inputs(records)
    names = _chosen_skills(inputs, args.skill)
    ask = None
    if not args.no_jev:
        override = _abs(root, args.client) if args.client else None
        ask = _ask_for(find_jev_client(root, os.environ, override))
    package = _abs(root, args.judge_package) if args.judge_package else None
    pin = read_pin(find_judge_package(root, os.environ, package))
    counts = dict(read_loop_file(records, args.loop).get("counts", {}))
    for name in names:
        entry = with_base(inputs["skills"][name], prior_base(root, records, name, args.loop, pin))
        counts[name] = count_skill(root, name, entry, ask)
    update_loop_file(records, args.loop, "counts", counts)
    for name in names:
        reasons = "; ".join(counts[name]["reasons"])
        print(f"{PREFIX} count {name}: {counts[name]['count']} ({reasons})")
    return 0


# ─── command line ─────────────────────────────────────────────────────────────

def _abs(root, value):
    path = Path(value)
    return path if path.is_absolute() else root / path


def _cmd_prompt(args, root):
    override = _abs(root, args.judge_package) if args.judge_package else None
    package = find_judge_package(root, os.environ, override)
    out = _abs(root, args.out)
    if args.probe:
        print(f"{PREFIX} probe written: {write_probe(package, args.judge, out)}")
        return 0
    for skill in args.skill:
        request = PromptRequest(args.loop, args.round, args.judge, skill, out)
        print(f"{PREFIX} lane written: {write_lane_prompt(root, package, request)}")
    return 0


def _cmd_ingest(args, root):
    substitute = {"replaces": args.replaces, "reason": args.reason} if args.replaces else None
    message = ingest(_abs(root, args.lane_dir), _abs(root, args.records), root,
                     native_note=args.native_note, substitute=substitute)
    print(f"{PREFIX} {message}")
    return 0


def _cmd_check(args, root):
    opts = CheckOptions(tuple(args.skills), tuple(args.judges), args.gate, args.require_current)
    lines, problems, notes = check(root, _abs(root, args.records), opts)
    for text in lines + notes + problems:
        print(f"{PREFIX} {text}")
    return 1 if problems else 0


def _cmd_report(args, root):
    records = _abs(root, args.records)
    path = records / REPORT_NAME
    atomic_write_json(records / FACTS_NAME, facts_snapshot(root, load_inputs(records)))
    atomic_write_text(path, render_report(records))
    print(f"{PREFIX} report written: {path}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="judge_loop.py",
                                     description="Build judge prompts, record verdicts, check.")
    parser.add_argument("--root", help="repository root (default: the checkout of the cwd)")
    sub = parser.add_subparsers(dest="command")
    prompt = sub.add_parser("prompt", help="write a judge prompt and its manifest, or a probe")
    prompt.add_argument("--probe", action="store_true", help="write the probe prompt instead")
    prompt.add_argument("--loop")
    prompt.add_argument("--round", type=int)
    prompt.add_argument("--judge", required=True)
    prompt.add_argument("--skill", action="append", default=[])
    prompt.add_argument("--out", required=True)
    prompt.add_argument("--judge-package")
    ingest_p = sub.add_parser("ingest", help="record one lane's outcome")
    ingest_p.add_argument("--lane-dir", required=True)
    ingest_p.add_argument("--records", required=True)
    ingest_p.add_argument("--native-note", help="the lane is native: its note, no status line")
    ingest_p.add_argument("--replaces", help="the judge this lane substitutes for")
    ingest_p.add_argument("--reason", help="why the substitute ran (with --replaces)")
    check_p = sub.add_parser("check", help="check the verdict records")
    check_p.add_argument("records")
    check_p.add_argument("--skills", nargs="*", default=[])
    check_p.add_argument("--judges", nargs="*", default=[])
    check_p.add_argument("--gate", action="store_true")
    check_p.add_argument("--require-current", action="store_true")
    report_p = sub.add_parser("report", help="write REJUDGE.md from the records")
    report_p.add_argument("records")
    pool_p = sub.add_parser("pool", help="choose the judge pool from the probe results")
    pool_p.add_argument("--loop", required=True)
    pool_p.add_argument("--judges", nargs="*", default=[])
    pool_p.add_argument("--native", help="a native judge id as the fallback (old loops only; "
                        "without it the pool takes the first two usable judges, or one)")
    pool_p.add_argument("--probe-dir", required=True)
    pool_p.add_argument("--records", required=True)
    count_p = sub.add_parser("count", help="the judge count per skill: triggers, then jev")
    count_p.add_argument("--loop", required=True)
    count_p.add_argument("--records", required=True)
    count_p.add_argument("--skill", action="append", default=[])
    count_p.add_argument("--no-jev", action="store_true", help="keep the deterministic count")
    count_p.add_argument("--client", help="the jev client (default: the installed one)")
    count_p.add_argument("--judge-package")
    return parser


COMMANDS = {"prompt": _cmd_prompt, "ingest": _cmd_ingest, "check": _cmd_check,
            "report": _cmd_report, "pool": _cmd_pool, "count": _cmd_count}


def _check_args(parser, args):
    """The usage rules argparse cannot state alone; a violation exits 2 through the parser."""
    if args.command == "prompt":
        if args.probe and (args.skill or args.loop or args.round is not None):
            parser.error("--probe takes no --skill, --loop or --round")
        if not args.probe and not (args.skill and args.loop and args.round is not None):
            parser.error("prompt needs --loop, --round and --skill (or --probe)")
    if args.command == "ingest" and bool(args.replaces) != bool(args.reason):
        parser.error("--replaces and --reason go together")


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.error("a subcommand is required: prompt, ingest, check, report, pool or count")
    _check_args(parser, args)
    try:
        root = find_root(Path(args.root) if args.root else None)
        return COMMANDS[args.command](args, root)
    except (JudgeLoopError, OSError, ValueError) as exc:
        print(f"{PREFIX} {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
