"""Claude and Codex resolve-model matrices and standalone probes."""

from tests.curated_config_matrix_cases import (
    TestCoreTreeHash,
    TestP2ApplyRemovesOmit,
    TestPiHookProbe,
    TestResolveModelMatrix,
    TestResolveModelMatrixCodex,
)

__all__ = [
    "TestCoreTreeHash",
    "TestP2ApplyRemovesOmit",
    "TestPiHookProbe",
    "TestResolveModelMatrix",
    "TestResolveModelMatrixCodex",
]

if __name__ == "__main__":
    import unittest

    from tests import curated_config_matrix_cases

    unittest.main(module=curated_config_matrix_cases)
