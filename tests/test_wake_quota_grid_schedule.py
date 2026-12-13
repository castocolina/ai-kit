"""Synthetic quota scheduling; no real systemd or host adapters."""

import multiprocessing
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ai-kit-session-wake"))
from ai_kit_session_wake import quota_schedule
from ai_kit_session_wake.state import Seams


def _arm(sid, seams, start, out):
    start.wait(5)
    out.put(quota_schedule.schedule("claude", sid, "0123456789abcdef", seams, "/shim"))


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        systemctl = root / "systemctl"
        self.log = root / "calls"
        systemctl.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$HOME/calls"\nexit 0\n')
        systemctl.chmod(0o700)
        self.now = 10000
        self.evidence: dict[str, Any] = dict(
            verified=True,
            account_type="personal",
            window_type="personal",
            source="synthetic",
            account_id="acct",
            window_account_id="acct",
            window_id="window",
            observed_at=self.now,
            expires_at=999999,
            window_hours=5,
            first_window_at=10000,
        )
        self.seams = Seams(
            env={"HOME": str(root), "PATH": str(root)},
            now=lambda: self.now,
            quota_evidence=lambda: self.evidence,
        )

    def test_shared_slot_is_durable_and_consumed_once(self):
        if "fork" not in multiprocessing.get_all_start_methods():
            self.skipTest("requires fork to share the injected seams")
        ctx = multiprocessing.get_context("fork")
        start = ctx.Barrier(2)
        out = ctx.Queue()
        workers = [
            ctx.Process(target=_arm, args=(sid, self.seams, start, out)) for sid in ("one", "two")
        ]
        try:
            for worker in workers:
                worker.start()
            results = [out.get(timeout=5) for _ in workers]
        finally:
            for worker in workers:
                worker.join(2)
                if worker.is_alive():
                    worker.terminate()
                    worker.join(1)
                    if worker.is_alive():
                        worker.kill()
                        worker.join(1)
        self.assertTrue(all(worker.exitcode == 0 for worker in workers))
        slot = results[0][0]
        self.assertEqual(slot, results[1][0])
        calls = self.log.read_text().splitlines()
        for scheduled in results[0]:
            self.assertEqual(sum("enable --now" in call and scheduled in call for call in calls), 1)
        deliveries = quota_schedule.due(slot, self.seams)
        self.assertEqual({d["session_id"] for d in deliveries}, {"one", "two"})
        self.assertEqual(quota_schedule.due(slot, self.seams), [])

    def test_due_checks_each_members_own_evidence(self):
        slot = quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")[0]
        quota_schedule.schedule("claude", "two", "0123456789abcdef", self.seams, "/shim")
        original = Seams.evidence_for

        def evidence_for(seams, host, session_id):
            return None if session_id == "two" else original(seams, host, session_id)

        from unittest.mock import patch

        with patch.object(Seams, "evidence_for", evidence_for):
            deliveries = quota_schedule.due(slot, self.seams)
        self.assertEqual([delivery["session_id"] for delivery in deliveries], ["one"])

    def test_refresh_does_not_schedule_changed_reset(self):
        self.evidence["reset_at"] = 11000
        self.assertEqual(quota_schedule.refresh("claude", "one", "0123456789abcdef", self.seams,
                                                ("/shim", 11001)), [])
        self.assertFalse(self.log.exists())

    def test_rearm_replaces_member_and_consumed_slot_is_not_returned(self):
        first = quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")
        quota_schedule.schedule("claude", "one", "fedcba9876543210", self.seams, "/shim")
        deliveries = quota_schedule.due(first[0], self.seams)
        self.assertEqual([d["arm_id"] for d in deliveries], ["fedcba9876543210"])
        again = quota_schedule.schedule("claude", "one", "fedcba9876543210", self.seams, "/shim")
        self.assertNotIn(first[0], again)

    def test_retirement_is_once_and_failed_cleanup_retried_on_schedule(self):
        slot = quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")[0]
        quota_schedule.due(slot, self.seams)
        before = self.log.read_text().count(f"disable --now ai-kit-session-wake-quota-{slot}")
        quota_schedule.due(slot, self.seams)
        self.assertEqual(
            self.log.read_text().count(f"disable --now ai-kit-session-wake-quota-{slot}"), before
        )

        self.evidence["account_id"] = self.evidence["window_account_id"] = "second"
        slot = quota_schedule.schedule("claude", "two", "0123456789abcdef", self.seams, "/shim")[0]
        systemctl = Path(self.tmp.name) / "systemctl"
        systemctl.write_text('#!/bin/sh\ncase "$2" in disable) exit 1;; esac\nexit 0\n')
        self.evidence["account_id"] = self.evidence["window_account_id"] = "new"
        with self.assertRaises(RuntimeError):
            quota_schedule.schedule("claude", "two", "0123456789abcdef", self.seams, "/shim")
        systemctl.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$HOME/calls"\nexit 0\n')
        quota_schedule.schedule("claude", "two", "0123456789abcdef", self.seams, "/shim")
        self.assertIn(f"disable --now ai-kit-session-wake-quota-{slot}.timer", self.log.read_text())

    def test_partial_install_is_retired_after_account_change(self):
        systemctl = Path(self.tmp.name) / "systemctl"
        systemctl.write_text('#!/bin/sh\ncase "$2" in enable) exit 1;; esac\nexit 0\n')
        with self.assertRaises(RuntimeError):
            quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")
        unit_dir = Path(self.tmp.name) / ".config/systemd/user"
        old_timers = list(unit_dir.glob("*-quota-*.timer"))
        self.assertTrue(old_timers)
        systemctl.write_text("#!/bin/sh\nexit 0\n")
        self.evidence["account_id"] = self.evidence["window_account_id"] = "new"
        quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")
        self.assertTrue(all(not timer.exists() for timer in old_timers))

    def test_lock_symlink_is_rejected(self):
        directory = Path(self.tmp.name) / ".local/state/ai-kit/session-wake"
        directory.mkdir(parents=True)
        target = Path(self.tmp.name) / "target"
        target.write_text("untouched")
        (directory / "quota-grid.lock").symlink_to(target)
        with self.assertRaises(OSError):
            quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")
        self.assertEqual(target.read_text(), "untouched")

    def test_unknown_due_does_not_create_registry(self):
        self.assertEqual(quota_schedule.due("a" * 64, self.seams), [])
        self.assertFalse((Path(self.tmp.name) / ".local/state/ai-kit/session-wake").exists())

    def test_invalid_anchor_and_host_are_rejected(self):
        self.evidence["first_window_at"] = self.now + 1
        self.assertEqual(
            quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim"), []
        )
        self.evidence["first_window_at"] = -1
        self.assertEqual(
            quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim"), []
        )
        with self.assertRaises(ValueError):
            quota_schedule.schedule("unknown", "one", "0123456789abcdef", self.seams, "/shim")

    def test_deadline_revalidation_rejects_changed_deadline(self):
        self.evidence["session_deadline"] = dict(
            host="claude", session_id="one", deadline=11000, observed_at=10000
        )
        slots = quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")
        self.now = 10940
        self.evidence["observed_at"] = self.now
        self.evidence["session_deadline"]["observed_at"] = self.now
        delivery = quota_schedule.due(slots[-1], self.seams)[0]
        self.assertTrue(quota_schedule.delivery_valid(delivery, self.seams))
        self.evidence["session_deadline"]["deadline"] = 11001
        self.assertFalse(quota_schedule.delivery_valid(delivery, self.seams))

    def test_untrusted_evidence_never_schedules_or_delivers(self):
        slot = quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")[0]
        self.evidence["window_hours"] = 4
        self.assertEqual(quota_schedule.due(slot, self.seams), [])
        self.assertEqual(
            quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim"), []
        )

    def test_anchor_is_immutable_and_deadline_is_session_bound(self):
        self.evidence["session_deadline"] = dict(
            host="claude", session_id="one", deadline=11000, observed_at=10000
        )
        first = quota_schedule.schedule("claude", "one", "0123456789abcdef", self.seams, "/shim")
        self.assertGreater(len(first), 1)
        self.evidence["first_window_at"] = 9999
        second = quota_schedule.schedule("claude", "two", "0123456789abcdef", self.seams, "/shim")
        self.assertEqual(first[0], second[0])
        self.assertEqual(len(second), len(first) - 1)


if __name__ == "__main__":
    unittest.main()
