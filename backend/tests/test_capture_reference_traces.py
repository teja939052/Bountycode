"""Offline reference capture tests; no learner code or web endpoint."""
import pytest
from scripts.capture_reference_traces import capture_checked_in_reference, bounded_value


def test_trace_follows_runtime_branch_and_loop_not_lexical_order():
    source = "x = 0\nfor i in range(3):\n    x += i\nif x == 3:\n    print(x)\nelse:\n    print(99)\n"
    result = capture_checked_in_reference(source, "")
    assert result["status"] == "completed"
    assert result["stdout"] == "3\n"
    lines = [e for e in result["events"] if e["event"] == "line"]
    assert sum(e["line"] == 3 for e in lines) == 3
    assert not any(e["line"] == 7 for e in lines)
    assert any(e["line"] == 5 and e["locals"]["x"] == 3 for e in lines)
    assert any("AugAssign" in e["ast_nodes"] for e in lines)


def test_capture_bounded_and_nonserializable_objects_never_called():
    class Object:
        def __repr__(self):
            raise AssertionError("No custom repr")
    assert bounded_value(Object()) == "<unsupported value>"
    assert bounded_value(10**1000) == "<large integer>"
    assert len(bounded_value(list(range(1000)))) == 17
    result = capture_checked_in_reference("while True:\n    pass\n", "")
    assert result["status"] == "trace_limit"
    assert len(result["events"]) <= 180


def test_fixture_input_and_reference_error_are_distinguished():
    result = capture_checked_in_reference("x = int(input())\nprint(x * 2)\n", "6\n")
    assert result["status"] == "completed" and result["stdout"] == "12\n"
    result = capture_checked_in_reference("raise ValueError('bad fixture')", "")
    assert result["status"] == "reference_error:ValueError"
