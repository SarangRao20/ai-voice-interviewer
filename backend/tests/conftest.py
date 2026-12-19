"""API tests run against the real local Postgres and Redis: start them with scripts/dev-db.sh."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

PASSWORD = "correct horse battery"


def new_email() -> str:
    return f"test-{uuid.uuid4().hex}@example.com"


def register(client: TestClient, email: str):
    return client.post("/api/auth/register", json={"name": "Test", "email": email, "password": PASSWORD})


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def recruiter(client):
    """A client signed in as a fresh recruiter."""
    register(client, new_email())
    return client


@pytest.fixture(autouse=True)
def _no_analysis_model(monkeypatch):
    """Tests never call a real model; without one the review shows the findings from the call."""

    async def unavailable(_questions, _turns):
        raise ConnectionError("no model in tests")

    monkeypatch.setattr("app.interview.analysis._read", unavailable)


@pytest.fixture(autouse=True)
def _isolate_report_dispatch(monkeypatch):
    # Endpoint tests share a local database. Never send their reports to a developer's worker.
    async def idle(pool):
        import asyncio
        await asyncio.Event().wait()

    monkeypatch.setattr("app.interview.reports.dispatch", idle)
