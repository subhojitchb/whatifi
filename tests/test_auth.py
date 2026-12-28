from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from api import auth as auth_module
from api.app import create_app
from api.auth import users
from api.claim import claim
from api.store import Store, owners

PASSWORD = "correct-horse-battery"
PROJECT = {
    "name": "mine",
    "variables": [
        {
            "name": "x",
            "slug": "x",
            "data_type": "float",
            "kind": "fixed",
            "initial_value": 1,
        }
    ],
}


@pytest.fixture
def store(tmp_path):
    return Store(f"sqlite:///{tmp_path / 'auth.db'}")


@pytest.fixture
def client(store):
    return TestClient(create_app(store))


def account(client, email=None):
    body = {"email": email or f"{uuid4().hex}@example.com", "password": PASSWORD}
    token = client.post("/auth/register", json=body).json()["token"]
    return {"authorization": f"Bearer {token}"}


@pytest.mark.parametrize("headers", [{}, {"authorization": "Bearer made-up"}])
def test_login_is_required(client, headers):
    assert client.get("/projects", headers=headers).status_code == 401
    assert client.post("/projects", json=PROJECT, headers=headers).status_code == 401


def test_users_cannot_see_each_others_projects(client):
    owner, other = account(client), account(client)
    project = client.post("/projects", json=PROJECT, headers=owner).json()["id"]
    assert client.get(f"/projects/{project}", headers=other).status_code == 404
    response = client.post(
        f"/projects/{project}/scenarios", json={"name": "a"}, headers=other
    )
    assert response.status_code == 404
    assert client.get("/projects", headers=other).json() == []


def test_logout_and_expiry(client, monkeypatch):
    headers = account(client)
    client.post("/auth/logout", headers=headers)
    assert client.get("/projects", headers=headers).status_code == 401
    monkeypatch.setattr(auth_module, "SESSION_SECONDS", -1)
    assert client.get("/projects", headers=account(client)).status_code == 401


def test_login_and_lockout(client):
    account(client, "A@Example.com")
    good = {"email": "a@example.com", "password": PASSWORD}
    bad = {**good, "password": "wrong-password"}
    assert client.post("/auth/login", json=good).status_code == 200
    for _ in range(5):
        assert client.post("/auth/login", json=bad).status_code == 401
    assert client.post("/auth/login", json=good).status_code == 429


def test_account_rules(client, store):
    account(client, "a@example.com")
    again = {"email": "a@example.com", "password": PASSWORD}
    assert client.post("/auth/register", json=again).status_code == 409
    short = {"email": "b@example.com", "password": "short"}
    assert client.post("/auth/register", json=short).status_code == 422
    with store.db().connect() as connection:
        stored = connection.execute(sa.select(users.c.password)).scalar_one()
    assert PASSWORD not in stored


def test_old_projects_can_be_claimed(client, store):
    headers = account(client, "a@example.com")
    client.post("/projects", json=PROJECT, headers=headers)
    with store.db().begin() as connection:
        connection.execute(owners.delete())  # as saved before login existed
    assert client.get("/projects", headers=headers).json() == []
    assert claim(store, "a@example.com") == 1
    assert len(client.get("/projects", headers=headers).json()) == 1
