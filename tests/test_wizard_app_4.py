"""Install wizard preview tests."""

from tests.wizard_app_review_cases import TestPreviewEdges, TestPreviewEscapes, TestRealPreview

__all__ = ["TestPreviewEdges", "TestPreviewEscapes", "TestRealPreview"]

if __name__ == "__main__":
    import unittest

    unittest.main()
