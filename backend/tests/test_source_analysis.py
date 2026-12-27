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


def test_native_syntax_nesting_and_quoted_control_words():
    from app.services.source_analysis import inspect_structure
    for lang, code in [
        ("c", 'int f(){\n const char *s="if";\n while(1){\n if(2) return 0;\n }\n}'),
        ("cpp", 'int f(){\n auto s="if";\n while(true){\n if(true) return 0;\n }\n}'),
        ("java", 'class Demo {int f(){\n String s="if";\n while(true){\n if(true) return 0;\n }\n}}')
    ]:
        result = inspect_structure(code, lang)
        assert result["source"] == "static_ast" and result["execution_verified"] is False
        assert all(not row["variables"] for row in result["steps"])
        branches = [s for s in result["steps"] if s["node_type"] == "if_statement"]
        assert len(branches) == 1 and branches[0]["line"] == 4
        assert branches[0]["source_structure"]["parent_line"] == 3
        assert branches[0]["source_structure"]["parent_kind"] == "while_statement"


def test_structure_limits_and_diagnostics():
    from app.services.source_analysis import inspect_structure
    for lang in ("java", "cpp", "c", "python"):
        assert not inspect_structure("\n"*500+"x", lang)["success"]
        assert not inspect_structure("x"*20001, lang)["success"]
    bad = inspect_structure("class A {\n int f() {return 2;} ", "java")
    assert not bad["success"] and bad["steps"] == [] and bad["diagnostic"]["line"] == 2
    assert not inspect_structure("int x; "*1200, "c")["success"]
    capped = inspect_structure("int f(){ " + "x++;"*220 + "}", "cpp")
    assert capped["truncated"] and len(capped["steps"]) == 200
