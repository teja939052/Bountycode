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
