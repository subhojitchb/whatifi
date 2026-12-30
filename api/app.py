"""FastAPI service over the engine.

Projects are private to the account that created them.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.auth import Auth, AuthError
from api.captcha import challenge, require_human
from api.hardening import harden
from api.interpret import Budget, Interpreter, InterpretError, from_environment
from api.schemas import (
    CloneIn,
    Credentials,
    DistributionIn,
    MonteCarloIn,
    NewAccount,
    ProjectIn,
    ScenarioIn,
    ScenarioPatch,
    SensitivityIn,
)
from api.store import LimitError, NotFoundError, Project, Store
from engine import ENGINE_VERSION
from engine.analysis.distributions import (
    Categorical,
    Distribution,
    Fixed,
    Normal,
    Triangular,
    Uniform,
)
from engine.analysis.monte_carlo import run_monte_carlo
from engine.analysis.sensitivity import analyse
from engine.core.exceptions import WhatifiError
from engine.scenarios.models import Scenario
from engine.simulation.runner import Simulator
from engine.variables.models import Variable

PROJECT = "/projects/{project_id}"
SCENARIO = PROJECT + "/scenarios/{scenario_id}"
PUBLIC_PATHS = {"/auth/challenge", "/health", "/auth/register", "/auth/login"}
bearer = HTTPBearer(auto_error=False)


def _scenario(project: Project, scenario: Scenario) -> dict[str, Any]:
    return {
        "id": scenario.id,
        "name": scenario.name,
        "description": scenario.description,
        "version": scenario.version,
        "parent_id": scenario.parent_id,
        "parent_version": scenario.parent_version,
        "overrides": dict(scenario.overrides),
        "values": dict(project.manager.values(scenario)),
        "created_at": scenario.created_at.isoformat(),
    }


def _distribution(spec: DistributionIn) -> Distribution:
    params = spec.model_dump(exclude={"type"})
    kinds: dict[str, type[Distribution]] = {
        "uniform": Uniform,
        "normal": Normal,
        "triangular": Triangular,
        "fixed": Fixed,
        "categorical": Categorical,
    }
    return kinds[spec.type](**params)


def _error(status: int, kind: str, message: str) -> JSONResponse:
    return JSONResponse({"error": kind, "message": message}, status_code=status)


def create_app(
    store: Store | None = None, interpreter: Interpreter | None = None
) -> FastAPI:
    store = store or Store(os.getenv("DATABASE_URL", "sqlite:///whatifi.db"))
    auth = Auth(store)
    interpreter = interpreter or from_environment()
    budget = Budget(int(os.getenv("WHATIFI_AI_DAILY_LIMIT", "100")))
    signup = os.getenv("WHATIFI_ALLOW_SIGNUP", "true").lower() == "true"

    def guard(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
    ) -> None:
        """Every route needs a session unless listed as public."""
        if request.url.path.removeprefix(request.scope.get("root_path", "")) in (
            PUBLIC_PATHS
        ):
            return
        if credentials is None:
            raise AuthError("please log in")
        request.state.token = credentials.credentials
        request.state.user_id = auth.user_id(credentials.credentials)
        project_id = request.path_params.get("project_id")
        if project_id and not store.owns(request.state.user_id, project_id):
            raise NotFoundError("project not found")

    app = FastAPI(
        title="WHATIFI API", version=ENGINE_VERSION, dependencies=[Depends(guard)]
    )
    harden(app)
    origins = os.getenv("WHATIFI_CORS_ORIGINS", "http://localhost:5173")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins.split(","),
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["content-type", "authorization"],
    )

    @app.exception_handler(WhatifiError)
    def engine_error(_: Request, error: WhatifiError) -> JSONResponse:
        return _error(422, type(error).__name__, str(error))

    @app.exception_handler(NotFoundError)
    def not_found(_: Request, error: NotFoundError) -> JSONResponse:
        return _error(404, "NotFound", str(error))

    @app.exception_handler(LimitError)
    def limit(_: Request, error: LimitError) -> JSONResponse:
        return _error(409, "LimitReached", str(error))

    @app.exception_handler(RequestValidationError)
    def bad_request(_: Request, error: RequestValidationError) -> JSONResponse:
        # Do not echo input back: NaN, for example, cannot be serialized.
        message = "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()
        )
        return _error(422, "RequestValidationError", message)

    @contextmanager
    def locked(project_id: str) -> Iterator[Project]:
        project = store.get(project_id)
        with project.lock:
            yield project

    def saved(project: Project, scenario: Scenario) -> dict[str, Any]:
        return _scenario(project, scenario)

    @app.exception_handler(AuthError)
    def auth_error(_: Request, error: AuthError) -> JSONResponse:
        return _error(error.status, "AuthError", str(error))

    @app.get("/auth/challenge")
    def puzzle() -> dict[str, str | int]:
        return challenge()

    @app.post("/auth/register", status_code=201)
    def register(body: NewAccount) -> dict[str, str]:
        if not signup:
            raise AuthError("sign up is closed", 403)
        require_human(body.captcha)
        return {"token": auth.register(body.email, body.password)}

    @app.post("/auth/login")
    def login(body: Credentials) -> dict[str, str]:
        require_human(body.captcha)
        return {"token": auth.login(body.email, body.password)}

    @app.post("/auth/logout")
    def logout(request: Request) -> dict[str, str]:
        auth.logout(request.state.token)
        return {"status": "ok"}

    @app.exception_handler(InterpretError)
    def interpret_error(_: Request, error: InterpretError) -> JSONResponse:
        return _error(error.status, "InterpretError", str(error))

    @app.post(PROJECT + "/interpret")
    def explain(project_id: str, request: Request) -> dict[str, str]:
        if interpreter is None:
            raise InterpretError("AI explanations are not set up on this server", 503)
        with locked(project_id) as project:
            manager = project.manager
            scenarios = []
            for scenario_id in project.scenario_ids[-10:]:
                scenario = manager.get(scenario_id)
                result = Simulator(manager).run(scenario)
                scenarios.append(
                    {
                        "name": scenario.name,
                        "inputs": dict(result.inputs),
                        "outputs": dict(result.outputs),
                        "errors": [e.message for e in result.errors],
                    }
                )
            facts = {
                "formulas": {
                    v.slug: v.formula
                    for v in manager.variables.values()
                    if v.formula is not None
                },
                "scenarios": scenarios,
            }
        if not scenarios:
            raise InterpretError("add a scenario first", 409)
        budget.spend(request.state.user_id)
        # Called outside the lock so a slow reply does not block the project.
        return {"text": interpreter.explain(facts)}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "engine_version": ENGINE_VERSION}

    @app.get("/projects")
    def list_projects(request: Request) -> list[dict[str, str]]:
        return store.list(request.state.user_id)

    @app.post("/projects", status_code=201)
    def create_project(body: ProjectIn, request: Request) -> dict[str, Any]:
        variables = [Variable.from_dict(v.model_dump()) for v in body.variables]
        project = store.create(body.name, variables, request.state.user_id)
        return {
            "id": project.id,
            "name": project.name,
            "evaluation_order": list(project.manager.plan.order),
        }

    @app.get(PROJECT)
    def get_project(project_id: str) -> dict[str, Any]:
        project = store.get(project_id)
        return {
            "id": project.id,
            "name": project.name,
            "variables": [v.to_dict() for v in project.manager.variables.values()],
            "evaluation_order": list(project.manager.plan.order),
        }

    @app.post(PROJECT + "/scenarios", status_code=201)
    def create_scenario(project_id: str, body: ScenarioIn) -> dict[str, Any]:
        with locked(project_id) as project:
            project.reserve_version()
            manager = project.manager
            if body.parent_id is None:
                scenario = manager.create_baseline(
                    body.name, body.overrides, body.description
                )
            else:
                project.require(body.parent_id)
                scenario = manager.create_child(
                    body.parent_id, body.name, body.overrides, body.description
                )
            return saved(project, scenario)

    @app.get(PROJECT + "/scenarios")
    def list_scenarios(project_id: str) -> list[dict[str, Any]]:
        with locked(project_id) as project:
            return [
                _scenario(project, project.manager.get(i)) for i in project.scenario_ids
            ]

    @app.get(SCENARIO)
    def get_scenario(
        project_id: str, scenario_id: str, version: int | None = None
    ) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            return _scenario(project, project.manager.get(scenario_id, version))

    @app.patch(SCENARIO)
    def update_scenario(
        project_id: str, scenario_id: str, body: ScenarioPatch
    ) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            project.reserve_version()
            scenario = project.manager.update(scenario_id, body.overrides, body.unset)
            return saved(project, scenario)

    @app.post(SCENARIO + "/rebase")
    def rebase(project_id: str, scenario_id: str) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            project.reserve_version()
            return saved(project, project.manager.rebase(scenario_id))

    @app.post(SCENARIO + "/clone", status_code=201)
    def clone(project_id: str, scenario_id: str, body: CloneIn) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            project.reserve_version()
            return saved(project, project.manager.clone(scenario_id, body.name))

    @app.post(SCENARIO + "/simulate")
    def simulate(project_id: str, scenario_id: str) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            manager = project.manager
            result = Simulator(manager).run(manager.get(scenario_id)).to_dict()
            project.keep(result)
            return result

    @app.get(PROJECT + "/simulations/{simulation_id}")
    def get_simulation(project_id: str, simulation_id: str) -> dict[str, Any]:
        with locked(project_id) as project:
            return project.result(simulation_id)

    @app.post(SCENARIO + "/monte-carlo")
    def monte_carlo(
        project_id: str, scenario_id: str, body: MonteCarloIn
    ) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            manager = project.manager
            snapshot = Simulator(manager).run(manager.get(scenario_id)).snapshot
        # Calculation runs outside the lock: the snapshot is immutable.
        distributions = {k: _distribution(v) for k, v in body.distributions.items()}
        result = run_monte_carlo(snapshot, distributions, body.runs, body.seed)
        summaries = {slug: result.summary(slug) for slug in result.samples}
        return {
            "snapshot_hash": snapshot.content_hash,
            "seed": result.seed,
            "runs": result.runs,
            "numpy_version": result.numpy_version,
            "failed_runs": result.failed_runs,
            "failures": dict(result.failures),
            "undefined_runs": dict(result.undefined_runs),
            "summaries": {k: asdict(v) if v else None for k, v in summaries.items()},
            "probability_below": {
                slug: result.probability_below(slug, value)
                for slug, value in body.thresholds.items()
            },
        }

    @app.post(SCENARIO + "/sensitivity")
    def sensitivity(
        project_id: str, scenario_id: str, body: SensitivityIn
    ) -> dict[str, Any]:
        with locked(project_id) as project:
            project.require(scenario_id)
            manager = project.manager
            snapshot = Simulator(manager).run(manager.get(scenario_id)).snapshot
        report = analyse(snapshot, body.output, body.change)
        return {
            "output": report.output,
            "change": report.change,
            "items": [{**asdict(i), "swing": i.swing} for i in report.items],
            "skipped": report.skipped,
        }

    return app


app = create_app()
