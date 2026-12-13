<!-- ai-kit:playbook sha256=f74eed7c2cce6f42fd94e3392195e0c60d0f83ca0d96d850768c44ec1563b227 -->
# Quota

WAKE-03 decision: shared quota and reset logic stays in the session-wake
library and CLI (`skills/ai-kit-session-wake`). This playbook tells the agent
when to call that CLI. It does not parse reset text and it does not arm a
timer itself.

Quota calculations and timed quota resumes require a current, positively verified personal subscription
and the matching personal usage window. Neither a cap nor reset text alone proves
either. Enterprise or API, mixed, stale, ambiguous and unknown evidence does not
qualify. Reset text or an epoch only supplies the matching window's reset time;
it is not subscription or window evidence.

## On a usage limit

1. Only with both current verified evidence and a known matching reset, pass
   the reset before stopping:
   `ai-kit-session-wake.py arm --reset-text '<host limit text>'`
   or `ai-kit-session-wake.py arm --reset-at <epoch-or-ISO>`.
   Record any refusal; do not invent evidence or a reset. Generic non-quota
   wake recovery remains independent.
2. If evidence or the matching reset is unavailable, do not request a timed
   quota resume. Report the missing evidence or `quota: reset unresolved`.
3. While waiting, each progress or resume ping is one line:
   `progress: <local time> | <current step> | started <start time>`.
   Example: `progress: 2026-12-13 15:04 | ci-wait | started 2026-12-13 14:10`.
4. When the run ends, call `ai-kit-session-wake.py done` only for the wake
   this run owns. Do not call disarm after done: a live resume can block it.

## What not to infer

- Do not treat a personal cap as an enterprise or API limit.
- Do not run network or VPN recovery unless the owner opts in for this run.
  Opt-in recovery is: say which network command will run, run only that
  command, and stop when it fails. No scanning.
- A missing session-wake install is unresolved. Name the skill path and do
  not reimplement arm, disarm or reset parsing.
