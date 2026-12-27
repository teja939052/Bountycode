"""Bounded native evidence for the released question compiler contracts.

These tests deliberately run the host toolchains.  They do not replace a
runtime with a fake and they do not call the remote compiler service.  A
missing toolchain is an environment fact, so the affected case is skipped
with that fact in the pytest reason instead of being treated as a pass.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import pytest

from app.services.compiler_contracts import (
    normalize_contract,
    normalize_test_cases,
    prepare_execution,
)


@dataclass(frozen=True)
class NativeExecutionEvidence:
    """The observable result of one real native process invocation."""

    command: tuple[str, ...]
    execution_state: str
    returncode: int | None
    stdout: str
    stderr: str
    duration_ms: float
    timed_out: bool = False
    cancelled: bool = False


def _runtime_path(name: str) -> str | None:
    if name == "python":
        executable = Path(sys.executable)
        return str(executable) if executable.is_file() else None
    return shutil.which(name)


def _require_runtimes(*names: str) -> dict[str, str]:
    paths = {name: _runtime_path(name) for name in names}
    missing = [name for name, path in paths.items() if path is None]
    if missing:
        pytest.skip(
            "native runtime unavailable: "
            + ", ".join(missing)
            + " (not found on PATH)"
        )
    return {name: path for name, path in paths.items() if path is not None}


def _text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _run_native(
    command: Sequence[str],
    *,
    stdin: str = "",
    timeout_seconds: float = 5.0,
    cwd: Path | None = None,
) -> NativeExecutionEvidence:
    """Run a real process and preserve evidence for success, error, or timeout."""

    argv = tuple(str(item) for item in command)
    started = time.monotonic()
    try:
        completed = subprocess.run(
            argv,
            input=stdin,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
            cwd=str(cwd) if cwd is not None else None,
        )
    except subprocess.TimeoutExpired as exc:
        return NativeExecutionEvidence(
            command=argv,
            execution_state="timeout",
            returncode=None,
            stdout=_text(exc.stdout),
            stderr=_text(exc.stderr),
            duration_ms=round((time.monotonic() - started) * 1000, 1),
            timed_out=True,
        )

    return NativeExecutionEvidence(
        command=argv,
        execution_state="completed" if completed.returncode == 0 else "error",
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        duration_ms=round((time.monotonic() - started) * 1000, 1),
    )


def _cancel_native(
    command: Sequence[str], *, timeout_seconds: float = 2.0
) -> NativeExecutionEvidence:
    """Terminate a real process and preserve cancellation evidence."""

    argv = tuple(str(item) for item in command)
    started = time.monotonic()
    process = subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    process.terminate()
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        process.kill()
        stdout, stderr = process.communicate()
        stdout = _text(stdout) or _text(exc.stdout)
        stderr = _text(stderr) or _text(exc.stderr)

    return NativeExecutionEvidence(
        command=argv,
        execution_state="cancelled",
        returncode=process.returncode,
        stdout=_text(stdout),
        stderr=_text(stderr),
        duration_ms=round((time.monotonic() - started) * 1000, 1),
        cancelled=True,
    )


def _question(
    language: str,
    *,
    contract: Mapping[str, Any] | None = None,
    source: str,
    input_value: str,
    expected: str,
    hidden_input: str,
    hidden_expected: str,
) -> dict[str, Any]:
    question: dict[str, Any] = {
        "language": language,
        "format": "code",
        "visible_test_cases": [{"input": input_value, "expected": expected}],
        "hidden_test_cases": [
            {"input": hidden_input, "expected": hidden_expected}
        ],
        "source": source,
    }
    if contract is not None:
        question["execution_contract"] = dict(contract)
    return question


def _assert_output(
    evidence: NativeExecutionEvidence, expected: str, *, label: str
) -> None:
    assert evidence.execution_state == "completed", (
        f"{label} did not complete: returncode={evidence.returncode}, "
        f"stdout={evidence.stdout!r}, stderr={evidence.stderr!r}"
    )
    assert evidence.returncode == 0
    assert evidence.stdout.strip() == expected.strip()


def _execute_cases(
    language: str,
    source: str,
    inputs: Sequence[str],
    runtimes: Mapping[str, str],
) -> tuple[NativeExecutionEvidence | None, tuple[NativeExecutionEvidence, ...]]:
    """Compile once, then execute each case against the compiled artifact."""

    if language == "python":
        python = runtimes["python"]
        return None, tuple(
            _run_native([python, "-c", source], stdin=value) for value in inputs
        )

    with tempfile.TemporaryDirectory(prefix="bountycode-native-contract-") as raw_dir:
        directory = Path(raw_dir)
        if language == "c":
            source_path = directory / "main.c"
            binary_path = directory / ("program.exe" if os.name == "nt" else "program")
            compile_command = [
                runtimes["gcc"],
                source_path.name,
                "-std=c11",
                "-O0",
                "-o",
                str(binary_path),
            ]
        elif language == "cpp":
            source_path = directory / "main.cpp"
            binary_path = directory / ("program.exe" if os.name == "nt" else "program")
            compile_command = [
                runtimes["g++"],
                source_path.name,
                "-std=c++17",
                "-O0",
                "-o",
                str(binary_path),
            ]
        elif language == "java":
            source_path = directory / "Main.java"
            binary_path = directory / "Main"
            compile_command = [runtimes["javac"], source_path.name]
        else:  # pragma: no cover - contract normalization rejects this
            raise AssertionError(f"unsupported test language: {language}")

        source_path.write_text(source, encoding="utf-8")
        compile_evidence = _run_native(compile_command, cwd=directory)
        if compile_evidence.execution_state != "completed":
            return compile_evidence, ()

        if language == "java":
            run_command = [runtimes["java"], "-cp", str(directory), "Main"]
        else:
            run_command = [str(binary_path)]
        results = tuple(
            _run_native(run_command, stdin=value, cwd=directory) for value in inputs
        )
        return compile_evidence, results


FUNCTION_CLASS_CASES = (
    {
        "id": "c-free-function",
        "language": "c",
        "runtimes": ("gcc",),
        "contract": {
            "kind": "function",
            "name": "add",
            "parameters": ["int", "int"],
            "returns": "int",
        },
        "source": "int add(int left, int right) { return left + right; }\n",
    },
    {
        "id": "cpp-class-method",
        "language": "cpp",
        "runtimes": ("g++",),
        "contract": {
            "kind": "class",
            "class_name": "Solution",
            "name": "add",
            "parameters": ["int", "int"],
            "returns": "int",
        },
        "source": (
            "class Solution { public: int add(int left, int right) "
            "{ return left + right; } };\n"
        ),
    },
    {
        "id": "python-free-function",
        "language": "python",
        "runtimes": ("python",),
        "contract": {
            "kind": "function",
            "name": "add",
            "parameters": ["int", "int"],
            "returns": "int",
        },
        "source": "def add(left, right):\n    return left + right\n",
    },
    {
        "id": "java-class-method",
        "language": "java",
        "runtimes": ("javac", "java"),
        "contract": {
            "kind": "class",
            "class_name": "Solution",
            "name": "add",
            "parameters": ["int", "int"],
            "returns": "int",
        },
        "source": (
            "public class Solution { public int add(int left, int right) "
            "{ return left + right; } }\n"
        ),
    },
)


STDIO_CASES = (
    {
        "id": "c-stdin-stdout",
        "language": "c",
        "runtimes": ("gcc",),
        "source": (
            "#include <stdio.h>\n"
            "int main(void) { int left, right; "
            "if (scanf(\"%d %d\", &left, &right) != 2) return 2; "
            "printf(\"%d\\n\", left + right); return 0; }\n"
        ),
    },
    {
        "id": "cpp-stdin-stdout",
        "language": "cpp",
        "runtimes": ("g++",),
        "source": (
            "#include <iostream>\n"
            "int main() { int left, right; if (!(std::cin >> left >> right)) return 2; "
            "std::cout << left + right << \"\\n\"; return 0; }\n"
        ),
    },
    {
        "id": "python-stdin-stdout",
        "language": "python",
        "runtimes": ("python",),
        "source": (
            "import sys\n"
            "left, right = map(int, sys.stdin.read().split())\n"
            "print(left + right)\n"
        ),
    },
    {
        "id": "java-stdin-stdout",
        "language": "java",
        "runtimes": ("javac", "java"),
        "source": (
            "import java.util.Scanner;\n"
            "public class Main { public static void main(String[] args) { "
            "Scanner scanner = new Scanner(System.in); "
            "int left = scanner.nextInt(); int right = scanner.nextInt(); "
            "System.out.println(left + right); } }\n"
        ),
    },
)


@pytest.mark.parametrize(
    "case", FUNCTION_CLASS_CASES, ids=[case["id"] for case in FUNCTION_CLASS_CASES]
)
def test_real_function_and_class_contract_cases(case: Mapping[str, Any]) -> None:
    runtimes = _require_runtimes(*case["runtimes"])
    language = case["language"]
    question = _question(
        language,
        contract=case["contract"],
        source=case["source"],
        input_value="[2, 3]",
        expected="5",
        hidden_input="[10, -4]",
        hidden_expected="6",
    )

    contract = normalize_contract(question, language)
    assert contract.kind in {"function", "class"}
    cases = normalize_test_cases(question, contract)
    prepared = prepare_execution(case["source"], contract, cases)

    compile_evidence, executions = _execute_cases(
        language,
        prepared.source_code,
        [test_case.input for test_case in prepared.test_cases],
        runtimes,
    )
    if compile_evidence is not None:
        assert compile_evidence.execution_state == "completed", (
            f"{language} compile failed: {compile_evidence.stderr}"
        )
        assert compile_evidence.returncode == 0
    assert len(executions) == len(prepared.test_cases)
    for index, (evidence, test_case) in enumerate(zip(executions, cases), start=1):
        _assert_output(evidence, test_case.expected, label=f"{language} case {index}")


@pytest.mark.parametrize("case", STDIO_CASES, ids=[case["id"] for case in STDIO_CASES])
def test_real_stdin_stdout_contract_cases(case: Mapping[str, Any]) -> None:
    runtimes = _require_runtimes(*case["runtimes"])
    language = case["language"]
    question = _question(
        language,
        source=case["source"],
        input_value="2 3\n",
        expected="5",
        hidden_input="10 -4\n",
        hidden_expected="6",
    )

    contract = normalize_contract(question, language)
    assert contract.is_stdio
    cases = normalize_test_cases(question, contract)
    prepared = prepare_execution(case["source"], contract, cases)
    assert prepared.source_code == case["source"]

    compile_evidence, executions = _execute_cases(
        language,
        prepared.source_code,
        [test_case.input for test_case in prepared.test_cases],
        runtimes,
    )
    if compile_evidence is not None:
        assert compile_evidence.execution_state == "completed", (
            f"{language} compile failed: {compile_evidence.stderr}"
        )
        assert compile_evidence.returncode == 0
    assert len(executions) == len(cases)
    for index, (evidence, test_case) in enumerate(zip(executions, cases), start=1):
        _assert_output(evidence, test_case.expected, label=f"{language} case {index}")


def test_real_timeout_evidence_is_explicit() -> None:
    python = _require_runtimes("python")["python"]
    evidence = _run_native(
        [python, "-c", "while True: pass"], timeout_seconds=0.2
    )

    assert evidence.execution_state == "timeout"
    assert evidence.timed_out is True
    assert evidence.cancelled is False
    assert evidence.returncode is None
    assert evidence.duration_ms >= 150


def test_real_cancellation_evidence_is_explicit() -> None:
    python = _require_runtimes("python")["python"]
    evidence = _cancel_native(
        [python, "-c", "import time; time.sleep(30)"], timeout_seconds=2
    )

    assert evidence.execution_state == "cancelled"
    assert evidence.cancelled is True
    assert evidence.timed_out is False
    assert evidence.returncode is not None


def test_real_runtime_error_evidence_contains_stderr() -> None:
    python = _require_runtimes("python")["python"]
    evidence = _run_native(
        [
            python,
            "-c",
            "raise RuntimeError('native runtime error evidence')",
        ]
    )

    assert evidence.execution_state == "error"
    assert evidence.returncode not in (None, 0)
    assert "native runtime error evidence" in evidence.stderr


def test_real_gcc_compile_error_evidence_when_available() -> None:
    gcc = _require_runtimes("gcc")["gcc"]
    with tempfile.TemporaryDirectory(prefix="bountycode-native-compile-error-") as raw_dir:
        directory = Path(raw_dir)
        source = directory / "broken.c"
        source.write_text("int main(void) {\n", encoding="utf-8")
        evidence = _run_native(
            [gcc, source.name, "-std=c11", "-o", str(directory / "broken")],
            cwd=directory,
        )

    assert evidence.execution_state == "error"
    assert evidence.returncode not in (None, 0)
    assert evidence.stderr.strip()


def test_contract_case_type_is_exercised_by_real_subprocesses() -> None:
    """Keep the release matrix visibly tied to both contract families."""

    assert {case["contract"]["kind"] for case in FUNCTION_CLASS_CASES} == {
        "function",
        "class",
    }
    assert len(STDIO_CASES) == 4
    assert {case["language"] for case in STDIO_CASES} == {"c", "cpp", "python", "java"}
