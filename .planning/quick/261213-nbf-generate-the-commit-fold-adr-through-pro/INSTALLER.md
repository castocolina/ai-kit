# Installer evidence: retire the legacy fold skill

- Added `ai-kit-commit-fold` to retired distribution skills. Exact legacy links are removed only from selected roots; foreign links remain untouched. Synthetic Claude and Pi migration tests also cover an unselected shared root.
- Corrected the README's Pi selection candidates against `PI_SKILLS` in `tools/setup.py` and `tools/dist_manifest.json`; this was a static check, not an installation.
- Before the fix, `python3 tools/run_unittest_parallel.py tests.test_dist_sync` failed `test_retired_fold_links_removed_only_from_selected_roots` because the legacy link remained. With `UV_PROJECT_ENVIRONMENT="$(realpath ../../../.venv)"` and `UV_NO_SYNC=1`, the same module passed: 30 tests, 1/1 modules.
- `git diff --check -- tools/dist_skill_sync.py README.md tests/test_dist_sync.py` passed. The test scratch directory was removed and its absence verified.
- The full suite, installation, host probes, staging, and commit were not run in that work; they were assigned to the parent or prohibited.
