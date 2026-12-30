from copy import deepcopy

from app.services.question_curriculum_alignment import (
    CURRICULUM_GROUPS,
    CURRICULUM_GROUP_TARGETS,
    DEPTH_LABELS,
    FORMATIVE,
    INDEPENDENT_FAMILY_TARGET,
    PRIVATE_INDEPENDENT,
    TARGET_TOTALS,
    align_question_candidates,
    classify_candidate,
)


def _candidate(
    record_id="q-1",
    *,
    group="DSA",
    purpose="formative",
    depth="D1",
    family="family-a",
    skill="dsa.arrays",
    metadata=True,
):
    values = {
        "curriculum_group": group,
        "purpose": purpose,
        "depth": depth,
        "family_id": family,
        "canonical_skill_id": skill,
        "company_provenance": {"status": "pattern-relevant"},
    }
    return {
        "candidate_id": record_id,
        "payload": {
            "id": record_id,
            "question": f"Source-backed test fixture {record_id}.",
            "topic": "arrays",
            "metadata": values if metadata else {},
        },
    }


def test_frozen_contract_has_exact_groups_and_totals():
    assert len(CURRICULUM_GROUPS) == 10
    assert sum(CURRICULUM_GROUP_TARGETS[g][FORMATIVE] for g in CURRICULUM_GROUPS) == 5_500
    assert sum(CURRICULUM_GROUP_TARGETS[g][PRIVATE_INDEPENDENT] for g in CURRICULUM_GROUPS) == 4_500
    assert TARGET_TOTALS == {FORMATIVE: 5_500, PRIVATE_INDEPENDENT: 4_500}
    assert DEPTH_LABELS == ("D1", "D2", "D3", "D4", "D5")
    assert INDEPENDENT_FAMILY_TARGET == 6


def test_classification_reads_explicit_nested_metadata_and_builds_stable_key():
    result = classify_candidate(_candidate(group="SQL & DBMS", purpose="private independent", depth="D4"))

    assert result["group"] == "sql_dbms"
    assert result["purpose"] == PRIVATE_INDEPENDENT
    assert result["depth"] == "D4"
    assert result["family_id"] == "family-a"
    assert result["canonical_skill_id"] == "dsa.arrays"
    assert result["company_provenance"] == {"status": "pattern-relevant"}
    assert result["allocation_key"] == "sql_dbms:private_independent:D4"
    assert result["blocked"] is False


def test_recovery_source_identity_is_used_for_explicit_canonical_skill():
    candidate = _candidate(metadata=False)
    candidate["source_candidate_identity"] = {
        "canonical_skill_id": "dsa.arrays",
        "concept_id": "dsa.arrays",
        "lesson_slug": "arrays_basics",
    }

    result = classify_candidate(candidate)

    assert result["canonical_skill_id"] == "dsa.arrays"
    assert "canonical_skill_missing" not in result["issues"]


def test_boolean_independence_metadata_is_explicit_purpose_metadata():
    candidate = _candidate("boolean-independent", purpose=None)
    candidate["payload"]["metadata"]["is_independent"] = True

    result = classify_candidate(candidate)

    assert result["purpose"] == PRIVATE_INDEPENDENT
    assert result["blocked"] is False


def test_missing_metadata_is_blocked_and_no_ids_or_provenance_are_invented():
    candidate = {
        "candidate_id": "unmapped-1",
        "domain": "dsa",
        "topic": "arrays",
        "difficulty": "hard",
        "type": "coding",
    }

    result = classify_candidate(candidate)

    assert result["blocked"] is True
    assert result["group"] is None
    assert result["purpose"] is None
    assert result["depth"] is None
    assert result["canonical_skill_id"] is None
    assert result["company_provenance"] is None
    assert "curriculum_group_missing" in result["issues"]
    assert "canonical_skill_missing" in result["issues"]


def test_depth_and_group_are_not_inferred_from_difficulty_or_l_level():
    l_level = _candidate(group="not-a-frozen-group", depth="L3")
    l_level["payload"]["metadata"].pop("canonical_skill_id")
    l_level["payload"]["metadata"].pop("company_provenance")
    l_level["difficulty"] = "medium"

    result = classify_candidate(l_level)

    assert result["blocked"] is True
    assert result["group"] is None
    assert result["depth"] is None
    assert "curriculum_group_unknown" in result["issues"]
    assert "depth_unknown" in result["issues"]


def test_report_is_input_order_independent_and_keeps_blocked_rows_out_of_targets():
    rows = [
        _candidate("q-2", group="DSA", purpose="private", depth="D2", family="independent-b"),
        _candidate("q-1", group="DSA", purpose="formative", depth="D1", family="shared-a"),
        _candidate("q-3", group="DSA", purpose="formative", depth="D3", family="shared-a"),
        _candidate("blocked", group="unknown", purpose="formative", depth="D1"),
    ]
    first = align_question_candidates(rows)
    second = align_question_candidates(reversed(rows))

    assert first == second
    assert [row["record_id"] for row in first["records"]] == ["q-1", "q-3", "q-2", "blocked"]
    dsa = next(group for group in first["groups"] if group["group"] == "dsa")
    assert dsa["actual"] == {FORMATIVE: 2, PRIVATE_INDEPENDENT: 1, "total": 3}
    assert dsa["blocked_records"] == 0
    assert first["summary"]["blocked"] == 1
    assert first["summary"]["actual_totals"] == {FORMATIVE: 2, PRIVATE_INDEPENDENT: 1}
    assert dsa["deficit"][FORMATIVE] == 1_498
    assert dsa["deficit"][PRIVATE_INDEPENDENT] == 767
    assert dsa["excess"]["total"] == 0


def test_family_target_and_collisions_are_reported_only_from_explicit_family_ids():
    rows = [
        _candidate("formative", purpose=FORMATIVE, family="shared-family"),
        _candidate("independent", purpose=PRIVATE_INDEPENDENT, family="shared-family"),
        _candidate("independent-2", purpose=PRIVATE_INDEPENDENT, family="independent-b"),
    ]

    report = align_question_candidates(rows)
    dsa = next(group for group in report["groups"] if group["group"] == "dsa")

    assert dsa["family_metadata_present"] is True
    assert dsa["independent_family_count"] == 1
    assert dsa["independent_family_deficit"] == 5
    assert dsa["independent_family_excess"] == 0
    assert any(
        collision["collision_type"] == "formative_private_independent_overlap"
        and collision["family_id"] == "shared-family"
        for collision in dsa["family_collisions"]
    )
    assert report["summary"]["family_collision_count"] == 1


def test_family_target_is_not_claimed_when_no_family_metadata_exists():
    rows = [_candidate("no-family", family=None)]

    report = align_question_candidates(rows)
    dsa = next(group for group in report["groups"] if group["group"] == "dsa")

    assert dsa["family_metadata_present"] is False
    assert dsa["independent_family_deficit"] == 0
    assert dsa["family_collisions"] == []


def test_duplicate_identity_is_blocked_instead_of_consuming_two_slots():
    rows = [_candidate("duplicate"), _candidate("duplicate", depth="D2")]

    report = align_question_candidates(rows)

    assert report["summary"]["allocatable"] == 0
    assert report["summary"]["blocked"] == 2
    assert all("duplicate_record_id" in row["issues"] for row in report["records"])


def test_group_excess_is_reported_without_rebalancing_or_synthetic_assignment():
    rows = [_candidate(f"formative-{index}", family=None) for index in range(1_501)]

    report = align_question_candidates(rows)
    dsa = next(group for group in report["groups"] if group["group"] == "dsa")

    assert dsa["actual"][FORMATIVE] == 1_501
    assert dsa["deficit"][FORMATIVE] == 0
    assert dsa["excess"][FORMATIVE] == 1
    assert report["summary"]["allocatable"] == 1_501


def test_alignment_does_not_mutate_candidate_payload():
    candidate = _candidate()
    before = deepcopy(candidate)

    align_question_candidates([candidate])

    assert candidate == before

def test_recovery_identity_is_distinct_from_source_identity_and_cannot_double_allocate():
    first = _candidate("wrapper-a")
    first["payload"]["id"] = "source-a"
    assert classify_candidate(first)["blocked"] is False
    second = deepcopy(first)
    second["candidate_id"] = "wrapper-b"
    report = align_question_candidates([first, second])
    assert report["summary"]["allocatable"] == 0
    assert all("duplicate_source_question_id" in row["issues"] for row in report["records"])


def test_private_family_requires_identity_and_cannot_overlap_guided_material_across_groups():
    guided = _candidate("guided", group="aptitude", family="shared")
    private = _candidate("private", group="DSA", purpose=PRIVATE_INDEPENDENT, family="shared")
    missing = _candidate("missing", purpose=PRIVATE_INDEPENDENT, family=None)
    report = align_question_candidates([guided, private, missing])
    assert report["summary"]["actual_totals"] == {FORMATIVE: 1, PRIVATE_INDEPENDENT: 0}
    by_id = {row["record_id"]: row for row in report["records"]}
    assert "formative_private_independent_overlap" in by_id["private"]["issues"]
    assert "private_independent_family_missing" in by_id["missing"]["issues"]

def test_duplicate_normalized_question_wording_cannot_fill_two_allocation_slots():
    first = _candidate("one")
    second = _candidate("two", purpose=PRIVATE_INDEPENDENT, family="different")
    first["payload"]["question"] = "Find the result of this fixture."
    second["payload"]["question"] = "  Find the RESULT of this fixture.  "
    report = align_question_candidates([first, second])
    assert report["summary"]["allocatable"] == 0
    assert all("duplicate_question_prompt" in row["issues"] for row in report["records"])
