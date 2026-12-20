"""Offline ADK resume planner. No agent state or tool calls on the live audio path."""

from uuid import uuid4

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.config import settings
from app.interview import llm


async def plan(instruction: str, context: str, timeout: float) -> str:
    """Use the existing writer provider through ADK; caller owns timeout and fallback."""
    model = llm.GroqLlm(model=llm.names(settings.writer_models)[0], timeout_seconds=timeout)
    agent = LlmAgent(name="resume_planner", model=model, instruction=instruction,
                     include_contents="none")
    sessions = InMemorySessionService()
    runner = Runner(agent=agent, app_name="planner", session_service=sessions, auto_create_session=True)
    session = uuid4().hex
    result = ""
    try:
        async for event in runner.run_async(user_id="planner", session_id=session,
                                           new_message=types.Content(role="user", parts=[types.Part(text=context)])):
            if event.is_final_response() and event.content:
                result = "".join(part.text or "" for part in event.content.parts or [])
    finally:
        await sessions.delete_session(app_name="planner", user_id="planner", session_id=session)
    if not result:
        raise ValueError("planner returned no response")
    return result
