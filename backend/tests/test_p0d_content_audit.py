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


def test_cross_bank_duplicates_only_count_distinct_banks(tmp_path, monkeypatch):
    import json
    from app.services import content_audit

    a = {"id": "same-bank", "question": "local repetition"}
    b = {"id": "cross-bank", "question": "cross repetition"}
    (tmp_path / "one.json").write_text(json.dumps([a, a, b]), encoding="utf-8")
    (tmp_path / "two.json").write_text(json.dumps([b]), encoding="utf-8")
    monkeypatch.setattr(content_audit, "BANK_OWNERSHIP", [
        {"bank": path, "owner": "fixture", "trust": "UNVERIFIED"}
        for path in ("one.json", "two.json")
    ])
    report = content_audit.audit_registered_banks(tmp_path)
    assert report["cross_bank_duplicate_id_groups"] == 1
    assert report["cross_bank_duplicate_prompt_groups"] == 1
    assert report["banks"][0]["duplicate_id_groups"] == 1
    assert report["banks"][0]["duplicate_prompt_groups"] == 1


def test_code_case_transport_audit_does_not_conflate_schema_and_execution():
    common = {"type": "coding", "topic": "arrays", "difficulty": "easy", "question": "Code"}
    report = audit_questions([
        {**common, "id": "typed", "hidden_testcases": [{"input": [1], "expected": 1}]},
        {**common, "id": "stdio", "hidden_testcases": [{"input": "1", "expected": "1"}],
         "visible_testcases": [{"input": "0", "expected": "0"}]},
    ])
    assert report["schema_rejected"] == 0
    assert report["coding_submission_case_contract"] == {
        "schema_valid_code": 2,
        "hidden_stdio_incompatible": 1,
        "stdio_case_transport_compatible": 1,
        "legacy_visible_alias_not_used_by_submission": 1,
    }
