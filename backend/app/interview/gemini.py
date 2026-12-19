"""Gemini, used only where a misreading would count against a candidate: interpreting answers during the
call and writing the analysis after it. Evon does the rest and takes over when Gemini cannot.
"""

import httpx
from google.adk.models.google_llm import Gemini
from google.genai import types

from app.config import settings

# httpx drops idle connections after 5 s, shorter than an answer, so every reply would open a new one.
KEEPALIVE_SECONDS = 300


def live_model() -> Gemini:
    limits = httpx.Limits(
        max_connections=100, max_keepalive_connections=20, keepalive_expiry=KEEPALIVE_SECONDS
    )
    options = types.HttpOptions(async_client_args={"limits": limits})
    return Gemini(model=settings.gemini_model, client_kwargs={"http_options": options})


# Ignored by other models. Short thinking keeps the reply quick enough for speech.
LIVE_CONFIG = types.GenerateContentConfig(
    temperature=0.2,
    response_mime_type="application/json",
    thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL),
)
