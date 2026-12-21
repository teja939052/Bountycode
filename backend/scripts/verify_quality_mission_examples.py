"""Execute only these exact, locally authored lesson fixtures.
Never run against user-supplied content. Pins must be re-reviewed after edits.
This checks native stdout, not browser parity or independent grades.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from app.content.cresnel_quality import QUALITY_IDS
from app.content.cresnel_review import ROOT, load_review

PINS = {
    "batch_001_java.json": "46000e85214ea9c26aedaad021ad7453d8cc575819e892acb3f51d0489d55829",
    "batch_002_golden_cross_domain.json": "af04a2d3f8d60a75b4481f1e661c67d5d52f4c0bc4d4cc2c117357eee16cd79c",
    "batch_004_dsa_patterns.json": "8eeeec58b25687708088f8cefb0ff37f61b499ff21091944f5cd3c98883754cd",
    "java_foundations_quality_01.json": "6a6a5d0dcb99776bf9b67dfed2300407803afec460f852acca45db46a8ce72c6",
    "dsa_patterns_quality_01.json": "f7fc65201021ddbcdf2bd250c91bc83b61e6716e1b78bd504c3a82c54980b59c",
}

def verify():
    for name, expected in PINS.items():
        raw = (ROOT / "data/intake/cresnel_v1" / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"Unreviewed change to pinned execution fixture: {name}")
    results = []
    conceptual = []
    for slug in QUALITY_IDS:
        story = load_review(slug)
        if not story or not story["review_only"]:
            raise ValueError(f"Cannot resolve review story: {slug}")
        if story["example"]["language"] == "conceptual" and story["example"]["code"] is None and story["transfer"]["code"] is None:
            conceptual.append(slug)
            continue
        for case_name in ("example", "transfer"):
            case = story[case_name]
            code, expected = case["code"], case["expected"]
            language = story["example"]["language"]
            trace = case["authored_trace"]
            if hashlib.sha256(code.encode()).hexdigest() != trace["source_sha256"]:
                raise ValueError(f"Trace source hash mismatch: {slug}:{case_name}")
            with TemporaryDirectory() as directory:
                if language == "java":
                    filename, prefix = "Main.java", ["java"]
                elif language == "python":
                    filename, prefix = "main.py", [sys.executable, "-I"]
                else:
                    raise ValueError("Unsupported fixture language")
                (Path(directory) / filename).write_text(code, encoding="utf-8")
                result = subprocess.run([*prefix, filename], cwd=directory, capture_output=True, check=True, timeout=30)
                stdout = result.stdout.decode().replace("\r\n", "\n")
                if stdout.rstrip("\n") != expected.rstrip("\n") or result.stderr:
                    raise ValueError(f"Unexpected output: {slug}:{case_name}: {stdout!r}")
                results.append({"lesson_id": slug, "case": case_name, "language": language,
                                "source_sha256": trace["source_sha256"], "status": "PASS"})
    return {"status":"PASS", "count":len(results), "scope":"native stdout only", "release_authorized":False,
            "cases":results, "non_executable_lessons": conceptual}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
