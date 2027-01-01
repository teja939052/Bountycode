"""Explicit, versioned function-call contract for the existing isolated judge.

No signature inference, host execution, expected value embedded in executable
source, or model-generated tests. Each case invokes the function in a fresh
sandbox. Debug stdout is part of output and must not contaminate the result.
"""
from __future__ import annotations

import json
import keyword
import re

VERSION = "typed-function-v1"
TYPES = frozenset({"int32", "bool", "int32_array"})
LANGUAGES = frozenset({"python", "java", "c", "cpp"})
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")


def _value(kind, value):
    if kind == "int32":
        return type(value) is int and -(2**31) <= value < 2**31
    if kind == "bool":
        return type(value) is bool
    return (type(value) is list and len(value) <= 1024
            and all(_value("int32", item) for item in value))


def _canonical(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def prepare_function_cases(language, name, contract, cases):
    """Validate the entire suite before any execution, returning typed cases."""
    if (language not in LANGUAGES or not isinstance(name, str) or not NAME.fullmatch(name)
        or keyword.iskeyword(name) or name in {"main", "Main", "Solution"}
        or not isinstance(contract, dict) or set(contract) != {"version", "parameters", "returns"}
        or contract.get("version") != VERSION):
        raise ValueError("Unsupported function contract")
    parameters, returns = contract["parameters"], contract["returns"]
    if (not isinstance(parameters, list) or len(parameters) > 8
        or any(not isinstance(t, str) or t not in TYPES for t in parameters)
        or not isinstance(returns, str) or returns not in TYPES
        or (language == "c" and returns == "int32_array")):
        raise ValueError("Unsupported function types")
    if language == "c":
        # C arrays need an explicit following length parameter.
        for i, kind in enumerate(parameters):
            if kind == "int32_array" and parameters[i+1:i+2] != ["int32"]:
                raise ValueError("C array requires an adjacent int32 length")
    prepared = []
    for case in cases:
        args = case.get("args")
        expected = case.get("expected")
        if (not isinstance(args, list) or len(args) != len(parameters)
            or any(not _value(t, v) for t, v in zip(parameters, args))
            or not _value(returns, expected) or type(case.get("is_hidden", False)) is not bool):
            raise ValueError("Invalid typed function case")
        if language == "c" and any(t == "int32_array" and args[i+1] != len(args[i])
                                    for i, t in enumerate(parameters)):
            raise ValueError("C array length mismatch")
        prepared.append({"args": args, "input": _canonical(args), "expected": _canonical(expected),
                         **({"is_hidden": case["is_hidden"]} if "is_hidden" in case else {})})
    return parameters, returns, prepared


def _literal(kind, value, language):
    if kind == "bool":
        return repr(value) if language == "python" else ("true" if value else "false")
    if kind == "int32":
        return str(value) if value != -(2**31) or language in {"python", "java"} else "(-2147483647-1)"
    values = ",".join(_literal("int32", v, language) for v in value)
    if language == "python":
        return "[" + values + "]"
    if language == "java":
        return "new int[]{" + values + "}"
    if language == "cpp":
        return "{" + values + "}"
    return "{" + (values or "0") + "}"


def build_function_source(source, language, name, parameters, returns, args):
    """Construct a deterministic harness from already-validated typed values."""
    call = name + "(" + ",".join("bc_arg_" + str(i) for i in range(len(args))) + ")"
    if language == "python":
        declarations = "\n".join("    bc_arg_%d = %s" % (i, _literal(t,v,language))
                                 for i,(t,v) in enumerate(zip(parameters,args)))
        checks = {
            "int32": "type(bc_result) is int and -2147483648 <= bc_result < 2147483648",
            "bool": "type(bc_result) is bool",
            "int32_array": "type(bc_result) is list and len(bc_result) <= 1024 and all(type(x) is int and -2147483648 <= x < 2147483648 for x in bc_result)",
        }
        return source + "\n\nif __name__ == '__main__':\n    import json as bc_json\n" + declarations + "\n" + (
            "    bc_result = " + call + "\n    if " + checks[returns] + ":\n"
            "        print(bc_json.dumps(bc_result, separators=(',', ':')))\n"
            "    else:\n        print('INVALID_RETURN_TYPE')\n")
    if language == "java":
        types = {"int32": "int", "bool": "boolean", "int32_array": "int[]"}
        declarations = "".join(f"{types[t]} bc_arg_{i} = {_literal(t,v,language)};\n"
                               for i,(t,v) in enumerate(zip(parameters,args)))
        render = ("java.util.Arrays.toString(bc_result).replace(\" \",\"\")"
                  if returns == "int32_array" else "bc_result")
        signature = ",".join(types[t]+".class" for t in parameters)
        reflection = (f'if (Solution.class.getDeclaredMethod("{name}"'
                      + ("," + signature if signature else "")
                      + f').getReturnType() != {types[returns]}.class) {{ System.out.print("INVALID_RETURN_TYPE"); return; }}\n')
        return source + "\nclass Main { public static void main(String[] bc_argv) {\n" + declarations + (
            "try {\n" + reflection + "} catch (ReflectiveOperationException e) { System.out.print(\"INVALID_SIGNATURE\"); return; }\n" +
            f"{types[returns]} bc_result = Solution.{call};\nSystem.out.print({render});\n}} }}\n")
    types = {"int32":"int32_t", "bool":"bool", "int32_array":"std::vector<int32_t>"}
    prelude = "#include <stdint.h>\n#include <stdbool.h>\n#include <stdio.h>\n"
    if language == "cpp":
        prelude += "#include <vector>\n#include <iostream>\n#include <type_traits>\n"
    declarations = ""
    for i,(t,v) in enumerate(zip(parameters,args)):
        if language == "c" and t == "int32_array":
            declarations += f"int32_t bc_arg_{i}[] = {_literal(t,v,language)};\n"
        else:
            declarations += f"{types[t]} bc_arg_{i} = {_literal(t,v,language)};\n"
    if returns == "bool":
        render = 'printf("%s", bc_result ? "true" : "false");'
    elif returns == "int32":
        render = 'printf("%d", (int)bc_result);'
    else:
        render = ('std::cout << "["; for (size_t i=0; i<bc_result.size(); ++i) '
                  '{ if (i) std::cout << ","; std::cout << bc_result[i]; } std::cout << "]";')
    # Reject implicit numeric/boolean return conversions that could otherwise
    # award a pass for an incompatible signature.
    check = (f'static_assert(std::is_same_v<decltype({call}),{types[returns]}>, "Invalid return type");\n'
             if language == "cpp" else
             f'_Static_assert(_Generic(({call}), {types[returns]}:1, default:0), "Invalid return type");\n')
    return prelude + source + "\nint main(void) {\n" + declarations + check + (
        f"{types[returns]} bc_result = {call};\n{render}\nreturn 0;\n}}\n")
