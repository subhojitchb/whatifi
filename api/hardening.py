"""Body size limit, request rate limit, security headers and uniform errors."""

import hashlib
import logging
import os
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_BODY = 100_000
log = logging.getLogger("whatifi")


def _error(status: int, kind: str, message: str) -> JSONResponse:
    return JSONResponse({"error": kind, "message": message}, status_code=status)


class Guardrails:
    """Fixed one-minute windows held in memory, so limits are per process."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.window = 0
        self.hits: dict[str, int] = {}
        self.auth_limit = int(os.getenv("WHATIFI_AUTH_PER_MINUTE", "20"))
        self.limit = int(os.getenv("WHATIFI_REQUESTS_PER_MINUTE", "240"))

    def allowed(self, scope: Scope) -> bool:
        window = int(time.time() // 60)
        if window != self.window:
            self.window, self.hits = window, {}
        ip = (scope.get("client") or ("unknown",))[0]
        token = dict(scope["headers"]).get(b"authorization")
        if scope["path"] in ("/auth/login", "/auth/register"):
            key, limit = f"auth:{ip}", self.auth_limit
        else:
            key = hashlib.sha256(token).hexdigest() if token else ip
            limit = self.limit
        self.hits[key] = self.hits.get(key, 0) + 1
        return self.hits[key] <= limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def secured(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [
                    *message.get("headers", []),
                    (b"x-content-type-options", b"nosniff"),
                    (b"cache-control", b"no-store"),
                ]
            await send(message)

        if scope["method"] != "OPTIONS" and not self.allowed(scope):
            response = _error(429, "RateLimited", "too many requests; wait a minute")
            return await response(scope, receive, secured)

        body, more = b"", True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)
            if len(body) > MAX_BODY:
                response = _error(413, "PayloadTooLarge", "request body is too large")
                return await response(scope, receive, secured)
        sent = False

        async def replay() -> Message:
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, secured)


def harden(app: FastAPI) -> None:
    """Call before adding CORS, so CORS wraps these responses too."""
    app.add_middleware(Guardrails)

    @app.exception_handler(HTTPException)
    def http_error(_: Request, error: HTTPException) -> JSONResponse:
        return _error(error.status_code, "HTTPError", str(error.detail))

    @app.exception_handler(Exception)
    def unexpected(_: Request, error: Exception) -> JSONResponse:
        log.error("unhandled error", exc_info=error)
        return _error(500, "InternalError", "something went wrong")
