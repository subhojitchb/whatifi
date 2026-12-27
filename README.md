<p align="center"><img src="docs/assets/logo.png" alt="WHATIFI logo" width="293"></p>

# WHATIFI

A decision intelligence platform: explore the consequences of decisions before
committing to them. **The engine calculates. AI interprets. The user decides.**

## Milestone 1

A deterministic Python simulation engine: typed variables, a safe formula
language, dependency resolution, versioned scenario branches and hashed,
replayable snapshots. No frontend, API, database or AI.

## Structure

    engine/   core, variables, formulas, dependency, scenarios, simulation, serialization
    examples/ basic_scenario.py, startup_expansion.py
    tests/    automated tests
    docs/     architecture, formula language, usage, logo

## Install

Needs Python 3.12+.

    python3 -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -e ".[dev]"

## Run

    python -m examples.basic_scenario
    python -m examples.startup_expansion

## Check

    pytest -q
    ruff check .
    ruff format --check .
    mypy

With Docker: `docker build -t whatifi . && docker run --rm whatifi`
