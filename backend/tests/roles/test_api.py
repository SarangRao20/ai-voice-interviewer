from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import new_email, register

ROLE = {
    "title": "Backend Engineer",
    "duration_minutes": 15,
    "questions": [
        {
            "criterion": "Authorization reasoning",
            "text": "How did your service decide what a user was allowed to do?",
            "expectation": "Separates identity from current permission.",
        }
    ],
}


def test_creating_a_role_needs_sign_in(client):
    assert client.post("/api/roles", json=ROLE).status_code == 401


def test_recruiter_sees_only_their_roles(recruiter):
    created = recruiter.post("/api/roles", json=ROLE).json()
    assert recruiter.get("/api/roles").json()[0]["token"] == created["token"]
    with TestClient(app) as other:
        register(other, new_email())
        assert other.get("/api/roles").json() == []


def test_candidate_sees_role_without_expectations(recruiter, client):
    token = recruiter.post("/api/roles", json=ROLE).json()["token"]
    public = client.get(f"/api/public/roles/{token}").json()
    assert public == {"title": "Backend Engineer", "duration_minutes": 15, "question_count": 1}


def test_interview_starts_only_with_consent(recruiter, client):
    token = recruiter.post("/api/roles", json=ROLE).json()["token"]
    url = f"/api/public/roles/{token}/interviews"
    assert client.post(url, json={"candidate_name": "Asha", "consent": False}).status_code == 422
    assert client.post(url, json={"candidate_name": "Asha", "consent": True}).status_code == 201
    assert recruiter.get("/api/roles").json()[0]["interview_count"] == 1


def test_unknown_link_is_404(client):
    assert client.get("/api/public/roles/nope").status_code == 404


def test_interview_length_applies_to_drafting_and_candidate_link(recruiter, client, monkeypatch):
    async def draft(title, description, minutes):
        assert minutes == 60
        return ROLE["questions"]

    monkeypatch.setattr("app.roles.draft.write_questions", draft)
    role = ROLE | {"duration_minutes": 60}
    assert recruiter.post("/api/roles/questions", json=role).status_code == 200
    token = recruiter.post("/api/roles", json=role).json()["token"]
    assert client.get(f"/api/public/roles/{token}").json()["duration_minutes"] == 60
    for endpoint in ("/api/roles", "/api/roles/questions"):
        assert recruiter.post(endpoint, json=role | {"duration_minutes": 61}).status_code == 422
