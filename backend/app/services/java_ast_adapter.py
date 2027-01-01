"""Bounded adapter to the JDK's real Java 17 syntax parser (not a runtime judge)."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import BoundedSemaphore

_LIMIT = 120_000
_GATE = BoundedSemaphore(2)
_HELPER = Path(__file__).with_name("java_ast") / "JavaSyntaxAst.java"
_KINDS = frozenset(("FOR_LOOP", "ENHANCED_FOR_LOOP", "WHILE_LOOP", "DO_WHILE_LOOP", "IF",
    "SWITCH", "SWITCH_EXPRESSION", "METHOD", "CLASS", "ARRAY_ACCESS", "NEW_ARRAY",
    "LESS_THAN", "LESS_THAN_EQUAL", "GREATER_THAN", "GREATER_THAN_EQUAL",
    "ASSIGNMENT", "POSTFIX_INCREMENT", "PREFIX_INCREMENT"))


def analyze_java_syntax(source):
    """Return static syntax findings only; absence of a JDK is not a syntax failure."""
    def unavailable(message):
        return {"ast_valid": False, "ast_nodes": [], "errors": [message], "syntax_capability": "unavailable"}

    if os.environ.get("BOUNTYCODE_JAVA_AST_ENABLED") != "1":
        return unavailable("Java AST parser is not enabled.")
    java = shutil.which("java")
    if not java or not _HELPER.is_file():
        return unavailable("Java AST parser is unavailable.")
    try:
        payload = source.encode("utf-8")
    except (AttributeError, UnicodeError):
        return unavailable("Invalid Java source encoding.")
    if len(payload) > _LIMIT:
        return unavailable("Java source exceeds static analysis size.")
    if not _GATE.acquire(blocking=False):
        return unavailable("Java AST parser is busy; retry later.")
    try:
        with tempfile.TemporaryDirectory(prefix="bountycode-java-ast-") as cwd:
            # Launch only the trusted helper. No submitted source file, shell,
            # annotation processing, inherited JVM options, or execution.
            completed = subprocess.run(
                [java, "-Xmx96m", "-XX:ActiveProcessorCount=1", str(_HELPER)],
                input=payload, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                cwd=cwd, env={"PATH": os.defpath, "LANG": "C.UTF-8"}, timeout=6,
                check=False,
            )
        if completed.returncode or len(completed.stdout) > 64_000:
            return unavailable("Java AST parser unavailable or resource budget exceeded.")
        lines = completed.stdout.decode("ascii").splitlines()
        if not lines:
            return unavailable("Java AST parser returned no result.")
        if lines[0] == "INVALID":
            errors = []
            locations = []
            for row in lines[1:]:
                tag, line, col = row.split("\t")
                if tag != "ERROR":
                    raise ValueError("invalid diagnostic")
                errors.append(f"Java syntax error at line {int(line)}, column {int(col)}")
                if int(line) > 0 and int(col) > 0:
                    locations.append({"kind": "syntax_error", "lineno": int(line), "column": int(col)})
            return {"ast_valid": False, "ast_nodes": [], "errors": errors or ["Java syntax error."],
                    "syntax_capability": "syntax_tree", "syntax_errors": locations[:128]}
        if lines[0] != "OK" or len(lines) > 1025:
            return unavailable("Java AST parser unavailable or resource budget exceeded.")
        nodes = []
        for row in lines[1:]:
            kind, line, col = row.split("\t")
            if kind not in _KINDS or int(line) < 1 or int(col) < 1:
                raise ValueError("invalid finding")
            nodes.append({"kind": kind, "lineno": int(line), "column": int(col)})
        nodes.sort(key=lambda n: (n["lineno"], n["column"], n["kind"]))
        return {"ast_valid": True, "ast_nodes": nodes, "errors": [], "syntax_capability": "syntax_tree"}
    except (OSError, subprocess.TimeoutExpired, UnicodeError, ValueError):
        return unavailable("Java AST parser unavailable or resource budget exceeded.")
    finally:
        _GATE.release()
