from app.services.program_machine import initialize, public_view, step


def literal(value):
    return {"kind": "literal", "value": value}


def variable(name):
    return {"kind": "variable", "name": name}


def binary(operator, left, right):
    return {"kind": "binary", "operator": operator, "left": left, "right": right}


def test_java_style_call_binds_parameters_and_removes_frame_on_return():
    program = [
        {"op": "assign", "variable": "value", "expression": literal(3)},
        {
            "op": "call",
            "function": "doubleValue",
            "target": 4,
            "arguments": {"number": variable("value")},
            "return_variable": "answer",
        },
        {"op": "print", "expression": variable("answer")},
        {"op": "halt"},
        {
            "op": "return",
            "expression": binary("*", variable("number"), literal(2)),
        },
    ]

    state = initialize(program)
    state = step(state)  # main assigns value
    state = step(state)  # call enters doubleValue
    entered = public_view(state)

    assert [frame["function"] for frame in entered["call_frames"]] == ["main", "doubleValue"]
    assert entered["call_frames"][-1]["params"] == {"number": 3}
    assert entered["event"]["kind"] == "method_entry"
    assert entered["event"]["function"] == "doubleValue"

    state = step(state)  # return removes the callee frame
    returned = public_view(state)

    assert [frame["function"] for frame in returned["call_frames"]] == ["main"]
    assert returned["variables"]["answer"] == 6
    assert returned["event"] == {
        "pc": 4,
        "op": "return",
        "changed": ["answer"],
        "kind": "method_return",
        "function": "doubleValue",
        "frame_id": "doubleValue:1",
        "return_value": 6,
        "frame_removed": True,
    }


def test_call_frame_public_view_does_not_expose_program_or_initial_state():
    state = initialize([
        {"op": "call", "function": "noop", "target": 1},
        {"op": "return"},
    ])
    view = public_view(state)

    assert "program" not in view
    assert "initial" not in view
    assert view["call_frames"][0]["function"] == "main"
