"""Synthetic tests for quota grid calculations; callers supply the evidence gate."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ai-kit-session-wake"))

from ai_kit_session_wake import grid


class GridTests(unittest.TestCase):
    def test_inclusive_seven_day_horizon_and_late_start(self):
        self.assertEqual(grid.slots(1000, 1000)[:3], (1000, 19000, 37000))
        self.assertEqual(grid.slots(0, 0)[-1], 594000)
        self.assertEqual(grid.slots(0, 594000), (594000,))
        self.assertEqual(grid.slots(0, 594001), ())
        self.assertEqual(grid.slots(0, 604800), ())

    def test_clock_before_anchor_does_not_extend_horizon(self):
        self.assertEqual(grid.slots(1000, -10000), grid.slots(1000, 1000))
        self.assertEqual(grid.slots(1000, 19001)[0], 37000)

    def test_invalid_grid_times_rejected(self):
        for value in (None, math.nan, math.inf, True, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                grid.slots(value, 1)

    def test_verified_deadline_wakes_sixty_seconds_before_expiry(self):
        self.assertEqual(grid.pre_expiry_wake(2000, 1000, 990), 1940)
        self.assertIsNone(grid.pre_expiry_wake(1050, 1000, 990))
        self.assertIsNone(grid.pre_expiry_wake(1000, 1000, 990))
        self.assertIsNone(grid.pre_expiry_wake(2000, 1000, 0))
        self.assertIsNone(grid.pre_expiry_wake(2000, 1000, 1001))
        self.assertIsNone(grid.pre_expiry_wake(1000000, 1000, 990))
        self.assertIsNone(grid.pre_expiry_wake(None, 1000, 990))
