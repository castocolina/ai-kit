---
name: ai-kit-project-rules
description: "Audit project rules for AGENTS.md, Makefiles, pre-commit, architecture tests, Docker Compose and CI; assess a README or migrate CLAUDE.md. Fold finished GSD or superpowers plans into feature commits, list unfolded plans or units, or manage recorded stacked-PR units. Not for routine branch squashes, standalone PR operations or general code reviews."
---

# Project rules

One skill directory. Resolve the directory that contains this file as `<skill>`. Checks detect and report. Nothing is written until the user authorizes that write.

## Trust gate

Before any command, including audit, checks, remediation, bootstrap and fold, identify any repository-local executable it could run and obtain explicit trust for that execution. Otherwise skip it. The GSD identity probe defaults to skipped; only set `AI_KIT_TRUST_GSD_PROBE=1` after explicit trust. `AI_KIT_SKIP_GSD_PROBE=1` always overrides trust. When skipped, report R18/R19 as unverified. Do not treat permission to inspect or write as trust to execute target code.

## Pick the command

| Ask | Command |
| --- | --- |
| One domain | `python3 <skill>/ai-kit-project-rules.py check <domain> <repo>` |
| Scoped fix | Run `remediate <domain> <repo>`, consult its guide below, apply only approved findings, then rerun that domain's check. |
| Whole-repo rules, including instructions | `python3 <skill>/ai-kit-project-rules.py audit <repo>` |
| Would Claude files be migrated? | `python3 <skill>/ai-kit-project-rules.py migration <repo>` |
| Migrate them, after a yes | `python3 <skill>/scripts/bootstrap.py --project <repo> --consent` |
| Fold or unit flow | `python3 <skill>/scripts/fold.py` — full steps in [fold procedures](references/fold.md) |

For a single-domain result, open only its matching guide when applicability, schema or remediation needs clarification: [agents](references/agents.md), [makefile](references/makefile.md), [precommit](references/precommit.md), [arch](references/arch.md), [docker](references/docker.md), or [cicd](references/cicd.md). `check all` is the cross-domain remediate merge; consult the [aggregate guide](references/all.md) for its follow-up. It does not include the agents `links` list.

`audit` runs every domain check, keeps `links`, and records whether `README.md` exists, has a title, and which `##` headings it has. **Gotcha:** inspect `failed` before interpreting counts; if the agents domain failed, report links as unchecked, not clean. Score the README with [the assessment checklist](references/assessment.md); use [the assessment record](assets/assessment-base.md) for a structured assessment or weak-mode README record. Do not treat a heading list as a quality verdict.

`migration` only lists `CLAUDE.md`, `.claude/CLAUDE.md`, and `CLAUDE.local.md`. Bootstrap writes only with `--consent`. It never reads or writes `~/.claude`. The committed block ends with `@AGENTS.local.md`. Claude following that line is **unverified**. A missing `AGENTS.local.md` is not a failure. A Claude file that comes back is critical. Hosts other than opencode are recorded unwired and unverified. Details: [bootstrap](references/bootstrap.md).

## Modes

Use `audit` for an ordinary whole-repo assessment. Select a mode only for its stated purpose.

`python3 <skill>/ai-kit-project-rules.py mode <mode> <repo> [--mutate] [--assign domain=path ...]`

| Mode | What it does |
| --- | --- |
| `strong` | Runs the audit. With `--mutate`, returns structured remediation proposals for each domain and writes the `instruction-files` runbook only if absent or unedited. Only actual changes are reported as applied; review and authorize other proposals separately. |
| `delegated` | Read-only parallel assessment. With `--mutate`, accepts one output path per domain and rejects shared paths, repeated domains, existing explicit destinations, and a user-edited runbook. This entry records the paths; it does not write them. |
| `serial` | Same audit, one domain at a time. Also the fallback when a thread pool cannot start. Read-only. |
| `weak` | Same audit, plus one template per domain. Every judgement line starts with `pending:`. Templates are not decisions. |

Without `--mutate`, strong and delegated refuse to write. Serial never writes. Weak never writes.

Assignments are repo-relative `--assign domain=path` pairs, one per domain; repeated domains or overlapping resolved paths are refused. No subagents are launched by this CLI. Run user-selected `weak` mode even without subagents; its templates remain pending. Use `serial` when requested or as the fallback for delegated work when subagents are unavailable. If the thread pool fails, the audit falls back to serial dispatch internally. Assessment itself does not edit the target.

## Fold

Capability id remains `ai-kit-commit-fold`. Entry is `python3 <skill>/scripts/fold.py` (`status`, `gsd`, `superpowers`, `start`, `checkpoint`, `ready`, and the rest in [fold procedures](references/fold.md)). Use the tool rather than editing history by hand: it creates a backup tag and verifies the pre-swap tree.

## Not this skill's later phases

No generated top-rules block, never-list, stack runbook, or event playbook. `RUNBOOK_TOPICS` is `instruction-files` only.
