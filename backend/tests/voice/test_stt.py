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
