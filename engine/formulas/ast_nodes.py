"""The engine's own expression tree: the only thing the evaluator accepts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Number:
    value: int | float


@dataclass(frozen=True)
class Reference:
    slug: str


@dataclass(frozen=True)
class Unary:
    operator: str
    operand: "Node"


@dataclass(frozen=True)
class Binary:
    operator: str
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Call:
    function: str
    arguments: tuple["Node", ...]


Node = Number | Reference | Unary | Binary | Call


@dataclass(frozen=True)
class Expression:
    """A parsed formula and the variables it reads."""

    source: str
    root: Node
    references: frozenset[str]
