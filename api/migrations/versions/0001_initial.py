"""Initial schema. Skips objects that databases from earlier releases already have."""

from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def _table(name: str, *columns: Any) -> None:
    op.create_table(name, *columns, if_not_exists=True)


def _seq() -> sa.Column[Any]:
    return sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True)


def _col(name: str, kind: Any, **kw: Any) -> sa.Column[Any]:
    return sa.Column(name, kind, nullable=False, **kw)


def _project() -> sa.Column[Any]:
    return sa.Column(
        "project_id", sa.String(36), sa.ForeignKey("projects.id"), nullable=False
    )


def upgrade() -> None:
    _table(
        "projects",
        _seq(),
        _col("id", sa.String(36), unique=True),
        _col("name", sa.Text),
        _col("variables", sa.JSON),
    )
    _table(
        "scenario_versions",
        _seq(),
        _col("scenario_id", sa.String(36)),
        _col("version", sa.Integer),
        _project(),
        _col("is_baseline", sa.Boolean),
        _col("data", sa.JSON),
        sa.UniqueConstraint("scenario_id", "version"),
    )
    _table(
        "simulations",
        _seq(),
        _col("id", sa.String(36), unique=True),
        _project(),
        _col("data", sa.JSON),
    )
    _table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        _col("email", sa.String(254), unique=True),
        _col("password", sa.String(200)),
    )
    _table(
        "sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        _col("expires_at", sa.Float),
    )
    _table(
        "project_owners",
        sa.Column(
            "project_id",
            sa.String(36),
            sa.ForeignKey("projects.id"),
            primary_key=True,
        ),
        _col("user_id", sa.String(36)),
    )
    for table, column in (
        ("scenario_versions", "project_id"),
        ("simulations", "project_id"),
        ("project_owners", "user_id"),
    ):
        op.create_index(f"ix_{table}_{column}", table, [column], if_not_exists=True)
    where = sa.text("is_baseline AND version = 1")
    op.create_index(
        "one_baseline",
        "scenario_versions",
        ["project_id"],
        unique=True,
        if_not_exists=True,
        sqlite_where=where,
        postgresql_where=where,
    )
