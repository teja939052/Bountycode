"""Contract tests on actual delivered candidate packages (no mocked scores)."""
import unittest
from app.content.curriculum.prism_preview import ROOT, _load, teaching_view, check_action, resolve_preview
from app.content.curriculum.prism_models import quantitative_model
from app.content.curriculum.prism_evidence import evidence_source

PACKAGES = sorted(ROOT.glob("*.json"))

def test_inventory():
    assert PACKAGES
    assert (ROOT / "aptitude.successive_percentage.01.json") in PACKAGES
    for file in PACKAGES:
        package = _load(file.stem)
        assert package is not None
        assert [activity.personalization_metadata.get("golden_stage") for activity in package.activities] == [
            "Feel", "Discover", "Predict", "Build", "Break", "Transfer", "Return"
        ]

def verify_stage_checkpoints(file):
    package = _load(file.stem)
    for i, a in enumerate(package.activities):
        assert not a.scored and not a.assessment_ref
        p = a.parameters
        step = {"id": f"prism-preview.{file.stem}_step_{i}", "simulation_parameters": p, "options": p.get("options"), "title":a.personalization_metadata.get("golden_stage")}
        payload = {"prism_step_id":step["id"], "prism_response":"My reasoning"}
        if step["title"]=="Predict" and p.get("problem_type")=="successive_percentage":
            payload["prism_numeric"]="96"
        source=evidence_source(p) if p.get("presentation_recipe")=="language_evidence" else None
        if source and step["title"]=="Discover":
            assert check_action(step,None,"prism_commit",payload)[1]=="prism_evidence_invalid"
            payload.update(prism_evidence_start=0,prism_evidence_end=len(source),prism_evidence_quote=source)
            assert check_action(step,None,"prism_commit",{**payload,"prism_evidence_quote":"incorrect span"})[1]=="prism_evidence_invalid"
        if step["options"]:
            payload["selected_option_id"] = step["options"][0]["id"]
        assert check_action(step, None, "prism_continue", payload)[1] == "prism_action_not_allowed"
        assert check_action(step, None, "prism_commit", {**payload, "prism_step_id":"wrong"})[1] == "prism_stale_step"
        assert check_action(step, None, "prism_commit", {**payload, "prism_response":""})[1] == "prism_response_required"
        if step["options"]:
            assert check_action(step, None, "prism_commit", {**payload, "selected_option_id":"invalid"})[1] == "prism_choice_required"
        state, error = check_action(step, None, "prism_commit", payload)
        assert not error and state["committed"] is True
        reveal = step["title"] not in {"Feel", "Discover"}
        assert state["view"]["kind"] == teaching_view(p,reveal_reasoning_models=reveal)["kind"]
        if state["view"]["kind"]=="evidence":
            assert state["view"]["evidence_frames"]
        assert check_action(step, state, "prism_commit", payload)[1] == "prism_action_not_allowed"
        assert check_action(step, state, "prism_continue", payload) == (state, None)

def test_zero_probability_condition_is_undefined():
    result = quantitative_model("probability", {"red":0,"blue":3,"draws":2})
    assert result[1]["value"] == "undefined"
    assert result[2]["value"] == "0"

def test_probability_break_compares_the_two_authored_bag_compositions():
    package = _load("aptitude.probability.without_replacement.01")
    assert package is not None
    activity = package.activities[4]
    assert "with replacement" not in activity.parameters["prompt"].lower()
    assert "3 red and 2 blue" in activity.parameters["prompt"]
    assert "1 red and 4 blue" in activity.parameters["prompt"]
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert view["kind"] == "quantitative"
    assert [state["value"] for state in view["states"]] == ["3/5", "1/2", "3/10"]
    assert [state["value"] for state in view["contrast"]] == ["1/5", "0", "0"]

def test_profit_loss_break_matches_signed_cost_denominator_contrast():
    package = _load("aptitude.profit_loss.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "₹60 profit on ₹240 cost" in activity.parameters["prompt"]
    assert "₹60 loss on ₹300 cost" in activity.parameters["prompt"]
    assert "margin" not in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert view["kind"] == "quantitative"
    assert [state["value"] for state in view["states"]] == ["60", "240", "25"]
    assert [state["value"] for state in view["contrast"]] == ["-60", "300", "-20"]

def test_ratio_break_matches_its_two_authored_partition_models():
    package = _load("aptitude.ratios.proportions.01")
    assert package is not None
    activity = package.activities[4]
    assert "2:5 split of 84" in activity.parameters["prompt"]
    assert "2:4 split of 12" in activity.parameters["prompt"]
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert view["kind"] == "quantitative"
    assert [state["value"] for state in view["states"]] == ["7", "12", "24", "60"]
    assert [state["value"] for state in view["contrast"]] == ["6", "2", "4", "8"]

def test_compound_interest_break_matches_one_and_two_year_traces():
    package = _load("aptitude.compound_interest.01")
    assert package is not None
    activity = package.activities[4]
    assert "one-year" in activity.parameters["prompt"].lower()
    assert "two-year" in activity.parameters["prompt"].lower()
    assert "simple interest" not in activity.parameters["prompt"].lower()
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert view["kind"] == "quantitative"
    assert [state["value"] for state in view["states"]] == ["1000", "1100", "1210", "210"]
    assert [state["value"] for state in view["contrast"]] == ["1000", "1100", "100"]

def test_pythagorean_break_keeps_the_right_angle_condition_explicit():
    package = _load("aptitude.prism.plane_geometry.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "right-triangle leg pairs 6, 8 and 3, 4" in prompt
    assert "assumes a right angle" in prompt
    assert "no hypotenuse for a non-right triangle" in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["100", "10"]
    assert [state["value"] for state in view["contrast"]] == ["25", "5"]

def test_coordinate_break_matches_diagonal_and_axis_aligned_distances():
    package = _load("aptitude.prism.coordinate.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "diagonal" in prompt and "axis-aligned" in prompt
    assert "manhattan" not in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["6", "8", "10", "4", "6"]
    assert [state["value"] for state in view["contrast"]] == ["0", "8", "8", "1", "6"]

def test_algebra_break_matches_positive_and_zero_discriminants():
    package = _load("aptitude.algebra.01")
    assert package is not None
    activity = package.activities[4]
    assert "positive and zero discriminants" in activity.parameters["prompt"].lower()
    assert "negative discriminant" not in activity.parameters["prompt"].lower()
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["1", "2", "3"]
    assert [state["value"] for state in view["contrast"]] == ["0", "-1", "-1"]

def test_combinations_break_matches_the_empty_selection_contrast():
    package = _load("aptitude.combinations.01")
    assert package is not None
    activity = package.activities[4]
    assert "choosing 2 from 5" in activity.parameters["prompt"].lower()
    assert "choosing none" in activity.parameters["prompt"].lower()
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["10"]
    assert [state["value"] for state in view["contrast"]] == ["1"]

def test_mixture_break_matches_authored_volume_weighting_models():
    package = _load("aptitude.mixtures.alligation.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "2 l and 3 l" in prompt and "equal 3 l volumes" in prompt
    assert "outside-range" not in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["2/5", "6/5", "5", "32"]
    assert [state["value"] for state in view["contrast"]] == ["3/5", "6/5", "6", "30"]

def test_powers_break_matches_negative_exponent_and_negative_base_traces():
    package = _load("aptitude.prism.powers.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "2^-3" in prompt and "(-2)^2" in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["2", "-3", "1/8"]
    assert [state["value"] for state in view["contrast"]] == ["-2", "2", "4"]

def test_estimate_break_matches_discount_and_rounded_baseline_traces():
    package = _load("aptitude.prism.strategy.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "discounted six-item total" in prompt
    assert "no-discount rounded estimate" in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["1194", "597/10", "11343/10"]
    assert [state["value"] for state in view["contrast"]] == ["1200", "0", "1200"]

def test_fraction_break_matches_both_authored_addition_traces():
    package = _load("aptitude.fractions.decimals.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "2/3 + 5/8" in prompt and "1/2 + 1/3" in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["24", "16", "15", "31/24"]
    assert [state["value"] for state in view["contrast"]] == ["6", "3", "2", "5/6"]

def test_successive_percentage_break_matches_current_base_changes():
    package = _load("aptitude.successive_percentage.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "updated ₹360" in prompt
    assert "+₹60" in activity.parameters["prompt"]
    assert "−₹72" in activity.parameters["prompt"]
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [node["value"] for node in view["nodes"]] == ["300", "360", "288"]
    assert [(edge["base"], edge["delta"]) for edge in view["edges"]] == [("300", "60"), ("360", "-72")]

def test_speed_distance_break_matches_equal_distance_and_equal_time_traces():
    package = _load("aptitude.speed_distance.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "two 60 km legs" in prompt and "two 1 h legs" in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["2", "1", "120", "40"]
    assert [state["value"] for state in view["contrast"]] == ["1", "1", "90", "45"]

def test_data_interpretation_break_matches_zero_row_denominators():
    package = _load("aptitude.data_interpretation.01")
    assert package is not None
    activity = package.activities[4]
    prompt = activity.parameters["prompt"].lower()
    assert "zero passes and zero failures" in prompt
    assert "pass rate" in prompt and "share of all passes" in prompt
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    assert view["states"][3]["value"] == "75"
    assert view["states"][5]["value"] == "60"
    assert view["contrast"][3]["value"] == "undefined"
    assert view["contrast"][5]["value"] == "0"

def test_future_perfect_break_uses_future_timeline_evidence():
    package = _load("english.grammar.tenses.01")
    assert package is not None
    activity = package.activities[4]
    model = activity.parameters["model_inputs"]
    assert "meeting begins tomorrow" in model["sentence"]
    assert model["future_reference"] == "meeting begins tomorrow"
    assert model["past_reference"] == "meeting begins tomorrow (future reference point)"
    assert model["model_name"] == "Future perfect ordering"
    assert model["tense_model"]["correct_form"] == "will have submitted"
    assert "future reference point" in activity.parameters["prompt"]


def test_memo_transfer_has_concrete_two_record_readiness_evidence():
    package = _load("verbal.prism.memo.01")
    assert package is not None
    activity = package.activities[5]
    model = activity.parameters["model_inputs"]
    assert model["rows"] == [["D", "Friday", "pending"], ["E", "Friday", "unknown"]]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert any(frame["caption"] == "Check whether the evidence selects a unique action." for frame in frames)
    conclusion = next(cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Conclusion")
    assert conclusion == "Neither order has confirmed ready parts. Ask for a readiness update before deciding what can be dispatched."


def test_number_series_transfer_renders_signed_difference_trace():
    package = _load("reasoning.number_series.01")
    assert package is not None
    activity = package.activities[5]
    view = teaching_view(activity.parameters, reveal_sequence_next=True)
    values = [state["value"] for state in view["states"]]
    assert values == ["21", "16", "11", "6", "-5", "-5", "-5", "1"]


def test_causal_transfer_renders_effect_and_confounding_worlds():
    package = _load("reasoning.prism.causal.01")
    assert package is not None
    activity = package.activities[5]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert len(frames) == 3
    assert frames[1]["visual"]["label"] == "Possible direct effect plus confounding"
    assert frames[2]["visual"]["label"] == "Confounding-only alternative"
    assert {edge["from"] for edge in frames[2]["visual"]["edges"]} == {"confounder"}
    assert "6 hours" in frames[0]["cells"][0]["value"]


def test_email_transfer_preserves_request_and_marks_unsupported_status():
    package = _load("english.email_etiquette.01")
    assert package is not None
    activity = package.activities[5]
    model = activity.parameters["model_inputs"]
    assert model["constraints"] == ["budget", "Monday deadline", "flag missing figures by Friday"]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    examples = {frame["caption"]: frame["cells"] for frame in frames if frame["caption"] in {"Truthful acknowledgment", "Unsupported status claim"}}
    assert len(examples) == 2
    assert "unsupported" in examples["Unsupported status claim"][1]["value"].lower()
    assert "conditional Friday notice" in examples["Truthful acknowledgment"][1]["value"]


def test_subject_verb_transfer_compares_head_and_nearest_noun():
    package = _load("english.grammar.subject_verb.01")
    assert package is not None
    activity = package.activities[5]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert frames[-2]["cells"][0]["value"] == "folder (singular)"
    assert frames[-2]["cells"][-1]["value"] == "The folder of scanned forms is ready."
    assert frames[-1]["cells"][0]["value"] == "folders (plural)"
    assert frames[-1]["cells"][-1]["value"] == "The folders of a form are ready."


def test_past_perfect_transfer_renders_event_order_and_completed_sentence():
    package = _load("english.grammar.tenses.01")
    assert package is not None
    activity = package.activities[5]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert frames[0]["cells"][1]["value"] == "train arrived"
    assert frames[1]["cells"][2]["value"] == "had purchased"
    assert frames[1]["cells"][3]["value"] == "By the time the train arrived, the passengers had purchased their tickets."


def test_reading_transfer_marks_unmeasured_errors_not_established():
    package = _load("english.reading_comp.02")
    assert package is not None
    activity = package.activities[5]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    statuses = [cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Evidence status"]
    spans = [cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Exact source span"]
    assert statuses == ["Not established", "Not established"]
    assert spans == ["Both classes completed assigned tasks sooner.", "The memo did not record error rates."]


def test_qualifier_transfer_keeps_sample_scope_and_reason_evidence():
    package = _load("verbal.prism.qualifier.01")
    assert package is not None
    activity = package.activities[5]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    statuses = [cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Evidence status"]
    rationales = [cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Reasoning"]
    assert statuses == ["Supported", "Contradicted", "Not established"]
    assert "12 ÷ 30 = 0.4 = 40%" in rationales[0]
    assert "no reason" in rationales[-1]


def test_vocabulary_transfer_anchors_meaning_in_contrast_and_restatement():
    package = _load("verbal.vocabulary_context.01")
    assert package is not None
    activity = package.activities[5]
    model = activity.parameters["model_inputs"]
    assert model["target"] == "tranquil"
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    statuses = [cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Evidence status"]
    assert statuses == ["Supported", "Contradicted"]
    assert all("Unlike the noisy lobby" in cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Exact source span")


def test_syllogism_hints_progress_from_subset_to_countermodel():
    package = _load("reasoning.syllogisms.01")
    assert package is not None
    for activity in package.activities:
        assert len(activity.hints) >= 2
        assert len(set(activity.hints)) == len(activity.hints)
    assert "does not say that A exists" in package.activities[0].hints[0]
    assert "counterexample to necessity" in package.activities[4].hints[0]
    assert "every model" in package.activities[6].hints[1]


def test_data_sufficiency_hints_separate_statement_sets_and_query():
    package = _load("reasoning.data_sufficiency.01")
    assert package is not None
    for activity in package.activities:
        assert len(activity.hints) >= 2
        assert len(set(activity.hints)) == len(activity.hints)
    assert "Do not use y=4" in package.activities[4].hints[1]
    assert "fixes the requested value directly" in package.activities[5].hints[1]


def test_seating_hints_progress_from_constraints_to_query_uniqueness():
    for key in ("reasoning.seating.linear.01", "reasoning.seating.circular.01"):
        package = _load(key)
        assert package is not None
        assert all(len(activity.hints) >= 2 and len(set(activity.hints)) == len(activity.hints) for activity in package.activities)
    linear = _load("reasoning.seating.linear.01")
    circular = _load("reasoning.seating.circular.01")
    assert "clues conflict" in linear.activities[6].hints[0]
    assert "anchor" in circular.activities[6].hints[0].lower()


def test_quantitative_hints_progress_through_signed_rates_and_parts():
    profit = _load("aptitude.profit_loss.01")
    ratio = _load("aptitude.ratios.proportions.01")
    for package in (profit, ratio):
        assert package is not None
        assert all(len(activity.hints) >= 2 and len(set(activity.hints)) == len(activity.hints) for activity in package.activities)
    assert "negative result means loss" in profit.activities[3].hints[0]
    assert "second has 6" in ratio.activities[4].hints[0]
    assert "selling price instead" in profit.activities[6].hints[1]


def test_compound_interest_hints_and_discover_match_annual_balance_trace():
    package = _load("aptitude.compound_interest.01")
    assert package is not None
    assert all(len(activity.hints) >= 2 and len(set(activity.hints)) == len(activity.hints) for activity in package.activities)
    discover = package.activities[1]
    assert "simple and compounded" not in discover.parameters["prompt"].lower()
    view = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)
    balances = [state["value"] for state in view["states"] if state["label"].startswith("Balance after period")]
    assert balances == ["1000", "1100", "1210"]


def test_age_break_compares_equal_time_advance_and_progressive_hints():
    package = _load("aptitude.prism.ages.01")
    assert package is not None
    for activity in package.activities:
        assert len(activity.hints) >= 2 and len(set(activity.hints)) == len(activity.hints)
    view = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)
    assert [state["value"] for state in view["states"]] == ["6", "18", "30"]
    assert [state["value"] for state in view["contrast"]] == ["6", "24", "36"]
    assert "4:6" in package.activities[4].hints[1]


def test_percentage_and_data_interpretation_hints_follow_denominator_rules():
    percentage = _load("aptitude.successive_percentage.01")
    data = _load("aptitude.data_interpretation.01")
    assert percentage is not None and data is not None
    assert len(percentage.activities[0].hints) == 2
    assert len(percentage.activities[6].hints) >= 2
    assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in data.activities)
    assert "0/0" in data.activities[4].hints[0]
    assert "30 ÷ (30+20) = 60%" in data.activities[3].hints[1]


def test_work_and_pipe_hints_preserve_rate_units_and_signs():
    work = _load("aptitude.combined_work.01")
    pipes = _load("aptitude.pipes_cisterns.01")
    assert work is not None and pipes is not None
    for package in (work, pipes):
        assert all(len(activity.hints) >= 2 and len(set(activity.hints)) == len(activity.hints) for activity in package.activities)
    assert "1/4 job per day" in work.activities[3].hints[1]
    assert "net rate is zero" in pipes.activities[4].hints[1]


def test_weighted_mean_probability_and_geometry_hints_match_exact_traces():
    specs = {
        "aptitude.averages.weighted.01": (["74", "70"], "closer to the larger group"),
        "aptitude.probability.without_replacement.01": (["3/10", "0"], "only one red exists"),
        "aptitude.geometry.mensuration.01": (["60", "70"], "square units")
    }
    for key, (expected, hint_fragment) in specs.items():
        package = _load(key)
        assert package is not None
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
        view = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)
        values = [state["value"] for state in view["states"] if state["label"] in {"Combined mean", "Both red probability", "Area"}]
        contrast = [state["value"] for state in view["contrast"] if state["label"] in {"Combined mean", "Both red probability", "Area"}]
        assert values == [expected[0]] and contrast == [expected[1]]
        assert hint_fragment in package.activities[3].hints[1]


def test_algebra_counting_and_fraction_hints_match_exact_models():
    cases = {
        "aptitude.algebra.01": ("Discriminant", "1"),
        "aptitude.combinations.01": ("Unordered selections", "10"),
        "aptitude.fractions.decimals.01": ("Sum", "31/24")
    }
    for key, expected in cases.items():
        package = _load(key)
        assert package is not None
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
        view = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)
        values = {state["label"]: state["value"] for state in view["states"]}
        assert expected[0] in values
        assert values[expected[0]] == expected[1]


def test_mixture_and_hcf_lcm_hints_match_exact_weighted_factors():
    mixture = _load("aptitude.mixtures.alligation.01")
    factors = _load("aptitude.hcf_lcm.01")
    assert mixture is not None and factors is not None
    for package in (mixture, factors):
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
    mixture_values = [x["value"] for x in teaching_view(mixture.activities[4].parameters, reveal_reasoning_models=True)["states"]]
    assert mixture_values[-1] == "32"
    factor_values = {x["label"]:x["value"] for x in teaching_view(factors.activities[4].parameters, reveal_reasoning_models=True)["states"]}
    assert factor_values["Greatest common divisor"] == "6"
    assert factor_values["Least common multiple"] == "36"


def test_speed_and_train_hints_match_distance_time_traces():
    speed = _load("aptitude.speed_distance.01")
    train = _load("aptitude.trains_boats.01")
    assert speed is not None and train is not None
    for package in (speed, train):
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
    speed_states = {x["label"]:x["value"] for x in teaching_view(speed.activities[5].parameters, reveal_reasoning_models=True)["states"]}
    train_states = {x["label"]:x["value"] for x in teaching_view(train.activities[5].parameters, reveal_reasoning_models=True)["states"]}
    assert speed_states["Average speed (km/h)"] == "80/3"
    assert train_states == {"Clearance distance":"300","Seconds":"20"}


def test_geometry_coordinate_and_progression_hints_match_exact_traces():
    specs = {
        "aptitude.prism.plane_geometry.01": ("Hypotenuse", "10", "5"),
        "aptitude.prism.coordinate.01": ("Distance", "10", "8"),
        "aptitude.prism.progression.01": ("Nth term", "28", "4")
    }
    for key, (label, primary, contrast) in specs.items():
        package = _load(key)
        assert package is not None
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
        view = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)
        assert next(x["value"] for x in view["states"] if x["label"] == label) == primary
        assert next(x["value"] for x in view["contrast"] if x["label"] == label) == contrast


def test_partnership_powers_and_estimation_hints_keep_exact_conditions():
    specs = {
        "aptitude.prism.partnership.01": {"First share":"600","Second share":"300"},
        "aptitude.prism.powers.01": {"Power":"1/8"},
        "aptitude.prism.strategy.01": {"After discount":"11343/10"}
    }
    for key, expected in specs.items():
        package = _load(key)
        assert package is not None
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
        view = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)
        values = {x["label"]:x["value"] for x in view["states"]}
        for label, value in expected.items(): assert values[label] == value
    powers = _load("aptitude.prism.powers.01")
    assert "base zero" in powers.activities[5].hints[1]


def test_reasoning_hint_depth_preserves_rules_and_countermodels():
    keys = ["reasoning.direction_sense.01", "reasoning.number_series.01", "reasoning.prism.causal.01", "reasoning.prism.schedule.01", "reasoning.prism.visual_rotation.01"]
    for key in keys:
        package = _load(key)
        assert package is not None
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
    assert "without a rule alone" not in _load("reasoning.number_series.01").activities[4].hints[0]
    assert "different rules" in _load("reasoning.number_series.01").activities[4].hints[1]
    assert "without a direct tool effect" in _load("reasoning.prism.causal.01").activities[4].hints[1]


def test_verbal_hint_sequences_are_stage_specific_and_distinguish_evidence():
    keys = ["english.email_etiquette.01", "english.grammar.subject_verb.01", "english.grammar.tenses.01", "english.para_jumbles.01", "english.reading_comp.02", "verbal.prism.memo.01", "verbal.prism.qualifier.01", "verbal.vocabulary_context.01"]
    for key in keys:
        package = _load(key)
        assert package is not None
        assert all(len(a.hints) >= 2 and len(set(a.hints)) == len(a.hints) for a in package.activities)
    reading = _load("english.reading_comp.02")
    qualifier = _load("verbal.prism.qualifier.01")
    assert "Not established" in reading.activities[3].hints[1]
    assert "300%" in qualifier.activities[4].hints[1]


def test_every_current_candidate_stage_has_two_distinct_hints():
    assert PACKAGES
    for file in PACKAGES:
        package = _load(file.stem)
        assert package is not None
        for activity in package.activities:
            assert len(activity.hints) >= 2, f"{file.stem}:{activity.id} lacks progressive hints"
            assert len(set(activity.hints)) == len(activity.hints), f"{file.stem}:{activity.id} repeats a hint"


def test_percentage_existing_scene():
    view = teaching_view({"problem_type":"successive_percentage","base_value":100,"first_change":20,"second_change":-20})
    assert [n["value"] for n in view["nodes"]] == ["100","120","96"]
    assert view["edges"][1]["base"] == "120"

def test_reverse_percentage():
    view=teaching_view({"problem_type":"reverse_successive_percentage","final_value":225,"first_change":25,"second_change":-10},reveal_reasoning_models=True)
    assert view["states"] == [{"label":"Original quantity","value":"200"}]

def test_constraint_transfers():
    expected = {"reasoning.seating.linear.01": ("Q",4), "reasoning.seating.circular.01": ("R",4), "reasoning.prism.schedule.01": ("Deploy",2)}
    for key,(entity,seat) in expected.items():
        view=teaching_view(_load(key).activities[5].parameters,reveal_reasoning_models=True)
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

    def test_percentage_wrong_probe_repair_and_fresh_practice(self):
        p={"problem_type":"successive_percentage","base_value":100,"first_change":20,"second_change":-20}
        step={"id":"prism-preview.test_step_2","title":"Predict","simulation_parameters":p}
        payload={"prism_step_id":step["id"],"prism_response":"Apply both rates on the original amount","prism_numeric":"100"}
        state,error=check_action(step,None,"prism_commit",payload)
        assert error is None and state["view"]["kind"]=="diagnostic"
        assert "nodes" not in state["view"]
        assert check_action(step,state,"prism_continue",payload)[1]=="prism_followup_required"
        state,error=check_action(step,state,"prism_probe",payload)
        assert error is None and state["view"]["kind"]=="repair"
        assert state["view"]["probe_outcome"]=="supported_original_base"
        assert state["view"]["retest"]["base"]=="240"
        state,error=check_action(step,state,"prism_retest",{**payload,"prism_numeric":"270"})
        assert error is None and state["view"]["kind"]=="percentage"
        assert "not independent evidence" in state["view"]["message"]
        assert check_action(step,state,"prism_continue",payload)==(state,None)

def test_number_series_holds_continuation_until_prediction_commit():
    package = _load("reasoning.number_series.01")
    assert package is not None
    break_activity = package.activities[4]
    break_prompt = break_activity.parameters["prompt"]
    assert "4, 9, 14, 19, 24" in break_prompt
    assert "4, 9, 14, 19, 30" in break_prompt
    assert "observed prefix" in break_prompt.lower()
    for activity in package.activities[:2]:
        step = {"id": f"prism-preview.number_series_01_{activity.id}",
                "title": activity.personalization_metadata["golden_stage"],
                "simulation_parameters": activity.parameters}
        payload = {"prism_step_id": step["id"], "prism_response": "I compared the terms"}
        if activity.parameters.get("options"):
            payload["selected_option_id"] = "uncertain"
        state, error = check_action(step, None, "prism_commit", payload)
        assert error is None
        assert [row["value"] for row in state["view"]["states"]] == ["4", "9", "14", "19", "5", "5", "5"]

    activity = package.activities[2]
    step = {"id": "prism-preview.number_series_01_predict", "title": "Predict",
            "simulation_parameters": activity.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "The differences are constant",
    })
    assert error is None
    assert state["view"]["states"][-1] == {
        "label": "Next term under the stated constant-difference rule", "value": "24"
    }


def test_syllogism_shows_countermodels_only_after_prediction():
    package = _load("reasoning.syllogisms.01")
    assert package is not None
    for activity in package.activities[:2]:
        step = {"id": f"prism-preview.syllogisms_01_{activity.id}",
                "title": activity.personalization_metadata["golden_stage"],
                "simulation_parameters": activity.parameters}
        payload = {"prism_step_id": step["id"], "prism_response": "The premises do not settle the query"}
        if activity.parameters.get("options"):
            payload["selected_option_id"] = "uncertain"
        state, error = check_action(step, None, "prism_commit", payload)
        assert error is None
        assert len(state["view"]["evidence_frames"]) == 2
        assert all("visual" not in f for f in state["view"]["evidence_frames"])

    activity = package.activities[2]
    step = {"id": "prism-preview.syllogisms_01_predict", "title": "Predict",
            "simulation_parameters": activity.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "Not forced: the overlap can be outside A",
    })
    assert error is None
    worlds = state["view"]["evidence_frames"][2:]
    assert [world["cells"][-1]["value"] for world in worlds] == ["no", "yes"]
    assert all(world["visual"]["kind"] == "table" for world in worlds)
    assert all(world["cells"][0]["value"] == "All A are B; Some B are C" for world in worlds)
    for world in worlds:
        headers = world["visual"]["headers"]
        rows = [dict(zip(headers, row)) for row in world["visual"]["rows"]]
        assert all(row["A"] == "no" or row["B"] == "yes" for row in rows)
        assert any(row["B"] == "yes" and row["C"] == "yes" for row in rows)
        query_holds = any(row["A"] == "yes" and row["C"] == "yes" for row in rows)
        assert query_holds == (world["cells"][-1]["value"] == "yes")


def test_syllogism_predict_and_transfer_models_match_their_premises():
    package = _load("reasoning.syllogisms.01")
    assert package is not None
    activities = {activity.id: activity for activity in package.activities}
    discover_text = activities["discover"].objective.casefold()
    assert "required b-c overlap" in discover_text
    assert "without assuming it touches a" in discover_text
    assert "disjoint" not in discover_text

    for activity_id, expected_premises, expected_query in (
        ("predict", ["All A are B", "Some B are C"], "Some A are C"),
        ("transfer", ["All reviewers are staff", "No staff are external"],
         "Some reviewers are external"),
    ):
        activity = activities[activity_id]
        model = activity.parameters["model_inputs"]
        assert model["premises"] == expected_premises
        assert model["query"] == expected_query
        rules = model["membership_model"]
        assert [
            {"all": "All", "some": "Some", "no": "No"}[rule["kind"]]
            + f" {rule['left']} are {rule['right']}"
            for rule in rules["premise_rules"]
        ] == expected_premises
        query = rules["query_rule"]
        assert f"Some {query['left']} are {query['right']}" == expected_query
        assert expected_query.lower() in activity.parameters["prompt"].lower()

    transfer = activities["transfer"]
    step = {"id": "prism-preview.syllogisms_01_transfer", "title": "Transfer",
            "simulation_parameters": transfer.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "No reviewer can be external",
    })
    assert error is None
    examples = state["view"]["evidence_frames"][2:]
    assert len(examples) == 1
    assert examples[0]["cells"][-1]["value"] == "no"
    assert examples[0]["cells"][0]["value"] == "All reviewers are staff; No staff are external"


class TestPRISMReasoningReveal(unittest.TestCase):
    def test_number_series_continuation_waits_for_prediction(self):
        test_number_series_holds_continuation_until_prediction_commit()

    def test_syllogism_countermodels_wait_for_prediction(self):
        test_syllogism_shows_countermodels_only_after_prediction()


def test_direction_sense_return_and_transfer_match_their_scenes():
    package = _load("reasoning.direction_sense.01")
    assert package is not None
    feel = package.activities[0]
    feel_step = {"id": "prism-preview.direction_sense_01_feel", "title": "Feel",
                 "simulation_parameters": feel.parameters}
    state, error = check_action(feel_step, None, "prism_commit", {
        "prism_step_id": feel_step["id"], "prism_response": "I expect a difference",
        "selected_option_id": "no",
    })
    assert error is None
    assert len(state["view"]["evidence_frames"]) == 1
    assert "visual" not in state["view"]["evidence_frames"][0]

    broken = package.activities[4]
    break_view = teaching_view(broken.parameters, reveal_reasoning_models=True)
    assert break_view["evidence_frames"][-1]["cells"] == [
        {"label": "Travel", "value": "14 units"},
        {"label": "Displacement", "value": "0 units"},
    ]

    transfer = package.activities[5]
    transfer_view = teaching_view(transfer.parameters, reveal_reasoning_models=True)
    assert transfer_view["evidence_frames"][-1]["cells"] == [
        {"label": "Travel", "value": "17 km"},
        {"label": "Displacement", "value": "13 km"},
    ]


class TestDirectionSenseReveal(unittest.TestCase):
    def test_direction_scene_and_unit_regression(self):
        test_direction_sense_return_and_transfer_match_their_scenes()


def test_data_sufficiency_separates_statements_and_combination():
    package = _load("reasoning.data_sufficiency.01")
    assert package is not None
    feel = package.activities[0]
    feel_step = {"id": "prism-preview.data_sufficiency_feel", "title": "Feel",
                 "simulation_parameters": feel.parameters}
    state, error = check_action(feel_step, None, "prism_commit", {
        "prism_step_id": feel_step["id"], "prism_response": "I need to compare cases",
        "selected_option_id": "uncertain",
    })
    assert error is None
    assert "visual" not in state["view"]["evidence_frames"][0]

    predict = package.activities[2]
    predict_step = {"id": "prism-preview.data_sufficiency_predict", "title": "Predict",
                    "simulation_parameters": predict.parameters}
    predicted, error = check_action(predict_step, None, "prism_commit", {
        "prism_step_id": predict_step["id"], "prism_response": "Statement one plus two fixes x",
    })
    assert error is None
    frames = predicted["view"]["evidence_frames"]
    assert len(frames) == 3
    assert "Insufficient" in frames[0]["cells"][2]["value"]
    assert "Insufficient" in frames[1]["cells"][2]["value"]
    assert frames[2]["cells"][2]["value"].startswith("Sufficient")
    assert frames[2]["visual"]["rows"] == [["6", "4"]]

    transfer = package.activities[5]
    transfer_frames = teaching_view(transfer.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert "Insufficient" in transfer_frames[0]["cells"][2]["value"]
    assert transfer_frames[1]["cells"][2]["value"].startswith("Sufficient")
    assert transfer_frames[1]["visual"]["rows"] == [["7", "1"]]


class TestDataSufficiencyReveal(unittest.TestCase):
    def test_data_sufficiency_regression(self):
        test_data_sufficiency_separates_statements_and_combination()


def test_causal_candidate_shows_alternative_graphs_after_prediction():
    package = _load("reasoning.prism.causal.01")
    assert package is not None
    feel = package.activities[0]
    feel_step = {"id": "prism-preview.causal_feel", "title": "Feel",
                 "simulation_parameters": feel.parameters}
    state, error = check_action(feel_step, None, "prism_commit", {
        "prism_step_id": feel_step["id"], "prism_response": "Association is not enough",
        "selected_option_id": "no",
    })
    assert error is None
    assert all("visual" not in frame for frame in state["view"]["evidence_frames"])

    predict = package.activities[2]
    predict_step = {"id": "prism-preview.causal_predict", "title": "Predict",
                    "simulation_parameters": predict.parameters}
    state, error = check_action(predict_step, None, "prism_commit", {
        "prism_step_id": predict_step["id"], "prism_response": "Experience may explain both",
    })
    assert error is None
    graphs = [frame["visual"] for frame in state["view"]["evidence_frames"] if frame.get("visual")]
    assert [graph["kind"] for graph in graphs] == ["network", "network"]
    first_edges = {(edge["from"], edge["to"]) for edge in graphs[0]["edges"]}
    second_edges = {(edge["from"], edge["to"]) for edge in graphs[1]["edges"]}
    assert ("confounder", "treatment") in first_edges & second_edges
    assert ("confounder", "outcome") in first_edges & second_edges
    assert ("treatment", "outcome") in first_edges
    assert ("treatment", "outcome") not in second_edges


class TestCausalReasoningReveal(unittest.TestCase):
    def test_causal_alternatives_are_visualized_after_prediction(self):
        test_causal_candidate_shows_alternative_graphs_after_prediction()


def test_rotation_candidate_gates_three_turn_compass_trace():
    package = _load("reasoning.prism.visual_rotation.01")
    assert package is not None
    feel = package.activities[0]
    step = {"id": "prism-preview.rotation_feel", "title": "Feel",
            "simulation_parameters": feel.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "Orientation can change",
        "selected_option_id": "yes",
    })
    assert error is None
    assert all("visual" not in frame for frame in state["view"]["evidence_frames"])

    predict = package.activities[2]
    view = teaching_view(predict.parameters, reveal_reasoning_models=True)
    assert [frame["visual"]["orientation_degrees"] for frame in view["evidence_frames"]] == [0,90,180,270]

    broken = package.activities[4]
    comparison = teaching_view(broken.parameters, reveal_reasoning_models=True)["evidence_frames"][-2:]
    assert [frame["visual"]["orientation_degrees"] for frame in comparison] == [180,270]

    transfer = package.activities[5]
    transfer_frames = teaching_view(transfer.parameters,reveal_reasoning_models=True)["evidence_frames"]
    assert transfer_frames[-1]["visual"]["orientation_degrees"] == 90


class TestRotationReasoningReveal(unittest.TestCase):
    def test_rotation_compass_trace_and_comparison(self):
        test_rotation_candidate_gates_three_turn_compass_trace()


def test_linear_seating_gates_answers_and_compares_solution_counts():
    package = _load("reasoning.seating.linear.01")
    assert package is not None
    feel = package.activities[0]
    feel_step = {"id":"prism-preview.seating_feel","title":"Feel","simulation_parameters":feel.parameters}
    state,error=check_action(feel_step,None,"prism_commit",{
        "prism_step_id":feel_step["id"],"prism_response":"Clues may leave multiple orders","selected_option_id":"no"})
    assert error is None and state["view"]["kind"]=="evidence"
    assert all("board" not in frame for frame in state["view"]["evidence_frames"])

    predicted = teaching_view(package.activities[2].parameters,reveal_reasoning_models=True)
    assert predicted["count"]==1
    assert predicted["boards"][0]=={"A":2,"B":3,"C":1,"D":4}

    broken = teaching_view(package.activities[4].parameters,reveal_reasoning_models=True)
    assert broken["count"]==1
    assert [case["count"] for case in broken["contrasts"]]==[2,0]
    seat_two={entity for board in broken["contrasts"][0]["boards"] for entity,seat in board.items() if seat==2}
    assert seat_two=={"A","B"}
    assert broken["contrasts"][1]["boards"]==[]


class TestSeatingReasoningReveal(unittest.TestCase):
    def test_linear_seating_prediction_and_contrast_models(self):
        test_linear_seating_gates_answers_and_compares_solution_counts()


def test_circular_seating_rotation_anchor_and_removed_clue_models():
    package = _load("reasoning.seating.circular.01")
    assert package is not None
    feel=package.activities[0]
    step={"id":"prism-preview.circular_feel","title":"Feel","simulation_parameters":feel.parameters}
    state,error=check_action(step,None,"prism_commit",{
        "prism_step_id":step["id"],"prism_response":"Rotation preserves relative order","selected_option_id":"no"})
    assert error is None and state["view"]["kind"]=="evidence"
    assert all("visual" not in frame for frame in state["view"]["evidence_frames"])

    predicted=teaching_view(package.activities[2].parameters,reveal_reasoning_models=True)
    assert predicted["count"]==1
    assert predicted["boards"][0]=={"A":0,"B":1,"C":2,"D":3}
    broken=teaching_view(package.activities[4].parameters,reveal_reasoning_models=True)
    assert broken["count"]==1 and broken["contrasts"][0]["count"]==2
    assert {board["B"] for board in broken["contrasts"][0]["boards"]}=={1,3}
    transferred=teaching_view(package.activities[5].parameters,reveal_reasoning_models=True)
    assert transferred["count"]==6
    assert {board["R"] for board in transferred["boards"]}=={4}

    from app.content.curriculum.prism_models import valid_arrangements
    with unittest.TestCase().assertRaises(ValueError):
        valid_arrangements(["A","B","C","D","E"],[0,1,2,3,4],[{"kind":"opposite","left":"A","right":"C"}])


class TestCircularSeatingReasoningReveal(unittest.TestCase):
    def test_circular_rotation_and_countermodels(self):
        test_circular_seating_rotation_anchor_and_removed_clue_models()


def test_paragraph_order_candidates_obey_only_the_named_constraints():
    package = _load("english.para_jumbles.01")
    assert package is not None
    feel = package.activities[0]
    step = {"id": "prism-preview.para_feel", "title": "Feel", "simulation_parameters": feel.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "The order may not be unique", "selected_option_id": "yes"})
    assert error is None
    assert all("visual" not in frame for frame in state["view"]["evidence_frames"])

    predict = package.activities[2]
    step = {"id": "prism-preview.para_predict", "title": "Predict", "simulation_parameters": predict.parameters}
    predicted, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "A before B before C"})
    assert error is None
    frames = predicted["view"]["evidence_frames"]
    orders = [frame["visual"]["items"] for frame in frames if frame.get("visual")]
    assert len(orders) == 4
    assert all(order.index("A") < order.index("B") < order.index("C") for order in orders)
    assert {order.index("D") for order in orders} == {0, 1, 2, 3}
    assert all("does not prove semantic coherence" in frame["cells"][1]["value"]
               for frame in frames if frame.get("visual"))


class TestParagraphOrderingReveal(unittest.TestCase):
    def test_ordering_candidates_remain_explicitly_non_authoritative(self):
        test_paragraph_order_candidates_obey_only_the_named_constraints()


def test_reading_comprehension_evidence_annotations_keep_exact_claim_boundaries():
    package = _load("english.reading_comp.02")
    assert package is not None
    predict = package.activities[2]
    hidden = teaching_view(predict.parameters)
    assert len(hidden["evidence_frames"]) == 1
    revealed = teaching_view(predict.parameters, reveal_reasoning_models=True)["evidence_frames"]
    annotations = [frame["cells"] for frame in revealed[1:]]
    assert len(annotations) == 3
    assert [cells[2]["value"] for cells in annotations] == ["Supported", "Not established", "Contradicted"]
    assert annotations[1][1]["value"] == "Visits increased during the pilot."
    assert annotations[2][1]["value"] == "The report did not measure the cost of extending hours."


class TestReadingComprehensionEvidence(unittest.TestCase):
    def test_annotations_require_reveal_and_preserve_exact_spans(self):
        test_reading_comprehension_evidence_annotations_keep_exact_claim_boundaries()


def test_subject_verb_agreement_compares_head_number_after_prediction():
    package = _load("english.grammar.subject_verb.01")
    assert package is not None
    predict = package.activities[2]
    hidden = teaching_view(predict.parameters)
    assert len(hidden["evidence_frames"]) == 1
    revealed = teaching_view(predict.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert len(revealed) == 3
    primary = revealed[1]["cells"]
    contrast = revealed[2]["cells"]
    assert primary[0]["value"] == "list (singular)"
    assert primary[-1]["value"] == "The list of requested files is on the desk."
    assert contrast[0]["value"] == "lists (plural)"
    assert contrast[-1]["value"] == "The lists of a file are on the desk."


class TestSubjectVerbEvidence(unittest.TestCase):
    def test_head_number_drives_agreement_after_reveal(self):
        test_subject_verb_agreement_compares_head_number_after_prediction()


def test_past_and_future_perfect_contrasts_have_distinct_event_models():
    package = _load("english.grammar.tenses.01")
    assert package is not None
    predict = package.activities[2]
    hidden = teaching_view(predict.parameters)
    assert len(hidden["evidence_frames"]) == 1
    predicted = teaching_view(predict.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert predicted[1]["cells"][2]["value"] == "had submitted"
    assert predicted[1]["cells"][3]["value"] == "By the time the meeting began, the team had submitted the report."
    broken = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert broken[1]["cells"][2]["value"] == "will have submitted"
    assert broken[1]["cells"][3]["value"] == "By the time the meeting begins tomorrow, the team will have submitted the report."


class TestTenseEvidence(unittest.TestCase):
    def test_future_contrast_uses_future_reference_and_future_perfect(self):
        test_past_and_future_perfect_contrasts_have_distinct_event_models()


def test_email_reply_examples_preserve_request_without_inventing_completion():
    package = _load("english.email_etiquette.01")
    assert package is not None
    predict = package.activities[2]
    hidden = teaching_view(predict.parameters)["evidence_frames"]
    assert not any("Draft reply" in str(frame) for frame in hidden)
    revealed = teaching_view(predict.parameters, reveal_reasoning_models=True)["evidence_frames"]
    examples = [frame["cells"] for frame in revealed if len(frame["cells"]) == 2 and frame["cells"][0]["label"] == "Draft reply"]
    assert len(examples) == 2
    assert "Thursday noon" in examples[0][0]["value"]
    assert "before Wednesday ends" in examples[0][0]["value"]
    assert "not establish that the work is finished" in examples[1][1]["value"]


class TestEmailEtiquetteEvidence(unittest.TestCase):
    def test_reply_examples_are_post_prediction_and_condition_aware(self):
        test_email_reply_examples_preserve_request_without_inventing_completion()


def test_mixture_trace_keeps_volume_units_and_exact_weighted_result():
    package = _load("aptitude.mixtures.alligation.01")
    assert package is not None
    predict = package.activities[2]
    view = teaching_view(predict.parameters, reveal_reasoning_models=True)
    states = {item["label"]: item["value"] for item in view["states"]}
    assert states == {
        "First pure-solute equivalent (L)": "2/5",
        "Second pure-solute equivalent (L)": "6/5",
        "Total volume (L)": "5",
        "Combined concentration (percent)": "32",
    }


class TestMixtureExactUnits(unittest.TestCase):
    def test_weighted_mixture_trace_retains_units(self):
        test_mixture_trace_keeps_volume_units_and_exact_weighted_result()


def test_quantitative_solution_traces_wait_until_predict_stage():
    package = _load("aptitude.mixtures.alligation.01")
    assert package is not None
    for activity in package.activities[:2]:
        step = {"id": f"prism-preview.mixture_{activity.id}",
                "title": activity.personalization_metadata["golden_stage"],
                "simulation_parameters": activity.parameters}
        state, error = check_action(step, None, "prism_commit", {
            "prism_step_id": step["id"], "prism_response": "I will compare the amounts"})
        assert error is None
        assert state["view"]["kind"] == "evidence"
        assert "states" not in state["view"]

    predict = package.activities[2]
    step = {"id": "prism-preview.mixture_predict", "title": "Predict",
            "simulation_parameters": predict.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "32 percent"})
    assert error is None
    assert state["view"]["kind"] == "quantitative"
    assert state["view"]["states"][-1] == {"label": "Combined concentration (percent)", "value": "32"}


class TestQuantitativeRevealBoundary(unittest.TestCase):
    def test_worked_states_stay_hidden_until_prediction(self):
        test_quantitative_solution_traces_wait_until_predict_stage()


def test_equal_distance_speed_trace_keeps_compatible_units():
    package = _load("aptitude.speed_distance.01")
    assert package is not None
    predict = package.activities[2]
    view = teaching_view(predict.parameters, reveal_reasoning_models=True)
    states = {item["label"]: item["value"] for item in view["states"]}
    assert states == {
        "First travel time (h)": "2",
        "Second travel time (h)": "1",
        "Total distance (km)": "120",
        "Average speed (km/h)": "40",
    }
    contrast = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)["contrast"]
    contrast_states = {item["label"]: item["value"] for item in contrast}
    assert contrast_states["Average speed (km/h)"] == "45"


class TestAverageSpeedUnits(unittest.TestCase):
    def test_equal_distance_average_speed_uses_total_time(self):
        test_equal_distance_speed_trace_keeps_compatible_units()


def test_combined_work_trace_preserves_job_rate_time_units():
    package = _load("aptitude.combined_work.01")
    assert package is not None
    view = teaching_view(package.activities[2].parameters, reveal_reasoning_models=True)
    states = {item["label"]: item["value"] for item in view["states"]}
    assert states == {
        "First rate (jobs/days)": "1/6",
        "Second rate (jobs/days)": "1/12",
        "Combined rate (jobs/days)": "1/4",
        "Completion time (days)": "4",
    }
    contrast = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)["contrast"]
    assert contrast[-1] == {"label": "Completion time (days)", "value": "3"}


class TestCombinedWorkUnits(unittest.TestCase):
    def test_sum_rates_then_invert_with_explicit_unit(self):
        test_combined_work_trace_preserves_job_rate_time_units()


def test_pipes_net_rate_and_fill_time_keep_tank_units():
    package = _load("aptitude.pipes_cisterns.01")
    assert package is not None
    view = teaching_view(package.activities[2].parameters, reveal_reasoning_models=True)
    states = {item["label"]: item["value"] for item in view["states"]}
    assert states == {
        "Inflow (tank/hour)": "1/6",
        "Outflow (tank/hour)": "-1/12",
        "Net rate (tank/hour)": "1/12",
        "Fill time (hours)": "12",
    }


class TestPipesRateUnits(unittest.TestCase):
    def test_net_tank_rate_inverts_to_fill_hours(self):
        test_pipes_net_rate_and_fill_time_keep_tank_units()


def test_percentage_qualifier_separates_percent_from_percentage_points():
    package = _load("verbal.prism.qualifier.01")
    assert package is not None
    feel = package.activities[0]
    step = {"id": "prism-preview.qualifier_feel", "title": "Feel", "simulation_parameters": feel.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "A sample rate is not everyone", "selected_option_id": "no"})
    assert error is None
    assert not any("Evidence status" in str(frame) for frame in state["view"]["evidence_frames"])

    broken = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)["evidence_frames"]
    annotations = broken[1:]
    statuses = [frame["cells"][2]["value"] for frame in annotations]
    reasons = [frame["cells"][3]["value"] for frame in annotations]
    assert statuses == ["Supported", "Supported", "Contradicted"]
    assert "30 percentage points" in reasons[1]
    assert "300%" in reasons[2]
    assert "A 30 percentage-point difference is not a 30% relative increase." in reasons[2]


class TestQualifierArithmetic(unittest.TestCase):
    def test_break_models_percentage_points_and_relative_change(self):
        test_percentage_qualifier_separates_percent_from_percentage_points()


def test_vocabulary_context_explains_option_evidence_and_break_counterfactual():
    package = _load("verbal.vocabulary_context.01")
    assert package is not None
    feel = package.activities[0]
    step = {"id": "prism-preview.vocabulary_feel", "title": "Feel", "simulation_parameters": feel.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "Context matters", "selected_option_id": "yes"})
    assert error is None
    assert not any("Evidence status" in str(frame) for frame in state["view"]["evidence_frames"])

    revealed = teaching_view(package.activities[2].parameters, reveal_reasoning_models=True)["evidence_frames"]
    statuses = [frame["cells"][2]["value"] for frame in revealed[1:]]
    assert statuses == ["Supported", "Contradicted", "Not established"]
    broken = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)["evidence_frames"]
    contrast = [frame for frame in broken if any(cell["label"] == "Counterfactual sentence" for cell in frame["cells"])]
    assert len(contrast) == 1
    cells = {cell["label"]: cell["value"] for cell in contrast[0]["cells"]}
    assert cells["Replacement"] == "detailed"
    assert cells["Counterfactual sentence"] == "The first proposal was detailed, but the revised one specified every cost and deadline."
    assert "no longer supplies a clear opposite" in cells["Effect on clue"]


class TestVocabularyContextEvidence(unittest.TestCase):
    def test_context_option_status_and_word_swap(self):
        test_vocabulary_context_explains_option_evidence_and_break_counterfactual()


def test_multisource_memo_cross_references_readiness_and_tie_ambiguity():
    package = _load("verbal.prism.memo.01")
    assert package is not None
    feel = package.activities[0]
    step = {"id": "prism-preview.memo_feel", "title": "Feel", "simulation_parameters": feel.parameters}
    state, error = check_action(step, None, "prism_commit", {
        "prism_step_id": step["id"], "prism_response": "Deadline is not readiness", "selected_option_id": "no"})
    assert error is None
    assert not any("Interpretation" in str(frame) for frame in state["view"]["evidence_frames"])

    hidden = teaching_view(package.activities[2].parameters)["evidence_frames"]
    assert not any(any(cell["label"] in {"Interpretation", "Conclusion"} for cell in frame["cells"]) for frame in hidden)
    predicted = teaching_view(package.activities[2].parameters, reveal_reasoning_models=True)["evidence_frames"]
    interpretations = [frame for frame in predicted if any(cell["label"] == "Interpretation" for cell in frame["cells"])]
    assert len(interpretations) == 3
    assert "readiness is unknown" in interpretations[2]["cells"][3]["value"]
    summary = [cell["value"] for frame in predicted for cell in frame["cells"] if cell["label"] == "Conclusion"]
    assert summary == ["A is confirmed ready. C is due tomorrow but readiness is unknown, so do not assume it is ready."]

    broken = teaching_view(package.activities[4].parameters, reveal_reasoning_models=True)["evidence_frames"]
    summary = [cell["value"] for frame in broken for cell in frame["cells"] if cell["label"] == "Conclusion"]
    assert summary == ["A and C are both due tomorrow and ready. Without a tie rule, the memo does not select one unique order."]


class TestMemoCrossReference(unittest.TestCase):
    def test_unknown_readiness_and_nonunique_break_are_preserved(self):
        test_multisource_memo_cross_references_readiness_and_tie_ambiguity()


def test_unpublished_preview_requires_the_nonproduction_feature_flag():
    from unittest.mock import patch

    slug = "prism-preview.verbal.prism.memo.01"
    with patch("app.content.lesson_access.preview_enabled", return_value=False):
        assert resolve_preview(slug) is None
    with patch("app.content.lesson_access.preview_enabled", return_value=True):
        lesson = resolve_preview(slug)

    assert lesson is not None
    assert len(lesson["steps"]) == 7
    assert all(not step.get("scored") and step.get("assessment_ref") is None for step in lesson["steps"])


class TestPrismPreviewGate(unittest.TestCase):
    def test_unpublished_candidate_is_feature_flag_gated_and_formative(self):
        test_unpublished_preview_requires_the_nonproduction_feature_flag()


def test_verbal_candidate_views_keep_answer_annotations_behind_reveal_boundary():
    hidden_markers = {"Supported", "Contradicted", "Not established"}
    checked = 0
    for file in sorted(ROOT.glob("*.json")):
        if not file.stem.startswith(("english.", "verbal.")):
            continue
        package = _load(file.stem)
        assert package is not None
        for activity in package.activities:
            view = teaching_view(activity.parameters)
            rendered = str(view)
            assert not any(marker in rendered for marker in hidden_markers), file.stem
            assert "Interpretation" not in rendered, file.stem
            assert "Conclusion" not in rendered, file.stem
            assert "Truthful, conditional acknowledgment" not in rendered, file.stem
            checked += 1
    assert checked > 0


class TestVerbalRevealBoundary(unittest.TestCase):
    def test_all_current_verbal_candidates_hide_answer_annotations_until_reveal(self):
        test_verbal_candidate_views_keep_answer_annotations_behind_reveal_boundary()


def test_stage_hints_follow_their_own_models_and_examples():
    combinations = _load("aptitude.combinations.01").activities[5]
    assert combinations.parameters["model_inputs"]["n"] == 7
    assert "7×6×5" in combinations.hints[1]
    assert teaching_view(combinations.parameters, reveal_reasoning_models=True)["states"][-1]["value"] == "35"

    fractions = _load("aptitude.fractions.decimals.01").activities[5]
    assert fractions.parameters["model_inputs"]["fractions"] == [[3, 4], [2, 5]]
    assert "15/20 and 8/20" in fractions.hints[1]
    assert teaching_view(fractions.parameters, reveal_reasoning_models=True)["states"][-1]["value"] == "23/20"

    circular = _load("reasoning.seating.circular.01")
    view = teaching_view(circular.activities[4].parameters, reveal_reasoning_models=True)
    assert view["count"] == 1 and view["contrasts"][0]["count"] == 2
    assert all(board["A"] == 0 and board["C"] == 2 for board in view["contrasts"][0]["boards"])
    assert "modulo four" in circular.activities[3].hints[0]

    rotation = _load("reasoning.prism.visual_rotation.01").activities[2]
    assert rotation.parameters["model_inputs"]["orientation_model"]["start_degrees"] == 0
    assert "Start at 0°" in rotation.hints[0]

    qualifier = _load("verbal.prism.qualifier.01")
    for activity in qualifier.activities[:4]:
        assert "10% baseline" not in " ".join(activity.hints)
        assert "10%" not in activity.parameters["model_inputs"]["passage"]

    vocabulary = _load("verbal.vocabulary_context.01")
    for activity in vocabulary.activities[1:5]:
        assert "tranquil" not in " ".join(activity.hints).lower()
        assert "vague" in activity.parameters["model_inputs"]["passage"]

    reading = _load("english.reading_comp.02").activities[4]
    assert "Change 'did not measure'" not in reading.parameters["prompt"]
    assert "contradict" in " ".join(reading.hints)


def test_paragraph_transfer_supplies_sentences_and_linked_order():
    activity = _load("english.para_jumbles.01").activities[5]
    model = activity.parameters["model_inputs"]
    assert set(model["sentences"]) == {"A", "B", "C", "D"}
    view = teaching_view(activity.parameters, reveal_reasoning_models=True)
    candidates = [frame for frame in view["evidence_frames"] if frame["caption"].startswith("Constraint-compatible candidate")]
    assert len(candidates) == 1
    assert candidates[0]["cells"][0]["value"] == "C → B → A → D"
    assert "does not prove semantic coherence" in candidates[0]["cells"][1]["value"]


def test_qualifier_does_not_treat_unasked_reasons_as_logically_disproved():
    package = _load("verbal.prism.qualifier.01")
    for activity in (package.activities[0], package.activities[1], package.activities[2], package.activities[3], package.activities[6]):
        annotations = activity.parameters["model_inputs"]["evidence_annotations"]
        reason_claim = next(item for item in annotations if item["claim"] == "The survey established why they chose A.")
        assert reason_claim["status"] == "Not established"
        assert reason_claim["evidence"] in activity.parameters["model_inputs"]["passage"]


def test_memo_predict_concludes_only_the_stated_priority_and_parts_facts():
    activity = _load("verbal.prism.memo.01").activities[2]
    assert "confirmed ready parts" in activity.parameters["prompt"]
    frames = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    interpretations = [cell["value"] for frame in frames for cell in frame["cells"] if cell["label"] == "Interpretation"]
    assert "The order matches the due-date priority and its parts are confirmed ready." in interpretations
    assert not any("can be started" in value for value in interpretations)


def test_paragraph_transfer_does_not_show_a_completed_order_before_reveal():
    activity = _load("english.para_jumbles.01").activities[5]
    hidden = teaching_view(activity.parameters)["evidence_frames"]
    shown = str(hidden)
    assert "C → B → A → D" not in shown
    assert "C precedes B" not in shown
    assert len(hidden) == 2
    revealed = teaching_view(activity.parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert any("C → B → A → D" in str(frame) for frame in revealed)


def test_reference_percentage_preview_repairs_without_claiming_independent_mastery():
    activity = _load("aptitude.successive_percentage.01").activities[2]
    step = {"id": "prism-preview.reference_predict", "title": "Predict", "simulation_parameters": activity.parameters}
    initial = {"prism_step_id": step["id"], "prism_response": "I applied both changes to the starting amount", "prism_numeric": "100"}
    state, error = check_action(step, None, "prism_commit", initial)
    assert error is None and state["phase"] == "probe"
    assert state["view"]["diagnostic"]["options"] == ["100", "120"]
    assert check_action(step, state, "prism_probe", {**initial, "prism_numeric": "999"})[1] == "prism_probe_option_required"
    repaired, error = check_action(step, state, "prism_probe", initial)
    assert error is None and repaired["view"]["probe_outcome"] == "supported_original_base"
    assert repaired["view"]["retest"] == {"base": "240", "rates": ["25", "-10"]}
    assert repaired["view"]["retest"]["base"] != str(activity.parameters["base_value"])
    completed, error = check_action(step, repaired, "prism_retest", {**initial, "prism_numeric": "270"})
    assert error is None and completed["phase"] == "reviewed"
    assert "not independent evidence" in completed["view"]["message"]
    assert not {"mastery", "reward", "assessment_result"}.intersection(completed)

    unclassified, error = check_action(step, None, "prism_commit", {**initial, "prism_numeric": "42"})
    assert error is None
    uncertain, error = check_action(step, unclassified, "prism_probe", initial)
    assert error is None and uncertain["view"]["probe_outcome"] == "uncertain"


def test_percentage_zero_initial_change_keeps_probe_diagnosis_uncertain():
    parameters = {"problem_type": "successive_percentage", "base_value": 100, "first_change": 0, "second_change": -20}
    step = {"id": "prism-preview.zero_change", "title": "Predict", "simulation_parameters": parameters}
    payload = {"prism_step_id": step["id"], "prism_response": "I am unsure", "prism_numeric": "100"}
    state, error = check_action(step, None, "prism_commit", payload)
    assert error is None and state["view"]["diagnostic"]["options"] == ["100"]
    followup, error = check_action(step, state, "prism_probe", payload)
    assert error is None and followup["view"]["probe_outcome"] == "uncertain"
    assert "original and current bases are equal" in followup["view"]["message"]
    assert "not independent evidence" in check_action(step, followup, "prism_retest", {**payload, "prism_numeric": "270"})[0]["view"]["message"]


def test_prism_candidates_reference_known_canonical_skills():
    from app.services.skill_taxonomy import all_canonical_ids

    canonical = all_canonical_ids()
    assert canonical
    for file in PACKAGES:
        package = _load(file.stem)
        assert package is not None
        assert package.skill_id in canonical, file.stem
        assert set(package.prerequisites).issubset(canonical), file.stem


def test_quantitative_transfer_examples_have_exact_worked_results():
    """Fixed authored examples, checked as formative traces rather than grading keys."""
    expected = {
        "aptitude.algebra.01": {"First root": "2", "Second root": "5"},
        "aptitude.averages.weighted.01": {"Combined mean": "21"},
        "aptitude.combinations.01": {"Unordered selections": "35"},
        "aptitude.combined_work.01": {"Completion time (days)": "6"},
        "aptitude.compound_interest.01": {"Balance after period 3": "9261/4"},
        "aptitude.data_interpretation.01": {"East pass percent": "80", "West pass percent": "160/3"},
        "aptitude.fractions.decimals.01": {"Sum": "23/20"},
        "aptitude.geometry.mensuration.01": {"Perimeter": "26", "Area": "36"},
        "aptitude.hcf_lcm.01": {"Least common multiple": "105"},
        "aptitude.mixtures.alligation.01": {"Combined concentration (percent)": "14"},
        "aptitude.pipes_cisterns.01": {"Fill time (hours)": "12"},
        "aptitude.prism.ages.01": {"Older age": "28"},
        "aptitude.prism.coordinate.01": {"Distance": "10", "Midpoint x": "1", "Midpoint y": "5"},
        "aptitude.prism.partnership.01": {"First share": "600", "Second share": "600"},
        "aptitude.prism.plane_geometry.01": {"Hypotenuse": "15"},
        "aptitude.prism.powers.01": {"Power": "1/25"},
        "aptitude.prism.progression.01": {"Nth term": "3"},
        "aptitude.prism.strategy.01": {"After discount": "4482/5"},
        "aptitude.probability.without_replacement.01": {"Both red probability": "1/7"},
        "aptitude.profit_loss.01": {"Profit percent": "-10"},
        "aptitude.ratios.proportions.01": {"First share": "45", "Second share": "105"},
        "aptitude.speed_distance.01": {"Average speed (km/h)": "80/3"},
        "aptitude.successive_percentage.01": {"Original quantity": "200"},
        "aptitude.trains_boats.01": {"Seconds": "20"},
    }
    for lesson_id, target in expected.items():
        package = _load(lesson_id)
        assert package is not None
        view = teaching_view(package.activities[5].parameters, reveal_reasoning_models=True)
        actual = {state["label"]: state["value"] for state in view["states"]}
        assert all(actual.get(label) == value for label, value in target.items()), lesson_id


def test_percentage_return_states_shortcut_conditions():
    activity = _load("aptitude.successive_percentage.01").activities[6]
    shortcut = next(hint for hint in activity.hints if hint.startswith("Shortcut:"))
    assert "same r%" in shortcut
    assert "updated amount" in shortcut
    assert "(r² ÷ 100) percent of the original amount" in shortcut
    assert "0 ≤ r ≤ 100" in shortcut
    assert any(hint.startswith("Alternative:") for hint in activity.hints)


def test_percentage_return_explains_noninvertible_full_decrease():
    activity = _load("aptitude.successive_percentage.01").activities[6]
    assert any("100% decrease" in hint and "cannot be recovered uniquely" in hint for hint in activity.hints)


def test_percentage_preview_respects_environment_and_quarantine(monkeypatch):
    from types import SimpleNamespace
    from app.content import lesson_access, curriculum_quarantine

    monkeypatch.setattr(lesson_access, "get_settings", lambda: SimpleNamespace(
        ENABLE_UNRELEASED_LESSON_PREVIEW=True, APP_ENVIRONMENT="production"))
    assert lesson_access.preview_enabled() is False
    assert resolve_preview("prism-preview.aptitude.successive_percentage.01") is None

    monkeypatch.setattr(lesson_access, "get_settings", lambda: SimpleNamespace(
        ENABLE_UNRELEASED_LESSON_PREVIEW=True, APP_ENVIRONMENT="staging"))
    assert lesson_access.preview_enabled() is True
    monkeypatch.setattr(curriculum_quarantine, "is_servable", lambda _lesson_id: False)
    assert resolve_preview("prism-preview.aptitude.successive_percentage.01") is None


def test_mixture_equal_concentration_exception_to_unequal_weights():
    package = _load("aptitude.mixtures.alligation.01")
    assert package is not None
    states = quantitative_model("mixture", {"volumes": [2, 7], "concentrations": [30, 30], "volume_unit": "L"})
    assert next(state["value"] for state in states if state["label"] == "Combined concentration (percent)") == "30"
    assert "both concentrations are equal" in package.activities[6].hints[1]


def test_data_sufficiency_rejects_inconsistent_statement_set():
    parameters = {
        "presentation_recipe": "reasoning_evidence",
        "model_inputs": {
            "domain": "positive integers", "variables": ["x", "y"], "query": "x",
            "statements": ["x+y=2", "y=2"],
            "sufficiency_model": {
                "domain": "positive_integers", "variables": ["x", "y"], "query": "x",
                "statements": [{"kind": "sum_equals", "left": "x", "right": "y", "total": 2},
                               {"kind": "equals", "variable": "y", "value": 2}],
            },
        },
    }
    frames = teaching_view(parameters, reveal_reasoning_models=True)["evidence_frames"]
    assert frames[-1]["cells"][2]["value"] == "No positive-integer assignment satisfies this statement set."
    assert frames[-1]["visual"]["rows"] == []
    assert "at least one assignment" in _load("reasoning.data_sufficiency.01").activities[2].hints[1]


def test_vocabulary_transfer_counterclaim_uses_conflicting_noise_evidence():
    activity = _load("verbal.vocabulary_context.01").activities[5]
    annotations = activity.parameters["model_inputs"]["evidence_annotations"]
    contradiction = next(item for item in annotations if item["status"] == "Contradicted")
    assert contradiction["claim"] == "In this sentence, tranquil means loud."
    assert "quiet" in contradiction["evidence"]
    assert "quiet-atmosphere" in contradiction["rationale"]


def test_percentage_candidate_flags_proposed_probe_and_guided_practice_reuse():
    package = _load("aptitude.successive_percentage.01")
    assert package is not None
    metadata = package.personalization_metadata["golden_candidate"]
    probe = metadata["diagnostic_candidate"]["base_selection_probe"]
    authored = probe["scenario"]
    step = {"id": "prism-preview.exposure", "title": "Predict", "simulation_parameters": package.activities[2].parameters}
    payload = {"prism_step_id": step["id"], "prism_response": "same starting base", "prism_numeric": "100"}
    state, error = check_action(step, None, "prism_commit", payload)
    assert error is None
    repaired, error = check_action(step, state, "prism_probe", payload)
    assert error is None
    guided = repaired["view"]["retest"]
    same_scenario = (guided["base"] == str(authored["base_value"]) and
                     guided["rates"] == [str(authored["first_change"]), str(authored["second_change"])])
    if same_scenario:
        assert "do not reserve" in probe["exposure_warning"]
        assert metadata["fresh_retest"]["status"] == "BLOCKED"


def test_percentage_misconception_reference_is_known_but_not_bound_as_evidence():
    from app.services.misconception_intelligence import MISCONCEPTIONS

    package = _load("aptitude.successive_percentage.01")
    metadata = package.personalization_metadata
    diagnostic = metadata["golden_candidate"]["diagnostic_candidate"]
    identifier = diagnostic["existing_misconception_id"]
    assert identifier == "aptitude.percentage_base"
    assert MISCONCEPTIONS[identifier].subject == "aptitude"
    assert MISCONCEPTIONS[identifier].alternative_explanations
    assert diagnostic["status"] == "BLOCKED_PENDING_REVIEWED_PROBE_BINDING"
    assert metadata["independent_assessment_eligible"] is False
    assert all(not activity.scored and activity.assessment_ref is None for activity in package.activities)
