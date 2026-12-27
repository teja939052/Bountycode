from app.services.question_visual_binding import bind_question_visualization


def _candidate(*, pattern: str, question: str, examples=None, domain="coding"):
    return {
        "domain": domain,
        "pattern": pattern,
        "canonical_skill_id": f"{domain}.broad",
        "mapping": {"pattern": pattern},
        "payload": {"id": "q-1", "question": question, "examples": examples or []},
    }


def test_binds_two_pointer_trace_to_visible_example_input():
    result = bind_question_visualization(
        _candidate(
            pattern="arrays",
            question="Max Number of K-Sum Pairs",
            examples=[{"input": "nums = [1,2,3,4,5,6]\nk = 7", "output": "3"}],
        )
    )
    assert result["available"] is True
    assert result["canonical_topic"] == "dsa.two_pointers"
    assert result["request"]["input_data"] == {"array": [1, 2, 3, 4, 5, 6], "target": 7}
    assert result["provenance"]["execution_verified"] is True


def test_normalizes_explicit_math_units_from_visible_statement():
    result = bind_question_visualization(
        _candidate(
            pattern="interest",
            domain="aptitude",
            question="Simple interest on 2000 at 8% per annum for 2 years is?",
        )
    )
    assert result["available"] is True
    assert result["canonical_topic"] == "aptitude.interest"
    assert result["request"]["input_data"] == {"principal": 20, "rate": 8, "years": 2}


def test_does_not_use_engine_defaults_without_visible_input():
    result = bind_question_visualization(
        _candidate(pattern="binary_search", question="Explain binary search in general.", domain="dsa")
    )
    assert result["available"] is False
    assert "no_visible_inputs" in result["reason"]


def test_uses_exact_variant_engine_for_percentage_average_and_distance():
    percentage = bind_question_visualization(
        _candidate(pattern="percentages", domain="aptitude", question="What is 50% of 600?")
    )
    assert percentage["canonical_topic"] == "aptitude.percent_of"
    assert percentage["request"]["input_data"] == {"base": 600, "percent": 50}

    average = bind_question_visualization(
        _candidate(pattern="averages", domain="aptitude", question="What is the average of 10, 14, 18?")
    )
    assert average["canonical_topic"] == "aptitude.average_of"
    assert average["request"]["input_data"] == {"array": [10, 14, 18]}

    distance = bind_question_visualization(
        _candidate(pattern="speed_and_distance", domain="aptitude", question="A train travels at 120 km/h for 5 hours.")
    )
    assert distance["canonical_topic"] == "aptitude.distance"
    assert distance["request"]["input_data"] == {"speed": 120, "hours": 5}
