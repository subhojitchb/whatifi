"""The immutable variable definition."""

import keyword
import re
from collections.abc import Mapping
from math import isfinite
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from engine.core.exceptions import VariableValidationError
from engine.core.types import DataType, Value, VariableKind, freeze, thaw
from engine.formulas.validator import FUNCTION_ARITY
from engine.variables.validation import check_value

SLUG_PATTERN = re.compile(r"[a-z][a-z0-9_]{0,63}")
NUMERIC_TYPES = (DataType.INTEGER, DataType.FLOAT)


class Variable(BaseModel):
    """A typed model variable.

    Construct with keyword arguments. Do not use ``model_copy(update=...)``,
    which skips validation in Pydantic.
    """

    model_config = ConfigDict(
        frozen=True, extra="forbid", strict=True, arbitrary_types_allowed=True
    )

    id: str = ""
    name: str
    slug: str
    description: str = ""
    data_type: DataType
    unit: str = ""
    kind: VariableKind
    initial_value: Any = None
    minimum: int | float | None = None
    maximum: int | float | None = None
    formula: str | None = None
    undefined_on_zero_division: bool = False
    metadata: Any = None

    def __init__(self, **data: Any) -> None:
        try:
            super().__init__(**data)
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(map(str, item['loc'])) or 'variable'}: {item['msg']}"
                for item in error.errors()
            )
            raise VariableValidationError(
                f"invalid variable '{data.get('slug', '?')}': {details}"
            ) from None

    @model_validator(mode="after")
    def _check_consistency(self) -> "Variable":
        slug = self.slug
        if (
            not SLUG_PATTERN.fullmatch(slug)
            or keyword.iskeyword(slug)
            or slug in FUNCTION_ARITY
        ):
            raise ValueError(f"'{slug}' is not a usable slug")
        if not self.name.strip():
            raise ValueError("name is required")
        bounds = [b for b in (self.minimum, self.maximum) if b is not None]
        if bounds and self.data_type not in NUMERIC_TYPES:
            raise ValueError("only numeric variables may have minimum or maximum")
        if not all(isfinite(b) for b in bounds):
            raise ValueError("bounds must be finite")
        if len(bounds) == 2 and bounds[0] > bounds[1]:
            raise ValueError("minimum exceeds maximum")

        if self.kind is VariableKind.DERIVED:
            if self.formula is None or not self.formula.strip():
                raise ValueError("derived variables require a formula")
            if self.initial_value is not None:
                raise ValueError("derived variables cannot have an initial value")
            if self.data_type not in NUMERIC_TYPES:
                raise ValueError("derived variables must be integer or float")
        else:
            if self.formula is not None:
                raise ValueError("only derived variables may have a formula")
            if self.undefined_on_zero_division:
                raise ValueError("undefined_on_zero_division needs a formula")
            if self.initial_value is None:
                raise ValueError("initial_value is required")
            object.__setattr__(
                self, "initial_value", self.validate_value(self.initial_value)
            )

        if not self.id:
            object.__setattr__(self, "id", str(uuid5(NAMESPACE_URL, f"whatifi:{slug}")))
        if self.metadata is not None and not isinstance(self.metadata, Mapping):
            raise ValueError("metadata must be a mapping")
        object.__setattr__(self, "metadata", freeze(self.metadata or {}))
        return self

    def validate_value(self, value: object) -> Value:
        """Check a value against this variable's type and range."""
        return check_value(self.slug, self.data_type, value, self.minimum, self.maximum)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible definition."""
        data = {name: getattr(self, name) for name in type(self).model_fields}
        data.update(
            data_type=self.data_type.value,
            kind=self.kind.value,
            metadata=thaw(self.metadata),
        )
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Variable":
        """Rebuild a variable from :meth:`to_dict` output."""
        try:
            fields = dict(data)
            fields["data_type"] = DataType(fields["data_type"])
            fields["kind"] = VariableKind(fields["kind"])
        except (KeyError, ValueError, TypeError) as error:
            raise VariableValidationError(f"invalid variable data: {error}") from None
        return cls(**fields)
