"""Self-hosted "not a robot" check: a signed, single-use proof-of-work puzzle.

It makes bulk sign-ups and password guessing cost CPU time. It does not prove a
person is present: a determined bot can solve it too.
"""

import hashlib
import hmac
import os
import secrets
import time
from threading import Lock

from api.auth import AuthError

LIFETIME = 300
_key = secrets.token_bytes(32)  # per process; the API already runs as one process
_used: dict[str, int] = {}
_lock = Lock()


def _bits() -> int:
    return int(os.getenv("WHATIFI_CAPTCHA_BITS", "16"))


def _sign(text: str) -> str:
    return hmac.new(_key, text.encode(), hashlib.sha256).hexdigest()


def challenge() -> dict[str, str | int]:
    body = f"{secrets.token_hex(16)}.{int(time.time()) + LIFETIME}"
    return {"challenge": f"{body}.{_sign(body)}", "bits": _bits()}


def require_human(token: str | None) -> None:
    bits = _bits()
    if bits == 0:
        return
    failed = AuthError("tick the “I’m not a robot” box again", 400)
    parts = (token or "").split(".")
    if len(parts) != 4 or not (token or "").isascii():
        raise failed
    nonce, expires, signature, _ = parts
    if not hmac.compare_digest(signature, _sign(f"{nonce}.{expires}")):
        raise failed
    now = int(time.time())
    digest = int(hashlib.sha256(str(token).encode()).hexdigest(), 16)
    if int(expires) < now or digest >> (256 - bits):
        raise failed
    with _lock:
        for old in [n for n, until in _used.items() if until < now]:
            del _used[old]
        if nonce in _used:
            raise failed
        _used[nonce] = int(expires)
