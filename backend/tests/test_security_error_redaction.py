"""Error responses must never disclose query values, stack traces or secrets."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware.route_safety import RouteErrorHandlingMiddleware, safe_route


def create_app():
    app = FastAPI()
    app.add_middleware(RouteErrorHandlingMiddleware)

    @app.get("/internal")
    async def fail():
        raise RuntimeError("PRIVATE_CREDENTIAL_VALUE_IN_EXCEPTION")

    return app


def test_500_message_is_generic_even_when_python_debug_enabled():
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get("/internal?secret=PRIVATE_QUERY_TOKEN")
    assert response.status_code == 500
    data = response.json()
    assert data["error"]["details"] == "Internal server error"
    assert data["error"]["code"] == 500
    assert "PRIVATE_CREDENTIAL_VALUE_IN_EXCEPTION" not in response.text
    assert "PRIVATE_QUERY_TOKEN" not in response.text
    assert "Traceback" not in response.text


def test_server_error_logging_omits_raw_exception_and_query(caplog):
    with caplog.at_level("ERROR"):
        with TestClient(create_app(), raise_server_exceptions=False) as client:
            client.get("/internal?secret=PRIVATE_QUERY_TOKEN")
    messages = "\n".join(entry.getMessage() for entry in caplog.records
                         if "unhandled_route_error" in entry.getMessage())
    assert messages
    assert "PRIVATE_CREDENTIAL_VALUE_IN_EXCEPTION" not in messages
    assert "PRIVATE_QUERY_TOKEN" not in messages
