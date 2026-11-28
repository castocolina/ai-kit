"""Doc contract of the curated-config flow: the docs and update step,
the question cascade and the plan header edits."""

import ast
import pathlib
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
SKILL_DIR = REPO / "skills" / "ai-kit-gsd-curated-config"
sys.path.insert(0, str(REPO / "skills" / "ai-kit-spec-review"))
sys.path.insert(0, str(SKILL_DIR))

from ai_kit_gsd_curated_config import cascade, gsd_docs, plan_header

SKILL = SKILL_DIR / "SKILL.md"
REFERENCE = SKILL_DIR / "references" / "docs-and-cascade.md"
CODE = SKILL_DIR / "ai_kit_gsd_curated_config"
STEP0 = "0. **Docs and update check**"
STEP1 = "1. **Inventory**"
STEP2 = "\n2. **Ask the user"
STEP3 = "3. **Review the plan with the user**"
STEP4 = "4. **Dry-run apply**"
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
                       "A request that declines, or explicitly allows all three, is not asked",
                       "a partial yes still asks"):
            self.assertIn(phrase, text)
        self.assertLess(text.index("then end the turn and wait"),
                        text.index("gsd-docs --project-dir"))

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
        for phrase in ("with `jev-fast-decision` installed, jev's backend",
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
        self.assertIn("--profile adaptive", line)
        self.assertIn("--rigor <rigor>", line)
        self.assertNotIn("--cross-ai-", line)

    def test_step2_runs_cascade_and_sets_the_answers(self) -> None:
        self.assertIn('python3 "$ENTRYPOINT" cascade --inventory "$WORK/inventory.json" '
                      '--project-dir "<target>"', self.step2)
        for phrase in ("skip what the request already answers", "`mvp_rigor`", "`runtime.ask`",
                       "`not_selectable` shown, never offered", "`--host <host>`, then `cascade`",
                       "re-runs Steps 0 and 1 with `--host <host>`",
                       "unverified", "nothing to confirm and stays unset",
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


if __name__ == "__main__":
    unittest.main()
