"""Request bodies. The engine performs the domain validation."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Name = Annotated[str, Field(min_length=1, max_length=100)]
Scalar = str | int | float | bool | None


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class VariableIn(Body):
    name: Name
    slug: str
    data_type: str
    kind: str
    id: str = ""
    description: str = Field("", max_length=1000)
    unit: str = Field("", max_length=30)
    initial_value: Scalar = None
    minimum: int | float | None = None
    maximum: int | float | None = None
    formula: str | None = None
    undefined_on_zero_division: bool = False
    metadata: dict[str, Scalar] | None = None


class Credentials(Body):
    email: str = Field(max_length=254, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")
    password: str = Field(max_length=128)
    captcha: str | None = Field(None, max_length=4000)


class NewAccount(Credentials):
    password: str = Field(min_length=10, max_length=128)


class ProjectIn(Body):
    name: Name
    variables: list[VariableIn] = Field(min_length=1, max_length=100)


class ScenarioIn(Body):
    name: Name
    parent_id: str | None = None
    description: str = Field("", max_length=1000)
    overrides: dict[str, Any] = Field(default_factory=dict, max_length=100)


class ScenarioPatch(Body):
    overrides: dict[str, Any] = Field(default_factory=dict, max_length=100)
    unset: list[str] = Field(default_factory=list, max_length=100)


class CloneIn(Body):
    name: Name


class UniformIn(Body):
    type: Literal["uniform"]
    low: float
    high: float


class NormalIn(Body):
    type: Literal["normal"]
    mean: float
    std: float


class TriangularIn(Body):
    type: Literal["triangular"]
    low: float
    mode: float
    high: float


class FixedIn(Body):
    type: Literal["fixed"]
    value: float


class CategoricalIn(Body):
    type: Literal["categorical"]
    values: list[float] = Field(max_length=50)
    probabilities: list[float] = Field(max_length=50)


DistributionIn = Annotated[
    UniformIn | NormalIn | TriangularIn | FixedIn | CategoricalIn,
    Field(discriminator="type"),
]


class MonteCarloIn(Body):
    distributions: dict[str, DistributionIn] = Field(max_length=100)
    runs: int = Field(5_000, ge=1, le=20_000)
    seed: int = Field(0, ge=0)
    thresholds: dict[str, float] = Field(default_factory=dict, max_length=100)
    """Output slug -> value; returns the probability of falling below it."""


class SensitivityIn(Body):
    output: str
    change: float = 0.1
