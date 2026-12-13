"""Host-neutral quota evidence contract; parent integrates the shared Phase 47 policy.

No real host adapter is verified yet. Callers must obtain evidence from a trusted
adapter, not from a reset message or an arbitrary host event.
"""

import importlib.util
from pathlib import Path

_vendor = Path(__file__).resolve().with_name("wake_shared.py")
if _vendor.is_file():
    _shared = importlib.import_module(".wake_shared", __package__)
else:
    _source = Path(__file__).resolve().parents[3] / "tools" / "hooks" / "wake_shared.py"
    _spec = importlib.util.spec_from_file_location(f"{__package__}.wake_shared", _source)
    if _spec is None or _spec.loader is None:
        raise ImportError("cannot load wake shared policy")
    _shared = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_shared)
eligible = _shared.eligible
state_dir = _shared.state_dir
quota_evidence = _shared.quota_evidence


def matches(evidence: object, binding: object, now: int) -> bool:
    """Revalidate the current adapter evidence against the scheduled window."""
    return (
        eligible(evidence, now)
        and isinstance(evidence, dict)
        and isinstance(binding, dict)
        and all(
            binding.get(key) == evidence.get(key) for key in ("source", "account_id", "window_id")
        )
    )
