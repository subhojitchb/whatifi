import pytest

from engine.core.exceptions import (
    DivisionByZeroError,
    FormulaEvaluationError,
    FormulaSyntaxError,
    UnknownVariableError,
)
from engine.formulas.evaluator import evaluate
from engine.formulas.parser import parse


def run(text, **values):
    return evaluate(parse(text), values)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2 + 3 * 4", 14),
        ("(2 + 3) * 4", 20),
        ("2 ** 3 ** 2", 512),
        ("-2 ** 2", -4),
        ("+7 % 4", 3),
        ("7 / 2", 3.5),
        ("abs(-3)", 3),
        ("min(4, 2, 9)", 2),
        ("max(4, 2, 9)", 9),
        ("round(3.14159, 2)", 3.14),
        ("sqrt(81)", 9),
        ("log(100, 10)", 2),
        ("exp(0)", 1),
    ],
)
def test_arithmetic(text, expected):
    assert run(text) == pytest.approx(expected)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "2 +",
        "__import__('os')",
        "open('f')",
        "a.b",
        "a[0]",
        "lambda: 1",
        "[x for x in y]",
        "x = 1",
        "(x := 1)",
        "import os",
        "1 if x else 2",
        "x > 1",
        "7 // 2",
        "2 ^ 3",
        "'text'",
        "True",
        "1j",
        "1e999",
        "max(*a)",
        "round(x, ndigits=1)",
        "sqrt(1, 2)",
        "min(1)",
        "sqrt",
        "1 # note",
    ],
)
def test_rejected_syntax(text):
    with pytest.raises(FormulaSyntaxError):
        parse(text)


@pytest.mark.parametrize(
    "text", [" + ".join(["1"] * 60), "-" * 30 + "1", "1" * 600, "(" * 250 + "1"]
)
def test_complexity_limits(text):
    with pytest.raises(FormulaSyntaxError):
        parse(text)


@pytest.mark.parametrize("text", ["1 / 0", "1 % 0", "0 ** -1", "log(2, 1)"])
def test_division_by_zero(text):
    with pytest.raises(DivisionByZeroError):
        run(text)


@pytest.mark.parametrize(
    "text",
    [
        "sqrt(-1)",
        "log(0)",
        "exp(10000)",
        "(-8) ** 0.5",
        "9 ** 9 ** 9",
        "1e308 * 10",
        "round(1.5, 1.5)",
    ],
)
def test_invalid_domains(text):
    with pytest.raises(FormulaEvaluationError):
        run(text)


def test_references():
    assert parse("a * (b + a)").references == {"a", "b"}
    with pytest.raises(UnknownVariableError):
        run("missing + 1")
    with pytest.raises(FormulaEvaluationError):
        run("flag + 1", flag=True)
