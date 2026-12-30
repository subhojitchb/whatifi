from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient

from api.app import create_app
from api.auth import users  # noqa: F401  (registers tables)
from api.store import Store, metadata
from engine.analysis.distributions import Categorical, Fixed, Uniform
from engine.analysis.monte_carlo import run_monte_carlo
from engine.core.exceptions import VariableValidationError
from engine.core.types import VariableKind
from engine.scenarios.manager import ScenarioManager
from engine.simulation.runner import Simulator


@pytest.fixture
def snapshot(make):
    kind = VariableKind.UNCERTAIN
    manager = ScenarioManager(
        "p",
        [make("a", 1, kind=kind), make("b", 1, kind=kind), make("s", formula="a+b")],
    )
    return Simulator(manager).run(manager.create_baseline()).snapshot


def test_categorical_frequencies_and_seed(snapshot):
    dist = {"a": Categorical((0, 10), (0.8, 0.2)), "b": Fixed(1)}
    first = run_monte_carlo(snapshot, dist, 20_000, 3)
    # s is 1 with probability 0.8 and 11 with probability 0.2: mean 3.
    assert first.summary("s").mean == pytest.approx(3, abs=0.1)
    assert set(first.samples["s"]) == {1.0, 11.0}
    assert first.samples == run_monte_carlo(snapshot, dist, 20_000, 3).samples


def test_fixed_does_not_shift_other_streams(snapshot):
    alone = run_monte_carlo(snapshot, {"b": Uniform(0, 1)}, 50, 9)
    pinned = run_monte_carlo(snapshot, {"a": Fixed(1), "b": Uniform(0, 1)}, 50, 9)
    assert alone.samples == pinned.samples


@pytest.mark.parametrize(
    ("values", "probabilities"),
    [
        ((1, 2), (0.5, 0.4)),
        ((1, 2), (1.5, -0.5)),
        ((1, 1), (0.5, 0.5)),
        ((1, 2), (1,)),
        ((1,), (1,)),
        ((1, 2), (float("nan"), 1)),
    ],
)
def test_bad_categorical(values, probabilities):
    with pytest.raises(VariableValidationError):
        Categorical(values, probabilities)


def test_migrations_match_models_and_rerun(tmp_path):
    url = f"sqlite:///{tmp_path / 'm.db'}"
    Store(url).db()
    Store(url).db()
    with sa.create_engine(url).connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), metadata) == []


def test_migrations_adopt_an_existing_database(tmp_path):
    url = f"sqlite:///{tmp_path / 'old.db'}"
    metadata.create_all(sa.create_engine(url))  # as earlier releases did
    assert Store(url).list("nobody") == []


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Store(f"sqlite:///{tmp_path / 'h.db'}")))


def account(client):
    body = {"email": f"{uuid4().hex}@example.com", "password": "long-password-1"}
    token = client.post("/auth/register", json=body).json()["token"]
    return {"authorization": f"Bearer {token}"}


def test_every_route_checks_login_and_ownership(client):
    owner, other = account(client), account(client)
    variable = dict(
        name="x", slug="x", data_type="float", kind="fixed", initial_value=1
    )
    project = client.post(
        "/projects", json={"name": "p", "variables": [variable]}, headers=owner
    ).json()["id"]
    checked = 0
    for path, methods in client.app.openapi()["paths"].items():
        url = path.format(project_id=project, scenario_id="s", simulation_id="r")
        for method in methods:
            if path in ("/auth/challenge", "/health", "/auth/register", "/auth/login"):
                continue
            assert client.request(method, url).status_code == 401, path
            if "{project_id}" in path:
                response = client.request(method, url, headers=other, json={})
                assert response.status_code == 404, path
                checked += 1
    assert checked >= 10


def test_limits_and_uniform_errors(client, monkeypatch):
    big = client.post("/auth/login", content=b"x" * 200_000)
    assert (big.status_code, big.json()["error"]) == (413, "PayloadTooLarge")
    assert set(client.get("/nope", headers=account(client)).json()) == {
        "error",
        "message",
    }
    monkeypatch.setenv("WHATIFI_REQUESTS_PER_MINUTE", "2")
    limited = TestClient(create_app(Store("sqlite://")))
    codes = [limited.get("/health").status_code for _ in range(3)]
    assert codes[-1] == 429
