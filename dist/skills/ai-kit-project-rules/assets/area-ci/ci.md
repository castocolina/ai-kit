# CI and architecture

Jobs run the project's make targets in this order: `make validate`, then `make test`
(which includes `arch-test`), then image build and deploy only when the repository
already has those targets. Foreign jobs, secrets and deploy steps stay as written.

A new external action is not added until its immutable revision is verified. Until
then the checkout action is pending.

`make test` runs `arch-test`, which parses project Python with `ast` and fails when
one project module imports another. It does not import the modules it checks.
Integration and end-to-end tests stay the project's own suites; run them through
`make test` after `arch-test`. The generated files are owned only while their
managed header still matches. Prerequisites: a root Makefile that includes
`.aikit/ci.mk`, and Python on `PATH` for the local checks.
