"""FORGE's supplemental curriculum: real registry, release boundary and execution."""
import json
from collections import Counter
from copy import deepcopy

import pytest

from app.content.curriculum.kinetic_intake import INTAKE, POST_LOCK_DRAFT_FILES, load_kinetic_intake
from app.content.curriculum.registry import get_lesson_dict
from app.content.curriculum.mission_rollout import MANIFESTS, checkpoint_groups, validate_rollout
from app.content.lesson_access import lesson_available, lesson_skill_id
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from tests.test_kinetic_language_examples import run_language_example

SOURCE = INTAKE / "forge_prd_v15_increment.json"
SUPPLEMENTAL = json.loads(SOURCE.read_text(encoding="utf-8"))
REVISED = (
    "kinetic.java.application.07.v2", "kinetic.c.009.v2", "kinetic.cpp.002.v2",
    "kinetic.python.010.v2", "kinetic.ct.specify.01.v2", "kinetic.pseudo.expressions.01.v2",
)
ROWS = load_kinetic_intake()
EXAMPLES = [
    (row["slug"], i, case["code"], case["illustrative_output"])
    for row in [ROWS[slug] for slug in REVISED] + SUPPLEMENTAL
    for i, case in enumerate(row["worked_example"].get("teaching_cases", []))
]

def test_supplemental_registry_and_locked_plan():
    assert SOURCE in POST_LOCK_DRAFT_FILES
    assert len(SUPPLEMENTAL) == len({r["slug"] for r in SUPPLEMENTAL}) == 8
    assert Counter(r["domain"] for r in SUPPLEMENTAL) == {
        "ct": 2, "pseudocode": 2, "c": 1, "cpp": 1, "python": 1, "java": 1,
    }
    plan = json.loads((INTAKE / "kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    assert plan["lock"]["target_learning_units"] == 2050
    assert plan["progress"]["combined_intake_drafts"] == len(ROWS) == 2394
    assert plan["progress"]["forge_prd_v15_supplemental_drafts"] == len(SUPPLEMENTAL)
    extension = plan["forge_prd_v15_increment"]
    assert extension["source"] == SOURCE.name
    assert extension["lesson_ids"] == [r["slug"] for r in SUPPLEMENTAL]
    assert extension["checkpoint_status"] == "NOT_GROUPED_SUPPLEMENTAL"
    locked_checkpoint_ids = {slug for group in checkpoint_groups().values() for slug in group}
    assert len(locked_checkpoint_ids) == 2000
    assert not locked_checkpoint_ids & {r["slug"] for r in SUPPLEMENTAL}
    for row in SUPPLEMENTAL:
        assert ROWS[row["slug"]] == row
    for slug in [r["slug"] for r in SUPPLEMENTAL] + list(REVISED):
        row = get_lesson_dict(slug)
        assert row is not None
        assert lesson_skill_id(row) == ROWS[slug]["skill_id"]
        assert not lesson_available(row, slug, preview=False)
        assert lesson_available(row, slug, preview=True)
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        assert public["mode"] == "formative" and public["xp_reward"] == 0
        assert all("correct_index" not in step for step in public["steps"])
        for q in public["assessment"]["questions"]:
            assert not {"correct_index", "explanation", "hints"} & q.keys()

def test_checkpoint_pins_remain_fail_closed():
    manifests = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in MANIFESTS.items()}
    assert len(validate_rollout(ROWS, manifests)) == 400
    mutated = deepcopy(ROWS)
    mutated["kinetic.c.009.v2"]["title"] += " (unreviewed change)"
    with pytest.raises(ValueError, match="Stale or invalid checkpoint source"):
        validate_rollout(mutated, manifests)

@pytest.mark.parametrize("slug,index,code,expected", EXAMPLES,
                         ids=[f"{s}-case{i}" for s, i, _, _ in EXAMPLES])
def test_revised_and_supplemental_public_examples(slug, index, code, expected, tmp_path):
    row = ROWS[slug]
    example = row["worked_example"]
    run_language_example(row["language"], example["compile_standard"], code, expected,
                         tmp_path, example.get("stdin", ""))

@pytest.mark.parametrize("stdin,expected", [
    ("3\nAda Rao\n", "[Ada Rao]\n"), ("0\n\n", "[]\n"),
    ("7\r\nNorth Hall\r\n", "[North Hall]\n"),
])
def test_scanner_input_boundaries(stdin, expected, tmp_path):
    code = ROWS[REVISED[0]]["worked_example"]["teaching_cases"][1]["code"]
    run_language_example("java", "java17", code, expected, tmp_path, stdin)

@pytest.mark.parametrize("stdin,expected", [
    ("001 0 \n", "001|0|[]\n"), ("0002 -7 Main Hall\n", "0002|-7|[Main Hall]\n"),
])
def test_mixed_record_input_boundaries(stdin, expected, tmp_path):
    code = ROWS["kinetic.forge.v15.mixed-record"]["worked_example"]["code"]
    run_language_example("java", "java17", code, expected, tmp_path, stdin)
