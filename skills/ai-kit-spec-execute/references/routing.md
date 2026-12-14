# Framework routing reference

MANDATORY: read this file in full before resolving the detector for a new routing request.
Do NOT load when taking a resumed wake or an already invoked native executor.

## Resolve the framework detector

For a new routing request, try the directory of THIS SKILL.md first, then plugin, user-global, git checkout and cwd; require the detector file and fail rather than guess. Replace `<absolute path to THIS SKILL.md>` with the path of the loaded file, or leave the placeholder if the host does not show it. Run the whole block in one `Bash` call:

```bash
SKILL_DIR=""
git_root="$(git rev-parse --show-toplevel 2>/dev/null)" || git_root=""
for d in "$(dirname "<absolute path to THIS SKILL.md>")" \
         "${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/ai-kit-spec-execute}" \
         "$HOME/.claude/skills/ai-kit-spec-execute" \
         "${git_root:+$git_root/skills/ai-kit-spec-execute}" \
         "$(pwd)/skills/ai-kit-spec-execute"; do
  case "$d" in ""|.|*"<"*) continue ;; esac
  [ "${d##*/}" = ai-kit-spec-execute ] || continue
  [ -f "$d/SKILL.md" ] && [ -f "$d/detect_framework.py" ] && { SKILL_DIR="$d"; break; }
done
if [ -z "$SKILL_DIR" ]; then
  printf 'ERROR: could not resolve skills/ai-kit-spec-execute under any known installation shape '
  printf '(this SKILL.md, CLAUDE_PLUGIN_ROOT, ~/.claude/skills, git toplevel, or cwd) -- STOP and tell the user '
  printf 'rather than guessing a path.\n'
  exit 1
fi
DETECT_FRAMEWORK_PY="$SKILL_DIR/detect_framework.py"
printf 'DETECT_FRAMEWORK_PY=%s\n' "$DETECT_FRAMEWORK_PY"
```

**Record the printed line as this wave's own literal value.** Every later invocation uses this
resolved `$DETECT_FRAMEWORK_PY` path. Invoke it as a subprocess (`python3
"$DETECT_FRAMEWORK_PY" "$CWD" "$DOCUMENT_PATH" "$CONVERSATION_SIGNAL"`, which prints the result on
stdout; use an empty string for `DOCUMENT_PATH` when passing a signal without a path) or, from Python
already running with `$SKILL_DIR` on `sys.path`, `import detect_framework` as a bare top-level module
and call `detect_framework.detect_framework(cwd, document_path=..., conversation_signal=...)` directly.

A missing script is distinct from inconclusive detection. The CLI prints usage and exits nonzero when
`cwd` is missing; `--help` exits successfully. `detect_framework()` raises for a non-string `cwd` or truthy non-string
`document_path`. A non-string or misspelled signal is silently ignored: use exactly lowercase `gsd`
or `superpowers`, and check the printed result against it. A mismatch means the signal was dropped.
Marker checks use `isfile`/`isdir`, which return False on permission errors; a bare-filename scan error
returns `unknown`. Log exceptions and unexpected values with cwd, document_path and CONVERSATION_SIGNAL; fix the cause
before retrying, never treat them as `unknown`.

The user's current choice or planning skill in this conversation is a live signal; document content
can be stale, including an old GSD-generated file reused for Superpowers work. Pass the live signal
even when the repo or document suggests something else.

## Anti-Patterns (NEVER Do)

- **NEVER skip passing CONVERSATION_SIGNAL just because it's unset this turn** — it's the only signal that outranks *both* document_path and repo markers. Omit it and the old-GSD-repo-reused-for-superpowers case (detector resolution above) silently loses: `.planning/PROJECT.md` still exists on disk from prior GSD use, so the repo-marker fallback returns `"gsd"` even though the user just ran superpowers' `writing-plans` two messages ago.
- **NEVER treat a bare filename ("plan.md") as "no document_path was given."** After the explicit signal, the detector searches only `.planning` and `docs/superpowers/plans` under cwd for the exact literal basename, without following symlinks. Exactly one matching regular file selects its framework; zero matches, multiple matches or a scan error return `unknown`. Ask for the full path on `unknown`, never fall back to markers.
- **NEVER trust repo markers in a mixed-framework repo without knowing their precedence.** If both `.planning/PROJECT.md` and `docs/superpowers/plans/` exist (e.g. a repo that migrated frameworks, or runs both), the GSD marker is checked first and wins — so a repo with leftover GSD scaffolding will route to GSD by default even for a superpowers-only session, unless CONVERSATION_SIGNAL or document_path override it first.
- **NEVER let "unknown" fall through to a default framework.** `/gsd-execute-phase` and Superpowers execution aren't interchangeable no-ops on a wrong guess — `/gsd-execute-phase` writes phase-completion state back into `.planning/`, so running it against a document that isn't actually a GSD phase can leave bogus `.planning/` state behind, not just produce a confusing error.
