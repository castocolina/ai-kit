<!-- ai-kit:playbook sha256=9cf5ff9d19e22ee863fe43e1dd3fcbac9da318fa4fdd4bc0796f3d70d76b38fb -->
# PR review

Handle review feedback on the current pull request. Reuse the existing
`receiving-code-review` skill before any other review procedure. Do not switch
the review vendor, and do not spawn an extra reviewer unless the brief asks.

1. Load `receiving-code-review` and follow it for the comments in hand. Verify
   a suggestion before applying it. A wrong or unclear note is reported, not
   implemented.
2. Collect the comments with the project's existing client
   (`gh api repos/{owner}/{repo}/pulls/<number>/comments` when `gh` is already
   the client). When that client is missing, stop and name the install step.
   Do not call a second vendor.
3. For each comment record: path, line, the request in one line, and whether
   it is accepted, rejected or needs the owner. Apply accepted notes as one
   logical change with its tests.
4. After the change, re-read the same thread. A new comment restarts at step 1.
   Do not poll a different product.
5. Push the update only through [end-of-unit.md](end-of-unit.md). Any push
   other than that procedure's primary-remote unit push needs owner consent.

Stop when the feedback file is unreadable or the thread is on a repository you
were not asked to change.
