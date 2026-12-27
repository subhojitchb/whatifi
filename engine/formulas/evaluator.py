"""Evaluate expression trees with explicit, bounded arithmetic."""

import math
from collections.abc import Mapping

from engine.core.configuration import EngineConfig
from engine.core.exceptions import (
    DivisionByZeroError,
    FormulaEvaluationError,
    UnknownVariableError,
)
from engine.formulas.ast_nodes import (
    Binary,
    Call,
    Expression,
    Node,
    Number,
    Reference,
    Unary,
)

Numeric = int | float


def evaluate(
    expression: Expression,
    values: Mapping[str, object],
    config: EngineConfig | None = None,
) -> Numeric:
    """Calculate an expression using the given variable values."""
    return _evaluate(expression.root, values, config or EngineConfig())


def _evaluate(
    node: Node, values: Mapping[str, object], config: EngineConfig
) -> Numeric:
    match node:
        case Number(value):
            return value
        case Reference(slug):
            if slug not in values:
                raise UnknownVariableError(f"unknown variable '{slug}'")
            found = values[slug]
            if isinstance(found, bool) or not isinstance(found, int | float):
                raise FormulaEvaluationError(f"'{slug}' is not a number")
            return _check(found, config)
        case Unary(operator, operand):
            inner = _evaluate(operand, values, config)
            return -inner if operator == "-" else inner
        case Binary(operator, left, right):
            a = _evaluate(left, values, config)
            b = _evaluate(right, values, config)
            return _check(_binary(operator, a, b, config), config)
        case Call(function, arguments):
            args = [_evaluate(arg, values, config) for arg in arguments]
            return _check(_call(function, args), config)


def _check(value: object, config: EngineConfig) -> Numeric:
    if isinstance(value, float) and math.isfinite(value):
        return value
    if isinstance(value, int) and value.bit_length() <= config.max_int_bits:
        return value
    raise FormulaEvaluationError("result is not a finite real number within limits")


def _binary(operator: str, a: Numeric, b: Numeric, config: EngineConfig) -> object:
    if (operator in ("/", "%") and b == 0) or (operator == "**" and a == 0 and b < 0):
        raise DivisionByZeroError("division by zero")
    try:
        match operator:
            case "+":
                return a + b
            case "-":
                return a - b
            case "*":
                return a * b
            case "/":
                return a / b
            case "%":
                return a % b
            case "**":
                # Bound the size before computing, so huge powers cannot hang.
                if abs(a) > 1 and b > 0 and b * math.log2(abs(a)) > config.max_int_bits:
                    raise FormulaEvaluationError("exponentiation result is too large")
                return a**b
    except OverflowError:
        raise FormulaEvaluationError("numeric overflow") from None
    raise FormulaEvaluationError(f"unsupported operator '{operator}'")


def _call(function: str, args: list[Numeric]) -> object:
    try:
        match function:
            case "abs":
                return abs(args[0])
            case "min":
                return min(args)
            case "max":
                return max(args)
            case "round":
                if len(args) == 1:
                    return round(args[0])
                digits = args[1]
                if not isinstance(digits, int) or not -15 <= digits <= 15:
                    raise FormulaEvaluationError("round digits must be -15 to 15")
                return round(args[0], digits)
            case "sqrt":
                return math.sqrt(args[0])
            case "log":
                return math.log(*args)
            case "exp":
                return math.exp(args[0])
    except ZeroDivisionError:  # log(x, 1)
        raise DivisionByZeroError(f"division by zero in {function}()") from None
    except (ValueError, OverflowError):
        raise FormulaEvaluationError(f"invalid input for {function}()") from None
    raise FormulaEvaluationError(f"unsupported function '{function}'")
