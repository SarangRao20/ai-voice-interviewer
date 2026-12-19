import pytest

from app.voice import connection


def stalling(monkeypatch, failures: int) -> list[str]:
    calls = []

    async def connect(url, **_):
        calls.append(url)
        if len(calls) <= failures:
            raise TimeoutError("timed out during opening handshake")
        return "socket"

    monkeypatch.setattr(connection, "connect", connect)
    return calls


async def test_a_stalled_handshake_is_tried_again(monkeypatch):
    calls = stalling(monkeypatch, failures=2)
    assert await connection.open_socket("wss://speech", {}) == "socket"
    assert len(calls) == 3


async def test_gives_up_after_the_last_attempt(monkeypatch):
    calls = stalling(monkeypatch, failures=3)
    with pytest.raises(TimeoutError):
        await connection.open_socket("wss://speech", {})
    assert len(calls) == connection.ATTEMPTS
