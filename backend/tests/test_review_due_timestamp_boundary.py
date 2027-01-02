from datetime import datetime, timezone

from app.services.daily_planner import earliest_due_by_skill


def test_naive_and_invalid_review_dates_do_not_break_owned_due_projection():
    late = datetime(2026, 1, 2, tzinfo=timezone.utc)
    early = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = [("one", late), ("one", datetime(2025, 1, 1)), ("one", "invalid"),
            ("one", early), ("two", None)]
    assert earliest_due_by_skill(rows, {"one": "dsa.arrays", "two": "coding.variables"}) == {
        "dsa.arrays": early
    }
