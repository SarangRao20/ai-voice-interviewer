import asyncio

from app.config import settings
from app.interview.followup import thank_candidate
from app.main import app
from app.roles import mail
from tests.conftest import new_email, register
from tests.roles.test_api import ROLE


def finished_interview(client, turns):
    token = client.post("/api/roles", json=ROLE).json()["token"]
    body = {"candidate_name": "Asha", "consent": True, "email": "asha@example.com"}
    interview_id = client.post(f"/api/public/roles/{token}/interviews", json=body).json()["interview_id"]
    client.portal.call(
        app.state.pool.execute,
        "UPDATE interviews SET status='ended', checkpoint=$2 WHERE id=$1",
        interview_id,
        {"turns": turns},
    )
    return interview_id


def test_thank_you_is_sent_once_and_only_after_an_answer(client, monkeypatch):
    sent = []

    async def fake_send(message):
        sent.append(message["To"])
        return True

    listed = new_email()
    monkeypatch.setattr(mail, "send", fake_send)
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "invite_senders", listed)
    register(client, listed)

    silent = finished_interview(client, [{"speaker": "interviewer"}])
    answered = finished_interview(client, [{"speaker": "interviewer"}, {"speaker": "candidate"}])
    for interview_id in (silent, answered, answered):
        client.portal.call(thank_candidate, app.state.pool, interview_id)
    client.portal.call(asyncio.sleep, 0)
    assert sent == ["asha@example.com"]
