"""The speech services one call needs, created per call so tests can substitute fakes."""

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from typing import Protocol, Self

from app.config import Settings
from app.voice.script_audio import ScriptAudio
from app.voice.stt import GnaniStt
from app.voice.tts import GnaniTts


class Recognizer(Protocol):
    def expect(self, terms: list[str]) -> None: ...
    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *_: object) -> None: ...
    async def send(self, frame: bytes) -> None: ...
    async def commit(self) -> None: ...
    def events(self) -> AsyncIterator[dict]: ...


class Synthesizer(Protocol):
    sample_rate: int

    async def connect(self) -> None: ...
    async def close(self) -> None: ...
    def stream(self, text: str) -> AsyncIterator[bytes]: ...


@dataclass(frozen=True, slots=True)
class Providers:
    recognizer: Callable[[], Recognizer]
    synthesizer: Callable[[], Synthesizer]
    script_audio: ScriptAudio = field(default_factory=ScriptAudio)
    # The recogniser's segment-closing silence, reported as part of each reply's latency.
    silence_ms: int = 0


def gnani_providers(settings: Settings) -> Providers:
    return Providers(
        recognizer=lambda: GnaniStt(
            settings.gnani_api_key, settings.stt_model, settings.stt_languages, settings.stt_min_silence_ms
        ),
        synthesizer=lambda: GnaniTts(
            settings.gnani_api_key,
            settings.tts_model,
            settings.tts_voice,
            settings.tts_language,
            settings.tts_sample_rate,
            slow=settings.tts_speed == "slow",
        ),
        silence_ms=settings.stt_min_silence_ms,
    )
