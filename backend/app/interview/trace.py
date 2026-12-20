"""ADK plugin capturing per-turn execution traces safely across concurrent calls."""

import time
from contextvars import ContextVar

from google.adk.agents import BaseAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin

from app.interview.callbacks import TURN_NODE

# Per-task trace storage so simultaneous calls on one worker never overwrite each other.
current_trace: ContextVar[dict | None] = ContextVar("current_turn_trace", default=None)


def empty_trace(*, node: str = "", router_hit: bool = False, fallback: bool = False) -> dict:
    return {
        "node": node,
        "model": None,
        "modelMs": 0,
        "tokens": None,
        "routerHit": router_hit,
        "fallback": fallback,
    }


class TurnTracePlugin(BasePlugin):
    """Records node, model, latency, tokens, router hit and fallback flags per ADK invocation."""

    def __init__(self, model_name: str, *, name: str = "turn_trace"):
        super().__init__(name=name)
        self._model_name = model_name
        self._active: dict[str, dict] = {}
        self._started: dict[str, float] = {}

    def take(self, invocation_id: str | None = None) -> dict | None:
        if invocation_id and invocation_id in self._active:
            self._started.pop(invocation_id, None)
            return self._active.pop(invocation_id)
        return None

    async def before_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        inv_id = callback_context.invocation_id
        node = callback_context.state.get(TURN_NODE) or agent.name
        entry = self._active.setdefault(inv_id, empty_trace(node=str(node)))
        if node and node != "interviewer":
            entry["node"] = str(node)

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> LlmResponse | None:
        inv_id = callback_context.invocation_id
        self._started[inv_id] = time.perf_counter()
        entry = self._active.setdefault(inv_id, empty_trace(node=str(callback_context.state.get(TURN_NODE) or "")))
        entry["model"] = llm_request.model or self._model_name
        return None

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> LlmResponse | None:
        inv_id = callback_context.invocation_id
        entry = self._active.setdefault(inv_id, empty_trace(node=str(callback_context.state.get(TURN_NODE) or "")))
        started = self._started.pop(inv_id, None)
        if started is not None:
            entry["modelMs"] = round((time.perf_counter() - started) * 1000)
        entry.setdefault("model", self._model_name)
        if entry["model"] is None:
            entry["model"] = self._model_name
        usage = llm_response.usage_metadata
        if usage and usage.total_token_count is not None:
            entry["tokens"] = int(usage.total_token_count)
        return None

    async def on_model_error_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest, error: Exception
    ) -> LlmResponse | None:
        inv_id = callback_context.invocation_id
        entry = self._active.setdefault(inv_id, empty_trace(node=str(callback_context.state.get(TURN_NODE) or "")))
        started = self._started.pop(inv_id, None)
        if started is not None:
            entry["modelMs"] = round((time.perf_counter() - started) * 1000)
        entry["model"] = llm_request.model or self._model_name
        entry["fallback"] = True
        return None
