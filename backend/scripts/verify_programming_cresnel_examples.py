"""Native stdout verification for 12 fixed authored lessons; not a user-code runner.

Execute only in a trusted checkout with C17, C++17, Java 17+ and Python 3.
Source blobs are pinned before any code execution. No release authorization.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

DIRECTORY = Path(__file__).resolve().parents[1] / "app/data/intake/cresnel_v1"
PINS = {
    "batch_002_golden_cross_domain.json": "130a805d89bac995ec5fa659ccf32696f91f5d46",
    "batch_003_programming_foundations.json": "230da05fb982034d377dc676ca15ab49c7b432eb",
}
IDS = {
    "c.pointers.dereference.01", "c.loops.for.01", "cpp.references.intro.01",
    "cpp.stl.vector.01", "python.aliasing.mutation.01", "python.loops.for_range.01",
    "c.structs.definition.01", "cpp.stl.map.01", "python.variables.types.01",
    "python.collections.lists.01", "python.collections.dicts.01", "java.interfaces.01",
}


def cases():
    seen = set()
    for filename, pin in PINS.items():
        raw = (DIRECTORY / filename).read_bytes()
        digest = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if digest != pin:
            raise ValueError("Review changed source before updating the exact blob pin")
        for row in json.loads(raw)["lessons"]:
            slug = row["base_lesson_id"]
            if slug not in IDS:
                continue
            if slug in seen or row["formative_transfer"]["scored"] is not False:
                raise ValueError("Invalid formative identity")
            seen.add(slug)
            example = row["example"]
            transfer = row["formative_transfer"]
            yield slug, example["language"], "example", example["code"], example.get("expected_stdout", example.get("expected"))
            yield slug, example["language"], "transfer", transfer["code"], transfer.get("stdout", transfer.get("expected"))
    if seen != IDS:
        raise ValueError("Missing authored lesson")


def verify():
    # Materialize and validate all pins before executing any snippet.
    rows = list(cases())
    results = []
    for slug, language, kind, code, expected in rows:
        with TemporaryDirectory() as directory:
            path = Path(directory)
            filename = {"c": "main.c", "cpp": "main.cpp", "python": "main.py", "java": "Main.java"}[language]
            (path / filename).write_text(code, encoding="utf-8")
            compiler = {
                "c": ["gcc", "-std=c17", "-Wall", "-Wextra", "-Werror", filename, "-o", "main"],
                "cpp": ["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", filename, "-o", "main"],
                "java": ["javac", "--release", "17", filename],
            }.get(language)
            if compiler:
                subprocess.run(compiler, cwd=path, check=True, capture_output=True, timeout=30)
            cmd = {"python": [sys.executable, "-I", filename], "java": ["java", "-cp", directory, "Main"]}.get(language, [str(path / "main")])
            run = subprocess.run(cmd, cwd=path, check=True, capture_output=True, timeout=10)
            if run.stdout.replace(b"\r\n", b"\n") != expected.encode("utf-8") or run.stderr:
                raise ValueError(f"Unexpected native result: {slug}:{kind}")
            results.append({"lesson_id": slug, "case": kind, "language": language,
                            "code_sha256": hashlib.sha256(code.encode()).hexdigest()})
    return {"status": "PASS", "cases": results, "source_blobs": PINS,
            "scope": "native stdout only", "release_authorized": False}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
