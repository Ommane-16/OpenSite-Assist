"""Request IDs, one log line per request, and the last-resort error handler."""

import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import logs
from app.api.errors import error_response
from app.db import DatabaseError, DatabaseUnavailable

logger = logging.getLogger("app.request")
VALID_ID = re.compile(r"[A-Za-z0-9-]{1,64}")


class RequestMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        given = Headers(scope=scope).get("x-request-id", "")
        current = given if VALID_ID.fullmatch(given) else uuid.uuid4().hex
        token = logs.request_id.set(current)
        state: dict[str, object] = scope.setdefault("state", {})
        started = time.perf_counter()
        status = 500
        sent = False

        async def send_with_id(message: Message) -> None:
            nonlocal status, sent
            if message["type"] == "http.response.start":
                status, sent = message["status"], True
                MutableHeaders(scope=message)["X-Request-ID"] = current
            await send(message)

        try:
            try:
                await self.app(scope, receive, send_with_id)
            except Exception as exc:
                logger.error("request_failed", extra=logs.describe_error(exc))
                if sent:
                    raise
                if isinstance(exc, DatabaseError | DatabaseUnavailable):
                    state["code"] = "unavailable"
                    response = error_response(503, "unavailable", "Service unavailable.")
                else:
                    state["code"] = "internal_error"
                    response = error_response(500, "internal_error", "Something went wrong.")
                await response(scope, receive, send_with_id)
        finally:
            logger.info(
                "request",
                extra={
                    "method": scope["method"],
                    # The route template, so nothing a client typed is logged.
                    "route": getattr(scope.get("route"), "path", "unmatched"),
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                    **{k: state[k] for k in ("tenant_id", "bot_id", "code") if k in state},
                },
            )
            logs.request_id.reset(token)
