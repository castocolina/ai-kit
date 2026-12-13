"""Render the generated rules from explicit facts. The advisor never gates a write."""

from __future__ import annotations

from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "assets" / "generated-rules.md"

_KINDS = {
    "multi-user": "This is a multi-user project: concurrency tests on shared state are required.",
    "single-user": "This is a single-user project: concurrency tests on shared state are optional.",
    "pending": "The project kind is pending. Do not claim multi-user or single-user.",
}


def _section(text: str, heading: str) -> str:
    marker = f"## {heading}\n"
    start = text.index(marker) + len(marker)
    rest = text[start:]
    end = rest.find("\n## ")
    body = rest if end < 0 else rest[:end]
    return body.strip() + "\n"


def render(facts: dict) -> str:
    """Deterministic text. Unknown kind, language or GSD status stays pending, never guessed."""
    source = SOURCE.read_text(encoding="utf-8")
    kind = facts.get("kind")
    if kind not in _KINDS:
        kind = "pending"
    language = facts.get("language") or "English"
    gsd = facts.get("gsd")
    tools = tuple(facts.get("tools") or ())
    parts = [
        _section(source, "Instructions"),
        _section(source, "Build"),
        _section(source, "Design"),
        _section(source, "Navigation"),
        f"Confirmed tools: {', '.join(tools) if tools else 'none recorded'}.\n",
        _section(source, "Asking"),
        _section(source, "Writing"),
        _section(source, "Run"),
        _section(source, "Never"),
        _section(source, "Tests"),
        _KINDS[kind] + "\n",
        _section(source, "Language"),
        f"The project's artifact language is {language}.\n",
    ]
    if gsd is True:
        parts.append(_section(source, "GSD"))
    elif gsd is False:
        parts.append("This project is not GSD. Do not add GSD settings or a .planning directory.\n")
    else:
        parts.append(_section(source, "GSD pending"))
    parts.append(_section(source, "Playbooks"))
    return "\n".join(parts)


def advise(facts: dict, result) -> dict:
    """Record the advisor outcome. Missing, low or invalid advice is not a decision."""
    usable = (
        isinstance(result, dict)
        and result.get("confidence") == "high"
        and isinstance(result.get("choice"), str)
    )
    if not usable:
        reason = "no-advisor" if not result else "uncertain-result"
        return {
            "decision": "verify-and-record",
            "gate": False,
            "reason": reason,
            "choice": None,
            "facts": dict(facts),
        }
    return {
        "decision": "advisory",
        "gate": False,
        "reason": "advisor-high",
        "choice": result["choice"],
        "facts": dict(facts),
    }
