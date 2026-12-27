"""Whitelist validation of Python AST nodes, run before any conversion."""

import ast
from math import isfinite

from engine.core.configuration import EngineConfig
from engine.core.exceptions import FormulaSyntaxError

# function name -> (minimum arguments, maximum arguments)
FUNCTION_ARITY: dict[str, tuple[int, int]] = {
    "abs": (1, 1),
    "min": (2, 20),
    "max": (2, 20),
    "round": (1, 2),
    "sqrt": (1, 1),
    "log": (1, 2),
    "exp": (1, 1),
}

BINARY_OPERATORS: dict[type[ast.operator], str] = {
    ast.Add: "+",
    ast.Sub: "-",
    ast.Mult: "*",
    ast.Div: "/",
    ast.Mod: "%",
    ast.Pow: "**",
}
UNARY_OPERATORS: dict[type[ast.unaryop], str] = {ast.UAdd: "+", ast.USub: "-"}


def validate_tree(tree: ast.expr, config: EngineConfig) -> None:
    """Reject anything not explicitly allowed. Iterative, so depth cannot overflow."""
    stack: list[tuple[ast.expr, int]] = [(tree, 1)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > config.max_ast_nodes:
            raise FormulaSyntaxError("formula has too many terms")
        if depth > config.max_ast_depth:
            raise FormulaSyntaxError("formula is nested too deeply")
        stack.extend((child, depth + 1) for child in _children(node, config))


def _children(node: ast.expr, config: EngineConfig) -> list[ast.expr]:
    match node:
        case ast.Constant(value=value):
            if type(value) is int and value.bit_length() <= config.max_int_bits:
                return []
            if type(value) is float and isfinite(value):
                return []
            raise FormulaSyntaxError("only finite numeric constants are allowed")
        case ast.Name(id=name):
            if name in FUNCTION_ARITY:
                raise FormulaSyntaxError(f"function '{name}' must be called")
            return []
        case ast.UnaryOp(op=op, operand=operand) if type(op) in UNARY_OPERATORS:
            return [operand]
        case ast.BinOp(left=left, op=op, right=right) if type(op) in BINARY_OPERATORS:
            return [left, right]
        case ast.BinOp(op=ast.BitXor()):
            raise FormulaSyntaxError("use ** for exponentiation, not ^")
        case ast.Call(func=ast.Name(id=name), args=args, keywords=[]):
            if name not in FUNCTION_ARITY:
                raise FormulaSyntaxError(f"function '{name}' is not allowed")
            low, high = FUNCTION_ARITY[name]
            if not low <= len(args) <= high:
                raise FormulaSyntaxError(f"'{name}' takes {low} to {high} arguments")
            return list(args)
        case _:
            raise FormulaSyntaxError(f"unsupported syntax: {type(node).__name__}")
