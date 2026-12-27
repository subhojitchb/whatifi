"""Smallest end-to-end use of the engine."""

from engine.core.types import DataType, VariableKind
from engine.scenarios.manager import ScenarioManager
from engine.simulation.runner import Simulator
from engine.variables.models import Variable


def main() -> None:
    variables = [
        Variable(
            name="Customers",
            slug="customers",
            data_type=DataType.INTEGER,
            kind=VariableKind.DECISION,
            initial_value=100,
            minimum=0,
        ),
        Variable(
            name="Average spend",
            slug="average_spend",
            data_type=DataType.FLOAT,
            kind=VariableKind.UNCERTAIN,
            initial_value=250.0,
        ),
        Variable(
            name="Revenue",
            slug="revenue",
            data_type=DataType.FLOAT,
            kind=VariableKind.DERIVED,
            formula="customers * average_spend",
        ),
    ]
    manager = ScenarioManager("demo", variables)
    baseline = manager.create_baseline()
    growth = manager.create_child(baseline.id, "Growth", {"customers": 140})
    for scenario in (baseline, growth):
        print(scenario.name, dict(Simulator(manager).run(scenario).outputs))


if __name__ == "__main__":
    main()
