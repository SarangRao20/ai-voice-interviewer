"""The Google ADK agent that proposes the interviewer's next move."""

import asyncio
import logging
import re
from collections.abc import Sequence
from uuid import uuid4

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import ValidationError

from app.interview import evon
from app.interview.assessment import interpret
from app.interview.domain import Action, Progress, Proposal, Script, Turn
from app.interview.prompt import INSTRUCTION, render_context

log = logging.getLogger(__name__)

APP_NAME = "interviewer"
# Used when the model is slow or returns something unusable: keep the interview moving.
FALLBACK = Proposal(action=Action.NEXT_QUESTION, assessed=True)


class InterviewAgent:
    """Stateless per turn: the full context is rendered from our own records on every call, so a
    restarted server continues an interview without any in-memory agent history."""

    def __init__(self, model: BaseLlm, timeout_seconds: float):
        self._timeout = timeout_seconds
        self._model = model
        self._sessions = InMemorySessionService()
        agent = LlmAgent(
            name="interviewer",
            model=model,
            instruction=INSTRUCTION,
            include_contents="none",
        )
        self._runner = Runner(
            agent=agent, app_name=APP_NAME, session_service=self._sessions, auto_create_session=True
        )

    async def warm(self) -> None:
        """Opens the model connection while the call connects, so the first answer does not pay for it."""
        if isinstance(self._model, evon.EvonLlm):
            await evon.warm()

    async def propose(
        self, script: Script, progress: Progress, transcript: Sequence[Turn], remaining_seconds: float
    ) -> Proposal:
        # Explicit requests to hear the question again should also work during a model outage.
        if transcript and transcript[-1].speaker == "candidate":
            clause = re.split(r"[,.;!?।]+", transcript[-1].text.casefold().rstrip(" .!?।"))[-1].strip()
            if clause in {
                "please repeat the question",
                "can you repeat the question",
                "repeat the question",
                "could you repeat that",
                "question repeat karoge",
                "question repeat karo",
            }:
                return Proposal(action=Action.REPEAT)
        context = render_context(script, progress, transcript, remaining_seconds)
        try:
            async with asyncio.timeout(self._timeout):
                text = await self._run(context)
            return interpret(
                evon.observation(text),
                script.questions[progress.question_index],
                list(transcript),
                progress.introducing,
            )
        except (TimeoutError, ValidationError) as error:
            log.warning("agent fallback: %s", type(error).__name__)
        except Exception:
            # A provider outage must not stall a live interview: moving on is always a safe move.
            log.exception("agent fallback: model call failed")
        return FALLBACK

    async def _run(self, context: str) -> str:
        session_id = uuid4().hex
        message = types.Content(role="user", parts=[types.Part(text=context)])
        text = ""
        try:
            async for event in self._runner.run_async(
                user_id=APP_NAME, session_id=session_id, new_message=message
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    text = "".join(part.text or "" for part in event.content.parts)
        finally:
            await self._sessions.delete_session(app_name=APP_NAME, user_id=APP_NAME, session_id=session_id)
        return text
