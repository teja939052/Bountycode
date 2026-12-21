from collections import Counter

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import checkpoint_groups
from app.content.lesson_player_adapter import adapt_for_lesson_player, formative_hint_ladder
from app.content.lesson_public import public_lesson_content


def test_hint_guard_keeps_authored_order_and_drops_literal_reveal():
    item = {"options": ["Yes", "No"], "correct_index": 0,
            "explanation": "Compare the two totals.",
            "hints": ["Look at the base.", "YES!", " compare the two totals. ",
                      "Look at the base!", "Write the denominator."]}
    assert formative_hint_ladder(item) == ["Look at the base.", "Write the denominator."]


def test_all_rollout_modules_have_guarded_formative_guidance_and_private_keys():
    records = load_kinetic_intake()
    ids = [s for members in checkpoint_groups().values() for s in members]
    assert len(ids) == 2000
    counts = Counter()
    for slug in ids:
        raw = records[slug]
        lesson = adapt_for_lesson_player(raw, slug)
        public = public_lesson_content(lesson)
        for q in raw["interactive_practice"] + raw["assessment"]:
            assert 0 <= q["correct_index"] < len(q["options"])
            assert q["explanation"].strip()
        for step in public["steps"]:
            if step["step_type"] == "practice":
                assert step["hints"]
                assert "correct_index" not in step and "explanation" not in step
                counts["practice"] += 1
        for q in public["assessment"]["questions"]:
            assert "hints" not in q and "correct_index" not in q and "explanation" not in q
            counts["check"] += 1
        if raw["domain"] == "dsa":
            assert len(raw["worked_example"]["language_lenses"]) == 4
            counts["dsa"] += 1
    assert counts == {"practice": 2004, "check": 2000, "dsa": 400}

def test_all_rollout_placement_inventory():
    from scripts.audit_mission_rollout import formative_placement_inventory
    records = load_kinetic_intake()
    groups = checkpoint_groups()
    ids = [s for g in groups.values() for s in g]
    report = formative_placement_inventory(ids, records, groups)
    assert report["dsa"] == {"modules":400,"four_language_modules":400,"authored_language_cases":3200}
    assert report["checkpoint_questions"] == {"groups":400,"formative_checks_at_five_module_scope":2000,"independent_supply":"not_verified"}
    assert report["guidance"]["interactive_practice_without_guarded_hint"] == 0
    assert "aptitude.ratio_proportion" in report["canonical_skill_mapping_review"]["quant"]["unrepresented_canonical_ids"]


async def _check_practice_review(lesson_id, adapted):
    from app.services.lesson_service import complete_step
    from unittest.mock import patch
    step = next(s for s in adapted["steps"] if s["step_type"]=="practice")
    wrong = (step["correct_index"]+1)%len(step["options"])
    with patch("app.services.lesson_service.get_public_lesson", return_value=adapted):
        for invalid in ("", "wrong", "-1", "99999"):
            result = await complete_step("preview", lesson_id, step["step_id"], answer=invalid)
            assert "review_choice_index" not in result
        result = await complete_step("preview", lesson_id, step["step_id"], answer=str(wrong))
        assert result["correct"] is False
        assert result["review_choice_index"] == step["correct_index"]
        assert result["review_explanation"] == step["explanation"]
        assert result["xp_earned"] == 0 and result["verified"] is False


def test_valid_formative_practice_review_only():
    import asyncio
    records = load_kinetic_intake()
    for slug in [members[0] for members in checkpoint_groups().values()]:
        asyncio.run(_check_practice_review(slug, adapt_for_lesson_player(records[slug],slug)))
