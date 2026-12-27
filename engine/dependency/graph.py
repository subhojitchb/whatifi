"""Directed dependency graph with deterministic topological sorting."""

import heapq
from collections.abc import Iterable, Mapping

from engine.core.exceptions import CircularDependencyError, UnknownVariableError


class DependencyGraph:
    """Maps each variable to the variables it depends on."""

    def __init__(self, dependencies: Mapping[str, Iterable[str]]) -> None:
        self._dependencies = {k: frozenset(v) for k, v in dependencies.items()}
        for slug, needed in sorted(self._dependencies.items()):
            missing = sorted(needed - self._dependencies.keys())
            if missing:
                raise UnknownVariableError(
                    f"'{slug}' references unknown variable(s): {', '.join(missing)}"
                )

    def dependencies_of(self, slug: str) -> frozenset[str]:
        return self._dependencies[slug]

    def topological_order(self) -> tuple[str, ...]:
        """Kahn's algorithm; ties are broken alphabetically."""
        waiting = {slug: len(deps) for slug, deps in self._dependencies.items()}
        dependents: dict[str, list[str]] = {slug: [] for slug in self._dependencies}
        for slug, deps in self._dependencies.items():
            for dependency in deps:
                dependents[dependency].append(slug)
        ready = [slug for slug, count in waiting.items() if count == 0]
        heapq.heapify(ready)
        order: list[str] = []
        while ready:
            slug = heapq.heappop(ready)
            order.append(slug)
            for dependent in dependents[slug]:
                waiting[dependent] -= 1
                if waiting[dependent] == 0:
                    heapq.heappush(ready, dependent)
        if len(order) != len(self._dependencies):
            raise CircularDependencyError(self._find_cycle(set(order)))
        return tuple(order)

    def _find_cycle(self, resolved: set[str]) -> tuple[str, ...]:
        # Every unresolved node has an unresolved dependency, so walking must repeat.
        path = [min(self._dependencies.keys() - resolved)]
        seen = {path[0]: 0}
        while True:
            step = min(self._dependencies[path[-1]] - resolved)
            if step in seen:
                return (*path[seen[step] :], step)
            seen[step] = len(path)
            path.append(step)
