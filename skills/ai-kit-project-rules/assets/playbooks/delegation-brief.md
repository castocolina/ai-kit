# Delegation brief header

Copy this entire header into every delegated brief, unchanged, and pass it to further subagents:

```text
Never kill a process you did not start or a PID from untrusted records.
No live CLI probes or real credentials; use job-owned fake binaries.
Scratch only in the job temp directory or ./tmp/.
Put more than a short command in a script, not an inline chain.
Pass these rails to further subagents.
For advice use decisions-advisor first; use decisions-classifier if available. Never ask jev directly. Ask about setup once; if unavailable, decide without blocking.
After fixes rerun failing targets; run the full suite once at the end. Stop and report steps over twice their estimate.
Use available codebase-memory, then verify source; do not block on index sync or add startup checks beyond worktree initialization.
Export the real-home refusal guard. Never test real configs; compare their mtimes at close only with owner permission. Rails are advisory.
```
