---
status: in_progress
---

# Quick plan: Correct structural rewrite previews and bounded advice

## Goal

Correct preview output and improve bounded shell-command advice without changing the source being previewed or flagging positional arguments and arguments after `--` as options.

## Tasks

1. **Fix quoted Bash previews.** Locate the structural rewrite preview and its ast-grep rules. Reproduce with installed ast-grep 0.51.1: a quoted Bash expression is captured with its quotes, which the current `printf` replacement doubles. Change the preview replacement to preserve exactly the intended quoting; do not modify the input source. Add focused regression tests for quoted and unquoted expressions and verify the preview's exact output.
2. **Improve bounded advice.** Inspect the existing advice scanner and extend it to recognize multiline heredoc openers, comments, clustered `sh`/`python` flags, and `node --eval=...`. Respect command and option boundaries: do not treat positional arguments or anything after `--` as flags; avoid interpreting comments or heredoc bodies as executable options. Add focused positive and negative regression tests, including each boundary.
3. **Verify and document.** Run the focused tests and check previews for all five supported languages with the installed ast-grep, using owned scratch files and checking both expected preview output and unchanged source. Clean up scratch files on every exit path. Update affected documentation and run the applicable release checks; report the ast-grep version, commands, results, and any blocked checks.

## Acceptance

- Quoted Bash captures are not double-quoted in the preview, and source files remain unchanged.
- The requested advice cases are recognized without positional or post-`--` false positives.
- Focused regressions and the five-language installed-tool preview check pass; documentation and release checks reflect the change.
