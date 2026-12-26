"""Frontend analytics payloads must be accepted by the telemetry route."""

from app.routes.analytics import PageViewEvent


def test_learning_event_payload_accepts_properties_without_a_page_path():
    payload = PageViewEvent(
        event="lesson_started",
        properties={"lesson_id": "variables_basics", "code_length": 12},
        timestamp="2026-12-26T00:00:00Z",
    )

    assert payload.event == "lesson_started"
    assert payload.path == ""
    assert payload.properties["lesson_id"] == "variables_basics"


def test_page_view_payload_keeps_path_contract():
    payload = PageViewEvent(event="page_view", path="/dashboard")
    assert payload.path == "/dashboard"
