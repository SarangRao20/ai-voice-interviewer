"""Gnani's Evon model. It answers in about a second with thinking off, but follows a shape written into
the prompt far better than a response schema, so replies are read forgivingly (docs/providers.md)."""

import asyncio
import json
import re

import httpx

from app.config import settings
from app.interview.assessment import Observation

URL = "https://api.vachana.ai/v1/chat/completions"
MODEL = "evon-v3.5"
RESULTS = ("supported", "partial", "incorrect")

LIVE_SHAPE = """
Reply with one compact JSON object and nothing else:
{"intent":"answer|brush_off|unsure|unclear_audio|repeat|clarify|thinking|skip|stop","mood":"calm|nervous",
"ack":"","rephrase":"","findings":[{"point":1,"turn":2,"quote":"","result":"supported|partial|incorrect",
"reason":""}],"gained":true,"probe":"","basis":""}
intent is "answer" for any attempt to answer the question. "repeat" only when they ask to hear it again.
Leave findings empty when nothing was shown."""


async def ask(system: str, user: str, timeout: float, max_tokens: int = 700) -> str:
    """The JSON object in the reply, as text. Raises when there is none."""
    async with asyncio.timeout(timeout), httpx.AsyncClient(timeout=timeout) as client:
        reply = await client.post(
            URL,
            headers={"X-API-Key-ID": settings.gnani_api_key},
            json={
                "model": MODEL,
                "temperature": 0.1,
                "max_tokens": max_tokens,
                "reasoning_effort": "none",
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "response_format": {"type": "json_object"},
            },
        )
        reply.raise_for_status()
    found = re.search(r"\{.*\}", reply.json()["choices"][0]["message"]["content"] or "", re.DOTALL)
    if not found:
        raise ValueError("Evon replied without a JSON object")
    return found.group(0)


def observation(text: str) -> Observation:
    """A half-filled finding is dropped rather than losing the whole reply to it."""
    data = json.loads(text)
    data["findings"] = [
        item
        for item in data.get("findings") or []
        if item.get("result") in RESULTS and item.get("quote") and item.get("reason")
    ]
    return Observation.model_validate(data)
