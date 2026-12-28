import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.store import Store


def variable(slug, kind="decision", **extra):
    return {"name": slug, "slug": slug, "data_type": "float", "kind": kind, **extra}


VARIABLES = [
    variable("revenue", "uncertain", initial_value=80000),
    variable("expenses", initial_value=50000),
    variable("profit", "derived", formula="revenue - expenses"),
]


PASSWORD = "correct-horse-battery"


def sign_up(client, email):
    body = {"email": email, "password": PASSWORD}
    token = client.post("/auth/register", json=body).json()["token"]
    client.headers["authorization"] = f"Bearer {token}"


@pytest.fixture
def url(tmp_path):
    return os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def client(url):
    client = TestClient(create_app(Store(url)))
    sign_up(client, f"{uuid4().hex}@example.com")
    return client


@pytest.fixture
def project(client):
    response = client.post("/projects", json={"name": "s", "variables": VARIABLES})
    base = f"/projects/{response.json()['id']}"
    baseline = client.post(f"{base}/scenarios", json={"name": "Baseline"}).json()
    hire = client.post(
        f"{base}/scenarios",
        json={
            "name": "Hire",
            "parent_id": baseline["id"],
            "overrides": {"expenses": 75000},
        },
    ).json()
    return base, baseline["id"], hire["id"]


def test_branch_simulate_and_retrieve(client, project):
    base, baseline, hire = project
    result = client.post(f"{base}/scenarios/{hire}/simulate").json()
    assert result["outputs"] == {"profit": 5000}
    client.patch(f"{base}/scenarios/{hire}", json={"overrides": {"expenses": 1}})
    stored = client.get(f"{base}/simulations/{result['simulation_id']}").json()
    assert stored == result
    assert len(client.get(f"{base}/scenarios").json()) == 2
    old = client.get(f"{base}/scenarios/{hire}?version=1").json()
    assert old["values"]["expenses"] == 75000


def test_clone_and_rebase(client, project):
    base, baseline, hire = project
    client.patch(f"{base}/scenarios/{baseline}", json={"overrides": {"revenue": 9}})
    copy = client.post(f"{base}/scenarios/{hire}/clone", json={"name": "c"}).json()
    assert copy["values"] == {"revenue": 80000, "expenses": 75000}
    rebased = client.post(f"{base}/scenarios/{hire}/rebase").json()
    assert rebased["values"]["revenue"] == 9


def test_analysis(client, project):
    base, _, hire = project
    body = {
        "distributions": {"revenue": {"type": "uniform", "low": 70000, "high": 90000}},
        "thresholds": {"profit": 0},
        "seed": 1,
    }
    result = client.post(f"{base}/scenarios/{hire}/monte-carlo", json=body).json()
    # Profit is uniform on [-5000, 15000], so a quarter of it is below zero.
    assert result["probability_below"]["profit"] == pytest.approx(0.25, abs=0.02)
    report = client.post(
        f"{base}/scenarios/{hire}/sensitivity", json={"output": "profit"}
    ).json()
    assert [i["swing"] for i in report["items"]] == [16000, 15000]


@pytest.mark.parametrize(
    ("overrides", "kind"),
    [({"profit": 1}, "ScenarioOverrideError"), ({"expenses": "1"}, None)],
)
def test_engine_errors_are_422(client, project, overrides, kind):
    base, _, hire = project
    response = client.patch(f"{base}/scenarios/{hire}", json={"overrides": overrides})
    assert response.status_code == 422
    assert kind is None or response.json()["error"] == kind


def test_unsafe_formula_and_nan_are_rejected(client):
    bad = [variable("x", "derived", formula="__import__('os')")]
    response = client.post("/projects", json={"name": "s", "variables": bad})
    assert response.json()["error"] == "FormulaSyntaxError"
    response = client.post(
        "/projects",
        content='{"name": NaN, "variables": []}',
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422


def test_not_found_and_run_limit(client, project):
    base, _, hire = project
    assert client.get("/projects/nope").status_code == 404
    assert client.get(f"{base}/scenarios/nope").status_code == 404
    response = client.post(
        f"{base}/scenarios/{hire}/monte-carlo",
        json={"distributions": {}, "runs": 1_000_000},
    )
    assert response.status_code == 422


def test_data_survives_restart(client, project, url):
    base, _, hire = project
    result = client.post(f"{base}/scenarios/{hire}/simulate").json()
    restarted = TestClient(create_app(Store(url)))
    restarted.headers.update(client.headers)
    assert (
        restarted.get(f"{base}/scenarios/{hire}").json()["values"]["expenses"] == 75000
    )
    assert (
        restarted.get(f"{base}/simulations/{result['simulation_id']}").json() == result
    )
    again = restarted.post(f"{base}/scenarios/{hire}/simulate").json()
    assert again["snapshot"]["content_hash"] == result["snapshot"]["content_hash"]
    assert base.split("/")[-1] in [p["id"] for p in restarted.get("/projects").json()]
    second = restarted.post(f"{base}/scenarios", json={"name": "Another"})
    assert second.json()["error"] == "InvalidScenarioError"
