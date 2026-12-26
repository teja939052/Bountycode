from app.services.content_audit import audit_questions


def test_audit_reports_rejections_duplicates_missing_metadata_and_unapproved_rows():
    rows = [
        {
            "id": "good",
            "type": "coding",
            "question": "Count values",
            "topic": "arrays",
            "difficulty": "easy",
            "company": ["tcs"],
            "section": "coding",
            "source_url": "https://example.test/source",
            "expected_output": "1",
            "hidden_testcases": [{"input": "1", "expected": "1"}],
            "trust_status": "VERIFIED",
        },
        {
            "id": "good",
            "type": "coding",
            "question": " Count   values ",
            "topic": "arrays",
            "difficulty": "easy",
            "company": ["tcs"],
            "section": "coding",
            "source_url": "https://example.test/source",
            "expected_output": "1",
            "hidden_testcases": [{"input": "1", "expected": "1"}],
            "trust_status": "VERIFIED",
        },
        {"id": "candidate", "type": "mcq", "question": "Needs review", "topic": "java"},
    ]

    report = audit_questions(rows, source="fixture")

    assert report["total"] == 3
    assert report["schema_rejected"] == 1
    assert report["duplicate_id_groups"] == 1
    assert report["duplicate_id_rows"] == 2
    assert report["duplicate_prompt_groups"] == 1
    assert report["duplicate_prompt_rows"] == 2
    assert report["missing_metadata"]["source_url"] == 1
    assert report["missing_metadata"]["section"] == 1
    assert report["source_marked_unapproved"] == 1


def test_audit_does_not_treat_stage_or_provenance_as_locked_section_or_url():
    report = audit_questions(
        [{
            "id": "candidate",
            "type": "mcq",
            "question": "Candidate",
            "topic": "reasoning",
            "difficulty": "easy",
            "companies": ["tcs"],
            "stage": "placement",
            "provenance": "pattern-relevant",
        }],
        source="candidate",
    )
    assert report["missing_metadata"] == {"section": 1, "source_url": 1}
