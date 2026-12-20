"""Real Google ADK agent tree for the live interviewer (at most 1 LLM call per turn).

`InterviewerAgent(BaseAgent)` owns the 5 phase `LlmAgent` sub-agents. On each turn it runs
`router_rules.pre_route()` directly inside `_run_async_impl`, short-circuiting clear control
requests with zero LLM calls, and otherwise delegating to exactly one phase sub-agent.
PostgreSQL checkpoints remain the single source of truth; session state is rebuilt each turn.
"""

import asyncio
import logging
from collections.abc import AsyncGenerator, Sequence
from uuid import uuid4

from google.adk.agents import BaseAgent, InvocationContext
from google.adk.apps.app import App
from google.adk.events import Event, EventActions
from google.adk.models.base_llm import BaseLlm
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import ValidationError

from app.interview import engine, llm
from app.interview.callbacks import (
    TURN_CONTEXT,
    TURN_INVALID,
    TURN_NODE,
    TURN_PRE_INTENT,
    TURN_PROGRESS,
    TURN_PROPOSAL,
    TURN_REMAINING,
    TURN_ROUTE_HIT,
    TURN_SCRIPT,
    TURN_TRANSCRIPT,
    build_initial_state,
)
from app.interview.domain import Action, Progress, Proposal, Question, Script, Turn
from app.interview.nodes import build_phase_agents, render_node_context, select_node
from app.interview.router_rules import pre_route, safe_fallback
from app.interview.trace import TurnTracePlugin, current_trace, empty_trace

log = logging.getLogger(__name__)

APP_NAME = "interviewer"
# Used when the model is slow or returns something unusable on a normal answer.
FALLBACK = Proposal(action=Action.NEXT_QUESTION, evaluation_pending=True)
WARM_TIMEOUT_SECONDS = 5


class InterviewerAgent(BaseAgent):
    """Root ADK agent that routes each turn to either an instant event or one phase sub-agent."""

    def __init__(self, model: BaseLlm, name: str = "interviewer"):
        phase_agents = build_phase_agents(model)
        super().__init__(name=name, sub_agents=phase_agents)

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        progress: Progress = state[TURN_PROGRESS]
        script: Script = state[TURN_SCRIPT]
        transcript: list[Turn] = state[TURN_TRANSCRIPT]
        remaining: float = float(state[TURN_REMAINING])
        said = transcript[-1].text if transcript and transcript[-1].speaker == "candidate" else ""

        route = pre_route(said, progress) if said else None
        if route and route.immediate is not None:
            # Answer deterministically inside ADK with zero LLM calls.
            delta = {
                TURN_NODE: "router",
                TURN_ROUTE_HIT: True,
                TURN_PROPOSAL: route.immediate.model_dump(mode="json"),
                TURN_INVALID: False,
            }
            yield Event(
                invocation_id=ctx.invocation_id,
                author=self.name,
                actions=EventActions(state_delta=delta),
            )
            return

        pre_intent = route.intent if route else None
        node = select_node(progress, pre_intent)
        state[TURN_PRE_INTENT] = pre_intent
        state[TURN_NODE] = node
        state[TURN_ROUTE_HIT] = False

        # Store rendered context in state; `before_model_callback` injects it as the user message
        # so candidate speech (`<candidate>...</candidate>`) never enters the system instruction.
        state[TURN_CONTEXT] = render_node_context(node, script, progress, transcript, remaining, pre_intent)

        target = next(agent for agent in self.sub_agents if agent.name == f"interviewer_{node}")
        async for event in target.run_async(ctx):
            yield event


class InterviewAgent:
    """Runs `InterviewerAgent` across configured models (primary + backups) with per-turn tracing."""

    def __init__(self, model: BaseLlm, timeout_seconds: float, *backups: BaseLlm):
        self._timeout = timeout_seconds
        self._models = (model, *backups)
        self._sessions = InMemorySessionService()
        self._entries: list[tuple[Runner, TurnTracePlugin, str]] = []
        for each in self._models:
            plugin = TurnTracePlugin(model_name=getattr(each, "model", type(each).__name__))
            root = InterviewerAgent(each)
            app = App(name=APP_NAME, root_agent=root, plugins=[plugin])
            runner = Runner(app=app, session_service=self._sessions, auto_create_session=False)
            self._entries.append((runner, plugin, getattr(each, "model", type(each).__name__)))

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
        proposal, trace = await self.propose_with_trace(script, progress, transcript, remaining_seconds)
        current_trace.set(trace)
        return proposal

    async def propose_with_trace(
        self, script: Script, progress: Progress, transcript: Sequence[Turn], remaining_seconds: float
    ) -> tuple[Proposal, dict]:
        said = transcript[-1].text if transcript and transcript[-1].speaker == "candidate" else ""
        question = _current(script, progress)
        budget = self._timeout if remaining_seconds <= 0 else min(self._timeout, remaining_seconds)
        deadline = asyncio.get_running_loop().time() + budget
        last_node = ""
        used_backup = False

        for index, (runner, plugin, model_name) in enumerate(self._entries):
            if asyncio.get_running_loop().time() >= deadline:
                break
            session_id = uuid4().hex
            init_state = build_initial_state(script, progress, question, transcript, remaining_seconds)
            await self._sessions.create_session(
                app_name=APP_NAME, user_id=APP_NAME, session_id=session_id, state=init_state
            )
            inv_id = ""
            try:
                async with asyncio.timeout_at(deadline):
                    message = types.Content(role="user", parts=[types.Part(text=said or " ")])
                    async for event in runner.run_async(
                        user_id=APP_NAME, session_id=session_id, new_message=message
                    ):
                        inv_id = event.invocation_id or inv_id
                session = await self._sessions.get_session(
                    app_name=APP_NAME, user_id=APP_NAME, session_id=session_id
                )
                state = session.state if session else {}
                last_node = str(state.get(TURN_NODE) or last_node)
                trace = plugin.take(inv_id) or empty_trace(node=last_node)

                if state.get(TURN_ROUTE_HIT) and state.get(TURN_PROPOSAL):
                    trace.update(node="router", model=None, modelMs=0, routerHit=True, fallback=False)
                    return Proposal.model_validate(state[TURN_PROPOSAL]), trace

                if state.get(TURN_INVALID) or not state.get(TURN_PROPOSAL):
                    # Garbage from this model: try the next backup runner before safe_fallback.
                    log.warning("agent fallback (%s): invalid model output from %s", last_node, model_name)
                    used_backup = True
                    continue

                trace["node"] = last_node or trace["node"]
                trace["model"] = trace.get("model") or model_name
                trace["fallback"] = bool(index > 0 or used_backup or trace.get("fallback"))
                return Proposal.model_validate(state[TURN_PROPOSAL]), trace
            except (TimeoutError, ValidationError) as error:
                plugin.take(inv_id)
                log.warning("agent fallback (%s): %s", last_node, type(error).__name__)
                used_backup = True
            except Exception:
                plugin.take(inv_id)
                log.exception("agent fallback (%s): model call failed", last_node)
                used_backup = True
            finally:
                await self._sessions.delete_session(
                    app_name=APP_NAME, user_id=APP_NAME, session_id=session_id
                )

        hint_available = progress.hints_used < engine.MAX_HINTS_PER_QUESTION
        fallback_proposal = safe_fallback(said, question.text, hint_available=hint_available)
        trace = empty_trace(node=last_node or "fallback", fallback=True)
        return fallback_proposal, trace


def _current(script: Script, progress: Progress) -> Question:
    """What is currently discussed: a role/resume question, or an unscored strengths topic."""
    if progress.exploring:
        return Question(f"x{progress.explored}", progress.last_asked, "", section="explore")
    return script.questions[progress.question_index]
