"""Gnani realtime speech-to-text over WebSocket (docs: https://docs.gnani.ai/api/STT/stt-websocket.md)."""

import json
from collections.abc import AsyncIterator
from typing import Self

from websockets.asyncio.client import ClientConnection

from app.voice.connection import open_socket

URL = "wss://api.vachana.ai/stt/v3/stream"
SAMPLE_RATE = 16_000
# The service accepts exactly 512 samples of 16-bit mono PCM per frame: 32 ms of audio.
FRAME_BYTES = 1024
FRAME_SECONDS = FRAME_BYTES / 2 / SAMPLE_RATE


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
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._socket:
            await self._socket.close()

    async def send(self, frame: bytes) -> None:
        if len(frame) != FRAME_BYTES:
            raise ValueError(f"frames must be {FRAME_BYTES} bytes, got {len(frame)}")
        await self._socket.send(frame)

    async def commit(self) -> None:
        """End the open utterance now instead of waiting for silence."""
        await self._socket.send(json.dumps({"type": "commit"}))

    async def events(self) -> AsyncIterator[dict]:
        async for message in self._socket:
            event = json.loads(message)
            if event.get("type") == "error":
                raise ConnectionError(f"speech-to-text error: {event.get('message')}")
            yield event
