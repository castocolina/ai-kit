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

## Recovery evidence — 2026-12-13

The recovery probes used Codex `0.154.0`, Pi `1.9.0`, OpenCode `2.5.1` and Claude Code `2.1.334`; Cursor's version was unavailable. They requested `ai-kit-project-rules`, `ai-kit-session-wake`, `ai-kit-spec-goal-prompt`, `decisions-advisor` and `decisions-classifier`.

- **Installer and installed-copy discovery:** In an isolated HOME and network namespace, with cached `skills@1.9.0` and `npx --offline --no`, run `bash tools/install.sh install --headless --skills ai-kit-project-rules,ai-kit-session-wake,ai-kit-spec-goal-prompt,decisions-advisor,decisions-classifier --skill-hosts=claude,codex,opencode,pi,cursor --dry-run`, then twice without `--dry-run`. All exited 0; the dry run left the HOME tree unchanged. The Claude and shared roots contained all five; Pi contained the four eligible skills, excluding `ai-kit-spec-goal-prompt`. The checked retired project-rules skill files and legacy prompt filenames were absent.
- **Codex and Pi listings after installation:** In the same fixture, query `codex app-server --listen stdio://` with `initialize`, `initialized` and `skills/list` with `forceReload: true`; query `pi --mode rpc --offline --no-session --no-extensions --no-mcp` with `get_commands`. Codex returned all five requested names; Pi returned the four eligible names, so the fifth requested name was missing by design, not a failed eligible-skill discovery. Neither listing contained duplicate names or the checked retired `ai-kit-project-rules-*` names.
- **Claude explicit dist-only probe:** Separately copy the five `dist/skills` directories into a disposable Claude skill root, isolate it with bubblewrap, and send an `initialize` control request to `claude --print --verbose --input-format stream-json --output-format stream-json --setting-sources user --strict-mcp-config`. Its command listing contained all five, no unexpected `ai-kit-` or `decisions-` names, and none of the checked retired names. The comparison used a set, so it does not establish whether duplicates were present. This did not test Claude discovery of the installer output.
- **OpenCode explicit dist-only probe:** Separately copy the five `dist/skills` directories into a disposable shared skill root, start `opencode serve` in an isolated network namespace with an authenticated loopback listener, and query its OpenAPI-documented `GET /api/skill` route for the scratch working directory. All five appeared once among eight named entries; no names were duplicated and no retired `ai-kit-project-rules-*` names appeared. This did not test OpenCode discovery of the installer output.

These are local listings, not model invocations. They do not confirm Cursor runtime discovery, public transport or owner-attended rollout; the original full-matrix limitation remains.

## Installed-output Claude and OpenCode listings — 2026-12-13

A fresh disposable home was populated by the actual `tools/install.sh` setup with the five requested skills and `--skill-hosts=claude,opencode`, using cached `skills@1.9.0` through the discovery probe's offline npx shim. Dry run, install and repeat each exited 0; dry run left the home unchanged. The installer also installed three dependency skills: `ai-kit-spec-review`, `ai-kit-spec-review-checklist` and `ai-kit-spec-review-fixer`.

The installer and host processes ran in a network namespace with only private loopback enabled. Claude ran in an additional isolated sandbox; OpenCode used its authenticated local API. Neither received credentials or a model request. Both listed each of the eight installed ai-kit/decisions names exactly once, including each of the five requested names. Claude Code 2.1.334 returned 52 named commands, all unique; OpenCode returned 11 named skills, all unique. The three other OpenCode names were `Browser`, `OpenCode` and `Report`.

None of these checked retired names appeared in either listing: `ai-kit-commit-fold`, `ai-kit-agents-md`, `ai-kit-makefile`, `ai-kit-pre-commit`, `ai-kit-architecture`, `ai-kit-docker`, `ai-kit-ci`, `decisions-choice`, `decisions-noul`, `decisions-score`, or `ai-kit-project-rules-` followed by `agents`, `makefile`, `precommit`, `arch`, `docker`, `cicd` or `all`. No names with the `ai-kit-project-rules-` prefix appeared in OpenCode. Processes were reaped and the disposable directory was removed.

This verifies only these two local listings against installer output; Cursor discovery, public transport and owner-attended rollout remain unverified.
