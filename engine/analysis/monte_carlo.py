"""Seeded Monte Carlo simulation over a snapshot.

Inputs are sampled independently. Correlations are not modelled.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from engine.analysis.distributions import Distribution
from engine.core.exceptions import SimulationExecutionError, VariableValidationError
from engine.core.types import DataType, VariableKind
from engine.dependency.resolver import resolve
from engine.serialization.snapshot import Snapshot
from engine.simulation.deterministic import calculate

MAX_RUNS = 100_000


@dataclass(frozen=True)
class Summary:
    count: int
    mean: float
    std: float
    minimum: float
    p5: float
    p50: float
    p95: float
    maximum: float


@dataclass(frozen=True)
class MonteCarloResult:
    snapshot: Snapshot
    distributions: Mapping[str, Distribution]
    """Distributions actually sampled; pinned variables are excluded."""
    seed: int
    runs: int
    numpy_version: str
    failed_runs: int
    failures: Mapping[str, int]
    samples: Mapping[str, tuple[float, ...]]
    """Defined values of each derived variable, from successful runs only."""
    undefined_runs: Mapping[str, int]

    def summary(self, slug: str) -> Summary | None:
        """Statistics for an output, or None if it was never defined."""
        data = np.array(self._values(slug))
        if data.size == 0:
            return None
        p5, p50, p95 = np.percentile(data, [5, 50, 95])
        return Summary(
            count=data.size,
            mean=float(data.mean()),
            std=float(data.std()),
            minimum=float(data.min()),
            p5=float(p5),
            p50=float(p50),
            p95=float(p95),
            maximum=float(data.max()),
        )

    def probability_below(self, slug: str, threshold: float) -> float | None:
        """Share of defined values strictly below the threshold."""
        data = self._values(slug)
        return sum(v < threshold for v in data) / len(data) if data else None

    def _values(self, slug: str) -> tuple[float, ...]:
        try:
            return self.samples[slug]
        except KeyError:
            raise SimulationExecutionError(f"'{slug}' is not an output") from None


def run_monte_carlo(
    snapshot: Snapshot,
    distributions: Mapping[str, Distribution],
    runs: int = 10_000,
    seed: int = 0,
) -> MonteCarloResult:
    """Sample UNCERTAIN inputs and recalculate the model for each draw.

    A variable overridden by the scenario chain should not be passed here unless
    you intend the distribution to replace that value. A draw outside a
    variable's range fails that run; values are never clipped.
    """
    if not 1 <= runs <= MAX_RUNS:
        raise SimulationExecutionError(f"runs must be between 1 and {MAX_RUNS}")
    if seed < 0:
        raise SimulationExecutionError("seed must not be negative")
    variables = {v.slug: v for v in snapshot.variables}
    for slug in distributions:
        variable = variables.get(slug)
        if (
            variable is None
            or variable.kind is not VariableKind.UNCERTAIN
            or variable.data_type is not DataType.FLOAT
        ):
            raise SimulationExecutionError(
                f"'{slug}' must be an UNCERTAIN float variable"
            )

    rng = np.random.default_rng(seed)
    drawn = {
        slug: distributions[slug].sample(rng, runs).tolist()
        for slug in sorted(distributions)
    }
    plan = resolve(snapshot.variables, snapshot.config)
    samples: dict[str, list[float]] = {slug: [] for slug in plan.order}
    undefined = dict.fromkeys(plan.order, 0)
    failures: dict[str, int] = {}
    failed_runs = 0

    for index in range(runs):
        inputs = dict(snapshot.inputs)
        try:
            for slug, column in drawn.items():
                inputs[slug] = variables[slug].validate_value(column[index])
        except VariableValidationError as error:
            failed_runs += 1
            failures[str(error)] = failures.get(str(error), 0) + 1
            continue
        result = calculate(plan, variables, inputs, snapshot.config)
        if result.errors:
            failed_runs += 1
            first = f"{result.errors[0].variable}: {result.errors[0].message}"
            failures[first] = failures.get(first, 0) + 1
            continue
        for slug, value in result.outputs.items():
            if value is None:
                undefined[slug] += 1
            else:
                samples[slug].append(float(value))

    return MonteCarloResult(
        snapshot=snapshot,
        distributions=MappingProxyType(dict(distributions)),
        seed=seed,
        runs=runs,
        numpy_version=np.__version__,
        failed_runs=failed_runs,
        failures=MappingProxyType(failures),
        samples=MappingProxyType({k: tuple(v) for k, v in samples.items()}),
        undefined_runs=MappingProxyType(undefined),
    )
