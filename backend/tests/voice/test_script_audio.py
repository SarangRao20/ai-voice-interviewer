import pytest

from app.voice.script_audio import ScriptAudio


async def test_only_complete_audio_is_reused():
    cache = ScriptAudio()
    calls = 0

    async def synthesize(text):
        nonlocal calls
        calls += 1
        yield b"first"
        if calls == 1:
            raise ConnectionError("stream lost")
        yield b"last"

    with pytest.raises(ConnectionError):
        _ = [chunk async for chunk in cache.stream("Question", synthesize)]
    for _ in range(2):
        assert [chunk async for chunk in cache.stream("Question", synthesize)] == [b"first", b"last"]
    assert calls == 2


async def test_prepare_synthesises_each_missing_line_once():
    cache = ScriptAudio()
    spoken = []

    async def synthesize(text):
        spoken.append(text)
        yield text.encode()

    await cache.prepare(["Next question. B", "Closing"], synthesize)
    await cache.prepare(["Next question. B", "Closing"], synthesize)
    assert [chunk async for chunk in cache.stream("Closing", synthesize)] == [b"Closing"]
    assert spoken == ["Next question. B", "Closing"]
