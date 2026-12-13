"""CI/CD reuse checker: does a CI job run a tool directly when the repo
already defines a command that runs the same tool -- and, before that,
does this repo have CI config at all?"""

import os
import sys

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)
