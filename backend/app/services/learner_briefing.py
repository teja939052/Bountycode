"""Read-only explanation of the canonical planner's decisions, never a scheduler."""
from datetime import date
from math import isfinite
from app.services.company_lens import company_id, directory, preparation_weights
from app.services.learning_continuity import retention_priority

LANGUAGES = {"c", "cpp", "python", "java"}


def target_context(selected, language):
    """Resolve the same company/role lens used in practice, including shared-only companies."""
    if not isinstance(selected, (list, tuple)) or not isinstance(language, str) or language not in LANGUAGES:
        return []
    companies = {c["id"]: c for c in directory()}
    seen = set()
    result = []
    for item in selected:
        if not isinstance(item, dict):
            continue
        key = company_id(item.get("company_id", "")) if isinstance(item.get("company_id"), str) else ""
        row = companies.get(key)
        if not row:
            continue
        role = item.get("role_id") or ""
        # Legacy generic role is permitted only for a shared-only lens.
        if not row["roles"] and role == "general":
            role = ""
        if not isinstance(role, str) or (key, role) in seen:
            continue
        try:
            weights = preparation_weights(key, role, language)
            deadline = date.fromisoformat(item["deadline"]) if item.get("deadline") else None
        except (ValueError, TypeError):
            continue
        if not weights:
            continue
        seen.add((key, role))
        result.append({"company_id": key, "company": row["name"], "role": role,
                       "deadline": deadline, "weights": weights, "blueprint_status": row["status"]})
    return result


def evidence_state(skill):
    if not isinstance(skill, dict):
        return "not_measured", 0
    count = skill.get("distinct_questions")
    count = count if type(count) is int and count >= 0 else 0
    p = skill.get("mastery_probability")
    if (skill.get("status") == "insufficient_evidence" or count < 3
            or isinstance(p, bool) or not isinstance(p, (float, int))
            or not isfinite(p) or not 0 <= p <= 1):
        return "not_measured", count
    return ("build_foundation" if p < .45 else "develop_application" if p < .8
            else "challenge_with_transfer"), count


def briefing(*, next_action, skills, history, records, due_by_skill, repair_skills,
             day, language, budget, accounted, excluded):
    """Explain actual next activity and visible gaps; do not assert a diagnosis or invent content."""
    live = [r for r in records if r.available is True and r.trust == "TRUSTED"
            and r.publication == "PUBLISHED" and r.language in (None, language)]
    check_skills = {r.skill_id for r in live if r.kind == "assessment"}
    repair_available = {r.skill_id for r in live if r.kind == "repair"}
    due = {s for s, stamp in due_by_skill.items() if retention_priority(stamp, day) > 0}
    result = {"scope": "advisory_current_plan", "due_skills": len(due),
              "due_without_check": len(due - check_skills),
              "open_repair_skills": len(repair_skills),
              "repair_without_activity": len(set(repair_skills) - repair_available),
              "next": None}
    if next_action is None:
        if budget == 0:
            code, message = "rest", "No study time is assigned today."
        elif accounted >= budget:
            code, message = "budget_used", "Your recorded work uses today's study budget."
        elif due - check_skills:
            code, message = "review_inventory_gap", "A review is due, but a fresh released check is not available for every due skill."
        elif any(v == "prerequisites_not_met" for v in excluded.values()):
            code, message = "prerequisites_blocked", "Some activities need prerequisite evidence. No eligible next step was selected."
        else:
            code, message = "no_next_activity", "No eligible next activity was selected. Your progress has not been changed."
        result.update(status=code, message=message)
        return result
    sid = next_action.skill_id
    kind = next_action.type
    source = next((s for s in skills if isinstance(s, dict) and s.get("skill_id") == sid), None)
    level, count = evidence_state(source)
    messages = {
        "lesson": "Explore the concept and predict a result before checking the explanation.",
        "practice": "Try the question first. Use hints only when you need them, then compare the reasoning.",
        "assessment": "Answer independently. A result can add evidence; guided study alone cannot.",
        "repair": "Work through the assigned repair. A fresh independent retest is needed to verify improvement.",
        "reference_review": "Study the reference and explain it in your own words. This is not an independent grade.",
    }
    if kind == "assessment" and sid in due:
        message = "A recorded review is due. Retrieve the concept on an independent question without hints."
    else:
        message = messages.get(kind, "Follow the instructions in the selected activity.")
    result.update(status="next_activity", message=message,
                  next={"mission_id":next_action.id,"skill_id":sid,"kind":kind,
                        "evidence_state":level,"distinct_questions":count,
                        "guided_lesson_completed":sid in history["taught_skills"],
                        "guided_practice_completed":sid in history["practiced_skills"],
                        "review_due":sid in due,"repair_open":sid in repair_skills})
    return result
