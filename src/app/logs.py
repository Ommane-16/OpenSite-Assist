"""One JSON object per log line. Only listed fields are written, never exception text."""

import json
import logging
import traceback
from contextvars import ContextVar
from datetime import UTC, datetime

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)

FIELDS = (
    "method",
    "route",
    "status",
    "duration_ms",
    "tenant_id",
    "bot_id",
    "code",
    "changed",
    "error_type",
    "sqlstate",
    "stack",
)


def describe_error(error: BaseException) -> dict[str, object]:
    """Where it failed, without the message, which may quote data or credentials."""
    return {
        "error_type": type(error).__name__,
        "sqlstate": getattr(error, "sqlstate", None),
        "stack": [
            f"{frame.filename}:{frame.lineno} {frame.name}"
            for frame in traceback.extract_tb(error.__traceback__)
        ],
    }


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
            "request_id": request_id.get(),
        }
        if record.exc_info and record.exc_info[1]:
            entry |= describe_error(record.exc_info[1])
        entry |= {name: record.__dict__[name] for name in FIELDS if name in record.__dict__}
        return json.dumps({k: v for k, v in entry.items() if v is not None}, default=str)


class _Handler(logging.StreamHandler):  # type: ignore[type-arg]
    pass


def configure_logging(level: str) -> None:
    root = logging.getLogger()
    for old in [h for h in root.handlers if isinstance(h, _Handler)]:
        root.removeHandler(old)
    handler = _Handler()
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    logging.getLogger("app").setLevel(level)
    for name in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
    # Its lines hold the raw query string. RequestMiddleware logs requests instead.
    logging.getLogger("uvicorn.access").disabled = True
