"""Regression tests for the metrics-only BountyForge telemetry contract."""

from app.routes.analytics import _safe_properties


def test_visual_evidence_removes_program_data_and_keeps_bounded_metrics():
    safe = _safe_properties({
        "language": "python",
        "engine": "quick",
        "eventCount": 9,
        "source": "print('must never persist')",
        "stdout": "must never persist",
        "stdin": "secret input",
        "oversized": "x" * 241,
    })

    assert safe == {
        "language": "python",
        "engine": "quick",
        "eventCount": 9,
    }


def test_visual_evidence_keeps_safe_boolean_and_drops_unknown_objects():
    safe = _safe_properties({
        "complete": True,
        "truncated": False,
        "nested": {"source": "not persisted"},
        "list": ["not persisted"],
    })

    assert safe == {"complete": True, "truncated": False}
