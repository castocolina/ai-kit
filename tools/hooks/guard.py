"""Classify complex shell commands and encode fixture-proven guard decisions."""

import re

from advisor_core import _command_tokens, _command_words

_SEPARATORS = {"&&", "||", ";", "|"}
_OPTIONS = "Drop the cd, use absolute paths, write a script under tmp/, or split the call."


def _token_reason(token):
    if token.startswith("'"):
        return None
    if token.startswith('"'):
        if re.search(r"(?<!\\)\$\(|(?<!\\)`", token):
            return "uses command substitution"
        return None
    if "<<" in token and "<<<" not in token:
        return "uses a heredoc"
    if "(" in token or ")" in token or "`" in token:
        return "uses a subshell or command substitution"
    return None


def reason(command, segment_threshold=3):
    """Return a reason for a complex command, or None for a passing command."""
    if not isinstance(command, str):
        return None
    tokens = _command_tokens(command)
    if not tokens:
        return None
    if any(name == "cd" for name, _ in _command_words(tokens)):
        return "changes directory"
    for token in tokens:
        why = _token_reason(token)
        if why:
            return why
    operators = [token for token in tokens if token in _SEPARATORS]
    if operators and ">>" in tokens:
        return "appends output in a chain"
    if not isinstance(segment_threshold, int) or isinstance(segment_threshold, bool):
        segment_threshold = 3
    return "chains multiple commands" if len(operators) + 1 >= max(2, segment_threshold) else None


# Fixture-proven adapters and separate trust inputs are part of the public API.
def evaluate(command, action="advise", adapter="", proven=(), *, trusted=False,  # pylint: disable=too-many-arguments
             segment_threshold=3):
    """Return (action, message); a project setting alone cannot authorize a decision."""
    why = reason(command, segment_threshold)
    if not why:
        return "none", ""
    if action not in ("deny", "ask") or not trusted or adapter not in proven:
        action = "advise"
    return action, f"ai-kit guard: command {why}. {_OPTIONS}"


def encode(action, message, adapter):
    """Encode a decision or context using documented host response shapes."""
    if action not in ("advise", "deny", "ask") or not message:
        return {}
    if adapter == "claude":
        output = {"hookEventName": "PreToolUse"}
        if action in ("deny", "ask"):
            output.update(permissionDecision=action, permissionDecisionReason=message)
        else:
            output["additionalContext"] = message
        return {"hookSpecificOutput": output}
    if adapter == "cursor" and action in ("deny", "ask"):
        return {"permission": action, "agent_message": message}
    return {"additional_context": message}
