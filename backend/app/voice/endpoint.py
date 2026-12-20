"""The live call. Wire format, browser to server: binary frames of microphone audio (16 kHz, 16-bit mono PCM).
Server to browser: the JSON events listed in `session.py`, plus

    {"type": "config", "playback_sample_rate": 24000}     first message
    {"type": "status", "status": "connecting"}            while the speech services open

and binary audio frames: 4 bytes big-endian reply id, then 16-bit mono PCM at the playback rate.
"""

import asyncio
import logging
from contextlib import AsyncExitStack
from uuid import UUID, uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.interview import engine, followup, repository
from app.interview.domain import Script
from app.interview.script import build_script
from app.voice.keyterms import keyterms
from app.voice.providers import Providers
from app.voice.session import InterviewSession, fixed_lines
from app.voice.stt import FRAME_BYTES

log = logging.getLogger(__name__)
router = APIRouter()

NOT_FOUND = 4404
ALREADY_ENDED = 4409


class EndInterview(Exception):
    pass


class SocketOutbox:
    def __init__(self, socket: WebSocket):
        self._socket = socket

    async def event(self, payload: dict) -> None:
        await self._socket.send_json(payload)

    async def audio(self, reply_id: int, pcm: bytes) -> None:
        await self._socket.send_bytes(reply_id.to_bytes(4, "big") + pcm)


@router.websocket("/ws/interviews/{interview_id}")
async def interview_socket(socket: WebSocket, interview_id: UUID) -> None:
    state = socket.app.state
    connection_id = uuid4()
    interview = await repository.claim(state.pool, interview_id, connection_id)
    if interview is None:
        exists = await state.pool.fetchval("SELECT 1 FROM interviews WHERE id=$1", interview_id)
        await socket.close(code=ALREADY_ENDED if exists else NOT_FOUND)
        return

    await socket.accept()
    state.live_calls += 1
    outbox = SocketOutbox(socket)
    synthesizer = state.providers.synthesizer()
    recognizer = state.providers.recognizer()
    script = build_script(interview)
    recognizer.expect(keyterms(script))
    remaining = max(0, script.duration_seconds - interview["elapsed"])
    deadline = asyncio.get_running_loop().time() + remaining

    async def finish():
        if not await repository.mark_ended(state.pool, interview_id, connection_id):
            raise ConnectionError("Interview continued on another connection")
        await followup.thank_candidate(state.pool, interview_id)

    async def save(checkpoint):
        try:
            await repository.save(state.pool, interview_id, connection_id, checkpoint)
        except Exception:
            await _close_quietly(socket)
            raise

    session = InterviewSession(
        script,
        state.agent,
        synthesizer,
        outbox,
        on_end=finish,
        checkpoint=interview["checkpoint"],
        save=save,
        elapsed=interview["elapsed"],
        script_audio=state.providers.script_audio,
        silence_ms=state.providers.silence_ms,
    )
    await outbox.event({"type": "config", "playback_sample_rate": synthesizer.sample_rate})
    await outbox.event({"type": "status", "status": "connecting"})
    # Off the critical path: open the model connection and synthesise the fixed lines while the call connects.
    warm_up = [
        asyncio.create_task(state.agent.warm()),
        asyncio.create_task(_prepare_script_audio(state.providers, script)),
    ]

    try:
        if remaining <= 0:
            raise EndInterview()
        async with AsyncExitStack() as providers:
            async with asyncio.TaskGroup() as setup:
                setup.create_task(providers.enter_async_context(recognizer))
                setup.create_task(synthesizer.connect())
            await outbox.event(
                {"type": "clock", "seconds": max(0, int(deadline - asyncio.get_running_loop().time()))}
            )
            async with asyncio.TaskGroup() as tasks:
                tasks.create_task(_forward_microphone(socket, recognizer, session))
                tasks.create_task(_forward_recognition(recognizer, session))
                tasks.create_task(session.start())
                tasks.create_task(_enforce_deadline(deadline - asyncio.get_running_loop().time()))
    except* EndInterview:
        try:
            await session.end()
        except WebSocketDisconnect:
            pass  # The browser can leave after sending end, before its acknowledgement.
    except* WebSocketDisconnect:
        pass
    except* Exception:
        log.exception("interview call failed")
    finally:
        for task in warm_up:
            task.cancel()
        await asyncio.gather(*warm_up, return_exceptions=True)
        await session.close()
        await synthesizer.close()
        await _close_quietly(socket)
        state.live_calls -= 1


async def _prepare_script_audio(providers: Providers, script: Script) -> None:
    """Uses its own speech connection: the call's connection must stay free for the reply being spoken."""
    synthesizer = providers.synthesizer()
    try:
        lines = [*fixed_lines(), *engine.scripted_lines(script)]
        await providers.script_audio.prepare(lines, synthesizer.stream)
    except Exception:
        log.exception("preparing script audio failed")  # those lines are then synthesised when spoken
    finally:
        await synthesizer.close()


async def _enforce_deadline(seconds: float) -> None:
    await asyncio.sleep(seconds)
    raise EndInterview()


async def _forward_microphone(socket: WebSocket, recognizer, session: InterviewSession) -> None:
    """Passes microphone audio to the recogniser in the exact frame size it requires."""
    pending = bytearray()
    while True:
        message = await socket.receive()
        if message["type"] == "websocket.disconnect":
            raise WebSocketDisconnect(message["code"])
        if message.get("text") == "end":
            raise EndInterview()
        if message.get("text") == "done":
            await recognizer.commit()
            session.finish_answer()
            continue
        if message.get("text") in ("hold:on", "hold:off"):
            session.set_hold(message["text"] == "hold:on")
            continue
        if message.get("bytes") is None:
            await socket.close(code=1003)
            raise WebSocketDisconnect(1003)
        pending += message["bytes"]
        while len(pending) >= FRAME_BYTES:
            await recognizer.send(bytes(pending[:FRAME_BYTES]))
            del pending[:FRAME_BYTES]


async def _forward_recognition(recognizer, session: InterviewSession) -> None:
    async for event in recognizer.events():
        match event.get("type"):
            case "speech_start":
                await session.on_speech_start()
            case "transcript":
                session.on_transcript(event.get("text", ""), event.get("latency"))

    raise ConnectionError("speech recognition stream ended")


async def _close_quietly(socket: WebSocket) -> None:
    try:
        await socket.close()
    except (RuntimeError, WebSocketDisconnect):
        pass  # already closed
