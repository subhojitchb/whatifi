"""Run scenarios and replay snapshots."""

from datetime import UTC, datetime
from time import perf_counter
from types import MappingProxyType
from uuid import uuid4

from engine.core.constants import ENGINE_VERSION
from engine.core.exceptions import SimulationExecutionError
from engine.dependency.resolver import resolve
from engine.scenarios.manager import ScenarioManager
from engine.scenarios.models import Scenario
from engine.serialization.snapshot import Snapshot
from engine.simulation.deterministic import calculate
from engine.simulation.models import SimulationResult, SimulationStatus


class Simulator:
    """Deterministic runner for one project's scenarios."""

    def __init__(self, manager: ScenarioManager) -> None:
        self._manager = manager

    def run(self, scenario: Scenario) -> SimulationResult:
        """Validate, snapshot and calculate a saved scenario version."""
        manager = self._manager
        snapshot = Snapshot(
            project_id=manager.project_id,
            scenario_id=scenario.id,
            scenario_version=scenario.version,
            variables=tuple(manager.variables.values()),
            inputs=manager.values(scenario),
            evaluation_order=manager.plan.order,
            engine_version=ENGINE_VERSION,
            config=manager.config,
            created_at=datetime.now(UTC),
        )
        return replay(snapshot)


def replay(snapshot: Snapshot) -> SimulationResult:
    """Calculate from a snapshot alone, ignoring any current scenario state."""
    if snapshot.engine_version != ENGINE_VERSION:
        raise SimulationExecutionError(
            f"snapshot needs engine {snapshot.engine_version}, this is {ENGINE_VERSION}"
        )
    started_at = datetime.now(UTC)
    start = perf_counter()
    variables = {v.slug: v for v in snapshot.variables}
    result = calculate(
        resolve(snapshot.variables, snapshot.config),
        variables,
        snapshot.inputs,
        snapshot.config,
    )
    return SimulationResult(
        simulation_id=str(uuid4()),
        status=SimulationStatus.FAILED if result.errors else SimulationStatus.SUCCESS,
        snapshot=snapshot,
        outputs=MappingProxyType(result.outputs),
        undefined=MappingProxyType(result.undefined),
        errors=result.errors,
        started_at=started_at,
        completed_at=datetime.now(UTC),
        duration_ms=(perf_counter() - start) * 1000,
    )
