"""Pure calculation of derived variables. No I/O, clock or randomness."""

from collections.abc import Mapping
from dataclasses import dataclass

from engine.core.configuration import EngineConfig
from engine.core.exceptions import (
    DivisionByZeroError,
    FormulaEvaluationError,
    VariableValidationError,
)
from engine.core.types import Value
from engine.dependency.resolver import EvaluationPlan
from engine.formulas.evaluator import evaluate
from engine.simulation.models import CalculationError
from engine.variables.models import Variable


@dataclass(frozen=True)
class Calculation:
    outputs: dict[str, int | float | None]
    undefined: dict[str, str]
    errors: tuple[CalculationError, ...]


def calculate(
    plan: EvaluationPlan,
    variables: Mapping[str, Variable],
    inputs: Mapping[str, Value],
    config: EngineConfig,
) -> Calculation:
    """Evaluate in dependency order.

    A failure skips dependents; unrelated variables are still calculated.
    """
    known: dict[str, object] = dict(inputs)
    outputs: dict[str, int | float | None] = {}
    undefined: dict[str, str] = {}
    errors: list[CalculationError] = []
    failed: set[str] = set()

    for slug in plan.order:
        variable = variables[slug]
        needs = plan.dependencies[slug]
        if blocked := sorted(needs & failed):
            failed.add(slug)
            message = f"skipped because '{blocked[0]}' failed"
            errors.append(CalculationError(slug, "DependencyFailed", message))
            continue
        try:
            if missing := sorted(needs & undefined.keys()):
                if not variable.undefined_on_zero_division:
                    raise FormulaEvaluationError(f"'{missing[0]}' is undefined")
                outputs[slug] = None
                undefined[slug] = f"'{missing[0]}' is undefined"
                continue
            result = evaluate(plan.expressions[slug], known, config)
            checked = variable.validate_value(result)
            assert isinstance(checked, int | float)
            outputs[slug] = known[slug] = checked
        except DivisionByZeroError as error:
            if variable.undefined_on_zero_division:
                outputs[slug] = None
                undefined[slug] = str(error)
            else:
                failed.add(slug)
                errors.append(CalculationError(slug, type(error).__name__, str(error)))
        except (FormulaEvaluationError, VariableValidationError) as error:
            failed.add(slug)
            errors.append(CalculationError(slug, type(error).__name__, str(error)))

    return Calculation(outputs, undefined, tuple(errors))
