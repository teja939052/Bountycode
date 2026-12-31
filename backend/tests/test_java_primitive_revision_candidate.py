"""Read-only checks on an unpublished review candidate, not release approval."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app.content.lesson_access import lesson_available
from app.content.lesson_release import lesson_digest


PATH = Path(__file__).resolve().parents[1] / "app/data/intake/review_candidates/java_primitive_types_v2_1.json"


def test_candidate_remains_unpublished_and_hash_bound():
    lesson = json.loads(PATH.read_text(encoding="utf-8"))
    assert lesson["trust_status"] == "UNVERIFIED"
    assert lesson["publication_status"] == "UNPUBLISHED"
    assert lesson["review_state"] == "unverified"
    assert not lesson_available(lesson, lesson["slug"])
    assert lesson_digest(lesson) == "e1e5e815f8e428b8bb821694b388d7f47b81eeb68b9d3fdaee4df0c7aa36aaa4"
    assert "addition" in lesson["interactive_practice"][0]["hints"][0]


@pytest.mark.skipif(not shutil.which("java"), reason="Java source launcher unavailable")
def test_both_authored_examples_match_local_java_source_launcher(tmp_path):
    lesson = json.loads(PATH.read_text(encoding="utf-8"))
    cases = lesson["worked_example"]["teaching_cases"]
    for case in cases:
        source = tmp_path / "Main.java"
        source.write_text(case["code"], encoding="utf-8")
        result = subprocess.run(["java", str(source)], capture_output=True, text=True, timeout=20, check=True)
        assert result.stdout == case["illustrative_output"]
