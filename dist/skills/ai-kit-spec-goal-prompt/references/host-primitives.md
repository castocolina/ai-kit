# Host primitives

What each primitive label means, and what is known about each supported host.

Load when: before relaying any primitive label from the detect output (SKILL.md §2), or when the
user asks which host can run a goal, a loop or a schedule.

## The two labels

Every primitive row in detect's `primitives` carries two labels.

- `availability`:
  - `available`: the current host meets the row's version floor, or a tool row's name was in the
    `--tools` list. Only the current host can produce `available`. For native `/goal` on Claude
    or Codex, an explicit `--confirm-native-goal` attests current-workspace availability; version
    and a bare command name alone are not proof.
  - `not seen`: a tool row whose name was not in `--tools`. It means "this session did not see
    it", never "absent".
  - `absent`: only on the `none` row, when `--help` was read and shows no goal, loop, schedule or
    cron keyword.
  - `unverified`: everything else: a non-current host, a version below the floor, a failed probe,
    or a missing sibling CLI.
- `usage_source`: where the usage claim comes from.
  - `official docs`: Claude Code's goal page (https://code.claude.com/docs/en/goal) and
    scheduled-task page (https://code.claude.com/docs/en/scheduled-tasks), both checked 2026-11-30.
  - `live`: observed by a probe (a `--help` grep, or a spike run).
  - `binary strings`: strings found in an installed binary; the syntax is reverse-engineered.
  - `session list`: the exact command name was supplied from the current session's list.
  - `unverified`: no source.

Rule: `not seen`, `absent` and `unverified` are not available. Relay them with their label.

## Hosts

Detect's target is one of `claude`, `codex`, `opencode`, `pi`, `cursor`. Facts per host:

- `claude`: the vendor introduced `/goal` in Claude Code 2.1.139: the changelog entry "Added
  `/goal` command" sits under `## 2.1.139` in
  https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (checked 2026-11-30). That is
  the introduction version, not the matrix's `version_floor` (`matrix --json`). Meeting that floor
  makes `/goal` a candidate only: detect labels workspace availability `unverified`. The vendor's
  [requirements](https://code.claude.com/docs/en/goal#requirements) say workspace hook trust is
  required and effective `disableAllHooks` or managed `allowManagedHooksOnly` prevents `/goal`.
  Confirm the exact native command is enabled and usable in the current workspace before passing
  `--confirm-native-goal`; the script does not read host configuration or independently verify the
  attestation. Otherwise the saved example is not runnable and a surviving fallback is provided.
  An earlier research run found the `/goal`, `/loop`, `CronCreate`, `ScheduleWakeup` and
  `RemoteTrigger` strings in one installed binary (binary strings; version and date not recorded).
  The matrix tool rows are `CronCreate one-shot`, `CronCreate recurring` and `ScheduleWakeup`:
  `available` only when their names are in `--tools`, else `not seen`. `Monitor`, `RemoteTrigger`
  and `PushNotification` get no row; naming them only keeps them out of `unrecognized_tools`.
  `/loop` is a bundled skill (the
  scheduled-task page calls it one) and its row carries no version floor, so it reads `unverified`.
- `codex`: `/goal [<objective>|clear|edit|pause|resume]`, from the CLI source's usage string (URL
  and date in [evidence](evidence.md)); detect's row still names its older source, `usage_source`
  `binary strings`, which lags this reference. An earlier research run's `codex features list` printed
  `goals stable true` (version and date not recorded); that says nothing about the user's install,
  so check it there. Detect labels codex rows `unverified` whenever codex is not the current host.
  No schedule or loop keyword was found in its help.
- `opencode`: research read `opencode --help` and `opencode run --help`; neither carries a goal,
  loop, schedule, cron or ralph keyword (live). Its published API does list an experimental
  automation endpoint that runs a prompt at a time, on an interval or on a cron (URL and date in
  [evidence](evidence.md)); detect's matrix has no row for it, so it is never labelled `available`.
  A scheduling tool the session lists is current evidence. Community wrappers are unchecked.
- `pi`: `pi --help` carries no such keyword (live). Third-party schedulers are
  unchecked.
- `cursor`: detect maps this target to the `agent` binary (`HOST_BINARY`). Research probed
  `cursor-agent --help` and found no such keyword (live). Its name differs from
  the binary name, so check the binary name before you cite it.

A non-current target host is `unverified` in every row, and so is its `/gsd-autonomous` command:
detect labels that strategy `unverified` and adds a plain block for the same wake row (see the strategy
matrix). That is a rule of the detect code, not a finding about the host.

## How `--tools` is built

Pass the names of the tools you can see in your own tool list, plus each tool name one `ToolSearch`
keyword query (`cron schedule wakeup loop`) returns, exactly as shown, when your host has
`ToolSearch` (Claude Code's tool name; other hosts may have none). Pass only names you saw. A name the matrix does not know is listed in `unrecognized_tools`; a known name you did not
pass reads `not seen`.

## Survival flags

The matrix rows carry `survives_stall`, `survives_process_death` and `survives_reboot`. They are
data from the session-wake matrix. This skill does not re-measure them on a host.

## Unverified

- Every non-current host's rows: `unverified` by rule, with no live check of that host here.
- Community wrappers for opencode, pi and cursor: not checked.
- The survival flags of each row: taken from data, not measured per host.
