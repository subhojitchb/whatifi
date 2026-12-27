import json

import pytest

from engine.core.exceptions import SnapshotValidationError
from engine.scenarios.manager import ScenarioManager
from engine.serialization.snapshot import Snapshot
from engine.simulation.runner import Simulator, replay


@pytest.fixture
def setup(make):
    manager = ScenarioManager("p", [make("x", 2), make("y", formula="x * 10")])
    base = manager.create_baseline()
    return manager, base, Simulator(manager).run(base)


def test_hash_ignores_time_and_execution_id(setup):
    manager, base, first = setup
    second = Simulator(manager).run(base)
    assert first.simulation_id != second.simulation_id
    assert first.snapshot.content_hash == second.snapshot.content_hash
    assert len(first.snapshot.content_hash) == 64


def test_old_snapshot_survives_scenario_edits(setup):
    manager, base, old = setup
    text = old.snapshot.to_json()
    edited = Simulator(manager).run(manager.update(base.id, {"x": 9}))
    assert edited.snapshot.content_hash != old.snapshot.content_hash
    restored = replay(Snapshot.from_json(text))
    assert restored.outputs == {"y": 20.0}
    assert restored.scenario_version == 1


def test_result_is_json_compatible(setup):
    assert json.loads(json.dumps(setup[2].to_dict()))["outputs"] == {"y": 20.0}


@pytest.mark.parametrize("change", [{"inputs": {"x": 3.0}}, {"schema_version": 99}])
def test_modified_snapshot_is_rejected(setup, change):
    data = {**setup[2].snapshot.to_dict(), **change}
    with pytest.raises(SnapshotValidationError):
        Snapshot.from_dict(data)


@pytest.mark.parametrize("text", ["nope", "[]", "{}"])
def test_malformed_snapshot_is_rejected(text):
    with pytest.raises(SnapshotValidationError):
        Snapshot.from_json(text)
