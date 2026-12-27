"""Startup expansion: a baseline with Hire, Outsource and Delay branches."""

from engine.core.types import DataType, VariableKind
from engine.scenarios.manager import ScenarioManager
from engine.scenarios.models import Scenario
from engine.simulation.runner import Simulator
from engine.variables.models import Variable


def _input(slug: str, value: int, data_type: DataType = DataType.FLOAT) -> Variable:
    return Variable(
        name=slug.replace("_", " ").title(),
        slug=slug,
        data_type=data_type,
        kind=VariableKind.DECISION,
        initial_value=value,
        minimum=0,
    )


def _derived(slug: str, formula: str, undefinable: bool = False) -> Variable:
    return Variable(
        name=slug.replace("_", " ").title(),
        slug=slug,
        data_type=DataType.FLOAT,
        kind=VariableKind.DERIVED,
        formula=formula,
        undefined_on_zero_division=undefinable,
    )


def build() -> tuple[ScenarioManager, dict[str, Scenario]]:
    """Create the model and its four scenarios. Money values are per month."""
    manager = ScenarioManager(
        "startup-expansion",
        [
            _input("initial_capital", 500_000),
            _input("monthly_revenue", 80_000),
            _input("operating_expenses", 50_000),
            _input("employees", 3, DataType.INTEGER),
            _derived("revenue", "monthly_revenue"),
            _derived("profit", "revenue - operating_expenses"),
            _derived("monthly_burn", "max(0, operating_expenses - revenue)"),
            _derived("cash_runway", "initial_capital / monthly_burn", undefinable=True),
        ],
    )
    baseline = manager.create_baseline()
    branches: dict[str, dict[str, object]] = {
        "Hire": {"employees": 4, "operating_expenses": 75_000},
        "Outsource": {"operating_expenses": 65_000},
        "Delay": {"operating_expenses": 40_000},
    }
    scenarios = {"Baseline": baseline}
    for name, overrides in branches.items():
        scenarios[name] = manager.create_child(baseline.id, name, overrides)
    return manager, scenarios


def main() -> None:
    manager, scenarios = build()
    simulator = Simulator(manager)
    print(f"{'Scenario':<10} {'Profit':>9} {'Burn':>7} {'Runway':>10}  Snapshot")
    for name, scenario in scenarios.items():
        result = simulator.run(scenario)
        out = result.outputs
        runway = out["cash_runway"]
        shown = "undefined" if runway is None else f"{runway:.1f} mo"
        print(
            f"{name:<10} {out['profit']:>9,.0f} {out['monthly_burn']:>7,.0f} "
            f"{shown:>10}  {result.snapshot.content_hash[:12]}"
        )


if __name__ == "__main__":
    main()
