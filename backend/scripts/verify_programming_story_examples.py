"""Verify the native programming story examples and transfer variants in a clean worktree.

Requires gcc, g++, Python, javac and java on PATH. No student code, database,
browser runtime, network, or publishing. Pseudocode is tested as a model.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1] / "app/data/intake/cresnel_v1/batch_003_programming_foundations.json"
TRANSFERS = {
    "c.structs.definition.01": ("82", "91"),
    "cpp.stl.map.01": ("m[1]=9", "m[3]=9"),
    "python.variables.types.01": ("x = 7", "x = 12"),
    "python.collections.lists.01": ("scores[1] = 9", "scores.append(9)"),
    "python.collections.dicts.01": ("stock['pen'] = 8", "stock['bag'] = 8"),
    "java.interfaces.01": ("return 4", "return 9"),
}


def execute(language, source):
    with tempfile.TemporaryDirectory(prefix="cresnel-fixture-") as tmp:
        directory = Path(tmp)
        if language in {"c", "cpp"}:
            path = directory / ("main." + language)
            path.write_text(source, encoding="utf-8")
            executable = directory / "fixture"
            subprocess.run(["gcc" if language == "c" else "g++",
                            "-std=c11" if language == "c" else "-std=c++17",
                            "-Wall", "-Wextra", "-Werror", str(path), "-o", str(executable)],
                           check=True, capture_output=True, timeout=30)
            command = [str(executable)]
        elif language == "python":
            path = directory / "main.py"
            path.write_text(source, encoding="utf-8")
            command = [sys.executable, str(path)]
        elif language == "java":
            path = directory / "Main.java"
            path.write_text(source, encoding="utf-8")
            subprocess.run(["javac", str(path)], check=True, capture_output=True, timeout=30)
            command = ["java", "-cp", str(directory), "Main"]
        else:
            raise ValueError("Unsupported native fixture language")
        return subprocess.check_output(command, text=True, timeout=5)


def main():
    lessons = json.loads(SOURCE.read_text(encoding="utf-8"))["lessons"]
    seen = set()
    count = 0
    for lesson in lessons:
        slug = lesson["base_lesson_id"]
        if slug not in TRANSFERS:
            if lesson["example"]["language"] != "pseudocode":
                raise ValueError("Missing native transfer fixture: " + slug)
            continue
        if slug in seen:
            raise ValueError("Duplicate lesson fixture: " + slug)
        seen.add(slug)
        example = lesson["example"]
        old, new = TRANSFERS[slug]
        if example["code"].count(old) != 1:
            raise ValueError("Transfer anchor changed: " + slug)
        cases = [(example["code"], example["expected_stdout"]),
                 (example["code"].replace(old, new), lesson["formative_transfer"]["stdout"])]
        for source, expected in cases:
            if execute(example["language"], source) != expected:
                raise AssertionError("Output mismatch: " + slug)
            count += 1
    if seen != set(TRANSFERS):
        raise ValueError("Missing lesson fixtures")
    print(f"{count}/{2 * len(TRANSFERS)} native story and transfer fixtures passed")


if __name__ == "__main__":
    main()
