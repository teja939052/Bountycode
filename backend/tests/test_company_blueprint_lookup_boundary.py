"""Source metadata gates for company lens selection."""

from app.data import company_blueprints as loader


def _candidate(*aliases):
    return {
        "sources": ["https://example.com/source"],
        "last_verified": "2026-12-31",
        "provenance_status": "pattern_relevant",
        "companies": list(aliases),
    }


def test_unverified_exact_key_cannot_be_replaced_by_alias(monkeypatch):
    valid = _candidate("company")
    monkeypatch.setattr(loader, "company_blueprints", {
        "company_blueprints": {"company": {}, "other": valid}
    })
    assert loader.get_blueprint("company") is None
    assert loader.get_blueprint("other") is valid
    assert list(loader.verified_blueprints()) == ["other"]


def test_ambiguous_alias_fails_closed(monkeypatch):
    first = _candidate("shared", "unique")
    second = _candidate("shared")
    monkeypatch.setattr(loader, "company_blueprints", {
        "company_blueprints": {"first": first, "second": second}
    })
    assert loader.get_blueprint("SHARED") is None
    assert loader.get_blueprint("UNIQUE") is first
    assert loader.get_blueprint("first") is first


def test_unverified_alias_never_enters_lookup(monkeypatch):
    candidate = _candidate("alias")
    candidate.pop("last_verified")
    monkeypatch.setattr(loader, "company_blueprints", {
        "company_blueprints": {"test": candidate}
    })
    assert loader.get_blueprint("alias") is None
    assert loader.verified_blueprints() == {}
