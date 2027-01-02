from app.scripts.audit_learning_release import inspect_lesson, private_paths, digest


def test_private_paths_recurses_without_exporting_values():
    assert list(private_paths({"steps": [{"correct_index": 0}]})) == ["$.steps[0].correct_index"]


def test_digest_changes_on_content_edit_but_not_key_order():
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})
    assert digest({"a": 1}) != digest({"a": 2})


def test_draft_cannot_be_certified_and_missing_cases_are_flagged():
    row = {
        "slug": "kinetic.test", "lesson_id": "kinetic.test",
        "domain": "dsa", "skill_id": "dsa.arrays",
        "version": "1", "trust_status": "UNVERIFIED",
        "publication_status": "UNPUBLISHED", "review_state": "unverified",
        "concept_explanation": {"text": "A finite indexed sequence."},
        "worked_example": {"problem": "What is index zero?", "explanation": "First position.",
                           "language_lenses": {x: {} for x in ("c", "cpp", "python", "java")}},
        "interactive_practice": [{"question": "What is index zero?", "options": ["first", "last"],
                                  "correct_index": 0, "hints": ["Count from zero."]}],
        "assessment": [{"question": "What is index zero?", "options": ["first", "last"],
                        "correct_index": 0, "hints": ["Count from zero."]}],
        "activity_design": {"status": "SPEC_ONLY"},
    }
    result = inspect_lesson("kinetic.test", row, registered=False, source="fixture")
    assert not result["release_candidate"]
    assert {"not_registered", "production_gate_closed", "runtime_adapter_rejected",
            "independent_review_not_recorded", "executable_language_cases_missing",
            "interactive_activity_spec_only", "practice_assessment_exact_reuse",
            "worked_example_reused_as_assessment"} <= set(result["blockers"])
    assert "worked_example_reused_as_practice" in result["findings"]


def test_recovery_inventory_keeps_exact_scope_and_never_exports_keys():
    from app.scripts.audit_learning_release import assessment_recovery_inventory, embedded_choice_evidence
    from app.services.question_release import exact_choice_family
    exposed = {"id": "seen", "question": "Choose the first", "options": ["A", "B"], "correct_index": 0}
    rows = [("affected", {"srs_concept_tag": "coding.variables", "interactive_practice": [exposed], "assessment": [exposed]})]
    evidence = embedded_choice_evidence(rows)
    base = {"type": "mcq", "topic": "variables", "difficulty": "easy", "assessment_only": True, "candidate_binding": {"skill_id": "coding.variables", "version": "1", "estimated_minutes": 2}}
    fresh = {**base, "id": "fresh", "question": "A distinct prompt", "options": ["C", "D"], "correct_index": 1}
    wrong_skill = {**fresh, "id": "wrong", "candidate_binding": {**base["candidate_binding"], "skill_id": "coding.loops"}}
    reused = {**base, **exposed, "options": ["B", "A"], "correct_index": 1}
    report = assessment_recovery_inventory(rows, evidence, [("fixture", [fresh, wrong_skill, reused])], {exact_choice_family(exposed)})
    assert report["affected_lessons"] == 1
    assert report["affected_canonical_skills"] == 1
    assert report["skills_with_source_candidates"] == 1
    assert report["excluded_source_records"] == {"outside_affected_skills": 1, "already_exposed_in_lesson": 1}
    candidates = report["skills"][0]["candidates_for_operator_review"]
    assert len(candidates) == 1 and candidates[0]["question_id"] == "fresh"
    assert "correct_index" not in str(report) and "A distinct prompt" not in str(report)
    assert report["independent_replacements_certified"] == 0
    assert not report["publication_authorized"]
