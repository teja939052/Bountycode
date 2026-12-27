from scripts.audit_placement_coverage import summarize


def test_coverage_counts_and_no_private_payload():
    q = {"id": "q", "skill_id": "coding.variables", "correct_index": 2}
    a = {"id": "a", "skill_id": "coding.variables", "private": "secret"}
    report = summarize(["coding.variables", "coding.loops"],
                       [("lesson", "coding.variables"), ("lesson", "coding.variables")],
                       [q], [a], lambda _: {"family": "f"})
    assert report["totals"] == {"lessons": 1, "practice": 1, "reserved": 1,
                                "unmapped_reserved": 0}
    assert report["coverage"][0]["gaps"] == ["lessons", "practice", "reserved", "families"]
    assert report["coverage"][1]["gaps"] == []
    assert "secret" not in str(report) and "correct_index" not in str(report)


def test_duplicates_and_unknown_fail_closed():
    q = {"id": "dup", "skill_id": "s"}
    report = summarize(["s"], [], [q, {"id": "unknown", "skill_id": "bad"}, {}],
                       [q, {"id": "a", "skill_id": "s"}], lambda _: None)
    assert report["totals"]["practice"] == 0
    assert report["totals"]["reserved"] == 1
    assert report["totals"]["unmapped_reserved"] == 1
    assert report["issues"] == {"missing_question_id": 1, "duplicate_question_identity": 1,
                                "unknown_question_skill": 1}
