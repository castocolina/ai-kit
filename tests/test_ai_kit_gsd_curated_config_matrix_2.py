"""OpenCode, Cursor and Pi resolve-model matrices."""

from tests.curated_config_matrix_cases import (
    TestResolveModelMatrixCursor,
    TestResolveModelMatrixOpencode,
    TestResolveModelMatrixPi,
)

__all__ = [
    "TestResolveModelMatrixCursor",
    "TestResolveModelMatrixOpencode",
    "TestResolveModelMatrixPi",
]

if __name__ == "__main__":
    import unittest

    unittest.main()
