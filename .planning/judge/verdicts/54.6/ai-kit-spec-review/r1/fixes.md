# Round 1 high-severity fixes

Subject: Make resumed review attempts single-use and handle dropped lanes

- D8-1: Each pending attempt has a unique pointer, immutable attempt-specific argv and a persistent atomic claim. The helper verifies the trusted private run, pointer identity, current attempt, due time and live hinted exit before claiming. The agent compares argv with the trusted original and resolves the helper from the loaded skill.
- D8-2: Require reports only for dispatched lanes and account for a dropped native lane in the partial merge.

The round's skill digest is stale by design until the next judge loop.
