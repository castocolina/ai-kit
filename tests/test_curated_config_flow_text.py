"""Doc contract of the curated-config flow: the docs and update step,
the question cascade and the plan header edits."""

import ast
import itertools
import pathlib
import re
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
SKILL_DIR = REPO / "skills" / "ai-kit-gsd-curated-config"
sys.path.insert(0, str(REPO / "skills" / "ai-kit-spec-review"))
sys.path.insert(0, str(SKILL_DIR))

from ai_kit_gsd_curated_config import (
    cascade,
    gsd_docs,
    plan_header,
    recommend,
    roles,
    workflow_defaults,
)

SKILL = SKILL_DIR / "SKILL.md"
REFERENCE = SKILL_DIR / "references" / "docs-and-cascade.md"
CODE = SKILL_DIR / "ai_kit_gsd_curated_config"
STEP0 = "0. **Docs and update check**"
STEP1 = "1. **Inventory**"
STEP2 = "\n2. **Ask the user"
STEP3 = "3. **Review the plan with the user**"
STEP4 = "4. **Dry-run apply**"
STEP6 = "6. **Follow-up approval.**"
FAILURES = "**Failure states to report as such:**"
WRITES = SKILL_DIR / "references" / "writes.md"
NOTE_KINDS = ("worktrees_note", "branch_template_note", "claude_md_note", "graphify_note",
              "plan_check_citation", "skill_role_note", "classify_offer", "lens_note",
              "effort_jev_note")
NEVER_LINES = ("Never write `workflow.use_worktrees` or `git.phase_branch_template`",
               "Never run the effort sync without the Step 6 approval",
               "Never turn an owner's `false` into `true` because the request asks for the feature")
EXCEPTIONS = (
    "On `claude` and `pi` it writes the routing flags and no tier models",
    "Only on hosts with per-tier model slots (`codex`, `opencode`, `cursor`)",
    "An owner-set `graphify.enabled = false` is kept and gets no `graphify.auto_update` entry",
    "An owner-set `graphify.auto_update = false` gets no entry and a note",
    "enables the `/gsd-graphify` commands", "run `graphify update .`",
    "`ok`, `stale`, `unverified` or `failed`", "a codex row is always `unverified`",
    "`skipped` also counts files already in sync",
    "`--skip-verify` or an owner-set `false` turns the checker off",
    "The preset still writes `workflow.plan_check: true`", "Execute adds no second check",
    "always records the answer with `plan-set plan:cross-ai.exec y`",
    "before any other Step 3 edit", "Nothing is ever removed from an `agent_skills.<agent>` list",
    "or an item that is not a string is kept exactly as it is",
    "a created config keeps every list it copied",
    "config changed since the inventory; re-run inventory and recommend",
    "stays wired and is offered for sorting too",
    "or `impeccable` whatever its sorted role) only on a UI project",
    "The runtime is the plan's `runtime` entry when the plan has one, "
    "else the project config's `runtime`, else the host",
    "Apply checks every newly added plugin skill again against the plan's final `runtime`",
    "Existing `dynamic_routing.tier_models.*` values are never removed",
    "no `--apply` runs before the approval", "it answered with a `reason`",
    "printed anything but `ok` or `changed`", "a codex model-pin cleanup is not stale effort",
    "a user-level host config folder", "unless the block also offers the installer row",
    "is not the owner's word on that key", "never recommend the change",
)
STEP3_ORDER = ("ask one yes/no confirming cross-AI execution",
               "Change the header before any other Step 3 edit with", "**MANDATORY:** read")
REMOVALS_KEPT = ("never an `agent_skills.*` list or a `dynamic_routing.tier_models.*` value",)
CASCADE = ("**MVP**", "**UI**", "**Granularity**", "**Runtime**", "**Base branch**")
OLD_QUESTIONS = ("quality / balanced / budget / adaptive", "`mvp` (cheapest",
                 "cross-AI plan review: y / n / default", "cross-AI execution: y / n / default")
# Words of the old rigor, profile and cross-AI questions, in any wording, inside the Step 2 bullets.
STEP2_OLD_WORDS = ("rigorous", "cross-ai", "profile")
BASE_REASONS = ("gsd-tools unavailable", "unreadable output", "timeout", "offline")
V1_PATH = SKILL_DIR / "references" / "v1-path.md"
README = REPO / "README.md"
OFFER_REASONS = (
    "no installed version", "latest unknown", "installed is the latest",
    "installed is newer than the latest", "no entries in range",
    "changelog headings not understood", "only low entries",
    "high or medium entries",
)


def read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def between(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0]


def flat(text: str) -> str:
    return " ".join(text.split())


def writes_required() -> tuple:
    return (
        *(f"`{kind}`" for kind in NOTE_KINDS),
        *(f"`{label}`" for label in (workflow_defaults.LABEL_INSTALLED,
                                     workflow_defaults.LABEL_SEED,
                                     workflow_defaults.LABEL_UNVERIFIED)),
        f"`{workflow_defaults.GSD_PHASE_BRANCH_TEMPLATE}`",
        f"`{workflow_defaults.RESPONSE_LANGUAGE}`",
        *(f"`{value}`" for value in roles.GSD_EFFORTS),
        *(f"`{role}`" for role in roles.SKILL_ROLE_AGENTS),
        *(f"`{agent}`" for agents in roles.SKILL_ROLE_AGENTS.values() for agent in agents),
        *(f"`{host}`" for host in roles.PLUGIN_SKILL_HOSTS),
        *(f"`{key}`" for key in recommend.OWNER_FALSE_KEPT),
        flat(recommend.PLAN_CHECK_CITATION["text"]), "`stale_agents`",
        'classify-skills --cwd "<target>"', "plan-set plan:cross-ai.exec",
        "references/planning-config.md:42", ":449", "kept: the owner set it false",
        "`origin/HEAD`", "`W025`",
    )


def missing_items(text: str, required: tuple) -> list[str]:
    return [f"missing {item}" for item in required if item not in flat(text)]


def in_order(text: str, items: tuple) -> bool:
    text = flat(text)
    return all(item in text for item in items) and all(
        text.index(a) < text.index(b) for a, b in itertools.pairwise(items)
    )


def step2_bullets(step_text: str) -> str:
    """The Step 2 question bullets, lower case: from the first `- ` line to the next blank line."""
    lines = step_text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.lstrip().startswith("- ")), len(lines))
    block = []
    for line in lines[start:]:
        if not line.strip():
            break
        block.append(line)
    return " ".join(block).lower()


def cascade_problems(step_text: str) -> list[str]:
    problems = [f"missing {item}" for item in CASCADE if item not in step_text]
    positions = [step_text.index(item) for item in CASCADE if item in step_text]
    if positions != sorted(positions):
        problems.append("cascade items out of order")
    problems.extend(f"old question back: {question}" for question in OLD_QUESTIONS
                    if question in step_text)
    bullets = step2_bullets(step_text)
    problems.extend(f"old question back: {word}" for word in STEP2_OLD_WORDS if word in bullets)
    return problems


def code_reasons(source: str) -> list[str]:
    """The reason texts cascade.py prints: `_unread(...)` arguments and `reason = ...` values; an
    f-string gives its leading literal text."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "_unread" and node.args):
            value = node.args[0]
        elif (isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "reason"):
            value = node.value
        else:
            continue
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            found.append(value.value)
        elif (isinstance(value, ast.JoinedStr) and value.values
              and isinstance(value.values[0], ast.Constant)):
            found.append(str(value.values[0].value))
    return found


def unguarded_update_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if "gsd update" in line
            and "never" not in line and "Never" not in line]


class TestDocsStep(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = read(SKILL)
        self.ref = read(REFERENCE)

    def test_step0_precedes_step1(self) -> None:
        self.assertEqual(self.skill.count(STEP0), 1)
        self.assertLess(self.skill.index(STEP0), self.skill.index(STEP1))

    def test_step0_runs_gsd_docs_and_names_the_hosts(self) -> None:
        step0 = between(self.skill, STEP0, STEP1)
        self.assertIn('python3 "$ENTRYPOINT" gsd-docs --project-dir "<target>"', step0)
        for phrase in ("raw GitHub", "npm registry", "git remote", "`update.followup`",
                       "every `update.disclosures` line", "`installed_reason`",
                       "`followup_reason`", "`decided_by`", "`gitignore_hint`",
                       "fenced block", "never run it"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat(step0))

    def test_step0_asks_and_waits_before_the_first_read(self) -> None:
        text = flat(between(self.skill, STEP0, STEP1))
        for phrase in ("ask one question naming the reads", "then end the turn and wait",
                       "adds `--offline` to both commands",
                       "A request that declines, or explicitly allows all three reads "
                       "and every jev use, is not asked",
                       "a partial yes still asks"):
            self.assertIn(phrase, text)
        self.assertLess(text.index("then end the turn and wait"),
                        text.index("gsd-docs --project-dir"))

    def test_consent_names_the_effort_advice(self) -> None:
        step0 = flat(between(self.skill, STEP0, STEP1))
        consent = flat(between(self.ref, "## Network consent", "## What"))
        for phrase in ("a one-sentence purpose of each GSD agent whose effort it advises",
                       "adds `--offline` to `recommend` and to every `plan-set plan:<key>`"):
            self.assertIn(phrase, step0)
        for phrase in ("for its effort advice", "or the reads but not the effort advice",
                       "with `--offline`, which asks jev nothing"):
            self.assertIn(phrase, consent)

    def test_consent_names_the_skill_sort_payload(self) -> None:
        step0 = flat(between(self.skill, STEP0, STEP1))
        roles_line = flat(between(self.skill, "- **Skill roles:**", "- **Limit:**"))
        consent = flat(between(self.ref, "## Network consent", "## What"))
        self.assertIn("each unsorted skill's name and redacted description, for a role proposal",
                      step0)
        for phrase in ("so run it only after Step 0's yes",
                       "skip it and offer inventory's `unsorted` skills "
                       "for the user to sort by hand",
                       "that offer is one of the questions a fast request still asks"):
            self.assertIn(phrase, roles_line)
        self.assertLess(roles_line.index("so run it only after Step 0's yes"),
                        roles_line.index("confirm-skill-role"))
        for phrase in ("`classify-skills` sends jev each unsorted skill's name",
                       "`classify-skills` has no `--offline`", "skips the command",
                       "the skill-role proposals"):
            self.assertIn(phrase, consent)

    def test_consent_covers_the_inventory_reads(self) -> None:
        step0 = flat(between(self.skill, STEP0, STEP1))
        step1 = flat(between(self.skill, STEP1, STEP2))
        consent = flat(between(self.ref, "## Network consent", "## What"))
        for phrase in ("and what Step 1's `inventory` reaches", "and skips `inventory`"):
            self.assertIn(phrase, step0)
        self.assertIn("After Step 0's no or no answer, or on an offline or no-write request, "
                      "do not run it", step1)
        for phrase in ("Step 1's `inventory` has no `--offline`",
                       "does not run until the user relaxes that limit",
                       "gets one line saying the same before `inventory` runs"):
            self.assertIn(phrase, consent)

    def test_exec_question_and_new_config_removals(self) -> None:
        step3 = flat(between(self.skill, STEP3, STEP4))
        step4 = flat(between(self.skill, STEP4, "```"))
        writes = flat(read(WRITES))
        self.assertIn("and that a yes runs every exec target with full permissions", step3)
        self.assertLess(step3.index("full permissions"),
                        step3.index("plan-set plan:cross-ai.exec y"))
        # Step 0 and the cascade come first, so a network-silent request cannot ask this
        # in its first reply (precise-opencode-routers-no-catalog).
        self.assertIn("not the run's first reply when Step 0 or the cascade still has a question",
                      step3)
        for phrase in ("and with execution on, Step 3's full-permissions line again",
                       "no dry run confirms them, so offer to create the config first"):
            self.assertIn(phrase, step4)
        for phrase in ("runs with full permissions on every future GSD call",
                       "keeps its current behaviour until the user merges the `.new`",
                       "## Removals on a new config", "the report's `reconciled` keys",
                       "as a removal the user did not approve",
                       'ensure-project --project-dir "<target>"` runs only `config-new-project`',
                       "its `remove` rows are now read from the created config, not predicted"):
            self.assertIn(phrase, writes)
        self.assertLess(writes.index("offer to create the config first"),
                        writes.index("When the user declines"))

    def test_reference_states_the_fetch_limits_as_coded(self) -> None:
        reads = flat(between(self.ref, "## What `gsd-docs` reads", "\n## "))
        for phrase in ("Every read starts from an https URL",
                       "redirects are followed and not checked again",
                       "applies to each socket operation, not to the whole read"):
            self.assertIn(phrase, reads)
        self.assertNotIn("Every read is https only", reads)

    def test_reference_states_consent_and_the_cache_truth(self) -> None:
        consent = between(self.ref, "## Network consent", "## What")
        for phrase in ("git remote", "ends the turn and waits", "runs both with `--offline`",
                       "explicitly allows all three reads", "allows only some of them"):
            self.assertIn(phrase, consent)
        for phrase in ("downloads no docs again", "latest-version check still runs online",
                       "still reads as `tagged docs (cached)`", "`update.disclosures`",
                       "`update.followup_reason`"):
            self.assertIn(phrase, flat(self.ref))

    def test_step0_points_at_the_reference_once(self) -> None:
        lines = [line for line in self.skill.splitlines()
                 if "references/docs-and-cascade.md" in line]
        self.assertEqual(len(lines), 1)
        self.assertIn("**MANDATORY:** read [`references/docs-and-cascade.md`]"
                      "(references/docs-and-cascade.md)", flat(between(self.skill, STEP0, STEP1)))
        self.assertTrue(REFERENCE.is_file())

    def test_every_gsd_update_line_says_never(self) -> None:
        for text in (self.skill, self.ref):
            with self.subTest(text=text[:30]):
                self.assertIn("gsd update", text)
                self.assertEqual(unguarded_update_lines(text), [])

    def test_the_update_line_check_catches_an_unguarded_line(self) -> None:
        text = "run gsd update now\nnever run gsd update\nNever run `gsd update`\n"
        self.assertEqual(unguarded_update_lines(text), ["run gsd update now"])

    def test_never_section_forbids_the_update_and_user_level_writes(self) -> None:
        never = between(self.skill, "## NEVER", "## Common mistakes")
        line = next(line for line in never.splitlines()
                    if "Never run the update follow-up or" in line)
        self.assertIn("gsd update", line)
        self.assertIn("never write under the user-level config", flat(never))

    def test_never_section_names_the_installer_exception(self) -> None:
        never = flat(between(self.skill, "## NEVER", "## Common mistakes"))
        for phrase in ("approved Step 6 `installer` row", "`~/.gsd/defaults.json`",
                       "no-user-writes request, report it and stop"):
            self.assertIn(phrase, never)

    def test_reference_reads_doc_text_only_from_a_readable_cache_path(self) -> None:
        ref = flat(self.ref)
        for phrase in ("`cache_path` null", "`cache refused`",
                       "Never infer what the doc says from its status"):
            self.assertIn(phrase, ref)

    def test_reference_ties_each_claim_to_its_own_row_and_the_file(self) -> None:
        ref = flat(self.ref)
        for phrase in ("a `cascade` key row for a key fact",
                       "even in the run whose `gsd-docs` fetched the page",
                       "read the file at its row's `cache_path` first and label the claim",
                       "A key missing from a readable cached file is looked up in the "
                       "installed copy"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, ref)

    def test_step0_question_names_the_jev_label_call(self) -> None:
        step = flat(between(self.skill, STEP0, STEP1))
        for phrase in ("with `decisions-classifier` (or the legacy `jev-fast-decision` client) "
                       "installed, jev's backend",
                       "no changelog read, so no jev call", "silent on an installed jev"):
            self.assertIn(phrase, step)
        self.assertIn("reads no changelog and so calls no jev", flat(self.ref))

    def test_dry_run_approval_covers_the_runner_artifacts(self) -> None:
        step = flat(between(self.skill, STEP4, "```"))
        for phrase in ("`config_path` and each `artifacts` row", "`new-as-.new` writes only `.new`",
                       "`unreadable` stops", "compare its rows, `config_path` and `artifacts`"):
            self.assertIn(phrase, step)

    def test_pi_steer_says_inventory_reads_only_the_provider(self) -> None:
        steer = flat(between(self.skill, "**pi session steer**", "**Trusted roots**"))
        self.assertIn("`inventory` reads `PI_PROVIDER` alone", steer)

    def test_subcommand_table_lists_gsd_docs(self) -> None:
        line = next(line for line in self.skill.splitlines() if line.startswith("| `gsd-docs` |"))
        self.assertIn("`--offline`", line)
        self.assertIn("never runs the offer", line)

    def test_reference_names_every_source_label(self) -> None:
        for label in (gsd_docs.SOURCE_TAGGED, gsd_docs.SOURCE_CACHED,
                      gsd_docs.SOURCE_INSTALLED, gsd_docs.SOURCE_UNVERIFIED):
            with self.subTest(label=label):
                self.assertIn(f"`{label}`", self.ref)

    def test_reference_names_the_docs_set_and_the_cache(self) -> None:
        for path in (*gsd_docs.DOC_PATHS, *gsd_docs.FALLBACK_PATHS):
            self.assertIn(f"`{path}`", self.ref)
        for phrase in (str(gsd_docs.MAX_BYTES), "`<target>/.aikit/gsd-docs/<version>/<path>`",
                       "`meta.json`", "`sha256`"):
            self.assertIn(phrase, self.ref)

    def test_reference_names_every_offer_reason_the_code_prints(self) -> None:
        code = read(CODE / "changelog.py")
        for reason in OFFER_REASONS:
            with self.subTest(reason=reason):
                self.assertTrue(f'"{reason}"' in code or f"'{reason}'" in code)
                self.assertIn(f"`{reason}`", self.ref)
        self.assertIn('"changelog not read (', read(CODE / "cli.py").replace('f"', '"'))
        self.assertIn("`changelog not read (<status>)`", self.ref)


class TestCascadeStep(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = read(SKILL)
        self.ref = read(REFERENCE)
        self.step2 = between(self.skill, STEP2, STEP3)

    def test_cascade_items_in_order_and_no_old_question(self) -> None:
        self.assertEqual(cascade_problems(self.step2), [])

    def test_cascade_check_catches_a_swap_a_gap_and_a_returned_question(self) -> None:
        good = " ".join(CASCADE)
        self.assertEqual(cascade_problems(good), [])
        self.assertIn("cascade items out of order", cascade_problems(
            " ".join((CASCADE[1], CASCADE[0], *CASCADE[2:]))))
        self.assertIn(f"missing {CASCADE[4]}", cascade_problems(" ".join(CASCADE[:4])))
        self.assertEqual(cascade_problems(good + " " + OLD_QUESTIONS[2]),
                         [f"old question back: {OLD_QUESTIONS[2]}"])
        reworded = good + "\n   - **Rigor**: mvp / standard / rigorous\n"
        self.assertIn("old question back: rigorous", cascade_problems(reworded))
        self.assertEqual(step2_bullets("intro\n   - a\n     b\n\nafter - c\n").split(),
                         ["-", "a", "b"])

    def test_recommend_line_keeps_its_flags_and_drops_the_cross_ai_ones(self) -> None:
        line = next(line for line in self.step2.splitlines()
                    if line.startswith('python3 "$ENTRYPOINT" recommend '))
        self.assertIn("--profile balanced", line)
        self.assertIn("--rigor <rigor>", line)
        self.assertNotIn("--cross-ai-", line)

    def test_step2_runs_cascade_and_sets_the_answers(self) -> None:
        self.assertIn('python3 "$ENTRYPOINT" cascade --inventory "$WORK/inventory.json" '
                      '--project-dir "<target>"', self.step2)
        for phrase in ("skip what the request already answers", "`mvp_rigor`", "`runtime.ask`",
                       "`not_selectable` shown, never offered", "`--host <host>`, then `cascade`",
                       "re-runs Steps 0 and 1 with `--host <host>`",
                       "unverified", "nothing to confirm and stays unset",
                       "always confirm `base_branch.branch`, even when the request names a branch",
                       "only for a named branch", "only coarse / standard / fine",
                       "plan-set workflow.ui_phase", "plan-set workflow.ui_review",
                       "plan-set granularity", "plan-set git.base_branch"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat(self.step2))

    def test_step3_shows_and_edits_the_header(self) -> None:
        step3 = flat(between(self.skill, STEP3, STEP4))
        for phrase in ("`defaulted`", "`plan-set plan:rigor`", "`plan:profile`",
                       "`plan:cross-ai.review`", "`plan:cross-ai.exec`",
                       "`plan:cross-ai.exec y` turns execution on where it defaults off",
                       "relay its kept and dropped", "re-run every edit they name as dropped",
                       "relay a `replaced your decision for <key>` line and never re-run it",
                       "the header edit decides that entry", "plan-set plan:rigor <rigor>",
                       "plan-set plan:cross-ai.review <y|n|default>",
                       "plan-set plan:cross-ai.exec <y|n|default>"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, step3)

    def test_no_recommend_rerun_for_execution(self) -> None:
        self.assertNotIn("--cross-ai-exec", self.skill)
        self.assertNotIn("--cross-ai-exec", self.ref)

    def test_common_mistakes_ask_the_cascade(self) -> None:
        self.assertNotIn("four questions", self.skill)
        section = between(self.skill, "## Common mistakes", "## Reporting rule")
        self.assertIn("Ask the Step 2 cascade", section)
        self.assertIn("the `plan:` keys", section)

    def test_subcommand_table_lists_cascade_and_the_header_keys(self) -> None:
        lines = self.skill.splitlines()
        cascade_line = next(line for line in lines if line.startswith("| `cascade` |"))
        self.assertIn("`--inventory`", cascade_line)
        plan_line = next(line for line in lines if line.startswith("| `plan-set` |"))
        for key in plan_header.HEADER_KEYS:
            self.assertIn(f"`{key}`", plan_line)

    def test_reference_documents_the_cascade_and_header_edits(self) -> None:
        for answer, rigor in cascade.MVP_RIGOR.items():
            self.assertIn(f"`{answer}` gives `{rigor}`", self.ref)
        for value in (*cascade.GRANULARITIES, cascade.PREFERRED_RUNTIME, *plan_header.HEADER_KEYS):
            self.assertIn(f"`{value}`", self.ref)
        for phrase in ("`git base-branch --cwd <target>`", "WITHOUT verifying",
                       "`kept your decision for <key>`",
                       "`dropped your decision for <key>: <reason>`",
                       "whether or not the rebuilt plan holds its key",
                       "Re-run every edit they name as dropped", "`not_selectable`",
                       "and then `cascade` on the new inventory",
                       "`gsd-docs --host <answer>`",
                       "the Step 0 network answer stands and is not asked again",
                       "A null branch is not a confirmation",
                       "offers and passes only those three, never another value",
                       "40th-percentile price ceiling", "four pseudo-keys",
                       "`replaced your decision for <key>: <header key> <value> decides it now`",
                       "`replaced your decision for <key>: plan:cross-ai.exec n decides it now`",
                       "Relay a replaced line and never re-run it: "
                       "the header edit decides that entry",
                       "each `reopened ...` warning names a runner choice to pick again"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat(self.ref))
        self.assertIn("replaced your decision for", read(CODE / "plan_header.py"))

    def test_reference_names_every_base_branch_reason_the_code_prints(self) -> None:
        reasons = code_reasons(read(CODE / "cascade.py"))
        self.assertLessEqual(set(BASE_REASONS), set(reasons))  # the scan finds the known ones
        for reason in reasons:
            with self.subTest(reason=reason):
                needle = f"`{reason}" if reason.endswith(" ") else f"`{reason}`"
                self.assertIn(needle, self.ref)

    def test_code_reasons_finds_a_new_reason(self) -> None:
        source = ('def f(p):\n    if p:\n        return _unread("brand new")\n'
                  '    reason = f"exit {p}"\n    reason = None\n    return reason\n')
        self.assertEqual(sorted(code_reasons(source)), ["brand new", "exit "])

    def test_v1_path_prints_the_path_object(self) -> None:
        line = next(line for line in read(V1_PATH).splitlines() if line.startswith("4. "))
        self.assertIn("detect-claude-md-path", line)
        self.assertIn('`{"path": null}`', line)

    def test_readme_row_names_the_docs_check_and_the_cascade(self) -> None:
        line = next(line for line in read(README).splitlines()
                    if line.startswith("| [`ai-kit-gsd-curated-config`]"))
        self.assertIn("docs and update check", line)
        self.assertIn("question cascade", line)


class TestWritesReference(unittest.TestCase):
    def test_reference_names_every_written_value(self) -> None:
        self.assertEqual(missing_items(read(WRITES), writes_required()), [])

    def test_missing_items_catches_a_dropped_value(self) -> None:
        full = " ".join(writes_required())
        self.assertEqual(missing_items(full, writes_required()), [])
        self.assertEqual(missing_items(full.replace("`lens_note`", ""), writes_required()),
                         ["missing `lens_note`"])

    def test_note_kinds_exist_in_the_code(self) -> None:
        for kind in NOTE_KINDS:
            with self.subTest(kind=kind):
                self.assertTrue(any(f'"{kind}"' in read(path) for path in CODE.glob("*.py")))

    def test_owner_keep_reason_is_the_codes(self) -> None:
        self.assertIn("kept: the owner set it false", read(CODE / "recommend.py"))

    def test_reference_names_the_effort_sync_require_id(self) -> None:
        from ai_kit_gsd_curated_config import followups

        self.assertIn("effort_sync", followups.REQUIRE_IDS)
        self.assertIn("--require effort_sync", flat(read(WRITES)))

    def test_reference_states_each_exception(self) -> None:
        self.assertEqual(missing_items(read(WRITES), EXCEPTIONS), [])

    def test_each_exception_check_fails_without_it(self) -> None:
        for item in EXCEPTIONS:
            with self.subTest(item=item):
                text = flat(read(WRITES)).replace(flat(item), "")
                self.assertIn(f"missing {item}", missing_items(text, EXCEPTIONS))

    def test_reference_routes_review_on_with_no_lane(self) -> None:
        """Backlog 999.49: review on and no lane proposed has a stated rule, in the code's words."""
        section = flat(between(read(WRITES), "## Cross-AI review with no lane proposed", "\n## "))
        source = (CODE / "recommend.py").read_text(encoding="utf-8")
        for phrase in ("no eligible review lane", "re-enable with plan-set",
                       "no installed non-host lane CLI", "planner vendor is unknown"):
            self.assertIn(phrase, source)
            self.assertIn(phrase, section)
        for phrase in ("wanted 2", "never add a lane yourself", "review.default_reviewers"):
            self.assertIn(phrase, section)

    def test_reference_names_the_installed_version(self) -> None:
        self.assertIsNotNone(re.search(
            r"read from the installed gsd-core `[0-9]+\.[0-9]+\.[0-9]+`; "
            r"if the installed version differs",
            flat(read(WRITES))))


class TestWritesInSkill(unittest.TestCase):
    def test_step3_reads_the_writes_reference_once(self) -> None:
        phrase = "**MANDATORY:** read [`references/writes.md`](references/writes.md)"
        self.assertEqual(read(SKILL).count(phrase), 1)
        self.assertIn(phrase, flat(between(read(SKILL), STEP3, STEP4)))
        self.assertTrue(WRITES.is_file())

    def test_step3_asks_the_one_execution_question(self) -> None:
        text = flat(between(read(SKILL), STEP3, STEP4))
        self.assertIn("Before any other Step 3 edit, ask one yes/no confirming cross-AI execution",
                      text)
        self.assertIn("`plan-set plan:cross-ai.exec y` or `n` even when it equals the default",
                      text)

    def test_execution_question_comes_before_other_edits(self) -> None:
        self.assertTrue(in_order(between(read(SKILL), STEP3, STEP4), STEP3_ORDER))

    def test_order_check_catches_a_late_question(self) -> None:
        self.assertFalse(in_order(
            "Change the header before any other Step 3 edit with x "
            "ask one yes/no confirming cross-AI execution **MANDATORY:** read", STEP3_ORDER))
        self.assertTrue(in_order(" ".join(STEP3_ORDER), STEP3_ORDER))

    def test_removals_keep_skill_lists_and_tier_models(self) -> None:
        self.assertEqual(missing_items(between(read(SKILL), STEP3, STEP4), REMOVALS_KEPT), [])
        self.assertNotIn("`review.effort.*`, `agent_skills.*`) and removes", flat(read(SKILL)))

    def test_removals_check_fails_without_the_rule(self) -> None:
        self.assertEqual(missing_items("removes the keys in them the plan does not carry",
                                       REMOVALS_KEPT),
                         [f"missing {REMOVALS_KEPT[0]}"])

    def test_step6_names_both_rows_and_the_report(self) -> None:
        text = flat(between(read(SKILL), STEP6, FAILURES))
        for phrase in ("two `effort_sync` rows", "no `--apply` runs before the approval",
                       "the one approval runs both", "`verification`", "`unverified` or `failed`",
                       "`stale_agents`", "Only `ok` means the dry run compared the files"):
            self.assertIn(phrase, text)

    def test_never_section_names_the_new_rules(self) -> None:
        self.assertEqual(missing_items(between(read(SKILL), "## NEVER", "## Common mistakes"),
                                       NEVER_LINES), [])

    def test_never_check_catches_a_dropped_rule(self) -> None:
        self.assertEqual(missing_items(NEVER_LINES[0], NEVER_LINES),
                         [f"missing {line}" for line in NEVER_LINES[1:]])

    def test_readme_row_names_the_writes(self) -> None:
        line = next(line for line in read(README).splitlines()
                    if line.startswith("| [`ai-kit-gsd-curated-config`]"))
        self.assertIn("two-directory effort sync", line)
        self.assertIn("stale-agent report", line)


if __name__ == "__main__":
    unittest.main()
