# No way to ask (spec-config headless stop)

Read this only when the host has no structured-question tool and no plain conversation with the user (a subagent, a print-mode or other headless run). Every later step needs the owner's answers, so the run stops after Step 1's two detection commands: it writes no config, cache or trust record (no runtimes snapshot, no catalog), makes no scratch folder (Step 0 makes it only on first need), and never answers a question for the owner. The detection commands themselves run each CLI's listing: `detect-runtimes` may create ai-kit's cache folder (an empty private working directory for the listing, removed after it), and a CLI may update its own files while it lists models; no ai-kit record is written.

Print this block, filling `<runtime-id>` and `<n>` from the `detect-runtimes` output (one entry per installed runtime: its listed model count, `listing failed`, or `no listing`; claude's ids come from the catalog or a dated fallback, not a listing, so write `<n> models (catalog)` or `<n> models (dated fallback)` as its `models_source` says; `none` when nothing is installed):

    ai-kit-spec-config cannot ask here; no config, cache or trust record was written.
    Installed runtimes: <runtime-id>: <n> models listed, <runtime-id>: listing failed, <runtime-id>: no listing
    Questions it would ask:
      1. Where to write the config, and whether to replace an existing roster.
      2. Which installed runtimes to use for review, and which for execute.
      3. Which proposed models to keep for each purpose, one confirmation per set.
      4. For each chosen zero-price model: its data-use note and whether to send project content to it, then whether it is usage-limited.
      5. For each chosen lane: its vendor when no prefix gives it, whether to run its live test call, its effort and an optional strength tag.
      6. Whether to register a session-default lane, and for which role.
      7. The priority order of the review lanes and of the execute lanes, and whether a task may run on this session's own model when no execute lane is available.
      8. The escalation flags, for each execute lane that has a lane ranked above it.
      9. The mode, the strategy of a local config and the timeout tiers.
     10. Whether to sort installed skills that have no role yet.
    A person must run ai-kit-spec-config.

Then stop.
