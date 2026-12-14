"""Install wizard review and commit tests."""

from tests.wizard_app_review_cases import (
    TestChrome,
    TestExternal,
    TestInUICommit,
    TestReviewDone,
    TestWriteback,
)

__all__ = ["TestChrome", "TestExternal", "TestInUICommit", "TestReviewDone", "TestWriteback"]

if __name__ == "__main__":
    import unittest

    from tests import wizard_app_review_cases

    unittest.main(module=wizard_app_review_cases)
