# Container development (__RUNTIME__)

Verified runtime: **__RUNTIME__**. Verified capabilities: __CAPABILITIES__.

Only the capabilities named above were observed. A capability that is not named is
pending: do not run a command for it, and do not invent a substitute. Probes show
that the command exists and advertises the flag; they do not show that a project
build, start or healthcheck succeeded. Regenerate this runbook after the runtime
changes. An unverified runtime has no runbook.

Include `.aikit/container.mk` from the project Makefile. `make setup-docker` runs
`scripts/check-container.py check`, which refuses to proceed when the verified
runtime or a required capability is missing.

When `build` is verified, `make container-build` builds the uniquely named project
recorded in `.aikit/container-run`. When `compose` is verified, `make container-up`
builds first and then starts that project. The flag `--wait` is passed only when
`wait` is verified. When `health` is verified, `make container-health` reads `compose ps`
(JSON array or NDJSON) and accepts a service only when its compose-project label
equals the recorded project and its state is running and healthy.

`make container-logs` and `make container-stop` use the same project name. `make
container-clean` removes only containers whose labels match that project, then
deletes the state file. It never prunes, never removes volumes or images, and
never passes `--remove-orphans`. A symlink state file, a state file whose name
does not match `aikit-` plus 32 hex digits, or a resource with another project's
label is refused.

Existing Compose files and developer edits are never overwritten. Hot reload,
rollback of images, and integration or e2e commands are not part of this runbook:
they stay pending until separately verified. If a command fails, fix the
configuration and retry; the run identifier is kept. Never use a global prune.
