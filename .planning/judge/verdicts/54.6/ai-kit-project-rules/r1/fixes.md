# Round 1 fixes

Subject: Make project rules checks conservative and verify the target before folding

- D8-1: Bind a published branch's PR check to the verified PR and base repository, and compare the head repository, branch and tip before folding. Stop on uncertainty; a known never-pushed branch needs no PR lookup.
- D8-2: Verify the installed GSD config command behavior before changing agent skill lists, preserving every existing entry.
- Separately, the JavaScript ambiguous import regression is corrected alongside these fixes.

The round's skill digest is stale by design until the next judge loop.
