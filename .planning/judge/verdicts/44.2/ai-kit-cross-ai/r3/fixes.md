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
