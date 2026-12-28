"""Give projects created before login existed to an account.

Usage: python -m api.claim you@example.com
"""

import os
import sys

import sqlalchemy as sa

from api.auth import users
from api.store import Store, owners, projects


def claim(store: Store, email: str) -> int:
    with store.db().begin() as connection:
        user = connection.execute(
            sa.select(users.c.id).where(users.c.email == email.strip().lower())
        ).scalar()
        if user is None:
            raise SystemExit("No such account. Sign up first.")
        orphans = sa.select(projects.c.id).where(
            projects.c.id.not_in(sa.select(owners.c.project_id))
        )
        found = connection.execute(orphans).scalars().all()
        for project_id in found:
            connection.execute(
                owners.insert().values(project_id=project_id, user_id=user)
            )
    return len(found)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    url = os.getenv("DATABASE_URL", "sqlite:///whatifi.db")
    print(f"Claimed {claim(Store(url), sys.argv[1])} project(s).")
