# Loop 44.2 round 3 fixes: ai-kit-cross-ai

Round 3 ended below A (referee-one B 89.6 with 3 high; native A 96.8 with 0 high). It is the cap
(D-03), so the round is recorded as it stands and goes to the owner. Its 3 high findings, counted
across both judges, are fixed here with no further round (AGENTS.md: 3 or fewer are fixed in the
skill's own files); the skill's digest is stale by design until its next loop. Medium and low findings
stay open (owner item, 44.2-08-SUMMARY.md). SKILL.md body words: 6218 before and after (the new text
is paid for by shorter restatements in sections 2, 6 and 7).

- opencode:router-env/my-referee-one D8-1 (high, SKILL.md:129): the launch block, in SKILL.md and both
  copies in references/launch-and-wait.md, now stops on a failed `mktemp -d` or `launch.txt` write
  (`|| exit 1`) and records the runner's exit through `rc=0; node ... || rc=$?; echo "$rc" >
  "$L/lane.rc"`, which errexit never skips. Section 2's prose says so.
- opencode:router-env/my-referee-one D8-2 (high, SKILL.md:365): section 7 says that under GSD the wake
  only answers retry at GSD's pending prompt and never runs the runner itself (GSD's retry relaunches
  the plan); a wake that cannot reach the prompt hands off to the owner. Section 6's re-invoke
  sentence points to section 7 for GSD.
- opencode:router-env/my-referee-one D8-3 (high, references/launch-and-wait.md:84): the opencode, pi
  and no-background-primitive sections say print-and-stop is the default and defer to SKILL.md
  section 6 for its one exception, an owner-authorized scheduler (one fire no earlier than the due
  time, a cancel by job id); completion notices stay a separate feature.

Pinned in `tests/test_cross_ai_skill_text.py`: `LaunchBlock` runs the block under `bash` with and
without `set -e` against a fake `node` that exits 75 (lane.rc holds 75) and a fake `mktemp` whose
directory does not exist (the runner never starts); the three copies must agree;
`test_no_host_section_forbids_the_owner_authorized_scheduler`; section 7's relaunch owner in
`test_upstream_is_data_and_gsd_never_gets_skip`. Fix commit: the commit that adds this file.

## Post-record commits

Every commit that touched `skills/ai-kit-cross-ai/` after the commit this round judged (8e4d733), named for the judged-digest check (closing fix, 2026-12-02):

- 5515b5b: D8-1, D8-2 and D8-3 above (the commit that added this file).
- In this commit: the no-write review stop explicitly tells the owner that the review role and
  post-run tree check do not prevent writes, and asks for an approved sandbox. The digest is stale
  by design until the next loop.
- In this commit: the word-cap cut of SKILL.md dropped operational detail. The new guidance stays
  (no-write disclosure; `id_carries` at the effort flag and in the reason row; herdr argv, exit
  code and the one-off `--host` flag; the GSD partial stop; a bare 75 is never retry). Restored,
  linked from the decision that uses it:
  - `references/subprocess-quota-policy.md`, Hard tier: the cycle state path
    `${XDG_STATE_HOME:-~/.local/state}/ai-kit/spec/cycles/<root-hash>/<cli>-<router|other>-<model-hash>.json`,
    with `<root-hash>` the first 16 hex characters of the SHA-256 of the working directory's real
    path, `<router|other>` the route kind and `<model-hash>` the same of the model id (from
    `cycleFilePath` in the runner template). SKILL.md section 6 points there for the refusal and
    the handoff, and again says the `cross-ai: state` line prints when a run first touches the file.
  - `references/launch-and-wait.md`, Writes the runner makes: the review git tree check finds
    checkout changes only after the call, neither prevents them nor sees paths outside the checkout
    (`git add -A` and `git ls-files` of that work tree; `tree=clean` and `tree=unknown`). SKILL.md
    section 2 links it beside the runner's own writes.
  - `references/setting-reasons.md`, Model preflight: the runner owns the model id (a caller passes
    it as given; only the owner changes it, an `id_carries` suffix included) and the `bad_model`
    limits (missing id only; a variant suffix is never validated; a failed or absent listing is not
    preflighted; settings lines print first, so exit 69 can follow with no model call). SKILL.md
    Settings report links it.
  - SKILL.md Evidence and section 6: the scheduled-tasks quotes, including Limitations ("Tasks only
    fire while Claude Code is running and idle"; a busy session runs a due task when the turn ends),
    the `:00`/`:30` early-fire rule, the `next run` confirmation, and the gsd-core
    `CROSS_AI_TIMEOUT=$(... || echo "300")` quote. `--timeout` can only lower the inner deadline,
    never raise it. Digest stale by design until the next loop.
