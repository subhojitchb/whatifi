"""One-at-a-time sensitivity: move each input down and up, holding the rest."""

from dataclasses import dataclass

from engine.core.exceptions import SimulationExecutionError, VariableValidationError
from engine.core.types import DataType, Value
from engine.dependency.resolver import resolve
from engine.serialization.snapshot import Snapshot
from engine.simulation.deterministic import calculate
from engine.variables.models import NUMERIC_TYPES


@dataclass(frozen=True)
class Sensitivity:
    variable: str
    low_input: float
    high_input: float
    low_output: float | None
    high_output: float | None

    @property
    def swing(self) -> float | None:
        if self.low_output is None or self.high_output is None:
            return None
        return abs(self.high_output - self.low_output)


@dataclass(frozen=True)
class SensitivityReport:
    output: str
    change: float
    items: tuple[Sensitivity, ...]
    """Largest swing first; unknown swings last."""
    skipped: dict[str, str]


def analyse(snapshot: Snapshot, output: str, change: float = 0.1) -> SensitivityReport:
    """Measure how an output responds to a relative change in each input.

    Integer inputs move by at least 1, so compare their swings with care.
    """
    if not 0 < change <= 1:
        raise SimulationExecutionError("change must be in (0, 1]")
    variables = {v.slug: v for v in snapshot.variables}
    plan = resolve(snapshot.variables, snapshot.config)
    if output not in plan.order:
        raise SimulationExecutionError(f"'{output}' is not an output")

    def output_for(slug: str, value: Value) -> float | None:
        inputs = {**snapshot.inputs, slug: value}
        result = calculate(plan, variables, inputs, snapshot.config)
        found = result.outputs.get(output)
        return None if found is None else float(found)

    items: list[Sensitivity] = []
    skipped: dict[str, str] = {}
    for slug, base in sorted(snapshot.inputs.items()):
        variable = variables[slug]
        if variable.data_type not in NUMERIC_TYPES:
            continue
        assert isinstance(base, int | float)
        if base == 0:
            skipped[slug] = "base value is 0, so a relative change does nothing"
            continue
        step: int | float = abs(base) * change
        if variable.data_type is DataType.INTEGER:
            step = max(1, round(step))
        try:
            low = variable.validate_value(base - step)
            high = variable.validate_value(base + step)
        except VariableValidationError as error:
            skipped[slug] = str(error)
            continue
        assert isinstance(low, int | float) and isinstance(high, int | float)
        items.append(
            Sensitivity(slug, low, high, output_for(slug, low), output_for(slug, high))
        )
    items.sort(key=lambda s: (s.swing is None, -(s.swing or 0), s.variable))
    return SensitivityReport(output, change, tuple(items), skipped)
