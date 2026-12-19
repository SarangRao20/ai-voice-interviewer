"""Opening a WebSocket to the speech service, which sometimes stalls on the handshake."""

import logging

from websockets.asyncio.client import ClientConnection, connect

log = logging.getLogger(__name__)

ATTEMPTS = 3
# A handshake normally takes about 2 s (see docs/providers.md); a stalled one rarely recovers.
OPEN_TIMEOUT_SECONDS = 6


async def open_socket(url: str, headers: dict[str, str]) -> ClientConnection:
    """Retries a stalled or dropped handshake. A refusal, such as a bad key, is raised at once."""
    for attempt in range(1, ATTEMPTS):
        try:
            return await connect(url, additional_headers=headers, max_size=None, open_timeout=OPEN_TIMEOUT_SECONDS)
        except (TimeoutError, OSError) as error:
            log.warning("speech connection attempt %d failed: %r", attempt, error)
    return await connect(url, additional_headers=headers, max_size=None, open_timeout=OPEN_TIMEOUT_SECONDS)
