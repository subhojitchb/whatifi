"""Domain exception hierarchy. Messages are safe to show to users."""


class WhatifiError(Exception):
    """Base class for all engine errors."""


class VariableValidationError(WhatifiError):
    """A variable definition or value is invalid."""


class DuplicateVariableError(VariableValidationError):
    """A variable slug or identifier is already registered."""


class FormulaSyntaxError(WhatifiError):
    """A formula cannot be parsed or uses a forbidden construct."""


class FormulaEvaluationError(WhatifiError):
    """A valid formula failed while being calculated."""


class DivisionByZeroError(FormulaEvaluationError):
    """A formula divided (or took a modulo) by zero."""


class DependencyResolutionError(WhatifiError):
    """The dependency graph cannot be resolved."""


class UnknownVariableError(DependencyResolutionError):
    """A referenced variable does not exist."""


class CircularDependencyError(DependencyResolutionError):
    """Variables depend on each other in a loop."""

    def __init__(self, cycle: tuple[str, ...]) -> None:
        self.cycle = cycle
        super().__init__(f"circular dependency: {' -> '.join(cycle)}")


class InvalidScenarioError(WhatifiError):
    """A scenario or its parent relationship is invalid."""


class ScenarioOverrideError(InvalidScenarioError):
    """A scenario override is not allowed."""


class SnapshotValidationError(WhatifiError):
    """Snapshot data is malformed or fails its integrity check."""


class SimulationExecutionError(WhatifiError):
    """A simulation could not be executed."""
