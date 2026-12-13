"""Makefile/`.pre-commit-config.yaml` bidirectional parity checker, plus the
first caller of the shared pre-commit-vs-pre-push stage-split check."""

import os
import sys

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)
