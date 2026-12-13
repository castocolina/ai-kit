---
name: ai-kit-project-rules
description: "Audit project rules for AGENTS.md, Makefiles, pre-commit, architecture tests, Docker Compose and CI; assess a README or migrate CLAUDE.md. Generate rules, area scaffolding or event playbooks. Fold finished GSD or superpowers plans into feature commits, list unfolded plans or units, or manage recorded stacked-PR units, including restacking stale branches after a hotfix and checkpoint pushes with draft PRs as part of the unit flow. Not for routine branch squashes, standalone PR operations or general code reviews."
---

# Project rules

One skill directory. Resolve the directory that contains this file as `<skill>`. Checks detect and report. Nothing is written until the user authorizes that write.

## Trust gate

Before any command, including audit, checks, remediation, bootstrap and fold, identify any repository-local executable it could run and obtain explicit trust for that execution. Otherwise skip it. The GSD identity probe defaults to skipped; only set `AI_KIT_TRUST_GSD_PROBE=1` after explicit trust. `AI_KIT_SKIP_GSD_PROBE=1` always overrides trust. When skipped, report R18/R19 as unverified. Do not treat permission to inspect or write as trust to execute target code.

## Pick the command

| Ask | Command |
| --- | --- |
| One domain | `python3 <skill>/ai-kit-project-rules.py check <domain> <repo>` |
| Scoped fix | `python3 <skill>/ai-kit-project-rules.py remediate <domain> <repo>` proposes findings; review and authorize edits, then rerun the check. |
| Whole-repo rules, including instructions | `python3 <skill>/ai-kit-project-rules.py audit <repo>` |
| Would Claude files be migrated? | `python3 <skill>/ai-kit-project-rules.py migration <repo>` |
| Migrate them, after a yes | `python3 <skill>/ai-kit-project-rules.py bootstrap --project <repo> --consent` |
| Generate the top-rules block, after a yes | `python3 <skill>/ai-kit-project-rules.py generate --project <repo> --facts '<json>' --consent` |
| Preview that block, writing nothing | `python3 <skill>/ai-kit-project-rules.py generate --project <repo> --facts '<json>' --preview` |
| Did someone edit the generated block? | `python3 <skill>/ai-kit-project-rules.py audit-generated --project <repo>` |
| Area proposals and event playbooks | Follow [area workflow](references/area-workflow.md): preview, obtain authorization, then apply with the approved preview's SHA-256. |
| Fold or unit flow | `python3 <skill>/ai-kit-project-rules.py fold` — full steps, including hook procedures, in [fold procedures](references/fold.md) |

For a single-domain result, open its matching guide for scope, detection limits and delivery: [agents](references/agents.md), [makefile](references/makefile.md), [precommit](references/precommit.md), [arch](references/arch.md), [docker](references/docker.md), or [cicd](references/cicd.md). `check all` is the cross-domain remediate merge; consult the [aggregate guide](references/all.md) for its follow-up. It does not include the agents `links` list.

## From assessment to delivery

1. Run the scoped check or audit; inspect `failed`, `blocked`, `notices`, advisories and applicability limits before describing results. Treat `auto_apply` as a recommendation, not authorization; report whether a change actually ran. Report ordinary findings inline, and leave unavailable evidence pending.
2. For a fix, run the corresponding `remediate` command and review findings against the actual project. Recommend concrete applicable assets: [setup Make fragment](assets/area-setup/setup.mk), [testing guidance](assets/area-testing/README.md), [CI](assets/area-ci/ci.md), [architecture checker](assets/area-ci/check-arch.py), [container guidance](assets/area-container/container.md), or [event playbooks](assets/playbooks/index.md). Assets and generated proposals are starting points, not evidence of a working project.
3. Preview the actual changes, preserve user-owned content and obtain explicit authorization for each write. Use the [area workflow](references/area-workflow.md) for ownership-checked proposals, approved preview hashes and separately authorized hook installation; use [bootstrap](references/bootstrap.md) for instruction migration. For other edits review the diff and apply only approved changes.
4. Rerun affected domain checks and exercise the changed commands, hooks or services in an appropriate trusted environment. Report actual applied, refused and partial results, test failures, and live checks not performed; static checks alone cannot verify runtime behavior.

`audit` runs every domain check, keeps `links`, and records whether `README.md` exists, has a title, and which `##` headings it has. An `unreadable` README status means reading or UTF-8 decoding failed; leave README quality unchecked. **Gotcha:** inspect `failed` before interpreting counts; if the agents domain failed, report links as unchecked, not clean. Score a readable README with [the assessment checklist](references/assessment.md); use [the assessment record](assets/assessment-base.md) for a structured assessment or weak-mode README record. Do not treat a heading list as a quality verdict.

`migration` only lists `CLAUDE.md`, `.claude/CLAUDE.md`, and `CLAUDE.local.md`. Bootstrap writes only with `--consent`. It never reads or writes `~/.claude`. The committed block ends with `@AGENTS.local.md`. Claude following that line is **unverified**. A missing `AGENTS.local.md` is not a failure. A Claude file that comes back is critical. Hosts other than opencode are recorded unwired and unverified. Details: [bootstrap](references/bootstrap.md).

## Modes

Use `audit` for an ordinary whole-repo assessment. Select a mode only for its stated purpose.

`python3 <skill>/ai-kit-project-rules.py mode <mode> <repo> [--mutate] [--assign domain=path]...`

Example: `python3 <skill>/ai-kit-project-rules.py mode delegated <repo> --mutate --assign agents=agents-report.json --assign makefile=makefile-report.json`

| Mode | What it does |
| --- | --- |
| `strong` | Runs the audit. With `--mutate`, returns structured remediation proposals for each domain and writes the `instruction-files` runbook only if absent or unedited. Only actual changes are reported as applied; review and authorize other proposals separately. |
| `delegated` | Read-only parallel assessment. With `--mutate`, accepts one output path per domain and rejects shared paths, repeated domains, existing explicit destinations, and a user-edited runbook. This entry records the paths; it does not write them. |
| `serial` | Same audit, one domain at a time. Also the fallback when a thread pool cannot start. Read-only. |
| `weak` | Same audit, plus one template per domain. Every judgement line starts with `pending:`. Templates are not decisions. |

Without `--mutate`, strong and delegated refuse to write. Serial never writes. Weak never writes.

For authorized native host delegation, read [Host delegation](references/all.md#host-delegation).

Assignments are repo-relative `--assign domain=path` pairs, one per domain; repeated domains or overlapping resolved paths are refused. No subagents are launched by this CLI. Run user-selected `weak` mode even without subagents; its templates remain pending. Use `serial` when requested or as the fallback for delegated work when subagents are unavailable. Assessment itself does not edit the target.

## Fold

Capability id remains `ai-kit-commit-fold`. Entry is `python3 <skill>/ai-kit-project-rules.py fold` (`status`, `gsd`, `superpowers`, `start`, `checkpoint`, `ready`, and the rest in [fold procedures](references/fold.md)). The procedures retain script paths where hooks need them. Use the tool rather than editing history by hand: it creates a backup tag and verifies the pre-swap tree.

## Generated rules

`generate` proposes a hash-marked block in `AGENTS.md`, appended to handwritten text or inserted before `@AGENTS.local.md`. `--facts` is JSON with `kind` (`multi-user`, `single-user`, or anything else, which stays pending), `language` (defaults to English), `gsd` (true only for a confirmed GSD project) and `tools`. `--preview` prints the proposed file without writing; without `--consent` the command refuses to write. An unchanged owned block is left unchanged; an edited block, duplicate marker, missing `AGENTS.md` or symlinked target is not overwritten. Check the returned status: an edited block reports `conflict`, which can still exit successfully. The block's sentences come from [the policy source](assets/generated-rules.md).

For confirmed GSD projects, `--preview` also shows the fold ADR; preview and review both files before applying. Check `adr.status`: when it is `drift`, `adr.text` is only a candidate, the existing owner-edited ADR stays in place, and publication of its `AGENTS.md` link is refused. Report that refusal. With `--consent`, eligible files are published without installing the capability.

With `--consent`, the command also attempts to write `docs/run-book/vertical-slices.md` and `docs/run-book/decisions.md` through the bootstrap runbook writer, even if the block is refused or in conflict. An edited runbook is kept and reported as drift; an unedited runbook may be rewritten. Inspect output and report actual results rather than assuming an all-or-nothing write. `audit-generated` is read-only. Each finding line starts with its plain title.

`decisions-advisor` is the only advisory entry named by the generated rules. Optional `--advice` supplies a JSON result; the command does not call an advisor. A missing or low-confidence advice object is reported as `verify-and-record` and is not a gate. Do not call a classifier or a retired decision skill from this command.

GSD settings lines appear only when `gsd` is true. A non-GSD project does not get a `.planning` directory from this command.

Area and playbook details, including the supported commands and limits, are in [area workflow](references/area-workflow.md).
