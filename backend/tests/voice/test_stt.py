import asyncio
import json

from app.voice import stt


class Socket:
    def __init__(self, *messages):
        self.messages = [json.dumps(message) for message in ({"type": "connected"}, *messages)]

    async def recv(self):
        return self.messages.pop(0)

    async def close(self): ...

    async def __aiter__(self):
        while self.messages:
            yield self.messages.pop(0)


async def test_a_session_the_service_closes_is_opened_again(monkeypatch):
    sockets = [
        Socket({"type": "error", "message": "Session closed: maximum duration of 15 minutes exceeded."}),
        Socket({"type": "transcript", "text": "still here"}),
    ]

    async def open_socket(*_):
        return sockets.pop(0)

    monkeypatch.setattr(stt, "open_socket", open_socket)
    async with stt.GnaniStt("key", "model", "en") as recognizer:
        assert [event["text"] async for event in recognizer.events()] == ["still here"]


async def test_audio_and_commit_wait_for_renewal_handshake(monkeypatch):
    connecting = asyncio.Event()
    ready = asyncio.Event()
    sent = []

    class Replacement(Socket):
        async def recv(self):
            connecting.set()
            await ready.wait()
            return await super().recv()

        async def send(self, message):
            assert ready.is_set()
            sent.append(message)

    sockets = [Socket({"type": "transcript", "text": "first"}), Replacement()]

    async def open_socket(*_):
        return sockets.pop(0)

    monkeypatch.setattr(stt, "open_socket", open_socket)
    monkeypatch.setattr(stt, "RENEW_AFTER_SECONDS", -1)
    async with stt.GnaniStt("key", "model", "en") as recognizer:
        events = recognizer.events()
        assert (await anext(events))["text"] == "first"
        renewal = asyncio.create_task(anext(events, None))
        await asyncio.wait_for(connecting.wait(), 1)
        frame = bytes(stt.FRAME_BYTES)
        audio = asyncio.create_task(recognizer.send(frame))
        commit = asyncio.create_task(recognizer.commit())
        await asyncio.sleep(0)
        assert not audio.done() and not commit.done()
        ready.set()
        await asyncio.wait_for(asyncio.gather(renewal, audio, commit), 1)
        assert sent == [frame, json.dumps({"type": "commit"})]
