# Formula language

- Operators: `+ - * / % **`, unary `+ -`, parentheses.
- Constants: finite integers and floats.
- References: variable slugs (`[a-z][a-z0-9_]*`, not a keyword or function name),
  numeric variables only.

| Function | Arguments |
|---|---|
| `abs(x)`, `sqrt(x)`, `exp(x)` | one |
| `min`, `max` | 2 to 20 |
| `round(x, n=0)` | n is an integer from -15 to 15; halves round to even |
| `log(x, base=e)` | one or two |

Precedence follows Python: `-2 ** 2` is `-4`, `2 ** 3 ** 2` is `512`.

## Restrictions

No `eval`: text is parsed to a Python AST, checked against a whitelist and copied
into the engine's own node types. Comparisons, `//`, `^`, strings, booleans,
attributes, indexing, keyword arguments, comments, non-ASCII and other calls are
rejected. Defaults: 500 characters, 100 nodes, depth 20, integers of 1024 bits.

## Errors

- `FormulaSyntaxError`: rejected while parsing.
- `UnknownVariableError`, `CircularDependencyError`: found during resolution.
- `FormulaEvaluationError` (with `DivisionByZeroError`): domain errors, overflow,
  complex results. Recorded in `result.errors`, never replaced with zero.
