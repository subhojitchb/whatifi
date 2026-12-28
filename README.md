<p align="center"><img src="docs/assets/logo.png" alt="" width="293"></p>

# WHATIFI

A decision intelligence platform: explore the consequences of decisions before
committing to them. **The engine calculates. AI interprets. The user decides.**

## Milestone 1

A deterministic Python simulation engine: typed variables, a safe formula
language, dependency resolution, versioned scenario branches and hashed,
replayable snapshots. Milestone 1 has no frontend, API, database or AI.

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

## Milestone 2 (analysis)

Monte Carlo simulation and one-at-a-time sensitivity analysis:

    python -m examples.risk_analysis

## Milestone 3 (API)

    pip install -e ".[dev]"
    uvicorn api.app:app --reload

Interactive documentation: http://127.0.0.1:8000/docs

- Every project route needs a login.
- Request body size is not limited; put a proxy in front before deploying.
- Set `WHATIFI_CORS_ORIGINS` (comma separated) for a frontend on another origin.

## Milestone 4 (web app)

Needs Node 18+. Start the API, then in a second terminal:

    cd web
    npm install
    npm run dev

Open http://localhost:5173. The app uses float variables only, and saved projects can be
reopened from the Model section.

## Milestone 5 (storage)

Data is saved to `whatifi.db` (SQLite). For PostgreSQL, set before starting:

    export DATABASE_URL="postgresql+psycopg://USER:PASSWORD@localhost:5432/whatifi"

Tables are created automatically; there are no schema migrations yet. Run one API
process. To run the API tests on PostgreSQL, set `TEST_DATABASE_URL` to an empty,
disposable database.

## Milestone 6 (accounts)

Sign up in the web app. Passwords are hashed with scrypt; sessions last 7 days.

- Projects saved before login existed: `python -m api.claim you@example.com`
- Close registration with `WHATIFI_ALLOW_SIGNUP=false`.
- Before public hosting you still need HTTPS, request size and rate limits at a
  proxy, password reset and email verification.
- The login lockout is per email and held in memory.

## Milestone 7 (AI explanations)

Off by default. To enable, set the key in the API's terminal before starting it:

    export ANTHROPIC_API_KEY="your key"

Optional: `WHATIFI_AI_MODEL` (default `claude-haiku-5-5`) and
`WHATIFI_AI_DAILY_LIMIT` (default 100). Each user gets 10 calls an hour.
Calls are billed by Anthropic. Never commit the key or put it in `web/`.

## Deploying

See [docs/deployment.md](docs/deployment.md). Distributions: uniform, normal,
triangular, fixed and categorical.
