from app.interview.agent import FALLBACK, InterviewAgent
from app.interview.domain import Action, Progress, Turn
from app.interview.evon import observation
from tests.interview.test_agent import TRANSCRIPT, FailingLlm


def test_a_half_filled_finding_does_not_lose_the_reply():
    text = '{"intent":"repeat","findings":[{"point":1,"turn":2,"quote":"","result":""}]}'
    assert observation(text).findings == []


async def test_evon_covers_a_failed_main_model(script):
    async def backup(*_):
        return '{"intent":"unsure","findings":[]}'

    agent = InterviewAgent(FailingLlm(), 2.0, backup=backup)
    proposal = await agent.propose(script, Progress(), TRANSCRIPT, 600)
    assert proposal.action is Action.PROBE


async def test_when_both_models_fail_the_interview_moves_on(script):
    async def backup(*_):
        raise ConnectionError("down")

    agent = InterviewAgent(FailingLlm(), 2.0, backup=backup)
    intro = Progress(introducing=True)
    assert await agent.propose(script, intro, [Turn("candidate", "Hi.")], 600) == FALLBACK
