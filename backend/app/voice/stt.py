"""Gnani realtime speech-to-text over WebSocket (docs: https://docs.gnani.ai/api/STT/stt-websocket.md)."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Self

from websockets.asyncio.client import ClientConnection

from app.voice.connection import open_socket

log = logging.getLogger(__name__)

URL = "wss://api.vachana.ai/stt/v3/stream"
SAMPLE_RATE = 16_000
# The service accepts exactly 512 samples of 16-bit mono PCM per frame: 32 ms of audio.
FRAME_BYTES = 1024
FRAME_SECONDS = FRAME_BYTES / 2 / SAMPLE_RATE
# The service closes a session at 15 minutes, and after 60 s without speech. An interview can run longer,
# so an old session is replaced just after a transcript, and one the service closes is opened again.
RENEW_AFTER_SECONDS = 13 * 60
CLOSED = "Session closed"


class GnaniStt:
    """One streaming session. Send PCM frames in; read speech_start and transcript events out."""

    def __init__(self, api_key: str, model: str, languages: str, min_silence_ms: int = 500):
        self._headers = {
            "x-api-key-id": api_key,
            "model": model,
            "language_code": languages,
            "format": "codemix",
            "x-sample-rate": str(SAMPLE_RATE),
            "x-min-silence-ms": str(min_silence_ms),
        }
        self._socket: ClientConnection | None = None
        self._opened_at = 0.0
        self._send_lock = asyncio.Lock()

    def expect(self, terms: list[str]) -> None:
        """Set before connecting."""
        self._headers["keyterms"] = json.dumps(terms)

    async def __aenter__(self) -> Self:
        self._socket = await open_socket(URL, self._headers)
        try:
            ready = json.loads(await self._socket.recv())
            if ready.get("type") != "connected":
                raise ConnectionError(f"speech-to-text refused the session: {ready}")
        except BaseException:
            # A cancelled handshake never enters the context manager.
            await self._socket.close()
            raise
        self._opened_at = time.monotonic()
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._socket:
            await self._socket.close()

    async def send(self, frame: bytes) -> None:
        if len(frame) != FRAME_BYTES:
            raise ValueError(f"frames must be {FRAME_BYTES} bytes, got {len(frame)}")
        await self._send(frame)

    async def commit(self) -> None:
        """End the open utterance now instead of waiting for silence."""
        await self._send(json.dumps({"type": "commit"}))

    async def _send(self, message: bytes | str) -> None:
        async with self._send_lock:
            await self._socket.send(message)

    async def events(self) -> AsyncIterator[dict]:
        while True:
            closed = False
            async for message in self._socket:
                event = json.loads(message)
                if event.get("type") == "error":
                    if CLOSED not in str(event.get("message")):
                        raise ConnectionError(f"speech-to-text error: {event.get('message')}")
                    closed = True
                    break
                yield event
                if event.get("type") == "transcript" and time.monotonic() - self._opened_at > RENEW_AFTER_SECONDS:
                    closed = True
                    break
            if not closed:
                return
            log.info("renewing the speech-to-text session")
            # Backpressure the microphone reader until the new socket acknowledges the handshake.
            async with self._send_lock:
                await self._socket.close()
                await self.__aenter__()
