"""One real agent decision with timing. Run: uv run --env-file .env python -m probes.agent_turn"""

import asyncio
import time

from app.config import settings
from app.interview.agent import InterviewAgent
from app.interview.domain import Progress, Question, Script, Turn
from app.interview.llm import GroqLlm, names

SCRIPT = Script(
    role="Backend Engineer",
    duration_seconds=15 * 60,
    questions=(
        Question(
            "authz",
            "How did your service decide what a user was allowed to do?",
            "Separates proving identity from checking current permission, and says what happens to a "
            "valid token after the user's role is revoked.",
        ),
    ),
)
ANSWER = "The role was in the JWT. Actually no, the JWT only had the user ID. The server read the role from the database."


async def main() -> None:
    agent = InterviewAgent(GroqLlm(model=names(settings.live_models)[0]), settings.agent_timeout_seconds)
    transcript = [Turn("interviewer", SCRIPT.questions[0].text), Turn("candidate", ANSWER)]
    for attempt in ("cold", "warm"):
        started = time.perf_counter()
        proposal = await agent.propose(SCRIPT, Progress(), transcript, remaining_seconds=800)
        print(f"{attempt}: {(time.perf_counter() - started) * 1000:.0f} ms  {proposal.model_dump_json()}")


if __name__ == "__main__":
    asyncio.run(main())
