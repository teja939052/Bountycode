"""Global errors and telemetry must not expose account secrets or raw paths."""
import inspect

import pytest
from fastapi import Request

from app import main as main_module
from app.services.structured_logging import init_sentry


def request_with_path(path: str):
    return Request({
        "type": "http", "method": "GET",
        "path": path, "query_string": b"secret=PRIVATE_QUERY_TOKEN",
        "headers": [], "client": ("127.0.0.1", 10001), "server": ("test", 443),
        "scheme": "https",
    })


@pytest.mark.asyncio
async def test_debug_mode_never_exposes_exception_details(monkeypatch):
    monkeypatch.setenv("PLACEEMEN_DEBUG", "1")
    response = await main_module.general_exception_handler(
        request_with_path("/api/v1/private/PRIVATE_TOKEN_IN_PATH"),
        ValueError("PRIVATE_EXCEPTION_VALUE"),
    )
    body = response.body.decode()
    assert response.status_code == 500
    for secret in ("PRIVATE_EXCEPTION_VALUE", "PRIVATE_TOKEN_IN_PATH",
                   "PRIVATE_QUERY_TOKEN", "traceback", "error_detail"):
        assert secret not in body
    assert "An internal server error occurred" in body


def test_api_error_payload_uses_route_template_only():
    request = request_with_path("/api/v1/dsa-fingerprint/PRIVATE_TOKEN_IN_PATH")
    request.scope["route"] = type("Route", (), {
        "path": "/api/v1/dsa-fingerprint/{user_id}"
    })()
    result = main_module._error_payload(request, 401, "Not authenticated")
    assert result["error"]["path"] == "/api/v1/dsa-fingerprint/{user_id}"


def test_unmatched_route_does_not_echo_user_path():
    request = request_with_path("/api/v1/PRIVATE_TOKEN_IN_PATH")
    result = main_module._error_payload(request, 404, "Not found")
    assert result["error"]["path"] == "<unmatched>"


def test_no_unawaited_sentry_coroutine_without_dsn(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert not inspect.iscoroutinefunction(init_sentry)
    assert init_sentry() is None
