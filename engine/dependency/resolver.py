"""Turn variable definitions into a validated evaluation plan."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from engine.core.configuration import EngineConfig
from engine.core.exceptions import DependencyResolutionError
from engine.dependency.graph import DependencyGraph
from engine.formulas.ast_nodes import Expression
from engine.formulas.parser import parse
from engine.variables.models import NUMERIC_TYPES, Variable
from engine.variables.registry import VariableRegistry


@dataclass(frozen=True)
class EvaluationPlan:
    order: tuple[str, ...]
    """Derived variables only, in the order they must be calculated."""
    expressions: Mapping[str, Expression]
    dependencies: Mapping[str, frozenset[str]]


def resolve(
    variables: Iterable[Variable], config: EngineConfig | None = None
) -> EvaluationPlan:
    """Validate all formulas and references. Call again after any modification."""
    registry = VariableRegistry(variables)
    expressions = {
        v.slug: parse(v.formula, config) for v in registry if v.formula is not None
    }
    dependencies = {
        v.slug: expressions[v.slug].references if v.slug in expressions else frozenset()
        for v in registry
    }
    graph = DependencyGraph(dependencies)
    for slug, expression in expressions.items():
        for reference in expression.references:
            if registry.get(reference).data_type not in NUMERIC_TYPES:
                raise DependencyResolutionError(
                    f"'{slug}' references non-numeric variable '{reference}'"
                )
    order = tuple(s for s in graph.topological_order() if s in expressions)
    return EvaluationPlan(
        order, MappingProxyType(expressions), MappingProxyType(dependencies)
    )
