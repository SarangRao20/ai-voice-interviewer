import asyncio

import pytest

from app.voice import tts


async def test_stalled_audio_frame_releases_socket(monkeypatch):
    class Stalled:
        closed = False

        async def send(self, payload):
            pass

        async def recv(self):
            await asyncio.Event().wait()

        async def close(self):
            self.closed = True

    monkeypatch.setattr(tts, "FRAME_TIMEOUT_SECONDS", 0.01)
    voice = tts.GnaniTts("", "", "", "", 24000)
    socket = voice._socket = Stalled()
    with pytest.raises(TimeoutError):
        await anext(voice.stream("Could you repeat that?"))
    assert socket.closed and voice._socket is None
