"""Shared enumerations, value types and immutability helpers."""

from collections.abc import Mapping
from enum import StrEnum
from math import isfinite
from types import MappingProxyType
from typing import Any

Value = int | float | bool | str


class DataType(StrEnum):
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    STRING = "string"


class VariableKind(StrEnum):
    FIXED = "fixed"
    DECISION = "decision"
    UNCERTAIN = "uncertain"
    DERIVED = "derived"


def freeze(value: Any) -> Any:
    """Return a deeply read-only copy of JSON-compatible data."""
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise ValueError("mapping keys must be strings")
        return MappingProxyType({key: freeze(item) for key, item in value.items()})
    if isinstance(value, list | tuple):
        return tuple(freeze(item) for item in value)
    if value is None or isinstance(value, str | bool | int):
        return value
    if isinstance(value, float) and isfinite(value):
        return value
    raise ValueError(f"value of type {type(value).__name__} is not JSON-compatible")


def thaw(value: Any) -> Any:
    """Convert frozen data back to plain dictionaries and lists."""
    if isinstance(value, Mapping):
        return {key: thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw(item) for item in value]
    return value
