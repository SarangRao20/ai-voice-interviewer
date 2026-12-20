"""Stateful multi-node Google ADK interviewer agent (strictly 1 LLM call per turn).

Dialogue state lives in PostgreSQL checkpoints and is re-rendered cleanly on every turn, so
a server redeploy or browser refresh resumes seamlessly without in-memory agent history.
"""

import asyncio
import logging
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
from app.interview.assessment import interpret
from app.interview.domain import Action, Progress, Proposal, Question, Script, Turn
from app.interview.gemini import LIVE_CONFIG
from app.interview.nodes import NODES, NodeName, render_node_context, select_node
from app.interview.router_rules import pre_route, safe_fallback

log = logging.getLogger(__name__)

APP_NAME = "interviewer"
# Used when the model is slow or returns something unusable on a normal answer.
FALLBACK = Proposal(action=Action.NEXT_QUESTION, evaluation_pending=True)
WARM_TIMEOUT_SECONDS = 5


class InterviewAgent:
    """Routes each turn deterministically to one focused ADK node, executing at most 1 LLM call."""

    def __init__(self, model: BaseLlm, timeout_seconds: float, *backups: BaseLlm):
        self._timeout = timeout_seconds
        self._models = (model, *backups)
        self._sessions = InMemorySessionService()
        # One cached ADK Runner per (node_name, model) so we pay zero setup cost per turn.
        self._runners: dict[NodeName, list[Runner]] = {
            name: [self._runner(spec, each) for each in self._models]
            for name, spec in NODES.items()
        }

    def _runner(self, spec, model: BaseLlm) -> Runner:
        agent = LlmAgent(
            name=f"interviewer_{spec.name}",
            model=model,
            instruction=spec.instruction,
            include_contents="none",
            generate_content_config=LIVE_CONFIG,
        )
        return Runner(
            agent=agent, app_name=APP_NAME, session_service=self._sessions, auto_create_session=True
        )

    async def warm(self) -> None:
        """Opens model connections while the call connects so the first answer does not pay for it."""
        await llm.warm()
        for model in self._models:
            if isinstance(model, Gemini):
                try:
                    async with asyncio.timeout(WARM_TIMEOUT_SECONDS):
                        await model.api_client.aio.models.get(model=model.model)
                except Exception:
                    log.exception("model warm-up failed")

    async def propose(
        self, script: Script, progress: Progress, transcript: Sequence[Turn], remaining_seconds: float
    ) -> Proposal:
        said = transcript[-1].text if transcript and transcript[-1].speaker == "candidate" else ""
        route = pre_route(said, progress) if said else None
        if route and route.immediate is not None:
            return route.immediate

        pre_intent = route.intent if route else None
        node = select_node(progress, pre_intent)
        context = render_node_context(node, script, progress, transcript, remaining_seconds, pre_intent)
        question = _current(script, progress)
        deadline = asyncio.get_running_loop().time() + min(self._timeout, max(0, remaining_seconds))

        # Strictly 1 LLM call per turn on the chosen node (backups run only if a provider errors/times out).
        for runner in self._runners[node]:
            if asyncio.get_running_loop().time() >= deadline:
                break
            try:
                async with asyncio.timeout_at(deadline):
                    text = await self._run(runner, context)
                observation = llm.observation(text)
                return interpret(
                    observation,
                    question,
                    list(transcript),
                    progress.introducing or progress.wrapping_up,
                    force_reframe=pre_intent == "domain_mismatch",
                    exploring=progress.exploring,
                )
            except (TimeoutError, ValidationError) as error:
                log.warning("agent fallback (%s): %s", node, type(error).__name__)
            except Exception:
                log.exception("agent fallback (%s): model call failed", node)

        hint_available = progress.hints_used < engine.MAX_HINTS_PER_QUESTION
        return safe_fallback(said, question.text, hint_available=hint_available)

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


def _current(script: Script, progress: Progress) -> Question:
    """What is currently discussed: a role/resume question, or an unscored strengths topic."""
    if progress.exploring:
        return Question(f"x{progress.explored}", progress.last_asked, "", section="explore")
    return script.questions[progress.question_index]
