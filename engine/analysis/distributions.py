"""Probability distributions for UNCERTAIN variables."""

from dataclasses import dataclass
from math import isfinite

import numpy as np
from numpy.typing import NDArray

from engine.core.exceptions import VariableValidationError

Samples = NDArray[np.float64]


def _require_finite(*values: float) -> None:
    if not all(isfinite(v) for v in values):
        raise VariableValidationError("distribution parameters must be finite")


@dataclass(frozen=True)
class Uniform:
    low: float
    high: float

    def __post_init__(self) -> None:
        _require_finite(self.low, self.high)
        if self.low >= self.high:
            raise VariableValidationError("uniform needs low < high")

    def sample(self, rng: np.random.Generator, size: int) -> Samples:
        return rng.uniform(self.low, self.high, size)


@dataclass(frozen=True)
class Normal:
    mean: float
    std: float

    def __post_init__(self) -> None:
        _require_finite(self.mean, self.std)
        if self.std <= 0:
            raise VariableValidationError("normal needs std > 0")

    def sample(self, rng: np.random.Generator, size: int) -> Samples:
        return rng.normal(self.mean, self.std, size)


@dataclass(frozen=True)
class Triangular:
    low: float
    mode: float
    high: float

    def __post_init__(self) -> None:
        _require_finite(self.low, self.mode, self.high)
        if not (self.low <= self.mode <= self.high and self.low < self.high):
            raise VariableValidationError("triangular needs low <= mode <= high")

    def sample(self, rng: np.random.Generator, size: int) -> Samples:
        return rng.triangular(self.low, self.mode, self.high, size)


@dataclass(frozen=True)
class Fixed:
    """A constant. Draws no random numbers."""

    value: float

    def __post_init__(self) -> None:
        _require_finite(self.value)

    def sample(self, rng: np.random.Generator, size: int) -> Samples:
        return np.full(size, self.value, dtype=np.float64)


@dataclass(frozen=True)
class Categorical:
    """Numeric outcomes with explicit probabilities. Nothing is renormalised."""

    values: tuple[float, ...]
    probabilities: tuple[float, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", tuple(self.values))
        object.__setattr__(self, "probabilities", tuple(self.probabilities))
        _require_finite(*self.values, *self.probabilities)
        if not 2 <= len(self.values) <= 50:
            raise VariableValidationError("categorical needs 2 to 50 values")
        if len(self.values) != len(self.probabilities):
            raise VariableValidationError("each value needs one probability")
        if len(set(self.values)) != len(self.values):
            raise VariableValidationError("categorical values must be unique")
        if min(self.probabilities) < 0 or abs(sum(self.probabilities) - 1) > 1e-9:
            raise VariableValidationError(
                "probabilities must be non-negative and sum to 1"
            )

    def sample(self, rng: np.random.Generator, size: int) -> Samples:
        return rng.choice(np.array(self.values, float), size, p=self.probabilities)


Distribution = Uniform | Normal | Triangular | Fixed | Categorical
