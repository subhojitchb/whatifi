"""SQL project storage: SQLite by default, PostgreSQL through DATABASE_URL."""

from datetime import datetime
from threading import Lock
from types import MappingProxyType
from typing import Any
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from api.migrate import upgrade
from engine.core.exceptions import InvalidScenarioError
from engine.scenarios.manager import ScenarioManager
from engine.scenarios.models import Scenario
from engine.variables.models import Variable

MAX_PROJECTS_PER_USER = 20
MAX_SCENARIO_VERSIONS = 500
MAX_RESULTS = 100

metadata = sa.MetaData()


def _seq() -> sa.Column[int]:
    return sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True)


projects = sa.Table(
    "projects",
    metadata,
    _seq(),
    sa.Column("id", sa.String(36), unique=True, nullable=False),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("variables", sa.JSON, nullable=False),
)
versions = sa.Table(
    "scenario_versions",
    metadata,
    _seq(),
    sa.Column("scenario_id", sa.String(36), nullable=False),
    sa.Column("version", sa.Integer, nullable=False),
    sa.Column("project_id", sa.ForeignKey("projects.id"), nullable=False, index=True),
    sa.Column("is_baseline", sa.Boolean, nullable=False),
    sa.Column("data", sa.JSON, nullable=False),
    sa.UniqueConstraint("scenario_id", "version"),
)
# One baseline per project, enforced by the database.
_first_baseline = sa.and_(versions.c.is_baseline, versions.c.version == 1)
sa.Index(
    "one_baseline",
    versions.c.project_id,
    unique=True,
    sqlite_where=_first_baseline,
    postgresql_where=_first_baseline,
)
results = sa.Table(
    "simulations",
    metadata,
    _seq(),
    sa.Column("id", sa.String(36), unique=True, nullable=False),
    sa.Column("project_id", sa.ForeignKey("projects.id"), nullable=False, index=True),
    sa.Column("data", sa.JSON, nullable=False),
)


# Separate table, so databases from before login need no migration.
owners = sa.Table(
    "project_owners",
    metadata,
    sa.Column("project_id", sa.ForeignKey("projects.id"), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False, index=True),
)


class NotFoundError(Exception):
    pass


class LimitError(Exception):
    pass


class SqlScenarioRepository:
    def __init__(self, db: sa.Engine) -> None:
        self._db = db

    def add(self, scenario: Scenario) -> None:
        data = {
            "id": scenario.id,
            "project_id": scenario.project_id,
            "name": scenario.name,
            "description": scenario.description,
            "version": scenario.version,
            "overrides": dict(scenario.overrides),
            "created_at": scenario.created_at.isoformat(),
            "parent_id": scenario.parent_id,
            "parent_version": scenario.parent_version,
        }
        row = {
            "scenario_id": scenario.id,
            "version": scenario.version,
            "project_id": scenario.project_id,
            "is_baseline": scenario.is_baseline,
            "data": data,
        }
        try:
            with self._db.begin() as connection:
                connection.execute(versions.insert().values(**row))
        except IntegrityError:
            raise InvalidScenarioError("scenario conflict; reload and retry") from None

    def versions(self, scenario_id: str) -> tuple[Scenario, ...]:
        query = (
            sa.select(versions.c.data)
            .where(versions.c.scenario_id == scenario_id)
            .order_by(versions.c.version)
        )
        with self._db.connect() as connection:
            rows = connection.execute(query).scalars().all()
        return tuple(
            Scenario(
                **{
                    **data,
                    "overrides": MappingProxyType(data["overrides"]),
                    "created_at": datetime.fromisoformat(data["created_at"]),
                }
            )
            for data in rows
        )

    def has_baseline(self, project_id: str) -> bool:
        query = sa.select(versions.c.seq).where(
            versions.c.project_id == project_id, versions.c.is_baseline
        )
        with self._db.connect() as connection:
            return connection.execute(query.limit(1)).first() is not None


class Project:
    def __init__(
        self, db: sa.Engine, project_id: str, name: str, manager: ScenarioManager
    ) -> None:
        self._db = db
        self.id = project_id
        self.name = name
        self.manager = manager
        self.lock = Lock()

    @property
    def scenario_ids(self) -> list[str]:
        query = (
            sa.select(versions.c.scenario_id)
            .where(versions.c.project_id == self.id, versions.c.version == 1)
            .order_by(versions.c.seq)
        )
        with self._db.connect() as connection:
            return list(connection.execute(query).scalars())

    def require(self, scenario_id: str) -> None:
        if scenario_id not in self.scenario_ids:
            raise NotFoundError("scenario not found")

    def reserve_version(self) -> None:
        query = sa.select(sa.func.count()).where(versions.c.project_id == self.id)
        with self._db.connect() as connection:
            if connection.execute(query).scalar_one() >= MAX_SCENARIO_VERSIONS:
                raise LimitError("scenario version limit reached")

    def keep(self, result: dict[str, Any]) -> None:
        """Store a result, dropping the oldest beyond the limit."""
        mine = results.c.project_id == self.id
        newest = sa.select(results.c.seq).where(mine)
        newest = newest.order_by(results.c.seq.desc()).limit(MAX_RESULTS)
        with self._db.begin() as connection:
            connection.execute(
                results.insert().values(
                    id=result["simulation_id"], project_id=self.id, data=result
                )
            )
            connection.execute(
                results.delete().where(mine, results.c.seq.not_in(newest))
            )

    def result(self, simulation_id: str) -> dict[str, Any]:
        query = sa.select(results.c.data).where(
            results.c.project_id == self.id, results.c.id == simulation_id
        )
        with self._db.connect() as connection:
            data: dict[str, Any] | None = connection.execute(query).scalar()
        if data is None:
            raise NotFoundError("simulation not found")
        return data


class Store:
    """Projects are cached so each keeps one lock. Run a single API process."""

    def __init__(self, url: str = "sqlite:///whatifi.db") -> None:
        # Hosts such as Render give postgresql:// URLs; select the psycopg 3 driver.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+psycopg://" + url.removeprefix(prefix)
        self._engine = sa.create_engine(url, pool_pre_ping=True)
        self._ready = False
        self._cache: dict[str, Project] = {}
        self._lock = Lock()

    def db(self) -> sa.Engine:
        if not self._ready:
            upgrade(self._engine)
            self._ready = True
        return self._engine

    def _project(self, project_id: str, name: str, items: list[Variable]) -> Project:
        db = self.db()
        manager = ScenarioManager(project_id, items, SqlScenarioRepository(db))
        return Project(db, project_id, name, manager)

    def create(self, name: str, variables: list[Variable], user_id: str) -> Project:
        with self._lock:
            project = self._project(str(uuid4()), name, variables)
            count = sa.select(sa.func.count()).where(owners.c.user_id == user_id)
            with self.db().begin() as connection:
                if connection.execute(count).scalar_one() >= MAX_PROJECTS_PER_USER:
                    raise LimitError("project limit reached")
                connection.execute(
                    projects.insert().values(
                        id=project.id,
                        name=name,
                        variables=[v.to_dict() for v in variables],
                    )
                )
                connection.execute(
                    owners.insert().values(project_id=project.id, user_id=user_id)
                )
            self._cache[project.id] = project
        return project

    def get(self, project_id: str) -> Project:
        with self._lock:
            if project_id not in self._cache:
                query = sa.select(projects).where(projects.c.id == project_id)
                with self.db().connect() as connection:
                    row = connection.execute(query).first()
                if row is None:
                    raise NotFoundError("project not found")
                items = [Variable.from_dict(v) for v in row.variables]
                self._cache[project_id] = self._project(project_id, row.name, items)
            return self._cache[project_id]

    def owns(self, user_id: str, project_id: str) -> bool:
        query = sa.select(owners.c.project_id).where(
            owners.c.user_id == user_id, owners.c.project_id == project_id
        )
        with self.db().connect() as connection:
            return connection.execute(query).first() is not None

    def list(self, user_id: str) -> list[dict[str, str]]:
        query = (
            sa.select(projects.c.id, projects.c.name)
            .join(owners, owners.c.project_id == projects.c.id)
            .where(owners.c.user_id == user_id)
            .order_by(projects.c.seq)
        )
        with self.db().connect() as connection:
            return [{"id": r.id, "name": r.name} for r in connection.execute(query)]
