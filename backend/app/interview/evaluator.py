"""The agent that writes the analysis of a finished interview.

It reads the whole transcript and hands in its ratings through a tool. Code checks each quote there, so a
rating that cannot be traced to the candidate's words comes back with the reason for the agent to correct,
instead of being dropped unseen. It can also ask the recruiter to check something for themselves. The live
call uses no tools: each one is another model call, and someone is waiting.
"""

from google.adk.agents import LlmAgent
from google.adk.agents.run_config import RunConfig
from google.adk.models.base_llm import BaseLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext
from google.genai import types

from app.interview.reading import Answer, Finding, Note, Reading, points_of, rejection

# One call to submit, and room to correct rejected ratings twice.
MAX_MODEL_CALLS = 4

TOOLS = """
Do not reply with the JSON object. Hand the same content in by calling submit_report once, with every
finding. If it returns rejected findings, fix each from the reason given and submit only those again; use unresolved with an empty quote and specific reason
when there is no evidence. Include any missing point identified by the tool. Before submitting, call flag_for_recruiter for anything a
person should check: an answer that looks misheard where it changes a rating, or two answers that
contradict each other.
"""


async def evaluate(model: BaseLlm, instruction: str, transcript: str, questions: list[dict], turns: list[dict]) -> Reading:
    accepted: list[Finding] = []
    notes: list[Note] = []
    report: dict = {}

    def submit_report(summary: str, answers: list[Answer], findings: list[Finding], tool_context: ToolContext) -> dict:
        """Hand in the analysis. Returns the findings that were rejected, each with the reason."""
        report.setdefault("summary", summary)
        report.setdefault("answers", [Answer.model_validate(item) for item in answers])
        rejected = []
        for item in map(Finding.model_validate, findings):
            reason = rejection(item, questions, turns)
            if reason:
                rejected.append({"question": item.question, "point": item.point, "why": reason})
            else:
                accepted.append(item)  # Keep contradictions for verified() to flag.
        submitted = {(item.question, item.point) for item in accepted}
        submitted.update((item["question"], item["point"]) for item in rejected)
        for question in questions:
            for number, _ in enumerate(points_of(question), 1):
                if (question["id"], number) not in submitted:
                    rejected.append({
                        "question": question["id"], "point": number,
                        "why": "Missing point. Submit cited evidence or unresolved with a reason.",
                    })
        # Nothing to correct: stop here instead of paying for a closing remark.
        tool_context.actions.skip_summarization = not rejected
        return {"rejected": rejected}

    def flag_for_recruiter(question: str, note: str) -> str:
        """Ask the recruiter to check one question themselves, saying what to check in one sentence."""
        notes.append(Note(question=question, note=" ".join(note.split())[:300]))
        return "noted"

    agent = LlmAgent(
        name="evaluator",
        model=model,
        instruction=instruction + TOOLS,
        include_contents="default",
        tools=[submit_report, flag_for_recruiter],
        generate_content_config=types.GenerateContentConfig(temperature=0),
    )
    runner = Runner(
        agent=agent, app_name="evaluator", session_service=InMemorySessionService(), auto_create_session=True
    )
    message = types.Content(role="user", parts=[types.Part(text=transcript)])
    async for _ in runner.run_async(
        user_id="report",
        session_id="report",
        new_message=message,
        run_config=RunConfig(max_llm_calls=MAX_MODEL_CALLS),
    ):
        pass
    if not report:
        raise ValueError("the agent handed in no report")
    return Reading(model=model.model, findings=accepted, notes=notes, **report)
