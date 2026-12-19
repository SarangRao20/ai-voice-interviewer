import asyncio
import time
from uuid import uuid4

import pytest
from celery.contrib.testing.worker import start_worker

from app.interview import reports
from tests.roles.test_api import ROLE


@pytest.fixture
def ended(recruiter):
    role = recruiter.post("/api/roles", json=ROLE).json()
    pool = recruiter.app.state.pool
    checkpoint = {
        "turns": [{"speaker": "candidate", "id": "t1", "text": "I checked the logs.", "question": "q1"}]
    }
    return recruiter.portal.call(
        pool.fetchval,
        "INSERT INTO interviews(role_id,candidate_name,status,checkpoint,report_status,report_due) "
        "SELECT id,'Synthetic','ended',$2,'pending',now() FROM roles WHERE token=$1 RETURNING id",
        role["token"],
        checkpoint,
    )


def test_real_queue_completes_report_once(recruiter, ended, monkeypatch):
    calls = []

    async def evaluate(questions, turns):
        calls.append(turns[0]["id"])
        return {"model": "test", "findings": {}, "intents": {}}

    monkeypatch.setattr(reports.analysis, "evaluate", evaluate)
    url = f"/api/reviews/{ended}"
    pending = recruiter.get(url).json()
    assert pending["reportStatus"] == "pending" and pending["transcript"]
    queue = f"test-reports-{uuid4().hex}"
    with start_worker(reports.celery, pool="solo", queues=[queue], perform_ping_check=False):
        for _ in range(2):
            reports.generate.apply_async(args=[str(ended)], queue=queue)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if recruiter.get(url).json()["reportStatus"] == "completed":
                break
            time.sleep(0.03)
    assert recruiter.get(url).json()["analysisModel"] == "test"
    assert calls == ["t1"]


def test_failed_evaluation_retries_then_stops(recruiter, ended):
    for status in ("pending", "pending", "failed"):
        with pytest.raises(ConnectionError):
            asyncio.run(reports.run_report(ended))
        assert recruiter.get(f"/api/reviews/{ended}").json()["reportStatus"] == status
