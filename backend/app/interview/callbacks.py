"""ADK session-state keys and lifecycle callbacks for the live interviewer agents.

Candidate speech always stays in the user message (`Content`), never in the system instruction.
On invalid JSON or schema failure, `after_model_callback` marks the turn invalid so the outer
`InterviewAgent` moves on to the next backup model before ever using `safe_fallback`.
"""

import re
from collections.abc import Sequence

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import ValidationError

from app.interview import llm
from app.interview.assessment import Observation, interpret
from app.interview.domain import Action, Progress, Proposal, Question, Script, Turn
from app.interview.router_rules import PreIntent

# Per-turn session state keys rebuilt from the PostgreSQL checkpoint on every call.
TURN_SCRIPT = "turn_script"
TURN_PROGRESS = "turn_progress"
TURN_TRANSCRIPT = "turn_transcript"
TURN_QUESTION = "turn_question"
TURN_REMAINING = "turn_remaining"
TURN_PRE_INTENT = "turn_pre_intent"
TURN_NODE = "turn_node"
TURN_CONTEXT = "turn_context"
TURN_PROPOSAL = "turn_proposal"
TURN_ROUTE_HIT = "turn_route_hit"
TURN_INVALID = "turn_invalid"
OBSERVATION_KEY = "observation"

# Cap ONLY background/earlier lines in the user prompt; never trim the current question's turns
# because quote verification (`_said_in`) checks exact candidate wording from the current question.
MAX_BACKGROUND_LINES = 4
_BACKGROUND_PREFIXES = ("Resume summary:", "Said earlier:")


def build_initial_state(
    script: Script,
    progress: Progress,
    question: Question,
    transcript: Sequence[Turn],
    remaining_seconds: float,
) -> dict:
    """Build deterministic ADK session state from the checkpointed interview inputs."""
    return {
        TURN_SCRIPT: script,
        TURN_PROGRESS: progress,
        TURN_QUESTION: question,
        TURN_TRANSCRIPT: list(transcript),
        TURN_REMAINING: remaining_seconds,
        TURN_PRE_INTENT: None,
        TURN_NODE: "",
        TURN_CONTEXT: "",
        TURN_PROPOSAL: None,
        TURN_ROUTE_HIT: False,
        TURN_INVALID: False,
    }


def _cap_background(text: str) -> str:
    """Trim excess 'Said earlier' / resume background lines without touching current-question turns."""
    lines = text.splitlines()
    kept: list[str] = []
    bg_seen = 0
    for line in lines:
        if line.startswith(_BACKGROUND_PREFIXES):
            bg_seen += 1
            if bg_seen > MAX_BACKGROUND_LINES:
                continue
        kept.append(line)
    return "\n".join(kept)


def before_model_callback(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> LlmResponse | None:
    """Enforce clock short-circuit and cap background context before calling the model."""
    remaining = float(callback_context.state.get(TURN_REMAINING, 0))
    if remaining <= 0:
        # Return an empty 'answer' observation (NOT 'stop', which means the candidate asked to stop)
        # so engine.next_move ends the call on the clock without polluting last_intents.
        callback_context.state[TURN_INVALID] = False
        callback_context.state[TURN_PROPOSAL] = Proposal(
            action=Action.NEXT_QUESTION, intent="answer"
        ).model_dump(mode="json")
        empty = Observation(intent="answer", findings=[]).model_dump_json()
        return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=empty)]))

    context_text = callback_context.state.get(TURN_CONTEXT)
    if context_text:
        if len(context_text) > 2500:
            context_text = _cap_background(context_text)
        llm_request.contents = [types.Content(role="user", parts=[types.Part(text=context_text)])]
    elif llm_request.contents:
        last = llm_request.contents[-1]
        if last.parts:
            for part in last.parts:
                if part.text and len(part.text) > 2500:
                    part.text = _cap_background(part.text)
    return None


def after_model_callback(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> LlmResponse | None:
    """Parse and validate model output inside the ADK lifecycle.

    When a model emits unusable JSON, set `TURN_INVALID` and return a normalized error marker so
    ADK finishes cleanly and `InterviewAgent.propose()` tries the next backup model.
    """
    text = ""
    if llm_response.content and llm_response.content.parts:
        text = "".join(part.text or "" for part in llm_response.content.parts if not part.thought)

    try:
        # Extract the first JSON object if a provider wrapped it in markdown fences.
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError("model replied without a JSON object")
        observation = llm.observation(match.group(0))
    except (ValueError, ValidationError, TypeError):
        callback_context.state[TURN_INVALID] = True
        callback_context.state[TURN_PROPOSAL] = None
        return None

    progress: Progress = callback_context.state[TURN_PROGRESS]
    question: Question = callback_context.state[TURN_QUESTION]
    transcript: list[Turn] = callback_context.state[TURN_TRANSCRIPT]
    pre_intent: PreIntent | None = callback_context.state.get(TURN_PRE_INTENT)

    proposal = interpret(
        observation,
        question,
        transcript,
        progress.introducing or progress.wrapping_up,
        force_reframe=pre_intent == "domain_mismatch",
        exploring=progress.exploring,
    )
    callback_context.state[TURN_INVALID] = False
    callback_context.state[TURN_PROPOSAL] = proposal.model_dump(mode="json")

    # Return canonical JSON matching Observation so ADK's output_schema validation always succeeds
    # when writing `output_key`.
    normalized = observation.model_dump_json()
    return LlmResponse(
        content=types.Content(role="model", parts=[types.Part(text=normalized)]),
        usage_metadata=llm_response.usage_metadata,
        finish_reason=llm_response.finish_reason,
    )
