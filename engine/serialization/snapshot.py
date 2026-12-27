"""Immutable, hashable input snapshots."""

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import datetime
from hashlib import sha256
from types import MappingProxyType
from typing import Any

from engine.core.configuration import EngineConfig
from engine.core.constants import SNAPSHOT_SCHEMA_VERSION
from engine.core.exceptions import SnapshotValidationError, WhatifiError
from engine.core.types import Value, VariableKind
from engine.dependency.resolver import resolve
from engine.variables.models import Variable


@dataclass(frozen=True)
class Snapshot:
    """Everything needed to recalculate a simulation."""

    project_id: str
    scenario_id: str
    scenario_version: int
    variables: tuple[Variable, ...]
    inputs: Mapping[str, Value]
    evaluation_order: tuple[str, ...]
    engine_version: str
    config: EngineConfig
    created_at: datetime

    def _content(self) -> dict[str, Any]:
        ordered = sorted(self.variables, key=lambda v: v.slug)
        return {
            "schema_version": SNAPSHOT_SCHEMA_VERSION,
            "project_id": self.project_id,
            "scenario_id": self.scenario_id,
            "scenario_version": self.scenario_version,
            "variables": [v.to_dict() for v in ordered],
            "inputs": dict(self.inputs),
            "formulas": {v.slug: v.formula for v in ordered if v.formula is not None},
            "evaluation_order": list(self.evaluation_order),
            "engine_version": self.engine_version,
            "config": asdict(self.config),
        }

    @property
    def content_hash(self) -> str:
        """SHA-256 of the canonical content; excludes created_at."""
        return sha256(_canonical(self._content()).encode()).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            **self._content(),
            "created_at": self.created_at.isoformat(),
            "content_hash": self.content_hash,
        }

    def to_json(self) -> str:
        return _canonical(self.to_dict())

    @classmethod
    def from_json(cls, text: str) -> "Snapshot":
        try:
            data = json.loads(text)
        except (json.JSONDecodeError, RecursionError):
            raise SnapshotValidationError("snapshot is not valid JSON") from None
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Snapshot":
        """Load and verify a snapshot.

        The hash detects corruption; it is not a signature against tampering.
        """
        try:
            if data["schema_version"] != SNAPSHOT_SCHEMA_VERSION:
                raise SnapshotValidationError("unsupported snapshot schema version")
            snapshot = cls(
                project_id=data["project_id"],
                scenario_id=data["scenario_id"],
                scenario_version=data["scenario_version"],
                variables=tuple(Variable.from_dict(v) for v in data["variables"]),
                inputs=MappingProxyType(dict(data["inputs"])),
                evaluation_order=tuple(data["evaluation_order"]),
                engine_version=data["engine_version"],
                config=EngineConfig(**data["config"]),
                created_at=datetime.fromisoformat(data["created_at"]),
            )
            if snapshot.content_hash != data["content_hash"]:
                raise SnapshotValidationError("snapshot content hash does not match")
            snapshot._validate()
        except SnapshotValidationError:
            raise
        except (KeyError, TypeError, ValueError, AttributeError, WhatifiError) as error:
            raise SnapshotValidationError(f"invalid snapshot: {error}") from None
        return snapshot

    def _validate(self) -> None:
        if resolve(self.variables, self.config).order != self.evaluation_order:
            raise SnapshotValidationError("evaluation order does not match formulas")
        inputs = {
            v.slug: v for v in self.variables if v.kind is not VariableKind.DERIVED
        }
        if inputs.keys() != self.inputs.keys():
            raise SnapshotValidationError("inputs do not match variable definitions")
        for slug, variable in inputs.items():
            variable.validate_value(self.inputs[slug])


def _canonical(data: object) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
