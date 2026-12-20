"""The Google ADK agent that proposes the interviewer's next move."""

import asyncio
import logging
import re
from collections.abc import Sequence
from uuid import uuid4

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import ValidationError

from app.interview import engine, llm
from app.interview.assessment import interpret, non_answer, substantial
from app.interview.domain import Action, Progress, Proposal, Question, Script, Turn
from app.interview.gemini import LIVE_CONFIG
from app.interview.prompt import INSTRUCTION, render_context

log = logging.getLogger(__name__)

APP_NAME = "interviewer"
# Used when the model is slow or returns something unusable: keep the interview moving.
FALLBACK = Proposal(action=Action.NEXT_QUESTION, evaluation_pending=True)
WARM_TIMEOUT_SECONDS = 5


class InterviewAgent:
    """Stateless per turn: the full context is rendered from our own records on every call, so a
    restarted server continues an interview without any in-memory agent history."""

    def __init__(self, model: BaseLlm, timeout_seconds: float, *backups: BaseLlm):
        self._timeout = timeout_seconds
        self._models = (model, *backups)
        self._sessions = InMemorySessionService()
        self._runners = [self._runner(each) for each in self._models]

    def _runner(self, model: BaseLlm) -> Runner:
        agent = LlmAgent(
            name="interviewer",
            model=model,
            instruction=INSTRUCTION,
            include_contents="none",
            generate_content_config=LIVE_CONFIG,
        )
        return Runner(
            agent=agent, app_name=APP_NAME, session_service=self._sessions, auto_create_session=True
        )

    async def warm(self) -> None:
        """Opens the model connections while the call connects, so the first answer does not pay for it."""
        await llm.warm()
        for model in self._models:
            if isinstance(model, Gemini):
                try:
                    async with asyncio.timeout(WARM_TIMEOUT_SECONDS):
                        await model.api_client.aio.models.get(model=model.model)
                except Exception:
                    log.exception("model warm-up failed")  # its first answer then pays for the connection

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
        deadline = asyncio.get_running_loop().time() + min(self._timeout, max(0, remaining_seconds))
        for runner in self._runners:
            if asyncio.get_running_loop().time() >= deadline:
                break
            try:
                async with asyncio.timeout_at(deadline):
                    text = await self._run(runner, context)
                question = script.questions[progress.question_index]
                observation = llm.observation(text)
                proposal = interpret(
                    observation, question, list(transcript), progress.introducing or progress.wrapping_up
                )
                if (
                    observation.intent == "answer" and proposal.assessed and proposal.points
                    and proposal.action is Action.NEXT_QUESTION and not progress.probes_used
                    and transcript and substantial(transcript[-1].text) and not non_answer(transcript[-1].text)
                    and not question.section and engine.can_probe(script, progress, remaining_seconds)
                ):
                    supported = {item["point"] for item in proposal.findings if item["result"] == "supported"}
                    missing = [i for i in range(1, proposal.points + 1) if i not in supported]
                    if missing:
                        return await self._recover_probe(
                            runner, context, deadline, question, transcript, proposal, missing[0]
                        )
                return proposal
            except (TimeoutError, ValidationError) as error:
                log.warning("agent fallback: %s", type(error).__name__)
            except Exception:
                log.exception("agent fallback: model call failed")
        # A provider outage must not stall a live interview: moving on is always a safe move.
        return FALLBACK

    async def _recover_probe(
        self, runner: Runner, context: str, deadline: float, question: Question,
        transcript: Sequence[Turn], original: Proposal, point: int,
    ) -> Proposal:
        """One bounded ADK retry for a missing first probe. Keep the original assessment."""
        feedback = (
            f"Your first response left point {point} open without a usable follow-up. "
            "Ask one simple practical question about it, anchored in exact words from the latest answer. "
            "Do not name the expected solution. Return intent answer, probe, basis, depth and empty findings. "
            "If there is no relevant detail to build on, leave probe empty."
        )
        try:
            async with asyncio.timeout_at(min(deadline, asyncio.get_running_loop().time() + 1.2)):
                text = await self._run(runner, context + "\n\n" + feedback)
                revised = llm.observation(text)
                if revised.intent != "answer":
                    return original
                probe = interpret(revised.model_copy(update={"findings": [], "stretch": False}), question, list(transcript))
                if probe.action is Action.PROBE:
                    return original.model_copy(update={"action": Action.PROBE, "probe": probe.probe, "depth": probe.depth})
        except Exception:
            log.info("No replacement follow-up available", exc_info=True)
        return original

    async def _run(self, runner: Runner, context: str) -> str:
        session_id = uuid4().hex
        message = types.Content(role="user", parts=[types.Part(text=context)])
        text = ""
        try:
            async for event in runner.run_async(
                user_id=APP_NAME, session_id=session_id, new_message=message
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    text = "".join(part.text or "" for part in event.content.parts)
        finally:
            await self._sessions.delete_session(app_name=APP_NAME, user_id=APP_NAME, session_id=session_id)
        return text
