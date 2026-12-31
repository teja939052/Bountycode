"""
Code Trace Instrumentation — AST-level code instrumentation for real-time step capture.
Parses Python code and injects tracing hooks for offline instrumentation.
Runtime traces require verified isolated execution; never infer them from source.
"""
import ast
from typing import Dict, List, Any, Optional


TRACE_UNAVAILABLE_MESSAGE = (
    "Execution traces require a verified isolated runtime and are temporarily unavailable."
)


class CodeTracer(ast.NodeTransformer):
    """AST transformer that injects tracing calls into Python code."""

    def __init__(self):
        self.step_counter = 0
        self.traced_vars: set = set()
        self.source_map: Dict[int, str] = {}

    def _make_trace_call(self, line: int, var_names: list) -> ast.Expr:
        """Create: __trace__.append({'step': N, 'line': L, 'vars': {k: repr(v) ...}})"""
        # Build the dict comprehension for captured variables
        keys = [ast.Constant(value=name) for name in var_names]
        values = [ast.Name(id=name, ctx=ast.Load()) for name in var_names]
        dict_node = ast.Dict(keys=keys, values=values)

        # Build: repr(v) for each value to safely serialize
        repr_keys = [ast.Constant(value=name) for name in var_names]
        repr_values = [
            ast.Call(
                func=ast.Name(id='repr', ctx=ast.Load()),
                args=[ast.Name(id=name, ctx=ast.Load())],
                keywords=[],
            )
            for name in var_names
        ]
        repr_dict = ast.Dict(keys=repr_keys, values=repr_values)

        # __trace__.append({...})
        return ast.Expr(
            value=ast.Call(
                func=ast.Attribute(
                    value=ast.Name(id='__trace__', ctx=ast.Load()),
                    attr='append',
                    ctx=ast.Load(),
                ),
                args=[
                    ast.Dict(
                        keys=[
                            ast.Constant(value='step'),
                            ast.Constant(value='line'),
                            ast.Constant(value='vars'),
                        ],
                        values=[
                            ast.Constant(value=self.step_counter),
                            ast.Constant(value=line),
                            repr_dict,
                        ],
                    )
                ],
                keywords=[],
            )
        )

    def _collect_local_vars(self, node) -> list:
        """Extract variable names referenced on the right side of this assignment."""
        var_names = []
        for target in ast.walk(node):
            if isinstance(target, ast.Name):
                if target.id not in ('__trace__', 'print', 'len', 'range', 'repr', 'int', 'float', 'str', 'list', 'dict', 'set', 'True', 'False', 'None', 'self'):
                    var_names.append(target.id)
        return var_names[:10]  # Cap at 10 to avoid perf issues

    def visit_Assign(self, node: ast.Assign) -> Any:
        self.generic_visit(node)
        line = getattr(node, 'lineno', 0)
        var_names = self._collect_local_vars(node)
        if var_names:
            for v in var_names:
                self.traced_vars.add(v)
            self.step_counter += 1
            # Trace call AFTER assignment so variable is defined
            return [node, self._make_trace_call(line, var_names)]
        return node

    def visit_AugAssign(self, node: ast.AugAssign) -> Any:
        self.generic_visit(node)
        line = getattr(node, 'lineno', 0)
        if isinstance(node.target, ast.Name):
            name = node.target.id
            self.traced_vars.add(name)
            self.step_counter += 1
            return [
                node,
                self._make_trace_call(line, [name]),
            ]
        return node

    def visit_AnnAssign(self, node: ast.AnnAssign) -> Any:
        self.generic_visit(node)
        if node.target and isinstance(node.target, ast.Name):
            line = getattr(node, 'lineno', 0)
            name = node.target.id
            self.traced_vars.add(name)
            self.step_counter += 1
            return [
                node,
                self._make_trace_call(line, [name]),
            ]
        return node

    def visit_For(self, node: ast.For) -> Any:
        self.generic_visit(node)
        line = getattr(node, 'lineno', 0)
        # Capture loop variable(s)
        loop_vars = []
        if isinstance(node.target, ast.Name):
            loop_vars.append(node.target.id)
            self.traced_vars.add(node.target.id)
        elif isinstance(node.target, ast.Tuple):
            for elt in node.target.elts:
                if isinstance(elt, ast.Name):
                    loop_vars.append(elt.id)
                    self.traced_vars.add(elt.id)
        if loop_vars:
            self.step_counter += 1
            # Insert trace call as first statement inside the loop body
            trace_stmt = self._make_trace_call(line, loop_vars)
            node.body.insert(0, trace_stmt)
        return node

    def visit_While(self, node: ast.While) -> Any:
        self.generic_visit(node)
        return node

    def visit_If(self, node: ast.If) -> Any:
        self.generic_visit(node)
        return node

    def visit_Return(self, node: ast.Return) -> Any:
        self.generic_visit(node)
        self.step_counter += 1
        line = getattr(node, 'lineno', 0)
        if self.traced_vars:
            return [
                self._make_trace_call(line, list(self.traced_vars)[:8]),
                node,
            ]
        return node

    def visit_Expr(self, node: ast.Expr) -> Any:
        self.generic_visit(node)
        # Trace print() calls
        if isinstance(node.value, ast.Call):
            func = node.value.func
            if isinstance(func, ast.Name) and func.id == 'print':
                self.step_counter += 1
                line = getattr(node, 'lineno', 0)
                if self.traced_vars:
                    return [
                        self._make_trace_call(line, list(self.traced_vars)[:8]),
                        node,
                    ]
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Any:
        # Don't transform inner function defs
        self.generic_visit(node)
        return node

    def visit_ClassDef(self, node: ast.ClassDef) -> Any:
        self.generic_visit(node)
        return node


def instrument_python_code(code: str) -> str:
    """Parse Python code and inject tracing calls. Returns instrumented code."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code  # Return original if unparseable

    tracer = CodeTracer()
    new_tree = tracer.visit(tree)
    ast.fix_missing_locations(new_tree)

    # Prepend __trace__ = [] and append return __trace__
    pre = "__trace__ = []\n"
    post = "\n__trace__"

    instrumented = ast.unparse(new_tree)
    return pre + instrumented + post


def execute_with_trace(code: str, stdin: str = "", timeout: int = 5) -> Dict[str, Any]:
    """Fail closed: untrusted code must never execute in the FastAPI process.

    The previous implementation used exec() with unrestricted __builtins__,
    modified process-global sys.stdout/builtins.input, and ignored timeout.
    Callers must switch to a separate, non-privileged, network-isolated
    execution service before runtime traces can be enabled again.

    AST instrumentation (instrument_python_code) remains available offline,
    but is NOT a secure Python sandbox and must never be used to execute code.
    """
    return {
        "steps": [],
        "output": "",
        "error": TRACE_UNAVAILABLE_MESSAGE,
        "instrumented_code": "",
    }


def detect_algorithm_type(code: str, steps: list) -> str:
    """Detect what algorithm pattern the code implements."""
    code_lower = code.lower()

    # Check keywords in code
    if "sort" in code_lower or "sorted" in code_lower:
        if "merge" in code_lower:
            return "merge_sort"
        elif "quick" in code_lower or "partition" in code_lower:
            return "quick_sort"
        elif "bubble" in code_lower:
            return "bubble_sort"
        return "sorting"

    if "binary" in code_lower and ("search" in code_lower or "low" in code_lower or "high" in code_lower):
        return "binary_search"

    # Detect binary search from variable patterns (low/high/mid without "binary" keyword)
    has_low = "low" in code_lower
    has_high = "high" in code_lower
    has_mid = "mid" in code_lower
    if has_low and has_high and has_mid:
        return "binary_search"

    if "bfs" in code_lower or "queue" in code_lower or "deque" in code_lower:
        return "bfs"

    if "dfs" in code_lower or "stack" in code_lower or "recursion" in code_lower or "recursive" in code_lower:
        return "dfs"

    if "linkedlist" in code_lower or "linked_list" in code_lower or ("node" in code_lower and "next" in code_lower):
        if "reverse" in code_lower:
            return "linked_list_reverse"
        return "linked_list"

    if "tree" in code_lower or ("node" in code_lower and ("left" in code_lower or "right" in code_lower)):
        return "binary_tree"

    if "dp" in code_lower or "memo" in code_lower or "memoize" in code_lower:
        return "dynamic_programming"

    if "window" in code_lower or "sliding" in code_lower:
        return "sliding_window"

    if "hash" in code_lower or "dict" in code_lower or "map" in code_lower:
        return "two_sum"

    if "backtrack" in code_lower or "permut" in code_lower or "combin" in code_lower:
        return "backtracking"

    if "graph" in code_lower or "adjacent" in code_lower or "vertex" in code_lower or "vertices" in code_lower:
        return "graph_traversal"

    # Detect from step variable patterns
    if steps:
        var_keys = set()
        for step in steps:
            if isinstance(step, dict) and "vars" in step:
                var_keys.update(step.get("vars", {}).keys())

        if "low" in var_keys and "high" in var_keys and "mid" in var_keys:
            return "binary_search"
        if "queue" in var_keys or "visited" in var_keys:
            return "bfs"
        if "stack" in var_keys:
            return "dfs"
        if "prev" in var_keys and "curr" in var_keys:
            return "linked_list"
        if "dp" in var_keys or "memo" in var_keys:
            return "dynamic_programming"

    return "unknown"


# Runtime tracing is opt-in and only uses the existing network-disabled Docker
# sandbox. It is an advisory view of student-process instrumentation, not a
# trusted grading/diagnostic signal: submitted Python may tamper with its tracer.
from threading import BoundedSemaphore

_MAX_TRACE_STEPS = 128
_TRACE_GATE = BoundedSemaphore(2)


def build_python_trace_source(code, marker):
    """Generate a bounded Python line tracer; execution belongs to Docker."""
    return "bc_source = " + repr(code) + "\nbc_marker = " + repr(marker) + "\n" + r'''
import sys as bc_sys
import json as bc_json

bc_steps = []
bc_truncated = False

def bc_trace(frame, event, arg):
    global bc_truncated
    if frame.f_code.co_filename != "<bountycode-practice>":
        return None
    if event not in ("line", "return", "exception"):
        return bc_trace
    if len(bc_steps) >= 128:
        bc_truncated = True
        return None
    values = {}
    for key, value in frame.f_locals.items():
        if key.startswith("__") or len(key) > 64:
            continue
        if len(values) >= 8:
            break
        # Never invoke user-defined repr or traverse arbitrary objects.
        if type(value) is str:
            text = repr(value[:48])
        elif type(value) is int and value.bit_length() <= 128:
            text = str(value)
        elif type(value) in (bool, float, type(None)):
            text = str(value)
        elif type(value) in (tuple, list, dict, set):
            text = "<collection of " + str(len(value)) + " items>"
        else:
            continue
        values[key] = text[:80]
    bc_steps.append({"step": len(bc_steps)+1, "line": frame.f_lineno,
                     "action": event, "variables": values})
    return bc_trace

bc_exit = 0
try:
    bc_compiled = compile(bc_source, "<bountycode-practice>", "exec")
    bc_sys.settrace(bc_trace)
    exec(bc_compiled, {"__name__": "__main__", "__file__": "<bountycode-practice>"})
except BaseException:
    bc_exit = 1
finally:
    bc_sys.settrace(None)
    bc_sys.__stderr__.write("\n" + bc_marker + bc_json.dumps(
        {"steps": bc_steps, "truncated": bc_truncated},
        ensure_ascii=True, separators=(",", ":")) + "\n")
raise SystemExit(bc_exit)
'''


def parse_python_trace(stderr, marker, code):
    """Reject malformed/missing/oversized frames and never infer steps."""
    import json
    if not isinstance(stderr, str) or len(stderr) > 256 * 1024:
        return None
    frames = [line[len(marker):] for line in stderr.splitlines() if line.startswith(marker)]
    if len(frames) != 1:
        return None
    try:
        value = json.loads(frames[0])
        if not isinstance(value, dict) or set(value) != {"steps", "truncated"}:
            return None
        steps = value["steps"]
        if type(value["truncated"]) is not bool or not isinstance(steps, list) or not 0 < len(steps) <= _MAX_TRACE_STEPS:
            return None
        limit = len(code.splitlines())
        for index, step in enumerate(steps, 1):
            if (not isinstance(step, dict) or set(step) != {"step", "line", "action", "variables"}
                    or type(step["step"]) is not int or step["step"] != index
                    or type(step["line"]) is not int or not 1 <= step["line"] <= limit
                    or step["action"] not in ("line", "return", "exception")
                    or not isinstance(step["variables"], dict) or len(step["variables"]) > 8
                    or any(not isinstance(k, str) or len(k) > 64 or not isinstance(v, str) or len(v) > 80
                           for k, v in step["variables"].items())):
                return None
        return value
    except (ValueError, TypeError, RecursionError):
        return None


async def isolated_execution_trace(code, language, stdin=""):
    import os
    from uuid import uuid4
    from dataclasses import asdict
    from app.config import get_settings
    from app.services.compiler_result import execution_category
    from app.services.feature_flags import is_feature_enabled

    lang = (language or "").lower()
    unavailable = {"success": False, "source": "disabled", "language": lang,
                   "steps": [], "error": TRACE_UNAVAILABLE_MESSAGE}
    config = get_settings()
    if (lang != "python" or os.environ.get("BOUNTYCODE_PYTHON_TRACE_ENABLED") != "1"
            or not is_feature_enabled("compiler")
            or not config.DOCKER_SANDBOX_ENABLED or not config.DOCKER_SANDBOX_NETWORK_DISABLED
            or not config.DOCKER_SANDBOX_READ_ONLY_ROOTFS
            or not isinstance(code, str) or not 0 < len(code) <= 16000
            or not isinstance(stdin, str) or len(stdin) > 10000):
        return unavailable
    from app.services.docker_sandbox import get_docker_sandbox
    if not _TRACE_GATE.acquire(blocking=False):
        return {**unavailable, "error": "Trace capacity busy; please retry."}
    try:
        marker = "BOUNTYCODE_TRACE_" + uuid4().hex + ":"
        result = asdict(await get_docker_sandbox().execute(
            build_python_trace_source(code, marker), "python", stdin, 5))
        outcome = execution_category(result)
        if outcome not in {"success", "runtime_failure"}:
            return unavailable
        trace = parse_python_trace(result.get("stderr"), marker, code)
        if trace is None:
            return unavailable
        return {"success": True, "language": lang, "source": "docker_python_line_trace",
                "algorithm": "Python line execution", "steps": trace["steps"],
                "truncated": trace["truncated"], "output": result.get("stdout", ""),
                "execution_outcome": outcome, "trace_integrity": "student_process_untrusted",
                "scope": "formative_only", "mastery_eligible": False}
    except Exception:
        return unavailable
    finally:
        _TRACE_GATE.release()
