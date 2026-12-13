<!-- ai-kit:runbook topic=decisions sha256=a4cb9c8641ac406f92c8366d7f230af4ba3665ed61a03ac1029a830adeaf0efc -->
# Decisions

The generated design rule points here. The agent decides; advice is not a gate.

## Design rule

Simple is not the same as easy. Prefer the simple design over the complex one, but never recommend the easier option when it gives the user less value only to skip a few steps that are not hard, and never ship a half-done feature or mediocre value to keep a change small. Ponytail decides how the code is built, not how much of the feature ships. MVP mode never allows a half-done feature.

## Advisor

decisions-advisor is the only advisory entry. Call it for a substantive choice. A missing, unavailable, low-confidence or invalid result is not a gate: verify, decide and record the rationale. Do not call a retired decision skill or a classifier directly.

## Record

Write the recommendation, the assumption and the risk. The agent remains responsible for the decision.
