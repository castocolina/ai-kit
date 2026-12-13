# FEAT-03 isolated Herdr integration experiment

## Result

Both installed local runtimes completed the harmless prompt `Say hello briefly.` in disposable Herdr panes using a synthetic loopback streaming provider. The provider supplied the response; this is not evidence of real-model reasoning or a real external provider.

- Pi 1.9.0: Herdr `agent start` exited 0 and reported `idle` / `interactive_ready`. `agent prompt --wait` exited 0, returned `idle` with `completion_seq: 3`, and the agent output contained the fixture-generated completion marker.
- OpenCode 2.5.1: Herdr `agent start` with `--standalone` exited 0 and reported `idle` / `interactive_ready`. `agent prompt --wait` exited 0, returned `done` with `completion_seq: 6`, and the agent output contained the same marker.
- The marker was not in the prompt. The fixture recorded streaming chat-completion requests for model `fixture` and delayed its response by three seconds so Herdr could observe working state.

## Isolation and cleanup

Bubblewrap used private PID and network namespaces, a temporary home and temporary directory, a cleared environment, and an isolated named Herdr server. Only the scratch directory was writable; installed executables and the Pi distribution were mounted read-only. A namespace probe showed only loopback and successfully bound a local listener. No inherited Herdr socket or user config was mounted. The server stop returned exit 0; bubblewrap exited, and a host process search found no named server or fixture scripts. The temporary home and provider configs were destroyed with the namespace.

## Observations and limits

An initial immediate fixture response produced the marker in Pi but Herdr returned `agent_prompt_stalled`: it did not observe a working state within five seconds. The successful run used the three-second fixture delay; it does not prove Herdr can observe arbitrarily fast turns. This immediate-turn diagnostic is not proof of a Codex goal stall.

An initial OpenCode start with `--model` failed because this installed version rejects that top-level flag; startup timed out. The successful attempt configured the synthetic model in the temporary home and used `--standalone`.

An earlier Pi startup, before exposing the already-installed `fd` and `rg` binaries read-only in the sandbox, attempted to download them and reported DNS failures. The network namespace had only loopback, so those attempts could not reach an external endpoint. The successful run exposed the installed tools and showed no such warnings.

No broad tests or commits were run for this experiment. It does not establish behavior with live credentials, real providers, real network access, existing user sessions or real-model tasks.
