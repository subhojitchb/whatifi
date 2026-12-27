import pytest

from engine.core.exceptions import InvalidScenarioError, ScenarioOverrideError
from engine.scenarios.manager import InMemoryScenarioRepository, ScenarioManager


@pytest.fixture
def manager(make):
    return ScenarioManager(
        "p",
        [make("cost", 100, minimum=0), make("staff", 3), make("two", formula="cost*2")],
    )


def test_inheritance_and_branch_isolation(manager):
    base = manager.create_baseline()
    a = manager.create_child(base.id, "A", {"cost": 200})
    b = manager.create_child(base.id, "B", {"staff": 9})
    grandchild = manager.create_child(a.id, "A2", {"staff": 5})
    assert manager.values(base) == {"cost": 100, "staff": 3}
    assert manager.values(a) == {"cost": 200, "staff": 3}
    assert manager.values(b) == {"cost": 100, "staff": 9}
    assert manager.values(grandchild) == {"cost": 200, "staff": 5}


def test_parent_edits_do_not_leak_until_rebase(manager):
    base = manager.create_baseline()
    child = manager.create_child(base.id, "C")
    newer = manager.update(base.id, {"cost": 500})
    assert newer.version == 2
    assert manager.values(child)["cost"] == 100
    assert manager.values(manager.update(child.id, {"staff": 4}))["cost"] == 100
    assert manager.values(manager.rebase(child.id)) == {"cost": 500, "staff": 4}
    assert manager.values(manager.get(child.id, 1)) == {"cost": 100, "staff": 3}


def test_clone_and_unset(manager):
    base = manager.create_baseline()
    child = manager.create_child(base.id, "C", {"cost": 7})
    for source in (base, child):
        copy = manager.clone(source.id, "copy")
        assert copy.id != source.id
        assert manager.values(copy) == manager.values(source)
    assert manager.values(manager.update(child.id, unset=["cost"]))["cost"] == 100


def test_state_is_copied(manager):
    base = manager.create_baseline()
    overrides = {"cost": 1}
    child = manager.create_child(base.id, "C", overrides)
    overrides["cost"] = 999
    assert child.overrides["cost"] == 1
    with pytest.raises(TypeError):
        child.overrides["cost"] = 2


@pytest.mark.parametrize(
    "overrides", [{"two": 1}, {"ghost": 1}, {"cost": "1"}, {"cost": -1}]
)
def test_invalid_overrides_save_nothing(manager, overrides):
    base = manager.create_baseline()
    with pytest.raises(ScenarioOverrideError):
        manager.update(base.id, overrides)
    assert manager.get(base.id).version == 1


def test_invalid_relationships(make):
    repository = InMemoryScenarioRepository()
    one = ScenarioManager("one", [make("x", 1)], repository)
    two = ScenarioManager("two", [make("x", 1)], repository)
    base = one.create_baseline()
    with pytest.raises(InvalidScenarioError):
        one.create_baseline()
    with pytest.raises(InvalidScenarioError):
        one.create_child("nope", "C")
    with pytest.raises(InvalidScenarioError, match="another project"):
        two.create_child(base.id, "C")
    with pytest.raises(InvalidScenarioError):
        one.get(base.id, 0)
    with pytest.raises(InvalidScenarioError):
        one.rebase(base.id)
