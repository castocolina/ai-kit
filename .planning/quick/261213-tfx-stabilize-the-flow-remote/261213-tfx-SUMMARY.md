# Stabilize the flow remote

- Commit `2a4b9ed` disables receive-side automatic maintenance on the bare fixture remote.
- The initial host `make test` failed in `test_flow_contract` `TestContractEdges.setUp` while copying missing `remote.git/objects/maintenance.lock`. With Git 2.56.0, `GIT_TRACE` showed the receiver unsets `GIT_CONFIG_COUNT` and invokes detached maintenance; no maintenance followed with bare `receive.autogc=false`.
- Five fixture consumers passed 142 tests; staged checks passed 257 modules.
- Quick task complete. See the [tc7 summary](../261213-tc7-align-review-and-fix-reports-with-caller/261213-tc7-SUMMARY.md) for common release results.
