---
created: 2026-10-11T22:50:00.000Z
title: Execute the System One decision-skill plan (jev-fast-decision, 3 backends)
area: skills
severity: major
resolves_phase: 54
files:
  - .planning/docs/system-one-decision-skill/PLAN.md
  - .planning/docs/system-one-decision-skill/README.md
  - ~/.claude/skills/jev-fast-decision/
---

## Problem

The global skill `jev-fast-decision` has to choose between three System One backends and gate each one:

- **Local Laya:** sends one item per request.
- **TypeSafe direct.**
- **OpenCode Zen:** tries `jev-1.13-free` first, then falls back to the paid `jev-1.13`.

Every backend needs an availability probe, an explicit `JEV_BACKEND` choice, and consent for the remote ones. A low-confidence answer must hand off to the main orchestrator (`needs_fallback`).

The full plan was reviewed over 17 rounds and is at `.planning/docs/system-one-decision-skill/PLAN.md`.

## Solution

- **Execution mode:** run the plan with superpowers:executing-plans (native). The skill directory is not a git repo, so Task 0 snapshots it and each checkpoint is a `diff -ru`.
- **Prerequisite:** Tasks 0–4 work offline. Tasks 5–8 need llm-env's System One enabled and healthy on 127.0.0.1:8010, which comes from llm-env Plan A.
- **Owner choices at execution time:** Task 8 asks the owner for the judge lanes and the FIX command. Do not hardcode models.
- **Reference implementation:** `scratchpad/v3/skill/` has the plan's code applied and green (45 passed).

## Notes from the llm-env implementation (2026-10-12)

System One is implemented and running in llm-env (commits `a78b964..413faa0`). These facts change the Laya backend's assumptions in `PLAN.md`:

- **Endpoint and activation:** the service listens on `http://127.0.0.1:8010/v1/systemone` and has no auth. `make print-endpoints` prints the activation line: `GSD_PATH_JEV=1 JEV_BACKEND=laya JEV_LAYA_URL=http://127.0.0.1:8010 GSD_PATH_JEV_TIMEOUT_SECONDS=20`.
- **Languages:** `english` and `multilingual` are both loaded by default. Weights are prefetched at setup and the service runs offline (`HF_HUB_OFFLINE=1`). Laya picks the checkpoint from the language of the `state`, not of the instructions. Non-English, very short, or accented text goes to `multilingual`, and all of it returns 200. To force the english checkpoint, send `"model": "english"` in the body.
- **Write the prompts in English:** this means `instructions` and `criteria`, whatever language the chat is in. The `state` stays in the user's language. Tests showed English instructions scoring the same or slightly better. The skill must translate or template them in English.
- **Concrete criteria:** a vague catch-all such as `other: "everything else"` lowers accuracy. Each criterion should name concrete signals, for example `billing: "charges, invoices, refunds"`.
- **Error taxonomy:** the skill should act on each kind of failure differently.

  | Response | Meaning | Skill action |
  |---|---|---|
  | `503` + `Retry-After: 1` | busy; more than 64 requests in flight (`LAYA_MAX_CONCURRENT`), no queue | wait 1 s, retry at most 2 times, then fall back |
  | `500` `inference failed` | the model failed | fall back without retrying |
  | `400` / `413` / `422` | bad request from the caller (skill bug) | escalate to the orchestrator; no remote fallback, since it would fail too |
  | connection refused or timeout | backend unavailable | fall back |

  "Fall back" means the next backend in auto mode. With an explicit `JEV_BACKEND=laya`, the skill reports the failure instead.

  Add a test per row.
- **Measured on an RX 9070 XT:**
  - **Sequential:** about 60 req/s at p50 ~15 ms.
  - **8 to 16 concurrent:** about 78 req/s at p50 100 to 200 ms, because the GPU serialises the work.
  - **First request after start:** already warm, since start sends a warm-up request.
  - **After 10 minutes idle:** both models unload (`LAYA_IDLE_UNLOAD_SECONDS=600`), and the next request takes about 0.4 s to reload.
  - **Idle CPU:** 0%.
  - **Process VRAM:** about 4.2 GB, against a reserve of 5120 MiB.
  - **Container RAM:** about 2.2 GB, with a floor of 2.5 GB and a cap of 4.5 GB.
  - **Leaks:** none. VRAM plateaued over a 20k-request soak.

  Use these values in place of the plan's older figures. `make system-one-benchmark` reproduces them.
- **Live-validated cases:** llm-env's `make check-server` already runs five single-request cases against the live service:

  | Type | Case | Result |
  |---|---|---|
  | choice | billing | 0.98 |
  | choice | technical | 0.95 |
  | noul | destructive | 0.77 |
  | noul | safe | 0.18 |
  | score | urgent | argmax "2", 0.99 |

  Reuse them as Laya exemplars in `evals/cases.jsonl`. They are English, one item per request, and have clear margins.
- **Not in the plan:** `make backup` (OmniRoute combos + connections) exists in llm-env since `acd5a17`. It does not touch System One.

## Notes from live use in tools-installer (2026-10-13/14)

The live skill was used for 19 decisions while specifying and discussing tools-installer Phases 17–25 (session 0a994334). These findings change the plan:

- **TypeSafe direct rounds probabilities to 2 decimals.** With the plan's `_PROB_SUM_TOLERANCE = 1e-3` (also in `scratchpad/v3/skill`), valid answers came back `invalid_response`. The live skill now uses `2e-2`; the plan must carry the same value, with a test that a 2-decimal answer summing to 0.99 or 1.01 is accepted.
- **Laya is weak on design questions.** It scored ≤0.05–0.67 on them (mostly `needs_fallback`), against TypeSafe's 0.60–1.00. The escalation that worked: Laya first, one item per call; TypeSafe direct on `needs_fallback` (batching is fine there); the main model's own reasoning when both are low. The plan's auto mode should implement exactly this ladder.
- **The live TypeSafe activation:** `JEV_API_URL=https://api.typesafe.ai/v1/systemone JEV_MODEL=jev-latest JEV_RESPONSE_MODEL=jev-1.13.0`, with the key read from a file into `JEV_API_KEY` and never printed.
- **The Zen budget is exhausted.** It returns 429 "Policy budget exceeded" on `jev-1.13-free` too; bare `jev-free` gives "Model is unavailable". The free→paid ladder has to treat a 429 budget error as "backend unavailable", not as a transient error to retry.
- **Decisions must be logged:** each decision needs a Laya column, a TypeSafe column and the locked decision with its reason, and an override when the project docs contradict the model. ai-kit will ship this chain as a spec/discuss skill (v1.3 roadmap), with the decision models optional.
- **Jev 1.14 capabilities (uz, 2026-10-15) — required reading before executing the plan:** [Jev 1.14 release notes](https://typesafe.ai/blog/jev-1-14), [Primitives](https://docs.typesafe.ai/primitives), [Images](https://docs.typesafe.ai/images), [Confidence](https://docs.typesafe.ai/confidence).
  - Jev supports images on both 1.13 and 1.14: header `TypeSafe-Danger-Zone-Images: true`; top-level `assets` (multipart `part` or `data_base64`+`format`); PNG or JPEG only, 280–1568 px per side, 16 MiB per file, 32 MiB per request.
  - 1.14 adds a `box` type (one bounding box) and a long-context flag. It ships as `jev-preview`; `jev-latest` follows about a week later.
  - `confidence` is a peakedness summary, not a calibration guarantee. `noul` has no `confidence`; use p or |2p−1|. Set thresholds per question and per risk.
  - The rework must decide how image questions, `box` and the `jev-preview`/`jev-latest` choice reach each backend (TypeSafe direct; Laya and Zen support unverified). The live skill already got a "Required reading" note (2026-10-15).
- **Target home (uz, 2026-10-15):** `jev-fast-decision` stays a global skill (`~/.claude/skills/jev-fast-decision`, not under VCS) for now. The plan's end state moves it into this repo's pack as `skills/<name>/`, installed by `tools/install.sh`/`tools/setup.py` with a symlink like every other ai-kit skill. tools-installer's `global:jev-fast-decision` entries in `.planning/config.json` would then point at the ai-kit copy. Fold the live edits made on 2026-10-15 (the "Required reading" section) into the repo copy when it moves.

## Audit status (2026-11-30)

Read-only audit of this todo against phases 39 to 44.1 (orchestrator, 2026-11-30): PARTLY. It stays pending until every item holds. Per-item evidence:

Verdict: PARTLY
Items:
1. Laya and TypeSafe backends with probe, explicit JEV_BACKEND, remote consent -- HOLDS -- evidence: skills/jev-fast-decision/scripts/jev_review.py:1177 (JEV_BACKEND), :1196-1204 (JEV_ALLOW_REMOTE consent), :1439 (consent_required_for_remote), :2374 (--probe); SKILL.md "Pick the backend" and "Consent" sections; phase/commit: 21.1 (1b157a3), JEV-01 phase 34
2. OpenCode Zen backend and its free->paid ladder, 429 budget as unavailable -- DROPPED -- evidence: .planning/REQUIREMENTS.md:840 (JEV-02 "OpenCode Zen is gone", Phase 32.1) and :893 (JEV-13 guard); tests/test_jev_fast_decision_guard.py:30,144 (ZEN regex guard); phase/commit: 32.1, 34
3. Low-confidence answer hands off (needs_fallback) -- HOLDS -- evidence: skills/jev-fast-decision/SKILL.md "Read the result" (needs_fallback or error -> low; host advisor tool, else own reasoning); reference.md:277-285 (Deciders list); phase/commit: 21.1 original, reworded by 44.1 (8777a1b, JEV-14)
4. Error taxonomy with a test per row (503 retry x2, 500 no retry, 400/413/422 caller error, refused/timeout) -- HOLDS -- evidence: jev_review.py:112, :809-810, :1065 (retry_limit 2), :1696 (Retry-After cap); tests/test_jev_fast_decision.py:679, :689, :698, :774, :780, :793, :802, :807, :812; phase/commit: 21.1
5. Probability-sum tolerance 2e-2 with a 2-decimal test -- HOLDS -- evidence: jev_review.py:425; tests/test_jev_fast_decision.py:641-642 (constant pinned), :940-951 (test_tolerance_typesafe_two_decimals_are_accepted: places=2, sum 0.99 accepted); phase/commit: 21.1 (1b157a3)
6. Auto ladder Laya first, then TypeSafe, then own reasoning -- HOLDS -- evidence: SKILL.md "Pick the backend" ("`laya` ... then `typesafe` ... one batch"); jev_ladder.py:563, :606 (own_reasoning winner); phase/commit: 21.1, 29 (JEV-06)
7a. Decision log with the locked decision, its reason and a flagged override -- HOLDS -- evidence: skills/ai-kit-gsd-spec-discuss/references/log-formats.md:23, :43, :117 (Outcome names the D-id and says why); decision-table.md:41-47; jev reference.md:267 (conflict with a locked decision -> provisional, "needs confirmation"), :277-285 (Deciders); phase/commit: earlier, decider list by 44.1 (8777a1b)
7b. Separate Laya and TypeSafe columns in the decision log -- OPEN -- evidence: log-formats.md:23, :43, :45 use one "jev column" (rg -i "laya|typesafe" in log-formats.md finds nothing); per-rung columns exist only in the ladder's JSON (SKILL.md "Read the result"); no drop record found
8a. English instructions and a no-match option -- HOLDS -- evidence: jev reference.md:31 (self-contained English), :50 (no-match option); phase/commit: 32.1 (JEV-09)
8b. Concrete criteria, no vague catch-all -- OPEN -- evidence: rg -i "concrete|catch-all|vague" in reference.md matches only :73 (unrelated); no such rule stated
9. Reuse the five llm-env check-server cases as Laya exemplars in evals/cases.jsonl -- OPEN -- evidence: skills/jev-fast-decision/evals/cases.jsonl holds 32 own calibration cases (c01 "Which make target..."); rg "billing|destructive|urgent" there finds nothing; no recorded drop found (the 32-case set is JEV-03's calibration, phase 34)
10a. Jev 1.14 jev-preview / jev-latest choice -- HOLDS -- evidence: reference.md:198; backends/typesafe.md:15-17 (alias recorded, versioned ids documented but not live-tested)
10b. Jev 1.14 image questions and box type -- OPEN -- evidence: reference.md:196-197 ("this client has no image builder ... No builder here either"); REQUIREMENTS.md:851 JEV-05 pending; ROADMAP.md:1513 Phase 54 SC4
11. Move the skill into the repo pack, installed by setup with a symlink -- HOLDS -- evidence: skills/jev-fast-decision/ (first add 025907b); tools/setup.py:49-50 (PI_SKILLS includes jev-fast-decision; Claude link via apply_additive_skills :1806-1819); phase/commit: 21.1, 26
12. Task 8 owner judge lanes / skill-judge, and the 21.1 owner items -- HOLDS -- evidence: STATE.md:278 still lists 21.1 as human_needed (Laya accuracy decision, unresolved judge, live TypeSafe check, global-copy reinstall); settled later by: REQUIREMENTS.md:841-848 JEV-03 complete (Laya calibrated, opencode judge lane re-judged, phase 34) and SKILL.md "Evidence" (calibration 2026-11-15, 32 cases, 50% when confident); backends/typesafe.md:33 (TypeSafe `verified-live`, 2026-10-13/14); repo link replaces the global copy (setup.py:49); 44.1 judge records .planning/judge/verdicts/44.1/jev-fast-decision/ (8777a1b). The STATE.md:278 row itself is stale (never closed by /gsd-verify-work 21.1)
Open items: separate Laya/TypeSafe log columns (7b); concrete-criteria rule (8b); llm-env Laya exemplars in cases.jsonl (9); image and box questions (10b, JEV-05, Phase 54). None has a drop record except Zen.
