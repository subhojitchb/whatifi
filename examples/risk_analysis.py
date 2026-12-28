"""How risky is the Hire branch when revenue is uncertain?"""

from engine.analysis.distributions import Triangular
from engine.analysis.monte_carlo import run_monte_carlo
from engine.analysis.sensitivity import analyse
from engine.core.types import DataType, VariableKind
from engine.scenarios.manager import ScenarioManager
from engine.simulation.runner import Simulator
from engine.variables.models import Variable


def main() -> None:
    def variable(slug: str, kind: VariableKind, **extra: object) -> Variable:
        return Variable(
            name=slug, slug=slug, data_type=DataType.FLOAT, kind=kind, **extra
        )

    manager = ScenarioManager(
        "risk",
        [
            variable("revenue", VariableKind.UNCERTAIN, initial_value=80_000),
            variable("expenses", VariableKind.DECISION, initial_value=50_000),
            variable("profit", VariableKind.DERIVED, formula="revenue - expenses"),
        ],
    )
    baseline = manager.create_baseline()
    hire = manager.create_child(baseline.id, "Hire", {"expenses": 75_000})
    snapshot = Simulator(manager).run(hire).snapshot

    result = run_monte_carlo(
        snapshot, {"revenue": Triangular(60_000, 80_000, 110_000)}, seed=42
    )
    stats = result.summary("profit")
    assert stats is not None
    print(f"Mean profit: {stats.mean:,.0f}")
    print(f"90% range:   {stats.p5:,.0f} to {stats.p95:,.0f}")
    print(f"Loss chance: {result.probability_below('profit', 0):.1%}")
    for item in analyse(snapshot, "profit").items:
        print(f"Swing from {item.variable}: {item.swing:,.0f}")


if __name__ == "__main__":
    main()
