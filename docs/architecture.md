# Architecture

## Modules

| Module | Responsibility | Uses |
|---|---|---|
| core | types, limits, exceptions | nothing |
| variables | definitions, strict validation, registry | core, formula function names |
| formulas | parse, validate, evaluate | core |
| dependency | graph, evaluation plan | variables, formulas |
| scenarios | versions, inheritance, repository | dependency, variables |
| serialization | snapshots and hashing | dependency, variables |
| simulation | calculation, runner, results | all of the above |

## Flow

1. **Variables** are validated on construction and are immutable.
2. **Resolution**: `ScenarioManager` parses every formula once, checks references
   and sorts them (Kahn's algorithm, alphabetical tie-break). A change to
   definitions needs a new manager.
3. **Scenarios**: each edit saves a new version. A child pins the parent version
   it branched from, so later parent edits reach it only through `rebase`.
   Effective inputs are initial values, then each ancestor's overrides, then its own.
4. **Simulation**: the runner builds a snapshot, then calculates from the snapshot
   alone. A failed formula skips its dependents; other formulas still run and the
   status is `failed`.
5. **Snapshots** hold definitions, inputs, formulas, order, limits and engine
   version. The hash is SHA-256 of canonical JSON, excluding `created_at`.
   Scenario and project IDs are included, so equal numbers in different
   scenarios hash differently.

## Decisions and assumptions

- Division by zero is an error unless the variable sets
  `undefined_on_zero_division`, which yields `None` with a recorded reason.
  Dependents must opt in too, or they fail.
- The only value conversion is exact int to float for FLOAT variables.
- A derived INTEGER must evaluate to an int; use `round()` explicitly.
- FIXED and UNCERTAIN inputs can be overridden; that is an explicit model change.
  DERIVED cannot.
- Cloning a branch makes a sibling; cloning a baseline makes a child.
- NumPy drives Monte Carlo sampling. SciPy is not needed yet.

## Extension points

- PostgreSQL: implement `ScenarioRepository`.
- FastAPI: call `ScenarioManager` and `Simulator`; return `to_dict()`.

## Analysis

`engine/analysis` works on a snapshot and reuses `calculate()`.

- **Monte Carlo**: distributions are passed to the run, not stored on variables.
  Only UNCERTAIN floats can be sampled. A passed distribution replaces the
  snapshot value. Failed runs are counted and left out of statistics. The same
  snapshot, distributions, seed and NumPy version give the same samples.
- **Sensitivity**: one input at a time, so interactions between inputs are missed.
