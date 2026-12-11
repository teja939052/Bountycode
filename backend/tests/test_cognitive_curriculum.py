from copy import deepcopy
from pathlib import Path
import json
import pytest
from app.services.cognitive_curriculum import inventory, validate_catalogue, read_source, git_blob_sha

L="app/data/intake/test.json"
Q="app/data/test_questions.json"
SHA="a"*40
SKILL="coding.variables"
C=SKILL+".sequential_assignment"


def fixture():
    lessons=[{"slug":"lesson","version":"1","title":"Assignment","skill_id":SKILL,
              "worked_example":{"problem":"What is 2 + 3?"},
              "assessment":[{"question":"What is 2 + 3?"}]}]
    questions=[{"id":"q1","question":"What is 4 + 5?"},
               {"id":"q2","question":"What is 8 + 9?","skill_id":SKILL}]
    cat={"schema_version":1,"status":"UNVERIFIED_UNPUBLISHED",
         "components":[{"id":C,"skill_id":SKILL,"status":"PROPOSED",
                        "principle":"Read before writing","prerequisites":[]}],
         "sources":[{"path":L,"git_blob_sha":SHA,"count":1}],
         "lesson_bindings":[{"lesson_id":"lesson","lesson_version":"1","source":L,
             "title":"Assignment","skill_id":SKILL,"components":[C],
             "contract":"Sequential state","review_status":"UNVERIFIED"}],
         "question_sources":[{"path":Q,"git_blob_sha":SHA,"count":2}],
         "question_bindings":[{"question_id":q["id"],"source":Q,"skill_id":SKILL,
             "components":[C],"proposed_family":"addition-template",
             "contract":"Evaluate current values","review_status":"UNVERIFIED",
             "original_skill_binding":q.get("skill_id")} for q in questions]}
    return cat,lessons,questions


def run(cat,lessons,questions,lsha=SHA,qsha=SHA):
    return inventory(cat,[(L,lsha,lessons)],[(Q,qsha,questions)])


def test_proposals_never_authorize_release_or_assign_evidence():
    report=run(*fixture())
    assert report["published"]==0
    assert report["summary"]["proposed_lessons"]==1
    assert report["summary"]["proposed_questions"]==2
    assert report["summary"]["distinct_proposed_question_families"]==1
    assert report["questions"][0]["skill_id"] is None
    assert report["questions"][0]["proposed_skill_id"]==SKILL
    assert all(not q["publication_authorized"] and not q["assigned_components"]
               and not q["family_assigned"] for q in report["questions"])
    assert len(report["proposed_shared_question_families"])==1
    assert len(report["exact_prompt_review_groups"])==1
    assert len(report["numeric_template_review_groups"])==1


def test_source_drift_invalidates_proposals():
    report=run(*fixture(),lsha="b"*40,qsha="c"*40)
    assert report["summary"]["proposed_lessons"]==0
    assert report["summary"]["proposed_questions"]==0
    assert set(report["summary"]["drifted_or_missing_catalogue_sources"])=={L,Q}


def test_duplicate_identity_invalidates_proposal():
    cat,lessons,questions=fixture()
    report=inventory(cat,[(L,SHA,lessons)],[(Q,SHA,questions),("other",None,[questions[0]])])
    assert report["summary"]["proposed_questions"]==1
    assert all(not q["proposed_components"] for q in report["questions"] if q["question_id"]=="q1")


def test_conflicting_skill_ids_abstain():
    cat,lessons,questions=fixture()
    questions[1]["canonical_skill_id"]="coding.loops"
    report=run(cat,lessons,questions)
    row=next(q for q in report["questions"] if q["question_id"]=="q2")
    assert "conflicting_skill_bindings" in row["blockers"]
    assert not row["proposed_components"]


def test_cycle_and_cross_skill_component_rejected():
    cat,_,_=fixture()
    cycle=deepcopy(cat)
    cycle["components"][0]["prerequisites"]=[C]
    with pytest.raises(ValueError,match="cycle"):
        validate_catalogue(cycle)
    cat["question_bindings"][0]["skill_id"]="coding.loops"
    with pytest.raises(ValueError,match="question binding"):
        validate_catalogue(cat)


def test_read_source_pins_bytes_and_rejects_traversal(tmp_path):
    raw=b'[{"id":"q"}]\n'
    (tmp_path/"a.json").write_bytes(raw)
    assert read_source(tmp_path,"a.json")==("a.json",git_blob_sha(raw),[{"id":"q"}])
    with pytest.raises(ValueError,match="escapes"):
        read_source(tmp_path,"../a.json")


def test_committed_catalogue_and_pinned_sources():
    root=Path(__file__).resolve().parents[1]
    cat=json.loads((root/"app/data/research/cognitive_lesson_bindings_v1.json").read_text())
    ls=[read_source(root,x["path"]) for x in cat["sources"]]
    qs=[read_source(root,x["path"]) for x in cat["question_sources"]]
    report=inventory(cat,ls,qs)
    assert not report["summary"]["drifted_or_missing_catalogue_sources"]
    assert report["summary"]["proposed_lessons"]==len(cat["lesson_bindings"])
    assert report["summary"]["proposed_questions"]==len(cat["question_bindings"])
    assert report["published"]==0


def test_repair_coverage_requires_valid_distinct_families_and_known_components():
    from scripts.cognitive_review_preflight import curriculum_coverage
    cat,_,_=fixture()
    questions=[]
    for i,role in enumerate(("diagnostic","diagnostic","intervention","retest","retest")):
        questions.append({"id":str(i),"cognitive_mapping":{"components":[C],"family":str(i)},
            "cognitive_protocol":{"role":role,"discriminator":"test"}})
    banks={"draft":{"questions":questions}}
    report={"items":[{"bank":"draft","id":q["id"],"hash":"mock"} for q in questions],
            "summary":{"duplicate_ids":[]}}
    got=curriculum_coverage(cat,banks,preflight=report)
    assert got["components_with_lesson_and_minimum_repair_draft"]==1
    report["summary"]["duplicate_ids"]=["0"]
    assert curriculum_coverage(cat,banks,preflight=report)["components_with_minimum_repair_draft"]==0
    report["summary"]["duplicate_ids"]=[]
    questions[0]["cognitive_mapping"]["family"]="1"
    assert curriculum_coverage(cat,banks,preflight=report)["components_with_minimum_repair_draft"]==0
    questions[0]["cognitive_mapping"]["components"]=[SKILL+".unknown"]
    got=curriculum_coverage(cat,banks,preflight=report)
    assert got["unknown_draft_components"]==[SKILL+".unknown"]
    assert got["components_with_minimum_repair_draft"]==0
