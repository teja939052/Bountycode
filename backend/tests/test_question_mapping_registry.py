from app.services.question_mapping_registry import derive_canonical_mappings


def _candidate(**overrides):
    candidate = {
        "candidate_id": "mapping-fixture-1",
        "domain": "aptitude",
        "source_candidate_identity": {
            "canonical_skill_id": "aptitude.quantitative",
            "concept_id": "aptitude.quantitative",
            "lesson_slug": "number_systems",
        },
        "payload": {
            "id": "mapping-fixture-1",
            "type": "aptitude",
            "question": "A deterministic fixture question.",
            "pattern": "percentages",
        },
    }
    candidate.update(overrides)
    return candidate


def test_mapping_uses_source_identity_and_canonical_lesson_registry():
    result = derive_canonical_mappings(_candidate())

    assert result["canonical_skill_id"] == "aptitude.quantitative"
    assert result["canonical_domain"] == "aptitude"
    assert result["concept_id"] == "aptitude.quantitative"
    assert result["lesson_slug"] == "number_systems"
    assert result["lesson_registry_match"] is True
    assert result["assessment_family"] == "deterministic_single_choice"
    assert result["assessment_family_source"] == "question_type_policy"
    assert result["mapping_complete"] is False
    assert "independent_assessment_reference_missing" in result["issues"]


def test_mapping_accepts_only_a_reference_from_the_committed_assessment_registry():
    result = derive_canonical_mappings(
        _candidate(
            mapping={
                "assessment_id": "sde_intern_mock_oa",
            }
        )
    )

    assert result["assessment_reference"] == "sde_intern_mock_oa"
    assert result["assessment_reference_valid"] is True
    assert "independent_assessment_reference_missing" not in result["issues"]
    assert result["mapping_complete"] is True


def test_mapping_conflicts_fail_closed_and_topic_does_not_become_a_lesson():
    result = derive_canonical_mappings(
        _candidate(
            domain="dsa",
            source_candidate_identity={
                "canonical_skill_id": "aptitude.quantitative",
                "concept_id": "aptitude.quantitative",
                "lesson_slug": "not_a_lesson",
            },
            payload={
                "id": "mapping-fixture-2",
                "type": "coding",
                "question": "A deterministic fixture question.",
                "skill": "dsa.arrays",
                "topic": "number_systems",
            },
        )
    )

    assert result["canonical_skill_id"] is None
    assert "conflicting_explicit_skill_mapping" in result["issues"]
    assert result["lesson_slug"] == "not_a_lesson"
    assert result["lesson_registry_match"] is False
    assert "lesson_slug_not_in_canonical_registry" in result["issues"]
    assert result["mapping_complete"] is False
