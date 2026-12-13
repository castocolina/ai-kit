<!-- ai-kit:playbook sha256=37f3239c116e02f911278c7b55b522e553f7786f3dd5bf8853e564d74dfa0c2a -->
# Audit

Close a pending check from redacted local evidence when that evidence holds the
answer. Ask for a live run only when it does not. A sanitized candidate is not
proof by itself. Redaction is best-effort and does not claim every secret is
gone. A quota figure here is the personal verified cap only.

The helper is `skills/ai-kit-project-rules/scripts/playbooks_evidence.py`. It
reads only the files you pass. It does not discover transcripts or write
evidence.

## 1. State the pending check

1. Name the check and the claim it would close.
2. If the check has no pass condition, stop. Do not invent one.

## 2. Read opted-in evidence first

1. Use only files the owner explicitly supplied. Refuse a path you discovered.
2. Run `playbooks_evidence.py redacted-search --source <file>` for each file.
   Repeat `--source` to pass more than one.
3. Prepared records are JSONL. Each kept rail has `session` (`current` or
   `previous`), `source` `correction`, a sanitized `evidence` id and a one-line
   `rule`. Unsafe, ambiguous and overlong lines are dropped.
4. Run `playbooks_evidence.py markers --source <file>` on prepared opted-in JSONL; repeat `--source` for more files. Read each sanitized opaque ID and status; conflicting statuses are `pending` and unresolved. Intake and audit markers require `consent: true` and are typed: a safe opaque id and a status. The status is
   one of implemented, partly done, decided otherwise, deferred, lost, claimed
   but missing, or pending. Raw log lines are not markers.

## 3. Decide from evidence

1. If the redacted records agree and cover the check, close it as fixture or
   recorded evidence and say so. Do not call that a live verification.
2. If records conflict, leave the check pending. Do not pick a summary claim.
3. If a source is missing, unreadable, binary or over the size cap, leave the
   check pending. The error text stays generic.
4. Ask for a live run only after the steps above leave the check pending.

## 4. Ask for a live run

1. Name the check that is still pending and why evidence was not enough.
2. Do not run the live check from this playbook.
3. When the live result returns, record it as a new explicit source and repeat
   step 2. Do not paste raw transcripts into the close note.

## 5. Hand off

Report closed checks and pending checks separately. The parent owns docs and
the CLI. This playbook does not update them itself.
