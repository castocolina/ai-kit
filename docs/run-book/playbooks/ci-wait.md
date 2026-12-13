<!-- ai-kit:playbook sha256=52a04de14ebd5c5985d4ee57d0b922b4be376102ecb9e1da3de4cb66ac97cd93 -->
# CI wait

Wait for the pull request's own checks. Do not switch CI vendor, and do not
start a second status client while the first one works.

1. Prefer the existing verifier. In a GSD checkout that is
   `gsd-tools query verification.status <phase-dir>`. Record its raw status.
   When `gsd-tools` is missing, say so in one line and name `make setup-dev`
   as the install step. Do not install it.
2. When no verifier applies, use the host's existing read-only status command
   for the pull request already under review (`gh pr checks <number>` when
   `gh` is the project's client). Do not create a new client or call a
   different vendor because the first one failed.
3. Poll that same command. Wait 30 seconds between polls, and stop after 6
   polls (about 3 minutes) unless the owner sets a longer bound. Print one
   status line per poll: check name, state, and the URL the command returned.
4. A failed check stops the wait. Report the check name, the log URL and the
   first failing line. Do not rerun the whole suite from this procedure. Fix
   the cause, then push only through [end-of-unit.md](end-of-unit.md), which
   keeps the owner's push consent.
5. Pending at the bound is unresolved, not a pass. Report the last status and
   the command to run next. Do not mark verification passed.

Never invent a green result from a timeout, an empty body or a command that
could not run.
