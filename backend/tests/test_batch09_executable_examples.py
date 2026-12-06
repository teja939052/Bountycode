"""Compile all completed Batch 09 teaching examples; no publication."""
import json
import pytest
from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.content.lesson_access import lesson_available
from tests.test_kinetic_language_examples import run_language_example

ROWS = json.loads((INTAKE / "kinetic_batch09_cross_subject_drafts.json").read_text(encoding="utf-8"))
DSA = [r for r in ROWS if r["domain"] == "dsa"]
READY = [r for r in DSA if all(l.get("teaching_cases") for l in r["worked_example"]["language_lenses"].values())]
CASES = [(r["lesson_id"], lang, lens["compile_standard"], i, c["code"], c["illustrative_output"])
         for r in READY for lang, lens in r["worked_example"]["language_lenses"].items()
         for i, c in enumerate(lens["teaching_cases"])]


def test_batch09_drafts_remain_unpublished():
    assert len(ROWS) == 150 and len(DSA) == 54
    registry = load_kinetic_intake()
    assert all(registry[r['lesson_id']] == r for r in ROWS)
    assert len(READY) == 54 and len(CASES) == 432
    assert len({r["lesson_id"] for r in ROWS}) == len(ROWS)
    assert all(not lesson_available(r, r["lesson_id"], preview=False) for r in ROWS)
    for r in ROWS:
        for q in r["interactive_practice"] + r["assessment"]:
            assert len(q["options"]) == len(set(q["options"])) == 4
            assert len(q["hints"]) >= 2 and all(h.strip() for h in q["hints"])
            assert 0 <= q["correct_index"] < 4
    for r in READY:
        public = public_lesson_content(adapt_for_lesson_player(r, r["lesson_id"]))
        assert public["mode"] == "formative"
        assert all("correct_index" not in q for q in public["assessment"]["questions"])


@pytest.mark.parametrize("slug,language,standard,index,code,expected", CASES,
                         ids=[f"{s}-{lang}-{i}" for s,lang,_,i,_,_ in CASES])
def test_batch09_language_example(slug, language, standard, index, code, expected, tmp_path):
    run_language_example(language, standard, code, expected, tmp_path)
