# Fold identity summary

Generated fold todos now use `Fold the plan's commits (ai-kit-project-rules)`; legacy actionable plan markers remain compatible, while generic mentions and fenced examples are near misses. The generated return rail retains its 200-character cap.

Judge 54.9 used native `gpt-6.2-sol` medium: A, 94.4%. Two judges were suggested, but only one was available. It evaluated the initial identity draft before later line wrapping and fixes; its digest is stale by design, and the grade does not cover later changes. Medium D7-1's eval gap was addressed. High D8-1 protects restart dispatch and report evidence; high D8-2 restores and validates the saved injection on same-task restarts, as detailed in `fixes.md`.

Scratch verification: 406 focused identity tests across six modules; 28 additional D7 fold and shape tests; restart fixes verified with 221 existing Superpowers tests and five new tests. No live dispatch occurred.

A concurrent patch adds explicit Ponytail to Step 3 and shared implementer guidance. Future single-skill consolidation remains separately tracked in the recovery goal; this is not milestone completion.
