"""First shard of the wizard PTY tests."""

from tests.wizard_pty_cases import (
    TestCurlBashE2E,
    TestEveryPtyEnvIsolatesHostRoots,
    TestPhase1E2E,
    TestPtyHarness,
    TestToggleOffE2E,
    TestTwoHostE2E,
)

__all__ = [
    "TestCurlBashE2E",
    "TestEveryPtyEnvIsolatesHostRoots",
    "TestPhase1E2E",
    "TestPtyHarness",
    "TestToggleOffE2E",
    "TestTwoHostE2E",
]

if __name__ == "__main__":
    import unittest

    from tests import wizard_pty_cases

    unittest.main(module=wizard_pty_cases)
