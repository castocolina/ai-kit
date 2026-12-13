<!-- ai-kit:playbook sha256=ec86a11fcbd15a00abc25ffc42c8c2433b8881655efc6aaa104ceb766691fbd8 -->
# Delegation

Split work into pieces of about 20 to 30 minutes, each with one verifiable
result. The brief header in [delegation-brief.md](delegation-brief.md) is part
of every brief.

1. State the slice: one result, how to verify it, and a time estimate. Do not
   hand a slice with several independent results.
2. Copy the complete header from [delegation-brief.md](delegation-brief.md)
   to the top of the brief without shortening it.
3. Do not spawn an extra reviewer unless the brief asks for one.
4. Tell the owner what is running: one line per agent and one line per shell,
   with its task and the directory it uses.
5. Use decisions-advisor for advice and decisions-classifier when available;
   never ask jev directly. Ask about setup once only. If unavailable, decide
   without blocking and note that the backend was not used.
6. On failure, rerun only the failing target. Run the full suite once, at the
   end of the slice, not after every fix.
7. Stop and report when a step passes twice its estimate. Do not keep going.

## When an external run fails

The runner owns its retry ladder. The agent does not switch harness, provider
or model because a run failed, and does not fall back to another CLI because
the first hit a quota.

1. Retry in the same session once, with the same command.
2. Then retry once in a new session, still the same harness, provider and model.
3. Then stop and report the evidence (exit code, last output lines, which
   retry was used).

A background run that returns killed with little output gets a foreground
probe first: the same command, a time limit, and its output file polled for
growth. Steady growth means slow: raise the timeout and do not treat it as a
failure. No growth, or a quota or authentication message, is a real failure.
Only then decide on a retry. The probe stays in the foreground and stays
bounded.
