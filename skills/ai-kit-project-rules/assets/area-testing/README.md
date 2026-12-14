# Area testing assets

`scripts/area_testing.py` generates the project-local runner, the
`check-testing` gate, the concurrency template and the delegation brief.
Those files are proposals, not copies of this folder. This note is the
asset the plan assigns to the area.

Selection is conservative: a changed component runs its own tests and the
tests of its dependents. Shared machinery, an unmapped file, a stale
fingerprint, an unresolved rename, a dynamic import, an unsupported stack,
a graph error, an ambiguous push or a failed git diff runs the full suite.
A docs-only diff runs no tests; doc checks still run. Saved time is
`unknown` unless a measured full-run baseline is supplied.

The inventory uses tracked and nonignored untracked Git files, preserving tracked
sources in dependency directories. Generated tooling, caches, symlinks and
untracked dependency directories are excluded; outside Git, the same directories
are pruned while walking. Untracked first-party files and ignored first-party
sources still force the full suite for staged and push checks. Changes to Python
`__init__.py` also force the full suite.
