# Whole-repository assessment

Use the root skill's trust gate. `python3 <skill>/ai-kit-project-rules.py audit <repo>` runs six domain checks, retains instruction links and reports README shape. `python3 <skill>/ai-kit-project-rules.py check all <repo>` and `python3 <skill>/ai-kit-project-rules.py remediate all <repo>` return the aggregate remediation payload, not the full audit; neither includes the instruction `links` list. Run the audit or `check agents` for links.

Read `failed` before counts: a failed domain was not checked, and an agents failure makes links unchecked. Report `notices` for unverified conditions and `blocked` recommendations needing research; do not convert either to a pass. Entries are ordered by criticality; `auto_apply` is a recommendation, not authorization or proof that an edit occurred. For README quality use [assessment](assessment.md), not its heading list.

Consult [instructions](agents.md), [Makefile](makefile.md), [pre-commit](precommit.md), [architecture](arch.md), [containers](docker.md), and [CI](cicd.md) for domain-specific limitations and delivery. Review overlaps rather than suppressing findings that answer different questions. Keep ordinary check and remediation reports inline; a user-authorized delegated report is a separate artifact.

## Host delegation

When the user authorizes native delegation, the host launches read-only domain assessments in parallel using the [delegation brief](../assets/playbooks/delegation-brief.md). The CLI does not launch workers. If workers are unavailable or launch fails, let running work settle and finish outstanding domains serially; report failures and incomplete reports. Weak mode stays pending and does not become delegated mode.

For proposed writes, get explicit authorization per domain and fresh report destination. Validate all disjoint repo-relative paths together, for example:

```bash
python3 <skill>/ai-kit-project-rules.py mode delegated <repo> --mutate --assign makefile=tmp/rules-makefile.json --assign arch=tmp/rules-arch.json
```

The command records assignments but writes no reports. Each authorized worker checks its assigned path is still absent, exclusively creates only that report, and runs its domain's wrapper `remediate` command. The parent reviews reports, owns shared files, obtains approval for actual edits, applies them, reruns relevant checks and validates behavior. Existing explicit destinations, overlapping paths and duplicate domains are refused. Do not assume validation alone guarantees a later write is safe.
