"""Tests for skills/ai-kit-gsd-spec-discuss/scripts (phase_range.py, edge_floor.py).

The skill's scripts never call jev: decision help is the `decisions-advisor` skill's, asked by
the orchestrator (its tests live in tests/test_jev_fast_decision.py). The subprocess tests run the
real CLIs against a temp HOME and XDG tree, never the user's real config.
"""

import argparse
import ast
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import unittest.mock
from pathlib import Path

from tests.test_jev_fast_decision import DECIDER_NAMES as DECIDERS
from tests.test_jev_fast_decision import closed_port_url, parse_deciders

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "ai-kit-gsd-spec-discuss" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import branch_preflight
import edge_floor
import phase_range

_FOLD_SCRIPTS = (Path(__file__).resolve().parent.parent / "skills"
                 / "ai-kit-project-rules" / "scripts")
sys.path.insert(0, str(_FOLD_SCRIPTS))
import fold_adapters


class _TmpHome(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        home = self.tmp / "home"
        home.mkdir()
        # Belt only: no script here reaches a backend, but a closed port keeps it that way.
        self.env = {"HOME": str(home),
                    "XDG_CONFIG_HOME": str(home / ".config"),
                    "XDG_STATE_HOME": str(home / ".local" / "state"),
                    "XDG_DATA_HOME": str(home / ".local" / "share"),
                    "PATH": os.environ.get("PATH", ""),
                    "JEV_LAYA_URL": closed_port_url()}


# ─── phase_range.py ───────────────────────────────────────────────────────────

def _args(start=None, end=None, phases=None):
    return argparse.Namespace(start=start, end=end, list=phases)


class TestPhaseRange(_TmpHome):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "phases"
        self.times = {}
        layout = {"16-a": [], "16.1-b": ["SPEC", "CONTEXT"], "17-c": ["SPEC", "CONTEXT"],
                  "18-d": ["SPEC"], "19-e": ["SPEC", "CONTEXT"]}
        for name, files in layout.items():
            (self.root / name).mkdir(parents=True)
            for kind in files:
                path = self.root / name / f"{name.split('-')[0]}-{kind}.md"
                path.write_text(kind)
                self.times[str(path)] = 100.0
        self.times[str(self.root / "17-c" / "17-SPEC.md")] = 200.0  # SPEC newer
        self.roadmap = {"phases": [
            {"number": "19", "disk_status": "discussed"},
            {"number": "16", "disk_status": "executed"},
            {"number": "17", "disk_status": "discussed"},
            {"number": "16.1", "disk_status": "discussed"},
            {"number": "18", "disk_status": "specified", "mode": "mvp"}]}

    def propose(self, args):
        return phase_range.propose(self.roadmap, str(self.root), args, timer=self.times.get)

    def test_no_range_proposes_undiscussed_with_reasons(self):
        got = self.propose(_args())
        self.assertEqual([(p["phase"], p["reason"]) for p in got["proposed"]],
                         [("17", "SPEC newer than CONTEXT"), ("18", "no CONTEXT")])
        self.assertEqual(got["proposed"][1]["mode"], "mvp")
        self.assertEqual(got["skipped"], [{"phase": "16", "reason": "executed"}])

    def test_explicit_range_and_list(self):
        self.assertEqual([p["phase"] for p in self.propose(_args("16.1", "18"))["proposed"]],
                         ["16.1", "17", "18"])
        self.assertEqual([p["phase"] for p in self.propose(_args(phases="19,16.1"))["proposed"]],
                         ["16.1", "19"])
        # a spaced list passes validation and selects the same phases (skill-judge round 3)
        self.assertEqual([p["phase"] for p in self.propose(_args(phases="19, 16.1"))["proposed"]],
                         ["16.1", "19"])

    def test_decimal_order(self):
        self.assertLess(phase_range.phase_key("16.1"), phase_range.phase_key("16.10"))
        self.assertLess(phase_range.phase_key("9"), phase_range.phase_key("16"))

    def test_nothing_left_to_discuss_proposes_nothing(self):
        self.roadmap = {"phases": [{"number": "16.1", "disk_status": "discussed"}]}
        self.assertEqual(self.propose(_args()), {"proposed": [], "skipped": []})

    def test_equal_timestamps_count_as_discussed(self):
        # SPEC and CONTEXT from one commit share a timestamp: discussed, not proposed.
        self.assertIsNone(phase_range.undiscussed_reason(str(self.root / "16.1-b"),
                                                         self.times.get))

    def _cli(self, text, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "phase_range.py"),
                               "--roadmap", "-", *args],
                              input=text, capture_output=True, text=True, check=False,
                              cwd=self.tmp, timeout=30)

    def test_malformed_roadmap_exits_2(self):
        # WR-06: an error object, a non-object, a bad entry or a bad selector is exit 2.
        # An empty phases list is the real "nothing to do".
        for text in ('{"error":"engine failed"}', "[]", '{"phases":[null]}',
                     '{"phases":[{"number":"nope"}]}', "not json"):
            with self.subTest(text=text):
                out = self._cli(text)
                self.assertEqual(out.returncode, 2, out.stderr)
                self.assertNotIn("Traceback", out.stderr)
                self.assertNotIn("proposed", out.stdout)
        empty = self._cli('{"phases":[]}')
        self.assertEqual(empty.returncode, 0, empty.stderr)
        self.assertEqual(json.loads(empty.stdout)["proposed"], [])
        # GSD's real failure payload (captured from `query roadmap analyze` with no ROADMAP.md)
        # carries `phases: []` beside `error`; it must not read as an empty range.
        failure = (Path(__file__).resolve().parent / "fixtures" / "spec_discuss"
                   / "roadmap_analyze_missing.json").read_text(encoding="utf-8")
        out = self._cli(failure)
        self.assertEqual(out.returncode, 2, out.stderr)
        self.assertIn("ROADMAP.md not found", json.loads(out.stderr)["error"])
        self.assertEqual(out.stdout, "")
        roadmap = json.dumps(self.roadmap)
        for args in (("--from", "18", "--to", "16"), ("--from", "abc",),
                     ("--list", "16,nope")):
            with self.subTest(args=args):
                out = self._cli(roadmap, *args)
                self.assertEqual(out.returncode, 2, out.stderr)
                self.assertNotIn("Traceback", out.stderr)

    def test_git_time_equal_later_spec_and_untracked_mtime(self):
        # D-18: commit time, not a substituted clock. Equal stamps are discussed; a later SPEC
        # commit is newer; an untracked SPEC falls back to mtime.
        repo = self.tmp / "gitphase"
        phase = repo / "09-x"
        phase.mkdir(parents=True)
        spec, context = phase / "09-SPEC.md", phase / "09-CONTEXT.md"
        spec.write_text("spec")
        context.write_text("context")
        early, later = "1577836800", "1577923200"

        def git(*args, stamp=early):
            subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=Test",
                            *args], cwd=repo, check=True, capture_output=True,
                           env={**os.environ, "GIT_AUTHOR_DATE": f"@{stamp}",
                                "GIT_COMMITTER_DATE": f"@{stamp}"})

        git("init")
        git("add", ".")
        git("commit", "-m", "both")
        self.assertEqual(phase_range.git_time(str(spec)), float(early))
        self.assertEqual(phase_range.git_time(str(context)), float(early))
        self.assertIsNone(phase_range.undiscussed_reason(str(phase), phase_range.git_time))
        spec.write_text("spec later")
        git("add", "09-x/09-SPEC.md", stamp=later)
        git("commit", "-m", "spec", stamp=later)
        self.assertEqual(phase_range.undiscussed_reason(str(phase), phase_range.git_time),
                         "SPEC newer than CONTEXT")
        other = repo / "10-y"
        other.mkdir()
        (other / "10-CONTEXT.md").write_text("context")
        git("add", "10-y/10-CONTEXT.md")
        git("commit", "-m", "context only")
        untracked = other / "10-SPEC.md"
        untracked.write_text("spec")
        os.utime(untracked, (int(later), int(later)))
        self.assertEqual(phase_range.git_time(str(untracked)), float(later))
        self.assertEqual(phase_range.undiscussed_reason(str(other), phase_range.git_time),
                         "SPEC newer than CONTEXT")

    def test_artifact_pick_follows_gsd_bare_context_and_requirements_spec(self):
        # Judge loop 39.2 D8-3: GSD reads a bare CONTEXT.md and never takes an AI- or UI-SPEC as
        # the requirements SPEC (gsd-core planning-workspace findContextMdIn, isPhaseSpecFile).
        phase = self.tmp / "21-z"
        phase.mkdir()
        (phase / "CONTEXT.md").write_text("context")
        (phase / "21-UI-SPEC.md").write_text("ui spec")
        stamps = {"CONTEXT.md": 1.0, "21-UI-SPEC.md": 2.0}

        def timer(path):
            return stamps.get(os.path.basename(path))

        self.assertIsNone(phase_range.undiscussed_reason(str(phase), timer))
        (phase / "21-AI-SPEC.md").write_text("ai spec")
        stamps["21-AI-SPEC.md"] = 3.0
        self.assertIsNone(phase_range.undiscussed_reason(str(phase), timer))
        (phase / "21-SPEC.md").write_text("spec")
        stamps["21-SPEC.md"] = 4.0
        self.assertEqual(phase_range.undiscussed_reason(str(phase), timer),
                         "SPEC newer than CONTEXT")


# ─── edge_floor.py ────────────────────────────────────────────────────────────

SPEC = textwrap.dedent("""\
    # Phase 9: X — Specification

    ## Requirements

    1. **Parse rows**.
       - Target: an empty list yields no rows; a row at the max width parses.
       - Acceptance: tests.

    2. **Write cache** (REQ-2).
       - Target: two concurrent writers leave one intact file.

    ## Boundaries

    nothing

    ## Edge Coverage

    | Category | Requirement | Status | Resolution / Reason |
    |----------|-------------|--------|---------------------|
    | empty | R1 | ✅ covered | Empty input yields [] |
    | boundary | R1 | ✅ covered | Max width parses (added by the author) |
    | unclassified | R2 | ✅ covered | wrong |
    | ordering | R2 | 🧪 backstop | unmarked extra |

    ## Prohibitions (must-NOT)
    """)


class TestEdgeFloor(unittest.TestCase):
    def test_requirements_extraction_rule(self):
        reqs = edge_floor.requirements(SPEC)
        self.assertEqual([r["id"] for r in reqs], ["R1", "R2"])
        self.assertTrue(reqs[0]["text"].startswith("Parse rows. "))
        self.assertIn("Target: an empty list yields no rows", reqs[0]["text"])
        self.assertIn("Acceptance: tests.", reqs[0]["text"])

    def test_partial_and_duplicate_requirements_fail_closed(self):
        # WR-04: a numbered line without a bold title must not disappear into R1, and a
        # repeated id must not be sent to the engine as two different requirements.
        partial = SPEC.replace("2. **Write cache** (REQ-2).", "2. Write cache.")
        duplicate = SPEC.replace("2. **Write cache**", "1. **Write cache**")
        with tempfile.TemporaryDirectory() as tmp:
            engine = self._engine_at(Path(tmp))
            for name, text in (("partial", partial), ("duplicate", duplicate)):
                spec = Path(tmp) / f"{name}-SPEC.md"
                spec.write_text(text)
                with self.subTest(name=name):
                    self.assertRaises(ValueError, edge_floor.requirements, text)
                    err = io.StringIO()
                    with unittest.mock.patch("sys.stderr", err):
                        code = edge_floor.main(["check", str(spec), "--engine", engine],
                                               env={"HOME": tmp, "PATH": ""})
                    self.assertEqual(code, 2)
                    self.assertNotIn("Traceback", err.getvalue())

    def test_malformed_engine_row_exits_2_and_drift_exits_1(self):
        # WR-05: a row the engine did not actually fill is fail-closed, not coverage drift.
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "09-SPEC.md"
            spec.write_text(SPEC)
            engine = self._engine_at(Path(tmp))

            def run_with(stdout):
                def fake_run(cmd, **_kwargs):
                    return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

                err = io.StringIO()
                with unittest.mock.patch("edge_floor.shutil.which", return_value="node"), \
                        unittest.mock.patch("edge_floor.subprocess.run", fake_run), \
                        unittest.mock.patch("sys.stderr", err):
                    code = edge_floor.main(["check", str(spec), "--engine", engine],
                                           env={"HOME": tmp, "PATH": tmp})
                return code, err.getvalue()

            for payload in ('{"items":[{}]}', '{"items":[null]}',
                            '{"items":[{"category":1,"requirement_id":"R1"}]}'):
                with self.subTest(payload=payload):
                    code, err = run_with(payload)
                    self.assertEqual(code, 2)
                    self.assertNotIn("Traceback", err)
            code, err = run_with(
                '{"items":[{"category":"missing","requirement_id":"R9"}]}')
            self.assertEqual(code, 1, err)
            self.assertNotIn("Traceback", err)

    def test_compare_flags_missing_unmarked_and_unclassified(self):
        floor = {"items": [{"category": "empty", "requirement_id": "R1"},
                           {"category": "concurrency", "requirement_id": "R2"},
                           {"category": "unclassified", "requirement_id": "R2"}]}
        got = edge_floor.compare(floor, edge_floor.table_rows(SPEC))
        self.assertFalse(got["ok"])
        self.assertEqual(got["missing"], [("concurrency", "R2")])
        self.assertEqual(got["unmarked_extra"], [("ordering", "R2")])
        self.assertEqual(got["unclassified_not_unresolved"], [("unclassified", "R2")])

    def test_unclassified_row_needs_the_whole_unresolved_status(self):
        floor = {"items": [{"category": "unclassified", "requirement_id": "R3"}]}

        def rows(status):
            return [{"category": "unclassified", "requirement": "R3", "status": status,
                     "resolution": ""}]

        for status in ("⚠ UNRESOLVED", "UNRESOLVED", "⚠️ unresolved"):
            with self.subTest(status=status):
                self.assertTrue(edge_floor.compare(floor, rows(status))["ok"])
        for status in ("NOT UNRESOLVED", "✅ covered", "UNRESOLVED?"):
            with self.subTest(status=status):
                self.assertEqual(edge_floor.compare(floor, rows(status))
                                 ["unclassified_not_unresolved"], [("unclassified", "R3")])

    def test_compare_refuses_classified_rows_left_open(self):
        # A classified row passes only as covered, backstop or dismissed, with a Resolution.
        text = (Path(__file__).resolve().parent / "fixtures" / "spec_discuss"
                / "edge_classified_rows-SPEC.md").read_text(encoding="utf-8")
        rows = edge_floor.table_rows(text)
        floor = {"items": [{"category": r["category"], "requirement_id": r["requirement"]}
                           for r in rows]}
        got = edge_floor.compare(floor, rows)
        self.assertFalse(got["ok"])
        # `not covered` with a Resolution is still open: the whole status must be an allowed state.
        self.assertEqual(got["classified_not_resolved"],
                         [("adjacency", "R2"), ("boundary", "R1"), ("concurrency", "R2")])
        self.assertEqual(got["unclassified_not_unresolved"], [])
        # Non-vacuity: with those two rows resolved the same table passes.
        fixed = [dict(r, status="✅ covered", resolution="pinned")
                 if (r["category"], r["requirement"]) in got["classified_not_resolved"] else r
                 for r in rows]
        self.assertTrue(edge_floor.compare(floor, fixed)["ok"])

    def test_no_extracted_requirements_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = self._engine_at(root)
            for text in ("# Spec\n", "## Requirements\n\n1. Parse rows\n"):
                spec = root / "09-SPEC.md"
                spec.write_text(text)
                with self.subTest(text=text), unittest.mock.patch("sys.stderr"):
                    self.assertEqual(edge_floor.main(["check", str(spec), "--engine", engine],
                                                     env={"HOME": tmp}), 2)

    def test_missing_engine_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "09-SPEC.md"
            spec.write_text(SPEC)
            env = {"HOME": tmp, "RUNTIME_DIR": tmp}
            with unittest.mock.patch("sys.stderr"):
                self.assertEqual(edge_floor.main(["check", str(spec)], env=env), 2)

    @staticmethod
    def _engine_at(root: Path) -> str:
        path = root / "gsd-core" / "bin" / "lib" / "edge-probe.cjs"
        path.parent.mkdir(parents=True)
        path.write_text("")
        return str(path)

    def test_project_local_engine_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = self._engine_at(Path(tmp) / "proj" / ".claude")
            env = {"HOME": str(Path(tmp) / "home"), "RUNTIME_DIR": str(Path(tmp) / "proj")}
            self.assertEqual(edge_floor.find_engine(env, tmp, None), engine)

    def test_project_local_beats_host_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._engine_at(Path(tmp) / "home" / ".claude")
            local = self._engine_at(Path(tmp) / "proj")
            env = {"HOME": str(Path(tmp) / "home"), "RUNTIME_DIR": str(Path(tmp) / "proj")}
            self.assertEqual(edge_floor.find_engine(env, tmp, None), local)

    def test_gsd_run_on_path_is_last_resort(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = self._engine_at(Path(tmp) / "elsewhere")
            launcher = Path(engine).parent.parent / "gsd_run"
            launcher.write_text("#!/bin/sh\n")
            launcher.chmod(0o755)
            env = {"HOME": str(Path(tmp) / "home"), "RUNTIME_DIR": str(Path(tmp) / "proj"),
                   "PATH": str(launcher.parent)}
            self.assertEqual(edge_floor.find_engine(env, tmp, None), engine)


class TestSkillContract(unittest.TestCase):
    """Prose contracts the scripts cannot enforce: the SKILL.md and reference text the spec
    names as acceptance. Stdlib text checks, so a dropped rule fails the suite."""

    ROOT = Path(__file__).resolve().parent.parent / "skills" / "ai-kit-gsd-spec-discuss"

    def read(self, rel):
        return (self.ROOT / rel).read_text(encoding="utf-8")

    def test_frontmatter_names_the_skill_and_triggers_on_use_when(self):
        head = self.read("SKILL.md").split("---", 2)[1]
        self.assertIn("name: ai-kit-gsd-spec-discuss", head)
        self.assertIn("Use when", head)
        self.assertIn("Not for plan-phase or execute-phase", head)

    def test_description_is_within_the_1024_char_limit(self):
        # Agent Skills standard: frontmatter description <= 1024 characters.
        head = self.read("SKILL.md").split("---", 2)[1]
        line = next(l for l in head.splitlines() if l.startswith("description:"))
        self.assertLessEqual(len(line[len("description:"):].strip()), 1024)

    def test_quality_rule_reads_mode_and_states_both_branches(self):
        skill = self.read("SKILL.md")
        for needle in ("phase.mvp-mode", "workflow.mvp_mode", "--default false",
                       "`mvp-mode` inactive", "`mvp-mode` active"):
            self.assertIn(needle, skill)
        self.assertIn("Quality rule:", self.read("references/analyzer-brief.md"))

    def test_discuss_uses_assumptions_workflow_and_records_session(self):
        skill = " ".join(self.read("SKILL.md").split())  # the prose wraps across lines
        self.assertIn("discuss-phase-assumptions.md", skill)
        self.assertIn("never** pass `--assumptions`", skill)
        self.assertIn("state.record-session", skill)

    def test_setup_checks_agent_skills_wiring_and_never_edits_config(self):
        skill = " ".join(self.read("SKILL.md").split())
        for needle in ("query agent-skills gsd-assumptions-analyzer --json "
                       "2>\"<tmp>-analyzer.err\"",
                       "passed as `--phases-root <root>` to every `phase_range.py` call",
                       "the `state_path` file is the one to commit",
                       "it does not parse `--ws` itself",
                       "gsd-advisor-researcher", "USER-PROFILE.md",
                       "after step 7, which decides the agents that run",
                       "the JSON reads `reason: resolved`, its `warnings` are empty",
                       "no line starting `[agent-skills] WARNING`",
                       "report it with its cause and continue", "ai-kit-gsd-curated-config",
                       "never edits config", "references/agent-skills-diagnostics.md",
                       "When the user passes `--ws <name>`, append `--ws=<name>`"):
            self.assertIn(needle, skill)
        self.assertNotIn("gsd_run query agent-skills", skill)
        self.assertNotIn("Continue only then", skill)
        diag = " ".join(self.read("references/agent-skills-diagnostics.md").split())
        for needle in ("[agent-skills] WARNING", "not_configured", "configured_empty",
                       "configured_unresolved", "not confined to the project directory",
                       "failed path check (symlink escape?)",
                       "Re-running curated-config fixes only path and wiring causes",
                       "The warnings decide", "acceptance trace, not a warning"):
            self.assertIn(needle, diag)

    def test_analyzer_never_calls_jev_even_when_the_skill_is_wired(self):
        skill = " ".join(self.read("SKILL.md").split())
        brief = " ".join(self.read("references/analyzer-brief.md").split())
        self.assertIn("`gsd-assumptions-analyzer` and `gsd-advisor-researcher` never call jev "
                      "or decisions-advisor, even when it is wired into them", skill)
        self.assertNotIn("SKL-04", skill)
        self.assertIn('adds this one sentence to the advisor\'s spawn prompt: "Do NOT call '
                      'decisions-advisor yourself, even when it is among your agent skills."',
                      skill)
        self.assertIn("Do NOT call jev or decisions-advisor yourself: the orchestrator asks "
                      "decisions-advisor and logs the advice, even when `decisions-advisor` is "
                      "among your agent skills", brief)
        self.assertIn("Asking decisions-advisor and the log belong to the orchestrator "
                      "(this skill).", skill)
        self.assertNotIn("The same line goes in the `gsd-advisor-researcher` spawn prompt",
                         brief)

    def test_code_index_block_is_gated_on_the_binary(self):
        brief = self.read("references/analyzer-brief.md")
        self.assertIn("<CODE INDEX BLOCK", brief)
        self.assertIn("command -v codebase-memory-mcp", brief)
        self.assertIn("index_repository", brief)
        self.assertIn("search_graph", brief)

    def test_decision_table_covers_blocking_by_confidence(self):
        table = self.read("references/decision-table.md")
        for cell in ("Non-blocking, high", "Non-blocking, low", "Blocking, high",
                     "Blocking, low"):
            self.assertIn(cell, table)
        flat = " ".join(table.split())
        blocking_low = flat.split("## Blocking × confidence", 1)[1].split("**Blocking, low**", 1)[1]
        blocking_low = blocking_low.split("**User-owned precondition**", 1)[0]
        self.assertIn("An advisor-informed decision counts as resolved under the same test as "
                      "your own reasoning: you are highly confident in it and it conflicts with "
                      "no locked decision (a conflict is the `needs confirmation` case of row 1); "
                      "otherwise this stop applies unchanged.", blocking_low)

    def test_independent_advisor_receipts_and_resume(self):
        logs = _flat(self.read("references/log-formats.md"))
        self.assertIn("including its independent advice without a host consultation", logs)
        self.assertIn("Use `→ advisor` only when a host advisor consultation actually happened",
                      logs)
        self.assertEqual(logs.count("not installed | **Advisor:**"), 2)
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("accept the genuine owner's approval of that existing summary", skill)
        self.assertIn("ask again only if the owner has not approved the current summary", skill)
        self.assertIn("`references/branches.md` § End report", skill)
        evals = json.loads(self.read("evals/evals.json"))["evals"]
        missing = next(item for item in evals if item["id"] == "edge-jev-absent")
        self.assertIn("decisions-classifier", missing["prompt"])
        self.assertIn("independent decisions-advisor advice", " ".join(missing["assertions"]))

    def test_low_answer_history_points_to_current_advisor(self):
        root = Path(__file__).resolve().parent.parent / "skills"
        paths = [root / "ai-kit-gsd-spec-discuss" / "references" / name for name in
                 ("decision-table.md", "log-formats.md", "worked-examples.md")]
        paths.append(root / "ai-kit-spec-goal-prompt" / "references" / "evidence.md")
        for path in paths:
            with self.subTest(path=path):
                text = " ".join(path.read_text(encoding="utf-8").split())
                self.assertNotIn("follows the jev-fast-decision SKILL.md rule", text)
                self.assertIn("2026-11-23", text)
                self.assertIn("decisions-advisor", text)
                self.assertIn("low classifier confidence", text)

    def test_orchestrator_does_not_copy_client_limits(self):
        # The key inventory, size caps and worked-example lessons live with the client and the
        # decision table, not a second copy in the orchestrator.
        skill = self.read("SKILL.md")
        self.assertIn("follow its SKILL.md", skill)
        self.assertNotIn("8,000", skill)
        self.assertNotIn("2,000", skill)
        self.assertNotIn("0.75", self.read("references/decision-table.md"))
        self.assertNotIn("Lesson:", self.read("references/worked-examples.md"))

    def test_explicit_selection_still_runs_a_current_phase(self):
        # WR-08: the skip applies to the automatic proposal. An explicit range or list wins.
        skill = " ".join(self.read("SKILL.md").split())
        self.assertIn("Explicit `--from N --to M` or a list wins", skill)
        self.assertIn("automatic proposal skipped", skill)
        self.assertIn("explicit range or list still runs that phase", skill)

    def test_rules_cover_both_run_paths(self):
        # Round-3 item 2: no "the rules below are the auto path" scoping — the shared rules
        # are stated as both-paths, with the jev/analyzer split per path.
        skill = " ".join(self.read("SKILL.md").split())
        self.assertIn("**Rules that hold in both paths:**", skill)
        self.assertIn("the skill never plans or executes", skill)
        self.assertIn("the interactive path the user answers the workflow's prompts, and the "
                      "orchestrator asks decisions-advisor only about items the user requests",
                      skill)
        self.assertIn("in the auto path it asks about every open item", skill)

    def test_analyzer_never_starts_before_its_own_spec(self):
        # Round-3 item 3: pacing — phase K's analyzer needs K's SPEC committed and current.
        skill = " ".join(self.read("SKILL.md").split())
        self.assertIn("must never start before that phase's spec step has finished", skill)
        brief = self.read("references/analyzer-brief.md")
        self.assertIn("after this phase's spec step has finished", brief)
        self.assertNotIn("while phase <K> is being written", brief)

    def test_auto_flag_and_recommendation_rule(self):
        # Item 5: the skill takes an optional --auto; without it, one config-backed ask.
        # (Round 3 moved run-mode mechanics out of the description into the body, so the
        # flag wording is asserted in the body, not the frontmatter.)
        head = self.read("SKILL.md").split("---", 2)[1]
        self.assertIn("Two run modes, picked once: auto", head)
        skill = " ".join(self.read("SKILL.md").split())
        self.assertIn("Pick the run mode", skill)
        self.assertIn("With the skill's `--auto` flag: auto path", skill)
        self.assertIn("config-get mode", skill)
        self.assertIn("config-get workflow.mvp_mode", skill)
        self.assertIn("Key not found", skill)
        self.assertIn("default (`interactive`)", skill)
        # the recommendation rule: auto when yolo mode or the phase's mvp-mode is active —
        # the same per-phase source as the quality rule (round-3 item: read mvp once)
        self.assertIn("recommend the **auto path** when `mode` is `yolo` or the phase's "
                      "`mvp-mode` is active", skill)
        self.assertIn("**interactive path** otherwise", skill)
        self.assertIn("Never flip config keys to pick a path", skill)
        # per-phase steps follow the picked mode
        self.assertIn("arguments `N --auto` (auto path) or plain `N` (interactive path)", skill)
        self.assertIn("The **interactive path** runs `<workflows>/discuss-phase.md` instead", skill)
        self.assertIn("with the user answering its prompts", skill)
        # owner decision 2026-11-02: interactive discuss runs all gray areas, grouped
        # questions and trade-off tables
        self.assertIn("with arguments `N --analyze --all --batch`", skill)
        self.assertIn("read and execute `<workflows>/discuss-phase-assumptions.md` "
                      "with argument `N` — **never** pass `--assumptions`", skill)
        # every description of the interactive mode names the same three flags
        self.assertIn("discuss in standard mode with `--analyze --all --batch`, "
                      "the user answering", skill)
        self.assertIn("discuss-phase with `--analyze --all --batch`, the user answering", skill)
        self.assertIn("runs standard discuss mode with `--analyze --all --batch` instead", skill)
        self.assertNotIn("its standard discuss mode with the user answering", skill)
        # NEVER list keeps both guards
        self.assertIn("NEVER pass `--auto` to discuss in assumptions mode", skill)
        self.assertIn("`workflow.discuss_mode`, `mode` or `workflow.mvp_mode`", skill)

    def test_one_needs_confirmation_rule_in_both_places(self):
        # Item 2: flag only when an item would change or contradict a user-locked decision.
        rule = "would change or contradict"
        not_flagged = "agrees with"
        skill = " ".join(self.read("SKILL.md").split())
        table = " ".join(self.read("references/decision-table.md").split())
        for text in (skill, table):
            self.assertIn(rule, text)
            self.assertIn(not_flagged, text)
        self.assertIn("decision-table row 1, same rule", skill)
        self.assertIn("**The item would change or contradict a user-locked decision**", table)
        # A kept lock does not settle advice disputed by a low second opinion.
        for text in (skill, table):
            self.assertIn("flag the disputed advice `needs confirmation` in both the "
                          "ledger and the DISCUSSION-LOG", text)
            self.assertIn("keep the lock verbatim", text)
            self.assertIn("do not label jev overridden", text)
        self.assertIn("log **jev overridden** with no flag", table)
        self.assertNotIn("A low second opinion is not unsettled advice", table)

    def test_low_answer_points_to_jev_and_no_answer_to_own_reasoning(self):
        # A low or item-error jev answer follows jev's rule (decision-table row 4);
        # no answer is own reasoning.
        # A forced answer has its own line under row 4 (TestPhase324Contract pins it).
        table = " ".join(self.read("references/decision-table.md").split())
        self.assertIn("(`needs_fallback` or an item error) → the decisions-advisor SKILL.md "
                      "says who decides the step's low items", table)
        self.assertIn("No answer at all (the call failed) → own reasoning against the evidence",
                      table)
        self.assertIn("reconcile it as the order above the list says, and neither jev nor "
                      "the advisor is a gate", table)
        self.assertIn('"low" means decisions-advisor counts the item as low', table)
        self.assertIn("a low second opinion, or an item error, goes to row 4 with the step's "
                      "other low items", table)
        self.assertIn("says who decides the step's low items and which item errors count as low "
                      "(one that does not keeps that SKILL.md's repair path)", table)
        self.assertNotIn("invalid_input", table)
        self.assertNotIn("an error or no answer) → own reasoning", table)
        for needle in ("One order comes before the first matching row.",
                       "First follow the decisions-advisor SKILL.md",
                       "Then reconcile the advisor's answer, when there is one, with row 1 "
                       "and the verified evidence before you record it",
                       "decide the item provisionally, flag it `needs confirmation` and ledger it",
                       "it never overrides either without that flag",
                       "A blocking item that stays unresolved still stops as "
                       "**Blocking, low** says"):
            with self.subTest(needle=needle):
                self.assertIn(needle, table)
        self.assertLess(table.index("First follow the decisions-advisor SKILL.md"),
                        table.index("Then reconcile the advisor's answer"))
        skill = " ".join(self.read("SKILL.md").split())
        self.assertIn("advisory evidence for the row that decides", skill)
        self.assertIn("jev not installed, switched off or no answer → decisions-advisor "
                      "reasons independently against the SPEC", skill)
        self.assertIn("`needs_fallback` or an item error → the decisions-advisor SKILL.md "
                      "says who decides the step's low items", skill)
        self.assertNotIn("an error or no answer → **own reasoning**", skill)
        self.assertIn('"own reasoning … ledger" or "advisor … ledger"', skill)
        self.assertIn('"own reasoning … ledger" and "advisor … ledger" marks', skill)
        logs = " ".join(self.read("references/log-formats.md").split())
        for cell in ("`choice 0.NN`", "`low 0.NN`", "`not installed`", "`error: <code>`"):
            self.assertIn(cell, logs)
        self.assertNotIn("(forced)", logs)
        section6 = self.read("references/worked-examples.md").split("## 6.", 1)[1]
        self.assertIn("illustrative", section6)
        self.assertIn("Row 4 applies", section6)
        self.assertIn("low 0.62 → advisor", _flat(section6))
        examples = self.read("references/worked-examples.md")
        example2 = _flat(examples.split("## 2.", 1)[1].split("## 3.", 1)[0])
        self.assertIn("The run predates the advisor consultation, so this is the case without it.",
                      example2)
        self.assertIn("low 0.74 → advisor", example2)
        example3 = _flat(examples.split("## 3.", 1)[1].split("## 4.", 1)[0])
        self.assertIn("one jev cell `low 0.65 → advisor` for the item", example3)
        self.assertEqual(example3.count("→ advisor"), 1)
        self.assertIn("so it is flagged `needs confirmation` and ledgered", example3)
        self.assertNotIn("the only rule that flags", example3)

    def test_worked_example_two_owns_the_low_second_opinion(self):
        # Item 3: a 0.74 (fb) TypeSafe second opinion is no high remote answer — own
        # reasoning, ledgered, never "Laya overridden".
        text = self.read("references/worked-examples.md")
        example2 = text.split("## 2.", 1)[1].split("## 3.", 1)[0]
        self.assertNotIn("Laya overridden", example2)
        self.assertIn("**Own reasoning:**", example2)
        self.assertIn("ledger", example2)

    def test_jev_call_count_and_prose_minors(self):
        # Item 4 + item 6 minors.
        skill = " ".join(self.read("SKILL.md").split())
        self.assertIn("Ask decisions-advisor about the open items in each step, spec and discuss "
                      "separately; keep each gray area a separate item", skill)
        self.assertIn("advisor may batch optional classification under its own limits", skill)
        self.assertIn("The orchestrator decides against the evidence and preserves locks", skill)
        self.assertNotIn("one client call per phase", skill)
        self.assertNotIn("init phase-op", skill)
        self.assertIn("init.phase-op", skill)
        self.assertIn("--roadmap <tmp>.json --phases-root <root> --from N --to M` (or "
                      "`--list a,b`)", skill)
        self.assertIn("Get the roadmap first, for every case", skill)
        self.assertIn("CLAUDE_ENV_FILE", skill)
        self.assertIn("Print the resolved command", skill)
        self.assertIn("the `gsd_run` executable itself on the resolver's PATH-shim branch", skill)
        self.assertIn("query resolve-model gsd-assumptions-analyzer --raw", skill)
        self.assertNotIn("its output also carries the resolved analyzer model", skill)

    def test_prose_minors_round_three(self):
        skill = " ".join(self.read("SKILL.md").split())
        # the todo threshold is sourced, not invented
        self.assertIn("gsd-core's workflow constant", skill)
        # the Interview Log trigger uses the MANDATORY framing
        self.assertIn("MANDATORY — read `references/log-formats.md` before writing it", skill)
        # mvp is read once, per phase, for both the quality rule and the recommendation
        self.assertIn("do not read `workflow.mvp_mode` a second way", skill)
        # log formats parameterize run mode and round count
        logs = self.read("references/log-formats.md")
        self.assertIn("<Run mode and rounds:", logs)
        self.assertIn("<run mode: Assumptions Mode for the auto path", logs)
        self.assertIn("standard discuss mode (`--analyze --all --batch`) with the user",
                      " ".join(logs.split()))

    def test_readme_registers_the_skill(self):
        readme = (self.ROOT.parent.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn("skills/ai-kit-gsd-spec-discuss/SKILL.md", readme)
        row = next(ln for ln in readme.splitlines()
                   if "skills/ai-kit-gsd-spec-discuss/SKILL.md" in ln)
        self.assertIn("interactive (discuss with `--analyze --all --batch`", row)


def _flat(text):
    return " ".join(text.split())


class TestPhase324Contract(unittest.TestCase):
    """One doc-contract test per phase 32.4 spec-discuss item (SPEC R5-R9).

    Each test matches whitespace-normalised text, so re-wrapping a line does not break it.
    """

    ROOT = Path(__file__).resolve().parent.parent / "skills" / "ai-kit-gsd-spec-discuss"

    def read(self, rel):
        return (self.ROOT / rel).read_text(encoding="utf-8")

    def description(self):
        head = self.read("SKILL.md").split("---", 2)[1]
        line = next(ln for ln in head.splitlines() if ln.startswith("description:"))
        return line[len("description:"):].strip()

    def test_handoff_runs_after_the_state_commit(self):
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("Hand off to goal-prompt (auto path only)", skill)
        self.assertIn("At step (1) of the end-of-range order above, prepare the "
                      "autonomous-run prompt for the discussed range", skill)
        self.assertLess(skill.index("query state.record-session"),
                        skill.index("Hand off to goal-prompt"))

    def test_handoff_supplies_the_discussed_range_and_the_runs_decisions(self):
        skill = _flat(self.read("SKILL.md"))
        for needle in ("the §0 step 1 `GOAL_MD` literal",
                       "the work set is the discussed phases in numeric order",
                       "`native_execution` comes from this run's decisions (default false)",
                       "Supply its answers instead of its four questions"):
            self.assertIn(needle, skill)

    def test_handoff_not_installed_and_empty_range_stop(self):
        skill = _flat(self.read("SKILL.md"))
        for needle in ("Empty `GOAL_MD`: say goal-prompt is not installed and end the run "
                       "with the end report.",
                       "stop earlier only on a blocker",
                       "A range in which no phase was discussed prepares no prompt "
                       "and says so."):
            self.assertIn(needle, skill)

    def test_forced_answer_has_its_own_line_under_row_4(self):
        table = _flat(self.read("references/decision-table.md"))
        for needle in ("A forced answer (`forced` true", "logged `forced`",
                       "shorten the item or split the request"):
            self.assertIn(needle, table)
        self.assertLess(table.index("4. **jev gave no confident answer**"),
                        table.index("A forced answer"))
        self.assertLess(table.index("A forced answer"),
                        table.index("5. **jev is not installed"))

    def test_commit_rule_counts_the_spec_commit(self):
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("spec-phase's own SPEC commit is the phase's spec-step commit", skill)

    def test_own_analyzer_never_runs_while_its_context_is_written(self):
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("start phase K+1's analyzer while you write phase K's CONTEXT", skill)
        self.assertIn("Phase K's own analyzer never runs while phase K's CONTEXT "
                      "is being written", skill)
        self.assertNotIn("start phase K's analyzer while you write phase K's CONTEXT", skill)

    def test_early_stop_still_records_the_session(self):
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("An early stop", skill)
        self.assertIn("runs the same `state.record-session` with the stop reason "
                      "in `--stopped-at`", skill)
        self.assertIn("with its own `docs(state)` commit, even when no phase was committed",
                      skill)

    def test_a_start_refusal_stops_before_any_write(self):
        """§1's `start` refusal (dirty tree, wrong parent, ...) writes nothing, so the early-stop
        session record and its commit never apply to it."""
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("A `start` refusal that stops the run (§1) stops before any write: "
                      "no `state.record-session` and no commit", skill)
        self.assertNotIn("or a refusal that stops the run, §1) runs the same", skill)

    def test_description_puts_trigger_phrases_first(self):
        desc = self.description()
        self.assertIn("Use when", desc)
        self.assertIn("Two run modes, picked once", desc)
        self.assertLess(desc.index("Use when"), desc.index("Two run modes, picked once"))
        self.assertLessEqual(len(desc), 1024)

    def test_no_client_and_incompatible_client_actions(self):
        table = _flat(self.read("references/decision-table.md"))
        for needle in ("jev reports `no_client`", "jev reports `incompatible_client`",
                       "re-run the ai-kit installer"):
            self.assertIn(needle, table)
        self.assertLess(table.index("5. **jev is not installed"), table.index("`no_client`"))

    def test_interactive_trade_offs_are_headers_and_bullets(self):
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("relay it as one header per option with pros and cons bullets, "
                      "never a table", skill)
        self.assertNotIn("a trade-off table before each group", skill)

    def test_interactive_questions_name_each_item_first(self):
        skill = _flat(self.read("SKILL.md"))
        self.assertIn("with one line per named item saying what it is and who uses it", skill)

    def test_run_mode_recommendation_is_derived_first_listed_first_and_labelled(self):
        skill = _flat(self.read("SKILL.md"))
        for needle in ("derive the recommendation first",
                       "the recommended option listed first and labelled `(Recommended)`",
                       "never used to reorder the options",
                       "both at once still give one recommendation, auto"):
            self.assertIn(needle, skill)

    def test_interactive_relay_batches_resume_and_inline_fallback(self):
        skill = _flat(self.read("SKILL.md"))
        for needle in ("Claude Code nests", "batches of 2 to 5 for one phase",
                       "resumes the same subagent with the answers",
                       "run the phase inline in the orchestrator and say so",
                       "A phase with no owner question runs to its commit without a stop"):
            self.assertIn(needle, skill)
        ref = self.ROOT / "references" / "relay-and-summary.md"
        self.assertTrue(ref.is_file())
        flat = _flat(ref.read_text(encoding="utf-8"))
        self.assertIn("never a table", flat)
        self.assertIn("`(Recommended)`", flat)

    def test_pre_run_summary_content_position_and_wait(self):
        skill = _flat(self.read("SKILL.md"))
        for needle in ("Pre-run summary (auto path)", "no owner input",
                       "wait for the owner's go-ahead; write nothing before it",
                       "Another agent's word never counts as the go-ahead"):
            self.assertIn(needle, skill)
        self.assertLess(skill.index("Pick the run mode"),
                        skill.index("Pre-run summary (auto path)"))
        self.assertLess(skill.index("Pre-run summary (auto path)"),
                        skill.index("## 1. Per phase: spec"))


class TestBranchPreflight(_TmpHome):
    """Read-only branch checks before the first unit start of a spec-discuss run."""

    def setUp(self):
        super().setUp()
        self.env["AI_KIT_REFUSE_REAL_HOME"] = "1"
        self.env["GIT_CONFIG_NOSYSTEM"] = "1"
        self.env["GIT_CONFIG_GLOBAL"] = os.devnull

    def _git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True, env=self.env)

    def _repo(self, remote=True, config='{"git": {"branching_strategy": "phase"}}'):
        repo = self.tmp / "repo"
        repo.mkdir()
        self._git("init", "-q", "-b", "main", str(repo))
        self._git("-C", str(repo), "config", "user.email", "t@example.invalid")
        self._git("-C", str(repo), "config", "user.name", "t")
        (repo / "README.md").write_text("init\n", encoding="utf-8")
        if config is not None:
            planning = repo / ".planning"
            planning.mkdir()
            (planning / "config.json").write_text(config, encoding="utf-8")
        self._git("-C", str(repo), "add", "-A")
        self._git("-C", str(repo), "commit", "-q", "-m", "init")
        if remote:
            bare = self.tmp / "remote.git"
            self._git("init", "-q", "--bare", "-b", "main", str(bare))
            self._git("-C", str(repo), "remote", "add", "origin", str(bare))
            self._git("-C", str(repo), "push", "-q", "origin", "main")
        return repo

    def _phase_dir(self, repo, name):
        directory = repo / ".planning" / "phases" / name
        directory.mkdir(parents=True)
        (directory / "CONTEXT.md").write_text("context\n", encoding="utf-8")

    def _stub_gsd(self, data):
        (self.tmp / "fake_gsd.json").write_text(json.dumps(data), encoding="utf-8")
        script = self.tmp / "fake_gsd.py"
        script.write_text(
            "import json\n"
            "import sys\n"
            "from pathlib import Path\n"
            "\n"
            "root = Path(__file__).resolve().parent\n"
            "log = root / \"fake_gsd.log\"\n"
            "with log.open(\"a\", encoding=\"utf-8\") as handle:\n"
            "    handle.write(\" \".join(sys.argv[1:]) + \"\\n\")\n"
            "print(\"note: stub warning\", file=sys.stderr)\n"
            "print(\"stub header\")\n"
            "data = json.loads((root / \"fake_gsd.json\").read_text(encoding=\"utf-8\"))\n"
            "argv = sys.argv[1:]\n"
            "head = argv[:2] == [\"query\", \"config-get\"] and argv[3:4] == [\"--default\"]\n"
            "if head and argv[-1] == \"--raw\":\n"
            "    print(data.get(argv[2], argv[4]))\n"
            "sys.exit(data.get(\"fail\", 0))\n",
            encoding="utf-8")
        return shlex.join([sys.executable, str(script)])

    def _stub_fold(self):
        script = self.tmp / "fake_fold.py"
        script.write_text(
            "import sys\n"
            "from pathlib import Path\n"
            "\n"
            "argv = sys.argv[1:]\n"
            "root = Path(__file__).resolve().parent\n"
            "log = root / \"fake_fold.log\"\n"
            "with log.open(\"a\", encoding=\"utf-8\") as handle:\n"
            "    handle.write(\" \".join(argv) + \"\\n\")\n"
            "if argv[:2] == [\"settings\", \"show\"] and argv[2:3] == [\"--repo\"]:\n"
            "    print(\"remote: origin\")\n"
            "    print(\"targets: main\")\n"
            "    print(\"gates: none\")\n"
            "    sys.exit(0)\n"
            "sys.exit(9)\n",
            encoding="utf-8")
        return str(script)

    def _units(self, text):
        path = self.tmp / "units.txt"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def _run_cli(self, repo, gsd, phases, units, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "branch_preflight.py"), "--repo", str(repo),
             "--gsd", gsd, "--fold-py", self._stub_fold(), "--phases", phases,
             "--units", units, *extra],
            capture_output=True, text=True, check=False, timeout=60, env=self.env)

    def _state(self, repo):
        config = repo / ".planning" / "config.json"
        stack = repo / ".git" / "ai-kit-stack.json"
        refs = subprocess.run(
            ["git", "-C", str(repo), "for-each-ref", "--format=%(refname) %(objectname)"],
            check=True, capture_output=True, text=True, env=self.env).stdout
        head = subprocess.run(
            ["git", "-C", str(repo), "branch", "--show-current"],
            check=True, capture_output=True, text=True, env=self.env).stdout
        config_bytes = config.read_bytes() if config.is_file() else None
        stack_bytes = stack.read_bytes() if stack.is_file() else None
        return config_bytes, stack_bytes, refs, head

    def test_strategy_none_proceeds_without_name_calls(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.splitlines(),
                         ["deferred 5: no phase directory yet", "preflight: ok"])
        log = (self.tmp / "fake_gsd.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(log), 2)
        self.assertTrue(log[0].startswith("query config-get branching_strategy"))
        self.assertTrue(log[1].startswith("query config-get git.branching_strategy"))
        fold = (self.tmp / "fake_fold.log").read_text(encoding="utf-8").splitlines()
        self.assertTrue(fold)
        self.assertTrue(all(line.startswith("settings show") for line in fold))

    def test_padding_only_difference_is_refused(self):
        line = branch_preflight.mismatch_line("5", "gsd/phase-5-x", "gsd/phase-05-x")
        self.assertEqual(
            line,
            "refused gsd_branch_mismatch: phase 5: GSD branch gsd/phase-5-x "
            "differs from unit branch gsd/phase-05-x (strategy phase)")
        self.assertIsNone(
            branch_preflight.mismatch_line("5", "gsd/phase-05-x", "gsd/phase-05-x"))

    def test_unrecorded_head_with_a_local_commit_is_refused(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        self._git("-C", str(repo), "switch", "-q", "-c", "side")
        (repo / "side.txt").write_text("side\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "side.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: side ghp_" + "a" * 36)
        tip = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "side"],
            check=True, capture_output=True, text=True, env=self.env).stdout.strip()
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        expected = ("refused unrecorded_head: HEAD branch side is not a recorded unit and "
                    f"holds 1 commit(s) the trunk lacks: {tip[:12]} feat: side [redacted]")
        self.assertIn(expected, out.stdout)
        self.assertNotIn("ghp_", out.stdout)

    def test_script_stays_read_only_and_shell_free(self):
        source = (SCRIPTS / "branch_preflight.py").read_text(encoding="utf-8")
        self.assertNotIn("shell=True", source)
        self.assertNotIn("ai-kit-commit-fold", source)
        self.assertNotIn("fold_adapters", source)
        self.assertNotIn('"init"', source)
        self.assertNotIn('"guard"', source)
        self.assertNotIn('"execute-phase"', source)
        self.assertIsNone(re.search(r'open\([^)]*["\'][wa]', source))
        self.assertNotIn('"gh" +', source)

    def test_matching_names_proceed(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "phase"})
        self._phase_dir(repo, "05-x")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue(out.stdout.endswith("preflight: ok\n"), out.stdout)
        self.assertNotIn("stub header", out.stdout)

    def test_milestone_strategy_is_refused(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "milestone"})
        self._phase_dir(repo, "05-x")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused gsd_branch_mismatch: phase 5: strategy milestone puts the phase "
            "on one milestone branch, not unit branch gsd/phase-05-x",
            out.stdout)

    def test_repeated_phase_token_is_refused(self):
        repo = self._repo()
        gsd = self._stub_gsd({
            "git.branching_strategy": "phase",
            "git.phase_branch_template": "gsd/{phase}/phase-{phase}-{slug}",
        })
        self._phase_dir(repo, "05-x")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "GSD branch gsd/05/phase-{phase}-x differs from unit branch gsd/05/phase-05-x",
            out.stdout)

    def test_project_token_is_refused(self):
        repo = self._repo()
        gsd = self._stub_gsd({
            "git.branching_strategy": "phase",
            "git.phase_branch_template": "{project}-gsd/phase-{phase}-{slug}",
        })
        self._phase_dir(repo, "05-x")
        self._phase_dir(repo, "02.1-y")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5,2.1", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        refused = [line for line in out.stdout.splitlines() if line.startswith("refused")]
        self.assertEqual(
            refused,
            ["refused gsd_branch_mismatch: template has a token the unit flow "
             "cannot render: {project}"])

    def test_decimal_phase_renders_alike(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "phase"})
        self._phase_dir(repo, "02.1-y")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "2.1", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_fold_rule_matches_fold_adapters(self):
        repo = self._repo(
            config='{"git": {"branching_strategy": "phase", '
                   '"phase_branch_template": "gsd/phase-{phase}-{slug}"}}')
        self._phase_dir(repo, "05-alpha")
        self._phase_dir(repo, "02.1-beta")
        self._phase_dir(repo, "123-gamma")
        template = "gsd/phase-{phase}-{slug}"
        for phase, slug in (("5", "alpha"), ("2.1", "beta"), ("123", "gamma")):
            self.assertEqual(
                branch_preflight.fold_name(template, phase, slug),
                fold_adapters.gsd_unit(str(repo), phase)["branch"])
            self.assertEqual(branch_preflight.phase_slug(str(repo), phase), slug)

    def test_no_phase_directory_is_deferred_and_two_are_not(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "phase"})
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "7", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(
            out.stdout.splitlines(),
            ["deferred 7: no phase directory yet", "preflight: ok"])
        self._phase_dir(repo, "07-a")
        self._phase_dir(repo, "07-b")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "7", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 2, out.stdout)
        self.assertTrue(
            out.stderr.startswith("preflight: cannot check: 2 directories for phase 7"),
            out.stderr)

    def test_head_on_a_recorded_branch_proceeds(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        self._git("-C", str(repo), "switch", "-q", "-c", "side")
        (repo / "side.txt").write_text("side\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "side.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: side work")
        units = self._units(
            "unit phase-05 branch side parent main state open exists yes "
            "tip 000000000000\n")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units)
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_both_reasons_are_printed(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "milestone"})
        self._phase_dir(repo, "05-x")
        self._git("-C", str(repo), "switch", "-q", "-c", "side")
        (repo / "side.txt").write_text("side\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "side.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: side work")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        refused = [line for line in out.stdout.splitlines() if line.startswith("refused")]
        self.assertEqual(len(refused), 2, out.stdout)
        self.assertIn("gsd_branch_mismatch", refused[0])

    def test_bad_input_cannot_check(self):
        repo = self._repo()
        cases = [
            (self._stub_gsd({"fail": 3}), "5", self._units("units: none\n"), ()),
            (self._stub_gsd({"git.branching_strategy": ""}), "5",
             self._units("units: none\n"), ()),
            (self._stub_gsd({"git.branching_strategy": "branch"}), "5",
             self._units("units: none\n"), ()),
            (self._stub_gsd({"git.branching_strategy": "none"}), "5;rm",
             self._units("units: none\n"), ()),
            (self._stub_gsd({"git.branching_strategy": "none"}), ",",
             self._units("units: none\n"), ()),
            (shlex.join([sys.executable]) + ' "unbalanced', "5",
             self._units("units: none\n"), ()),
            (self._stub_gsd({"git.branching_strategy": "none"}), "5",
             self._units("units: none\n"), ("--ws", "../x")),
            (self._stub_gsd({"git.branching_strategy": "none"}), "5",
             str(self.tmp / "missing-units.txt"), ()),
            (self._stub_gsd({"git.branching_strategy": "none"}), "5",
             self._units("unit phase-05 branch side\n"), ()),
        ]
        for gsd, phases, units, extra in cases:
            before = self._state(repo)
            out = self._run_cli(repo, gsd, phases, units, *extra)
            self.assertEqual(self._state(repo), before)
            self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
            self.assertTrue(
                out.stderr.startswith("preflight: cannot check:"), out.stderr)

    def test_help_states_the_inputs_and_the_exit_codes(self):
        out = subprocess.run(
            [sys.executable, str(SCRIPTS / "branch_preflight.py"), "--help"],
            capture_output=True, text=True, check=False, timeout=60, env=self.env)
        self.assertEqual(out.returncode, 0, out.stderr)
        for needle in ("fold.py show --all --repo <repo>", "the resolved GSD command",
                       "0  proceed: prints `preflight: ok`",
                       "1  refused: one `refused <reason>: <detail>` line",
                       "2 cannot check", "deferred <N>: no phase directory yet"):
            self.assertIn(" ".join(needle.split()), _flat(out.stdout))
        # The help's deferred wording is the line the script prints.
        self.assertIn(branch_preflight._deferred("7"), "deferred 7: no phase directory yet")

    def test_no_configured_remote_skips_the_head_check(self):
        repo = self._repo(remote=False)
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        self._git("-C", str(repo), "switch", "-q", "-c", "side")
        (repo / "side.txt").write_text("side\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "side.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: side work")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("preflight: ok", out.stdout)
        self.assertNotIn("unrecorded_head", out.stdout)
        self._git("-C", str(repo), "switch", "-q", "main")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_configured_remote_without_a_tracking_ref_still_checks_head(self):
        repo = self._repo()
        self._git("-C", str(repo), "update-ref", "-d", "refs/remotes/origin/main")
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        self._git("-C", str(repo), "switch", "-q", "-c", "side")
        (repo / "side.txt").write_text("side\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "side.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: side work")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused unrecorded_head: HEAD branch side is not a recorded unit and holds",
            out.stdout)
        self.assertIn("feat: side work", out.stdout)

    def test_unnormalized_directory_suffix_is_refused(self):
        self.assertEqual(branch_preflight.gsd_slug("Intro_V2.x"), "intro-v2-x")
        self.assertEqual(branch_preflight.gsd_slug("demo-slice"), "demo-slice")
        self.assertEqual(branch_preflight.gsd_slug("Привет_мир"), "privet-mir")
        self.assertEqual(branch_preflight.gsd_slug("Объём"), "obem")  # the hard sign drops
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "phase"})
        self._phase_dir(repo, "05-Intro_V2.x")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused gsd_branch_mismatch: phase 5: GSD branch gsd/phase-05-intro-v2-x "
            "differs from unit branch gsd/phase-05-Intro_V2.x (strategy phase)",
            out.stdout)

    def test_legacy_flat_keys_follow_gsd_precedence(self):
        repo = self._repo()
        self._phase_dir(repo, "05-x")
        units = self._units("units: none\n")
        gsd = self._stub_gsd({"branching_strategy": "milestone"})
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units)
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused gsd_branch_mismatch: phase 5: strategy milestone puts the phase "
            "on one milestone branch, not unit branch gsd/phase-05-x",
            out.stdout)
        gsd = self._stub_gsd({
            "branching_strategy": "milestone", "git.branching_strategy": "none"})
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units)
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)
        gsd = self._stub_gsd({
            "git.branching_strategy": "phase",
            "phase_branch_template": "flat/{phase}-{slug}",
        })
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units)
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "GSD branch flat/05-x differs from unit branch gsd/phase-05-x", out.stdout)

    def test_workstream_phase_directory_is_refused(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        directory = repo / ".planning" / "workstreams" / "demo" / "phases" / "05-x"
        directory.mkdir(parents=True)
        units = self._units("units: none\n")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units, "--ws", "demo")
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused gsd_branch_mismatch: phase 5: unit flow cannot see the phase "
            "directory under .planning/workstreams/demo/phases",
            out.stdout)
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units)
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("deferred 5: no phase directory yet", out.stdout)

    def test_local_commit_on_the_trunk_is_refused(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        (repo / "trunk.txt").write_text("trunk\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "trunk.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: local trunk work")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", self._units("units: none\n"))
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused unrecorded_head: HEAD branch main is not a recorded unit and holds "
            "1 commit(s) the trunk lacks: ",
            out.stdout)
        self.assertIn("feat: local trunk work", out.stdout)

    def test_commits_of_a_recorded_unit_are_not_counted(self):
        repo = self._repo()
        gsd = self._stub_gsd({"git.branching_strategy": "none"})
        self._git("-C", str(repo), "switch", "-q", "-c", "unit-a-branch")
        (repo / "a.txt").write_text("a\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "a.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: unit a work")
        self._git("-C", str(repo), "switch", "-q", "-c", "side2")
        (repo / "side.txt").write_text("side\n", encoding="utf-8")
        self._git("-C", str(repo), "add", "side.txt")
        self._git("-C", str(repo), "commit", "-q", "-m", "feat: side work")
        units = self._units(
            "unit phase-05 branch unit-a-branch parent main state open exists yes "
            "tip 000000000000\n"
            "unit phase-06 branch gone-branch parent unit-a-branch state open exists no "
            "tip none\n")
        before = self._state(repo)
        out = self._run_cli(repo, gsd, "5", units)
        self.assertEqual(self._state(repo), before)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn(
            "refused unrecorded_head: HEAD branch side2 is not a recorded unit and holds "
            "1 commit(s) the trunk lacks: ",
            out.stdout)
        self.assertIn("feat: side work", out.stdout)
        self.assertNotIn("feat: unit a work", out.stdout)


# ─── no ladder left in this skill ─────────────────────────────────────────────

# only the fold reason name no_consent may appear; the word itself may not.
FORBIDDEN_PATTERNS = (r"\blaya\b", r"typesafe", r"opencode zen", r"\bzen\b", r"system one",
                      r"(?<!no_)consent", r"--probe", r"missing_api_key", r"backend_unavailable",
                      r"key_check", r"key_source", r"JEV_(BACKEND|ALLOW_REMOTE|MIN_CONFIDENCE)",
                      r"decide\.py")


class TestNoLadderHere(unittest.TestCase):
    """The decision ladder lives in `decisions-advisor`; this skill only asks it (SPEC R8-R10)."""

    ROOT = Path(__file__).resolve().parent.parent / "skills" / "ai-kit-gsd-spec-discuss"
    LADDER_NAMES = {"client_candidates", "find_client", "client_ok", "run_ladder", "call_client"}

    def test_scripts_folder_holds_the_three_helpers_and_the_shapes_copy(self):
        names = sorted(name for name in os.listdir(SCRIPTS) if name != "__pycache__")
        self.assertEqual(
            names, ["branch_preflight.py", "edge_floor.py", "phase_range.py", "secret_shapes.py"])

    def test_scripts_define_no_ladder_or_client_lookup(self):
        for name in ("branch_preflight.py", "edge_floor.py", "phase_range.py"):
            tree = ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))
            defined = {node.name for node in ast.walk(tree)
                       if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
            self.assertFalse(defined & self.LADDER_NAMES, name)

    def test_phase_range_runs_with_no_jev_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            out = subprocess.run(
                [sys.executable, str(SCRIPTS / "phase_range.py"), "--roadmap", "-"],
                input='{"phases":[]}', capture_output=True, text=True, cwd=tmp, timeout=30,
                env={"HOME": str(home), "PATH": os.environ.get("PATH", "")}, check=False)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout)["proposed"], [])

    def test_skill_asks_jev_as_a_black_box_and_points_low_answers_to_it(self):
        skill = " ".join((self.ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("ask the `decisions-advisor` skill and follow its SKILL.md", skill)
        self.assertIn("classifier does not prevent independent advisor reasoning", skill)
        self.assertIn("`needs_fallback` or an item error → the decisions-advisor SKILL.md "
                      "says who decides", skill)
        self.assertIsNone(re.search(r"advisor tool", skill, re.IGNORECASE))

    def test_skill_names_no_backend_or_client_internal(self):
        skill = (self.ROOT / "SKILL.md").read_text(encoding="utf-8")
        for pattern in FORBIDDEN_PATTERNS:
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, skill, re.IGNORECASE))

    def test_references_name_no_backend_or_client_internal(self):
        for path in sorted((self.ROOT / "references").glob("*.md")):
            body = path.read_text(encoding="utf-8")
            for pattern in FORBIDDEN_PATTERNS:
                with self.subTest(file=path.name, pattern=pattern):
                    self.assertIsNone(re.search(pattern, body, re.IGNORECASE))

    def test_consent_pattern_allows_only_the_reason_name(self):
        pattern = next(p for p in FORBIDDEN_PATTERNS if "consent" in p)
        self.assertIsNone(re.search(pattern, "`no_consent`", re.IGNORECASE))
        self.assertIsNotNone(re.search(pattern, "ask for remote consent", re.IGNORECASE))
        self.assertIsNotNone(re.search(pattern, "x_consent", re.IGNORECASE))


# ─── the closed decider list (jev's reference and the log formats) ───

REPO_ROOT = Path(__file__).resolve().parent.parent
JEV_REFERENCE = REPO_ROOT / "skills" / "decisions-advisor" / "reference.md"
LOG_FORMATS = REPO_ROOT / "skills" / "ai-kit-gsd-spec-discuss" / "references" / "log-formats.md"
# Used with .search: a documented cell may hold a first answer before `; second opinion`;
# item-error codes carry colons and digits (`caller_error:http_422`).
ADVISOR_CELL = re.compile(r"(?:^|\s)(?:low 0\.\d\d|forced|error: [a-z0-9_:]+) → advisor$")
CONFIDENT_CELL = re.compile(r"^(?!low )[a-z_]+ 0\.\d\d$")
_FIRST_CODE = re.compile(r"`([^`]+)`")
_SEPARATOR_CELL = re.compile(r"^:?-+:?$")


def log_format_deciders(text):
    """Decider names from the bullets under the `## Deciders` line."""
    lines = text.splitlines()
    start = lines.index("## Deciders")
    names = []
    for line in lines[start + 1:]:
        if line.startswith("#"):
            break
        if line.startswith("- "):
            match = _FIRST_CODE.search(line) if line.startswith("- `") else None
            names.append(match.group(1) if match is not None else line.strip())
    return names


def decider_problems(found, expected=DECIDERS):
    """Sorted missing, extra or duplicate names against the closed list."""
    return sorted(
        [f"missing: {name}" for name in expected if name not in found]
        + [f"extra: {name}" for name in found if name not in expected]
        + [f"duplicate: {name}" for name in set(found) if found.count(name) > 1]
    )


def jev_cells(text):
    """The jev-column cells of every pipe table whose header has a `jev` or `jev (...)` column."""
    cells_out = []
    column = None
    in_table = False
    for line in text.splitlines():
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not in_table:
            in_table = True
            column = next((index for index, cell in enumerate(cells)
                           if cell == "jev" or cell.startswith("jev (")), None)
            continue
        if all(_SEPARATOR_CELL.match(cell) for cell in cells):
            continue
        if column is not None and column < len(cells):
            cells_out.append(cells[column])
    return cells_out


LOG_FIXTURE_MIXED = (
    "| Item | jev | Outcome |\n"
    "|---|---|---|\n"
    "| A1 cache | keep 0.91 | keep the cache (D-<n>) |\n"
    "| A2 path | low 0.48 → advisor | **Advisor:** a temp dir per run (D-<n>) |\n"
    "| A3 retry | error: caller_error:http_422 → advisor | **Advisor:** two retries (D-<n>) |\n"
)
LOG_FIXTURE_NO_LOW = (
    "| Item | jev | Outcome |\n"
    "|---|---|---|\n"
    "| C1 name | rename 0.88 | rename (D-<n>) |\n"
    "| C2 scope | none | **Own reasoning:** out of scope (D-<n>) |\n"
)


class TestDeciderList(unittest.TestCase):
    """SPEC R5: matching closed decider lists and a pinned advisor cell."""

    def test_jev_reference_table_holds_the_closed_list(self):
        found = [name for name, _cell in parse_deciders(JEV_REFERENCE.read_text(encoding="utf-8"))]
        self.assertEqual(decider_problems(found), [])
        self.assertEqual(len(found), 4)

    def test_log_formats_list_holds_the_closed_list_and_points_to_jev(self):
        logs = LOG_FORMATS.read_text(encoding="utf-8")
        self.assertEqual(decider_problems(log_format_deciders(logs)), [])
        section = logs.split("\n## Deciders\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("decisions-advisor", section)
        self.assertIn("retain these receipt labels", section)
        self.assertIsNone(re.search(r"advisor tool", logs, re.IGNORECASE))

    def test_both_lists_agree(self):
        jev_names = {name for name, _cell in
                     parse_deciders(JEV_REFERENCE.read_text(encoding="utf-8"))}
        log_names = set(log_format_deciders(LOG_FORMATS.read_text(encoding="utf-8")))
        self.assertEqual(jev_names, log_names)
        self.assertEqual(jev_names, set(DECIDERS))

    def test_planted_fifth_name_and_removal_fail(self):
        self.assertEqual(decider_problems([*DECIDERS, "owner"]), ["extra: owner"])
        self.assertEqual(decider_problems(list(DECIDERS[:3])), ["missing: default"])
        table = ("\n### Deciders\n\n| Decider | Log cell |\n| --- | --- |\n"
                 + "".join(f"| `{name}` | x |\n" for name in (*DECIDERS, "owner")))
        self.assertEqual(decider_problems([name for name, _cell in parse_deciders(table)]),
                         ["extra: owner"])
        bullets = "## Deciders\n\n" + "".join(f"- `{name}` — x\n" for name in DECIDERS[:3])
        self.assertEqual(decider_problems(log_format_deciders(bullets)), ["missing: default"])
        owner = ("## Deciders\n\n" + "".join(f"- `{name}` — x\n" for name in DECIDERS)
                 + "- owner — x\n")
        self.assertEqual(decider_problems(log_format_deciders(owner)), ["extra: - owner — x"])

    def test_advisor_cell_is_pinned(self):
        logs = _flat(LOG_FORMATS.read_text(encoding="utf-8"))
        for needle in ("`low 0.NN → advisor`", "`forced → advisor`", "`error: <code> → advisor`",
                       "`**Advisor:** <why>`", "`**Advisor** (jev low 0.NN): <why>. Ledger.`",
                       "`choice 0.NN`", "`low 0.NN`", "`not installed`", "`error: <code>`"):
            self.assertIn(needle, logs)

    def test_advisor_cell_and_confident_cell_stay_distinct(self):
        cells = jev_cells(LOG_FIXTURE_MIXED)
        self.assertEqual(cells, ["keep 0.91", "low 0.48 → advisor",
                                 "error: caller_error:http_422 → advisor"])
        self.assertEqual([c for c in cells if ADVISOR_CELL.search(c)],
                         ["low 0.48 → advisor", "error: caller_error:http_422 → advisor"])
        self.assertEqual([c for c in cells if CONFIDENT_CELL.match(c)], ["keep 0.91"])
        self.assertIsNone(CONFIDENT_CELL.match("low 0.48"))

    def test_step_without_a_low_item_writes_no_advisor_cell(self):
        cells = jev_cells(LOG_FIXTURE_NO_LOW)
        self.assertEqual(cells, ["rename 0.88", "none"])
        self.assertFalse(any("advisor" in c for c in cells))
        documented = [c for c in jev_cells(LOG_FORMATS.read_text(encoding="utf-8"))
                      if "advisor" in c]
        self.assertEqual(len(documented), 2)
        for cell in documented:
            self.assertIsNotNone(ADVISOR_CELL.search(cell))

    def test_advisor_cell_separator_is_u2192(self):
        logs = LOG_FORMATS.read_text(encoding="utf-8")
        reference = JEV_REFERENCE.read_text(encoding="utf-8")
        for text in (logs, reference):
            self.assertIn("low 0.NN → advisor", text)
            self.assertNotIn("low 0.NN -> advisor", text)


if __name__ == "__main__":
    unittest.main()
