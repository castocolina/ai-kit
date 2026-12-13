"""Docker local-dev workflow checker: does this repo declare the eight-
target `docker-*` Makefile family and the `docker/local/README.md`
runbook -- and, before either, does this repo use Docker at all?"""

import os
import sys

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)
