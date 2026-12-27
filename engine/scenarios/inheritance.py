"""Override validation and state inheritance."""

from collections.abc import Callable, Mapping
from types import MappingProxyType

from engine.core.exceptions import ScenarioOverrideError, VariableValidationError
from engine.core.types import Value, VariableKind
from engine.scenarios.models import Scenario
from engine.variables.models import Variable


def validate_overrides(
    variables: Mapping[str, Variable], overrides: Mapping[str, object]
) -> Mapping[str, Value]:
    """Return a read-only, validated copy of the overrides.

    FIXED variables may be overridden: that is an explicit change to the model
    for this branch. DERIVED variables never may.
    """
    checked: dict[str, Value] = {}
    for slug, value in overrides.items():
        variable = variables.get(slug)
        if variable is None:
            raise ScenarioOverrideError(f"unknown variable '{slug}'")
        if variable.kind is VariableKind.DERIVED:
            raise ScenarioOverrideError(
                f"derived variable '{slug}' cannot be overridden"
            )
        try:
            checked[slug] = variable.validate_value(value)
        except VariableValidationError as error:
            raise ScenarioOverrideError(str(error)) from None
    return MappingProxyType(checked)


def effective_values(
    variables: Mapping[str, Variable],
    scenario: Scenario,
    lookup: Callable[[str, int], Scenario],
) -> Mapping[str, Value]:
    """Merge initial values with overrides along the pinned parent chain."""
    chain = [scenario]
    while chain[-1].parent_id is not None:
        parent_version = chain[-1].parent_version
        assert parent_version is not None
        chain.append(lookup(chain[-1].parent_id, parent_version))
    values: dict[str, Value] = {
        slug: v.initial_value
        for slug, v in variables.items()
        if v.kind is not VariableKind.DERIVED
    }
    for ancestor in reversed(chain):
        values.update(ancestor.overrides)
    return MappingProxyType(values)
