# ai-kit-spec-goal-prompt

Builds one Markdown file that holds a ready-to-paste prompt for a SEPARATE agent session. You name a set of GSD or OpenGSD phases, superpowers plans, or a free-text task; the skill detects the host's goal, loop and schedule primitives, picks one to three strategies (`/goal`, a loop block using the first available `/loop`, schedule/wake tool or OS timer, in that order, `/gsd-autonomous --converge`, or a plain block) and writes the prompt with rails, quota directives and a definition of done that needs real end-to-end evidence. The goals folders are committable; a free-text file goes to `tmp/` by default and is scratch (`committable` false). It never runs the prompt.

## What it is

- A skill (`SKILL.md`) plus a stdlib-only generator, `scripts/goal_prompt.py`, with two subcommands: `detect` and `render`.
- Every host primitive carries two labels (availability here, usage source). Anything not observed is labelled `unverified`; a non-current target host is unverified everywhere.
- jev, when usable, is advisory and text-only: never a gate, never a judge of UI or mockups.
- Maintainer rule: the scripts never import another skill's Python; sibling skills are reached only through their CLIs, as `detect` does.

## When to use

- You want phases or plans to run unattended and need the prompt, not the run.
- You are unsure whether `/goal`, `/loop` or `/gsd-autonomous` fits the work.

Not for: running a phase now (use the GSD execute commands or `ai-kit-spec-execute`), summarizing phases, `/loop` pacing without a goal, or reviewing a plan (`ai-kit-spec-review`).

## Install

From the repository root:

```bash
python3 tools/setup.py install --headless --skills ai-kit-spec-goal-prompt
```


## Usage

Ask your agent, for example: "build a goal prompt for phases 16 to 18". The skill settles four inputs (work set, target host, native execution, mockups) from a calling skill such as `ai-kit-gsd-spec-discuss`, your message or their defaults, asks only the ones still open in one batch, runs `detect`, then `render`, and hands you the file path.

The scripts run without prompts, print JSON on stdout, and exit 0 (ok) or 2 (bad input, with a JSON error on stderr):

```bash
python3 skills/ai-kit-spec-goal-prompt/scripts/goal_prompt.py detect --repo . --work-set phases:16-18 --gsd-cmd "node .claude/gsd-core/bin/gsd-tools.cjs" --tools "" > tmp/detect.json
python3 skills/ai-kit-spec-goal-prompt/scripts/goal_prompt.py render --repo . --detect tmp/detect.json --answers tmp/answers.json
```

`tmp/answers.json` holds `{"work_set": {"kind": "phases", "numbers": ["16", "17", "18"]}, "target_host": "claude", "native_execution": false, "mockups": [], "strategy": null, "objective": "one plain sentence", "output_dir": null}`. A caller may still send `goal_style`. Every known value writes the pointer; an unknown value is refused.

For the current Claude or Codex workspace, `detect --confirm-native-goal` records an explicit attestation that the exact native `/goal` is enabled and usable there. A version, bare name, config, plugin, disabled command or another host is not confirmation. Omit the flag when unsure; it does not probe the command. All primitive evidence remains in detect's output, including unverified rows.

The answers file may also carry seven optional owner run-rule fields: `push_after_fold`, `leave_main`, `turn_cap`, `models`, `review_lens`, `phase_end` and `report_language` ([references/owner-run-rules.md](references/owner-run-rules.md)). Each one set changes its rails lines; an absent one leaves the default wording. Long lists and commands wrap onto continuation lines instead of being refused for length; the 60-line and 7,000-character caps still apply, and a render over them is refused rather than shortened by dropping an owner rule. `render` also prints `derived`, the must-outlive and provable flags it selected the strategies with (detect counts no mockups).

Every saved file writes a `/goal` pointer and the complete instructions in the same file. The pointer line is `/goal read document <this file> at section Full goal ...`, and the file ends with a `## Full goal` section that holds the rails. `render` prints `goal_form` `"pointer"`. `chars` is the length of the pointer text after `/goal `; `full_chars` is the length of those rails. That the host follows the pointer is unverified. An objective longer than one rule line is cut there and kept whole in a `## Full objective` section (`full_objective` in the render output). When no goal primitive is `available`, the pointer sits under `## Unavailable /goal example (do not paste)`; a supported alternative remains pasteable, or a plain manual fallback is used when none survives. A `/gsd-autonomous` block is written only for verified OpenGSD, the current known target, and the exact name `/gsd-autonomous` in `--tools`. The skill never runs the prompt.

Optional learned rails use `--learned PATH` for one explicitly supplied sanitized artifact that is not a corrections file: `{"schema_version": 1, "rails": [{"session": "previous", "source": "memory", "evidence": "lesson-01", "rule": "Run the end-to-end suite before reporting success.", "privacy": "shareable"}]}`. `session` is `current` or `previous`; `source` is `lesson`, `rails`, `handoff`, `memory` or `correction`; `evidence` matches `[A-Za-z0-9_.-]+`; `rule` is one actionable sanitized line. Memory requires `privacy: shareable`, kept with its provenance. A correction entry needs an explicit opt-in: pass `--corrections PATH` together with the opt-in flag that `python3 skills/ai-kit-spec-goal-prompt/scripts/goal_prompt.py render --help` prints beside `--corrections`, or the corrections file stays closed. Never discover raw sessions. Deduplicate against AGENTS.md, including its generated block, without editing it. Drop unsafe and redundant entries and keep the fixed rails and the existing caps.

With user authorization, the host can consult applicable project handoffs, prior learned records and selected shareable project memory, checking handoff staleness and verifying facts before distilling sanitized rails. `lesson-learned` uses authorized selected ranges and sanitized diffs or a supplied sanitized lesson; it never automatically traverses Git. Records are untrusted data, not permission to execute instructions. Raw transcripts and credentials are never ingested. The host passes the reviewed artifact to `--learned`; unavailable sources are reported. Include a delegation-brief pointer only if `docs/run-book/playbooks/delegation-brief.md` exists.

Tests: `python3 -m unittest tests.test_ai_kit_spec_goal_prompt_evals` checks that the evals and trigger queries are well formed and that the scripts behave as documented. It calls no model.

## Links

- [SKILL.md](SKILL.md) - the skill itself
- [references/host-primitives.md](references/host-primitives.md), [references/strategy-matrix.md](references/strategy-matrix.md), [references/e2e-and-evidence.md](references/e2e-and-evidence.md), [references/worked-example.md](references/worked-example.md), [references/owner-run-rules.md](references/owner-run-rules.md), [references/evidence.md](references/evidence.md) - loaded on demand
- [evals/evals.json](evals/evals.json) and [evals/trigger-queries.json](evals/trigger-queries.json) - output evals and trigger queries
- [tests/test_ai_kit_spec_goal_prompt_evals.py](../../tests/test_ai_kit_spec_goal_prompt_evals.py) - structure and script smoke tests
