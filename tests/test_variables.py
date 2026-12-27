import pytest

from engine.core.exceptions import DuplicateVariableError, VariableValidationError
from engine.core.types import DataType
from engine.variables.registry import VariableRegistry


@pytest.mark.parametrize(
    ("data_type", "value"),
    [
        (DataType.INTEGER, 3),
        (DataType.FLOAT, 2.5),
        (DataType.BOOLEAN, False),
        (DataType.STRING, "yes"),
    ],
)
def test_valid_values(make, data_type, value):
    assert make("x", value, data_type=data_type).initial_value == value


@pytest.mark.parametrize(
    ("data_type", "value"),
    [
        (DataType.INTEGER, 3.0),
        (DataType.INTEGER, True),
        (DataType.FLOAT, "1"),
        (DataType.FLOAT, float("nan")),
        (DataType.FLOAT, 2**53 + 1),
        (DataType.BOOLEAN, 1),
        (DataType.STRING, 5),
        (DataType.FLOAT, None),
    ],
)
def test_invalid_values_are_not_coerced(make, data_type, value):
    with pytest.raises(VariableValidationError):
        make("x", value, data_type=data_type)


def test_range(make):
    assert make("x", 5, minimum=5, maximum=5).initial_value == 5.0
    for value in (4, 6):
        with pytest.raises(VariableValidationError):
            make("x", value, minimum=5, maximum=5)
    with pytest.raises(VariableValidationError):
        make("x", 1, minimum=2, maximum=0)


@pytest.mark.parametrize("slug", ["Bad", "1x", "a-b", "max", "for", ""])
def test_bad_slugs(make, slug):
    with pytest.raises(VariableValidationError):
        make(slug, 1)


def test_derived_restrictions(make):
    with pytest.raises(VariableValidationError):
        make("x", 1, formula="1 + 1")
    with pytest.raises(VariableValidationError):
        make("x", formula="   ")
    with pytest.raises(VariableValidationError):
        make("x", formula="1", data_type=DataType.STRING)


def test_duplicates(make):
    registry = VariableRegistry([make("a", 1, id="same")])
    with pytest.raises(DuplicateVariableError):
        registry.add(make("a", 2))
    with pytest.raises(DuplicateVariableError):
        registry.add(make("b", 2, id="same"))


def test_metadata_is_copied_and_read_only(make):
    source = {"tags": ["a"]}
    variable = make("x", 1, metadata=source)
    source["tags"].append("b")
    assert variable.to_dict()["metadata"] == {"tags": ["a"]}
    with pytest.raises(TypeError):
        variable.metadata["tags"] = []
