from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from api import interpret
from api.app import create_app
from api.store import Store


class Fake:
    def __init__(self):
        self.facts = None

    def explain(self, facts):
        self.facts = facts
        return "explained"


def setup(tmp_path, ai):
    client = TestClient(create_app(Store(f"sqlite:///{tmp_path / 'ai.db'}"), ai))
    account = {"email": f"{uuid4().hex}@example.com", "password": "long-password-1"}
    token = client.post("/auth/register", json=account).json()["token"]
    client.headers["authorization"] = f"Bearer {token}"
    variables = [
        dict(name="x", slug="x", data_type="float", kind="fixed", initial_value=4),
        dict(name="y", slug="y", data_type="float", kind="derived", formula="x * 3"),
    ]
    project = client.post("/projects", json={"name": "p", "variables": variables})
    base = f"/projects/{project.json()['id']}"
    client.post(f"{base}/scenarios", json={"name": "Baseline"})
    return client, base


def test_facts_come_from_the_engine(tmp_path):
    ai = Fake()
    client, base = setup(tmp_path, ai)
    assert client.post(f"{base}/interpret").json() == {"text": "explained"}
    assert ai.facts["scenarios"] == [
        {"name": "Baseline", "inputs": {"x": 4.0}, "outputs": {"y": 12.0}, "errors": []}
    ]
    assert ai.facts["formulas"] == {"y": "x * 3"}


def test_off_without_a_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client, base = setup(tmp_path, None)
    assert client.post(f"{base}/interpret").status_code == 503


def test_hourly_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(interpret, "PER_USER_HOURLY", 2)
    client, base = setup(tmp_path, Fake())
    codes = [client.post(f"{base}/interpret").status_code for _ in range(3)]
    assert codes == [200, 200, 429]


@pytest.mark.parametrize("path", ["/projects/other/interpret"])
def test_other_projects_are_hidden(tmp_path, path):
    ai = Fake()
    client, _ = setup(tmp_path, ai)
    assert client.post(path).status_code == 404
    assert ai.facts is None
