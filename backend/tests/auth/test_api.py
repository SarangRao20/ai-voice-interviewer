import pytest

from tests.conftest import PASSWORD, new_email, register


@pytest.fixture
def email():
    return new_email()


def test_register_then_me_then_logout(client, email):
    assert register(client, email).status_code == 201
    token = client.cookies["session"]
    assert client.get("/api/auth/me").json()["email"] == email
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("session", token)
    assert client.get("/api/auth/me").status_code == 401


def test_duplicate_email_is_refused(client, email):
    register(client, email)
    assert register(client, email.upper()).status_code == 409


def test_wrong_password_and_unknown_email_look_alike(client, email):
    register(client, email)
    wrong = client.post("/api/auth/login", json={"email": email, "password": "wrong password"})
    unknown = client.post("/api/auth/login", json={"email": "x" + email, "password": PASSWORD})
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json()) == (401, wrong.json())


def test_repeated_failures_are_limited(client, email):
    body = {"email": email, "password": "wrong password"}
    statuses = [client.post("/api/auth/login", json=body).status_code for _ in range(9)]
    assert statuses == [401] * 8 + [429]
