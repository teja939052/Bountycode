"""Run trusted repository-authored examples only, never student submissions.

From repo root: python backend/app/tools/verify_golden_examples.py
Requires local C17/C++17 compilers, Python and JDK. Runs isolated temporary
directories (not a security sandbox); no untrusted fixture input allowed.
A passing run proves only stdout/exit behavior for the given fixtures.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "docs/learning/golden/worked-examples-101-200.json"
EXTENSIONS = {".c", ".h", ".cpp", ".py", ".java"}


def run(command, cwd, stdin="", timeout=30):
    return subprocess.run(command, cwd=cwd, input=stdin, text=True,
                          capture_output=True, timeout=timeout, check=False)


def verify_case(case):
    with tempfile.TemporaryDirectory(prefix="golden-example-") as directory:
        root = Path(directory)
        files = case["files"]
        for name, source in files.items():
            if Path(name).name != name or Path(name).suffix not in EXTENSIONS:
                raise ValueError(f"invalid fixture filename: {name}")
            (root / name).write_text(source, encoding="utf-8")
        language = case["language"]
        entry = case["entry"]
        if entry not in files:
            raise ValueError("missing entry file")
        if language in ("c", "cpp"):
            suffix = ".c" if language == "c" else ".cpp"
            compiler = "gcc" if language == "c" else "g++"
            standard = "-std=c17" if language == "c" else "-std=c++17"
            compile_command = [compiler, standard, "-Wall", "-Wextra", "-pedantic-errors",
                               *sorted(n for n in files if n.endswith(suffix)), "-o", "program"]
            command = [str(root / "program")]
        elif language == "java":
            compile_command = ["javac", "-encoding", "UTF-8", *sorted(n for n in files if n.endswith(".java"))]
            command = ["java", "-cp", str(root), "Main"]
        elif language == "python":
            compile_command = None
            command = [sys.executable, "-I", entry]
        else:
            raise ValueError("unsupported language")
        if compile_command:
            result = run(compile_command, root)
            if result.returncode != 0:
                return False, "compile failed: " + result.stderr[-1500:]
        result = run(command, root, case["stdin"], timeout=5)
        passed = (result.returncode == case["expected_exit"]
                  and result.stdout == case["expected_stdout"]
                  and not result.stderr)
        return passed, "" if passed else (
            f"exit={result.returncode}; stdout={result.stdout!r}; stderr={result.stderr[-1000:]!r}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ordinal", type=int, action="append", help="Run specific ordinal(s)")
    args = parser.parse_args()
    data = json.loads(FIXTURES.read_text(encoding="utf-8"))
    cases = data["cases"]
    if data["schema"] != "bountycode/golden-executable-examples/v1" or [
        c["ordinal"] for c in cases
    ] != list(range(101, 201)):
        raise ValueError("fixture inventory mismatch")
    selected = [c for c in cases if not args.ordinal or c["ordinal"] in args.ordinal]
    if not selected or (args.ordinal and set(args.ordinal) != {c["ordinal"] for c in selected}):
        raise ValueError("unknown fixture ordinal")
    passed = 0
    for case in selected:
        try:
            ok, detail = verify_case(case)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            ok, detail = False, str(exc)
        print(f"{case['ordinal']} {case['language']} {'PASS' if ok else 'FAIL'} {detail}", flush=True)
        passed += int(ok)
    print(f"{passed}/{len(selected)} passed")
    return 0 if passed == len(selected) else 1


if __name__ == "__main__":
    sys.exit(main())
