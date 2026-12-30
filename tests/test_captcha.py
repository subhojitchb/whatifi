import hashlib
from itertools import count

import pytest
from fastapi.testclient import TestClient

from api import captcha
from api.app import create_app
from api.store import Store

BODY = {"email": "a@example.com", "password": "long-password-1"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("WHATIFI_CAPTCHA_BITS", "8")
    return TestClient(create_app(Store(f"sqlite:///{tmp_path / 'c.db'}")))


def solve(client):
    puzzle = client.get("/auth/challenge").json()
    for n in count():
        token = f"{puzzle['challenge']}.{n}"
        if hashlib.sha256(token.encode()).digest()[0] == 0:
            return token


@pytest.mark.parametrize("path", ["/auth/register", "/auth/login"])
@pytest.mark.parametrize("extra", [{}, {"captcha": "bot"}, {"captcha": "a.1.b.0"}])
def test_bots_are_refused(client, path, extra):
    assert client.post(path, json={**BODY, **extra}).status_code == 400


def test_solved_puzzle_works_once(client):
    body = {**BODY, "captcha": solve(client)}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/login", json=body).status_code == 400


def test_expired_puzzle_is_refused(client, monkeypatch):
    monkeypatch.setattr(captcha, "LIFETIME", -1)
    body = {**BODY, "captcha": solve(client)}
    assert client.post("/auth/register", json=body).status_code == 400
