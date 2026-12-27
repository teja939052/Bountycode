"""Check actual app route registration and authorization boundaries.

This catches missing imports, broken OpenAPI generation, unmounted endpoints,
duplicate route definitions and missing admin dependencies. It does not claim
that every authenticated business operation has been exercised.
"""
from collections import defaultdict
import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient
from app.services.router_registry import ROUTE_REGISTRY, load_router


@pytest.mark.parametrize("entry", ROUTE_REGISTRY, ids=lambda e: e.module + ":" + e.router_attr)
def test_each_router_imports_and_has_http_routes(entry):
    router = load_router(entry)
    routes = [r for r in router.routes if isinstance(r, APIRoute)]
    assert routes, entry.module
    for route in routes:
        assert route.path.startswith("/"), route.path
        assert route.methods, route.path
        assert callable(route.endpoint), route.path


def test_every_registered_endpoint_is_mounted():
    from app.main import app
    actual = {(r.path, method, r.endpoint) for r in app.routes if isinstance(r, APIRoute) for method in r.methods}
    missing = []
    for entry in ROUTE_REGISTRY:
        for route in load_router(entry).routes:
            if isinstance(route, APIRoute):
                for method in route.methods:
                    if (route.path, method, route.endpoint) not in actual:
                        missing.append(f"{entry.module}: {method} {route.path}")
    assert not missing, "\n".join(missing)


def test_no_duplicate_route_ownership():
    from app.main import app
    owners = defaultdict(list)
    for route in app.routes:
        if isinstance(route, APIRoute):
            for method in route.methods:
                owners[(method, route.path)].append(route.endpoint.__module__ + "." + route.endpoint.__name__)
    duplicate = {f"{m} {p}": entries for (m,p),entries in owners.items() if len(entries)>1}
    assert not duplicate, "Ambiguous route ownership: " + repr(duplicate)


def test_openapi_contains_every_documented_endpoint():
    from app.main import app
    schema = app.openapi()
    assert schema["openapi"]
    for route in app.routes:
        if isinstance(route, APIRoute) and route.include_in_schema:
            for method in route.methods:
                assert method.lower() in schema["paths"].get(route.path_format, {}), f"{method} {route.path}"


def _dependencies(dep):
    for child in dep.dependencies:
        yield child.call
        yield from _dependencies(child)


def test_owner_directory_and_analytics_are_admin_only():
    from app.main import app
    from app.middleware.auth import require_admin
    required = {"/api/v1/analytics/admin/overview", "/api/v1/analytics/admin/users"}
    routes = {r.path:r for r in app.routes if isinstance(r, APIRoute) and "GET" in r.methods}
    for path in required:
        assert path in routes
        assert require_admin in set(_dependencies(routes[path].dependant)), path


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/api/v1/auth/me", "/api/v1/analytics/admin/overview", "/api/v1/analytics/admin/users", "/api/v1/health/metrics"])
async def test_private_endpoint_rejects_anonymous_request(path):
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app,raise_app_exceptions=False),base_url="http://test") as client:
        response = await client.get(path)
    assert response.status_code in {401,403}, f"{path}: {response.status_code}"
