"""Real Gnani round trip with timings: speak a sentence with TTS at 16 kHz, then transcribe it with STT.

Run: uv run --env-file .env python -m probes.voice_roundtrip [output.wav]
"""

import asyncio
import sys
import time
import wave

from app.config import settings
from app.voice.stt import FRAME_BYTES, FRAME_SECONDS, SAMPLE_RATE, GnaniStt
from app.voice.tts import GnaniTts

TEXT = "The role was in the JWT. Actually no, the JWT only had the user ID, and the server read the role from the database."


def ms(since: float) -> str:
    return f"{(time.perf_counter() - since) * 1000:.0f} ms"


async def speak() -> bytes:
    tts = GnaniTts(
        settings.gnani_api_key, settings.tts_model, settings.tts_voice, settings.tts_language, SAMPLE_RATE
    )
    started = time.perf_counter()
    await tts.connect()
    print(f"tts connected: {ms(started)}")
    try:
        for attempt in ("first", "second"):
            started = time.perf_counter()
            chunks = []
            async for chunk in tts.stream(TEXT):
                if not chunks:
                    print(f"tts {attempt} request, first audio: {ms(started)}")
                chunks.append(chunk)
            audio = b"".join(chunks)
            print(
                f"tts {attempt} request, complete: {ms(started)} for {len(audio) / 2 / SAMPLE_RATE:.1f} s of audio"
            )
    finally:
        await tts.close()
    return audio


async def transcribe(pcm16k: bytes) -> None:
    stt = GnaniStt(settings.gnani_api_key, settings.stt_model, settings.stt_languages)
    started = time.perf_counter()
    async with stt:
        print(f"stt connected: {ms(started)}")
        silence = bytes(FRAME_BYTES) * 40  # 1.3 s, so the service's silence detector closes the utterance
        audio = pcm16k + bytes(-len(pcm16k) % FRAME_BYTES) + silence
        speech_end = len(pcm16k) / 2 / SAMPLE_RATE

        async def send() -> None:
            for offset in range(0, len(audio), FRAME_BYTES):
                await stt.send(audio[offset : offset + FRAME_BYTES])
                await asyncio.sleep(FRAME_SECONDS)

        sender = asyncio.create_task(send())
        streaming_started = time.perf_counter()
        async for event in stt.events():
            elapsed = time.perf_counter() - streaming_started
            if event["type"] == "transcript":
                print(f"stt transcript {elapsed - speech_end:+.2f} s after speech ended: {event['text']!r}")
                print(
                    f"    service-reported latency {event.get('latency')} ms, language {event.get('detected_language_code')}"
                )
                break
            print(f"stt {event['type']} at {elapsed:.2f} s")
        sender.cancel()


async def main() -> None:
    audio = await speak()
    if len(sys.argv) > 1:
        with wave.open(sys.argv[1], "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(SAMPLE_RATE)
            file.writeframes(audio)
    await transcribe(audio)


asyncio.run(main())
