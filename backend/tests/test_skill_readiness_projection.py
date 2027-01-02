from app.services.skill_assessment import project_readiness, summarize_skill_progress


def skill(name, probability, status):
    return {
        "skill_id": name,
        "name": name,
        "mastery_probability": probability,
        "mastery_level": "beginner",
        "status": status,
    }


def test_unassessed_high_probability_is_not_mastery_or_readiness():
    skills = [skill("coding.variables", 0.95, "insufficient_evidence")]
    assert summarize_skill_progress(skills) == {
        "mastered": 0, "developing": 0, "not_assessed": 1, "assessed_skills": 0,
    }
    result = project_readiness("learner", skills)
    assert result["overall_readiness"] is None
    assert result["readiness_level"] == "not_assessed"
    assert result["skills"][0]["score"] is None


def test_readiness_aggregates_assessed_skills_across_domains_only():
    skills = [
        skill("coding.variables", 0.95, "insufficient_evidence"),
        skill("dsa.arrays", 0.90, "mastered"),
        skill("aptitude.quantitative", 0.10, "developing"),
    ]
    result = project_readiness("learner", skills)
    assert result["overall_readiness"] == 50.0
    assert result["readiness_level"] == "beginner"
    assert result["assessed_skills"] == 2
    assert summarize_skill_progress(skills) == {
        "mastered": 1, "developing": 1, "not_assessed": 1, "assessed_skills": 2,
    }


def test_empty_readiness_is_unknown():
    result = project_readiness("learner", [])
    assert result["overall_readiness"] is None
    assert result["assessed_skills"] == 0
    assert result["distinct_skills"] == 0
