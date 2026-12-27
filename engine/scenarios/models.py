"""Immutable scenario versions."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from engine.core.types import Value


@dataclass(frozen=True)
class Scenario:
    """One saved version of a scenario. Edits create new versions."""

    id: str
    project_id: str
    name: str
    description: str
    version: int
    overrides: Mapping[str, Value]
    created_at: datetime
    parent_id: str | None = None
    parent_version: int | None = None

    @property
    def is_baseline(self) -> bool:
        return self.parent_id is None
