"""Second shard of the wizard PTY tests."""

from tests.wizard_pty_cases import TestPhase2E2E, TestPhase3E2E

__all__ = ["TestPhase2E2E", "TestPhase3E2E"]

if __name__ == "__main__":
    import unittest

    unittest.main()
