"""Registry enforcing unique slugs and identifiers."""

from collections.abc import Iterable, Iterator

from engine.core.exceptions import DuplicateVariableError, UnknownVariableError
from engine.variables.models import Variable


class VariableRegistry:
    """An ordered collection of variable definitions."""

    def __init__(self, variables: Iterable[Variable] = ()) -> None:
        self._by_slug: dict[str, Variable] = {}
        for variable in variables:
            self.add(variable)

    def add(self, variable: Variable) -> None:
        if variable.slug in self._by_slug:
            raise DuplicateVariableError(f"slug '{variable.slug}' already exists")
        self._check_id(variable)
        self._by_slug[variable.slug] = variable

    def replace(self, variable: Variable) -> None:
        """Replace the definition that has the same slug."""
        self.get(variable.slug)
        self._check_id(variable)
        self._by_slug[variable.slug] = variable

    def remove(self, slug: str) -> None:
        self.get(slug)
        del self._by_slug[slug]

    def get(self, slug: str) -> Variable:
        try:
            return self._by_slug[slug]
        except KeyError:
            raise UnknownVariableError(f"unknown variable '{slug}'") from None

    def _check_id(self, variable: Variable) -> None:
        for other in self._by_slug.values():
            if other.id == variable.id and other.slug != variable.slug:
                raise DuplicateVariableError(
                    f"identifier '{variable.id}' already exists"
                )

    def __iter__(self) -> Iterator[Variable]:
        return iter(tuple(self._by_slug.values()))

    def __len__(self) -> int:
        return len(self._by_slug)
