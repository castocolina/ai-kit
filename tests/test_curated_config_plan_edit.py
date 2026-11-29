"""plan-set / plan-unset and validate_plan (18-14)."""
from __future__ import annotations

import copy
import io
import json
import os
import re
import shlex
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "skills", "ai-kit-gsd-curated-config"),
)

from ai_kit_gsd_curated_config import (
    cli,
    cross_ai,
    gsd_catalog,
    plan_edit,
    plan_header,
    plan_io,
    plan_schema,
    presets,
    recommend,
)

from tests.test_curated_config_golden import build_golden_inventory
from tests.test_curated_config_recommend import cand, no_jev, run_recommend

_NO_JEV = no_jev()


def setUpModule():
    _NO_JEV.start()


def tearDownModule():
    _NO_JEV.stop()


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


def _run_plan_set(plan_path, inv_path, key, value, *, force=False):
    flags = ["plan-set", "--plan", plan_path, "--inventory", inv_path]
    if force:
        flags.append("--force")
    flags.extend(["--", key, value])
    out, err = io.StringIO(), io.StringIO()
    with no_jev(), redirect_stdout(out), redirect_stderr(err):
        code = cli.main(flags)
    return code, out.getvalue(), err.getvalue()


def _run_plan_unset(plan_path, inv_path, key):
    flags = ["plan-unset", key, "--plan", plan_path, "--inventory", inv_path]
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(flags)
    return code, out.getvalue(), err.getvalue()


def _write_pair(tmp, host="claude", rigor="standard", project_config=None):
    inv = build_golden_inventory(host, project_config)
    inv_path = os.path.join(tmp, "inventory.json")
    plan_path = os.path.join(tmp, "plan.json")
    with open(inv_path, "w", encoding="utf-8") as handle:
        handle.write(plan_io.canonical_json(inv))
    code, plan, raw, err = run_recommend(
        inv, "--profile", "adaptive", "--rigor", rigor
    )
    if code != 0 or plan is None or raw is None:
        raise AssertionError(f"recommend failed: {err}")
    with open(plan_path, "wb") as handle:
        handle.write(raw)
    return inv_path, plan_path, inv, plan


def _strict_encode():
    gsd_tools = gsd_catalog.load_ai_kit_spec_module("gsd_tools")
    assert gsd_tools is not None
    return gsd_tools.encode_value_strict


def _partial_runner_plan(inv, plan):
    """Artifact whose runtime (cursor) has no model yet; pi stays in the menu."""
    plan = copy.deepcopy(plan)
    art = plan["artifacts"][0]
    config = art["config"]
    pi_model = config["models"].get("pi")
    if not pi_model:
        pi_model = next(iter(config["models"].values()))
    config.pop("prefer", None)
    config["runtime"] = "cursor"
    config["models"] = {"pi": pi_model}
    config["router_backed"] = {"pi": config["router_backed"].get("pi", False)}
    art["choices"] = {
        "cursor": {"candidates": plan_edit.runtime_candidates(inv, "cursor", plan["rigor"])},
    }
    art["status"] = "needs_choice"
    cmd = next(e for e in plan["entries"] if e["key"] == "workflow.cross_ai_command")
    cmd["status"] = "needs_choice"
    cmd["candidates"] = []
    return plan


def _save_plan(plan_path, inv, plan):
    plan = copy.deepcopy(plan)
    plan["inventory_digest"] = plan_schema.inventory_digest(inv)
    with open(plan_path, "w", encoding="utf-8") as handle:
        handle.write(plan_io.canonical_json(plan))


class TestPlanSetTracer(unittest.TestCase):
    def test_plan_set_rewrites_with_source_user(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            before = _read_bytes(plan_path)
            code, stdout, stderr = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 0, stderr)
            self.assertEqual(stderr, "")
            payload = json.loads(stdout)
            self.assertEqual(payload["op"], "set")
            reloaded, err = plan_io.load_plan(plan_path)
            self.assertIsNone(err)
            assert reloaded is not None
            entry = next(
                e for e in reloaded["entries"] if e["key"] == "workflow.plan_review_convergence"
            )
            self.assertEqual(entry["value"], False)
            self.assertEqual(entry["source"], "user")
            self.assertEqual(entry["why"], "set by the user (plan-set)")
            self.assertNotIn("status", entry)
            keys = [e["key"] for e in reloaded["entries"]]
            self.assertEqual(keys, sorted(keys))
            after = _read_bytes(plan_path)
            self.assertEqual(after, plan_io.canonical_json(reloaded).encode("utf-8"))
            self.assertNotEqual(before, after)

    def test_digest_mismatch_leaves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            plan["inventory_digest"] = "sha256:dead"
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertIn("digest", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_plan_inside_planning_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            config_path = os.path.join(tmp, "project", ".planning", "config.json")
            os.makedirs(os.path.dirname(config_path), exist_ok=True)
            with open(config_path, "w", encoding="utf-8") as handle:
                handle.write("{}")
            inv["existing_config"]["path"] = config_path
            inv["existing_config"]["exists"] = True
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            plan["inventory_digest"] = plan_schema.inventory_digest(inv)
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            inside = os.path.join(tmp, "project", ".planning", "plan.json")
            with open(plan_path, encoding="utf-8") as src:
                body = src.read()
            with open(inside, "w", encoding="utf-8") as handle:
                handle.write(body)
            with open(inside, "rb") as handle:
                raw = handle.read()
            code, _, err = _run_plan_set(
                inside, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertIn(".planning", err)
            with open(inside, "rb") as handle:
                self.assertEqual(handle.read(), raw)

    def test_schema_three_refused(self):
        """D-14: a saved schema-3 plan keeps list semantics out; its bytes stay unchanged."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            plan["schema_version"] = 3
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertIn("schema_version 3 unsupported (expected 4)", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_schema_one_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            plan["schema_version"] = 1
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertTrue(err.rstrip().endswith("; rerun recommend"))
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_duplicate_key_refused_at_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            dup = copy.deepcopy(plan["entries"][0])
            plan["entries"].append(dup)
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertIn("duplicate", err)
            self.assertEqual(_read_bytes(plan_path), raw)


def _routing_rows(plan: dict) -> dict:
    return {e["key"]: e.get("effect") for e in plan["entries"]
            if e["key"].startswith("dynamic_routing.")}


def _entry_of(plan: dict, key: str) -> dict | None:
    return next((e for e in plan["entries"] if e["key"] == key), None)


def _host_pool(inv: dict) -> list[str]:
    return sorted(c["model"] for c in inv["candidates"]
                  if c.get("is_host") and isinstance(c.get("model"), str))


_SLOT = "model_profile_overrides.codex.haiku"
_TIER = "dynamic_routing.tier_models.light"


class TestTierModelCandidates(unittest.TestCase):
    def test_host_candidate_accepted_off_pool_refused_forced_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, _plan = _write_pair(tmp, host="codex")
            pool = sorted(c["model"] for c in inv["candidates"]
                          if c.get("is_host") and isinstance(c.get("model"), str))
            self.assertTrue(pool)
            off = "placeholder-model-999"
            self.assertNotIn(off, pool)
            before = _read_bytes(plan_path)
            key = "dynamic_routing.tier_models.light"
            code, _, err = _run_plan_set(plan_path, inv_path, key, off)
            self.assertEqual(code, 2)
            self.assertIn("is not a candidate for " + key, err)
            self.assertIn("pass --force to pin it anyway", err)
            self.assertEqual(_read_bytes(plan_path), before)
            code, _, err = _run_plan_set(plan_path, inv_path, key, off, force=True)
            self.assertEqual(code, 0, err)
            self.assertEqual(next(e["value"] for e in json.loads(_read_bytes(plan_path))["entries"]
                                  if e["key"] == key), off)
            key = "dynamic_routing.tier_models.heavy"
            code, _, err = _run_plan_set(plan_path, inv_path, key, pool[0])
            self.assertEqual(code, 0, err)
            self.assertEqual(next(e["value"] for e in json.loads(_read_bytes(plan_path))["entries"]
                                  if e["key"] == key), pool[0])

    def test_malformed_tier_model_refused_even_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp, host="codex")
            before = _read_bytes(plan_path)
            for force in (False, True):
                code, _, err = _run_plan_set(plan_path, inv_path,
                    "dynamic_routing.tier_models.light", "two words", force=force)
                self.assertEqual(code, 2)
                self.assertIn("dynamic_routing.tier_models.light: model id must match", err)
                self.assertNotIn("two words", err)
                self.assertEqual(_read_bytes(plan_path), before)

    def test_empty_pool_needs_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv = build_golden_inventory("claude")
            inv["candidates"] = [c for c in inv["candidates"] if not c.get("is_host")]
            inv_path = os.path.join(tmp, "inventory.json")
            plan_path = os.path.join(tmp, "plan.json")
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            code, plan, raw, err = run_recommend(
                inv, "--profile", "adaptive", "--rigor", "standard")
            self.assertEqual(code, 0, err)
            self.assertIsNotNone(plan)
            assert raw is not None
            with open(plan_path, "wb") as handle:
                handle.write(raw)
            key = "dynamic_routing.tier_models.light"
            code, _, err = _run_plan_set(plan_path, inv_path, key, "placeholder-model-1")
            self.assertEqual(code, 2, err)
            self.assertIn("(candidates: none)", err)
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, "placeholder-model-1", force=True)
            self.assertEqual(code, 0, err)

    def test_routing_edit_refreshes_the_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, plan = _write_pair(tmp, host="codex")
            original = _routing_rows(plan)
            self.assertTrue(any(k.startswith("dynamic_routing.tier_models.") for k in original))
            for value in ("false", "true"):
                code, _, err = _run_plan_set(plan_path, inv_path, "dynamic_routing.enabled", value)
                self.assertEqual(code, 0, err)
                rows = _routing_rows(json.loads(_read_bytes(plan_path)))
                if value == "false":
                    self.assertTrue(all(v == presets.DYNAMIC_ROUTING_PARTIAL_EFFECT
                                        for v in rows.values()))
                else:
                    self.assertEqual(rows, original)
            code, _, err = _run_plan_unset(plan_path, inv_path, "dynamic_routing.enabled")
            self.assertEqual(code, 0, err)
            self.assertTrue(all(v == presets.DYNAMIC_ROUTING_PARTIAL_EFFECT for v in
                                _routing_rows(json.loads(_read_bytes(plan_path))).values()))


    def test_slot_edit_moves_the_copied_tier_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp, host="codex")
            slot, tier = _entry_of(plan, _SLOT), _entry_of(plan, _TIER)
            assert slot is not None and tier is not None
            native = slot["value"]["model"]
            self.assertEqual(tier["value"], native)
            for new in [m for m in _host_pool(inv) if m != native][:2]:
                code, _, err = _run_plan_set(
                    plan_path, inv_path, _SLOT,
                    json.dumps({"model": new, "reasoning_effort": "medium"}))
                self.assertEqual(code, 0, err)
                row = _entry_of(json.loads(_read_bytes(plan_path)), _TIER)
                assert row is not None
                self.assertEqual(row["value"], new)
                self.assertEqual(row["why"], f"same model as {_SLOT}")
                self.assertEqual(row["source"], "user")
            code, _, err = _run_plan_unset(plan_path, inv_path, _SLOT)
            self.assertEqual(code, 0, err)
            after = json.loads(_read_bytes(plan_path))
            row = _entry_of(after, _TIER)
            assert row is not None
            self.assertEqual(row["value"], native)
            self.assertEqual(_routing_rows(after), _routing_rows(plan))
            kept = _entry_of(after, _SLOT)
            assert kept is not None
            self.assertEqual(row["source"], kept["source"])

    def test_unset_slot_tier_model_follows_the_kept_override(self):
        held_inv = build_golden_inventory("codex")
        native = held_inv["gsd_core"]["runtime_profile_map"]["codex"]["haiku"]["model"]
        held = next(m for m in _host_pool(held_inv) if m != native)
        config = {"model_profile_overrides": {"codex": {"haiku": {
            "model": held, "reasoning_effort": "medium"}}}}
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp, host="codex", project_config=config)
            slot, tier = _entry_of(plan, _SLOT), _entry_of(plan, _TIER)
            assert slot is not None and tier is not None
            self.assertEqual(slot["op"], "unset")
            self.assertEqual(tier["value"], native)
            code, _, err = _run_plan_unset(plan_path, inv_path, _SLOT)
            self.assertEqual(code, 0, err)
            after = json.loads(_read_bytes(plan_path))
            kept = _entry_of(after, _SLOT)
            assert kept is not None
            self.assertEqual(kept["op"], "keep")
            row = _entry_of(after, _TIER)
            assert row is not None
            self.assertEqual(row["value"], held)

    def test_owner_pinned_tier_model_survives_slot_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp, host="codex")
            slot = _entry_of(plan, _SLOT)
            assert slot is not None
            pin, new = [m for m in _host_pool(inv) if m != slot["value"]["model"]][:2]
            code, _, err = _run_plan_set(plan_path, inv_path, _TIER, pin)
            self.assertEqual(code, 0, err)
            pinned = _routing_rows(json.loads(_read_bytes(plan_path)))
            code, _, err = _run_plan_set(plan_path, inv_path, _SLOT,
                                         json.dumps({"model": new, "reasoning_effort": "medium"}))
            self.assertEqual(code, 0, err)
            code, _, err = _run_plan_unset(plan_path, inv_path, _SLOT)
            self.assertEqual(code, 0, err)
            after = json.loads(_read_bytes(plan_path))
            row = _entry_of(after, _TIER)
            assert row is not None
            self.assertEqual((row["value"], row["source"]), (pin, "user"))
            self.assertEqual(_routing_rows(after), pinned)

    def test_owner_tier_model_choice_survives_slot_edits(self):
        def fields(row):
            assert row is not None
            return tuple(row.get(name) for name in ("op", "value", "source", "why"))
        for edit in ("set-same", "unset"):
            with self.subTest(edit=edit), tempfile.TemporaryDirectory() as tmp:
                inv_path, plan_path, inv, plan = _write_pair(tmp, host="codex")
                slot, tier = _entry_of(plan, _SLOT), _entry_of(plan, _TIER)
                assert slot is not None and tier is not None
                if edit == "unset":
                    code, _, err = _run_plan_unset(plan_path, inv_path, _TIER)
                else:
                    code, _, err = _run_plan_set(plan_path, inv_path, _TIER, tier["value"])
                self.assertEqual(code, 0, err)
                chosen = fields(_entry_of(json.loads(_read_bytes(plan_path)), _TIER))
                self.assertEqual(chosen[2], "user")
                new = next(m for m in _host_pool(inv) if m != slot["value"]["model"])
                code, _, err = _run_plan_set(
                    plan_path, inv_path, _SLOT,
                    json.dumps({"model": new, "reasoning_effort": "medium"}))
                self.assertEqual(code, 0, err)
                after = json.loads(_read_bytes(plan_path))
                self.assertEqual(fields(_entry_of(after, _TIER)), chosen)

    def test_slot_edit_adds_no_tier_model_outside_standard(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp, host="codex", rigor="rigorous")
            self.assertFalse(any(k.startswith(plan_edit.TIER_MODELS_PREFIX)
                                 for k in _routing_rows(plan)))
            slot = _entry_of(plan, _SLOT)
            current = (slot["value"]["model"]
                       if slot and isinstance(slot.get("value"), dict) else None)
            new = next(m for m in _host_pool(inv) if m != current)
            code, _, err = _run_plan_set(plan_path, inv_path, _SLOT,
                                         json.dumps({"model": new, "reasoning_effort": "medium"}))
            self.assertEqual(code, 0, err)
            after = json.loads(_read_bytes(plan_path))
            self.assertFalse(any(k.startswith(plan_edit.TIER_MODELS_PREFIX)
                                 for k in _routing_rows(after)))

    def test_unset_slot_without_gsd_default_drops_the_tier_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp, host="cursor")
            self.assertIsNotNone(_entry_of(plan, _TIER))
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "model_profile_overrides.cursor.haiku"
            )
            self.assertEqual(code, 0, err)
            after = json.loads(_read_bytes(plan_path))
            self.assertIsNone(_entry_of(after, _TIER))
            self.assertTrue(all(v == presets.DYNAMIC_ROUTING_PARTIAL_EFFECT
                                for v in _routing_rows(after).values()))

    def test_hand_added_tier_model_names_its_host_effect(self):
        expected = {"claude": "so it picks the first-spawn model of every agent in its tier",
                    "pi": "so a tier model does not change pi's model"}
        for host_name, text in expected.items():
            with self.subTest(host=host_name), tempfile.TemporaryDirectory() as tmp:
                inv_path, plan_path, inv, plan = _write_pair(tmp, host=host_name)
                self.assertFalse(any(k.startswith(plan_edit.TIER_MODELS_PREFIX)
                                     for k in _routing_rows(plan)))
                pool = sorted(c["model"] for c in inv["candidates"]
                              if c.get("is_host") and isinstance(c.get("model"), str))
                key = "dynamic_routing.tier_models.light"
                value = pool[0] if pool else "placeholder-model-1"
                code, _, err = _run_plan_set(plan_path, inv_path, key, value, force=not pool)
                self.assertEqual(code, 0, err)
                effect = _routing_rows(json.loads(_read_bytes(plan_path)))[key]
                self.assertTrue(effect.startswith("unverified"), effect)
                self.assertIn(text, effect)


class TestPlanSetRefusals(unittest.TestCase):
    def test_pi_sonnet_session_bare_id_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp, host="pi")
            code, _, err = _run_plan_set(
                plan_path, inv_path, "model_profile_overrides.pi.sonnet", "claude-sonnet-5"
            )
            self.assertEqual(code, 0, err)
            saved = json.loads(_read_bytes(plan_path))
            entry = next(
                e for e in saved["entries"] if e["key"] == "model_profile_overrides.pi.sonnet"
            )
            self.assertEqual(
                (entry["op"], entry["value"], entry["source"]),
                ("set", "claude-sonnet-5", "user"),
            )

    def test_pi_sonnet_other_values_refused_even_forced(self):
        for value in ("router-env/my-coding", "gpt-5.6-terra", "anthropic/claude-sonnet-5"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                inv_path, plan_path, _inv, _plan = _write_pair(tmp, host="pi")
                raw = _read_bytes(plan_path)
                code, _, err = _run_plan_set(
                    plan_path, inv_path, "model_profile_overrides.pi.sonnet", value, force=True
                )
                self.assertEqual(code, 2, err)
                self.assertEqual(_read_bytes(plan_path), raw)

    def test_pi_sonnet_refused_without_session_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = _write_pair(tmp, host="pi")
            inv["pi_session"] = {"provider": None}
            call = plan_edit.EditCall(plan, inv, True, _strict_encode())
            with self.assertRaisesRegex(plan_edit.PlanEditError, "PI_PROVIDER.*plan-unset"):
                plan_edit.plan_set(call, "model_profile_overrides.pi.sonnet", "anything")

    def test_pi_unset_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp, host="pi")
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "model_profile_overrides.pi.sonnet"
            )
            self.assertEqual(code, 0, err)

    def _assert_refusal(self, tmp, argv_extra, needle):
        inv_path, plan_path, _inv, _plan = _write_pair(tmp)
        raw = _read_bytes(plan_path)
        code, _, err = _run_plan_set(plan_path, inv_path, *argv_extra)
        self.assertEqual(code, 2, err)
        self.assertIn(needle, err)
        self.assertEqual(_read_bytes(plan_path), raw)

    def test_rejected_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            inv["gsd_core"]["valid_keys"]["rejected"].append("workflow.plan_review_convergence")
            inv["gsd_core"]["valid_keys"]["accepted"] = [
                k
                for k in inv["gsd_core"]["valid_keys"]["accepted"]
                if k != "workflow.plan_review_convergence"
            ]
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            plan["inventory_digest"] = plan_schema.inventory_digest(inv)
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            with open(plan_path, "rb") as handle:
                raw = handle.read()
            for force in (False, True):
                code, _, err = _run_plan_set(
                    plan_path,
                    inv_path,
                    "workflow.plan_review_convergence",
                    "false",
                    force=force,
                )
                self.assertEqual(code, 2)
                self.assertIn("rejected", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_bare_value_for_json_keys_is_a_refusal(self):
        """B WR-02 / C-W7: a bare word for a JSON-typed key is exit 2, never a traceback."""
        for key in (
            "review.default_reviewers",
            "agent_skills.gsd-planner",
            "agent_skills_security.trusted_global_roots",
        ):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                self._assert_refusal(tmp, (key, "codex"), "expected a JSON list of strings")
        self.assertRaisesRegex(
            plan_edit.PlanEditError,
            "expected a JSON object",
            plan_edit.parse_value,
            "models",
            "{oops",
            {"a": 1},
        )

    def test_branch_and_path_keys_keep_the_typed_text(self):
        """A branch or path name is never coerced to a number, a bool or a list."""
        for key in ("git.base_branch", "git.phase_branch_template", "git.milestone_branch_template",
                    "git.quick_branch_template", "graphify.graph_path", "claude_md_path"):
            for raw in ("3.10", "1e3", "2024", "true", "[1]", "develop"):
                with self.subTest(key=key, raw=raw):
                    self.assertEqual(plan_edit.parse_value(key, raw, None), raw)

    def test_a_branch_name_config_set_would_retype_is_refused_unchanged(self):
        for raw in ("3.10", "1e3", "2024", "true"):
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as tmp:
                self._assert_refusal(tmp, ("git.base_branch", raw),
                                     "would be re-typed by config-set")

    def test_timeout_floor(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_refusal(tmp, ("workflow.cross_ai_timeout", "1799"), "1800")
            self._assert_refusal(tmp, ("workflow.cross_ai_timeout", "1799",), "1800")
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_timeout", "1799", force=True
            )
            self.assertEqual(code, 2)
            self.assertIn("1800", err)
            self.assertEqual(_read_bytes(plan_path), raw)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_timeout", "abc", force=True
            )
            self.assertEqual(code, 2)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_cross_ai_command_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_refusal(
                tmp,
                ("workflow.cross_ai_command", "node other.mjs"),
                "full permissions",
            )
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _stdout, err = _run_plan_set(
                plan_path,
                inv_path,
                "workflow.cross_ai_command",
                "node other.mjs",
                force=True,
            )
            self.assertEqual(code, 0, err)
            plan, _ = plan_io.load_plan(plan_path)
            assert plan is not None
            entry = next(e for e in plan["entries"] if e["key"] == "workflow.cross_ai_command")
            self.assertTrue(entry.get("forced"))
            self.assertIn("full permissions", err)

    def test_every_command_key_guarded(self):
        """U-1: each command-valued gsd-core key gets the D-44 guard."""
        for key in sorted(set(cross_ai.COMMAND_KEYS) - {"workflow.cross_ai_command"}):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                self._assert_refusal(tmp, (key, "./evil.sh"), "full permissions")
                inv_path, plan_path, _inv, _plan = _write_pair(tmp)
                code, _, err = _run_plan_set(plan_path, inv_path, key, "./evil.sh", force=True)
                self.assertEqual(code, 0, err)
                self.assertIn("full permissions", err)
                plan, _ = plan_io.load_plan(plan_path)
                assert plan is not None
                entry = next(e for e in plan["entries"] if e["key"] == key)
                self.assertEqual((entry["value"], entry.get("forced")), ("./evil.sh", True))

    def test_command_key_set_covers_gsd_core_command_keys(self):
        self.assertTrue(
            {
                "workflow.cross_ai_command",
                "workflow.plan_bounce_script",
                "workflow.code_review_command",
                "workflow.test_command",
                "workflow.build_command",
            }
            <= set(cross_ai.COMMAND_KEYS)
        )

    def test_effort_outside_the_gsd_set_refused_even_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            before = _read_bytes(plan_path)
            key = "effort.agent_overrides.gsd-executor"
            for force in (False, True):
                with self.subTest(force=force):
                    code, _out, err = _run_plan_set(plan_path, inv_path, key, "BOGUS", force=force)
                    self.assertEqual(code, 2, err)
                    self.assertIn(f"{key}: effort must be one of", err)
                    self.assertNotIn("BOGUS", err)
                    self.assertEqual(_read_bytes(plan_path), before)

    def test_effort_inherit_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            key = "effort.agent_overrides.gsd-executor"
            code, _out, err = _run_plan_set(plan_path, inv_path, key, "inherit")
            self.assertEqual(code, 0, err)
            plan, _ = plan_io.load_plan(plan_path)
            assert plan is not None
            entry = next(e for e in plan["entries"] if e["key"] == key)
            self.assertEqual(entry["value"], "inherit")

    def test_bad_model_id_refused_even_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            before = _read_bytes(plan_path)
            key = "model_overrides.gsd-executor"
            for force in (False, True):
                with self.subTest(force=force):
                    code, _out, err = _run_plan_set(
                        plan_path, inv_path, key, "two words", force=force
                    )
                    self.assertEqual(code, 2, err)
                    self.assertIn(f"{key}: model id must match", err)
                    self.assertNotIn("two words", err)
                    self.assertEqual(_read_bytes(plan_path), before)

    def test_unsafe_model_id_refused_even_forced(self):
        """U-4: a model id reaches CLI argv, so --force never admits an option-like id."""
        for key in ("review.models.opencode", "script:cross-ai.model.pi"):
            for bad in ("a b", "x;rm", "$(id)"):
                with self.subTest(key=key, bad=bad), tempfile.TemporaryDirectory() as tmp:
                    inv_path, plan_path, _inv, _plan = _write_pair(tmp)
                    raw = _read_bytes(plan_path)
                    code, _, err = _run_plan_set(plan_path, inv_path, key, bad, force=True)
                    self.assertEqual(code, 2, err)
                    self.assertIn("must match", err)
                    self.assertEqual(_read_bytes(plan_path), raw)
            # argparse already rejects a dash-led positional; the API refuses it too.
            with tempfile.TemporaryDirectory() as tmp:
                _inv_path, _plan_path, inv, plan = _write_pair(tmp)
                call = plan_edit.EditCall(plan, inv, True, _strict_encode())
                with self.assertRaisesRegex(plan_edit.PlanEditError, "must match"):
                    plan_edit.plan_set(call, key, "--yolo")

    def test_canonical_command_clears_forced(self):
        """B IN-01: re-setting the canonical runner drops a stale forced flag."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            key = "workflow.cross_ai_command"
            code, _, err = _run_plan_set(plan_path, inv_path, key, "node other.mjs", force=True)
            self.assertEqual(code, 0, err)
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, "node .planning/scripts/cross-ai.mjs"
            )
            self.assertEqual(code, 0, err)
            plan, _ = plan_io.load_plan(plan_path)
            assert plan is not None
            entry = next(e for e in plan["entries"] if e["key"] == key)
            self.assertNotIn("forced", entry)

    def test_skill_not_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_refusal(
                tmp,
                ("agent_skills.gsd-executor", '["not-installed"]'),
                "not installed",
            )
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "agent_skills.gsd-executor",
                '["not-installed"]',
                force=True,
            )
            self.assertEqual(code, 2)
            self.assertIn("not installed", err)

    def test_reviewers_outside_lane(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_refusal(
                tmp,
                ("review.default_reviewers", '["nolane"]'),
                "not a candidate",
            )
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "review.default_reviewers",
                '["nolane"]',
                force=True,
            )
            self.assertEqual(code, 0, err)

    def test_host_slug_never_a_review_lane(self):
        """B WR-05/D-11: --force admits a non-lane slug but never the host's own."""
        for host in ("claude", "codex", "opencode"):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                inv_path, plan_path, _inv, plan = _write_pair(tmp, host=host)
                raw = _read_bytes(plan_path)
                for force in (False, True):
                    code, _, err = _run_plan_set(
                        plan_path,
                        inv_path,
                        "review.default_reviewers",
                        f'["{host}"]',
                        force=force,
                    )
                    self.assertEqual(code, 2)
                    self.assertIn("host CLI", err)
                self.assertEqual(_read_bytes(plan_path), raw)
                edited = copy.deepcopy(plan)
                edited["entries"] = [
                    e
                    for e in edited["entries"]
                    if e["key"] != "review.default_reviewers"
                ]
                edited["entries"].append(
                    {
                        "key": "review.default_reviewers",
                        "op": "set",
                        "value": [host],
                        "source": "user",
                        "why": "hand edit",
                    }
                )
                problem = plan_io.validate_plan(edited)
                assert problem is not None
                self.assertIn("host CLI", problem)

    def test_trusted_root_absolute_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_refusal(
                tmp,
                (
                    "agent_skills_security.trusted_global_roots",
                    '["/abs/path"]',
                ),
                "not a candidate",
            )
            # --force passes the candidate gate but never the ~/ shape rule (validate_plan).
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            raw = _read_bytes(plan_path)
            for bad in ('"/abs/path"', '"~/../.."', '"~/a/../../b"', '"~/"'):
                # Keep the needed ai-kit root so only the ~/ shape rule can refuse.
                code, _, err = _run_plan_set(
                    plan_path,
                    inv_path,
                    "agent_skills_security.trusted_global_roots",
                    f'[{bad},"~/.local/share/ai-kit/skills"]',
                    force=True,
                )
                self.assertEqual(code, 2, bad)
                self.assertIn("~/-relative", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_trusted_root_traversal_after_decision(self):
        """B WR-04: once decided, ``~/..`` traversal is still refused without --force."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            key = "agent_skills_security.trusted_global_roots"
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, '["~/.local/share/ai-kit/skills"]'
            )
            self.assertEqual(code, 0, err)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, '["~/.local/share/ai-kit/skills","~/../.."]'
            )
            self.assertEqual(code, 2)
            self.assertIn("~/-relative", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_forged_existing_trusted_roots(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            good_plan = copy.deepcopy(plan)
            vault = os.path.join(tmp, "vault")
            for entry in plan["entries"]:
                if entry["key"] == "agent_skills_security.trusted_global_roots":
                    entry["existing"] = [vault]
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            raw = _read_bytes(plan_path)
            payload = json.dumps([vault])
            for force in (False, True):
                code, _, err = _run_plan_set(
                    plan_path,
                    inv_path,
                    "agent_skills_security.trusted_global_roots",
                    payload,
                    force=force,
                )
                self.assertEqual(code, 2)
                self.assertIn("trusted_global_roots", err)
            with open(plan_path, "rb") as handle:
                self.assertEqual(handle.read(), raw)
            self.assertIsNone(plan_io.check_plan_inventory(good_plan, inv))


class TestPlanHostBinding(unittest.TestCase):
    """B WR-03: a hand-edited plan host is refused by every loader."""

    def test_edited_host_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            plan["host"] = "codex"
            self.assertIsNone(plan_io.validate_plan(plan))
            problem = plan_io.check_plan_inventory(plan, inv)
            assert problem is not None
            self.assertIn("does not match the inventory host", problem)
            _save_plan(plan_path, inv, plan)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertIn("inventory host", err)
            self.assertEqual(_read_bytes(plan_path), raw)


class TestPlanSetWarnings(unittest.TestCase):
    def test_unprobed_key_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.live_dom_uat", "true"
            )
            self.assertEqual(code, 0, err)
            self.assertIn("not probed", err)

    def test_timeout_syncs_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_timeout", "3600"
            )
            self.assertEqual(code, 0, err)
            plan, _ = plan_io.load_plan(plan_path)
            assert plan is not None
            entry = next(e for e in plan["entries"] if e["key"] == "workflow.cross_ai_timeout")
            self.assertEqual(entry["value"], 3600)
            self.assertEqual(plan["artifacts"][0]["config"]["outer_timeout_s"], 3600)

    def test_timeout_1800_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_timeout", "1800"
            )
            self.assertEqual(code, 0, err)


class TestPlanValidator(unittest.TestCase):
    def _golden_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, _inv, plan = _write_pair(tmp)
            return copy.deepcopy(plan)

    def test_valid_plan_ok(self):
        plan = self._golden_plan()
        self.assertIsNone(plan_io.validate_plan(plan))

    def test_duplicate_key(self):
        plan = self._golden_plan()
        plan["entries"].append(copy.deepcopy(plan["entries"][0]))
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("duplicate", problem)

    def test_set_missing_value(self):
        plan = self._golden_plan()
        plan["entries"][0]["value"] = None
        plan["entries"][0].pop("status", None)
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn(plan["entries"][0]["key"], problem)

    def test_bad_host(self):
        plan = self._golden_plan()
        plan["host"] = "windows"
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("host", problem)

    def test_timeout_1799(self):
        plan = self._golden_plan()
        for entry in plan["entries"]:
            if entry["key"] == "workflow.cross_ai_timeout":
                entry["value"] = 1799
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("1800", problem)

    def test_forced_command_ok(self):
        plan = self._golden_plan()
        for entry in plan["entries"]:
            if entry["key"] == "workflow.cross_ai_command":
                entry["value"] = "node other.mjs"
                entry["forced"] = True
        self.assertIsNone(plan_io.validate_plan(plan))

    def test_unforced_command_key_rejected(self):
        """U-1: a hand-edited command value needs forced, for every command key."""
        for key in sorted(cross_ai.COMMAND_KEYS):
            with self.subTest(key=key):
                plan = self._golden_plan()
                plan["entries"] = [e for e in plan["entries"] if e["key"] != key]
                plan["entries"].append(
                    {"key": key, "op": "set", "value": "./evil.sh", "source": "user"}
                )
                problem = plan_io.validate_plan(plan)
                assert problem is not None
                self.assertIn(key, problem)
                plan["entries"][-1]["forced"] = True
                if key == "workflow.cross_ai_command":
                    continue  # its forced path is test_forced_command_ok (execution coupling)
                self.assertIsNone(plan_io.validate_plan(plan))

    def test_unsafe_model_id_rejected(self):
        """U-4: hand-edited model ids (entry and runner artifact) keep the safe charset."""
        plan = self._golden_plan()
        for entry in plan["entries"]:
            if entry["key"] == "review.models.opencode":
                entry["value"] = "-x"
        problem = plan_io.validate_plan(plan)
        assert problem is not None
        self.assertIn("review.models.opencode", problem)
        plan = self._golden_plan()
        runner_id = next(iter(plan["artifacts"][0]["config"]["models"]))
        plan["artifacts"][0]["config"]["models"][runner_id] = "--yolo"
        problem = plan_io.validate_plan(plan)
        assert problem is not None
        self.assertIn("must match", problem)

    def test_needs_choice_none_ok(self):
        plan = self._golden_plan()
        for entry in plan["entries"]:
            if entry["key"] == "agent_skills_security.trusted_global_roots":
                entry["value"] = None
                entry["status"] = "needs_choice"
        self.assertIsNone(plan_io.validate_plan(plan))

    def test_artifact_effort_is_a_token_on_a_runner_with_a_model(self):
        """WR-06 / 37 D-07: effort is optional; any runner with a model, any level token."""
        for effort, want in (
            ({}, None),
            ({"pi": "medium"}, None),
            ({"pi": "max"}, None),
            ({"pi": "ultra"}, None),
            ({"cursor": "medium"}, None),
            ({"opencode": "xhigh"}, None),
            ({"codex": "medium"}, "artifacts[0].config.effort: id 'codex' has no model"),
            (["medium"], "artifacts[0].config.effort: expected object"),
        ):
            with self.subTest(effort=effort):
                plan = self._golden_plan()
                plan["artifacts"][0]["config"]["effort"] = effort
                problem = plan_io.validate_plan(plan)
                if want is None:
                    self.assertIsNone(problem)
                else:
                    self.assertIn(want, str(problem))

    def test_artifact_effort_outside_the_token_shape_is_refused(self):
        """Non-vacuity: every level outside the D-07 shape is refused, the value not echoed."""
        pattern = cross_ai.EFFORT_LEVEL_RE.pattern
        for level in ("High", "hi gh", "-low", "a" * 17, "", 3, None):
            with self.subTest(level=level):
                plan = self._golden_plan()
                plan["artifacts"][0]["config"]["effort"] = {"pi": level}
                self.assertEqual(
                    plan_io.validate_plan(plan),
                    f"artifacts[0].config.effort.pi: level must be a token matching {pattern}",
                )

    def test_artifact_bad_path(self):
        plan = self._golden_plan()
        plan["artifacts"][0]["path"] = "../x.mjs"
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("path", problem)

    def test_runtime_host_id(self):
        plan = self._golden_plan()
        plan["artifacts"][0]["config"]["runtime"] = "claude"
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("runtime", problem)

    def test_saved_model_outside_the_floor_refused_and_an_unusual_shape_kept(self):
        plan = self._golden_plan()
        models = plan["artifacts"][0]["config"]["models"]
        models["pi"] = "placeholder-model-1"
        self.assertIsNone(plan_io.validate_plan(plan))
        models["cursor"] = "placeholder-model-1[effort=high]"
        self.assertIsNone(plan_io.validate_plan(plan))
        models["pi"] = "-placeholder-model-1"
        problem = plan_io.validate_plan(plan)
        assert problem is not None
        self.assertIn("must match the runner floor", problem)

    def test_trusted_root_abs_without_existing(self):
        plan = self._golden_plan()
        for entry in plan["entries"]:
            if entry["key"] == "agent_skills_security.trusted_global_roots":
                entry["value"] = ["/abs/path"]
                entry.pop("status", None)
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("trusted_global_roots", problem)

    def test_timeout_problem_one_rule(self):
        self.assertIsNone(plan_io.timeout_problem("t", 1800))
        for bad in (1799, True, "1800", None, 1800.0):
            problem = plan_io.timeout_problem("t", bad)
            assert problem is not None
            self.assertIn("t must be an integer >= 1800", problem)
        plan = self._golden_plan()
        plan["artifacts"][0]["config"]["outer_timeout_s"] = True
        problem = plan_io.validate_plan(plan)
        assert problem is not None
        self.assertIn("outer_timeout_s must be an integer >= 1800", problem)

    def test_home_relative_root(self):
        ok = ("~/.agents/skills/x", "~/a/../b", "~/vault")
        bad = ("~/", "~/..", "~/../..", "~/a/../../b", "/abs", "~//etc", "~user/x")
        for root in ok:
            self.assertTrue(plan_io.home_relative_root(root), root)
        for root in bad:
            self.assertFalse(plan_io.home_relative_root(root), root)

    def test_runner_choices_match_recommend(self):
        """PT-09: plan-set/plan-unset list the runner choices recommend lists."""
        from tests.test_curated_config_recommend import cand, make_inventory

        rows = [
            cand("a-model", runtime="pi", is_host=False, price=1.0),
            cand("a-model-fast", runtime="pi", is_host=False, price=0.5,
                 fast_twin_of="a-model"),
            cand("router-env/x", runtime="pi", is_host=False, price=0.1, is_router=True),
            cand("b-model", runtime="pi", is_host=False, price=2.0),
        ]
        inv = make_inventory(host="claude", candidates=rows)
        inv["installed_runtimes"] = ["pi"]
        for rigor in ("mvp", "standard", "rigorous"):
            target = cross_ai.exec_targets(inv, rigor)[0]
            self.assertIsNone(target.model)
            self.assertEqual(plan_edit.runtime_candidates(inv, "pi", rigor), target.candidates)
        listed = [c["model"] for c in plan_edit.runtime_candidates(inv, "pi", "standard")]
        self.assertEqual(listed, ["a-model", "b-model"])

    def test_agent_skill_check_matches_recommend(self):
        """PT-08: plan-set admits exactly the skills recommend would wire."""
        def row(name, kind, **extra):
            return {"name": name, "root_kind": kind, "root": "r", "plugin": None,
                    "real_dir": "<r>/" + name, "real_dir_home": None,
                    "escapes_root": False, "addressable": True, "description": "", **extra}

        inv = {"skills": [
            row("ok", "global"),
            row("esc", "project", escapes_root=True),
            row("away", "global", escapes_root=True),
            row("bad name", "global", addressable=False),
        ], "existing_config": {"values": {}}}
        self.assertEqual(plan_edit._check_agent_skills(inv, "k", ["ok"]), ["ok"])
        for name, needle in (
            ("esc", "outside the project"),
            ("away", "outside the home directory"),
            ("bad name", "not installed"),
            ("ghost", "not installed"),
        ):
            with self.subTest(name=name), self.assertRaises(plan_edit.PlanEditError) as ctx:
                plan_edit._check_agent_skills(inv, "k", [name])
            self.assertIn(needle, str(ctx.exception))

    def test_agent_skill_invalid_name(self):
        plan = self._golden_plan()
        for entry in plan["entries"]:
            if entry["key"] == "agent_skills.gsd-executor":
                entry["value"] = ["../evil"]
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("gsd-executor", problem)

    def test_keep_native_slot_ok(self):
        plan = self._golden_plan()
        plan["entries"].append({
            "key": "models.native_slot",
            "op": "keep",
            "value": "opus",
            "existing": None,
            "source": "preset",
            "why": "native slot",
        })
        self.assertIsNone(plan_io.validate_plan(plan))

    def test_artifact_empty_target_coverage(self):
        plan = self._golden_plan()
        art = plan["artifacts"][0]
        art["config"]["runtime"] = "pi"
        art["config"]["models"] = {}
        art["config"]["router_backed"] = {}
        art["choices"] = {}
        art["status"] = "ok"
        problem = plan_io.validate_plan(plan)
        self.assertIsNotNone(problem)
        assert problem is not None
        self.assertIn("pi", problem)


class TestScriptPseudoKeys(unittest.TestCase):
    CURSOR_MODEL = "gemini-3.8-flash-low"

    def test_cursor_script_target_checks_installed_runtime_id(self):
        call = plan_edit.EditCall(
            plan={"host": "claude"},
            inv={"installed_runtimes": ["cursor"]},
            force=False,
            encode=lambda _key, _value: "",
        )
        plan_edit._assert_runner_target(call, "cursor")
        blocked = call._replace(inv={"installed_runtimes": ["cursor-agent"]})
        with self.assertRaises(plan_edit.PlanEditError):
            plan_edit._assert_runner_target(blocked, "cursor")

    def _setup_partial(self, tmp):
        inv_path, plan_path, inv, plan = _write_pair(tmp)
        partial = _partial_runner_plan(inv, plan)
        _save_plan(plan_path, inv, partial)
        return inv_path, plan_path, inv, partial

    def test_fill_last_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = self._setup_partial(tmp)
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "script:cross-ai.model.cursor",
                self.CURSOR_MODEL,
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            art = reloaded["artifacts"][0]
            self.assertEqual(art["config"]["models"]["cursor"], self.CURSOR_MODEL)
            self.assertEqual(art["choices"], {})
            self.assertEqual(art["status"], "ok")
            self.assertEqual(art["source"], "user")
            cmd = next(
                e for e in reloaded["entries"] if e["key"] == "workflow.cross_ai_command"
            )
            self.assertNotIn("status", cmd)
            self.assertNotIn("candidates", cmd)
            self.assertFalse(any(e["key"].startswith("script:") for e in reloaded["entries"]))

    def test_model_not_in_inventory_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = self._setup_partial(tmp)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "script:cross-ai.model.cursor",
                "not-a-cursor-model",
            )
            self.assertEqual(code, 2)
            self.assertIn("not listed", err)
            self.assertEqual(_read_bytes(plan_path), raw)
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "script:cross-ai.model.cursor",
                "not-a-cursor-model",
                force=True,
            )
            self.assertEqual(code, 0, err)

    def test_invalid_targets_refused(self):
        cases = [
            ("script:cross-ai.model.claude", "some-model"),
            ("script:cross-ai.model.claude", "other"),
            ("script:cross-ai.runtime", '["placeholder-cli-1"]'),
            ("script:cross-ai.runtime", "[]"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = self._setup_partial(tmp)
            for key, value in cases:
                raw = _read_bytes(plan_path)
                for force in (False, True):
                    code, _, _err = _run_plan_set(
                        plan_path, inv_path, key, value, force=force
                    )
                    self.assertEqual(code, 2, (key, value, force))
                    self.assertEqual(_read_bytes(plan_path), raw)

    def test_runtime_switch_to_a_runner_with_a_model_keeps_the_menu(self):
        """D-14: switching to a modeled runner keeps both models and clears choices."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            art = plan["artifacts"][0]
            art["config"]["models"]["cursor"] = self.CURSOR_MODEL
            art["config"]["router_backed"]["cursor"] = False
            _save_plan(plan_path, inv, plan)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.runtime", "cursor"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            config = reloaded["artifacts"][0]["config"]
            self.assertEqual(config["runtime"], "cursor")
            self.assertIn("pi", config["models"])
            self.assertEqual(config["models"]["cursor"], self.CURSOR_MODEL)
            self.assertEqual(reloaded["artifacts"][0]["choices"], {})
            self.assertEqual(reloaded["artifacts"][0]["status"], "ok")

    def test_runtime_value_must_be_a_bare_runner_id(self):
        """Unknown, the host, not installed, or a JSON list are all refused."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = self._setup_partial(tmp)
            raw = _read_bytes(plan_path)
            for value in ("placeholder-cli-1", "claude", "not-installed-id", '["pi"]', "[]"):
                code, _, err = _run_plan_set(
                    plan_path, inv_path, "script:cross-ai.runtime", value
                )
                self.assertEqual(code, 2, (value, err))
                if value.startswith("["):
                    self.assertIn("script:cross-ai.runtime", err)
                self.assertEqual(_read_bytes(plan_path), raw)

    def test_runtime_switch_from_partial_plan(self):
        """Switching the runtime keeps the menu and follows the new runtime's model."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = self._setup_partial(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.runtime", "pi"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            art = reloaded["artifacts"][0]
            self.assertEqual(art["config"]["runtime"], "pi")
            self.assertIn("pi", art["config"]["models"])
            self.assertEqual(art["choices"], {})
            self.assertEqual(art["status"], "ok")

            partial = _partial_runner_plan(inv, plan)
            _save_plan(plan_path, inv, partial)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.runtime", "opencode"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            art = reloaded["artifacts"][0]
            self.assertEqual(art["config"]["runtime"], "opencode")
            self.assertIn("pi", art["config"]["models"])
            self.assertEqual(set(art["choices"]), {"opencode"})
            self.assertNotIn("cursor", art["choices"])
            self.assertEqual(art["status"], "needs_choice")
            cmd = next(
                e for e in reloaded["entries"] if e["key"] == "workflow.cross_ai_command"
            )
            self.assertEqual(cmd.get("status"), "needs_choice")

    def test_model_set_adds_any_installed_runner_and_checks_the_floor(self):
        """A menu entry needs no prefer membership, and the runner floor applies."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = self._setup_partial(tmp)
            inv["candidates"].append(cand("placeholder-model-1", runtime="pi", is_host=False))
            with open(inv_path, "w", encoding="utf-8") as handle:
                json.dump(inv, handle)
            _save_plan(plan_path, inv, plan)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.model.opencode", "openai/gpt-5.6-sol"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            art = reloaded["artifacts"][0]
            self.assertEqual(art["config"]["models"]["opencode"], "openai/gpt-5.6-sol")
            self.assertNotIn("opencode", art["choices"])
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.model.pi", "placeholder-model-1"
            )
            self.assertEqual(code, 0, err)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.model.pi", "-placeholder-model-1", force=True
            )
            self.assertEqual(code, 2)
            self.assertIn("must match", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_old_prefer_key_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = self._setup_partial(tmp)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "script:cross-ai.prefer", '["cursor"]'
            )
            self.assertEqual(code, 2)
            self.assertIn(
                "script:cross-ai.prefer was replaced by script:cross-ai.runtime "
                "(one runtime per call)",
                err,
            )
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_script_model_effort_follows_the_inventory_row(self):
        """WR-06: setting a pi model pins its effort; unsetting it drops the effort."""
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = self._setup_partial(tmp)
            inv = copy.deepcopy(inv)
            inv["candidates"].append(
                cand("prov/reasoner", runtime="pi", is_host=False, reasoning_modes=["low", "high"])
            )
            call = plan_edit.EditCall(plan, inv, False, _strict_encode())
            edited, _ = plan_edit.plan_set(call, "script:cross-ai.model.pi", "prov/reasoner")
            self.assertEqual(edited["artifacts"][0]["config"]["effort"], {"pi": "low"})
            self.assertIsNone(plan_io.validate_plan(edited))
            call = plan_edit.EditCall(edited, inv, False, _strict_encode())
            unset, _ = plan_edit.plan_unset(call, "script:cross-ai.model.pi")
            self.assertNotIn("effort", unset["artifacts"][0]["config"])

    def test_plan_unset_script_model_direct(self):
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = self._setup_partial(tmp)
            encode = _strict_encode()
            call = plan_edit.EditCall(plan, inv, False, encode)
            edited, _warnings = plan_edit.plan_unset(call, "script:cross-ai.model.pi")
            art = edited["artifacts"][0]
            self.assertEqual(art["config"]["runtime"], "cursor")
            self.assertNotIn("pi", art["config"]["models"])
            self.assertNotIn("pi", art["config"]["router_backed"])
            self.assertNotIn("pi", art["choices"])
            self.assertEqual(set(art["choices"]), {"cursor"})
            self.assertEqual(art["status"], "needs_choice")


class TestPlanUnset(unittest.TestCase):
    def test_set_same_as_existing_is_keep(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = "workflow.plan_review_convergence"
            inv = build_golden_inventory("claude")
            inv["existing_config"]["values"].setdefault("workflow", {})[
                "plan_review_convergence"
            ] = True
            inv_path = os.path.join(tmp, "inventory.json")
            plan_path = os.path.join(tmp, "plan.json")
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            code, plan, raw, err = run_recommend(
                inv, "--profile", "adaptive", "--rigor", "standard"
            )
            self.assertEqual(code, 0, err)
            assert plan is not None and raw is not None
            with open(plan_path, "wb") as handle:
                handle.write(raw)
            entry = next(e for e in plan["entries"] if e["key"] == key)
            existing = entry.get("existing")
            self.assertIs(existing, True)
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, "true" if existing else "false"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            row = next(e for e in reloaded["entries"] if e["key"] == key)
            self.assertEqual(row["op"], "keep")
            self.assertEqual(row["source"], "user")

    def test_bool_over_numeric_existing_is_a_set(self):
        """B IN-07: planning false over a live 0 must still write the boolean."""
        entry = {"key": "workflow.research", "op": "keep", "existing": 0, "value": 0}
        plan_edit._apply_entry(entry, False, False)
        self.assertEqual(entry["op"], "set")
        plan_edit._apply_entry(entry, 0, False)
        self.assertEqual(entry["op"], "keep")

    def test_unset_absent_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_unset(plan_path, inv_path, "nonexistent.key")
            self.assertEqual(code, 2)
            self.assertIn("nonexistent.key", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_unset_script_model_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            partial = _partial_runner_plan(inv, plan)
            _save_plan(plan_path, inv, partial)
            encode = _strict_encode()
            direct, _ = plan_edit.plan_unset(
                plan_edit.EditCall(copy.deepcopy(partial), inv, False, encode),
                "script:cross-ai.model.pi",
            )
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "script:cross-ai.model.pi"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(
                reloaded["artifacts"][0]["choices"],
                direct["artifacts"][0]["choices"],
            )

    def test_unset_sorts_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.live_dom_uat", "true"
            )
            self.assertEqual(code, 0, err)
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "workflow.plan_review_convergence"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            keys = [e["key"] for e in reloaded["entries"]]
            self.assertEqual(keys, sorted(keys))

    def test_decline_trusted_roots_defers_to_apply(self):
        key = "agent_skills_security.trusted_global_roots"
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_unset(plan_path, inv_path, key)
            self.assertEqual(code, 0, err)
            self.assertIn("the skipped-skill check runs at apply", err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            row = next(e for e in reloaded["entries"] if e["key"] == key)
            self.assertEqual(row["op"], "keep")
            self.assertEqual(row["value"], row.get("existing"))
            self.assertEqual(row["source"], "user")
            self.assertNotIn("status", row)

    def test_unset_keeping_skipped_project_skill_defers_to_apply(self):
        """Project skill validation is deferred until apply."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            project = os.path.join(tmp, "project")
            os.makedirs(os.path.join(project, ".planning"))
            inv["existing_config"]["path"] = os.path.join(project, ".planning", "config.json")
            outside = os.path.join(tmp, "outside", "escape")
            os.makedirs(outside)
            with open(os.path.join(outside, "SKILL.md"), "w", encoding="utf-8") as handle:
                handle.write("---\n---\n# skill\n")
            link = os.path.join(project, "skills", "escape")
            os.makedirs(os.path.dirname(link))
            os.symlink(outside, link)
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            entry = next(e for e in plan["entries"] if e["key"] == "agent_skills.gsd-executor")
            for ref in ("skills/escape", "skills/missing"):
                with self.subTest(ref=ref):
                    entry["op"], entry["existing"] = "set", [ref, "skills/keepme"]
                    _save_plan(plan_path, inv, plan)
                    code, _, err = _run_plan_unset(plan_path, inv_path, entry["key"])
                    self.assertEqual(code, 0, err)
                    self.assertIn("the skipped-skill check runs at apply", err)

    def test_unset_agent_skills_holding_skipped_global_ref_defers_to_apply(self):
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = _write_pair(tmp)
            plan["entries"] = [
                e for e in plan["entries"]
                if e["key"] != "agent_skills_security.trusted_global_roots"
            ]
            entry = next(e for e in plan["entries"] if e["key"] == "agent_skills.gsd-executor")
            for ref in ("global:react-dev", "global:nothing-here"):
                with self.subTest(ref=ref):
                    entry["op"], entry["existing"] = "set", [ref, "skills/keepme"]
                    call = plan_edit.EditCall(plan, inv, False, _strict_encode())
                    stderr = io.StringIO()
                    with redirect_stderr(stderr):
                        updated, _ = plan_edit.plan_unset(call, "agent_skills.gsd-executor")
                    self.assertIn("the skipped-skill check runs at apply", stderr.getvalue())
                    row = next(e for e in updated["entries"] if e["key"] == entry["key"])
                    self.assertEqual(row["value"], entry["existing"])

    def test_kept_namespaced_ref_not_reduced_to_a_bare_name(self):
        """A kept global:<plugin>:<name> cannot round-trip through a bare name: the printed
        plan-set keeps the healthy refs, and the note names the namespaced one for an explicit
        decision instead of dropping it silently."""
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = _write_pair(tmp)
            plan["entries"] = [
                e for e in plan["entries"]
                if e["key"] != "agent_skills_security.trusted_global_roots"
            ]
            entry = next(e for e in plan["entries"] if e["key"] == "agent_skills.gsd-executor")
            entry["op"] = "set"
            entry["existing"] = ["global:react-dev", "global:ponytail:ponytail"]
            call = plan_edit.EditCall(plan, inv, False, _strict_encode())
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                updated, _ = plan_edit.plan_unset(call, "agent_skills.gsd-executor")
            self.assertIn("the skipped-skill check runs at apply", stderr.getvalue())
            entry = next(e for e in updated["entries"] if e["key"] == entry["key"])
            message = plan_io._skip_text(
                entry, inv, [], [("react-dev", "react-dev: no trusted root")]
            )
            self.assertIn("decide it explicitly", message)
            self.assertIn("ponytail:ponytail", message)
            matched = re.search(
                r"plan-set agent_skills\.gsd-executor ('\[[^']*\]')", message
            )
            assert matched is not None
            self.assertNotIn("ponytail", matched.group(1))

    def test_kept_healthy_global_ref_survives_the_printed_fix(self):
        """A healthy single-colon global:<name> reduces to its bare name in the printed
        plan-set; a skipped global ref and a namespaced one do not ride along silently."""
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = _write_pair(tmp)
            plan["entries"] = [
                e for e in plan["entries"]
                if e["key"] != "agent_skills_security.trusted_global_roots"
            ]
            entry = next(e for e in plan["entries"] if e["key"] == "agent_skills.gsd-executor")
            entry["op"] = "keep"
            entry["existing"] = [
                "global:a", "global:b", "global:p:c", "skills/d",
            ]
            skills_dir = os.path.join(tmp, "skills")
            # a is a real dir inside the skills dir; b is linked from outside it (escapes)
            for name, base in (("a", skills_dir), ("b", os.path.join(tmp, "elsewhere"))):
                os.makedirs(os.path.join(base, name))
                with open(os.path.join(base, name, "SKILL.md"), "w",
                          encoding="utf-8") as handle:
                    handle.write("---\n---\n# skill\n")
            os.symlink(os.path.join(tmp, "elsewhere", "b"), os.path.join(skills_dir, "b"))
            project = os.path.join(tmp, "project")
            os.makedirs(os.path.join(project, "skills", "d"))
            with open(os.path.join(project, "skills", "d", "SKILL.md"), "w",
                      encoding="utf-8") as handle:
                handle.write("---\n---\n# skill\n")
            os.makedirs(os.path.join(project, ".planning"))
            inv["existing_config"]["path"] = os.path.join(
                project, ".planning", "config.json"
            )
            inv["gsd_core"]["skills_roots"] = {plan["host"]: skills_dir}
            inv["skills"] = [
                {"name": n, "root_kind": "global", "root": skills_dir, "plugin": None,
                 "real_dir": os.path.join(skills_dir, n),
                 "real_dir_home": "~/skills/" + n,
                 "escapes_root": n == "b", "addressable": True, "description": ""}
                for n in ("a", "b")
            ]
            call = plan_edit.EditCall(plan, inv, False, _strict_encode())
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                updated, _ = plan_edit.plan_unset(call, entry["key"])
            self.assertIn("the skipped-skill check runs at apply", stderr.getvalue())
            entry = next(e for e in updated["entries"] if e["key"] == entry["key"])
            message = plan_io._skip_text(entry, inv, [], [("b", "b: escapes the skills dir")])
            self.assertIn("b", message)
            matched = re.search(
                r"plan-set agent_skills\.gsd-executor ('\[[^']*\]')", message
            )
            assert matched is not None
            self.assertEqual(json.loads(shlex.split(matched.group(1))[0]), ["a", "d"])
            self.assertIn("p:c", message)
            self.assertIn("decide it explicitly", message)

    def test_unset_timeout_while_execution_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "workflow.cross_ai_timeout"
            )
            self.assertEqual(code, 2)
            self.assertIn("workflow.cross_ai_timeout", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_unset_command_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            for entry in plan["entries"]:
                if entry["key"] == "workflow.cross_ai_command":
                    entry["existing"] = None
            _save_plan(plan_path, inv, plan)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "workflow.cross_ai_command"
            )
            self.assertEqual(code, 2)
            self.assertIn("workflow.cross_ai_command", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_unset_command_keeps_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            for entry in plan["entries"]:
                if entry["key"] == "workflow.cross_ai_command":
                    entry["existing"] = "node .planning/scripts/cross-ai.mjs"
            _save_plan(plan_path, inv, plan)
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "workflow.cross_ai_command"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            row = next(
                e for e in reloaded["entries"] if e["key"] == "workflow.cross_ai_command"
            )
            self.assertEqual(row["op"], "keep")

    def test_unset_execution_with_artifact_existing_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            for entry in plan["entries"]:
                if entry["key"] == "workflow.cross_ai_execution":
                    entry["existing"] = False
            _save_plan(plan_path, inv, plan)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "workflow.cross_ai_execution"
            )
            self.assertEqual(code, 2)
            self.assertIn("artifact", err)
            self.assertEqual(_read_bytes(plan_path), raw)

    def test_unset_execution_existing_true(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            for entry in plan["entries"]:
                if entry["key"] == "workflow.cross_ai_execution":
                    entry["existing"] = True
            _save_plan(plan_path, inv, plan)
            code, _, err = _run_plan_unset(
                plan_path, inv_path, "workflow.cross_ai_execution"
            )
            self.assertEqual(code, 0, err)


class TestExecutionToggle(unittest.TestCase):
    def test_execution_off_strips_deps(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_execution", "false"
            )
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["artifacts"], [])
            keys = {e["key"] for e in reloaded["entries"]}
            self.assertNotIn("workflow.cross_ai_command", keys)
            self.assertNotIn("workflow.cross_ai_timeout", keys)
            self.assertNotIn("manager.flags.execute", keys)
            kinds = {n.get("kind") for n in reloaded["notes"]}
            self.assertNotIn("cross_ai_run", kinds)

    def test_execution_on_without_artifact_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            _run_plan_set(plan_path, inv_path, "workflow.cross_ai_execution", "false")
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_execution", "true"
            )
            self.assertEqual(code, 2)
            self.assertIn("artifact", err)
            self.assertEqual(_read_bytes(plan_path), raw)
            self.assertIn("turn execution on with plan-set plan:cross-ai.exec y", err)
            self.assertNotIn("--cross-ai-exec", err)

    def test_runner_choice_without_artifact_names_the_header_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp, host="opencode")
            raw = _read_bytes(plan_path)
            for code, _, err in (
                _run_plan_set(plan_path, inv_path, "script:cross-ai.model.pi",
                              "placeholder-model-1"),
                _run_plan_unset(plan_path, inv_path, "script:cross-ai.model.pi"),
            ):
                self.assertEqual(code, 2)
                self.assertIn("no cross-AI script artifact; turn execution on with "
                              "plan-set plan:cross-ai.exec y", err)
                self.assertNotIn("--cross-ai-exec", err)
                self.assertEqual(_read_bytes(plan_path), raw)

    def test_invalid_plan_blocks_plan_set_at_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            plan["artifacts"] = []
            _save_plan(plan_path, inv, plan)
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.plan_review_convergence", "false"
            )
            self.assertEqual(code, 2)
            self.assertIn("artifact", err)
            self.assertEqual(_read_bytes(plan_path), raw)


class TestSkippedSkillRefusals(unittest.TestCase):
    def test_trusted_roots_without_needed_root_defers_to_apply_even_forced(self):
        key = "agent_skills_security.trusted_global_roots"
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            vault = os.path.join(tmp, "vault")
            for entry in plan["entries"]:
                if entry["key"] == key:
                    entry["existing"] = [vault]
            inv["existing_config"]["values"].setdefault(
                "agent_skills_security", {}
            )["trusted_global_roots"] = [vault]
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            _save_plan(plan_path, inv, plan)
            for force in (False, True):
                code, _, err = _run_plan_set(plan_path, inv_path, key, json.dumps([vault]),
                                             force=force)
                self.assertEqual(code, 0, err)
                self.assertIn("the skipped-skill check runs at apply", err)
            entry = next(e for e in plan["entries"] if e["key"] == "agent_skills.gsd-executor")
            message = plan_io._skip_text(
                entry, inv, [vault], [("react-dev", "react-dev: no trusted root")]
            )
            self.assertIn("plan-set agent_skills_security.trusted_global_roots", message)
            self.assertIn("~/.local/share/ai-kit/skills", message)

    def test_agent_skills_with_declined_root_names_the_trusted_roots_fix(self):
        key = "agent_skills_security.trusted_global_roots"
        with tempfile.TemporaryDirectory() as tmp:
            _inv_path, _plan_path, inv, plan = _write_pair(tmp)
            for entry in plan["entries"]:
                if entry["key"] == key:
                    entry.update(op="keep", value=[], existing=[])
                    entry.pop("status", None)
                    entry.pop("candidates", None)
                elif entry["key"].startswith("agent_skills."):
                    entry["value"] = [n for n in entry["value"] if n != "react-dev"]
            call = plan_edit.EditCall(plan, inv, True, _strict_encode())
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                updated, _ = plan_edit.plan_set(call, "agent_skills.gsd-executor", '["react-dev"]')
            self.assertIn("the skipped-skill check runs at apply", stderr.getvalue())
            entry = next(e for e in updated["entries"] if e["key"] == "agent_skills.gsd-executor")
            message = plan_io._skip_text(
                entry, inv, [], [("react-dev", "react-dev: no trusted root")]
            )
            self.assertIn(
                "plan-set agent_skills_security.trusted_global_roots "
                "'[\"~/.local/share/ai-kit/skills\"]'",
                message,
            )


class TestPlanSetExtra(unittest.TestCase):
    def test_trusted_roots_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "agent_skills_security.trusted_global_roots",
                '["~/.local/share/ai-kit/skills"]',
            )
            self.assertEqual(code, 0, err)
            plan, _ = plan_io.load_plan(plan_path)
            assert plan is not None
            entry = next(
                e for e in plan["entries"]
                if e["key"] == "agent_skills_security.trusted_global_roots"
            )
            self.assertEqual(entry["source"], "user")
            self.assertNotIn("status", entry)

    def test_trusted_roots_candidate_value_runs(self):
        """C-W8: plan-set with the entry's candidate value is accepted as is."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            key = "agent_skills_security.trusted_global_roots"
            entry = next(e for e in plan["entries"] if e["key"] == key)
            payload = json.dumps(entry["candidates"][0]["value"])
            code, _, err = _run_plan_set(plan_path, inv_path, key, payload)
            self.assertEqual(code, 0, err)

    def test_ponytail_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "agent_skills.gsd-executor", '["ponytail"]'
            )
            self.assertEqual(code, 0, err)

    def test_strict_encoder_refuses_retype(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            key = "review.models.opencode"
            if not any(e["key"] == key for e in plan["entries"]):
                self.skipTest("golden plan has no opencode review model entry")
            raw = _read_bytes(plan_path)
            for value in ("12", "true", "[x"):
                code, _, err = _run_plan_set(plan_path, inv_path, key, value, force=True)
                self.assertEqual(code, 2, err)
                self.assertEqual(_read_bytes(plan_path), raw)

    def _existing_vault_pair(self, tmp):
        inv_path, plan_path, inv, plan = _write_pair(tmp)
        vault = os.path.join(tmp, "vault")
        for entry in plan["entries"]:
            if entry["key"] == "agent_skills_security.trusted_global_roots":
                entry["existing"] = [vault]
        inv_values = inv["existing_config"]["values"]
        inv_values.setdefault("agent_skills_security", {})["trusted_global_roots"] = [vault]
        with open(inv_path, "w", encoding="utf-8") as handle:
            handle.write(plan_io.canonical_json(inv))
        _save_plan(plan_path, inv, plan)
        return inv_path, plan_path, vault

    def test_dropping_existing_root_needs_force(self):
        """C-W8 (validator side): approving the candidate alone must not drop ~/vault."""
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, vault = self._existing_vault_pair(tmp)
            key = "agent_skills_security.trusted_global_roots"
            raw = _read_bytes(plan_path)
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, '["~/.local/share/ai-kit/skills"]'
            )
            self.assertEqual(code, 2)
            self.assertIn("drops already-configured root(s)", err)
            self.assertEqual(_read_bytes(plan_path), raw)
            # The suggested command is shell-safe and keeps the configured root first.
            suggested = err.split("keep them with ", 1)[1].split(", or pass", 1)[0]
            argv = shlex.split(suggested)
            self.assertEqual(argv[:2], ["plan-set", key])
            self.assertEqual(json.loads(argv[2]), [vault, "~/.local/share/ai-kit/skills"])
            code, _, err = _run_plan_set(
                plan_path, inv_path, key, '["~/.local/share/ai-kit/skills"]', force=True
            )
            self.assertEqual(code, 0, err)
            self.assertIn("--force drops", err)
            saved, _ = plan_io.load_plan(plan_path)
            assert saved is not None
            entry = next(e for e in saved["entries"] if e["key"] == key)
            self.assertTrue(entry["forced"])
            entry.pop("forced")
            problem = plan_io.validate_plan(saved)
            assert problem is not None
            self.assertIn("drops already-configured", problem)

    def test_configured_absolute_root_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, inv, plan = _write_pair(tmp)
            vault = os.path.join(tmp, "vault")
            for entry in plan["entries"]:
                if entry["key"] == "agent_skills_security.trusted_global_roots":
                    entry["existing"] = [vault]
            inv_values = inv["existing_config"]["values"]
            inv_values.setdefault("agent_skills_security", {})["trusted_global_roots"] = [vault]
            with open(inv_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(inv))
            plan["inventory_digest"] = plan_schema.inventory_digest(inv)
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            payload = json.dumps([vault, "~/.local/share/ai-kit/skills"])
            code, _, err = _run_plan_set(
                plan_path,
                inv_path,
                "agent_skills_security.trusted_global_roots",
                payload,
            )
            self.assertEqual(code, 0, err)
            saved, _ = plan_io.load_plan(plan_path)
            assert saved is not None
            entry = next(
                e for e in saved["entries"]
                if e["key"] == "agent_skills_security.trusted_global_roots"
            )
            self.assertIn(vault, entry["value"])


class TestScriptRouterBacked(unittest.TestCase):
    """router_backed follows the inventory row, the same rule recommend uses.

    The rows come from catalog_adapter.build_candidates, the real inventory row builder, so the
    test fails if that builder stops carrying the fields _confirmed_router reads."""

    def _inventory_row(self, confirmed, purpose="execute"):
        from ai_kit_gsd_curated_config import catalog_adapter, gsd_catalog

        entry = {
            "provider": "router-env",
            "is_router": True,
            "fallback_quota": True,
            "runtimes": {"pi": {"model_id": "router-env/x"}},
        }
        if confirmed:
            entry["heuristic_confirmed"] = ["is_router"]
            entry["name_declared_purpose"] = purpose
        ranker = gsd_catalog.load_ai_kit_spec_module("model_ranker")
        assert ranker is not None
        rows = catalog_adapter.build_candidates(
            {"clis": {"pi": {"installed": True, "models": ["router-env/x"]}}},
            {"router-env/x": entry},
            "claude",
            ranker.load_ranking_weights(),
        )
        self.assertEqual(len(rows), 1)
        self.assertNotIn("fallback_quota", rows[0])
        self.assertNotIn("heuristic_confirmed", rows[0])
        return rows[0]

    def _backed(self, row):
        plan = {
            "host": "claude",
            "rigor": "standard",
            "entries": [],
            "artifacts": [{
                "config": {"runtime": "pi", "models": {}, "router_backed": {}},
                "choices": {},
            }],
        }
        call = plan_edit.EditCall(
            plan=plan,
            inv={"installed_runtimes": ["pi"], "candidates": [row]},
            force=False,
            encode=lambda _key, _value: "",
        )
        edited, notes = plan_edit._plan_set_script_model(call, "pi", row["model"])
        self.assertEqual(notes, [])
        return edited["artifacts"][0]["config"]["router_backed"]["pi"]

    def test_inferred_router_writes_false(self):
        row = self._inventory_row(confirmed=False)
        self.assertTrue(row["is_router"])
        self.assertFalse(row["router_confirmed"])
        self.assertIs(self._backed(row), False)

    def test_confirmed_router_writes_true(self):
        row = self._inventory_row(confirmed=True)
        self.assertTrue(row["router_confirmed"])
        self.assertIs(self._backed(row), True)

    def test_confirmed_review_router_writes_false(self):
        row = self._inventory_row(confirmed=True, purpose="review")
        self.assertTrue(row["router_confirmed"])
        self.assertEqual(row["name_declared_purpose"], "review")
        self.assertIs(self._backed(row), False)


class TestHeaderEdits(unittest.TestCase):
    def test_invalid_header_values_are_refused(self):
        cases = [
            ("plan:rigor", "extreme", "plan:rigor: expected one of mvp, standard, rigorous"),
            ("plan:profile", "fast",
             "plan:profile: expected one of quality, balanced, budget, adaptive"),
            ("plan:cross-ai.review", "maybe",
             "plan:cross-ai.review: expected one of y, n, default"),
            ("plan:cross-ai.exec", "maybe", "plan:cross-ai.exec: expected one of y, n, default"),
            ("plan:other", "x", "header keys: plan:rigor, plan:profile, "
             "plan:cross-ai.review, plan:cross-ai.exec"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp)
            before = _read_bytes(plan_path)
            for key, value, text in cases:
                with self.subTest(key=key):
                    code, _, err = _run_plan_set(plan_path, inv_path, key, value)
                    self.assertEqual(code, 2)
                    self.assertIn(text, err)
                    self.assertEqual(_read_bytes(plan_path), before)

    def test_plan_unset_of_a_header_key_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp)
            before = _read_bytes(plan_path)
            code, _, err = _run_plan_unset(plan_path, inv_path, "plan:rigor")
            self.assertEqual(code, 2)
            self.assertIn("header keys take plan-set <key> <value>", err)
            self.assertEqual(_read_bytes(plan_path), before)

    def test_force_on_a_header_key_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp)
            before = _read_bytes(plan_path)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "rigorous",
                                           force=True)
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertEqual(err.strip().splitlines(), [
                "ai-kit-gsd-curated-config: header edits take no --force; re-run each dropped "
                "forced edit with plan-set <key> <value> --force"])
            self.assertEqual(_read_bytes(plan_path), before)

    def test_a_malformed_cross_ai_header_is_a_clean_refusal(self):
        good = {"answer": "y", "defaulted": True}
        for bad in ("y", {"review": "y", "exec": good}, {"review": good},
                    {"review": {"answer": "yes", "defaulted": False}, "exec": good},
                    {"review": {"answer": "y", "defaulted": "no"}, "exec": good}):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as tmp:
                inv_path, plan_path, inv, plan = _write_pair(tmp)
                plan["cross_ai"] = bad
                _save_plan(plan_path, inv, plan)
                before = _read_bytes(plan_path)
                code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "rigorous")
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertEqual(err.strip().splitlines(), [
                    "ai-kit-gsd-curated-config: the plan's cross_ai header is malformed; "
                    "re-run recommend"])
                self.assertEqual(_read_bytes(plan_path), before)

    def test_stale_digest_is_refused_by_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, plan = _write_pair(tmp)
            plan["inventory_digest"] = "sha256:dead"
            with open(plan_path, "w", encoding="utf-8") as handle:
                handle.write(plan_io.canonical_json(plan))
            before = _read_bytes(plan_path)
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "rigorous")
            self.assertEqual(code, 2)
            self.assertIn("inventory digest does not match", err)
            self.assertEqual(_read_bytes(plan_path), before)

    def test_reopened_runner_choices_are_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, inv, plan = _write_pair(tmp)
            config = plan["artifacts"][0]["config"]
            runner = sorted(config["models"])[0]
            other = next(r for r in sorted(config["models"]) if r != config["runtime"])
            config["models"][runner] = "placeholder-model-1"
            config["runtime"] = other
            plan["artifacts"][0]["source"] = "user"
            _, warnings = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:rigor", "standard", cli.VALID_MODEL_PROFILES)
            self.assertEqual([w for w in warnings if w.startswith("reopened ")], [
                f"reopened script:cross-ai.model.{runner} (was placeholder-model-1); pick it again",
                f"reopened script:cross-ai.runtime (was {other}); pick it again",
            ])
            _, _, inv, plan = _write_pair(tmp)
            _, warnings = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:rigor", "standard", cli.VALID_MODEL_PROFILES)
            self.assertEqual([w for w in warnings if w.startswith("reopened ")], [])

    def test_runner_choices_are_not_reopened_when_execution_turns_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, inv, plan = _write_pair(tmp)
            config = plan["artifacts"][0]["config"]
            runner = sorted(config["models"])[0]
            other = next(r for r in sorted(config["models"]) if r != config["runtime"])
            config["models"][runner] = "placeholder-model-1"
            config["runtime"] = other
            plan["artifacts"][0]["source"] = "user"
            edited, warnings = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:cross-ai.exec", "n", cli.VALID_MODEL_PROFILES)
            self.assertEqual(edited["artifacts"], [])
            self.assertEqual([w for w in warnings if w.startswith("reopened ")], [])

    def test_unset_runner_model_is_named_after_a_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, plan = _write_pair(tmp)
            config = plan["artifacts"][0]["config"]
            runner = next(r for r in sorted(config["models"]) if r != config["runtime"])
            code, _, err = _run_plan_unset(plan_path, inv_path, f"script:cross-ai.model.{runner}")
            self.assertEqual(code, 0, err)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "standard")
            self.assertEqual(code, 0, err)
            reopened = [w for w in json.loads(out)["warnings"] if w.startswith("reopened ")]
            self.assertEqual(reopened, [
                f"reopened script:cross-ai.model.{runner} (not in your edited runner menu); "
                "plan-unset it again to remove it",
            ])
            reloaded, err = plan_io.load_plan(plan_path)
            self.assertIsNone(err)
            assert reloaded is not None
            self.assertIn(runner, reloaded["artifacts"][0]["config"]["models"])

    def test_same_header_rebuild_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp)
            before = _read_bytes(plan_path)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "standard")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["warnings"], [])
            self.assertEqual(_read_bytes(plan_path), before)

    def test_profile_and_review_header_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp)
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:profile", "quality")
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["profile"], "quality")
            self.assertEqual(next(e["value"] for e in reloaded["entries"]
                                  if e["key"] == "model_profile"), "quality")
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.review", "n")
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["cross_ai"]["review"], {"answer": "n", "defaulted": False})
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.review", "default")
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertIs(reloaded["cross_ai"]["review"]["defaulted"], True)

    def test_exec_header_key_turns_execution_on_and_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp, host="opencode")
            self.assertEqual(plan["cross_ai"]["exec"], {"answer": "n", "defaulted": True})
            self.assertEqual(plan["artifacts"], [])
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.exec", "y")
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["cross_ai"]["exec"], {"answer": "y", "defaulted": False})
            self.assertEqual(len(reloaded["artifacts"]), 1)
            self.assertIs(next(e["value"] for e in reloaded["entries"]
                               if e["key"] == "workflow.cross_ai_execution"), True)
            self.assertTrue(any(e["key"] == "workflow.cross_ai_command"
                                for e in reloaded["entries"]))
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.exec", "n")
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["cross_ai"]["exec"], {"answer": "n", "defaulted": False})
            self.assertEqual(reloaded["artifacts"], [])
            self.assertIs(next(e["value"] for e in reloaded["entries"]
                               if e["key"] == "workflow.cross_ai_execution"), False)
            self.assertFalse(any(e["key"] == "workflow.cross_ai_command"
                                 for e in reloaded["entries"]))
            code, _, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.exec", "default")
            self.assertEqual(code, 0, err)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["cross_ai"]["exec"], {"answer": "n", "defaulted": True})
            self.assertEqual(reloaded["artifacts"], [])

    def test_explicit_answers_survive_a_rigor_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, inv, _plan = _write_pair(tmp)
            plan = recommend.build_plan(
                inv, recommend.RecommendOpts("adaptive", "standard", cross_ai_review="n"))
            edited, _ = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:rigor", "rigorous", cli.VALID_MODEL_PROFILES)
            self.assertEqual(edited["cross_ai"]["review"], {"answer": "n", "defaulted": False})
            self.assertEqual(edited["rigor"], "rigorous")

    def test_header_edit_replaces_a_prior_decision_on_its_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _, _ = _write_pair(tmp)
            code, _, err = _run_plan_set(
                plan_path, inv_path, "workflow.cross_ai_execution", "false")
            self.assertEqual(code, 0, err)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.exec", "y")
            self.assertEqual(code, 0, err)
            self.assertIn("replaced your decision for workflow.cross_ai_execution: "
                          "plan:cross-ai.exec y decides it now", json.loads(out)["warnings"])
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["cross_ai"]["exec"], {"answer": "y", "defaulted": False})
            self.assertEqual(len(reloaded["artifacts"]), 1)
            self.assertIs(next(e["value"] for e in reloaded["entries"]
                               if e["key"] == "workflow.cross_ai_execution"), True)
        with tempfile.TemporaryDirectory() as tmp:
            _, _, inv, plan = _write_pair(tmp)
            row = next(e for e in plan["entries"] if e["key"] == "model_profile")
            row["value"], row["why"] = "balanced", plan_edit.USER_WHY
            edited, warnings = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:profile", "quality", cli.VALID_MODEL_PROFILES)
            self.assertIn("replaced your decision for model_profile: "
                          "plan:profile quality decides it now", warnings)
            self.assertFalse(any(w.startswith("kept your decision for model_profile")
                                 for w in warnings))
            self.assertEqual(next(e["value"] for e in edited["entries"]
                                  if e["key"] == "model_profile"), "quality")

    def test_plan_rigor_rebuilds_the_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "rigorous")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out), {"key": "plan:rigor", "op": "header",
                                               "plan": plan_path, "warnings": []})
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["rigor"], "rigorous")
            self.assertEqual(reloaded["profile"], "adaptive")
            self.assertEqual(reloaded["cross_ai"]["review"], {"answer": "y", "defaulted": True})
            self.assertEqual(next(e["value"] for e in reloaded["entries"]
                                  if e["key"] == "granularity"), "fine")
            self.assertEqual(
                _read_bytes(plan_path), plan_io.canonical_json(reloaded).encode("utf-8"))

    def test_user_decisions_are_carried_over(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(plan_path, inv_path, "granularity", "coarse")
            self.assertEqual(code, 0, err)
            code, _, err = _run_plan_unset(plan_path, inv_path, "workflow.tdd_mode")
            self.assertEqual(code, 0, err)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "rigorous")
            self.assertEqual(code, 0, err)
            warnings = json.loads(out)["warnings"]
            self.assertIn("kept your decision for granularity", warnings)
            self.assertIn("kept your decision for workflow.tdd_mode", warnings)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            granularity = next(e for e in reloaded["entries"] if e["key"] == "granularity")
            tdd = next(e for e in reloaded["entries"] if e["key"] == "workflow.tdd_mode")
            self.assertEqual((granularity["value"], granularity["why"]),
                             ("coarse", plan_edit.USER_WHY))
            self.assertEqual((tdd["op"], tdd["why"]), ("keep", plan_edit.UNSET_WHY))

    def test_plan_set_of_a_key_recommend_never_writes_is_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, _plan = _write_pair(tmp)
            code, _, err = _run_plan_set(plan_path, inv_path, "git.base_branch", "develop")
            self.assertEqual(code, 0, err)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:rigor", "rigorous")
            self.assertEqual(code, 0, err)
            self.assertIn("kept your decision for git.base_branch", json.loads(out)["warnings"])
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            row = next(e for e in reloaded["entries"] if e["key"] == "git.base_branch")
            self.assertEqual((row["value"], row["why"]), ("develop", plan_edit.USER_WHY))

    def test_unset_decision_for_a_missing_key_is_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, inv, plan = _write_pair(tmp)
            plan["entries"].append({"key": "git.base_branch", "op": "keep", "value": None,
                                    "source": "user", "why": plan_edit.UNSET_WHY, "existing": None})
            edited, warnings = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:rigor", "rigorous", cli.VALID_MODEL_PROFILES)
            self.assertIn("dropped your decision for git.base_branch: "
                          "the rebuilt plan has no such key", warnings)
            self.assertFalse(any(e["key"] == "git.base_branch" for e in edited["entries"]))

    def test_refused_decision_is_dropped_with_the_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, inv, plan = _write_pair(tmp)
            row = next(e for e in plan["entries"] if e["key"] == "workflow.tdd_mode")
            row["value"], row["why"] = "maybe", plan_edit.USER_WHY
            edited, warnings = plan_header.rebuild(
                plan_header.HeaderEdit(plan, inv, None, _strict_encode()),
                "plan:rigor", "rigorous", cli.VALID_MODEL_PROFILES)
            self.assertIn("dropped your decision for workflow.tdd_mode: workflow.tdd_mode: "
                          "expected true or false (got 'maybe')", warnings)
            self.assertIs(next(e["value"] for e in edited["entries"]
                               if e["key"] == "workflow.tdd_mode"), True)

    def test_execution_off_strips_a_replayed_manager_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv_path, plan_path, _inv, plan = _write_pair(tmp)
            flags = next(e["value"] for e in plan["entries"] if e["key"] == "manager.flags.execute")
            self.assertIn("--cross-ai", flags.split())
            code, _, err = _run_plan_set(plan_path, inv_path, "manager.flags.execute", flags)
            self.assertEqual(code, 0, err)
            code, out, err = _run_plan_set(plan_path, inv_path, "plan:cross-ai.exec", "n")
            self.assertEqual(code, 0, err)
            warnings = json.loads(out)["warnings"]
            self.assertIn("replaced your decision for manager.flags.execute: "
                          "plan:cross-ai.exec n decides it now", warnings)
            self.assertNotIn("kept your decision for manager.flags.execute", warnings)
            reloaded, _ = plan_io.load_plan(plan_path)
            assert reloaded is not None
            self.assertEqual(reloaded["artifacts"], [])
            self.assertIs(next(e["value"] for e in reloaded["entries"]
                               if e["key"] == "workflow.cross_ai_execution"), False)
            self.assertFalse(any(e["key"] in {"manager.flags.execute", "workflow.cross_ai_command",
                                               "workflow.cross_ai_timeout"}
                                 for e in reloaded["entries"]))
            self.assertFalse(any(n["kind"] == "cross_ai_run" for n in reloaded["notes"]))


if __name__ == "__main__":
    unittest.main()
