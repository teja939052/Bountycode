from types import SimpleNamespace
from uuid import uuid4
from app.services.evidence_aggregate import independent_summary

def attempt(qid, passed=True, evidence_type="independent", **meta):
    return SimpleNamespace(question_id=qid,passed=passed,evidence_type=evidence_type,
        encounter_id=uuid4(),assessment_session_id=uuid4(),attempt_number=1,
        attempt_metadata={"server_graded":True,"trust_status":"TRUSTED","difficulty":"medium",**meta})

def test_first_attempt_and_distinct_question_only():
    rows=[attempt("q1",False),attempt("q1"),attempt("q2",evidence_type="assisted"),
          attempt("q3",server_graded=False),attempt("q4",trust_status="verified"),attempt("q5")]
    result=independent_summary(rows)
    assert result["distinct_questions"]==2
    assert result["correct"]==1
    assert result["score"]==5
    assert [o["question_id"] for o in result["observations"]]==["q1","q5"]
    assert result["observations"][0]["correct"] is False

def test_missing_encounter_is_not_independent():
    row=attempt("q")
    row.encounter_id=None
    assert independent_summary([row])["distinct_questions"]==0

def test_level_5_requires_transfer_and_retention():
    rows=[attempt(str(i)) for i in range(20)]
    assert independent_summary(rows)["level"]==4
    for r in rows[:5]:r.attempt_metadata["transfer_verified"]=True
    for r in rows[:3]:r.attempt_metadata["retention_verified"]=True
    # Bare legacy flags do not grant mastery.
    assert independent_summary(rows)["level"]==4
    for i,r in enumerate(rows[:8]):
        kind="transfer" if i<5 else "retention"
        context=f"application-{i}" if i<5 else "source"
        r.attempt_metadata.update(source="released_assessment",cognitive_check={
            "version":"cognitive-check-v1","kind":kind,"component":"dsa.arrays.max",
            "context":context,"source_context":"source","family":f"family-{i}",
            "anchors":["a","b"],"reserved_at":"2026-12-10T00:00:00+00:00",
            "anchor_at":"2026-10-01T00:00:00+00:00",
            "delay_days":None if i<5 else (7,21,45)[i-5]},
            transfer_verified=i<5,retention_verified=i>=5)
    assert independent_summary(rows)["level"]==5
    rows[1].attempt_metadata["cognitive_check"]["context"]="application-0"
    assert independent_summary(rows)["transfer"]==4
    assert independent_summary(rows)["level"]==4

def test_competence_requires_weighted_evidence():
    assert independent_summary([attempt(str(i),difficulty="easy") for i in range(6)])["level"]==2
    assert independent_summary([attempt(str(i)) for i in range(6)])["level"]==3
