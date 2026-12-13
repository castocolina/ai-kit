<!-- ai-kit:playbook sha256=b5781f921107c06b36a7039e3b5b0e0137e788ed262f88bba61e7395649d9e3c -->
# Quota

WAKE-03 decision: shared quota and reset logic stays in the session-wake
library and CLI (`skills/ai-kit-session-wake`). This playbook tells the agent
when to call that CLI. It does not parse reset text and it does not arm a
timer itself.

The only cap that counts is the personal verified cap: a number the owner
recorded for this account, or a reset the host's own limit text states. An
enterprise or API window is never inferred from it. Unknown stays unknown.

## On a usage limit

1. If the personal verified cap or the host limit text gives a reset time,
   arm before stopping:
   `ai-kit-session-wake.py arm --reset-text '<host limit text>'`
   or `ai-kit-session-wake.py arm --reset-at <epoch-or-ISO>`.
   A refused reset leaves the hourly wake; record the refusal. Do not invent
   a reset.
2. If no reset is known, do not arm. Report `quota: reset unresolved` and the
   command the owner can run once they know the time.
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
