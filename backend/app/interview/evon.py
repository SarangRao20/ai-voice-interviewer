"""Gnani's Evon, the only language model used here.

With thinking off it answers in about a second. It follows a reply shape written into the prompt far
better than a response schema, so replies are read forgivingly (docs/providers.md).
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
from app.interview.assessment import Observation

log = logging.getLogger(__name__)

BASE = "https://api.vachana.ai"
URL = f"{BASE}/v1/chat/completions"
RESULTS = ("supported", "partial", "incorrect")
# httpx drops idle connections after 5 s, shorter than an answer, so every reply would reconnect.
KEEPALIVE_SECONDS = 300
# The service allows one request a second and one at a time, so a refused request is worth another try.
ATTEMPTS = 3
RETRY_SECONDS = 1.1

# One client for each event loop: connections cannot be shared between loops.
_clients: dict[asyncio.AbstractEventLoop, httpx.AsyncClient] = {}


def _client() -> httpx.AsyncClient:
    loop = asyncio.get_running_loop()
    if loop not in _clients:
        _clients[loop] = httpx.AsyncClient(limits=httpx.Limits(keepalive_expiry=KEEPALIVE_SECONDS))
    return _clients[loop]


async def warm() -> None:
    """Opens the connection ahead of the first answer. The reply itself does not matter."""
    try:
        await _client().get(BASE, timeout=5)
    except httpx.HTTPError:
        log.warning("could not warm the model connection", exc_info=True)


async def ask(system: str, user: str, timeout: float, max_tokens: int = 900, temperature: float = 0.1) -> str:
    """The JSON object in the reply, as text. Raises when there is none."""
    body = {
        "model": settings.llm_model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "reasoning_effort": "none",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
    }
    async with asyncio.timeout(timeout):
        for attempt in range(1, ATTEMPTS + 1):
            reply = await _client().post(
                URL, headers={"X-API-Key-ID": settings.gnani_api_key}, json=body, timeout=timeout
            )
            if reply.status_code != 429 or attempt == ATTEMPTS:
                break
            await asyncio.sleep(RETRY_SECONDS)
    reply.raise_for_status()
    found = re.search(r"\{.*\}", reply.json()["choices"][0]["message"]["content"] or "", re.DOTALL)
    if not found:
        raise ValueError("Evon replied without a JSON object")
    return found.group(0)


class EvonLlm(BaseLlm):
    """Evon as a model the agent framework can run."""

    model: str = "evon-v3.5"
    timeout_seconds: float = 8

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        user = "\n".join(
            part.text or "" for content in llm_request.contents for part in content.parts or []
        )
        text = await ask(str(llm_request.config.system_instruction), user, self.timeout_seconds)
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
