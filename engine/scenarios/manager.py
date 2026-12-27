"""Create, version and branch scenarios for one project."""

from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from engine.core.configuration import EngineConfig
from engine.core.exceptions import InvalidScenarioError
from engine.core.types import Value
from engine.dependency.resolver import EvaluationPlan, resolve
from engine.scenarios.inheritance import effective_values, validate_overrides
from engine.scenarios.models import Scenario
from engine.variables.models import Variable


class ScenarioRepository(Protocol):
    """Storage boundary; a PostgreSQL adapter can implement this later."""

    def add(self, scenario: Scenario) -> None: ...

    def versions(self, scenario_id: str) -> tuple[Scenario, ...]: ...

    def has_baseline(self, project_id: str) -> bool: ...


class InMemoryScenarioRepository:
    def __init__(self) -> None:
        self._items: dict[str, list[Scenario]] = {}

    def add(self, scenario: Scenario) -> None:
        history = self._items.setdefault(scenario.id, [])
        if scenario.version != len(history) + 1:
            raise InvalidScenarioError("scenario version conflict")
        history.append(scenario)

    def versions(self, scenario_id: str) -> tuple[Scenario, ...]:
        return tuple(self._items.get(scenario_id, ()))

    def has_baseline(self, project_id: str) -> bool:
        return any(
            h[0].project_id == project_id and h[0].is_baseline
            for h in self._items.values()
        )


class ScenarioManager:
    """Manages scenarios over a fixed set of variable definitions.

    Definitions are fixed for the manager's lifetime so that old scenario
    versions stay reproducible.
    """

    def __init__(
        self,
        project_id: str,
        variables: Iterable[Variable],
        repository: ScenarioRepository | None = None,
        config: EngineConfig | None = None,
    ) -> None:
        definitions = tuple(variables)
        self.project_id = project_id
        self.config = config or EngineConfig()
        self.plan: EvaluationPlan = resolve(definitions, self.config)
        self.variables: Mapping[str, Variable] = {v.slug: v for v in definitions}
        self._repository = repository or InMemoryScenarioRepository()

    def create_baseline(
        self,
        name: str = "Baseline",
        overrides: Mapping[str, object] | None = None,
        description: str = "",
    ) -> Scenario:
        if self._repository.has_baseline(self.project_id):
            raise InvalidScenarioError("project already has a baseline")
        return self._save(str(uuid4()), name, description, 1, overrides or {}, None)

    def create_child(
        self,
        parent_id: str,
        name: str,
        overrides: Mapping[str, object] | None = None,
        description: str = "",
    ) -> Scenario:
        """Branch from the parent's latest version, which is then pinned."""
        parent = self.get(parent_id)
        return self._save(str(uuid4()), name, description, 1, overrides or {}, parent)

    def update(
        self,
        scenario_id: str,
        overrides: Mapping[str, object] | None = None,
        unset: Iterable[str] = (),
    ) -> Scenario:
        """Save a new version with changed overrides."""
        current = self.get(scenario_id)
        merged: dict[str, object] = dict(current.overrides)
        for slug in unset:
            if slug not in merged:
                raise InvalidScenarioError(f"'{slug}' is not overridden")
            del merged[slug]
        merged.update(overrides or {})
        return self._next_version(current, merged, self._parent_of(current))

    def rebase(self, scenario_id: str) -> Scenario:
        """Save a new version that inherits the parent's latest state."""
        current = self.get(scenario_id)
        if current.parent_id is None:
            raise InvalidScenarioError("a baseline has no parent to rebase onto")
        return self._next_version(
            current, current.overrides, self.get(current.parent_id)
        )

    def clone(self, scenario_id: str, name: str) -> Scenario:
        """Copy a scenario with the same effective state.

        A branch is cloned as a sibling; a baseline is cloned as its child.
        """
        source = self.get(scenario_id)
        parent = self._parent_of(source) or source
        overrides = {} if source.is_baseline else source.overrides
        return self._save(str(uuid4()), name, source.description, 1, overrides, parent)

    def get(self, scenario_id: str, version: int | None = None) -> Scenario:
        """Return a version (latest by default)."""
        history = self._repository.versions(scenario_id)
        number = len(history) if version is None else version
        if not 1 <= number <= len(history):
            raise InvalidScenarioError(f"unknown scenario or version: {scenario_id}")
        scenario = history[number - 1]
        if scenario.project_id != self.project_id:
            raise InvalidScenarioError("scenario belongs to another project")
        return scenario

    def values(self, scenario: Scenario) -> Mapping[str, Value]:
        """Effective input values of a saved scenario version."""
        if self.get(scenario.id, scenario.version) != scenario:
            raise InvalidScenarioError("scenario does not match the saved version")
        return effective_values(self.variables, scenario, self.get)

    def _parent_of(self, scenario: Scenario) -> Scenario | None:
        if scenario.parent_id is None:
            return None
        return self.get(scenario.parent_id, scenario.parent_version)

    def _next_version(
        self,
        current: Scenario,
        overrides: Mapping[str, object],
        parent: Scenario | None,
    ) -> Scenario:
        return self._save(
            current.id,
            current.name,
            current.description,
            current.version + 1,
            overrides,
            parent,
        )

    def _save(
        self,
        scenario_id: str,
        name: str,
        description: str,
        version: int,
        overrides: Mapping[str, object],
        parent: Scenario | None,
    ) -> Scenario:
        if not name.strip():
            raise InvalidScenarioError("scenario name is required")
        scenario = Scenario(
            id=scenario_id,
            project_id=self.project_id,
            name=name,
            description=description,
            version=version,
            overrides=validate_overrides(self.variables, overrides),
            created_at=datetime.now(UTC),
            parent_id=parent.id if parent else None,
            parent_version=parent.version if parent else None,
        )
        self._repository.add(scenario)
        return scenario
