from app.services.question_production_pipeline import process_candidates


def _candidate(candidate_id="question-candidate:test-1", fingerprint="fp-1", **payload):
    return {
        "candidate_id": candidate_id,
        "fingerprint": fingerprint,
        "domain": "dsa",
        "canonical_skill_id": "dsa.two_pointers",
        "concept_id": "dsa.two_pointers",
        "lesson_slug": "arrays_basics",
        "company_ids": ["tcs_nqt"],
        "company_tags_status": "UNVERIFIED",
        "candidate_status": "HUMAN_REVIEW_PENDING",
        "source_evidence": {"provenance": {"status": "UNVERIFIED"}},
        "payload": {
            "id": "q-1",
            "type": "aptitude",
            "question": "Which pair sums to the target?",
            "topic": "Arrays",
            "difficulty": "easy",
            "options": ["1", "2", "3", "4"],
            "correct_index": 0,
            "explanation": "Check the pair against the target.",
            "hints": ["Look for a relationship to the target.", "Track the values you have seen."],
            **payload,
        },
    }


def test_processes_every_candidate_and_keeps_release_gate_closed():
    result = process_candidates([_candidate(), _candidate(candidate_id="question-candidate:test-2", fingerprint="fp-2")])
    assert result["processed"] == 2
    assert result["summary"]["release_eligible"] == 0
    assert result["summary"]["human_review_required"] == 2
    assert all(row["trust_status"] == "UNVERIFIED" for row in result["records"])
    assert all(row["serving_status"] == "QUARANTINED" for row in result["records"])


def test_missing_contract_and_visual_engine_become_repair_actions():
    candidate = _candidate()
    candidate["canonical_skill_id"] = "dsa.unknown_pattern"
    candidate["mapping"] = {"canonical_skill_id": "dsa.unknown_pattern"}
    candidate["payload"]["hints"] = []
    candidate["payload"]["explanation"] = ""
    result = process_candidates([candidate])
    row = result["records"][0]
    assert "progressive_hints_incomplete" in row["review_reasons"]
    assert "explanation_missing" in row["review_reasons"]
    # The shared resolver now supplies a bounded conceptual model even when a
    # runtime trace cannot be grounded from visible inputs. That model is not
    # execution evidence, but it is a usable visual learning surface.
    assert row["visual"]["available"] is True
    assert row["visual"]["visualization_kind"] == "conceptual_model"
    assert row["release_eligible"] is False


def test_repaired_execution_contract_invalidates_stale_runtime_evidence():
    candidate = _candidate()
    candidate["execution_validation"] = {
        "status": "passed",
        "runtime": "python",
        "cases": 3,
    }
    candidate["payload"]["testcases"] = [{"input": "[1, 2]", "output": "3"}]
    result = process_candidates([candidate])
    row = result["records"][0]

    assert row["execution"]["status"] == "pending"
    assert row["execution"]["reason"] == "content_changed_requires_reexecution"
    assert "test_cases" in row["execution"]["invalidated_fields"]
    assert row["execution"]["stale_evidence_status"] == "passed"
    assert row["correction"]["changed"] is True
