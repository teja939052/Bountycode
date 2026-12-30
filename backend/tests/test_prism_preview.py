"""Contract tests on actual delivered candidate packages (no mocked scores)."""
import unittest
from app.content.curriculum.prism_preview import ROOT, _load, teaching_view, check_action
from app.content.curriculum.prism_models import quantitative_model

PACKAGES = sorted(ROOT.glob("*.json"))

def test_inventory():
    assert len(PACKAGES) == 41
    assert sum(len(_load(f.stem).activities) for f in PACKAGES) == 287

def verify_stage_checkpoints(file):
    package = _load(file.stem)
    for i, a in enumerate(package.activities):
        assert not a.scored and not a.assessment_ref
        p = a.parameters
        step = {"id": f"prism-preview.{file.stem}_step_{i}", "simulation_parameters": p, "options": p.get("options")}
        payload = {"prism_step_id":step["id"], "prism_response":"My reasoning"}
        if step["options"]:
            payload["selected_option_id"] = step["options"][0]["id"]
        assert check_action(step, None, "prism_continue", payload)[1] == "prism_action_not_allowed"
        assert check_action(step, None, "prism_commit", {**payload, "prism_step_id":"wrong"})[1] == "prism_stale_step"
        assert check_action(step, None, "prism_commit", {**payload, "prism_response":""})[1] == "prism_response_required"
        if step["options"]:
            assert check_action(step, None, "prism_commit", {**payload, "selected_option_id":"invalid"})[1] == "prism_choice_required"
        state, error = check_action(step, None, "prism_commit", payload)
        assert not error and state["committed"] is True
        assert state["view"] == teaching_view(p)
        assert check_action(step, state, "prism_commit", payload)[1] == "prism_action_not_allowed"
        assert check_action(step, state, "prism_continue", payload) == (state, None)

def test_zero_probability_condition_is_undefined():
    result = quantitative_model("probability", {"red":0,"blue":3,"draws":2})
    assert result[1]["value"] == "undefined"
    assert result[2]["value"] == "0"

def test_percentage_existing_scene():
    view = teaching_view({"problem_type":"successive_percentage","base_value":100,"first_change":20,"second_change":-20})
    assert [n["value"] for n in view["nodes"]] == ["100","120","96"]
    assert view["edges"][1]["base"] == "120"

def test_reverse_percentage():
    view=teaching_view({"problem_type":"reverse_successive_percentage","final_value":225,"first_change":25,"second_change":-10})
    assert view["states"] == [{"label":"Original quantity","value":"200"}]

def test_constraint_transfers():
    expected = {"reasoning.seating.linear.01": ("Q",4), "reasoning.seating.circular.01": ("R",4), "reasoning.prism.schedule.01": ("Deploy",2)}
    for key,(entity,seat) in expected.items():
        view=teaching_view(_load(key).activities[5].parameters)
        assert view["count"]>=1
        assert all(board[entity]==seat for board in view["boards"])

class TestPrismPreview(unittest.TestCase):
    def test_inventory(self): test_inventory()
    def test_all_stage_checkpoints(self):
        for file in PACKAGES:
            with self.subTest(file=file.stem): verify_stage_checkpoints(file)
    def test_probability(self): test_zero_probability_condition_is_undefined()
    def test_percentage(self): test_percentage_existing_scene()
    def test_reverse(self): test_reverse_percentage()
    def test_transfers(self): test_constraint_transfers()
