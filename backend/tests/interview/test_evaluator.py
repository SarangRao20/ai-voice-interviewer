from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import Field

from app.interview import evaluator

QUESTIONS = [{"id": "q1", "expectation": "Cause."}]
TURNS = [{"id": "t1", "speaker": "candidate", "question": "q1", "text": "A cache was never evicted."}]


def submit(quote):
    finding = {"question": "q1", "point": 1, "quote": quote, "result": "supported", "reason": "Said so."}
    return types.Part.from_function_call(
        name="submit_report", args={"summary": "Found it.", "answers": [], "findings": [finding]}
    )


class Submits(BaseLlm):
    """Hands in one quote per call and records what the tool answered."""

    model: str = "scripted"
    quotes: list[str]
    seen: list = Field(default_factory=list)

    async def generate_content_async(self, llm_request, stream=False):
        self.seen += [part.function_response.response for part in llm_request.contents[-1].parts if part.function_response]
        yield LlmResponse(content=types.Content(role="model", parts=[submit(self.quotes.pop(0))]))


async def test_a_rejected_quote_goes_back_to_the_agent_to_correct():
    model = Submits(quotes=["we added a limit", "cache was never evicted"])
    reading = await evaluator.evaluate(model, "Review.", "transcript", QUESTIONS, TURNS)
    assert "not word for word" in model.seen[0]["rejected"][0]["why"]
    assert [f.quote for f in reading.findings] == ["cache was never evicted"]
    assert model.quotes == []  # accepted, so no closing call was made
