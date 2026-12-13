# Container setup

# Verified capability

Podman was verified on this machine on 2026-12-13. The Makefile selects Docker if available on `PATH`, otherwise Podman.

`make setup-docker` builds `ai-kit-e2e` from `tests/e2e/docker/Dockerfile`, then checks that the selected engine responds to `info`. `make e2e-docker` uses that same image target, so requesting both performs one build. The image remains the clean-room test harness; this runbook does not start a local development stack.
