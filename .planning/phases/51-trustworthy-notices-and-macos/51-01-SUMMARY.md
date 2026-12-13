---
phase: 51-trustworthy-notices-and-macos
plan: 01
subsystem: session-wake
tags: [wake, notices, macos]
requirements: [WAKE-04, WAKE-05]
status: pending
provides:
  - Wired normal CLI, arm, fire, notices, and capture interfaces with synthetic notice and Darwin proof
affects: [50-the-5-hour-wake-grid-and-limit-capture]
key-files:
  created: []
  modified: []
key-decisions:
  - "Requirements and GSD status stay pending; parent owns Phase 47 WAKE-03 harmonization, full gates, and JDG-04."
  - "Production trusted quota evidence is unavailable; no real macOS, systemd, notifier, or live local link checks."
requirements-completed: []
duration: unknown
completed: null
---

# Phase 51 Plan 01: Trustworthy notices and macOS Summary

Normal CLI, arm, fire, notices, and capture interfaces are now wired. Focused runnable proof passed. This does not claim the plan is shipped or judged.

## Evidence

- Focused runnable proof passed: 16 modules / 475 tests, architecture included.
- 10 targeted grid scheduling tests include an independent two-process shared slot, cleanup retry, and the changed deadline.
- 10 CLI integration tests passed.
- 9 synthetic platform notices and Darwin tests passed.
- 14 synthetic named-interface tests passed.
- Production trusted quota evidence is unavailable. No real Claude capture was run.

## Follow-up

The integrated give-up path resolves notifier and session-bus availability before
composing and logging the notice, reusing that result for the send. Unavailable
notifications retain the journal fallback and cleanup; the adapter still reports
requests rather than claiming display. Focused synthetic regressions cover the order.

## Pending

Parent owns requirement closure, Phase 47 WAKE-03 harmonization, full gates, and JDG-04. Real macOS, systemd, notifier, and live local link were not exercised.

## Self-Check: PENDING

Requirements and GSD status are pending. Parent owns full gates and JDG-04.
