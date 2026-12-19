from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from redis.asyncio import Redis

from app.auth.router import router as auth_router
from app.config import settings
from app.db.pool import connect
from app.interview import evon
from app.interview.agent import InterviewAgent
from app.interview.gemini import live_model
from app.interview.review import router as review_router
from app.interview.router import router as interview_router
from app.roles.router import router as roles_router
from app.voice.endpoint import router as voice_router
from app.voice.providers import gnani_providers


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await connect(settings.database_url)
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    evon_llm = evon.EvonLlm(model=settings.llm_model)
    main_llm, backup = (live_model(), evon_llm) if settings.google_api_key else (evon_llm, None)
    app.state.agent = InterviewAgent(main_llm, settings.agent_timeout_seconds, backup)
    app.state.providers = gnani_providers(settings)
    app.state.live_calls = 0
    yield
    await app.state.redis.aclose()
    await app.state.pool.close()


app = FastAPI(title="AI Voice Interviewer", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(roles_router)
app.include_router(interview_router)
app.include_router(voice_router)
app.include_router(review_router)


@app.get("/api/health")
async def health(request: Request):
    return {"status": "ok", "live_calls": request.app.state.live_calls}
