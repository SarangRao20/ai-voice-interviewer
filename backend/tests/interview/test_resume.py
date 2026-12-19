from uuid import uuid4

from app.interview import repository, resume
from app.main import app
from tests.roles.test_api import ROLE

WRITTEN = resume.ResumeQuestions(
    questions=[
        {"skill": "Caching", "question": "What did you cache in Acme?", "expectation": "Names it."},
        {"section": "experience", "skill": "Queues", "question": "How did Acme retry jobs?", "expectation": "Explains it."},
    ]
)


def test_resume_adds_questions_once_for_that_candidate_only(recruiter, client, monkeypatch):
    calls = []
    pdf = f"%PDF-1.7 {uuid4()}".encode()  # unseen, so nothing cached by an earlier run answers for it

    async def fake(pdf, role, core, minutes):
        calls.append(pdf)
        return "Built Acme.", resume.as_stored(WRITTEN)

    monkeypatch.setattr(resume, "read_resume", fake)
    token = recruiter.post("/api/roles", json=ROLE).json()["token"]
    base = f"/api/public/roles/{token}/interviews"
    consent = {"candidate_name": "Asha", "consent": True}
    mine = client.post(base, json=consent).json()["interview_id"]
    other = client.post(base, json=consent).json()["interview_id"]
    none = client.post(base, json=consent).json()["interview_id"]

    assert client.post(f"{base}/{mine}/resume", content=b"hello").status_code == 415
    assert client.post(f"{base}/{mine}/resume", content=pdf).json() == {"added": 2}
    assert client.post(f"{base}/{mine}/resume", content=pdf).status_code == 409

    # The same file for the same role again is answered from Redis.
    assert client.post(f"{base}/{other}/resume", content=pdf).json() == {"added": 2}
    assert len(calls) == 1

    def texts(interview_id):
        row = client.portal.call(repository.claim, app.state.pool, interview_id, uuid4())
        return [q["text"] for q in row["questions"]]

    assert texts(mine) == ["How did Acme retry jobs?", "What did you cache in Acme?", ROLE["questions"][0]["text"]]
    assert texts(other) == texts(mine)
    assert texts(none) == [ROLE["questions"][0]["text"]]


def test_a_longer_interview_covers_more_of_the_resume():
    assert [resume.question_count(minutes, 3) for minutes in (10, 15, 20, 30, 60)] == [3, 4, 7, 9, 9]
