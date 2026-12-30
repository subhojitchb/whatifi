import os

import pytest

from engine.core.types import DataType, VariableKind
from engine.variables.models import Variable

# Other tests sign up without solving the robot puzzle.
os.environ.setdefault("WHATIFI_CAPTCHA_BITS", "0")


@pytest.fixture
def make():
    """Factory: an input when value is given, derived when formula is given."""

    def _make(slug, value=None, formula=None, data_type=DataType.FLOAT, **extra):
        kind = VariableKind.DERIVED if formula else VariableKind.DECISION
        fields = dict(name=slug, slug=slug, data_type=data_type, kind=kind)
        return Variable(
            **{**fields, "initial_value": value, "formula": formula, **extra}
        )

    return _make
