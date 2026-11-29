"""Per-agent effort advice through a fake jev only."""

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills",
                                "ai-kit-gsd-curated-config"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-spec-review"))

from ai_kit_gsd_curated_config import changelog, cli, effort_jev, gsd_catalog, plan_io, presets
from ai_kit_spec import jev_names

from tests.test_curated_config_plan_edit import _run_plan_set
from tests.test_curated_config_recommend import make_inventory, run_recommend

FAKE_TOKEN = "sk-test-" + "a" * 24
STANDARD_TIERS = ("low", "high", "xhigh")


def no_jev():
    return mock.patch.object(jev_names, "find_jev", return_value=None)


def fake_jev(answers):
    return (mock.patch.object(jev_names, "find_jev", return_value="fake-jev-entry"),
            mock.patch.object(jev_names, "ask_items", return_value=answers))


def tiers_patch(tiers=STANDARD_TIERS):
    return mock.patch.dict(presets.PRESETS["standard"], {
        f"effort.routing_tier_defaults.{band}": value
        for band, value in zip(("light", "standard", "heavy"), tiers, strict=True)})


def plan_for(tiers=STANDARD_TIERS, agents=("gsd-code-fixer", "gsd-executor"), source="preset"):
    def row(key, value, origin):
        return {"key": key, "op": "set", "value": value, "source": origin,
                "why": "x", "existing": None}
    entries = [row(effort_jev.TIER_PREFIX + band, value, "preset")
               for band, value in zip(effort_jev.BANDS, tiers, strict=True)]
    entries += [row(effort_jev.OVERRIDE_PREFIX + agent, "medium", source) for agent in agents]
    entries.append(row("workflow.cross_ai_command", FAKE_TOKEN, "user"))
    return {"host": "codex", "rigor": "standard", "entries": entries, "notes": []}


def entry(plan, key):
    return next(row for row in plan["entries"] if row["key"] == key)


def note(plan):
    return next(n["text"] for n in plan["notes"] if n["kind"] == effort_jev.NOTE_KIND)


class AskRecorder:
    def __init__(self, answers):
        self.calls = []
        self.answers = answers

    def __call__(self, entry, items, env, run=None, strict=False):
        self.calls.append((entry, items, env, run, strict))
        return self.answers


class TestAdviseEffortTracer(unittest.TestCase):
    def test_confident_answers_replace_the_preset_and_say_jev(self):
        plan = plan_for()
        before = copy.deepcopy(plan)
        find, ask = fake_jev({"e0": ("high", 0.95, ""), "e1": ("low", 0.9, "")})
        with tiers_patch(), find, ask:
            out = effort_jev.advise_effort(plan, {})
        fixer = entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-code-fixer")
        self.assertEqual((fixer["value"], fixer["source"], fixer["why"]),
                         ("high", "jev", effort_jev.JEV_WHY))
        self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-executor")["value"], "low")
        self.assertEqual(note(out), "effort decided by: jev")
        self.assertEqual(plan, before)

    def test_no_jev_keeps_presets_and_says_default(self):
        with tiers_patch(), no_jev():
            out = effort_jev.advise_effort(plan_for(), {})
        self.assertEqual(note(out), "effort decided by: default")
        self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-executor")["value"], "medium")


class TestJevNeverGates(unittest.TestCase):
    def test_jev_module_missing(self):
        real = gsd_catalog.load_ai_kit_spec_module
        with tiers_patch(), mock.patch.object(gsd_catalog, "load_ai_kit_spec_module",
                side_effect=lambda name: None if name == "jev_names" else real(name)):
            self.assertEqual(note(effort_jev.advise_effort(plan_for(), {})),
                             "effort decided by: default")

    def test_unusable_answers_keep_the_preset(self):
        for answers in ({"e0": ("high", 0.95, "low"), "e1": ("low", 0.95, "failed")},
                        {"e0": (None, None, "timeout")},
                        {"e0": ("high", 0.5, ""), "e1": ("urgent", 0.99, "")}, {}):
            with self.subTest(answers=answers):
                find, ask = fake_jev(answers)
                with tiers_patch(), find, ask:
                    out = effort_jev.advise_effort(plan_for(), {})
                self.assertEqual(note(out), "effort decided by: default")
                for agent in ("gsd-code-fixer", "gsd-executor"):
                    self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + agent)["value"],
                                     "medium")

    def test_one_confident_answer_is_mixed(self):
        find, ask = fake_jev({"e0": ("high", 0.95, ""), "e1": ("low", 0.4, "")})
        with tiers_patch(), find, ask:
            out = effort_jev.advise_effort(plan_for(), {})
        self.assertEqual(note(out), "effort decided by: mixed")
        self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-code-fixer")["value"], "high")
        self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-executor")["value"], "medium")

    def test_spent_budget_asks_nothing(self):
        run = mock.Mock(side_effect=AssertionError("ran"))
        with tiers_patch(), mock.patch.object(changelog, "JEV_BUDGET_SECONDS", 0), \
                mock.patch.object(jev_names, "find_jev", return_value="fake-jev-entry"):
            out = effort_jev.advise_effort(plan_for(), {}, run)
        run.assert_not_called()
        self.assertEqual(note(out), "effort decided by: default")

    def test_timeout_through_the_real_adapter_keeps_the_preset(self):
        run = mock.Mock(side_effect=subprocess.TimeoutExpired(cmd="jev", timeout=1))
        with tiers_patch(), mock.patch.object(jev_names, "find_jev", return_value="fake-jev-entry"):
            out = effort_jev.advise_effort(plan_for(), {"HOME": "scratch"}, run)
        self.assertEqual(note(out), "effort decided by: default")
        for agent in ("gsd-code-fixer", "gsd-executor"):
            self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + agent)["value"], "medium")


class TestJevPayload(unittest.TestCase):
    def test_items_carry_summaries_only(self):
        rec = AskRecorder({})
        with (tiers_patch(),
              mock.patch.object(jev_names, "find_jev", return_value="fake-jev-entry"),
              mock.patch.object(jev_names, "ask_items", side_effect=rec)):
            effort_jev.advise_effort(plan_for(), {"HOME": "scratch"})
        self.assertEqual(len(rec.calls), 1)
        path, items, env, _run, strict = rec.calls[0]
        self.assertEqual((path, env, strict), ("fake-jev-entry", {"HOME": "scratch"}, True))
        criteria = {"low": "the effort GSD gives its light tier",
                    "high": "the effort GSD gives its standard tier",
                    "xhigh": "the effort GSD gives its heavy tier"}
        self.assertEqual(items, [{"id": f"e{i}", "type": "choice",
                                 "instructions": effort_jev.EFFORT_QUESTION,
                                 "context": f"GSD agent {agent}: {effort_jev.AGENT_PURPOSE[agent]}",
                                 "criteria": criteria} for i, agent in
                                enumerate(("gsd-code-fixer", "gsd-executor"))])
        self.assertNotIn(FAKE_TOKEN, json.dumps(items))
        for item in items:
            context = item["context"]
            self.assertLessEqual(len(context), 300)
            self.assertTrue(all(32 <= ord(c) <= 126 and c not in "{}=" for c in context))

    def test_owner_tier_edit_never_reaches_jev(self):
        plan = plan_for()
        entry(plan, effort_jev.TIER_PREFIX + "light").update(value="inherit", source="user")
        rec = AskRecorder({})
        with (tiers_patch(),
              mock.patch.object(jev_names, "find_jev", return_value="fake-jev-entry"),
              mock.patch.object(jev_names, "ask_items", side_effect=rec)):
            effort_jev.advise_effort(plan, {})
        items = rec.calls[0][1]
        self.assertEqual(list(items[0]["criteria"]), list(STANDARD_TIERS))
        self.assertNotIn("inherit", json.dumps(items))

    def test_find_jev_gets_the_callers_env(self):
        env = {"HOME": "scratch"}
        with tiers_patch(), mock.patch.object(jev_names, "find_jev", return_value=None) as find:
            effort_jev.advise_effort(plan_for(), env)
        find.assert_called_once_with(env)

    def test_choices_dedupe_light_to_heavy(self):
        for tiers, expected in ((("minimal", "medium", "high"), ["minimal", "medium", "high"]),
                                (("low", "low", "xhigh"), ["low", "xhigh"])):
            with tiers_patch(tiers):
                criteria = effort_jev._criteria("standard")
            self.assertEqual(list(criteria), expected)
            if tiers[0] == tiers[1]:
                self.assertEqual(criteria["low"],
                                 "the effort GSD gives its light and standard tiers")
        find, ask = fake_jev({})
        with tiers_patch(("high", "high", "high")), find, ask as asked:
            out = effort_jev.advise_effort(plan_for(), {})
        asked.assert_not_called()
        self.assertEqual(note(out), "effort decided by: default")

    def test_offline_asks_nothing(self):
        find, ask = fake_jev({"e0": ("high", 0.95, "")})
        with tiers_patch(), find as found, ask as asked:
            out = effort_jev.advise_effort(plan_for(), {}, offline=True)
        found.assert_not_called()
        asked.assert_not_called()
        self.assertEqual(note(out), "effort decided by: default")

    def test_seed_purposes_are_short_ascii(self):
        self.assertEqual(set(effort_jev.AGENT_PURPOSE),
                         {"gsd-executor", "gsd-code-fixer", "gsd-code-reviewer"})
        for purpose in effort_jev.AGENT_PURPOSE.values():
            self.assertLessEqual(len(purpose), 300)
            self.assertTrue(all(32 <= ord(c) <= 126 and c not in "{}=" for c in purpose))


class TestNeverAsked(unittest.TestCase):
    def test_user_set_effort_is_never_advised(self):
        find, ask = fake_jev({"e0": ("high", 0.95, "")})
        with tiers_patch(), find, ask as asked:
            out = effort_jev.advise_effort(plan_for(source="user"), {})
        asked.assert_not_called()
        self.assertEqual(note(out), "effort decided by: default")
        self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-executor")["value"], "medium")

    def test_agent_without_a_purpose_keeps_its_preset(self):
        find, ask = fake_jev({})
        with tiers_patch(), find, ask as asked:
            out = effort_jev.advise_effort(plan_for(agents=("gsd-planner",)), {})
        asked.assert_not_called()
        self.assertEqual(entry(out, effort_jev.OVERRIDE_PREFIX + "gsd-planner")["value"], "medium")


class TestCliSeams(unittest.TestCase):
    def _recommend(self, tmp, inv, extra=()):
        inv_path = os.path.join(tmp, "inventory.json")
        plan_path = os.path.join(tmp, "plan.json")
        with open(inv_path, "w", encoding="utf-8") as handle:
            handle.write(plan_io.canonical_json(inv))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(["recommend", "--inventory", inv_path, "--profile", "balanced",
                             "--rigor", "standard", *extra, "--out", plan_path])
        return code, inv_path, plan_path

    def _read(self, path):
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)

    def test_recommend_writes_the_advised_effort_and_the_note(self):
        find, ask = fake_jev({"e0": ("high", 0.95, ""), "e1": ("low", 0.95, "")})
        with tempfile.TemporaryDirectory() as tmp, find, ask:
            code, _, path = self._recommend(tmp, make_inventory(host="codex"))
            plan = self._read(path)
        self.assertEqual(code, 0)
        fixer = entry(plan, effort_jev.OVERRIDE_PREFIX + "gsd-code-fixer")
        self.assertEqual((fixer["value"], fixer["source"]), ("high", "jev"))
        self.assertEqual(entry(plan, effort_jev.OVERRIDE_PREFIX + "gsd-executor")["value"], "low")
        self.assertEqual(note(plan), "effort decided by: jev")

    def test_recommend_without_jev_says_default(self):
        with tempfile.TemporaryDirectory() as tmp, no_jev():
            code, _, path = self._recommend(tmp, make_inventory(host="codex"))
            plan = self._read(path)
        self.assertEqual(code, 0)
        self.assertEqual(entry(plan, effort_jev.OVERRIDE_PREFIX + "gsd-executor")["value"],
                         "medium")
        self.assertEqual(note(plan), "effort decided by: default")

    def test_test_helpers_never_reach_jev(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
            jev_names, "ask_items", side_effect=AssertionError("jev reached")
        ):
            code, plan, _, _ = run_recommend(make_inventory(host="codex"), "--profile",
                                              "balanced", "--rigor", "standard")
            self.assertEqual(code, 0)
            assert plan is not None
            self.assertEqual(note(plan), "effort decided by: default")
            with no_jev():
                code, inv_path, path = self._recommend(tmp, make_inventory(host="codex"))
            self.assertEqual(code, 0)
            code, _, _ = _run_plan_set(path, inv_path, "plan:rigor", "rigorous")
            self.assertEqual(code, 0)
            self.assertEqual(note(self._read(path)), "effort decided by: default")

    def test_offline_asks_nothing_in_recommend_and_header_edits(self):
        find, ask = fake_jev({"e0": ("high", 0.95, "")})
        with tempfile.TemporaryDirectory() as tmp, find as found, ask as asked:
            code, inv_path, path = self._recommend(tmp, make_inventory(host="codex"),
                                                   extra=("--offline",))
            self.assertEqual(code, 0)
            self.assertEqual(note(self._read(path)), "effort decided by: default")
            with (contextlib.redirect_stdout(io.StringIO()),
                  contextlib.redirect_stderr(io.StringIO())):
                code = cli.main(["plan-set", "--plan", path, "--inventory", inv_path,
                                 "--offline", "--", "plan:rigor", "rigorous"])
            self.assertEqual(code, 0)
            self.assertEqual(note(self._read(path)), "effort decided by: default")
            found.assert_not_called()
            asked.assert_not_called()

    def test_header_edit_advises_the_rebuilt_plan(self):
        find, ask = fake_jev({"e0": ("high", 0.95, ""), "e1": ("xhigh", 0.95, ""),
                              "e2": ("low", 0.95, "")})
        with tempfile.TemporaryDirectory() as tmp:
            with no_jev():
                code, inv_path, path = self._recommend(tmp, make_inventory(host="codex"))
            self.assertEqual(code, 0)
            with find, ask, contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                code = cli.main(["plan-set", "--plan", path, "--inventory", inv_path,
                                 "--", "plan:rigor", "rigorous"])
            plan = self._read(path)
        self.assertEqual(code, 0)
        self.assertEqual(plan["rigor"], "rigorous")
        for agent, value in (("gsd-code-fixer", "high"), ("gsd-code-reviewer", "xhigh"),
                             ("gsd-executor", "low")):
            self.assertEqual(entry(plan, effort_jev.OVERRIDE_PREFIX + agent)["value"], value)
        self.assertEqual([n["text"] for n in plan["notes"] if n["kind"] == effort_jev.NOTE_KIND],
                         ["effort decided by: jev"])


if __name__ == "__main__":
    unittest.main()
