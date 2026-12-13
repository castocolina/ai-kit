<!-- ai-kit:playbook sha256=ba7266d751f60c3872652f9e5dfea7cc06f2ab12a8d67c55470f632ea93658fa -->
# Requirement intake

Turn every owner idea into a requirement and every working rule into a flow agents
read. An idea that stays only in private memory is not built. A quota figure in
this playbook is the personal verified cap only. Do not infer an enterprise or API
window from it.

The helper is `skills/ai-kit-project-rules/scripts/playbooks_lifecycle.py`. It
inspects. It does not write the requirement, the flow, or git.
The parent CLI applies a proposal only after it rechecks the recorded SHA.

## 1. Collect the wish

1. Write the wish in one sentence, in English.
2. Name the actor who must act if it is accepted.
3. Stop if the wish is empty or contradicts a decision already recorded as final.
   Ask the owner before overriding that decision.

## 2. Search before recording it as new

Search archived planning files, todos and any local evidence the owner explicitly
supplied. Do not discover transcripts, host config or credentials.

1. Run `playbooks.py propose --root <root>` and read `proposals`, `checks` and
   `unresolved`. A destination with `owned: false` is not yours to replace.
2. Run `playbooks_evidence.py redacted-search --source <file>` once per file the
   owner named. The command prints sanitized rails only. A missing or unreadable
   source is a coarse error, not a pass.
3. For prepared opted-in JSONL, run `playbooks_evidence.py markers --source <file>`; repeat `--source` for additional files. Each marker has a sanitized opaque ID and status; conflicting statuses remain `pending` and unresolved.
4. Label the wish with exactly one of these words: implemented, partly done,
   decided otherwise, deferred, lost, claimed but missing.
5. Conflicting labels stay pending. Do not pick a winner from silence.
6. A fixture label is fixture evidence. It is not a live audit.

## 3. Route an idea

1. If the label is implemented, point at the existing requirement and stop.
2. Otherwise add or update a requirement the roadmap already tracks. Do not leave
   the idea only in a note.
3. Record the label next to the requirement so a later audit can see why it exists.

## 4. Route a working rule

Put a working rule in a flow agents read: AGENTS.md, the generated rules, a
playbook, a skill brief, a host hook, or the file curated-config writes. Private
memory is not enough.

1. Propose the text through the central `playbooks.py propose`. Keep the relative path and the original
   hash.
2. If `owned` is false, or `unresolved` is non-empty, stop. Report the path and
   do not overwrite it.
3. The parent applies the proposal in one commit only when the SHA still matches.

## 5. Hand off

Tell the parent which requirement changed and which flow, if any, must be
updated. Do not commit, push or edit files outside the proposal from this
playbook.
