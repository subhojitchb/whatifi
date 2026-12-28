"""Email and password accounts with revocable bearer sessions."""

import hashlib
import hmac
import secrets
import time
from threading import Lock
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from api.store import Store, metadata

SESSION_SECONDS = 7 * 24 * 3600
MAX_FAILURES = 5
LOCK_SECONDS = 15 * 60

users = sa.Table(
    "users",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("email", sa.String(254), unique=True, nullable=False),
    sa.Column("password", sa.String(200), nullable=False),
)
sessions = sa.Table(
    "sessions",
    metadata,
    sa.Column("token_hash", sa.String(64), primary_key=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("expires_at", sa.Float, nullable=False),
)


class AuthError(Exception):
    def __init__(self, message: str, status: int = 401) -> None:
        super().__init__(message)
        self.status = status


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${_scrypt(password, salt).hex()}"


def _matches(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), digest)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# Compared against when the email is unknown, so both failures take similar time.
_DUMMY = hash_password("not-a-real-password")


class Auth:
    def __init__(self, store: Store) -> None:
        self._store = store
        self._failures: dict[str, list[float]] = {}
        self._lock = Lock()

    def register(self, email: str, password: str) -> str:
        user_id = str(uuid4())
        try:
            with self._store.db().begin() as connection:
                connection.execute(
                    users.insert().values(
                        id=user_id,
                        email=email.strip().lower(),
                        password=hash_password(password),
                    )
                )
        except IntegrityError:
            raise AuthError("that email is already registered", 409) from None
        return self._start(user_id)

    def login(self, email: str, password: str) -> str:
        email = email.strip().lower()
        now = time.time()
        with self._lock:
            recent = [
                t for t in self._failures.get(email, []) if now - t < LOCK_SECONDS
            ]
            if len(recent) >= MAX_FAILURES:
                raise AuthError("too many attempts; try again in 15 minutes", 429)
            if len(self._failures) > 10_000:  # bound memory under email spraying
                self._failures = {
                    k: v
                    for k, v in self._failures.items()
                    if now - v[-1] < LOCK_SECONDS
                }
            # Count the attempt first so parallel guesses cannot slip through.
            self._failures[email] = [*recent, now]
        query = sa.select(users).where(users.c.email == email)
        with self._store.db().connect() as connection:
            row = connection.execute(query).first()
        valid = _matches(password, row.password if row else _DUMMY)
        if row is None or not valid:
            raise AuthError("wrong email or password")
        with self._lock:
            self._failures.pop(email, None)
        return self._start(row.id)

    def user_id(self, token: str) -> str:
        query = sa.select(sessions.c.user_id).where(
            sessions.c.token_hash == _digest(token),
            sessions.c.expires_at > time.time(),
        )
        with self._store.db().connect() as connection:
            found: str | None = connection.execute(query).scalar()
        if found is None:
            raise AuthError("please log in")
        return found

    def logout(self, token: str) -> None:
        with self._store.db().begin() as connection:
            connection.execute(
                sessions.delete().where(sessions.c.token_hash == _digest(token))
            )

    def _start(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        with self._store.db().begin() as connection:
            connection.execute(
                sessions.delete().where(sessions.c.expires_at <= time.time())
            )
            connection.execute(
                sessions.insert().values(
                    token_hash=_digest(token),
                    user_id=user_id,
                    expires_at=time.time() + SESSION_SECONDS,
                )
            )
        return token
