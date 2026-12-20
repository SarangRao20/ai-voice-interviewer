"""The call endpoint with fake speech services and a fake agent: real Postgres, no network."""

import asyncio
import json
import time
from collections.abc import AsyncIterator
from contextlib import contextmanager

import pytest
from starlette.websockets import WebSocketDisconnect

from app.interview.domain import Action, Proposal
from app.voice.endpoint import ALREADY_ENDED, NOT_FOUND
from app.voice.providers import Providers
from tests.roles.test_api import ROLE


class FakeRecognizer:
    """Reports a transcript for every two frames of audio."""

    def __init__(self):
        self.frames: list[bytes] = []
        self._events: asyncio.Queue[dict] = asyncio.Queue()

    def expect(self, terms):
        self.terms = terms

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None

    async def commit(self) -> None: ...

    async def send(self, frame: bytes) -> None:
        self.frames.append(frame)
        if len(self.frames) % 2 == 0:
            await self._events.put({"type": "speech_start"})
            await self._events.put({"type": "transcript", "text": "Identity is the token."})

    async def events(self) -> AsyncIterator[dict]:
        while True:
            yield await self._events.get()


class FakeSynthesizer:
    sample_rate = 24000

    async def connect(self) -> None: ...
    async def close(self) -> None: ...

    async def stream(self, text: str) -> AsyncIterator[bytes]:
        yield b"\x01\x00" * 8


class FakeAgent:
    def __init__(self, *proposals: Proposal):
        self.queue = list(proposals)

    async def warm(self) -> None: ...

    async def propose(self, *_) -> Proposal:
        return self.queue.pop(0)


@contextmanager
def call(client, path: str):
    """A call that, on leaving, waits for the server to finish before the test client cancels it.

    Starlette's test client cancels the app right after sending the disconnect. If the endpoint is still
    cleaning up, that cancellation can escape as CancelledError. Real servers do not do this."""
    with client.websocket_connect(path) as socket:
        try:
            yield socket
        finally:
            socket.close()
            deadline = time.monotonic() + 5
            while client.app.state.live_calls and time.monotonic() < deadline:
                time.sleep(0.01)


@pytest.fixture
def interview(recruiter, client):
    """A started interview, plus the clients involved."""
    token = recruiter.post("/api/roles", json=ROLE).json()["token"]
    started = client.post(
        f"/api/public/roles/{token}/interviews", json={"candidate_name": "Asha", "consent": True}
    )
    return started.json()["interview_id"]


@pytest.fixture
def fakes(client):
    def install(*proposals: Proposal):
        client.app.state.agent = FakeAgent(*proposals)
        client.app.state.providers = Providers(recognizer=FakeRecognizer, synthesizer=FakeSynthesizer)

    return install


def read_until(socket, kind: str) -> list[dict | bytes]:
    """Collects messages up to and including the first JSON event of this type."""
    messages = []
    while True:
        message = socket.receive()
        payload = message.get("bytes") or json.loads(message["text"])
        messages.append(payload)
        if isinstance(payload, dict) and payload["type"] == kind:
            return messages


def types(messages) -> list[str]:
    return [m["type"] if isinstance(m, dict) else "audio" for m in messages]


def test_the_call_opens_with_a_greeting(client, interview, fakes):
    fakes()
    with call(client, f"/ws/interviews/{interview}") as socket:
        messages = read_until(socket, "reply_end")
    assert types(messages) == [
        "config",
        "status",
        "clock",
        "question",
        "reply_start",
        "status",
        "audio",
        "reply_end",
    ]
    assert messages[0] == {"type": "config", "playback_sample_rate": 24000}
    assert messages[6][:4] == (1).to_bytes(4, "big")
    assert messages[6][4:] == b"\x01\x00" * 8


def test_microphone_audio_is_reframed_and_answered(client, interview, fakes):
    fakes(Proposal(action=Action.NEXT_QUESTION))
    with call(client, f"/ws/interviews/{interview}") as socket:
        read_until(socket, "reply_end")
        read_until(socket, "status")  # listening
        # 2048 bytes sent as uneven pieces still reach the recogniser as two 1024-byte frames
        socket.send_bytes(b"\x00" * 1500)
        socket.send_bytes(b"\x00" * 548)
        messages = read_until(socket, "caption")
        assert messages[-1] == {"type": "caption", "text": "Identity is the token."}
        follow_up = read_until(socket, "reply_end")
    assert {"type": "question", "index": 1, "total": 1, "text": ROLE["questions"][0]["text"]} not in follow_up


def test_unknown_interview_is_refused(client, fakes):
    fakes()
    with (
        pytest.raises(WebSocketDisconnect) as refused,
        client.websocket_connect("/ws/interviews/00000000-0000-0000-0000-000000000000"),
    ):
        pass
    assert refused.value.code == NOT_FOUND


def test_finishing_ends_the_interview_for_good(client, recruiter, interview, fakes):
    # "Ready", then the introduction, then the role's only question, which ends the call.
    fakes(*[Proposal(action=Action.NEXT_QUESTION)] * 3)
    with call(client, f"/ws/interviews/{interview}") as socket:
        read_until(socket, "reply_end")
        read_until(socket, "status")
        for _ in range(2):
            socket.send_bytes(b"\x00" * 2048)
            read_until(socket, "reply_end")
            read_until(socket, "status")
        socket.send_bytes(b"\x00" * 2048)
        read_until(socket, "ended")
    assert recruiter.get("/api/roles").json()[0]["interview_count"] == 1
    with (
        pytest.raises(WebSocketDisconnect) as refused,
        client.websocket_connect(f"/ws/interviews/{interview}"),
    ):
        pass
    assert refused.value.code == ALREADY_ENDED


def test_candidate_can_end_the_call(client, interview, fakes):
    fakes()
    with call(client, f"/ws/interviews/{interview}") as socket:
        read_until(socket, "reply_end")
        socket.send_text("end")
        read_until(socket, "ended")
    with (
        pytest.raises(WebSocketDisconnect) as refused,
        client.websocket_connect(f"/ws/interviews/{interview}"),
    ):
        pass
    assert refused.value.code == ALREADY_ENDED


def test_refresh_keeps_open_probe_and_review_evidence(client, recruiter, interview, fakes):
    fakes(
        Proposal(action=Action.NEXT_QUESTION),  # ready
        Proposal(action=Action.NEXT_QUESTION),  # after the introduction
        Proposal(
            action=Action.PROBE,
            probe="What about revocation?",
            assessed=True,
            findings=[
                {
                    "point": 1,
                    "turn": 2,
                    "quote": "Identity is the token.",
                    "result": "partial",
                    "reason": "Identifies the token.",
                }
            ],
        )
    )
    path = f"/ws/interviews/{interview}"
    with call(client, path) as ws:
        read_until(ws, "reply_end")
        for _ in range(2):
            ws.send_bytes(bytes(2048))
            read_until(ws, "reply_end")
        ws.send_bytes(bytes(2048))
        read_until(ws, "caption")
        read_until(ws, "reply_end")
    with call(client, path) as ws:
        messages = read_until(ws, "reply_end")
        assert (
            next(m["text"] for m in messages if isinstance(m, dict) and m["type"] == "reply_start")
            == "What about revocation?"
        )
        ws.send_text("end")
        read_until(ws, "ended")
    review_url = f"/api/reviews/{interview}"
    review = recruiter.get(review_url).json()
    assert len(review["transcript"]) == 7
    assert review["criteria"][0]["rating"] == "partial"
    evidence = review["criteria"][0]["evidence"][0]
    turn = next(t for t in review["transcript"] if t["id"] == evidence["turnId"])
    assert evidence["quote"] in turn["text"]
    decision = {"outcome": "Advance", "note": "Discuss revocation in the next round."}
    assert recruiter.post(review_url + "/decision", json=decision).json() == decision
    assert recruiter.get(review_url).json()["decision"] == decision
    from tests.conftest import new_email, register

    register(client, new_email())
    assert client.get(review_url).status_code == 404
    assert client.post(review_url + "/decision", json=decision).status_code == 404
    assert client.get("/api/reviews").json() == []


def test_new_connection_owns_all_future_writes(client, interview, fakes):
    from uuid import UUID, uuid4

    from app.interview import repository

    async def check():
        pool = client.app.state.pool
        older, newer = uuid4(), uuid4()
        candidate = UUID(interview)
        await repository.claim(pool, candidate, older)
        state = await repository.claim(pool, candidate, newer)
        assert state["elapsed"] >= 0
        with pytest.raises(ConnectionError):
            await repository.save(pool, candidate, older, {})
        assert not await repository.mark_ended(pool, candidate, older)
        assert await repository.mark_ended(pool, candidate, newer)

    client.portal.call(check)


def test_expired_disconnected_interview_does_not_restart(client, recruiter, interview, fakes):
    from uuid import UUID

    fakes()
    with call(client, f"/ws/interviews/{interview}") as ws:
        read_until(ws, "reply_end")

    async def expire():
        await client.app.state.pool.execute(
            "UPDATE interviews SET started_at=now()-interval '16 minutes' WHERE id=$1",
            UUID(interview),
        )

    client.portal.call(expire)
    assert any(str(item["id"]) == interview for item in recruiter.get("/api/reviews").json())
    with (
        pytest.raises(WebSocketDisconnect) as refused,
        client.websocket_connect(f"/ws/interviews/{interview}"),
    ):
        pass
    assert refused.value.code == ALREADY_ENDED
