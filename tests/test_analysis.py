"""Expected values come from the distributions' formulas and hand arithmetic."""

import pytest

from engine.analysis.distributions import Normal, Triangular, Uniform
from engine.analysis.monte_carlo import run_monte_carlo
from engine.analysis.sensitivity import analyse
from engine.core.exceptions import SimulationExecutionError, VariableValidationError
from engine.core.types import DataType, VariableKind
from engine.scenarios.manager import ScenarioManager
from engine.simulation.runner import Simulator

UNCERTAIN = {"kind": VariableKind.UNCERTAIN}


def snapshot_of(variables):
    manager = ScenarioManager("p", variables)
    return Simulator(manager).run(manager.create_baseline()).snapshot


@pytest.fixture
def snapshot(make):
    return snapshot_of(
        [
            make("revenue", 80, **UNCERTAIN),
            make("cost", 50),
            make("profit", formula="revenue - cost"),
        ]
    )


def test_uniform_statistics(snapshot):
    # Profit is uniform on [-10, 90]: mean 40, P(loss) 0.1, median 40.
    result = run_monte_carlo(snapshot, {"revenue": Uniform(40, 140)}, 20_000, 1)
    stats = result.summary("profit")
    assert stats.mean == pytest.approx(40, abs=1)
    assert stats.p50 == pytest.approx(40, abs=1.5)
    assert result.probability_below("profit", 0) == pytest.approx(0.1, abs=0.01)


def test_seed_controls_reproducibility(snapshot):
    dist = {"revenue": Normal(80, 5)}
    first = run_monte_carlo(snapshot, dist, 100, 7).samples
    assert first == run_monte_carlo(snapshot, dist, 100, 7).samples
    assert first != run_monte_carlo(snapshot, dist, 100, 8).samples


def test_out_of_range_draws_fail_instead_of_clipping(make):
    snap = snapshot_of([make("x", 5, minimum=0, **UNCERTAIN), make("y", formula="x")])
    result = run_monte_carlo(snap, {"x": Uniform(-10, 10)}, 2_000, 3)
    assert result.failed_runs == pytest.approx(1_000, abs=100)
    assert result.summary("y").count == 2_000 - result.failed_runs
    assert result.summary("y").minimum >= 0


def test_undefined_outputs_are_counted(make):
    snap = snapshot_of(
        [
            make("x", 0),
            make("y", formula="1 / x", undefined_on_zero_division=True),
        ]
    )
    result = run_monte_carlo(snap, {}, 5)
    assert result.undefined_runs["y"] == 5
    assert result.summary("y") is None
    assert result.probability_below("y", 1) is None


@pytest.mark.parametrize("slug", ["cost", "profit", "ghost"])
def test_only_uncertain_variables_can_be_sampled(snapshot, slug):
    with pytest.raises(SimulationExecutionError):
        run_monte_carlo(snapshot, {slug: Uniform(0, 1)})


@pytest.mark.parametrize(
    "build",
    [lambda: Uniform(1, 1), lambda: Normal(0, 0), lambda: Triangular(0, 3, 2)],
)
def test_bad_distributions(build):
    with pytest.raises(VariableValidationError):
        build()


def test_sensitivity_ranking(snapshot):
    # Revenue 80 +/-10% swings profit by 16; cost 50 +/-10% swings it by 10.
    report = analyse(snapshot, "profit")
    assert [(i.variable, i.swing) for i in report.items] == [
        ("revenue", 16),
        ("cost", 10),
    ]


def test_sensitivity_integers_and_skips(make):
    snap = snapshot_of(
        [
            make("n", 3, data_type=DataType.INTEGER),
            make("z", 0),
            make("out", formula="n * 10 + z"),
        ]
    )
    report = analyse(snap, "out")
    assert report.items[0].swing == 20
    assert "z" in report.skipped
