import pytest

from engine.core.types import DataType
from engine.scenarios.manager import ScenarioManager
from engine.simulation.models import SimulationStatus
from engine.simulation.runner import Simulator


def run(variables):
    manager = ScenarioManager("p", variables)
    return Simulator(manager).run(manager.create_baseline())


def test_outputs_are_correct_and_repeatable(make):
    variables = [
        make("n", 12, data_type=DataType.INTEGER),
        make("price", 2.5),
        make("sales", formula="n * price"),
        make("boxes", formula="round(sales / 7)", data_type=DataType.INTEGER),
    ]
    first, second = run(variables), run(variables)
    assert first.status is SimulationStatus.SUCCESS
    assert first.outputs == {"sales": 30.0, "boxes": 4}
    assert first.outputs == second.outputs
    assert first.inputs == {"n": 12, "price": 2.5}


def test_errors_propagate_but_unrelated_values_survive(make):
    result = run(
        [
            make("z", 0),
            make("bad", formula="1 / z"),
            make("after", formula="bad + 1"),
            make("fine", formula="z + 2"),
        ]
    )
    assert result.status is SimulationStatus.FAILED
    assert result.outputs == {"fine": 2.0}
    assert [(e.variable, e.error_type) for e in result.errors] == [
        ("bad", "DivisionByZeroError"),
        ("after", "DependencyFailed"),
    ]


def test_undefined_is_opt_in_and_propagates_explicitly(make):
    result = run(
        [
            make("z", 0),
            make("runway", formula="1 / z", undefined_on_zero_division=True),
            make("years", formula="runway / 12", undefined_on_zero_division=True),
            make("strict", formula="runway + 1"),
        ]
    )
    assert result.outputs == {"runway": None, "years": None}
    assert [e.variable for e in result.errors] == ["strict"]


@pytest.mark.parametrize(
    ("formula", "extra"),
    [("5 / 2", {"data_type": DataType.INTEGER}), ("11", {"maximum": 10})],
)
def test_derived_type_and_range(make, formula, extra):
    result = run([make("x", formula=formula, **extra)])
    assert result.status is SimulationStatus.FAILED
    assert result.errors[0].error_type == "VariableValidationError"
