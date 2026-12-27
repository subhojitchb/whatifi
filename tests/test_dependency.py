import pytest

from engine.core.exceptions import (
    CircularDependencyError,
    DependencyResolutionError,
    UnknownVariableError,
)
from engine.core.types import DataType
from engine.dependency.graph import DependencyGraph
from engine.dependency.resolver import resolve


def test_order_ignores_declaration_order(make):
    plan = resolve(
        [
            make("profit", formula="revenue - costs"),
            make("revenue", formula="customers * spend"),
            make("customers", 2),
            make("spend", 3),
            make("costs", 1),
        ]
    )
    assert plan.order == ("revenue", "profit")
    assert plan.dependencies["profit"] == {"revenue", "costs"}


def test_cycle_names_only_the_loop():
    graph = DependencyGraph(
        {
            "a_tail": ["profit"],
            "profit": ["revenue"],
            "revenue": ["expenses"],
            "expenses": ["profit"],
        }
    )
    with pytest.raises(CircularDependencyError) as caught:
        graph.topological_order()
    cycle = caught.value.cycle
    assert cycle[0] == cycle[-1]
    assert set(cycle) == {"profit", "revenue", "expenses"}


def test_self_reference(make):
    with pytest.raises(CircularDependencyError, match="a -> a"):
        resolve([make("a", formula="a + 1")])


def test_unknown_and_non_numeric_references(make):
    with pytest.raises(UnknownVariableError, match="ghost"):
        resolve([make("a", formula="ghost + 1")])
    flag = make("flag", True, data_type=DataType.BOOLEAN)
    with pytest.raises(DependencyResolutionError):
        resolve([flag, make("a", formula="flag + 1")])


def test_revalidation_after_change(make):
    base = make("base", 1)
    a = make("a", formula="base")
    assert resolve([base, a, make("b", formula="a")]).order == ("a", "b")
    with pytest.raises(CircularDependencyError):
        resolve([base, make("a", formula="b"), make("b", formula="a")])
