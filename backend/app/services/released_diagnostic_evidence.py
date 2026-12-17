"""Bridge reserved assessment grading to the diagnostic policy.

A draft catalog entry never authorizes a release. Callers must obtain the
private question through the live question_store release gate in their
transaction and accept canonical independent learning evidence first.
"""
from app.data.discriminating_probes import MODELS, PROBES, ALL_PROBES
from app.services.discriminating_evidence import Evidence, State, classify, next_action


def matched_probe(question, skill_id):
    probe = ALL_PROBES.get(question.get("id"))
    if probe is None:
        return None
    if (question.get("trust_status") != "TRUSTED"
            or question.get("serving_status") != "PUBLISHED"
            or question.get("assessment_only") is not True
            or question.get("format") != "single"
            or question.get("skill_id") != skill_id):
        return None
    code = probe.id.rsplit(".v1.", 1)[0]
    model = MODELS[code]
    # Until the canonical skill mapping is reviewed, the model is not eligible.
    if not model.suggested_skill_id or model.suggested_skill_id != skill_id:
        return None
    opts = question.get("options")
    correct = question.get("correct_index")
    if (not isinstance(opts, list) or len(opts) != 3
            or set(opts) != {probe.correct, probe.misconception, probe.other}
            or question.get("question") != probe.prompt
            or type(correct) is not int or not 0 <= correct < len(opts)
            or opts[correct] != probe.correct
            or question.get("version") != probe.version):
        return None
    return probe


def observation_for_release(question, option_id, learner_id, skill_id):
    probe = matched_probe(question, skill_id)
    if probe is None or probe.purpose == "repair":
        return None
    if not isinstance(option_id, str) or option_id not in {"0", "1", "2"}:
        return None
    code = probe.id.rsplit(".v1.", 1)[0]
    opts = question["options"]
    return Evidence(str(learner_id), skill_id, code, probe.id, probe.version,
                    probe.grade(opts[int(option_id)]), probe.purpose,
                    True, True, True, True)


def summarize(learner_id, skill_id, code, observations):
    state = classify(str(learner_id), skill_id, code, observations)
    result = {"misconception_id": code, "state": state.value,
              "next_action": next_action(state)}
    model = MODELS.get(code)
    if state == State.CONFIRMED and model is not None and model.suggested_skill_id == skill_id:
        result["targeted_explanation"] = model.explanation
        result["repair_activity"] = model.repair
    return result
