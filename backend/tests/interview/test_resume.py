from uuid import uuid4

from app.interview import repository, resume
from app.main import app
from tests.roles.test_api import ROLE

WRITTEN = resume.ResumeQuestions(
    questions=[
        {"skill": "Caching", "question": "What did you cache in Acme?", "expectation": "Names it."},
        {"skill": "Queues", "question": "How did Acme retry jobs?", "expectation": "Explains it."},
    ]
)


def test_resume_adds_questions_once_for_that_candidate_only(recruiter, client, monkeypatch):
    async def fake(pdf, role, core):
        return "Built Acme.", resume.as_stored(WRITTEN), core

    monkeypatch.setattr(resume, "read_resume", fake)
    token = recruiter.post("/api/roles", json=ROLE).json()["token"]
    base = f"/api/public/roles/{token}/interviews"
    consent = {"candidate_name": "Asha", "consent": True}
    mine = client.post(base, json=consent).json()["interview_id"]
    other = client.post(base, json=consent).json()["interview_id"]

    assert client.post(f"{base}/{mine}/resume", content=b"hello").status_code == 415
    assert client.post(f"{base}/{mine}/resume", content=b"%PDF-1.7 x").json() == {"added": 2}
    assert client.post(f"{base}/{mine}/resume", content=b"%PDF-1.7 x").status_code == 409

    def texts(interview_id):
        row = client.portal.call(repository.claim, app.state.pool, interview_id, uuid4())
        return [q["text"] for q in row["questions"]]

    assert texts(mine) == ["What did you cache in Acme?", ROLE["questions"][0]["text"], "How did Acme retry jobs?"]
    assert texts(other) == [ROLE["questions"][0]["text"]]


def test_rewording_never_changes_what_is_rated():
    core = [{"id": "a", "criterion": "Caching", "text": "What would you cache?", "expectation": "Names it."}]
    found = resume.ResumeQuestions(anchored=[{"id": "a", "question": "In Acme, what did you cache?"}], questions=[])
    assert resume.anchored(found, core) == [{**core[0], "text": "In Acme, what did you cache?"}]
    assert resume.anchored(resume.ResumeQuestions(questions=[]), core) == core
