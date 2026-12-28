from app.services.question_visual_binding import bind_question_visualization
from app.services.question_visualization import build_visualization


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
    assert result["available"] is True
    assert result["status"] == "conceptual"
    assert result["experience_id"] == "dsa.binary_search_story"
    assert result["execution_trace_available"] is False
    assert any(reason.startswith("no_visible_inputs") for reason in result["provenance"]["fallback_reasons"])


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


def test_real_visible_climbing_stairs_candidate_binds_to_existing_dp_engine():
    result = bind_question_visualization(
        _candidate(
            pattern="dynamic_programming_1d",
            domain="dsa",
            question="Climbing Stairs Variant 1",
            examples=[{"input": "3", "output": "3"}],
        )
    )
    assert result["available"] is True
    assert result["canonical_topic"] == "dsa.dp.stairs"
    assert result["request"]["input_data"] == {"stairs": 3}
    assert result["provenance"]["execution_verified"] is True


def test_conceptual_lane_selects_pattern_specific_storyboards_without_inputs():
    cases = [
        ("two-pointers", "Find a pair in a sorted array.", "dsa.two_pointers_story"),
        ("Dynamic Programming 1D", "House robber recurrence.", "dsa.dynamic_programming_story"),
        ("Linked Lists", "Reverse a linked list.", "dsa.linked_list_story"),
        ("Graphs", "Run BFS from the source node.", "dsa.graph_story"),
        ("percentages", "A price increases by 20 percent.", "aptitude.percent_story"),
        ("Time & Work", "A and B complete a job together.", "aptitude.work_story"),
        ("SQL joins", "Join employees to departments.", "sql.join_story"),
        ("Operating System scheduling", "Compare round robin scheduling.", "os.scheduler_timeline"),
        ("networking", "Trace a TCP packet across a route.", "networking.packet_flow"),
    ]
    for pattern, question, expected in cases:
        result = bind_question_visualization(_candidate(pattern=pattern, question=question, domain=("aptitude" if pattern == "percentages" or "Work" in pattern else "sql" if pattern == "SQL joins" else "cs_fundamentals" if "Operating" in pattern or pattern == "networking" else "dsa")))
        assert result["available"] is True
        assert result["status"] == "conceptual"
        assert result["experience_id"] == expected
        assert len(result["steps"]) == 4
        assert all(step["state"] == "conceptual_model" for step in result["steps"])


def test_explicit_graph_and_tree_inputs_use_existing_traversal_engines():
    graph = bind_question_visualization(
        _candidate(
            pattern="bfs",
            domain="dsa",
            question="Breadth first traversal",
            examples=[{"input": {"graph": {"A": ["B"], "B": []}, "start": "A"}}],
        )
    )
    assert graph["available"] is True
    assert graph["canonical_topic"] == "dsa.graphs.bfs"
    assert graph["step_count"] > 1

    tree = bind_question_visualization(
        _candidate(
            pattern="tree_traversal",
            domain="dsa",
            question="Preorder traversal",
            examples=[{"input": "root = [8,3,10]\n", "output": "[8,3,10]"}],
        )
    )
    assert tree["available"] is True
    assert tree["canonical_topic"] == "dsa.trees.traversal"
    assert tree["provenance"]["execution_verified"] is True


def test_new_registered_patterns_execute_existing_ordered_frames():
    cases = [
        ("dsa.bitmask", {"mask": 5, "bit_index": 2}),
        ("aptitude.discount", {"base": 5, "rate": 20}),
        ("reasoning.clock", {"hour": 3}),
        ("sql.select.offset", {"rows": 8, "offset": 2, "limit": 3}),
        ("os.scheduling.round_robin", {"burst_1": 3, "burst_2": 4, "burst_3": 2, "quantum": 2}),
        ("networking.packet_segmentation", {"payload_bytes": 25, "max_payload": 8}),
    ]
    for pattern, input_data in cases:
        result = build_visualization({"pattern": pattern, "input_data": input_data}).model_dump()
        assert result["status"] == "ok"
        assert result["provenance"]["execution_verified"] is True
        assert result["provenance"]["runtime_state_inferred"] is False
        assert [step["step"] for step in result["steps"]] == list(range(1, len(result["steps"]) + 1))


def test_explicit_aptitude_statements_bind_without_defaulting_to_fake_inputs():
    profit = bind_question_visualization(
        _candidate(
            pattern="profit_and_loss",
            domain="aptitude",
            question="A shopkeeper buys an item for 300 and wants a 20% profit. What should the selling price be?",
        )
    )
    assert profit["available"] is True
    assert profit["request"]["input_data"] == {"base": 300, "rate": 20}
    assert profit["canonical_topic"] == "aptitude.profit_loss_amount"

    work = bind_question_visualization(
        _candidate(
            pattern="time_and_work",
            domain="aptitude",
            question="A does a job in 10 days, B in 10 days. Together, how many jobs in 10 days?",
        )
    )
    assert work["available"] is True
    assert work["request"]["input_data"] == {"days_a": 10, "days_b": 10}

    percentage = bind_question_visualization(
        _candidate(
            pattern="aptitude.percent_of",
            domain="aptitude",
            question="If 20% of a number is 50, what is 40% of the same number?",
        )
    )
    assert percentage["available"] is True
    assert percentage["request"]["input_data"] == {"base": 250, "percent": 40}


def test_percentage_change_uses_original_and_final_values():
    result = bind_question_visualization(
        _candidate(
            pattern="aptitude.percentages",
            domain="aptitude",
            question="A price rises from 100 to 110. What is the percentage increase?",
        )
    )
    assert result["available"] is True
    assert result["canonical_topic"] == "aptitude.percent_change"
    assert result["request"]["input_data"] == {"original": 100, "final": 110}


def test_bit_questions_bind_to_their_actual_operation():
    xor = bind_question_visualization(
        _candidate(
            pattern="bit-manipulation",
            domain="dsa",
            question="What is 3 ^ 24 in Python (integers, bitwise)?",
        )
    )
    assert xor["available"] is True
    assert xor["canonical_topic"] == "dsa.bitwise_xor"
    assert xor["request"]["input_data"] == {"left": 3, "right": 24}

    power = bind_question_visualization(
        _candidate(
            pattern="bit-tricks",
            domain="dsa",
            question="Return True if 163 is a power of two.",
        )
    )
    assert power["available"] is True
    assert power["canonical_topic"] == "dsa.power_of_two"
    assert power["request"]["input_data"] == {"n": 163}


def test_small_number_and_search_questions_use_specific_deterministic_traces():
    search = bind_question_visualization(
        _candidate(
            pattern="searching",
            domain="dsa",
            question="Given array [2, 9, 7, 1], return the index of 7 or -1 if absent.",
            examples=[{"input": "[[2, 9, 7, 1], 7]", "output": "2"}],
        )
    )
    assert search["available"] is True
    assert search["canonical_topic"] == "dsa.linear_search"
    assert search["request"]["input_data"] == {"array": [2, 9, 7, 1], "target": 7}

    prime = bind_question_visualization(
        _candidate(pattern="primality", domain="dsa", question="Return True if 291 is prime.")
    )
    assert prime["available"] is True
    assert prime["request"]["input_data"] == {"n": 291}

    palindrome = bind_question_visualization(
        _candidate(pattern="digits", domain="dsa", question="Return True if 1241 reads the same forwards and backwards.")
    )
    assert palindrome["available"] is True
    assert palindrome["canonical_topic"] == "dsa.number_palindrome"
    assert palindrome["request"]["input_data"] == {"n": 1241}

    fibonacci = bind_question_visualization(
        _candidate(
            pattern="1d-dp",
            domain="dsa",
            question="Sequence starts 0, 1; each term is the sum of the previous two. Return term 8 (0-indexed).",
            examples=[{"input": "[8, 0, 1]", "output": "21"}],
        )
    )
    assert fibonacci["available"] is True
    assert fibonacci["canonical_topic"] == "dsa.dp.fibonacci"
    assert fibonacci["request"]["input_data"] == {"n": 8}
