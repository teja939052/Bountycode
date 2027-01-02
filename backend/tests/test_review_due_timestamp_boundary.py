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


def test_review_obligations_filter_invalid_dates_before_ordering():
    from app.services.daily_planner import review_obligations

    now = datetime(2026, 1, 3, tzinfo=timezone.utc)
    due = datetime(2026, 1, 2, tzinfo=timezone.utc)
    obligations = review_obligations(
        {"dsa.arrays": due, "coding.variables": datetime(2026, 1, 1),
         "coding.loops": "invalid"},
        [{"skill_id": "dsa.arrays", "available": 1, "next_kind": "retention"}],
        now.date(), now=now,
    )
    assert len(obligations) == 1
    assert obligations[0]["skill_id"] == "dsa.arrays"
    assert obligations[0]["status"] == "retrieval_available"
