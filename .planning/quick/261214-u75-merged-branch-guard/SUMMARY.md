# Merged-branch guard: quick summary

The guard in `skills/ai-kit-project-rules/scripts/flow_unit.py` and related flow scripts protects mutation of recorded PR branches. Only an open, verifiable PR is eligible: a closed PR cannot be readied. Without consent, operation remains offline. Git leases do not make the PR-state observation and subsequent Git mutation atomic across services.

## Evidence

- The six maintained cases in `tests/test_flow_contract.py` failed against `cd6168a` and passed on the current candidate (`tmp/u75/flow/baseline.log`, `tmp/u75/discovery.log`). On the baseline, folds and pushes changed refs in several cases; the squash case instead refused with `branch_moved`, not the expected merged-branch refusal. The baseline log alone does not establish every ref's before/after value.
- `tmp/u75/repro.log` records normal-merge/local-ahead and squash-merge reproductions using a real local bare Git repository and fake GitHub. Both refused with local and remote refs unchanged. This is not live GitHub verification.
- `tmp/u75/delta.py` and `tmp/u75/delta.log` record 12 selected modules passing in each of six environments through a direct parallel runner replacing the inner make command. This is not the full matrix; index tools used stand-ins.
- `tmp/u75/discovery.log` records scratch-HOME installer dry-run, install and repeat, and six installed-script regression cases passing. The dry run left the scratch home unchanged and the scratch directory was removed.

No commit or live forge result is claimed here. The observation-to-write race remains; the guard is not an atomic cross-service guarantee.
