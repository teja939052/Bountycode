import gzip
import json
from collections import Counter
from pathlib import Path
from scripts.build_question_visual_drafts import neutral,solution
from scripts.question_visual_rollout import ROOT,records
from scripts.parametric_review_handoff import source_blob
from app.services.question_release import digest
from app.services.practice_visuals import frame


def test_neutral_never_copies_answer_or_hidden_test_data():
    q={"question":"Complete the sequence 1, 2, 3, __.","correct_answer":"SECRET",
       "solution":"SECRET","hidden_tests":[{"input":"SECRET"}]}
    kind,frames=neutral(q,"logical")
    assert kind=="authored_sequence"
    assert [c["value"] for c in frames[0]["cells"]]==["1","2","3"]
    assert "SECRET" not in str(frames)


def test_explicit_source_reasoning_is_not_computed_or_invented():
    q={"question":"Start at 2. Add 3.","explanation":"Add 3 to 2. The result is 5.","correct_answer":"5"}
    kind,frames=solution(q,"quant")
    assert kind=="authored_reasoning_sequence" and len(frames)==2
    assert frames[0]["cells"][0]["value"]=="Add 3 to 2."
    assert frames[1]["cells"][0]["value"]=="The result is 5."


def test_bundle_is_exact_source_bound_and_all_drafts_stay_unpublished():
    path=ROOT/"app/data/intake/cresnel_v1/question_visual_drafts/rollout_v1.json.gz"
    with gzip.open(path,"rt",encoding="utf-8") as f:
        bundle=json.load(f)
    checkpoint=json.loads((ROOT.parent/"docs/content/production-rollout/QUESTION_VISUAL_DRAFT_CHECKPOINT.json").read_text())
    assert bundle["publication_authorized"] is False
    assert bundle["counts"]==checkpoint["counts"]
    sources={}; ids=set(); count=Counter()
    for batch,manifest in zip(bundle["batches"],checkpoint["batches"],strict=True):
        assert batch["batch"]==manifest["batch"]
        assert len(batch["items"])==manifest["items"]
        assert digest(batch["items"])==manifest["sha256"]
        for row in batch["items"]:
            name=row["source"]
            if name not in sources:
                raw=(ROOT/name).read_bytes()
                sources[name]=(source_blob(raw),records(json.loads(raw.decode("utf-8-sig"))))
            blob,items=sources[name]
            q=items[row["source_index"]]
            assert row["id"]==q["id"] and row["id"] not in ids
            ids.add(row["id"])
            assert blob==row["source_blob"] and digest(q)==row["source_sha256"]
            assert row["review_status"]=="UNVERIFIED" and row["publication_authorized"] is False
            assert row["execution_verified"] is False
            assert (row["neutral_kind"],row["neutral_frames"])==neutral(q,row["domain"])
            assert (row["solution_kind"],row["solution_frames"])==solution(q,row["domain"])
            for frames in (row["neutral_frames"],row["solution_frames"]):
                assert frames and all(frame(f) is not None for f in frames)
            count[row["solution_kind"]]+=1
    assert len(ids)==5156
    assert count["interview_response_scaffold"]==255


def test_recovered_interview_prompts_have_no_company_or_grading_claims():
    from scripts.recover_interview_candidates import recover, QUOTAS
    existing=[]
    for p in ("app/data/interview_practice_bank.json","app/data/intake/interview_depth_batch_01.json"):
        existing.extend(records(json.loads((ROOT/p).read_text())))
    data=json.loads((ROOT/"app/data/intake/interview_recovery_batch_02.json").read_text())
    assert data["release_status"]=="UNVERIFIED_UNPUBLISHED"
    questions=data["questions"]
    assert questions==recover(existing)
    assert len({q["question"].casefold().strip() for q in questions})==255
    assert Counter(q["sub_topic"] for q in questions)==QUOTAS
    for q in questions:
        assert q["companies"]==[] and q["trust_status"]=="UNVERIFIED"
        assert q["serving_status"]=="UNPUBLISHED" and "correct_answer" not in q
        assert "skill_id" not in q
