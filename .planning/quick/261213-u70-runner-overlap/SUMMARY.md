# Runner overlap summary

The generated runner test now uses a start-marker barrier to prove two pool tasks overlap. A serial fixture checks that both finish first. Synthetic CPU checks cover the 40% cap, a 10% share and the single-CPU floor. Runner behavior is unchanged and no gate was weakened.

## Validation

An earlier run under load took 0.863s against a 0.7s timing bound. Five parallel cross-ai shards timed out while suites overlapped and npm orphan processes were present. After orphan cleanup, a targeted rerun passed 5/5 in 42–43s. Sequencing the suites produced a full local `make test` pass: 300/300 modules and 57/57 installer checks. Podman `make e2e-docker` passed all 300 modules, 57 installer checks and lint using the same code with checkout-local GSD core and scripts (`tmp/j67/podman70.log`).

## Scratch replay observation

With installed OpenCode 2.5.1, setting `OPENCODE_CONFIG_CONTENT` to disable `mcp.gsd.enabled` alone left `npm exec gsd-mcp-server --no-prompts` running with standalone. Tool denial also had not prevented startup. In an isolated transport, adding `OPENCODE_DISABLE_PROJECT_CONFIG=1` alongside tool denial and the same disabled MCP showed no npm GSD helper in process samples in the tested run. Independent global Codebase Memory clients could still start in other replay runs and need scoped cleanup. These observations do not prove causation.

Use this mitigation only in isolated eval harnesses. Never disable project policy globally. No user config was changed.
