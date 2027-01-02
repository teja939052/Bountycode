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


# Describe syntax in source order. A branch in the tree carries no evidence
# about whether the student took it, or how often a loop ran.
_LANDMARKS = {
    "class_declaration": "A class groups data and methods.",
    "class_specifier": "A class groups data and methods.",
    "struct_specifier": "A structure groups related fields.",
    "function_definition": "The function body runs when called.",
    "method_declaration": "A method body runs when invoked.",
    "constructor_declaration": "A constructor initializes an instance.",
    "field_declaration": "A field belongs to the class or an instance.",
    "local_variable_declaration": "Find the variable and its initial value, if present.",
    "declaration": "A declaration introduces a name and its type.",
    "expression_statement": "Look for an assignment, a call or a change of state.",
    "if_statement": "The condition selects which branch runs.",
    "for_statement": "Follow initialization, condition, body and update in order.",
    "enhanced_for_statement": "Each iteration selects the next element.",
    "for_range_loop": "Each iteration selects the next element in the range.",
    "while_statement": "The condition is checked before the body.",
    "do_statement": "The body runs before the condition is checked.",
    "switch_statement": "The selector determines where control enters the switch.",
    "switch_expression": "The selector determines which case applies.",
    "break_statement": "Control exits the targeted loop, switch or labeled statement.",
    "continue_statement": "Control advances to the next loop iteration.",
    "return_statement": "Control returns to the caller.",
    "throw_statement": "Control transfers to exception handling.",
    "try_statement": "This block groups work with exception handling or cleanup.",
}


def inspect_structure(code, language):
    """Project the language grammar onto the same bounded statement view as Python."""
    from app.services.static_code_analysis import MAX_NODES
    if not isinstance(language, str) or language not in LANGUAGES:
        return unavailable("", "Choose C, C++, Java or Python.")
    if not isinstance(code, str) or not code.strip() or len(code) > MAX_SOURCE or code.count("\n") >= MAX_LINES:
        return unavailable(language, "Enter up to 20,000 characters and 500 lines.")
    if language == "python":
        return analyze_python_structure(code)
    if "\x00" in code or (language == "java" and "\\u" in code):
        return unavailable(language, "Source uses escapes or characters outside this inspection mode.")
    try:
        from tree_sitter import Language, Parser
        # Optional grammars are independent; a missing Java grammar must not
        # disable the installed C or C++ parser. Never imply execution.
        from importlib import import_module
        grammar = import_module({"c": "tree_sitter_c", "cpp": "tree_sitter_cpp", "java": "tree_sitter_java"}[language])
        parser = Parser(Language(grammar.language()))
        tree = parser.parse(code.encode("utf-8"))
    except (ImportError, ValueError, OverflowError, RuntimeError):
        return unavailable(language, "Source structure could not be parsed.")
    root = tree.root_node
    if root.descendant_count > MAX_NODES:
        return unavailable(language, "Source structure exceeds the node limit.")
    stack = [(root, None, 0, None)]
    steps = []
    truncated = False
    while stack:
        node, parent, depth, parent_id = stack.pop()
        line = node.start_point.row + 1
        if node.is_error or node.is_missing:
            result = unavailable(language, "The parser could not resolve this source.")
            result["diagnostic"] = {"kind": "syntax", "line": line, "column": node.start_point.column + 1 if code.isascii() else None,
                                    "message": "Check this line and the preceding delimiters. Compile to confirm."}
            return result
        if node.type in _LANDMARKS:
            if len(steps) < MAX_EVENTS:
                steps.append({"step": len(steps)+1, "line": line, "node_type": node.type,
                              "action": node.type.replace("_", " ").capitalize(),
                              "explanation": _LANDMARKS[node.type], "variables": {},
                              "source_structure": {"node_id": len(steps)+1, "parent_id": parent_id, "depth": depth, "end_line": node.end_point.row+1,
                                  "parent_line": parent.start_point.row+1 if parent else None,
                                  "parent_kind": parent.type if parent else None}})
                parent_id = len(steps)
            else:
                truncated = True
                parent_id = None
            parent, depth = node, depth + 1
        stack.extend((child, parent, depth, parent_id) for child in reversed(node.children))
    if root.has_error or not steps:
        return unavailable(language, "No supported statement structure could be resolved.")
    return {"success": True, "source": "static_ast", "trace_kind": "static",
            "language": language, "execution_verified": False, "steps": steps,
            "truncated": truncated, "message": "Static syntax structure in source order."}
