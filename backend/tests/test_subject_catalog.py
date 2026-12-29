from app.services.subject_catalog import summarize_subject
from app.services.question_release import matches_skill_domain
from app.services.skill_taxonomy import CANONICAL_SKILL_DOMAINS


def row(id, skill, **kw):
    return {"id":id, "skill_id":skill, "format":"single", "trust_status":"TRUSTED",
            "serving_status":"PUBLISHED", "companies":["tcs"], **kw}


def test_subject_filter_matches_canonical_namespace_not_company_or_topic():
    assert matches_skill_domain("reasoning.syllogisms","reasoning")
    assert not matches_skill_domain("aptitude.reasoning","reasoning")
    assert not matches_skill_domain("reasoning_fake.syllogisms","reasoning")
    assert not matches_skill_domain("reasoning","reasoning")
    assert not matches_skill_domain(None,"reasoning")


def test_subject_summary_excludes_duplicates_drafts_other_domains_and_non_mcq():
    skill="aptitude.percentage_fundamentals"
    a=row("a",skill)
    rows=[a,a,row("b",skill,companies=["tcs","infosys"]),
          row("draft",skill,trust_status="DRAFT"),row("other","verbal.grammar"),
          row("retired",skill,serving_status="REVOKED"),row("code",skill,format="coding")]
    result=summarize_subject("aptitude",rows)
    item=next(s for s in result["skills"] if s["skill_id"]==skill)
    assert item["released_questions"]==2 and item["company_tags"]==2
    assert result["total_released_questions"]==2
    assert len(result["skills"])==len(CANONICAL_SKILL_DOMAINS["aptitude"])
    assert "not verified employer exam frequency" in result["basis"]


def test_empty_release_still_shows_canonical_subject_topics_without_claims():
    for domain in ("aptitude","reasoning","verbal"):
        result=summarize_subject(domain,[])
        assert result["skills"] and result["total_released_questions"]==0
        assert all(x["released_questions"]==0 and x["company_tags"]==0 for x in result["skills"])


def test_unsupported_subject_rejected():
    try:
        summarize_subject("unknown",[])
    except ValueError:
        return
    raise AssertionError("Unsupported subject accepted")


def test_released_public_projection_feeds_subject_summary_without_private_answers():
    from app.services.question_release import digest, resolve_release, public_question
    raw={"id":"reference-demo","type":"aptitude","topic":"percentages","difficulty":"easy",
         "question":"What is 20% of 50?","options":["10","20"],"correct_index":0,
         "correct_answer":"10","explanation":"Private reasoning","companies":["tcs"]}
    meta={"question_id":raw["id"],"trust_status":"TRUSTED","serving_status":"PUBLISHED",
          "is_active":True,"content_hash":digest(raw),"content_version":"v1",
          "canonical_skill_id":"aptitude.percentage_fundamentals","estimated_minutes":5}
    released=resolve_release(raw,meta)
    assert released is not None
    public=public_question(released)
    assert "correct_answer" not in public and "explanation" not in public
    assert summarize_subject("aptitude",[public])["total_released_questions"]==1
    assert resolve_release(raw,{**meta,"serving_status":"REVOKED"}) is None
