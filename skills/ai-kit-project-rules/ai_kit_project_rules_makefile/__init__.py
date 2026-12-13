"""Makefile target-shape + pre-commit-hook-parity checker."""

import os
import sys

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)
