import httpx
import pytest

from app.config import settings
from app.interview import keys, llm


@pytest.fixture(autouse=True)
def rested():
    keys._resting.clear()
    keys._cursors.clear()


def test_circular_round_robin_spreads_requests_across_healthy_keys():
    assert keys.ready(["k1", "k2"], "m") == ["k1", "k2"]
    assert keys.ready(["k1", "k2"], "m") == ["k2", "k1"]
    assert keys.ready(["k1", "k2"], "m") == ["k1", "k2"]
    # Separate cursor per model.
    assert keys.ready(["g1", "g2"], "gemini") == ["g1", "g2"]
    assert keys.ready(["g1", "g2"], "gemini") == ["g2", "g1"]


def test_a_limited_key_rests_for_one_model_only():
    keys.rest("a", "m", 429)
    assert keys.ready(["a", "b"], "m") == ["b"]
    assert keys.ready(["a", "b"], "other") == ["a", "b"]


def test_when_every_key_rests_the_soonest_free_one_is_tried():
    keys.rest("a", "m", 429, "90")
    keys.rest("b", "m", 429, "5")
    assert keys.ready(["a", "b"], "m") == ["b"]


async def test_a_rate_limit_moves_to_the_next_key(monkeypatch):
    used = []

    def answer(request: httpx.Request) -> httpx.Response:
        used.append(request.headers["Authorization"])
        if used[-1] == "Bearer first":
            return httpx.Response(429, headers={"retry-after": "30"})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(answer))
    monkeypatch.setattr(llm, "_client", lambda: client)
    for name, value in (("groq_api_key", ""), ("groq_api_key_1", "first"), ("groq_api_key_2", "second")):
        monkeypatch.setattr(settings, name, value)
    for _ in range(2):
        assert await llm._complete("m", "system", "user", 5, 50, 0) == '{"ok": true}'
    assert used == ["Bearer first", "Bearer second", "Bearer second"]
