"""Expected figures are worked out by hand from the scenario inputs."""

import pytest

from engine.simulation.runner import Simulator
from examples.startup_expansion import build


@pytest.mark.parametrize(
    ("name", "profit"),
    [("Baseline", 30_000), ("Hire", 5_000), ("Outsource", 15_000), ("Delay", 40_000)],
)
def test_profitable_branches(name, profit):
    manager, scenarios = build()
    result = Simulator(manager).run(scenarios[name])
    assert result.outputs == {
        "revenue": 80_000,
        "profit": profit,
        "monthly_burn": 0,
        "cash_runway": None,
    }
    assert "cash_runway" in result.undefined


def test_loss_making_branch_has_runway():
    # Revenue 30,000 against 50,000 costs: burn 20,000, so 500,000 lasts 25 months.
    manager, scenarios = build()
    weak = manager.create_child(
        scenarios["Baseline"].id, "Weak sales", {"monthly_revenue": 30_000}
    )
    outputs = Simulator(manager).run(weak).outputs
    assert outputs["profit"] == -20_000
    assert outputs["monthly_burn"] == 20_000
    assert outputs["cash_runway"] == 25
