from app.data import company_blueprints


def test_configured_company_blueprints_have_dated_source_evidence():
    entries = company_blueprints.company_blueprints.get("company_blueprints", {})
    assert entries

    for key, blueprint in entries.items():
        assert company_blueprints.get_blueprint(key) is blueprint
        assert blueprint["provenance_status"] in {"pattern_relevant", "authorized_sample"}
        assert blueprint["sources"]
        assert company_blueprints._has_source_evidence(blueprint)


def test_blueprint_without_date_or_sources_is_not_retrievable(monkeypatch):
    monkeypatch.setattr(
        company_blueprints,
        "company_blueprints",
        {"company_blueprints": {
            "example": {
                "provenance_status": "pattern_relevant",
                "sources": [],
                "last_verified": "not-a-date",
            }
        }},
    )

    assert company_blueprints.get_blueprint("example") is None
