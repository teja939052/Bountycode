"""Structured logging — PostgreSQL-backed, no MongoDB."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import logging
import json

# Module-level correlation ID (ContextVar for async-safe context propagation)
_request_id_var: ContextVar[str] = ContextVar("request_id", default="")


def set_request_id(rid: str) -> str:
    """Set request ID for structured logging."""
    _request_id_var.set(rid)
    return rid


def get_request_id() -> str:
    """Get current request ID."""
    return _request_id_var.get()


async def get_request_id_async(user_id: str) -> dict:
    """Get request ID (async variant)."""
    return {"user_id": user_id, "request_id": _request_id_var.get()}


def log_context(**kwargs) -> dict:
    """Build a structured logging context dict.

    Accepts arbitrary keyword arguments (request_id, status_code, path,
    method, errors, etc.) and returns them as a dict suitable for the
    `extra=` parameter of logging calls.
    """
    if "request_id" in kwargs:
        _request_id_var.set(kwargs["request_id"])
    return redact_sensitive_data(kwargs)


def get_logger(name: str) -> logging.Logger:
    """Get a structured logger instance."""
    return logging.getLogger(name)


def setup_structured_logging():
    """Setup structured logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )
    return logging.getLogger(__name__)


def new_request_id() -> str:
    """Generate a new request ID."""
    import uuid
    rid = str(uuid.uuid4())
    set_request_id(rid)
    return rid


def init_sentry() -> None:
    """Optional PII-minimized error reporting with an explicitly configured DSN.

    Synchronous initialization avoids an unawaited coroutine on import.
    Disabled by default: no DSN is set on the production Render service.
    """
    import os

    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn:
        return

    import sentry_sdk

    def sanitize(event, hint):
        # App errors may include code submissions, passwords, OAuth responses
        # and student data; scrub browser request and rich exception details.
        event.pop("user", None)
        event.pop("extra", None)
        event.pop("contexts", None)
        event.pop("breadcrumbs", None)
        event.pop("message", None)
        request = event.get("request")
        if isinstance(request, dict):
            for key in ("headers", "cookies", "data", "query_string", "url", "env"):
                request.pop(key, None)
        exception = event.get("exception")
        if isinstance(exception, dict):
            for item in exception.get("values") or []:
                if isinstance(item, dict):
                    item.pop("value", None)
                    trace = item.get("stacktrace")
                    if isinstance(trace, dict):
                        for frame in trace.get("frames") or []:
                            if isinstance(frame, dict):
                                frame.pop("vars", None)
                                frame.pop("pre_context", None)
                                frame.pop("post_context", None)
        return event

    sentry_sdk.init(
        dsn=dsn,
        send_default_pii=False,
        traces_sample_rate=0.0,
        before_send=sanitize,
    )


# Backwards-compatible exports
request_id_var = _request_id_var
trace_id_var = _request_id_var


def redact_sensitive_data(data: dict) -> dict:
    """Redact sensitive fields from a dict for logging."""
    sensitive_keys = {"email", "password", "password_hash", "token", "secret", "api_key",
                      "access_token", "refresh_token", "authorization", "cookie", "code",
                      "source_code", "stdin", "stdout", "stderr", "hidden_test_cases"}
    sensitive_keys.add("secret_key")

    def clean(value):
        if isinstance(value, dict):
            return redact_sensitive_data(value)
        if isinstance(value, (list, tuple)):
            return [clean(item) for item in value]
        if isinstance(value, str) and len(value) > 2000:
            return value[:2000] + "...[TRUNCATED]"
        return value

    return {
        key: "[REDACTED]" if isinstance(key, str) and key.lower() in sensitive_keys else clean(value)
        for key, value in data.items()
    }


class StructuredFormatter(logging.Formatter):
    """JSON structured log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        import json
        log_entry = {
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        return json.dumps(log_entry)


class HumanReadableFormatter(logging.Formatter):
    """Human-readable log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        return f"[{record.levelname}] {record.name}: {record.getMessage()}"