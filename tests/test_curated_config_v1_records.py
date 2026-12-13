"""Every v1 entry point stays in cli.py until a dated owner decision says remove."""

import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import unittest

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import cli

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
DECISIONS_PATH = REPO_ROOT / "tests" / "fixtures" / "curated_config_v2" / "v1_decisions.json"
V1_PATH_DOC = REPO_ROOT / "skills" / "ai-kit-gsd-curated-config" / "references" / "v1-path.md"
V1_COMMANDS = (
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
DECISIONS = ("keep", "merge", "remove")
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def load_rows(path: pathlib.Path) -> list:
    """The owner's decision rows, or [] while no decision file exists (no decision yet)."""
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["decisions"]


def parser_subcommands(parser: argparse.ArgumentParser) -> set:
    action = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return set(action.choices)


def v1_entry_point_problems(handlers, parser_choices, rows) -> list:
    """One line per v1 command that lost its handler or subcommand without a remove row."""
    removed = {row.get("command") for row in rows
               if isinstance(row, dict) and row.get("decision") == "remove"}
    problems = [f"row {i} is not a decision object" for i, row in enumerate(rows)
                if not isinstance(row, dict)]
    for cmd in V1_COMMANDS:
        if cmd in removed:
            continue
        if cmd not in handlers:
            problems.append(f"{cmd}: not in cli._COMMAND_HANDLERS and no remove decision")
        if cmd not in parser_choices:
            problems.append(f"{cmd}: not a cli._build_parser() subcommand and no remove decision")
    return problems


def _iso_date(value) -> bool:
    if not isinstance(value, str) or ISO_DATE.fullmatch(value) is None:
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _row_problems(i: int, row) -> list:
    if not isinstance(row, dict):
        return [f"row {i} is not an object"]
    cmd = row.get("command")
    if cmd not in V1_COMMANDS:
        return [f"unknown command {cmd!r}"]
    problems = []
    if row.get("decision") not in DECISIONS:
        problems.append(f"{cmd}: decision must be keep, merge or remove")
    if not _iso_date(row.get("date")):
        problems.append(f"{cmd}: date must be YYYY-MM-DD")
    if row.get("decided_by") != "owner":
        problems.append(f"{cmd}: decided_by must be owner")
    return problems


def decision_row_problems(rows) -> list:
    """Shape problems of the decision rows: one dated owner row per v1 command."""
    problems = []
    counts = dict.fromkeys(V1_COMMANDS, 0)
    for i, row in enumerate(rows):
        problems.extend(_row_problems(i, row))
        cmd = row.get("command") if isinstance(row, dict) else None
        if cmd in counts:
            counts[cmd] += 1
    for cmd in V1_COMMANDS:
        n = counts[cmd]
        if n != 1:
            problems.append(f"{cmd}: {n} decision rows, expected exactly 1")
    return problems


def _valid_rows() -> list:
    return [
        {"command": cmd, "decision": "keep", "date": "2000-01-01", "decided_by": "owner"}
        for cmd in V1_COMMANDS
    ]


class TestV1EntryPoints(unittest.TestCase):
    def test_v1_commands_follow_the_v1_path_order(self):
        removed = {
            row.get("command")
            for row in load_rows(DECISIONS_PATH)
            if isinstance(row, dict) and row.get("decision") == "remove"
        }
        found = re.findall(
            r'python3 "\$ENTRYPOINT" ([a-z-]+)', V1_PATH_DOC.read_text(encoding="utf-8")
        )
        self.assertEqual(found, [cmd for cmd in V1_COMMANDS if cmd in found])
        self.assertLessEqual(set(V1_COMMANDS) - set(found), removed)

    def test_every_v1_entry_point_without_a_remove_row_exists(self):
        problems = v1_entry_point_problems(
            set(cli._COMMAND_HANDLERS),
            parser_subcommands(cli._build_parser()),
            load_rows(DECISIONS_PATH),
        )
        self.assertEqual(problems, [])

    def test_decision_record_shape(self):
        if not DECISIONS_PATH.exists():
            self.assertEqual(load_rows(DECISIONS_PATH), [])
            return
        self.assertEqual(decision_row_problems(load_rows(DECISIONS_PATH)), [])


class TestV1GuardNonVacuity(unittest.TestCase):
    def test_missing_handler_without_remove_row_fails(self):
        problems = v1_entry_point_problems(
            set(V1_COMMANDS) - {"apply-review"}, set(V1_COMMANDS), []
        )
        self.assertEqual(
            problems, ["apply-review: not in cli._COMMAND_HANDLERS and no remove decision"]
        )

    def test_missing_subcommand_without_remove_row_fails(self):
        problems = v1_entry_point_problems(
            set(V1_COMMANDS), set(V1_COMMANDS) - {"detect-frontend"}, []
        )
        self.assertEqual(
            problems,
            ["detect-frontend: not a cli._build_parser() subcommand and no remove decision"],
        )

    def test_remove_row_excuses_the_missing_entry_point(self):
        row = {"command": "apply-review", "decision": "remove", "date": "2000-01-01",
               "decided_by": "owner"}
        present = set(V1_COMMANDS) - {"apply-review"}
        self.assertEqual(v1_entry_point_problems(present, present, [row]), [])

    def test_keep_row_excuses_nothing(self):
        row = {"command": "apply-review", "decision": "keep", "date": "2000-01-01",
               "decided_by": "owner"}
        present = set(V1_COMMANDS) - {"apply-review"}
        problems = v1_entry_point_problems(present, present, [row])
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("apply-review" in line for line in problems))

    def test_a_malformed_row_is_reported_not_a_crash(self):
        present = set(V1_COMMANDS) - {"apply-review"}
        problems = v1_entry_point_problems(present, present, ["not a dict", {"decision": "remove"}])
        self.assertEqual(problems, [
            "row 0 is not a decision object",
            "apply-review: not in cli._COMMAND_HANDLERS and no remove decision",
            "apply-review: not a cli._build_parser() subcommand and no remove decision",
        ])

    def test_row_shape_problems_are_caught(self):
        rows = _valid_rows()
        self.assertEqual(decision_row_problems(rows), [])
        self._check_shape_variants(rows)

    def _check_shape_variants(self, rows):
        cases = (
            ("duplicate", [*rows, dict(rows[0])], "2 decision rows"),
            ("missing", rows[1:], "0 decision rows"),
            ("drop", _replaced(rows, 0, decision="drop"), "decision must be keep, merge or remove"),
            ("bad month", _replaced(rows, 0, date="2000-13-01"), "date must be YYYY-MM-DD"),
            ("slash date", _replaced(rows, 0, date="01/02/2000"), "date must be YYYY-MM-DD"),
            ("agent", _replaced(rows, 0, decided_by="agent"), "decided_by must be owner"),
            ("unknown", _replaced(rows, 0, command="apply-everything"), "unknown command"),
        )
        for name, variant, needle in cases:
            with self.subTest(name):
                self.assertTrue(any(needle in line for line in decision_row_problems(variant)))


def _replaced(rows, index, **changes):
    variant = [dict(row) for row in rows]
    variant[index].update(changes)
    return variant


if __name__ == "__main__":
    unittest.main()
