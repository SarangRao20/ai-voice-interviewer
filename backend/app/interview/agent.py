"""The Google ADK agent that proposes the interviewer's next move."""

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable, Sequence
from uuid import uuid4

import httpx
from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import ValidationError

from app.interview import evon
from app.interview.assessment import Observation, interpret
from app.interview.domain import Action, Progress, Proposal, Script, Turn
from app.interview.prompt import INSTRUCTION, render_context

log = logging.getLogger(__name__)

APP_NAME = "interviewer"
# Used when the model is slow or returns something unusable: keep the interview moving.
FALLBACK = Proposal(action=Action.NEXT_QUESTION, assessed=True)
# httpx drops idle connections after 5 s, and a candidate's answer is longer than that, so every reply
# would open a new TLS connection to the model. Keeping it for 5 minutes removed that cost (docs/providers.md).
KEEPALIVE_SECONDS = 300
WARM_TIMEOUT_SECONDS = 5
BACKUP_TIMEOUT_SECONDS = 4


def gemini(model: str) -> Gemini:
    limits = httpx.Limits(
        max_connections=100, max_keepalive_connections=20, keepalive_expiry=KEEPALIVE_SECONDS
    )
    options = types.HttpOptions(async_client_args={"limits": limits})
    return Gemini(model=model, client_kwargs={"http_options": options})


class InterviewAgent:
    """Stateless per turn: the full context is rendered from our own records on every call, so a
    restarted server continues an interview without any in-memory agent history."""

    def __init__(
        self,
        model: str | BaseLlm,
        timeout_seconds: float,
        backup: Callable[..., Awaitable[str]] | None = None,
    ):
        self._timeout = timeout_seconds
        # Gnani's model (app/interview/evon.py): greets the introduction and covers a failed main model.
        self._backup = backup
        self._model = gemini(model) if isinstance(model, str) else model
        self._sessions = InMemorySessionService()
        agent = LlmAgent(
            name="interviewer",
            model=self._model,
            instruction=INSTRUCTION,
            output_schema=Observation,
            include_contents="none",
            generate_content_config=types.GenerateContentConfig(
                temperature=0.2,
                thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL),
            ),
        )
        self._runner = Runner(
            agent=agent, app_name=APP_NAME, session_service=self._sessions, auto_create_session=True
        )

    async def warm(self) -> None:
        """Opens the model connection while the call connects, so the first answer does not pay for it."""
        if not isinstance(self._model, Gemini):
            return
        try:
            async with asyncio.timeout(WARM_TIMEOUT_SECONDS):
                await self._model.api_client.aio.models.get(model=self._model.model)
        except Exception:
            log.exception("model warm-up failed")  # the first answer then pays for the connection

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

        def read(observation: Observation) -> Proposal:
            question = script.questions[progress.question_index]
            return interpret(observation, question, list(transcript), progress.introducing)

        # The introduction is not assessed, so it goes to Evon first; assessed answers go to it second.
        if progress.introducing and (proposal := await self._ask_backup(context, read)):
            return proposal
        try:
            async with asyncio.timeout(self._timeout):
                text = await self._run(context)
            return read(Observation.model_validate_json(text))
        except (TimeoutError, ValidationError) as error:
            log.warning("agent fallback: %s", type(error).__name__)
        except Exception:
            log.exception("agent fallback: model call failed")
        if not progress.introducing and (proposal := await self._ask_backup(context, read)):
            return proposal
        # A provider outage must not stall a live interview: moving on is always a safe move.
        return FALLBACK

    async def _ask_backup(self, context: str, read: Callable[[Observation], Proposal]) -> Proposal | None:
        if not self._backup:
            return None
        try:
            text = await self._backup(INSTRUCTION + evon.LIVE_SHAPE, context, BACKUP_TIMEOUT_SECONDS)
            return read(evon.observation(text))
        except Exception:
            log.warning("evon unavailable", exc_info=True)
            return None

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
