"""Regression coverage for canonical lesson packages on the student route."""

from app.content.lesson_package import Activity, activity_to_step


def test_unscored_java_visual_and_code_activities_mount_as_formative_widgets():
    memory = Activity(
        id="java.types_objects.01",
        intent="discover",
        widget_id="memory_layout",
        simulation_engine_id="java_reference_v1",
        scored=False,
        objective="Trace a copied value and an aliased reference.",
        parameters={
            "variables": [{"name": "count", "type": "int", "value": 2}],
            "objects": [{"id": "text1", "class": "String", "fields": {"value": "hi"}}],
            "references": {"word": "text1"},
        },
        allowed_actions=["alias_reference", "reassign_reference", "mutate_object", "reset", "complete"],
    )
    code = Activity(
        id="java.methods.01",
        intent="construct",
        widget_id="code_sandbox",
        scored=False,
        objective="Complete the Java method.",
        parameters={
            "starter_code": "class Main { static int twice(int n) { return n * 2; } }",
            "language": "java",
            "test_cases": [{"input": [3], "expected": 6}],
        },
        allowed_actions=["write_code", "run_tests"],
    )

    memory_step = activity_to_step(memory, 0)
    code_step = activity_to_step(code, 1)

    assert memory_step["step_type"] == "visual_lab"
    assert memory_step["widget_id"] == "memory_layout"
    assert memory_step["simulation_engine_id"] == "java_reference_v1"
    assert memory_step["scored"] is False
    assert code_step["step_type"] == "visual_lab"
    assert code_step["widget_id"] == "code_sandbox"
    assert code_step["language"] == "java"
    assert code_step["simulation_parameters"]["starter_code"].startswith("class Main")
    assert code_step["simulation_parameters"]["test_cases"][0]["expected"] == 6


def test_scored_package_activity_keeps_assessment_contract():
    activity = Activity(
        id="java.methods.assess.01",
        intent="retrieve",
        widget_id="decision_card",
        scored=True,
        assessment_ref="private.java.methods.01",
        objective="Independently retrieve the method call result.",
        parameters={"options": ["6", "9"], "language": "java"},
        allowed_actions=["select_option", "submit_answer"],
    )

    step = activity_to_step(activity, 0)

    assert step["step_type"] == "assessment"
    assert step["scored"] is True
    assert step["assessment_ref"] == "private.java.methods.01"
