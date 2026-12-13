"""CLI wiring for the quota grid and the explicit network watch.

Scheduler, runner and sysfs are injected. No real systemd, no real home, and no
raw evidence on the command line.
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import uuid
from dataclasses import replace
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ai-kit-session-wake"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ai-kit-spec-review"))

from ai_kit_session_wake import cli, quota_policy, quota_schedule
from ai_kit_session_wake import network_recovery as recovery
from ai_kit_session_wake.state import read_state, session_paths, write_json_atomic

from tests import session_wake_fakes as fakes

T0 = 1_700_000_000.0
ARM_ID = "0123456789abcdef"
SLOT = "ab" * 32
BINDING = {"source": "synthetic", "account_id": "acct", "window_id": "window"}


def _evidence(now=T0):
    return {
        "verified": True,
        "account_type": "personal",
        "window_type": "personal",
        "source": "synthetic",
        "account_id": "acct",
        "window_account_id": "acct",
        "window_id": "window",
        "observed_at": int(now),
        "expires_at": int(now) + 3600,
        "window_hours": 5,
        "first_window_at": int(now),
    }


def _seams(env, now=T0, evidence=None):
    payload = _evidence(now) if evidence is None else evidence
    return replace(fakes.fixed_seams(env, now), quota_evidence=lambda: payload)


class _Scratch(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="wake-cli-")
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, True))
        self.bin_dir = os.path.join(self.root, "bin")
        os.makedirs(self.bin_dir)
        self.env = fakes.scoped_env(self.root)
        fakes.fake_systemctl(self.bin_dir)
        fakes.fake_loginctl(self.bin_dir)

    def _track(self, host):
        # LIFO: wait must be registered before kill, or a failed assertion hangs on sleep.
        self.addCleanup(host.wait)
        self.addCleanup(host.kill)

    def _arm(self, sid, evidence=None):
        launch = os.path.join(self.root, "launch")
        os.makedirs(launch, exist_ok=True)
        host = fakes.start_host_process(launch)
        self._track(host)
        fakes.fake_host(self.bin_dir, "claude")
        fakes.claude_session(self.env["HOME"], sid)
        env = {
            **self.env,
            "CLAUDECODE": "1",
            "CLAUDE_PID": str(host.pid),
            "CLAUDE_CODE_SESSION_ID": sid,
        }
        seams = _seams(env, evidence=evidence if evidence is not None else _evidence())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["arm"], seams=seams)
        self.assertEqual(0, code, out.getvalue())
        return env, seams, out.getvalue(), session_paths(env, "claude", sid)


class TestQuotaScheduleWiring(_Scratch):
    def test_hourly_arm_schedules_and_status_stays_generic(self):
        # Status does not print slot dates or raw quota metadata; the registry does.
        sid = uuid.uuid4().hex
        calls = []
        real = quota_schedule.schedule

        def schedule(host, session_id, arm_id, seams, shim_path):
            calls.append((host, session_id, arm_id, shim_path))
            return real(host, session_id, arm_id, seams, shim_path)

        with mock.patch.object(quota_schedule, "schedule", schedule):
            _env, seams, arm_out, paths = self._arm(sid)
        self.assertEqual([("claude", sid)], [(c[0], c[1]) for c in calls])
        self.assertTrue(os.path.isabs(calls[0][3]))
        state, reason = read_state(paths.state, "claude", sid)
        self.assertEqual("ok", reason)
        assert state is not None
        self.assertEqual(state["arm_id"], calls[0][2])
        self.assertIn("verified quota slots", arm_out)
        registry = json.loads(
            Path(os.path.dirname(paths.state), "quota-grid.json").read_text(encoding="utf-8")
        )
        self.assertTrue(registry["slots"])
        status = io.StringIO()
        with contextlib.redirect_stdout(status):
            self.assertEqual(
                0,
                cli.main(
                    ["status", "--host", "claude", "--session-id", sid], seams=seams
                ),
            )
        text = status.getvalue()
        self.assertIn("next wake: hourly", text)
        self.assertNotIn("eligible", text.lower())
        self.assertRegex(text, r"quota grid: \d{4}-\d{2}-\d{2}")
        self.assertNotIn("acct", text)
        self.assertNotIn("synthetic", text)

    def test_unknown_evidence_keeps_the_generic_wake(self):
        # Imported scheduler cannot vanish; unknown evidence schedules nothing and stays hourly.
        sid = uuid.uuid4().hex
        _env, seams, arm_out, paths = self._arm(sid, evidence={})
        self.assertIn("armed claude-", arm_out)
        self.assertNotIn("quota schedule failed", arm_out)
        self.assertNotIn("verified quota slots", arm_out)
        state, reason = read_state(paths.state, "claude", sid)
        self.assertEqual("ok", reason)
        assert state is not None
        self.assertEqual("hourly", state["wake_source"])
        registry_path = os.path.join(os.path.dirname(paths.state), "quota-grid.json")
        if os.path.exists(registry_path):
            registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
            self.assertFalse(any(record["members"] for record in registry["slots"].values()))
        status = io.StringIO()
        with contextlib.redirect_stdout(status):
            self.assertEqual(
                0,
                cli.main(["status", "--host", "claude", "--session-id", sid], seams=seams),
            )
        text = status.getvalue()
        self.assertIn("next wake: hourly", text)
        self.assertIn("quota grid: unknown", text)
        self.assertNotIn("eligible", text.lower())
        self.assertNotIn("acct", text)

    def test_scheduler_error_is_reported_without_rollback(self):
        sid = uuid.uuid4().hex
        launch = os.path.join(self.root, "launch")
        os.makedirs(launch)
        host = fakes.start_host_process(launch)
        self._track(host)
        fakes.fake_host(self.bin_dir, "claude")
        fakes.claude_session(self.env["HOME"], sid)
        env = {
            **self.env,
            "CLAUDECODE": "1",
            "CLAUDE_PID": str(host.pid),
            "CLAUDE_CODE_SESSION_ID": sid,
        }
        seams = _seams(env)

        def boom(*_args, **_kwargs):
            raise RuntimeError("secret evidence blob")

        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(quota_schedule, "schedule", boom),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli.main(["arm"], seams=seams)
        self.assertEqual(2, code)
        self.assertIn("generic timer armed", out.getvalue())
        self.assertIn("quota schedule failed", err.getvalue())
        self.assertNotIn("secret evidence blob", err.getvalue())
        self.assertTrue(os.path.exists(session_paths(env, "claude", sid).state))


class TestQuotaFire(_Scratch):
    def _state(self, sid, arm_id=ARM_ID):
        paths = session_paths(self.env, "claude", sid)
        write_json_atomic(
            paths.state,
            {
                "schema_version": 1,
                "host": "claude",
                "session_id": sid,
                "arm_id": arm_id,
                "pid": 1,
                "pid_start": "1",
                "boot_id": None,
                "liveness_source": "ps-unverified",
                "pid_source": "flag",
                "armed_at": T0,
                "wake_count": 0,
                "cap": 24,
                "not_before": 0,
                "wake_source": "hourly",
                "reset_evidence": None,
                "reset_at": None,
                "quota_binding": None,
                "launch_cwd": self.root,
                "launch_cwd_verified": True,
                "cli_path": "claude",
                "permission_mode": "default",
                "permission_source": "host-cmdline",
                "backend": "systemd-user",
                "refs": [],
                "created": [],
                "last_resume_exit": None,
            },
        )
        return paths

    def test_quota_fire_routes_a_revalidated_subscriber(self):
        # Break: due members are resumed without a fresh policy match.
        sid = uuid.uuid4().hex
        self._state(sid)
        seen = {}

        def fake_fire(host, session_id, seams, expected_arm_id=None, cause_guard=None):
            seen["call"] = (host, session_id, expected_arm_id)
            assert cause_guard is not None
            self.assertTrue(cause_guard())
            return 0

        delivery = {
            "host": "claude",
            "session_id": sid,
            "arm_id": ARM_ID,
            "binding": dict(BINDING),
            "kind": "grid",
            "at": int(T0),
        }

        def due(slot_id, seams):
            self.assertEqual(SLOT, slot_id)
            return [delivery]

        seams = _seams(self.env)
        with (
            mock.patch.object(quota_schedule, "due", due),
            mock.patch.object(cli, "fire", fake_fire),
        ):
            code = cli.main(["quota-fire", "--slot-id", SLOT], seams=seams)
        self.assertEqual(0, code)
        self.assertEqual(("claude", sid, ARM_ID), seen["call"])
        self.assertTrue(quota_schedule.delivery_valid(delivery, seams))

    def test_quota_fire_before_host_detection_and_refuses_raw_evidence(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = cli.main(
                ["quota-fire", "--slot-id", SLOT, "--evidence", json.dumps(_evidence())],
                seams=_seams(self.env),
            )
        self.assertNotEqual(0, code)
        self.assertNotIn(_evidence()["account_id"], err.getvalue())

    def test_quota_fire_skips_when_policy_no_longer_matches(self):
        sid = uuid.uuid4().hex
        self._state(sid)
        calls = []

        def due(_slot, _seams):
            return [{
                "host": "claude", "session_id": sid, "arm_id": ARM_ID,
                "binding": dict(BINDING), "kind": "grid", "at": int(T0),
            }]

        stale = {**_evidence(), "window_id": "other"}
        with (
            mock.patch.object(quota_schedule, "due", due),
            mock.patch.object(cli, "fire", lambda *a, **k: calls.append(1) or 0),
        ):
            code = cli.main(
                ["quota-fire", "--slot-id", SLOT], seams=_seams(self.env, evidence=stale)
            )
        self.assertEqual(0, code)
        self.assertEqual([], calls)
        self.assertFalse(quota_policy.matches(stale, BINDING, int(T0)))

    def test_ordinary_fire_stays_compatible(self):
        sid = uuid.uuid4().hex
        self._state(sid)
        seen = {}

        def fake_fire(host, session_id, seams, expected_arm_id=None, cause_guard=None):
            seen["guard"] = cause_guard
            seen["arm"] = expected_arm_id
            return 0

        with mock.patch.object(cli, "fire", fake_fire):
            code = cli.main(
                ["fire", "--host", "claude", "--session-id", sid], seams=_seams(self.env)
            )
        self.assertEqual(0, code)
        self.assertIsNone(seen["arm"])
        self.assertIsNone(seen["guard"])


class TestWatchNetwork(_Scratch):
    def test_watch_uses_the_armed_session_and_rechecks_the_link(self):
        # Break: the watch resumes a session that is not the armed one, or skips the link recheck.
        sid = uuid.uuid4().hex
        _env, seams, _out, paths = self._arm(sid)
        state, _reason = read_state(paths.state, "claude", sid)
        assert state is not None
        seen = {}

        def watch(interface, *, active, request_wake, root=Path("/sys"), sleep=None):
            self.assertEqual("tun0", interface)
            self.assertTrue(active())
            self.assertEqual(Path("/sys"), root)
            request_wake()
            return "stopped"

        def fake_fire(host, session_id, _fire_seams, expected_arm_id=None, cause_guard=None):
            assert cause_guard is not None
            seen["fire"] = (host, session_id, expected_arm_id, cause_guard())
            return 0

        with (
            mock.patch.object(recovery, "watch", watch),
            mock.patch.object(cli, "fire", fake_fire),
            mock.patch.object(recovery, "local_source_status", return_value="up"),
        ):
            code = cli.main(
                ["watch-network", "--interface", "tun0", "--host", "claude", "--session-id", sid],
                seams=seams,
            )
        self.assertEqual(0, code)
        self.assertEqual(("claude", sid, state["arm_id"], True), seen["fire"])

    def test_watch_refuses_macos_and_a_cross_ai_child(self):
        err = io.StringIO()
        with (
            mock.patch.object(
                cli, "platform_refusal", return_value="unsupported: macOS"
            ),
            contextlib.redirect_stderr(err),
        ):
            code = cli.main(["watch-network", "--interface", "en0"], seams=_seams(self.env))
        self.assertEqual(2, code)
        self.assertIn("macOS", err.getvalue())
        err = io.StringIO()
        child = {**self.env, "AI_KIT_CROSS_AI_CHILD": "1", "CLAUDECODE": "1"}
        with contextlib.redirect_stderr(err):
            code = cli.main(["watch-network", "--interface", "tun0"], seams=_seams(child))
        self.assertEqual(2, code)
        self.assertIn("cross-AI", err.getvalue())

    def test_ctrl_c_stops_cleanly(self):
        sid = uuid.uuid4().hex
        _env, seams, _arm_out, _paths = self._arm(sid)

        def watch(*_args, **_kwargs):
            raise KeyboardInterrupt

        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(recovery, "watch", watch),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli.main(
                ["watch-network", "--interface", "tun0", "--host", "claude", "--session-id", sid],
                seams=seams,
            )
        self.assertEqual(0, code)
        self.assertEqual("", err.getvalue())
