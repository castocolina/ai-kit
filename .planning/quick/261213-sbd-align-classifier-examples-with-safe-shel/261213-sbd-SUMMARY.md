# Classifier and config summary

- `09d92a4` updated classifier and config routing: standalone JSON input, the real client, and no heredocs; explicit TypeSafe requests follow the consent route, and catalog guidance covers offline use.
- Blind routing checks scored 120/120 across three permutations and 224/224 across 11 candidate descriptions; these measure routing, not live skill execution.
- Judge loop 54.3 used one pinged, available native Sol medium reviewer: classifier A 95.2 and spec-config A 96, each with two high findings.
- `fae7c41` fixed consent ordering and installation guidance, standalone config routing, unreadable-catalog handling, and shell quoting. The 275 classifier and 101 config/cross-AI tests passed.
- Judge digests are stale by design; no regrade is claimed.
