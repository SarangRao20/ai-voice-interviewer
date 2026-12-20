from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://app@127.0.0.1:5433/interviewer"
    redis_url: str = "redis://127.0.0.1:6380/0"
    cookie_secure: bool = False
    session_seconds: int = 60 * 60 * 12
    login_attempts_per_window: int = 8
    login_window_seconds: int = 15 * 60

    # Measured on 2026-12-19: 3.1-flash-lite answered in about 1 s warm; 3.5-flash-lite returned 503s.
    # Groq models, tried in order. Chosen by replaying one call through each (docs/providers.md).
    groq_api_key: str = ""
    live_models: str = "qwen/qwen3.8-27b,openai/gpt-oss-120b,openai/gpt-oss-20b"
    # For question writing and, after Gemini, the analysis: nobody is waiting on a call for these.
    writer_models: str = "openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b"
    # Optional: the last live model, and the first for the analysis.
    google_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    # For the analysis, tried in order: the newest are often busy or out of quota. Groq comes last.
    analysis_models: str = ""
    # A slow model reply would stall the conversation, so past this the interview moves on.
    agent_timeout_seconds: float = 4.0

    # Where candidates open invite links.
    app_url: str = "http://localhost:3000"
    # Invite mail. Sign-up is open, so only the recruiters listed here (comma separated) can send it;
    # everyone else gets the link to share themselves.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    invite_senders: str = ""
    invite_days: int = 7

    gnani_api_key: str = ""
    stt_model: str = "prisma-v3.0"
    # One locale only, despite the docs; indic-auto handles Hindi-English mixing (docs/providers.md).
    stt_languages: str = "indic-auto"
    # Silence that closes a recogniser segment. 250 ms returns transcripts about 200 ms sooner than the
    # default 500 ms; the extra splits are joined by app/voice/turn_taking.py (docs/providers.md).
    stt_min_silence_ms: int = 250
    tts_model: str = "timbre-v3.0"
    tts_voice: str = "Sunaina"
    tts_language: str = "en-IN"
    tts_speed: Literal["slow", "normal"] = "slow"
    tts_sample_rate: int = 24000


settings = Settings()
