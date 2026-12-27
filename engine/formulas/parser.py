"""Parse formula text into the engine's expression tree. Nothing is executed."""

import ast

from engine.core.configuration import EngineConfig
from engine.core.exceptions import FormulaSyntaxError
from engine.formulas.ast_nodes import (
    Binary,
    Call,
    Expression,
    Node,
    Number,
    Reference,
    Unary,
)
from engine.formulas.validator import BINARY_OPERATORS, UNARY_OPERATORS, validate_tree


def parse(source: str, config: EngineConfig | None = None) -> Expression:
    """Parse and validate a formula."""
    config = config or EngineConfig()
    if len(source) > config.max_formula_length:
        raise FormulaSyntaxError("formula is too long")
    if not source.isascii() or "#" in source:
        raise FormulaSyntaxError("formula must be ASCII and contain no comments")
    try:
        tree = ast.parse(source.strip(), mode="eval").body
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise FormulaSyntaxError(f"invalid formula syntax: {source!r}") from None
    validate_tree(tree, config)
    references: set[str] = set()
    root = _convert(tree, references)
    return Expression(source, root, frozenset(references))


def _convert(node: ast.expr, references: set[str]) -> Node:
    match node:
        case ast.Constant(value=int() | float() as value):
            return Number(value)
        case ast.Name(id=name):
            references.add(name)
            return Reference(name)
        case ast.UnaryOp(op=op, operand=operand):
            return Unary(UNARY_OPERATORS[type(op)], _convert(operand, references))
        case ast.BinOp(left=left, op=op, right=right):
            return Binary(
                BINARY_OPERATORS[type(op)],
                _convert(left, references),
                _convert(right, references),
            )
        case ast.Call(func=ast.Name(id=name), args=args):
            return Call(name, tuple(_convert(arg, references) for arg in args))
        case _:  # unreachable after validate_tree
            raise FormulaSyntaxError("unsupported syntax")
