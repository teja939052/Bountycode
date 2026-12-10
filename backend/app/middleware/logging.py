"""Logging middleware for request/response tracking."""

import time
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Minimal timing metadata, no URLs, user identifiers, or exception values."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.monotonic()
        try:
            response = await call_next(request)
            response.headers["X-Response-Time"] = (
                f"{(time.monotonic() - start) * 1000:.2f}ms"
            )
            template = getattr(request.scope.get("route"), "path", "<unmatched>")
            logger.info(
                "request method=%s template=%s status=%s",
                request.method, template, response.status_code,
            )
            return response
        except Exception as exc:
            logger.error(
                "request_error method=%s type=%s",
                request.method, type(exc).__name__,
            )
            raise
