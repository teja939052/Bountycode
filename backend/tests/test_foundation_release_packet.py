"""Release boundary regression using actual checked-in source, not production approvals."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import pytest
from app.content.curriculum.registry import LESSON_REGISTRY
from app.content.lesson_release import approved_projection, lesson_digest
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.services.question_release import resolve_release, public_question
from app.services.question_store import get_source_question
from scripts.foundation_review_packet import BANK, SLUGS, build_packet


def fixture_approval(raw):
    return {"lesson_id":raw["lesson_id"],"version":str(raw["version"]),"skill_id":raw["skill_id"],
            "source_sha256":lesson_digest(raw),"decision":"APPROVED",
            "reviewer":"ISOLATED TEST FIXTURE ONLY","review_evidence":"runtime test; not actual approval",
            "reviewed_at":"2026-12-06"}


@pytest.mark.parametrize("slug",SLUGS)
def test_actual_lesson_release_projection(slug):
    raw = LESSON_REGISTRY[slug]
    before = deepcopy(raw)
    assert not lesson_available(raw,slug)
    approved = approved_projection(raw,slug,fixture_approval(raw))
    assert lesson_available(approved,slug)
    assert raw == before
    dto = public_lesson_content(adapt_for_lesson_player(approved,slug))
    assert dto["skill_id"]=="coding.variables"
    assert any(s["step_id"].endswith(":transfer") for s in dto["steps"])
    assert all("correct_index" not in q for q in dto["assessment"]["questions"])
    stale = {**raw,"description":"changed after review"}
    assert not lesson_available(approved_projection(stale,slug,fixture_approval(raw)),slug)


def test_actual_candidate_bank_and_answer_outputs():
    packet=build_packet()
    assert len(packet["lessons"])==6 and len(packet["questions"])==12
    assert sum(q["assessment_only"] for q in packet["questions"])==10
    assert len({q["family"] for q in packet["questions"]})==12
    assert packet["publication_authorized"] is False
    for item in packet["questions"]:
        raw=get_source_question(BANK,item["id"])
        assert raw is not None and raw["review_state"]=="unverified"
        meta={"question_id":item["id"],"trust_status":"UNVERIFIED","serving_status":"UNPUBLISHED",
              "is_active":True,"content_hash":item["source_sha256"],"canonical_skill_id":item["skill_id"],
              "content_version":item["version"],"estimated_minutes":item["estimated_minutes"]}
        assert resolve_release(raw,meta) is None
        # These release flags are isolated test inputs, never production attestation.
        meta.update(trust_status="TRUSTED",serving_status="PUBLISHED")
        q=resolve_release(raw,meta)
        assert q is not None
        assert resolve_release(raw,{**meta,"canonical_skill_id":"coding.types"}) is None
        assert resolve_release(raw,{**meta,"content_version":"changed"}) is None
        assert resolve_release(raw,{**meta,"estimated_minutes":3}) is None
        assert "correct_index" not in public_question(q)
        code=raw["question"].split("\n\n",1)[1]
        # Only the explicitly authored fixed fixture programs in this nominated
        # bank run here, never student-submitted code.
        run=subprocess.run([sys.executable,"-I","-S","-c",code],text=True,capture_output=True,timeout=2,check=True)
        assert run.stdout.strip()==q["options"][q["correct_index"]]
