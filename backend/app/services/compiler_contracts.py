"""Strict contracts for released coding-question execution.

The canonical judge remains :class:`CodeExecutionEngine`.  This module only
normalizes the contract owned by a released question, validates its cases, and
builds a small language-specific adapter for function/class questions.  The
adapter deliberately uses stdin/stdout at the executor boundary because that
is the existing executor contract; it never treats a function contract as a
stdin/stdout problem when the function contract is malformed or unsupported.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Sequence


CONTRACT_VERSION = "compiler-contract-v1"
SUPPORTED_LANGUAGES = frozenset({"c", "cpp", "python", "java"})
SUPPORTED_KINDS = frozenset({"stdin_stdout", "function", "class"})
SUPPORTED_TYPES = frozenset({"int", "bool", "int[]"})
SUPPORTED_RECEIVERS = frozenset({"free", "solution", "static"})
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
MAX_ARGUMENTS = 12
MAX_ARRAY_LENGTH = 10_000
MAX_SAMPLE_BYTES = 50_000
MAX_CASES = 50
INT_MIN = -(2**31)
INT_MAX = 2**31 - 1


class CompilerContractError(ValueError):
    """A released contract or grading case cannot be executed safely."""

    code = "invalid_compiler_contract"


def normalize_language(language: str) -> str:
    if not isinstance(language, str):
        raise CompilerContractError("Language is required")
    aliases = {"c++": "cpp", "cxx": "cpp", "py": "python"}
    normalized = aliases.get(language.strip().lower(), language.strip().lower())
    if normalized not in SUPPORTED_LANGUAGES:
        raise CompilerContractError(
            "Compiler contracts support only C, C++, Python, and Java"
        )
    return normalized


def _identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise CompilerContractError(f"{field} must be a valid identifier")
    if value == "main":
        raise CompilerContractError("main cannot be a function-contract entrypoint")
    return value


def _parameter_types(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) > MAX_ARGUMENTS:
        raise CompilerContractError(
            f"parameters must be a list with at most {MAX_ARGUMENTS} entries"
        )
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or item not in SUPPORTED_TYPES:
            raise CompilerContractError(
                "parameters may contain only int, bool, and int[]"
            )
        result.append(item)
    return tuple(result)


def _return_type(value: Any) -> str:
    if not isinstance(value, str) or value not in SUPPORTED_TYPES:
        raise CompilerContractError("returns must be int, bool, or int[]")
    return value


@dataclass(frozen=True)
class ContractEntrypoint:
    name: str
    parameters: tuple[str, ...]
    returns: str
    receiver: str
    class_name: Optional[str] = None

    def as_dict(self) -> dict[str, Any]:
        value: dict[str, Any] = {
            "name": self.name,
            "parameters": list(self.parameters),
            "returns": self.returns,
            "receiver": self.receiver,
        }
        if self.class_name is not None:
            value["class_name"] = self.class_name
        return value


@dataclass(frozen=True)
class NormalizedCompilerContract:
    language: str
    kind: str
    entrypoint: Optional[ContractEntrypoint] = None

    @property
    def is_stdio(self) -> bool:
        return self.kind == "stdin_stdout"

    def as_dict(self) -> dict[str, Any]:
        return {
            "version": CONTRACT_VERSION,
            "language": self.language,
            "kind": self.kind,
            "entrypoint": self.entrypoint.as_dict()
            if self.entrypoint is not None
            else None,
        }


@dataclass(frozen=True)
class NormalizedTestCase:
    input: str
    expected: str
    is_hidden: bool

    def as_executor_case(self) -> dict[str, Any]:
        return {
            "input": self.input,
            "expected": self.expected,
            "is_hidden": self.is_hidden,
        }


@dataclass(frozen=True)
class PreparedExecution:
    contract: NormalizedCompilerContract
    source_code: str
    test_cases: tuple[NormalizedTestCase, ...]

    def executor_cases(self) -> list[dict[str, Any]]:
        return [case.as_executor_case() for case in self.test_cases]


def _contract_source(question: Mapping[str, Any]) -> tuple[Any, bool]:
    """Return the explicit contract and whether contract syntax was present."""
    explicit_keys = (
        "compiler_contract",
        "execution_contract",
        "contract",
        "function_contract",
        "class_contract",
    )
    candidates = [question[key] for key in explicit_keys if key in question]

    # Assessment drafts are allowed to carry an execution contract while they
    # are still drafts.  They are read-only input here; they are never copied
    # into the question store or promoted by this module.
    draft = question.get("assessment_draft")
    if isinstance(draft, Mapping):
        for key in explicit_keys:
            if key in draft:
                candidates.append(draft[key])
                break
        else:
            if any(
                key in draft
                for key in ("kind", "type", "mode", "function_name", "method_name", "class_name")
            ):
                candidates.append(draft)

    if len(candidates) > 1:
        first = candidates[0]
        if any(candidate != first for candidate in candidates[1:]):
            raise CompilerContractError("Conflicting compiler contracts")
    if candidates:
        return candidates[0], True

    legacy_keys = (
        "contract_type",
        "kind",
        "mode",
        "function_name",
        "function_params",
        "method_name",
        "class_name",
        "parameters",
        "parameter_types",
        "returns",
        "return_type",
        "receiver",
    )
    return question, any(key in question for key in legacy_keys)


def normalize_contract(
    question_or_contract: Mapping[str, Any], language: Optional[str] = None
) -> NormalizedCompilerContract:
    """Normalize a released question's compiler contract.

    Missing contract metadata is the only case that means stdin/stdout.  Any
    function/class signal is treated as an explicit contract and must be
    complete and supported; it can never silently fall back to stdin/stdout.
    """
    if not isinstance(question_or_contract, Mapping):
        raise CompilerContractError("Compiler contract must be an object")

    requested_language = normalize_language(language or question_or_contract.get("language"))
    raw, has_contract_signal = _contract_source(question_or_contract)
    if not has_contract_signal:
        return NormalizedCompilerContract(requested_language, "stdin_stdout")
    if not isinstance(raw, Mapping):
        raise CompilerContractError("Compiler contract must be an object")

    raw_language = raw.get("language")
    if raw_language is not None and normalize_language(raw_language) != requested_language:
        raise CompilerContractError("Compiler contract language does not match submission language")

    nested = raw
    for key in (
        "function_contract",
        "class_contract",
        "function",
        "class",
        "entrypoint",
        "method",
    ):
        if isinstance(raw.get(key), Mapping):
            nested = {**raw, **raw[key]}
            break

    kind_value = nested.get(
        "kind", nested.get("type", nested.get("mode", nested.get("contract_type")))
    )
    if kind_value is None:
        kind_value = "class" if nested.get("class_name") is not None else "function"
    if not isinstance(kind_value, str):
        raise CompilerContractError("Compiler contract kind is required")
    kind_aliases = {
        "stdin": "stdin_stdout",
        "stdio": "stdin_stdout",
        "stdin/stdout": "stdin_stdout",
        "stdin_stdout": "stdin_stdout",
        "function": "function",
        "free_function": "function",
        "class": "class",
        "method": "class",
    }
    kind = kind_aliases.get(kind_value.strip().lower())
    if kind not in SUPPORTED_KINDS:
        raise CompilerContractError("Unsupported compiler contract kind")
    if kind == "stdin_stdout":
        if raw is not question_or_contract and any(
            question_or_contract.get(key) is not None
            for key in (
                "function_name",
                "function_params",
                "method_name",
                "class_name",
                "parameters",
                "parameter_types",
                "returns",
                "return_type",
                "receiver",
            )
        ):
            raise CompilerContractError(
                "A function/class signal cannot be overridden by stdin/stdout"
            )
        if any(
            nested.get(key) is not None
            for key in (
                "name",
                "function_name",
                "function_params",
                "method_name",
                "class_name",
                "parameters",
                "parameter_types",
                "returns",
                "return_type",
                "receiver",
            )
        ):
            raise CompilerContractError(
                "stdin/stdout contracts cannot also define a function or class entrypoint"
            )
        return NormalizedCompilerContract(requested_language, kind)

    name = nested.get("name")
    if name is None:
        name = nested.get("function_name", nested.get("method_name"))
    entrypoint_name = _identifier(name, "entrypoint name")
    parameters = nested.get("parameters", nested.get("parameter_types"))
    if parameters is None:
        raise CompilerContractError("Function/class contracts require parameters")
    returns = nested.get("returns", nested.get("return_type"))
    if returns is None:
        raise CompilerContractError("Function/class contracts require returns")
    receiver = nested.get("receiver")
    if receiver is None:
        receiver = "solution" if requested_language == "java" or kind == "class" else "free"
    if not isinstance(receiver, str) or receiver not in SUPPORTED_RECEIVERS:
        raise CompilerContractError("Unsupported function/class receiver")
    class_name = nested.get("class_name")
    if kind == "class":
        class_name = _identifier(class_name, "class_name")
        if requested_language == "c":
            raise CompilerContractError("C does not support class contracts")
        if receiver == "free":
            raise CompilerContractError("Class contracts require a class receiver")
    elif class_name is not None:
        raise CompilerContractError("Function contracts cannot define class_name")

    if requested_language == "c" and (receiver != "free" or returns == "int[]"):
        raise CompilerContractError("C function contracts support only free int/bool functions")
    if requested_language == "python" and receiver not in {"free", "solution", "static"}:
        raise CompilerContractError("Unsupported Python function/class receiver")
    if requested_language == "java" and receiver not in {"solution", "static"}:
        raise CompilerContractError("Java contracts require a Solution class receiver")
    if kind == "function" and receiver != "free" and class_name is None:
        if requested_language == "java":
            class_name = "Solution"
        else:
            raise CompilerContractError(
                "Class receivers require an explicit class_name"
            )

    entrypoint = ContractEntrypoint(
        name=entrypoint_name,
        parameters=_parameter_types(parameters),
        returns=_return_type(returns),
        receiver=receiver,
        class_name=class_name,
    )
    return NormalizedCompilerContract(requested_language, kind, entrypoint)


def normalize_question_contract(
    question: Mapping[str, Any], language: Optional[str] = None
) -> NormalizedCompilerContract:
    return normalize_contract(question, language or question.get("language"))


# Explicit aliases keep the contract vocabulary discoverable for callers while
# retaining one implementation and one normalized representation.
normalize_compiler_contract = normalize_contract
CompilerContract = NormalizedCompilerContract


def _json_value(raw: str, field: str) -> Any:
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_SAMPLE_BYTES:
        raise CompilerContractError(f"{field} must be a bounded JSON string")
    try:
        return json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise CompilerContractError(f"{field} must contain valid JSON") from exc


def _valid_int(value: Any) -> bool:
    return type(value) is int and INT_MIN <= value <= INT_MAX


def _validate_value(value: Any, value_type: str, field: str) -> None:
    if value_type == "int":
        valid = _valid_int(value)
    elif value_type == "bool":
        valid = type(value) is bool
    else:
        valid = (
            isinstance(value, list)
            and len(value) <= MAX_ARRAY_LENGTH
            and all(_valid_int(item) for item in value)
        )
    if not valid:
        raise CompilerContractError(f"{field} does not match declared type {value_type}")


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _case_lists(question: Mapping[str, Any]) -> tuple[list[Any], list[Any]]:
    def choose(keys: tuple[str, ...]) -> str:
        present = [key for key in keys if key in question]
        if present and any(question[key] != question[present[0]] for key in present[1:]):
            raise CompilerContractError("Conflicting grading case aliases")
        return present[0] if present else keys[0]

    visible_key = choose(("visible_test_cases", "visible_testcases", "visible_cases"))
    hidden_key = choose(("hidden_test_cases", "hidden_testcases"))
    has_split = visible_key in question or hidden_key in question
    has_combined = "test_cases" in question
    if has_split and has_combined:
        raise CompilerContractError("Use either split or combined grading cases, not both")
    if has_combined:
        combined = question.get("test_cases")
        if not isinstance(combined, list):
            raise CompilerContractError("test_cases must be a list")
        visible: list[Any] = []
        hidden: list[Any] = []
        for case in combined:
            if not isinstance(case, Mapping) or type(case.get("is_hidden")) is not bool:
                raise CompilerContractError(
                    "Combined test cases require an explicit boolean is_hidden"
                )
            (hidden if case["is_hidden"] else visible).append(case)
        return visible, hidden
    visible = question.get(visible_key, [])
    hidden = question.get(hidden_key, [])
    if not isinstance(visible, list) or not isinstance(hidden, list):
        raise CompilerContractError("Visible and hidden grading cases must be lists")
    return visible, hidden


def _normalize_case(
    case: Any, *, is_hidden: bool, contract: NormalizedCompilerContract
) -> NormalizedTestCase:
    if not isinstance(case, Mapping):
        raise CompilerContractError("Every grading case must be an object")
    for visibility_key in ("is_hidden", "hidden"):
        if visibility_key in case and type(case[visibility_key]) is not bool:
            raise CompilerContractError("Case visibility must be a boolean")
        if visibility_key in case and case[visibility_key] is not is_hidden:
            raise CompilerContractError("Case visibility does not match its grading bucket")
    if "input" not in case:
        raise CompilerContractError("Every grading case requires input")
    if not isinstance(case["input"], str):
        raise CompilerContractError("Grading input must be a string")
    if "expected" in case and "expected_output" in case and case["expected"] != case["expected_output"]:
        raise CompilerContractError("Conflicting expected outputs")
    expected = case.get("expected", case.get("expected_output"))
    if not isinstance(expected, str):
        raise CompilerContractError("Every grading case requires a string expected output")
    if "output" in case and case["output"] != expected:
        raise CompilerContractError("Conflicting expected outputs")

    if contract.is_stdio:
        return NormalizedTestCase(case["input"], expected, is_hidden)

    entrypoint = contract.entrypoint
    assert entrypoint is not None
    arguments = _json_value(case["input"], "Function/class input")
    if not isinstance(arguments, list) or len(arguments) != len(entrypoint.parameters):
        raise CompilerContractError("Function/class input must match the parameter count")
    for index, (value, value_type) in enumerate(zip(arguments, entrypoint.parameters)):
        _validate_value(value, value_type, f"Function/class argument {index}")
    expected_value = _json_value(expected, "Function/class expected output")
    _validate_value(expected_value, entrypoint.returns, "Function/class expected output")
    return NormalizedTestCase(
        _canonical_json(arguments), _canonical_json(expected_value), is_hidden
    )


def normalize_test_cases(
    question: Mapping[str, Any], contract: NormalizedCompilerContract
) -> list[NormalizedTestCase]:
    visible, hidden = _case_lists(question)
    if len(visible) + len(hidden) == 0 or len(visible) + len(hidden) > MAX_CASES:
        raise CompilerContractError(f"Provide between 1 and {MAX_CASES} grading cases")
    if not hidden:
        raise CompilerContractError("At least one hidden grading case is required")
    normalized = [
        _normalize_case(case, is_hidden=False, contract=contract) for case in visible
    ] + [_normalize_case(case, is_hidden=True, contract=contract) for case in hidden]
    public_inputs = {case.input for case in normalized if not case.is_hidden}
    if any(case.input in public_inputs for case in normalized if case.is_hidden):
        raise CompilerContractError("Public and hidden grading inputs overlap")
    return normalized


def _reject_program_entrypoint(source_code: str, language: str) -> None:
    if re.search(r"\bmain\s*\(", source_code):
        raise CompilerContractError(
            "Function/class contracts cannot include a standalone program main"
        )
    if language == "python" and re.search(r"^\s*if\s+__name__\s*==", source_code, re.MULTILINE):
        raise CompilerContractError(
            "Function/class Python submissions cannot include a __main__ block"
        )


def _argument_lines(entrypoint: ContractEntrypoint, arguments: Sequence[Any]) -> list[str]:
    lines: list[str] = []
    for value, value_type in zip(arguments, entrypoint.parameters):
        if value_type == "int":
            lines.append(str(value))
        elif value_type == "bool":
            lines.append("1" if value else "0")
        else:
            lines.append(str(len(value)))
            lines.extend(str(item) for item in value)
    return lines


def _python_program(source_code: str, entrypoint: ContractEntrypoint) -> str:
    receiver = entrypoint.receiver
    if receiver == "free":
        invocation = f"{entrypoint.name}(*__bc_args)"
    elif receiver == "static":
        invocation = f"{entrypoint.class_name}.{entrypoint.name}(*__bc_args)"
    else:
        invocation = f"{entrypoint.class_name}().{entrypoint.name}(*__bc_args)"
    return (
        source_code
        + "\n\nimport json as __bc_json\n"
        + "import sys as __bc_sys\n"
        + "__bc_args = __bc_json.loads(__bc_sys.stdin.read())\n"
        + f"print(__bc_json.dumps({invocation}, separators=(',', ':')))\n"
    )


def _native_program(source_code: str, language: str, entrypoint: ContractEntrypoint) -> str:
    declarations: list[str] = []
    calls: list[str] = []
    cleanup: list[str] = []
    for index, value_type in enumerate(entrypoint.parameters):
        name = f"__bc_arg_{index}"
        raw = f"__bc_raw_{index}"
        length = f"__bc_len_{index}"
        loop = f"__bc_i_{index}"
        if value_type == "int[]":
            if language == "c":
                declarations.extend(
                    [
                        f"int {length}; if (scanf(\"%d\", &{length}) != 1 || {length} < 0 || {length} > {MAX_ARRAY_LENGTH}) return 2;",
                        f"int *{name} = malloc(sizeof(int) * (size_t)({length} ? {length} : 1)); if (!{name}) return 2;",
                        f"for (int {loop} = 0; {loop} < {length}; ++{loop}) if (scanf(\"%d\", &{name}[{loop}]) != 1) return 2;",
                    ]
                )
                calls.extend([name, length])
                cleanup.append(f"free({name});")
            else:
                declarations.extend(
                    [
                        f"int {length}; if (!(std::cin >> {length}) || {length} < 0 || {length} > {MAX_ARRAY_LENGTH}) return 2;",
                        f"std::vector<int> {name}(static_cast<std::size_t>({length}));",
                        f"for (int &__bc_item : {name}) if (!(std::cin >> __bc_item)) return 2;",
                    ]
                )
                calls.append(name)
        else:
            reader = (
                f"if (scanf(\"%d\", &{raw}) != 1) return 2;"
                if language == "c"
                else f"if (!(std::cin >> {raw})) return 2;"
            )
            declarations.append(f"int {raw}; {reader}")
            if value_type == "bool":
                declarations.append(f"if ({raw} != 0 && {raw} != 1) return 2; bool {name} = ({raw} != 0);")
            else:
                declarations.append(f"int {name} = {raw};")
            calls.append(name)

    call = f"{entrypoint.name}({', '.join(calls)})"
    if entrypoint.receiver == "solution":
        call = f"{entrypoint.class_name}().{call}"
    elif entrypoint.receiver == "static":
        call = f"{entrypoint.class_name}::{call}"

    if language == "c":
        output = (
            f'printf("%s\\n", ({call}) ? "true" : "false");'
            if entrypoint.returns == "bool"
            else f'printf("%d\\n", (int)({call}));'
        )
        return (
            "#include <stdio.h>\n#include <stdbool.h>\n#include <stdlib.h>\n"
            + source_code
            + "\nint main(void) {\n"
            + "\n".join(declarations)
            + "\n"
            + output
            + "\n"
            + "\n".join(cleanup)
            + "\nreturn 0;\n}\n"
        )

    if entrypoint.returns == "int[]":
        output = (
            f"auto __bc_result = {call}; std::cout << \"[\";"
            "for (std::size_t __bc_j = 0; __bc_j < __bc_result.size(); ++__bc_j) "
            "{ if (__bc_j) std::cout << \",\"; std::cout << __bc_result[__bc_j]; }"
            "std::cout << \"]\\n\";"
        )
    elif entrypoint.returns == "bool":
        output = f"std::cout << std::boolalpha << ({call}) << \"\\n\";"
    else:
        output = f"std::cout << ({call}) << \"\\n\";"
    return (
        "#include <iostream>\n#include <vector>\n#include <cstddef>\n"
        + source_code
        + "\nint main() {\n"
        + "\n".join(declarations)
        + "\n"
        + output
        + "\nreturn 0;\n}\n"
    )


def _java_program(source_code: str, entrypoint: ContractEntrypoint) -> str:
    class_name = entrypoint.class_name or "Solution"
    if re.search(r"\bpackage\s+", source_code) or re.search(r"\bclass\s+Main\b", source_code):
        raise CompilerContractError(
            "Java function/class submissions cannot define a package or Main class"
        )
    source_code = re.sub(
        rf"\bpublic\s+class\s+{re.escape(class_name)}\b",
        f"class {class_name}",
        source_code,
    )
    declarations: list[str] = []
    calls: list[str] = []
    for index, value_type in enumerate(entrypoint.parameters):
        name = f"__bc_arg_{index}"
        if value_type == "int[]":
            declarations.extend(
                [
                    f"int[] {name} = new int[__bc_int(__bc_in)];",
                    f"for (int __bc_i = 0; __bc_i < {name}.length; ++__bc_i) {name}[__bc_i] = __bc_int(__bc_in);",
                ]
            )
        elif value_type == "bool":
            declarations.append(
                f"boolean {name} = java.lang.Boolean.parseBoolean(__bc_in.readLine());"
            )
        else:
            declarations.append(f"int {name} = __bc_int(__bc_in);")
        calls.append(name)
    call = f"{entrypoint.name}({', '.join(calls)})"
    if entrypoint.receiver == "static":
        call = f"{class_name}.{call}"
    else:
        call = f"new {class_name}().{call}"
    if entrypoint.returns == "int[]":
        output = (
            f"int[] __bc_result = {call}; System.out.print(\"[\");"
            "for (int __bc_j = 0; __bc_j < __bc_result.length; ++__bc_j) "
            "{ if (__bc_j > 0) System.out.print(\",\"); System.out.print(__bc_result[__bc_j]); }"
            "System.out.println(\"]\");"
        )
    else:
        output = f"System.out.println({call});"
    return (
        source_code
        + "\npublic class Main {\n"
        + "private static int __bc_int(java.io.BufferedReader in) throws java.io.IOException { return Integer.parseInt(in.readLine()); }\n"
        + "public static void main(String[] args) throws java.io.IOException {\n"
        + "java.io.BufferedReader __bc_in = new java.io.BufferedReader(new java.io.InputStreamReader(System.in, java.nio.charset.StandardCharsets.UTF_8));\n"
        + "\n".join(declarations)
        + "\n"
        + output
        + "\n}\n}\n"
    )


def prepare_execution(
    source_code: str,
    contract: NormalizedCompilerContract,
    test_cases: Sequence[NormalizedTestCase],
) -> PreparedExecution:
    if not isinstance(source_code, str) or not source_code.strip():
        raise CompilerContractError("Code required")
    if len(source_code) > 120_000:
        raise CompilerContractError("Code exceeds the maximum allowed size")
    if contract.is_stdio:
        return PreparedExecution(contract, source_code, tuple(test_cases))
    assert contract.entrypoint is not None
    _reject_program_entrypoint(source_code, contract.language)
    if contract.language == "python":
        adapted_source = _python_program(source_code, contract.entrypoint)
    elif contract.language == "java":
        adapted_source = _java_program(source_code, contract.entrypoint)
    else:
        adapted_source = _native_program(source_code, contract.language, contract.entrypoint)

    adapted_cases: list[NormalizedTestCase] = []
    for case in test_cases:
        arguments = json.loads(case.input)
        if contract.language == "python":
            encoded_input = case.input
        else:
            encoded_input = "\n".join(_argument_lines(contract.entrypoint, arguments))
            if encoded_input:
                encoded_input += "\n"
        adapted_cases.append(
            NormalizedTestCase(encoded_input, case.expected, case.is_hidden)
        )
    return PreparedExecution(contract, adapted_source, tuple(adapted_cases))


def execution_state(raw_result: Mapping[str, Any]) -> str:
    explicit = str(
        raw_result.get(
            "execution_state", raw_result.get("state", raw_result.get("status", ""))
        )
        or ""
    ).lower()
    message = str(raw_result.get("error", "") or "").lower()
    if explicit in {"cancelled", "canceled"} or "cancelled" in message or "canceled" in message:
        return "cancelled"
    if explicit in {"timeout", "timed_out", "execution_timeout"} or "timeout" in message or "timed out" in message:
        return "timeout"
    for item in raw_result.get("results", raw_result.get("test_case_results", [])) or []:
        if isinstance(item, Mapping):
            error = str(item.get("error", "") or "").lower()
            if "cancelled" in error or "canceled" in error:
                return "cancelled"
            if "timeout" in error or "timed out" in error:
                return "timeout"
    return "completed" if raw_result.get("success") is True else "failed"


def safe_execution_result(
    raw_result: Mapping[str, Any],
    contract: NormalizedCompilerContract,
    cases: Sequence[NormalizedTestCase],
) -> dict[str, Any]:
    """Return persistence-safe evidence with all hidden values redacted."""
    raw_items = raw_result.get("results", raw_result.get("test_case_results", []))
    if not isinstance(raw_items, list):
        raw_items = []
    expected_total = len(cases)
    raw_passed_count = raw_result.get("passed_count")
    raw_total_count = raw_result.get("total_count")
    raw_score = raw_result.get("score")
    indices: list[int] = []
    trusted_passed_count: Optional[int] = None
    trusted_score: Optional[float] = None
    evidence_valid = (
        expected_total > 0
        and raw_result.get("success") is True
        and type(raw_total_count) is int
        and raw_total_count == expected_total
        and type(raw_passed_count) is int
        and 0 <= raw_passed_count <= expected_total
        and len(raw_items) == expected_total
    )
    if evidence_valid:
        for item in raw_items:
            if not isinstance(item, Mapping) or type(item.get("passed")) is not bool:
                evidence_valid = False
                break
            index = item.get("test_case_index")
            if type(index) is not int or not 1 <= index <= expected_total:
                evidence_valid = False
                break
            if "is_hidden" in item and item["is_hidden"] is not cases[index - 1].is_hidden:
                evidence_valid = False
                break
            indices.append(index)
        if evidence_valid and sorted(indices) == list(range(1, expected_total + 1)):
            trusted_passed_count = sum(item["passed"] is True for item in raw_items)
            trusted_score = round(trusted_passed_count / expected_total * 100, 1)
            evidence_valid = (
                type(raw_passed_count) is int
                and raw_passed_count == trusted_passed_count
                and type(raw_score) in (int, float)
                and math.isfinite(float(raw_score))
                and float(raw_score) == trusted_score
                and ("all_passed" not in raw_result
                     or raw_result["all_passed"] is (trusted_passed_count == expected_total))
            )
        else:
            evidence_valid = False

    # Never let a malformed executor payload become a zero-score completed
    # assessment.  The expected count comes from the released contract, not
    # from an executor response that may be truncated or spoofed.
    passed_count = trusted_passed_count if evidence_valid else 0
    total_count = expected_total
    state = execution_state(raw_result)
    if state == "completed" and not evidence_valid:
        state = "failed"
    public_results: list[dict[str, Any]] = []
    for position, item in enumerate(raw_items if evidence_valid else []):
        if not isinstance(item, Mapping):
            continue
        raw_index = item.get("test_case_index")
        if type(raw_index) is int:
            index = raw_index - 1
        else:
            index = position
        if index < 0 or index >= len(cases):
            continue
        case = cases[index]
        if case.is_hidden:
            continue
        actual = item.get("actual", "")
        if not isinstance(actual, str):
            actual = str(actual)
        public_results.append(
            {
                "test_case_index": index + 1,
                "passed": bool(item.get("passed")),
                "input": case.input,
                "expected": case.expected,
                "actual": actual,
                "error": item.get("error"),
                "execution_time": item.get("execution_time", 0),
            }
        )
    summary = (
        f"{passed_count}/{total_count} test cases passed"
        if evidence_valid
        else "Invalid grading evidence; assessment result was not accepted"
    )
    safe: dict[str, Any] = {
        "contract": contract.as_dict(),
        "execution_state": state,
        "grading_valid": evidence_valid,
        "all_passed": evidence_valid and state == "completed" and passed_count == total_count,
        "passed_count": passed_count,
        "total_count": total_count,
        "score": trusted_score if evidence_valid else 0.0,
        "summary": summary,
        "results": public_results,
    }
    return safe


def cancelled_execution_result(
    contract: NormalizedCompilerContract, cases: Sequence[NormalizedTestCase]
) -> dict[str, Any]:
    return {
        "contract": contract.as_dict(),
        "execution_state": "cancelled",
        "all_passed": False,
        "passed_count": 0,
        "total_count": len(cases),
        "score": 0.0,
        "summary": "Submission cancelled before grading completed",
        "results": [],
    }
