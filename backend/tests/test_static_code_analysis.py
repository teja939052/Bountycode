from app.services.static_code_analysis import analyze_python_structure, MAX_SOURCE, MAX_EVENTS

def test_source_structure_never_executes(tmp_path):
    marker = tmp_path / "marker"
    code = "from pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('executed')\nwhile True:\n    pass"
    result = analyze_python_structure(code)
    assert result["source"] == "static_ast"
    assert result["execution_verified"] is False
    assert not marker.exists()
    assert [x["node_type"] for x in result["steps"]] == ["ImportFrom", "Expr", "While", "Pass"]
    assert all(not x["variables"] for x in result["steps"])
    assert "stdout" not in result and "output" not in result

def test_syntax_error_is_structured():
    result = analyze_python_structure("if True\n    pass")
    assert result["success"] is False
    assert result["diagnostic"]["kind"] == "syntax"
    assert result["diagnostic"]["line"] == 1

def test_limits_and_empty_source():
    for code in ("", "x=" + "1"*MAX_SOURCE, "x=1\n"*501, None):
        result = analyze_python_structure(code)
        assert not result["success"] and result["steps"] == []

def test_event_truncation_not_execution():
    result = analyze_python_structure("x=1\n"*(MAX_EVENTS+1))
    assert result["truncated"] is True
    assert len(result["steps"]) == MAX_EVENTS
    assert not result["execution_verified"]


def test_lexical_nesting_is_not_a_runtime_stack():
    code = "def f():\n    if True:\n        for x in []:\n            pass\n    return 1\nf()"
    result = analyze_python_structure(code)
    assert result["execution_verified"] is False
    expected = [
        (1, 0, 5, None, None),
        (2, 1, 4, 1, "FunctionDef"),
        (3, 2, 4, 2, "If"),
        (4, 3, 4, 3, "For"),
        (5, 1, 5, 1, "FunctionDef"),
        (6, 0, 6, None, None),
    ]
    assert [(s["line"], s["source_structure"]["depth"], s["source_structure"]["end_line"],
             s["source_structure"]["parent_line"], s["source_structure"]["parent_kind"])
            for s in result["steps"]] == expected
    assert all(s["variables"] == {} for s in result["steps"])


def test_handler_and_match_case_keep_nearest_statement_parent():
    result = analyze_python_structure("try:\n    pass\nexcept Exception:\n    pass\nmatch 1:\n    case 1:\n        pass")
    steps = result["steps"]
    assert [s["node_type"] for s in steps] == ["Try", "Pass", "Pass", "Match", "Pass"]
    assert [s["source_structure"]["parent_line"] for s in steps] == [None, 1, 1, None, 5]
