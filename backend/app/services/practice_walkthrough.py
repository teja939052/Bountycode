"""Post-answer teaching projection; never an independent assessment or runtime trace."""
from copy import deepcopy
from app.services.cognitive_lab import text
from app.services.practice_visuals import frame

VERSION = "practice-walkthrough-v1"
MAX_FRAMES = 80


def validate_walkthrough(raw, answer, *, expected_status="HUMAN_REVIEWED"):
    required = {"version", "review_status", "title", "answer", "frames", "complexity"}
    if not isinstance(raw, dict) or not required <= set(raw) <= required | {"source", "program"}:
        return None
    if (raw["version"] != VERSION or raw["review_status"] != expected_status
            or not text(raw["title"], 120) or not text(raw["answer"], 500)
            or raw["answer"] != answer):
        return None
    frames = raw["frames"]
    if not isinstance(frames, list) or not 2 <= len(frames) <= MAX_FRAMES:
        return None
    source = raw.get("source")
    if "source" in raw:
        if (not isinstance(source, dict) or set(source) != {"language", "code"}
                or source["language"] not in ("c", "cpp", "python", "java")
                or not text(source["code"], 20_000) or source["code"].count("\n") >= 500):
            return None
        line_count = source["code"].count("\n") + 1
        for f in frames:
            if (not isinstance(f,dict) or type(f.get("source_line")) is not int
                    or not 1 <= f["source_line"] <= line_count
                    or frame({k:v for k,v in f.items() if k != "source_line"}) is None):
                return None
    elif any(frame(f) is None for f in frames):
        return None
    program = raw.get("program")
    if "program" in raw:
        # Separate full runnable program, never assume a source excerpt is executable.
        if (not isinstance(program, dict) or set(program) != {"language", "code", "illustrative_output"}
                or program["language"] not in ("c", "cpp", "python", "java")
                or not text(program["code"], 20_000) or program["code"].count("\n") >= 500
                or not isinstance(program["illustrative_output"], str)
                or len(program["illustrative_output"]) > 4000
                or (source is not None and source["language"] != program["language"])):
            return None
    complexity = raw["complexity"]
    if complexity is not None:
        if not isinstance(complexity, dict) or set(complexity) != {"time", "space", "assumptions"}:
            return None
        if not all(text(complexity[k], 240) for k in complexity):
            return None
    return {"version": VERSION, "title": raw["title"], "frames": deepcopy(frames),
            "complexity": deepcopy(complexity), "provenance": "authored_model",
            "execution_verified": False, **({"source": deepcopy(source)} if source else {}),
            **({"program": deepcopy(program)} if program else {})}


def practice_review(q, row):
    """Require a persisted accepted choice in this exact formative release."""
    if (not isinstance(q, dict) or q.get("format") != "single"
            or q.get("assessment_only") is True or "cognitive_protocol" in q
            or "cognitive_check" in q or q.get("trust_status") != "TRUSTED"
            or q.get("serving_status") != "PUBLISHED"
            or getattr(row, "completed", None) is not True
            or getattr(row, "content_version", None) != q.get("version")):
        return None
    state = getattr(row, "step_results", None)
    if not isinstance(state, dict):
        return None
    verdict, submission = state.get("verdict"), state.get("submission")
    if (not isinstance(verdict, dict) or verdict.get("status") != "accepted"
            or not isinstance(submission, dict) or not text(submission.get("operation_id"), 100)):
        return None
    return project_choice_review(q, submission.get("option_id"), verdict.get("correct"))


def project_choice_review(q, chosen, expected_correct):
    """Internal projection; callers must first authorize a persisted formative answer."""
    if (not isinstance(q, dict) or q.get("format") != "single"
            or q.get("assessment_only") is True or "cognitive_protocol" in q
            or "cognitive_check" in q or q.get("trust_status") != "TRUSTED"
            or q.get("serving_status") != "PUBLISHED"):
        return None
    options, key = q.get("options"), q.get("correct_index")
    if (not isinstance(options, list) or not 2 <= len(options) <= 10
            or not all(text(o, 4000) for o in options)
            or type(key) is not int or not 0 <= key < len(options)):
        return None

    if not isinstance(chosen, str) or chosen not in {str(i) for i in range(len(options))}:
        return None
    if expected_correct is not (chosen == str(key)):
        return None
    result = {"selected": {"id": chosen, "text": options[int(chosen)]},
              "correct": {"id": str(key), "text": options[key]}}
    # Optional authored option-specific repair feedback. A missing or malformed
    # explanation is not replaced with an inferred misconception.
    feedback = q.get("practice_option_feedback")
    if (q.get("assessment_only") is False and isinstance(feedback, dict)
            and set(feedback) == {"review_status", "by_option"}
            and feedback["review_status"] == "HUMAN_REVIEWED"
            and isinstance(feedback["by_option"], dict)
            and set(feedback["by_option"]) <= {str(i) for i in range(len(options))}
            and all(text(v, 600) for v in feedback["by_option"].values())
            and chosen in feedback["by_option"]):
        result["option_feedback"] = feedback["by_option"][chosen]
    if q.get("assessment_only") is False:
        walkthrough = validate_walkthrough(q.get("practice_walkthrough"), options[key])
        if walkthrough is not None:
            result["walkthrough"] = walkthrough
            # Both strategies must be reviewed for the same released answer.
            # Neither the neutral view nor a progressive hint can request them.
            alternative = validate_walkthrough(q.get("practice_optimized_walkthrough"), options[key])
            if (alternative and alternative["title"] != walkthrough["title"]
                    and alternative["frames"] != walkthrough["frames"]
                    and alternative["complexity"] and walkthrough["complexity"]):
                result["optimized_walkthrough"] = alternative
    return result
