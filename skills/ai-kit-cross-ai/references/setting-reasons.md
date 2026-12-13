# Setting reasons and model preflight

The model preflight and the reason codes of the runner's `cross-ai: setting` lines, as the
ai-kit-cross-ai skill's Call settings and Settings report use them ([`../SKILL.md`](../SKILL.md)).
`--describe` prints the same closed list of reasons.

## Model preflight

An id that fails the runner's syntax floor is refused as `usage` (exit 2) before any spawn (the refusal line names the flag for a flag value, or reads `cross-ai: the model for <runtime> must match <pattern>` for a model baked in CONFIG), and an unusual but valid shape only prints a note; past those, the live preflight checks it: when the runtime's model listing succeeds, an id missing from it ends the call with `bad_model` (exit 69) before any model runs. The runner owns that id: a caller passes it as given and never rewrites it, and only the owner changes it (an `id_carries` suffix included; Reasons). For a runtime whose ids carry a variant suffix (opencode's `#<variant>`) the preflight checks the id without the suffix and prints `cross-ai: <runtime> preflight checks <base id>; the suffix <suffix> is not validated`: a passing preflight never validates the suffix, so read the final `AIKIT-XAI` line for that. When the listing fails the runner prints `cross-ai: <runtime> model list unavailable (<reason>); not preflighted` and runs the id as given, and a runtime with no listing command runs it unchecked. `bad_model` is that missing-id stop only: a variant suffix is never validated, a failed or absent listing is not preflighted, and the settings lines print before the preflight, so a `bad_model` exit 69 can follow them with no model call.

## Skills and MCP servers

Each skill handed with `--skill-path` or `--skill-name` prints `cross-ai: setting skill=<name> applied form=<name|path|prose>` or an `ignored` line with its reason; prose inlines the `SKILL.md` text in a delimited block with its name, path and sha256, before the prompt. For `--mcp-config` only the file path reaches argv and only server names print (one `mcp` line per server). A skill body, the MCP file and an argv file share one size cap, 65536 bytes.

## Reasons

The reasons, a closed list that `--describe` also prints:

| Reason | Meaning |
|---|---|
| `no_form` | the runtime has no flag or id form for the setting |
| `id_carries` | the model id already holds a value, and it wins: changing `--effort` alone keeps it; only the owner removes or replaces that suffix |
| `unverified_form` | an effort, context, skill or MCP form is known but not verified, so it is not fed; a session form is fed even though every one is labelled unverified ("resume not live-probed"), so `session` `applied` never proves the host resumed it |
| `mode_forbids` | the role's confinement forbids it (a session resume in codex review or with `--codex-sandbox`, a pi skill by name, MCP in a review profile that turns MCP off) |
| `no_slot` | an argv-file lane whose file has no placeholder for it |
| `recorded_only` | an escalation flag: echoed, never acted on |
| `no_provider_form` | the id holds a `<prefix>/` part, but the runtime's ids have no provider form, so the prefix is not a provider (a bare id prints no provider line) |
| `bad_value` | a context label outside the form's value kind, or a baked `CONFIG.effort` value outside the level shape |
| `no_herdr` | `--host auto` while herdr is not available |
| `host_failed` | herdr failed; read the `cross-ai: host:` line: `the lane runs headless` (a confirmed failure before the start, one headless run follows) or `the lane may have started, so it is not rerun` (an unclear start, no rerun); the outcome is the last `AIKIT-XAI` line, never a reason to retry |
