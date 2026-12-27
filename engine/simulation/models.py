"""Simulation result types."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from engine.core.types import Value
from engine.serialization.snapshot import Snapshot


class SimulationStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"


@dataclass(frozen=True)
class CalculationError:
    variable: str
    error_type: str
    message: str


@dataclass(frozen=True)
class SimulationResult:
    simulation_id: str
    status: SimulationStatus
    snapshot: Snapshot
    outputs: Mapping[str, int | float | None]
    """Derived variables. None means explicitly undefined; failures are absent."""
    undefined: Mapping[str, str]
    errors: tuple[CalculationError, ...]
    started_at: datetime
    completed_at: datetime
    duration_ms: float

    @property
    def inputs(self) -> Mapping[str, Value]:
        return self.snapshot.inputs

    @property
    def values(self) -> Mapping[str, Value | None]:
        return {**self.inputs, **self.outputs}

    @property
    def scenario_id(self) -> str:
        return self.snapshot.scenario_id

    @property
    def scenario_version(self) -> int:
        return self.snapshot.scenario_version

    @property
    def engine_version(self) -> str:
        return self.snapshot.engine_version

    def to_dict(self) -> dict[str, Any]:
        return {
            "simulation_id": self.simulation_id,
            "scenario_id": self.scenario_id,
            "scenario_version": self.scenario_version,
            "engine_version": self.engine_version,
            "status": self.status.value,
            "inputs": dict(self.inputs),
            "values": dict(self.values),
            "outputs": dict(self.outputs),
            "undefined": dict(self.undefined),
            "errors": [asdict(e) for e in self.errors],
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat(),
            "duration_ms": self.duration_ms,
            "snapshot": self.snapshot.to_dict(),
        }
