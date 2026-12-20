"""Gnani streaming text-to-speech over WebSocket (docs: https://docs.gnani.ai/api/TTS/tts-websocket.md).

Opening a connection takes about 2 s; a request on an open one starts audio in about 0.4 s
(see docs/providers.md). So one connection is opened ahead of time and reused for every reply.
"""

import asyncio
import base64
import json
from collections.abc import AsyncIterator

from websockets.asyncio.client import ClientConnection

from app.voice.connection import open_socket

URL = "wss://api.vachana.ai/api/v1/tts"


FRAME_TIMEOUT_SECONDS = 5


class GnaniTts:
    """Streams raw 16-bit mono PCM, one request at a time over a reused connection.

    The service has no cancel message. Leaving `stream` early (for example when the candidate interrupts)
    closes the connection, because unread audio for the old request would otherwise arrive first on the next.
    Call `connect` again right away so the next reply does not pay for a new handshake.
    """

    def __init__(self, api_key: str, model: str, voice: str, language: str, sample_rate: int, *, slow: bool = False):
        self.sample_rate = sample_rate
        self._headers = {"X-API-Key-ID": api_key}
        self._request = {
            "model": model,
            "voice": voice,
            "language": language,
            "audio_config": {"sample_rate": sample_rate, "container": "raw", "encoding": "pcm_s16le"},
        }
        if slow and model in {"timbre-v3.0", "timbre-v2.5"}:
            self._request["speed"] = 0.8 if model == "timbre-v3.0" else 0.9
        self._socket: ClientConnection | None = None

    async def connect(self) -> None:
        if self._socket is None:
            self._socket = await open_socket(URL, self._headers)

    async def close(self) -> None:
        socket, self._socket = self._socket, None
        if socket:
            await socket.close()

    async def stream(self, text: str) -> AsyncIterator[bytes]:
        await self.connect()
        finished = False
        try:
            async with asyncio.timeout(FRAME_TIMEOUT_SECONDS):
                await self._socket.send(json.dumps({**self._request, "text": text}))
            while True:
                async with asyncio.timeout(FRAME_TIMEOUT_SECONDS):
                    message = await self._socket.recv()
                event = json.loads(message)
                match event.get("type"):
                    case "audio":
                        if audio := event["data"]["audio"]:
                            yield base64.b64decode(audio)
                    # Each request ends with two "complete" messages: the last audio frame (with "data"),
                    # then a summary without it. Only the second means the connection is free again.
                    case "complete" if "data" not in event:
                        finished = True
                        return
                    case "error":
                        raise ConnectionError(f"text-to-speech error: {event.get('message')}")
        finally:
            if not finished:
                await self.close()
