"""The language models on Groq: they talk to the candidate and write the questions.

Each model has its own small free quota, so callers keep a list and move to the next one when a request
is refused. Replies are read forgivingly: the reply shape is written into the prompt, not a schema.
"""

import asyncio
import json
import logging
import re
from collections.abc import AsyncGenerator

import httpx
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.config import settings
from app.interview import keys
from app.interview.assessment import Observation

log = logging.getLogger(__name__)

BASE = "https://api.groq.com/openai/v1"
RESULTS = ("supported", "partial", "incorrect")
# Room for the reply of a reasoning model, whose thinking counts towards the limit.
LIVE_MAX_TOKENS = 1500
# httpx drops idle connections after 5 s, shorter than an answer, so every reply would reconnect.
KEEPALIVE_SECONDS = 300

# One client for each event loop: connections cannot be shared between loops.
_clients: dict[asyncio.AbstractEventLoop, httpx.AsyncClient] = {}


def _client() -> httpx.AsyncClient:
    loop = asyncio.get_running_loop()
    if loop not in _clients:
        _clients[loop] = httpx.AsyncClient(limits=httpx.Limits(keepalive_expiry=KEEPALIVE_SECONDS))
    return _clients[loop]


async def close_client() -> None:
    client = _clients.pop(asyncio.get_running_loop(), None)
    if client:
        await client.aclose()


async def warm() -> None:
    """Opens the connection ahead of the first answer. The reply itself does not matter."""
    try:
        await _client().get(BASE, timeout=5)
    except httpx.HTTPError:
        log.warning("could not warm the model connection", exc_info=True)


def names(listed: str) -> list[str]:
    return [name.strip() for name in listed.split(",") if name.strip()]


def _reasoning(model: str) -> dict:
    """As little thinking as each family allows: a reply is waited for."""
    if "gpt-oss" in model:
        return {"reasoning_effort": "low"}
    return {"reasoning_effort": "none"} if "qwen" in model else {}


async def _complete(model: str, system: str, user: str, timeout: float, max_tokens: int, temperature: float) -> str:
    usable = keys.ready(settings.groq_keys, model) or [""]
    for key in usable:
        reply = await _client().post(
            f"{BASE}/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "response_format": {"type": "json_object"},
                **_reasoning(model),
            },
            timeout=timeout,
        )
        if reply.status_code not in keys.REFUSALS:
            break
        keys.rest(key, model, reply.status_code, reply.headers.get("retry-after"))
    reply.raise_for_status()
    found = re.search(r"\{.*\}", reply.json()["choices"][0]["message"]["content"] or "", re.DOTALL)
    if not found:
        raise ValueError(f"{model} replied without a JSON object")
    return found.group(0)


async def ask(system: str, user: str, timeout: float, max_tokens: int = 900, temperature: float = 0.1) -> str:
    """The JSON object in the reply of the first writer model that answers, as text."""
    text, _ = await ask_with_model(system, user, timeout, max_tokens, temperature)
    return text


async def ask_with_model(
    system: str, user: str, timeout: float, max_tokens: int, temperature: float = 0.1, *, avoid: str | None = None
) -> tuple[str, str]:
    """Return the model that actually answered, preferring a different reviewer when available."""
    models = sorted(names(settings.writer_models), key=lambda name: name == avoid)
    async with asyncio.timeout(timeout):
        for model in models:
            try:
                return await _complete(model, system, user, timeout, max_tokens, temperature), model
            except (httpx.HTTPError, ValueError):
                if model == models[-1]:
                    raise
                log.warning("%s failed, trying the next model", model, exc_info=True)
    raise ValueError("No writer model configured")


class GroqLlm(BaseLlm):
    """One Groq model as something the agent framework can run. It does not retry: the agent has others."""

    model: str
    timeout_seconds: float = 8

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        user = "\n".join(
            part.text or "" for content in llm_request.contents for part in content.parts or []
        )
        text = await _complete(
            self.model, str(llm_request.config.system_instruction), user, self.timeout_seconds, LIVE_MAX_TOKENS, 0.3
        )
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def observation(text: str) -> Observation:
    """A half-filled finding is dropped rather than losing the whole reply to it."""
    data = json.loads(text)
    # The introduction only asks for an acknowledgement, so the intent is sometimes left out.
    data["intent"] = data.get("intent") or "answer"
    data["findings"] = [
        item
        for item in data.get("findings") or []
        if item.get("result") in RESULTS and item.get("quote") and item.get("reason")
    ]
    return Observation.model_validate(data)
