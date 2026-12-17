"""Bounded source inspection. Never execute, compile, import or transmit user code."""
import re
from app.services.static_code_analysis import analyze_python_structure, MAX_SOURCE, MAX_LINES, MAX_EVENTS

LANGUAGES = {"c", "cpp", "java", "python"}
# Lexical hints only, not an AST, control-flow graph or syntax validator.
TOKEN = re.compile(r'^[ \t]*#[^\n]*|//[^\n]*|/\*[\s\S]*?\*/|"(?:\\[^\n]|[^"\\\n])*"|\'(?:\\[^\n]|[^\'\\\n])*\'|[A-Za-z_$][A-Za-z_0-9$]*|\n|[^\s]', re.ASCII | re.MULTILINE)
KEYWORDS = {
    "if": "Conditional keyword; the actual branch depends on execution.",
    "else": "Alternative branch keyword.",
    "for": "Loop keyword; no iteration count has been measured.",
    "while": "Loop keyword; its condition has not been evaluated.",
    "do": "Loop keyword; inspect the surrounding statement.",
    "switch": "Selection keyword; no case has been evaluated.",
    "case": "Case label keyword.",
    "return": "Return keyword; no return value has been evaluated.",
    "break": "Break keyword; inspect its enclosing statement.",
    "continue": "Continue keyword; inspect its enclosing loop.",
    "class": "Class declaration keyword.",
    "struct": "Structure declaration keyword.",
    "try": "Exception handling keyword.",
    "catch": "Exception handler keyword.",
    "throw": "Throw keyword; no exception has been executed.",
    "new": "Allocation or construction keyword; no object has been created.",
}

def unavailable(language, message):
    return {"success": False, "source": "unavailable", "language": language,
            "execution_verified": False, "steps": [], "error": message}

def inspect_source(code, language):
    if not isinstance(language, str) or language not in LANGUAGES:
        return unavailable("", "Source inspection supports C, C++, Java and Python.")
    if not isinstance(code, str) or not code.strip() or len(code) > MAX_SOURCE or code.count("\n")+1 > MAX_LINES:
        return unavailable(language, "Enter source within the 20,000 character and 500 line inspection limits.")
    if language == "python":
        return analyze_python_structure(code)
    # Conservative subset: refuse constructs whose lexical transformations
    # cannot be represented by the lightweight scanner.
    if "\\u" in code or "\\U" in code or "\\\n" in code or "\\\r" in code or 'R"' in code or '"""' in code:
        return unavailable(language, "This source uses lexical constructs outside the supported inspection subset.")
    if not code.isascii() or "\r" in code.replace("\r\n", ""):
        return unavailable(language, "Non-ASCII or nonstandard line endings are outside this lexical inspection subset.")
    steps, line, count, truncated = [], 1, 0, False
    for match in TOKEN.finditer(code):
        token = match.group()
        count += 1
        if count > 12000:
            return unavailable(language, "Source exceeds the lexical token limit.")
        if token.lstrip().startswith("#") and language == "java":
            return unavailable(language, "Unexpected directive syntax in Java source.")
        if token in ('"', "'", "\\") or (token == "/" and code[match.start():match.start()+2] == "/*"):
            return unavailable(language, "A string, comment or escape could not be inspected safely.")
        if token in KEYWORDS or token in ("{", "}"):
            if len(steps) < MAX_EVENTS:
                steps.append({"step": len(steps)+1, "line": line, "action": token,
                              "explanation": KEYWORDS.get(token, "Source brace token; nesting and runtime scope are not established."),
                              "variables": {}})
            else:
                truncated = True
        line += token.count("\n")
    if not steps:
        return unavailable(language, "No supported source landmarks were found.")
    return {"success": True, "source": "static_lexical", "trace_kind": "static",
            "language": language, "execution_verified": False, "steps": steps,
            "truncated": truncated, "message": "Lexical landmarks only; not an AST or execution trace."}
