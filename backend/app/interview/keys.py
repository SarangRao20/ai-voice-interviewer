"""Circular API key rotation with per-model cooldowns.

Healthy keys rotate round-robin per model so traffic spreads evenly across spare keys (e.g. 50/50
across two keys). Any key returning 401/403/429 rests for its cooldown period before re-entering
the ring. State is per process (web server and report worker each maintain their own cooldowns).
"""

import time

# A rate limit that names no wait, and a key that is wrong or blocked.
LIMITED_SECONDS = 60.0
REFUSED_SECONDS = 600.0
REFUSALS = (401, 403, 429)

_resting: dict[tuple[str, str], float] = {}
_cursors: dict[str, int] = {}


def ready(keys: list[str], model: str) -> list[str]:
    """Awake keys rotated round-robin for this model; if all rest, the soonest-free key."""
    if not keys:
        return []
    now = time.monotonic()
    awake = [key for key in keys if _resting.get((key, model), 0) <= now]
    if not awake:
        return sorted(keys, key=lambda key: _resting.get((key, model), 0))[:1]
    if len(awake) == 1:
        return awake
    start = _cursors.get(model, 0) % len(awake)
    _cursors[model] = (start + 1) % len(awake)
    return awake[start:] + awake[:start]


def rest(key: str, model: str, status: int, retry_after: str | None = None) -> None:
    try:
        seconds = float(retry_after or "")
    except ValueError:
        seconds = LIMITED_SECONDS if status == 429 else REFUSED_SECONDS
    _resting[key, model] = time.monotonic() + seconds
