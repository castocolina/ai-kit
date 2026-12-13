# Instruction-file bootstrap

Use the public wrapper, resolving `<skill>` to this skill directory and substituting the project path:

```sh
python3 <skill>/ai-kit-project-rules.py bootstrap --project <repo> --consent
python3 <skill>/ai-kit-project-rules.py bootstrap --project <repo> --audit
```

The wrapper dispatches to `scripts/bootstrap.py` and its packaged `bootstrap_jsonc.py` helper.

Without `--consent`, bootstrap refuses to write. When no `--host` is supplied, project-local `opencode.json` or `opencode.jsonc` detects opencode. Supply `--host opencode` explicitly to wire it without an existing config; repeat `--host` for other detected hosts. Only opencode has a verified additive project-config route. Other named hosts are reported as unwired and unverified. The script does not read host-global configuration.

Bootstrap migrates project Claude instructions to `AGENTS.md` and private notes to gitignored `AGENTS.local.md`, then removes the source files from the working tree without changing the Git index. Review and stage tracked deletions yourself. It refuses tracked private destinations, unsafe symlinked paths, and ambiguous opencode configs. Migration markers prevent duplicate content on retry after a partial failure; the complete migration is not a transaction. Review any partial changes before retrying, especially if source files changed.

`@AGENTS.local.md` is placed in `AGENTS.md`, but Claude following that line is **unverified**. Do not assume local notes override shared instructions on any host without verification.

Linked worktrees link their local instructions to the main checkout. When GSD's project config sets `claude_md_path` to `AGENTS.local.md`, bootstrap makes a copy instead and audit reports drift. Existing local files are not overwritten. Audit reports reappearing project Claude files as critical; a missing local file alone is not an error.

The `instruction-files`, `vertical-slices` and `decisions` runbooks each have a SHA-256 header covering the body. A changed or unrecognized file is preserved and reported as drift. A matching owned file may be updated when the template changes. Writes are atomic individually. JSONC configuration changes insert only the required text and preserve existing comments and formatting.

`ai-kit-project-rules.py generate` uses the same writer for the two runbooks and, for confirmed GSD projects, the commit-fold ADR at `docs/adr/ai-kit-commit-fold.md`. Preview shows the proposed ADR and ownership status without writing. With `--consent`, the ADR is written before its generated AGENTS.md link; edited documents are preserved. Each write is atomic, not a transaction: retry safely after reviewing a partial failure. A missing `--consent` flag writes nothing.
