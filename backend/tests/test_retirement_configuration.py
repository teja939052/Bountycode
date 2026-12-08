"""Source-level regression checks; runtime/browser tests are separate."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_no_local_compose_or_mongo_startup():
    for path in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
                 "scripts/dev-stack.cmd"):
        assert not (ROOT / path).exists(), path
    render = read("backend/render.yaml")
    assert "key: SUPABASE_DB_URL" in render
    assert "key: MONGODB_URL" not in render
    for path in (".env.example", "backend/.env.example"):
        config = read(path)
        assert re.search(r"(?m)^SUPABASE_DB_URL=postgresql\+asyncpg://", config)
        assert not re.search(r"(?m)^(MONGODB_URL|DATABASE_NAME)=", config)


def test_public_landing_uses_launch_implementation():
    for path in ("frontend/src/App.tsx", "frontend/src/app/AppRoutes.tsx"):
        source = read(path)
        assert re.search(r'<Route\s+path="/"\s+element=\{<LaunchLanding\s*/>\}', source)
        assert 'path="/demo/journey"' in source
    catalog = read("frontend/src/routes/catalog.ts")
    assert 'import("../pages/LaunchLanding")' in catalog
    assert 'import("../pages/Landing")' not in catalog
    assert (ROOT / "frontend/src/pages/LaunchLanding.tsx").is_file()
