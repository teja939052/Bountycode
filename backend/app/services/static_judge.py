import ast
import os
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass


# ──────────────────────────────────────────────────────────────────
# Static Judge — AST + Pattern Analysis
# ──────────────────────────────────────────────────────────────────

class StaticJudge:
    """
    Analyzes student code WITHOUT execution.
    Detects: structure, patterns, suspicious constructs, complexity hints.
    """

    MAX_SOURCE_CHARS = 120_000
    MAX_AST_NODES = 20_000

    def __init__(self):
        self.patterns = {
            "has_while_loop": r"while\s+",
            "has_for_loop": r"for\s+",
            "has_if": r"if\s+",
            "has_function": r"def\s+\w+\s*\(",
            "has_class": r"class\s+\w+",
            "has_recursion": r"(?!)",  # no recursion claim from a call pattern
            "uses_slicing": r"\[::\]",
            "uses_builtin_sort": r"\.sort\(\)|\bsorted\(",
            "uses_reverse": r"\[::-1\]",
        }

    def analyze(self, code: str, language: str) -> Dict[str, Any]:
        """Return static analysis results."""
        result = {
            "language": language,
            "ast_valid": False,
            "ast_nodes": [],
            "patterns": {},
            "variables": [],
            "functions": [],
            "loops": [],
            "conditionals": [],
            "complexity_hint": None,
            "errors": [],
        }

        if not isinstance(code, str) or len(code) > self.MAX_SOURCE_CHARS:
            result["errors"].append("Source exceeds the supported static analysis size.")
            return result

        if language == "python":
            result.update(self._analyze_python(code))
        elif language == "javascript":
            result.update(self._analyze_javascript(code))
        elif language == "java" and os.environ.get("BOUNTYCODE_JAVA_AST_ENABLED") == "1":
            result.update(self._analyze_java_ast(code))
        elif language in ("cpp", "c"):
            from app.services.c_family_ast import analyze_c_family
            result.update(analyze_c_family(code, language, max_nodes=self.MAX_AST_NODES))
        elif language == "java":
            result.update(self._analyze_c_family(code, language))
        else:
            result["errors"].append(f"Unsupported language for static analysis: {language}")

        return result

    def _analyze_python(self, code: str) -> Dict[str, Any]:
        """Inspect actual syntax, without evaluating code, imports, or expressions."""
        out = {"ast_valid": False, "patterns": {}, "variables": [], "functions": [],
               "loops": [], "conditionals": [], "errors": [], "complexity_hint": None}
        try:
            tree = ast.parse(code)
            nodes = []
            for node in ast.walk(tree):
                if len(nodes) >= self.MAX_AST_NODES:
                    out["errors"].append("Source exceeds the supported AST node budget.")
                    return out
                nodes.append(node)
        except SyntaxError as exc:
            # Never echo the offending source text or treat a syntax error as a diagnosis.
            out["errors"].append(f"Syntax error at line {exc.lineno}")
            out["syntax_capability"] = "syntax_tree"
            out["syntax_errors"] = ([{"kind": "syntax_error", "lineno": exc.lineno,
                                       "column": exc.offset}]
                                    if exc.lineno and exc.offset and exc.offset > 0 else [])
            return out
        except (ValueError, RecursionError):
            out["errors"].append("Source could not be parsed within static analysis limits.")
            return out

        out["ast_valid"] = True
        # AST node positions are UTF-8 byte columns in CPython. No names,
        # literal values, or source text enter the compiler evidence.
        structural = (ast.For, ast.AsyncFor, ast.While, ast.If, ast.Subscript,
                      ast.Compare, ast.Assign, ast.AugAssign, ast.Call)
        out["ast_nodes"] = [
            {"kind": type(node).__name__, "lineno": node.lineno,
             "column": node.col_offset + 1}
            for node in nodes if isinstance(node, structural)
        ][:1024]
        out["syntax_capability"] = "syntax_tree"
        functions = [node for node in nodes if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        calls = [node.func for node in nodes if isinstance(node, ast.Call)]
        slices = [node for node in nodes if isinstance(node, ast.Slice)]
        # Identify only direct self-call syntax, never inferred runtime recursion.
        def has_self_call(function):
            pending = list(function.body)
            while pending:
                node = pending.pop()
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                    continue
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == function.name:
                    return True
                pending.extend(ast.iter_child_nodes(node))
            return False

        # These are syntactic observations only. Names may resolve differently at runtime.
        out["patterns"] = {
            "has_while_loop": any(isinstance(node, ast.While) for node in nodes),
            "has_for_loop": any(isinstance(node, (ast.For, ast.AsyncFor)) for node in nodes),
            "has_if": any(isinstance(node, ast.If) for node in nodes),
            "has_function": bool(functions),
            "has_class": any(isinstance(node, ast.ClassDef) for node in nodes),
            "has_recursion": any(has_self_call(function) for function in functions),
            "uses_slicing": bool(slices),
            "uses_builtin_sort": any(
                (isinstance(func, ast.Name) and func.id == "sorted") or
                (isinstance(func, ast.Attribute) and func.attr == "sort") for func in calls
            ),
            "uses_reverse": any(
                isinstance(node.step, ast.UnaryOp) and isinstance(node.step.op, ast.USub)
                and isinstance(node.step.operand, ast.Constant)
                and type(node.step.operand.value) is int and node.step.operand.value == 1
                for node in slices
            ),
        }
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                annotation = None
                if node.returns is not None:
                    try:
                        annotation = ast.unparse(node.returns)[:200]
                    except (ValueError, RecursionError):
                        pass
                out["functions"].append({
                    "name": node.name,
                    "args": [arg.arg for arg in node.args.args],
                    "returns": annotation,
                })
            elif isinstance(node, ast.While):
                out["loops"].append({"type": "while", "lineno": node.lineno})
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                out["loops"].append({"type": "for", "lineno": node.lineno})
            elif isinstance(node, ast.If):
                out["conditionals"].append({"lineno": node.lineno})
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                out["variables"].append(node.id)

        out["loops"].sort(key=lambda item: item["lineno"])
        out["conditionals"].sort(key=lambda item: item["lineno"])
        # Syntax alone cannot establish asymptotic complexity, execution order,
        # variable values or a learner's misconception. Leave complexity unknown.
        return out

    def _analyze_java_ast(self, code: str) -> Dict[str, Any]:
        from app.services.java_ast_adapter import analyze_java_syntax

        out = analyze_java_syntax(code)
        if not out["ast_valid"]:
            return out
        nodes = out["ast_nodes"]
        kinds = {node["kind"] for node in nodes}
        out["patterns"] = {
            "has_for_loop": bool(kinds & {"FOR_LOOP", "ENHANCED_FOR_LOOP"}),
            "has_while_loop": bool(kinds & {"WHILE_LOOP", "DO_WHILE_LOOP"}),
            "has_if": "IF" in kinds,
            "has_switch": bool(kinds & {"SWITCH", "SWITCH_EXPRESSION"}),
            "has_function": "METHOD" in kinds,
        }
        out["loops"] = [
            {"type": "for" if node["kind"] in {"FOR_LOOP", "ENHANCED_FOR_LOOP"} else "while",
             "lineno": node["lineno"]}
            for node in nodes if node["kind"] in {"FOR_LOOP", "ENHANCED_FOR_LOOP", "WHILE_LOOP", "DO_WHILE_LOOP"}
        ]
        out["conditionals"] = [{"lineno": node["lineno"]} for node in nodes if node["kind"] == "IF"]
        return out

    def _analyze_javascript(self, code: str) -> Dict[str, Any]:
        """Lightweight JS analysis using regex (no full parser)."""
        out = {"patterns": {}, "variables": [], "functions": [], "loops": [], "conditionals": []}

        # Simple patterns
        patterns = {
            "has_while_loop": r"while\s*\(",
            "has_for_loop": r"for\s*\(",
            "has_for_of": r"for\s+\(.*\bof\b",
            "has_if": r"if\s*\(",
            "has_function": r"function\s+\w+\s*\(",
            "has_arrow_function": r"=>\s*\{",
            "has_class": r"class\s+\w+",
            "uses_reverse": r"\.reverse\(\)",
            "uses_sort": r"\.sort\(",
        }

        for name, pattern in patterns.items():
            out["patterns"][name] = bool(re.search(pattern, code))

        # Extract function names
        func_matches = re.findall(r"function\s+(\w+)\s*\(", code)
        out["functions"] = func_matches

        # Variables (simplified)
        var_matches = re.findall(r"(?:let|const|var)\s+(\w+)", code)
        out["variables"] = var_matches

        out["ast_valid"] = False
        out["errors"] = ["No JavaScript AST parser configured; patterns are textual only."]
        return out

    def _analyze_c_family(self, code: str, language: str) -> Dict[str, Any]:
        """Lightweight C/C++/Java analysis using regex."""
        out = {"patterns": {}, "variables": [], "functions": [], "loops": [], "conditionals": []}

        patterns = {
            "has_while_loop": r"while\s*\(",
            "has_for_loop": r"for\s*\(",
            "has_if": r"if\s*\(",
            "has_switch": r"switch\s*\(",
            "has_function": r"\w+\s+\w+\s*\(",
            "uses_std_vector": r"std::vector",
            "uses_std_sort": r"std::sort",
            "uses_reverse_iterator": r"rbegin\(\)",
        }

        for name, pattern in patterns.items():
            out["patterns"][name] = bool(re.search(pattern, code))

        # Extract variables (very simplified)
        var_matches = re.findall(r"(?:int|long|float|double|string|String|vector)\s+(\w+)", code)
        out["variables"] = var_matches

        out["ast_valid"] = False
        out["errors"] = [f"No {language} AST parser configured; patterns are textual only."]
        return out

    def check_lock(self, code: str, lock_def: Dict[str, Any], language: str) -> Tuple[bool, str]:
        """
        Check if student code satisfies a specific lock.
        Returns (passed, feedback_message).
        """
        lock_type = lock_def.get("type")
        accepted = lock_def.get("accepted", [])
        rejected = lock_def.get("rejected", [])

        if lock_type == "code_expression":
            return self._check_code_expression(code, accepted, rejected, language)
        elif lock_type == "multiple_choice":
            return self._check_multiple_choice(code, accepted, rejected)
        elif lock_type == "concept_check":
            return self._check_concept_check(code, accepted, rejected, language)
        elif lock_type == "fill_the_lock":
            return self._check_fill_the_lock(code, accepted, rejected, language)
        elif lock_type == "fix_the_bug":
            return self._check_fix_the_bug(code, accepted, rejected, language)
        elif lock_type == "arrange":
            return self._check_arrange(code, accepted, rejected)
        elif lock_type == "prediction":
            return self._check_prediction(code, accepted, rejected)
        return (False, "Unknown lock type")

    def _check_code_expression(self, code: str, accepted: List[str], rejected: List[str], language: str) -> Tuple[bool, str]:
        """Check if code contains one of the accepted expressions."""
        # Normalize whitespace
        normalized = re.sub(r"\s+", " ", code.strip())

        for pattern in accepted:
            # Convert pattern to regex-friendly
            regex = re.escape(pattern).replace(r"\_\_\_", r".+?")  # Allow any expression in blanks
            if re.search(regex, normalized):
                return (True, f"✓ Expression matches: {pattern}")

        for bad in rejected:
            if re.search(re.escape(bad), normalized):
                return (False, f"✗ Detected incorrect pattern: {bad}")

        return (False, "Expected expression not found. Check the hint.")

    def _check_multiple_choice(self, code: str, accepted: List[str], rejected: List[str]) -> Tuple[bool, str]:
        """For multiple choice, code is the selected option letter."""
        if code.strip().upper() in [a.upper() for a in accepted]:
            return (True, "✓ Correct choice")
        return (False, "Incorrect choice. Think about the sorted property.")

    def _check_concept_check(self, code: str, accepted: List[str], rejected: List[str], language: str) -> Tuple[bool, str]:
        """Concept check - student explains in text."""
        normalized = code.strip().lower()
        for pattern in accepted:
            if pattern.lower() in normalized:
                return (True, "✓ Concept understood")
        return (False, "Keep thinking. The hint will guide you.")

    def _check_fill_the_lock(self, code: str, accepted: List[str], rejected: List[str], language: str) -> Tuple[bool, str]:
        """Fill-in-the-blank style."""
        return self._check_code_expression(code, accepted, rejected, language)

    def _check_fix_the_bug(self, code: str, accepted: List[str], rejected: List[str], language: str) -> Tuple[bool, str]:
        """Bug fix - detect if student identified the bug."""
        normalized = code.strip().lower()
        for bug in rejected:
            if bug.lower() in normalized:
                return (False, f"✗ You identified the bug but the fix is wrong. {bug}")
        for fix in accepted:
            if fix.lower() in normalized:
                return (True, "✓ Bug correctly identified and fixed!")
        return (False, "What's wrong with this code? Look at the boundary movement.")

    def _check_arrange(self, code: str, accepted: List[str], rejected: List[str]) -> Tuple[bool, str]:
        """Code arrangement - check if order matches."""
        # Student submits ordered list of statement IDs
        normalized = code.strip()
        for correct_order in accepted:
            if normalized == correct_order:
                return (True, "✓ Statements in correct order")
        return (False, "Order matters. Think about the algorithm flow.")

    def _check_prediction(self, code: str, accepted: List[str], rejected: List[str]) -> Tuple[bool, str]:
        """Prediction - student predicts output/state."""
        if code.strip() in accepted:
            return (True, "✓ Correct prediction!")
        return (False, "Your prediction doesn't match the expected behavior.")

async def StaticJudge_stub(user_id: str) -> dict:
    """Stub for StaticJudge."""
    return {"user_id": user_id}
