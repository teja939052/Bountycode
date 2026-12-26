"""Release contract for identity-bound study responses and intermediary caches."""

import asyncio

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.middleware.security_headers import SecurityHeadersMiddleware


@pytest.fixture
def cache_contract_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/api/v1/study")
    async def study_root() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/api/v1/study/week")
    async def study_week() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/api/v1/public/measure")
    async def public_measure() -> dict[str, bool]:
        return {"ok": True}

    return app


@pytest.mark.asyncio
async def test_identity_bound_study_paths_are_private_at_every_cache_layer(
    cache_contract_app: FastAPI,
) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=cache_contract_app),
        base_url="http://test",
    ) as client:
        responses = await asyncio.gather(
            client.get("/api/v1/study"),
            client.get("/api/v1/study/week?student_id=student-1"),
        )

    for response in responses:
        assert response.status_code == 200
        assert response.json() == {"ok": True}
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["cdn-cache-control"] == "no-store"
        assert response.headers["cloudflare-cdn-cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_unrelated_public_path_is_not_made_private_by_study_contract(
    cache_contract_app: FastAPI,
) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=cache_contract_app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/public/measure")

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert "cache-control" not in response.headers
    assert "cdn-cache-control" not in response.headers
    assert "cloudflare-cdn-cache-control" not in response.headers
