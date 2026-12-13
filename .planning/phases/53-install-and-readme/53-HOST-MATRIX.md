# Phase 53 offline host matrix

Tested integrated checkout d7337d5 and its follow-up Pi fix with Node 24.21.0, npm 11.19.0, skills 1.9.0, Pi 1.9.0 and Codex 0.177.4. Each installer case used an isolated HOME, XDG tree, working directory and TMPDIR under the checkout's ignored tmp directory. The fixtures ran inside `unshare -Urn` with a scrubbed process environment and disabled user and system Git configuration. A fixture PATH shim made the preprovisioned package available as `node_modules` in the stage working directory, then ran the installed `npx --offline --no` with the installer arguments. Package execution, staging verification and target publication all used the real implementations.

Run `bash tools/install.sh install --headless --skills all --skill-hosts=<selection> --dry-run` from the checkout, then repeat without `--dry-run`. All 15 standard cases exited 0 for both commands. Before and after dry runs, synthetic tree paths and file bytes matched.

| Selection | Claude-owned copies | Shared copies | Pi-owned copies |
| --- | ---: | ---: | ---: |
| Claude | 17 | 0 | 0 |
| OpenCode, Codex or Cursor individually | 0 | 17 | 0 |
| OpenCode + Codex + Cursor | 0 | 17 | 0 |
| Pi | 0 | 0 | 8 |
| Pi + Claude | 17 | 0 | 8 |
| Pi + each of the seven nonempty subsets of OpenCode, Codex and Cursor | 0 | 17 | 8 |
| All five | 17 | 17 | 8 |

The shared count excludes a foreign sentinel in `$HOME/.agents/skills`. The standard cases started with a custom `PI_CODING_AGENT_DIR` and a synthetic settings file with an unrelated theme and user-owned exclusion. Pi's installed set was `ai-kit-cross-ai`, `ai-kit-project-rules`, `ai-kit-session-wake`, `ai-kit-spec-review`, `ai-kit-spec-review-checklist`, `ai-kit-spec-review-fixer`, `decisions-advisor` and `decisions-classifier`.

## Runtime discovery

- Pi ran `pi --mode rpc --no-session --no-extensions` with `{"type":"get_commands","id":"phase53"}` on stdin. In the Pi-only, Pi + Claude, Pi + any subset of the three shared-root hosts, and all-host fixtures it discovered eight ai-kit skills from the custom Pi directory and the foreign sentinel from the shared root. In the mixed shared-root fixtures with a preexisting Pi settings directory, the installer added 17 exact exclusions while preserving the preexisting exclusion and theme. The Pi documentation describes the shared root and exact exclusion syntax. [Skills](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) [Settings](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/settings.md)
- Codex ran `codex app-server --listen stdio://` in the scratch working directory with a scratch `CODEX_HOME`. Sent `initialize` with `clientInfo` name `phase53` and version `1`, then `initialized`, then `skills/list` with `{"cwds":["<scratch-project>"],"forceReload":true}`. For Codex-only and Pi + Codex it listed 17 ai-kit paths under `$HOME/.agents/skills` and the shared foreign sentinel. For Pi-only it listed the shared foreign sentinel and zero ai-kit skills from the Pi directory. Codex also read the shared ai-kit copies when OpenCode or Cursor was the only selected shared-root host alongside Pi. [Codex skills](https://developers.openai.com/api/reference/cli)
- In Pi + Codex, two independent `phase53-foreign` copies under `$CODEX_HOME/skills` and `$HOME/.agents/skills` both appeared in Codex. A second sentinel under the shared root with a symlink alias in the compatibility root appeared once at its shared path. Calling the read-only `read_skill_duplicates` reader identified both physical paths of the duplicate, omitted the alias and marked its results inferred. The reader also reported the Codex-generated `$CODEX_HOME/skills/.system` container as unknown.

## DIST-06 remains blocked

A fresh explicit `PI_CODING_AGENT_DIR` that did not exist exposed an install defect. The installer exited 0 for `--skill-hosts=pi,codex --skills all` and created eight Pi copies without a settings file. Pi discovered the eight local copies and nine additional ai-kit skills from the shared root. The same defect let Pi discover `markdown-to-pdf` when explicitly selected alongside Codex with an empty eligible Pi subset.

After the fix, fresh dry runs previewed the exact exclusions without creating the Pi directory. Both apply and repeat exited 0. The all-skills case wrote 17 exclusions and Pi returned exactly the eight local IDs. The `markdown-to-pdf` case wrote one exclusion and Pi returned zero skill IDs. A Codex-only `markdown-to-pdf` control created no Pi directory and Pi returned that shared ID.

The focused distribution and configuration doctor modules passed 28 and 90 tests, respectively. Regression tests forced a ledger failure after writing fresh Pi settings and verified rollback of those settings, published copies and newly created directories.

With Pi omitted entirely, the Codex-only fixture left Pi settings unchanged and Pi discovered all 17 shared ai-kit skills plus the foreign sentinel. Host selection alone does not enforce Pi discovery isolation in that case. The full discovery matrix is still open for Claude, OpenCode and Cursor runtimes. The checks used synthetic configuration and offline local transport. Public transport and owner-attended rollout are outside this evidence.
