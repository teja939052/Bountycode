from app.services.prerequisite_graph import (
    SKILL_PREREQUISITES,
    aggregate_prerequisite_evidence,
    build_prerequisite_plan,
    validate_prerequisite_graph,
)


def _mastered(*skill_ids):
    return {
        skill_id: {"score": 90, "total_attempts": 5}
        for skill_id in skill_ids
    }


def test_prerequisite_graph_has_no_unknown_references_or_cycles():
    assert validate_prerequisite_graph() == []


def test_recursion_requires_functions_parameters_return_values_and_conditions():
    plan = build_prerequisite_plan("dsa.recursion")

    assert plan["status"] == "prerequisites_unassessed"
    assert plan["next_action"] == "diagnostic_assessment"
    assert {
        "coding.functions",
        "coding.parameters",
        "coding.return",
        "coding.conditions",
    }.issubset(set(plan["blockers"]))


def test_recursion_unlocks_only_after_all_prerequisites_have_repeated_evidence():
    plan = build_prerequisite_plan(
        "dsa.recursion",
        _mastered(
            "coding.variables",
            "coding.types",
            "coding.conditions",
            "coding.functions",
            "coding.parameters",
            "coding.return",
        ),
    )

    assert plan["status"] == "ready"
    assert plan["next_action"] == "teach_target"
    assert plan["blockers"] == []


def test_low_prerequisite_score_creates_a_repair_gate():
    evidence = _mastered(
        "coding.variables",
        "coding.types",
        "coding.conditions",
        "coding.parameters",
        "coding.return",
    )
    evidence["coding.functions"] = {"score": 42, "total_attempts": 4}

    plan = build_prerequisite_plan("dsa.recursion", evidence)

    assert plan["status"] == "prerequisite_gap"
    assert plan["next_action"] == "teach_and_reassess"
    assert "coding.functions" in plan["blockers"]


def test_one_lucky_answer_does_not_unlock_a_prerequisite():
    evidence = _mastered(
        "coding.variables",
        "coding.types",
        "coding.conditions",
        "coding.functions",
        "coding.return",
    )
    evidence["coding.parameters"] = {"score": 100, "total_attempts": 1}

    plan = build_prerequisite_plan("dsa.recursion", evidence)

    assert plan["status"] == "prerequisites_unassessed"
    assert "coding.parameters" in plan["blockers"]


def test_unknown_target_does_not_claim_it_is_ready():
    plan = build_prerequisite_plan("dsa.not_a_real_skill")

    assert plan["status"] == "unknown_skill"
    assert plan["next_action"] == "map_curriculum_skill"


def test_graph_validator_reports_unknown_prerequisites_and_cycles():
    invalid_graph = {
        "skill.a": {"prerequisites": ["skill.b"]},
        "skill.b": {"prerequisites": ["skill.a", "skill.missing"]},
    }

    errors = validate_prerequisite_graph(invalid_graph)

    assert any("unknown prerequisite skill.missing" in error for error in errors)
    assert any("dependency cycle" in error for error in errors)


def test_prerequisite_evidence_counts_distinct_questions_not_retries():
    evidence = aggregate_prerequisite_evidence([
        {"skill_id": "coding.functions", "question_id": "q-1", "score": 100},
        {"skill_id": "coding.functions", "question_id": "q-1", "score": 0},
        {"skill_id": "coding.functions", "question_id": "q-2", "score": 80},
        {"skill_id": "coding.functions", "question_id": "q-3", "score": 60},
    ])

    # Input is newest-first: q-1's latest result is retained, not counted twice.
    assert evidence["coding.functions"]["total_attempts"] == 3
    assert evidence["coding.functions"]["score"] == 80


def test_prerequisite_evidence_ignores_events_without_question_identity():
    evidence = aggregate_prerequisite_evidence([
        {"skill_id": "coding.functions", "score": 100},
        {"question_id": "q-1", "score": 100},
        {"skill_id": "", "question_id": "q-2", "score": 100},
    ])

    assert evidence == {}


def test_normalized_graph_has_only_canonical_nodes_and_edges():
    from app.services.skill_taxonomy import is_canonical, graph_skill_id
    assert all(is_canonical(k) for k in SKILL_PREREQUISITES)
    assert all(is_canonical(p) and p in SKILL_PREREQUISITES
               for v in SKILL_PREREQUISITES.values() for p in v["prerequisites"])
    assert graph_skill_id("dsa.dynamic_programming") == "dsa.dp"
    assert graph_skill_id("dsa.prefix_sums") == "dsa.prefix_sum"
    assert graph_skill_id("python.variables") == "python.variables"
    assert graph_skill_id("c.variables") == "c.variables"
    assert graph_skill_id("wrong.variables") is None


def test_duplicate_graph_definitions_preserve_dependencies():
    assert {"coding.conditions", "coding.functions"} <= set(SKILL_PREREQUISITES["dsa.recursion"]["prerequisites"])
    assert {"coding.arrays", "coding.loops", "coding.variables"} <= set(SKILL_PREREQUISITES["dsa.arrays"]["prerequisites"])
    assert {"dsa.arrays", "dsa.invariants", "dsa.recursion", "dsa.complexity"} <= set(SKILL_PREREQUISITES["dsa.dp"]["prerequisites"])


def test_level_without_independent_evidence_cannot_unlock_planner():
    from app.services.daily_planner import DailyPlanner
    planner = DailyPlanner()
    assert planner._mastery_levels([{"skill_id":"coding.variables","mastery_level":"level_5","distinct_questions":0}]) == {"coding.variables":0}
    assert planner._mastery_levels([{"skill_id":"coding.variables","mastery_level":"level_3","distinct_questions":6}]) == {"coding.variables":3}
