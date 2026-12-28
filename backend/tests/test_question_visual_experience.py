from app.services.question_visual_binding import bind_question_visualization
from app.services.question_visual_experience import build_question_visual_experience


def _candidate(domain: str, *, pattern: str = "", question: str = "Explain the core concept.", payload=None):
    return {
        "domain": domain,
        "pattern": pattern,
        "canonical_skill_id": f"{domain}.concept",
        "lesson_slug": f"{domain}-lesson",
        "mapping": {"domain": domain, "pattern": pattern},
        "payload": {"id": f"{domain}-1", "question": question, **(payload or {})},
    }


def test_each_placement_domain_gets_a_distinct_canonical_experience():
    candidates = [
        _candidate("aptitude"),
        _candidate("reasoning"),
        _candidate("sql"),
        _candidate("dbms"),
        _candidate("os"),
        _candidate("networking"),
        _candidate("verbal"),
        _candidate("behavioral"),
        _candidate("interview"),
        _candidate("pseudocode"),
        _candidate("computational_thinking"),
    ]

    experiences = [build_question_visual_experience(candidate) for candidate in candidates]

    assert all(experience is not None for experience in experiences)
    ids = [experience["experience_id"] for experience in experiences]
    assert len(ids) == len(set(ids))
    assert all(experience["status"] == "conceptual" for experience in experiences)
    assert all(experience["visualization_kind"] == "conceptual_model" for experience in experiences)
    assert all(experience["mode"] == "static" for experience in experiences)
    assert all(experience["provenance"]["execution_verified"] is False for experience in experiences)


def test_cs_fundamentals_selects_the_specific_system_model():
    dbms = build_question_visual_experience(
        _candidate("cs_fundamentals", question="What does read committed isolation prevent?")
    )
    os_model = build_question_visual_experience(
        _candidate("cs_fundamentals", question="How does round robin scheduling use a time quantum?")
    )
    networking = build_question_visual_experience(
        _candidate("cs_fundamentals", question="How does an IPv4 packet travel across a network?")
    )

    assert dbms["experience_id"] == "dbms.transaction_timeline"
    assert os_model["experience_id"] == "os.scheduler_timeline"
    assert networking["experience_id"] == "networking.packet_flow"
    assert len({dbms["experience_id"], os_model["experience_id"], networking["experience_id"]}) == 3


def test_legacy_aptitude_bucket_uses_visible_verbal_and_output_subjects():
    verbal = build_question_visual_experience(
        _candidate("aptitude", question="Choose the synonym of diligent.", payload={"topic": "Verbal General Practice"})
    )
    pseudo = build_question_visual_experience(
        _candidate("aptitude", question="Output prediction: what is the return value of this loop code snippet?", payload={"topic": "Programming Logic"})
    )

    assert verbal["experience_id"] == "verbal.vocabulary_story"
    assert pseudo["experience_id"] == "pseudocode.loop_story"
    assert verbal["concept_ref"] == "verbal.vocabulary"
    assert pseudo["concept_ref"] == "pseudocode.loops"


def test_legacy_coding_and_dsa_tags_resolve_to_visible_subject_grammars():
    sql = build_question_visual_experience(
        _candidate("dsa", pattern="invariant", question="Write a SQL query to find the second highest salary from the Employee table.")
    )
    loop = build_question_visual_experience(
        _candidate("dsa", pattern="invariant", question="Write a Python program to find the factorial of a number using a for loop.")
    )
    matrix = build_question_visual_experience(
        _candidate("coding", pattern="problem decomposition", question="Rotate Image")
    )

    assert sql["experience_id"] == "sql.query_story"
    assert loop["experience_id"] == "pseudocode.loop_story"
    assert matrix["experience_id"] == "dsa.matrix_story"


def test_existing_bound_engine_wins_over_conceptual_fallback():
    result = bind_question_visualization(
        _candidate(
            "dsa",
            pattern="arrays",
            question="Max Number of K-Sum Pairs",
            payload={"examples": [{"input": "nums = [1,2,3,4,5,6]\\nk = 7", "output": "3"}]},
        )
    )

    assert result["status"] == "available"
    assert result["canonical_topic"] == "dsa.two_pointers"
    assert result["provenance"]["execution_verified"] is True
    assert "experience_id" not in result


def test_conceptual_context_preserves_visible_input_and_schema_without_answers():
    result = build_question_visual_experience(
        _candidate(
            "sql",
            pattern="unregistered_join_variant",
            question="Which rows remain after this relational operation?",
            payload={
                "examples": [
                    {
                        "input": {"left_rows": [{"id": 1}], "right_rows": [{"id": 1}]},
                        "schema": {"left": ["id"], "right": ["id"]},
                        "output": [{"id": 1}],
                    }
                ],
                "correct_answer": "must not appear",
                "hidden_test_cases": [{"input": "private"}],
            },
        )
    )

    assert result["input_source"] == "visible_question_context"
    assert result["context"]["input"] == {"left_rows": [{"id": 1}], "right_rows": [{"id": 1}]}
    assert result["context"]["schema"] == {"left": ["id"], "right": ["id"]}
    assert "correct_answer" not in result["context"]
    assert "output" not in result["context"]
    assert "hidden_test_cases" not in result["context"]
    assert all("answer" not in step and "output" not in step for step in result["steps"])


def test_unmapped_domain_stays_fail_closed_instead_of_getting_a_generic_card():
    result = build_question_visual_experience(_candidate("unknown_domain"))

    assert result is None
