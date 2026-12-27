"""Strict value validation. Values are never parsed or truncated."""

from math import isfinite

from engine.core.constants import MAX_SAFE_FLOAT_INT
from engine.core.exceptions import VariableValidationError
from engine.core.types import DataType, Value


def check_value(
    slug: str,
    data_type: DataType,
    value: object,
    minimum: float | None = None,
    maximum: float | None = None,
) -> Value:
    """Validate a value and return it in its canonical form.

    The only conversion is int to float for FLOAT variables, and only when exact.
    """
    checked: Value
    if data_type is DataType.BOOLEAN and type(value) is bool:
        checked = value
    elif data_type is DataType.STRING and type(value) is str:
        checked = value
    elif data_type is DataType.INTEGER and type(value) is int:
        checked = value
    elif data_type is DataType.FLOAT and type(value) is float and isfinite(value):
        checked = value
    elif (
        data_type is DataType.FLOAT
        and type(value) is int
        and abs(value) <= MAX_SAFE_FLOAT_INT
    ):
        checked = float(value)
    else:
        raise VariableValidationError(
            f"'{slug}' requires a {data_type.value} value, got {type(value).__name__}"
            " (or a non-finite or unsafely large number)"
        )
    if isinstance(checked, int | float) and not isinstance(checked, bool):
        if minimum is not None and checked < minimum:
            raise VariableValidationError(f"'{slug}' is below its minimum {minimum}")
        if maximum is not None and checked > maximum:
            raise VariableValidationError(f"'{slug}' is above its maximum {maximum}")
    return checked
