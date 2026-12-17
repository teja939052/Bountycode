from app.services.source_analysis import inspect_source


def test_python_ast_is_static_and_does_not_run():
    result = inspect_source("x = 1\nraise RuntimeError('not executed')", "python")
    assert result["source"] == "static_ast"
    assert result["execution_verified"] is False
    assert all(not s["variables"] for s in result["steps"])


def test_native_landmarks_ignore_literals_comments_and_directives():
    code = '#include <stdio.h>\n/*\n# if while\n*/\nint main(){\n char *s="return if";\n // while\n if(1){return 0;}\n}'
    for language in ("c", "cpp"):
        result = inspect_source(code, language)
        assert result["source"] == "static_lexical"
        assert [(s["action"],s["line"]) for s in result["steps"] if s["action"] in ("if","return","while")] == [("if",8),("return",8)]
        assert all(not s["variables"] for s in result["steps"])


def test_java_landmarks_are_not_ast_or_runtime_values():
    result = inspect_source('class Main {\n int $if=0;\n void f(){for(int i=0;i<1;i++){} }\n}', "java")
    assert result["source"] == "static_lexical"
    assert [s["action"] for s in result["steps"]].count("if") == 0
    assert [s["action"] for s in result["steps"]].count("for") == 1
    assert result["execution_verified"] is False


def test_unsupported_lexical_constructs_fail_closed():
    for source in ('int main(){ /* missing', 'int main(){ "missing', 'auto s=R"(x)";', 'class X { \\u0061 }', 'class X { café; }'):
        assert inspect_source(source, "cpp")["success"] is False
    assert inspect_source("x", "javascript")["success"] is False
    assert inspect_source("{"*20001, "c")["success"] is False


def test_event_and_token_budget():
    result = inspect_source("{"*201, "c")
    assert result["truncated"] is True and len(result["steps"]) == 200
    assert inspect_source("{"*12001, "c")["success"] is False
