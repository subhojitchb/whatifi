"""Resource limits applied to formulas."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EngineConfig:
    """Limits that bound the cost of parsing and evaluating formulas."""

    max_formula_length: int = 500
    max_ast_nodes: int = 100
    max_ast_depth: int = 20
    max_int_bits: int = 1024

    def __post_init__(self) -> None:
        if min(self.max_formula_length, self.max_ast_nodes, self.max_ast_depth) < 1:
            raise ValueError("formula limits must be positive")
        if not 64 <= self.max_int_bits <= 4096:
            raise ValueError("max_int_bits must be between 64 and 4096")
