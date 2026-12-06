from app.content import lesson_access as access

def test_release_requires_all_fields(monkeypatch):
    monkeypatch.setattr(access,"graph_skill_id",lambda s:s if s=="coding.variables" else None)
    raw={"lesson_id":"lesson","trust_status":"TRUSTED","serving_status":"PUBLISHED",
         "version":"1","skill_id":"coding.variables"}
    assert access.lesson_available(raw,"lesson")
    for key in ("trust_status","serving_status","version","skill_id"):
        bad={k:v for k,v in raw.items() if k!=key}
        assert not access.lesson_available(bad,"lesson")
    assert access.lesson_available({"lesson_id":"draft"},"draft",preview=True)

def test_preview_does_not_bypass_quarantine(monkeypatch):
    monkeypatch.setattr(access,"is_servable",lambda slug:slug!="blocked")
    assert not access.lesson_available({"lesson_id":"blocked"},"alias",preview=True)
    assert not access.lesson_available({"publication_status":"REVOKED"},"alias",preview=True)

def test_preview_is_disabled_in_production(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(access,"get_settings",lambda:SimpleNamespace(ENABLE_UNRELEASED_LESSON_PREVIEW=True,APP_ENVIRONMENT="production"))
    assert not access.preview_enabled()
