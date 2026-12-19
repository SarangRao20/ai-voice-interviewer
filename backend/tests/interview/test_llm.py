import pytest
from pypdf.errors import PyPdfError

from app.interview import resume
from app.interview.agent import InterviewAgent
from app.interview.domain import Action, Progress
from app.interview.evon import observation
from tests.interview.test_agent import TRANSCRIPT, FailingLlm, ScriptedLlm


def test_a_half_filled_finding_does_not_lose_the_reply():
    text = '{"intent":"repeat","findings":[{"point":1,"turn":2,"quote":"","result":""}]}'
    assert observation(text).findings == []


def test_a_resume_with_no_text_is_refused():
    with pytest.raises((PyPdfError, ValueError)):
        resume.extract_text(b"%PDF-1.7 not really a document")


async def test_the_backup_model_takes_a_turn_the_main_one_fails(script):
    backup = ScriptedLlm(reply='{"intent":"unsure","findings":[]}')
    agent = InterviewAgent(FailingLlm(), 2.0, backup)
    proposal = await agent.propose(script, Progress(), TRANSCRIPT, 600)
    assert proposal.action is Action.PROBE
