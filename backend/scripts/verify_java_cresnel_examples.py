"""Offline verification of the five fixed, authored Java Cresnel lesson examples.

Requires JDK 17+. Run from a trusted checkout, never against user uploads or
untrusted branches. The exact reviewed intake blob is pinned before execution.
This checks stdout only, not browser, pedagogy, independent assessment or release.
"""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

INTAKE = Path(__file__).resolve().parents[1] / "app/data/intake/cresnel_v1/batch_001_java.json"
EXPECTED_BLOB = "6af762a9c45752b6ca549dafc0c884a34a87e705"
IDS = ("java.jvm.architecture.01", "coding.variables.intro.01", "java.types_objects.01",
       "java.arrays.declaration.01", "java.methods.01")


def verify():
    raw = INTAKE.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != EXPECTED_BLOB:
        raise ValueError("Intake changed; review code and update exact blob pin first")
    lessons = json.loads(raw)["lessons"]
    if tuple(row["base_lesson_id"] for row in lessons) != IDS:
        raise ValueError("Unexpected lesson IDs")
    results = []
    for row in lessons:
        example, transfer = row["example"], row["formative_transfer"]
        if example["language"] != "java" or transfer["scored"] is not False:
            raise ValueError("Not an authored Java formative program")
        for name, code, expected in (
            ("example", example["code"], example["expected_stdout"]),
            ("transfer", transfer["code"], transfer["stdout"]),
        ):
            with TemporaryDirectory() as directory:
                (Path(directory) / "Main.java").write_text(code, encoding="utf-8")
                subprocess.run(["javac", "--release", "17", "Main.java"], cwd=directory,
                               capture_output=True, check=True, timeout=30)
                result = subprocess.run(["java", "-cp", directory, "Main"], cwd=directory,
                                        capture_output=True, check=True, timeout=10)
                if result.stdout.replace(b"\r\n", b"\n") != expected.encode("utf-8") or result.stderr:
                    raise ValueError(f"Unexpected program result: {row['base_lesson_id']}:{name}")
                results.append({"lesson_id": row["base_lesson_id"], "case": name,
                                "code_sha256": hashlib.sha256(code.encode()).hexdigest()})
    return {"status": "PASS", "source_blob": blob, "cases": results,
            "scope": "native Java 17 target stdout only", "release_authorized": False}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
