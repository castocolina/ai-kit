# Fold reporting and consent summary

The handoff covers fold guidance, evaluation fixtures, and three focused test modules. Verification passed 92 tests, Bash syntax, ShellCheck, and the distribution check. The integration build regenerated the distribution with `python3 tools/build_dist.py`.

A separate successor replay scored P/P/P for `precise-superpowers-plan`, `edge-skipped-push-without-consent`, and `precise-show-all-units`, versus prior P/P/F, F/P/F, and P/F/P respectively. These are not frozen replay grades. The consent case used a **synthetic owner decline**, not an unanswered-consent control. Its isolated fixture used a local bare remote, not a live forge; it does not establish live PR behavior.

Without consent, pushes are skipped; granting consent pushes nothing itself. The next checkpoint or ready catches up skipped tips in stack order, not start. The stacked replay observed unchanged remote refs after restack; its later catch-up was reference-based, not observed.

For a published branch, a signed-out state cannot establish PR identity, tip or merge state. The guidance requires a verified matching unmerged PR before folding, or stopping and asking the owner; a branch name alone is insufficient. The signed-out replay made no forge check or shell changes.
