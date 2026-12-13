---
title: Align classifier examples with safe shell usage
status: in_progress
---

1. Replace both classifier heredocs with fenced JSON and explicit, quoted private-scratch-file client commands; preserve payloads, consent, and the 575-word limit.
2. Clarify the classifier log/cause trigger and exclude historical fallback diagnosis from spec-config without weakening roster triggers; retain the 1024-character description bound and historical evals.
3. Update focused tests to exercise both examples with the real client in a synthetic HOME, loopback unavailable and no host or provider calls, and prevent heredoc regressions.
4. Orchestrator runs focused tests and blind replays, skill-judge 54.3, sync and ship.
