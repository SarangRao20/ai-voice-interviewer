from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.roles import mail
from tests.conftest import new_email, register
from tests.roles.test_api import ROLE

CANDIDATE = {"candidate_name": "Asha", "email": "asha@example.com"}


def invite(recruiter):
    role = recruiter.post("/api/roles", json=ROLE).json()
    return recruiter.post(f"/api/roles/{role['id']}/invites", json=CANDIDATE).json()


def test_invite_link_starts_one_interview(recruiter, client):
    token = invite(recruiter)["path"].rsplit("/", 1)[1]
    url = f"/api/public/roles/{token}"
    assert client.get(url).json()["candidate_name"] == "Asha"
    body = {"candidate_name": "Asha", "consent": True}
    started = client.post(f"{url}/interviews", json=body)
    assert started.status_code == 201
    assert client.post(f"{url}/interviews", json=body).status_code == 409
    # A refresh during the call still finds the interview behind the used link.
    assert client.get(f"{url}/interviews/{started.json()['interview_id']}").status_code == 200


def test_only_listed_recruiters_send_mail(client, monkeypatch):
    sent = []

    async def fake_send(message):
        sent.append(message)
        return True

    monkeypatch.setattr(mail, "send", fake_send)
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    listed = new_email()
    monkeypatch.setattr(settings, "invite_senders", listed)
    register(client, listed)
    assert invite(client)["sent"] is True
    assert sent[0]["To"] == "asha@example.com"
    with TestClient(app) as other:
        register(other, new_email())
        assert invite(other)["sent"] is False
    assert len(sent) == 1


def test_cannot_invite_to_another_recruiters_role(recruiter):
    role = recruiter.post("/api/roles", json=ROLE).json()
    with TestClient(app) as other:
        register(other, new_email())
        assert other.post(f"/api/roles/{role['id']}/invites", json=CANDIDATE).status_code == 404
