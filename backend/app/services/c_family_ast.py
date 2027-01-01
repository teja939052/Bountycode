"""Bounded structural syntax analysis using pinned C/C++ tree-sitter grammars.

No preprocessor, file reads from source, compiler invocation, or learner execution.
A valid tree is not evidence that code compiles, type-checks, or runs.
"""
from threading import BoundedSemaphore

_GATE = BoundedSemaphore(2)
_KINDS = frozenset({
    "for_statement", "for_range_loop", "while_statement", "do_statement",
    "if_statement", "switch_statement", "function_definition", "class_specifier",
    "subscript_expression", "binary_expression", "update_expression", "assignment_expression",
})
_LOOP_KINDS = {"for_statement": "for", "for_range_loop": "for", "while_statement": "while", "do_statement": "while"}


def analyze_c_family(source, language, *, max_nodes=20_000):
    def unavailable(msg, capability="unavailable"):
        return {"ast_valid": False, "ast_nodes": [], "errors": [msg],
                "syntax_capability": capability}

    if language not in {"c", "cpp"}:
        return unavailable("Unsupported C-family syntax grammar.")
    try:
        from tree_sitter import Language, Parser
        import tree_sitter_c
        import tree_sitter_cpp
        data = source.encode("utf-8")
    except (ImportError, AttributeError, UnicodeError):
        return unavailable("C-family syntax parser unavailable.")
    if len(data) > 120_000:
        return unavailable("Source exceeds static analysis size.")
    if not _GATE.acquire(blocking=False):
        return unavailable("C-family syntax parser busy; retry.")
    try:
        grammar = tree_sitter_c if language == "c" else tree_sitter_cpp
        parser = Parser(Language(grammar.language()))
        # The pinned parser exposes an enforceable timeout even for bytes input.
        parser.timeout_micros = 300_000
        tree = parser.parse(data)
        root = tree.root_node
        if root.has_error:
            # Traverse only erroneous branches, with a bounded work budget.
            errors = []
            budget = max_nodes
            pending = [root]
            while pending and budget > 0 and len(errors) < 128:
                node = pending.pop()
                budget -= 1
                if node.is_error or node.is_missing:
                    errors.append({"kind": "syntax_error", "lineno": node.start_point.row + 1,
                                   "column": node.start_point.column + 1})
                    continue
                if node.child_count > budget:
                    break
                pending.extend(reversed([c for c in node.children if c.has_error or c.is_missing]))
            return {**unavailable("C-family syntax tree contains errors or incomplete constructs.", "syntax_tree"),
                    "syntax_errors": errors}
        pending = [root]
        count = 0
        findings = []
        while pending:
            node = pending.pop()
            count += 1
            if count > max_nodes:
                return unavailable("Source exceeds syntax node budget.")
            if node.type in _KINDS:
                if len(findings) >= 1024:
                    return unavailable("Source exceeds syntax finding budget.")
                finding = {"kind": node.type, "lineno": node.start_point.row + 1,
                           "column": node.start_point.column + 1}
                if node.type == "binary_expression":
                    operator = node.child_by_field_name("operator")
                    if operator and operator.type in {"<", "<=", ">", ">=", "==", "!="}:
                        finding["operator"] = operator.type
                findings.append(finding)
            # Includes and macro definitions are syntax only, never expanded.
            if len(pending) + node.named_child_count + count > max_nodes:
                return unavailable("Source exceeds syntax node budget.")
            pending.extend(reversed(node.named_children))
        kinds = {n["kind"] for n in findings}
        return {"ast_valid": True, "ast_nodes": findings, "errors": [],
                "syntax_capability": "syntax_tree",
                "patterns": {"has_for_loop": bool(kinds & {"for_statement","for_range_loop"}),
                             "has_while_loop": bool(kinds & {"while_statement","do_statement"}),
                             "has_if": "if_statement" in kinds, "has_switch": "switch_statement" in kinds,
                             "has_function": "function_definition" in kinds,
                             "has_class": "class_specifier" in kinds},
                "loops": [{"type": _LOOP_KINDS[n["kind"]], "lineno": n["lineno"]}
                          for n in findings if n["kind"] in _LOOP_KINDS],
                "conditionals": [{"lineno": n["lineno"]} for n in findings if n["kind"] == "if_statement"]}
    except (ValueError, TypeError, RuntimeError, RecursionError):
        return unavailable("C-family syntax parser failed or resource limit exceeded.")
    finally:
        _GATE.release()
