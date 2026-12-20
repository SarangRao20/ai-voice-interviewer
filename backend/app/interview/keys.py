"""Spare API keys. A key that is refused rests for a while and the next one takes the request.

The rest is per model, because providers count each model's quota on its own. It is kept in this process:
the web server and the report worker each learn for themselves.
"""

import time

# A rate limit that names no wait, and a key that is wrong or blocked.
LIMITED_SECONDS = 60.0
REFUSED_SECONDS = 600.0
REFUSALS = (401, 403, 429)

_resting: dict[tuple[str, str], float] = {}


def ready(keys: list[str], model: str) -> list[str]:
    """The keys worth trying, in the listed order. When all are resting, the one that is free soonest."""
    now = time.monotonic()
    awake = [key for key in keys if _resting.get((key, model), 0) <= now]
    return awake or sorted(keys, key=lambda key: _resting.get((key, model), 0))[:1]


def rest(key: str, model: str, status: int, retry_after: str | None = None) -> None:
    try:
        seconds = float(retry_after or "")
    except ValueError:
        seconds = LIMITED_SECONDS if status == 429 else REFUSED_SECONDS
    _resting[key, model] = time.monotonic() + seconds
