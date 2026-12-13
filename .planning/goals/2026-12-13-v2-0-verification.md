# Goal prompt: v2.0 verification

The recommended block is a plain paragraph; no wake primitive was seen, so resume the session by hand. Paste one block between the markers into a fresh session in this repository.

▼▼▼ COPY FROM HERE ▼▼▼

## Strategy 1 (recommended): plain (flagged: no goal, loop or schedule primitive)

````
Continue the work described in .planning/goals/2026-12-13-v2-0-verification.md section Rails; stop and report once DONE WHEN holds. No wake primitive was seen on this host: resume this session by hand.
````

▲▲▲ COPY TO HERE ▲▲▲

## Unavailable /goal example (do not paste)

````
/goal read document `.planning/goals/2026-12-13-v2-0-verification.md` at section `Full goal` and finish only when that section's DONE WHEN conditions hold
````

## Full goal

Stop when every DONE WHEN item in .planning/goals/2026-12-13-v2-0-verification.md section Rails holds.

### Rails

OBJECTIVE
- Finish v2.0 verification, each verified. Then leave the repository clean.
- Resume remaining v2.0 verification from .planning/phases/54-owner-attended-live-checks-and-consent-items/54-ROADMAP-AUDIT.md; do not claim closure without evidence.

ROLE
- You are the orchestrator: the session that received this prompt. Dispatch plan work to subagents, reusing one or starting a fresh one, as you judge best.
- Verify every result yourself; never accept a reported pass.

RULES FOR EVERY PLAN
- Work the task in order and verify each step yourself; never accept a reported pass.
- You own AGENTS.md compliance; read AGENTS.md first.
- Read a skill only when the task needs it. Candidate skills: none.
- Delegation brief: `docs/run-book/playbooks/delegation-brief.md`.
- learned (handoff, previous, 54-ROADMAP-AUDIT): Before starting a worktree, reuse the prior preflight where applicable; do not repeat it unnecessarily.
- learned (handoff, previous, 54-ROADMAP-AUDIT): Count passes only when candidate and scope match; never combine passes from different candidates.
- learned (handoff, previous, 54-ROADMAP-AUDIT): Obtain explicit owner approval before installing any unpinned GSD executable or accessing a real host, billing, config or remote classifier.
- learned (handoff, previous, 54-ROADMAP-AUDIT): Do not merge or take destructive actions, including deletion, without explicit owner approval.
- learned (handoff, current, goal-request): Optional capability detection was deliberately limited; verify capabilities live before relying on them and never fabricate them.
- learned (handoff, current, goal-request): Use only OpenCode router-env/my-coding; ignore any unverified runner example. Use native gpt-6.2-sol medium for skill-judge.
- learned (handoff, current, goal-request): Before planning require only worktree setup, not other startup checks.

QUOTA
- A. This session (its own quota): On a quota stop, ai-kit-session-wake may self-resume by exact session id only with a verified current personal subscription, matching window and known reset.
   Enterprise, API or unverified evidence needs a report and no wake. No preflight or periodic quota wakes. Run done for your wake. Generic recovery is separate. Network recovery is owner opt-in.
   Wake primitive on this host: none found.
- B. Cross-AI children (a child CLI hits its limit): follow the ai-kit-cross-ai skill. The runner cross-ai.mjs owns the retry ladder and never switches CLI, provider or model.
   Read its last AIKIT-XAI status line before acting.
   A quota stop whose AIKIT-XAI line has a whole-number retry_after_s: wait that exact time once (one one-shot job, never a fixed-interval re-check), then re-invoke the same lane.
   Check the working tree and resume only the unfinished work. After stopped=hard-waits or stopped=cap schedule nothing more.
   A quota stop without retry_after_s is an owner stop: report the evidence and stop. Whether this host can run a one-shot job is unverified.
   Runner: env AI_KIT_REFUSE_REAL_HOME=1 node .planning/scripts/cross-ai.mjs --runtime pi --model router-env/my-coding --mode exec (usability unverified).

DECISIONS
- Verifiable questions: check and fix them directly; do not ask.
- Gray areas: ask the decisions-advisor skill; its SKILL.md says who decides needs_fallback or item errors; with no answer you decide; verify advisory answers. Prefer the best design over the easiest.
- Ask the owner only for a locked-decision ambiguity, a package or security gate, or a call only human eyes can make; otherwise verify, decide and report.
- Never end a turn with a waiting message while independent work remains; put a blocking item in the ledger and continue.
- Never remove existing features.

SAFETY
- Never touch the real ~/.claude, ~/.cursor, ~/.config/opencode, ~/.codex, ~/.pi or ~/.gsd; use a scratch HOME.
- Never print secrets. Never push. Never stage everything blindly.
- Pre-commit hooks and every test tier always run on every commit; fix a real failure at its root, no step may skip one.

DONE WHEN
- Print each command with its exact exit code, its count line and the last 20 lines of output, ANSI codes stripped, and the paths of the screenshots or TUI text snapshots the e2e run produced.
- Gates first: make test, make lint, make validate, make test-unit.
- E2E, each exits 0 and prints a test count above zero (zero is not green): `make e2e-test`; `make e2e-test-modules`; `make e2e-test-install`; `make e2e-docker`;
   `python3 -m unittest tests.test_wizard_pty` (inferred: confirm it runs the real app).
- Zero-count markers: 'NO TESTS RAN' for unittest.
- Start each long-lived e2e process in its own process group and record its group id in tmp/. After the run kill those groups and print a process listing (ps) that shows none remain.
- Task status: the task's own checks pass, or the item is listed as human verification with its reason. Unit tests alone never count as done.

CLEANUP
- Leave no stray files: commit, ignore or remove each.
- Act only on worktrees, branches and tags this run created and recorded in a run ledger under tmp/; anything older or not owned by this run is reported, never removed.
- Mark each backlog entry finished in this run done in the backlog's Done list, with the date and what delivered it; delete no entry or directory; list the rest.
- Before any merge or removal, the porcelain form of git status must be empty in that worktree and in the main checkout.
- Never force a merge, removal or branch delete. On a conflict or a dirty tree, stop and report.
- Leave main alone: no merge into it and no push of anything.
- Report the working branch to merge; keep it and its worktree.
- Archive the unmerged work of each other worktree this run created as a tag, then remove that worktree and its branch.

STOP IF
- The same failure repeats 3 times with no progress, or a decision blocks other work and nothing resolves it.
- Stop after 60 turns and report.
- A step needs a real config write, a login or sudo.
- In every case but the turn cap, which ends the whole run: park the item, continue independent work, then report.

REPORT
- Per item: status, verification, the evidence printed, the cross-AI CLI used.
- The ledger of your decisions, the commits made, nothing pushed.
- Advisory (not a gate): ask the decisions-advisor skill one choice item (follow its SKILL.md), objectives all, mostly, partly or not met, from text summaries only.
- Report the advisory answer; without the advisor judge it yourself. A missing classifier does not prevent advisor reasoning.
- In every progress or resume ping give the local time, the running step and when it started.

### Delegation brief header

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
