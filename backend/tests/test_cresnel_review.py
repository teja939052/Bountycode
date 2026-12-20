from app.content.cresnel_review import git_blob_hash, project_draft, PHASES


def fixture():
    package={"lesson_id":"sample.01","content_version":1,"skill_id":"sample.skill"}
    draft={"base_lesson_id":"sample.01","base_content_version":1,"base_blob_sha":"sha",
           "skill_id":"sample.skill","status":"UNVERIFIED","publication_status":"UNPUBLISHED",
           "review_state":"draft","title":"Example","objective":"Learn",
           "scenes":[{"phase":p,"narration":"Test"} for p in PHASES],
           "formative_prediction":{"prompt":"Predict","options":["a","b"],"correct_index":0,
                                   "hints":["hint"],"explanation":"Because","scored":False},
           "independent_assessment":{"assessment_ref":"PRIVATE"},"private_tests":["SECRET"]}
    return draft,package


def test_review_projection_and_private_boundary():
    d,p=fixture()
    result=project_draft(d,p,"sha")
    assert result["review_only"] is True
    assert len(result["scenes"])==7
    assert "PRIVATE" not in str(result) and "SECRET" not in str(result)
    assert not result["visual_lab_available"]


def test_stale_or_scored_or_invalid_draft_rejected():
    d,p=fixture()
    assert project_draft(d,p,"changed") is None
    assert project_draft(d,{**p,"content_version":2},"sha") is None
    d["formative_prediction"]["scored"]=True
    assert project_draft(d,p,"sha") is None
    d["formative_prediction"]["scored"]=False
    d["scenes"].reverse()
    assert project_draft(d,p,"sha") is None


def test_git_blob_hash():
    assert git_blob_hash(b"hello\n")=="ce013625030ba8dba906f756967f9e9ca394464a"


def test_blank_and_ambiguous_formative_material_fails_closed():
    d, p = fixture()
    for key in ("title", "objective"):
        assert project_draft({**d, key: "  "}, p, "sha") is None
    for key in ("prompt", "explanation"):
        assert project_draft({**d, "formative_prediction": {
            **d["formative_prediction"], key: "\t"
        }}, p, "sha") is None
    for options in (["Same choice", " SAME  choice "], ["a", " "], ["Straße", "STRASSE"]):
        assert project_draft({**d, "formative_prediction": {
            **d["formative_prediction"], "options": options
        }}, p, "sha") is None
    assert project_draft({**d, "formative_prediction": {
        **d["formative_prediction"], "hints": [" "]
    }}, p, "sha") is None
    for field in ("example", "formative_transfer"):
        for bad in ([], "", False, 0):
            assert project_draft({**d, field: bad}, p, "sha") is None
    assert project_draft(d, p, "sha") is not None


def test_literal_output_options_preserve_case_and_require_exact_output():
    d, package = fixture()
    d["example"] = {"language": "java", "code": "System.out.println(s);", "expected_stdout": "cat\n"}
    d["formative_prediction"]["options"] = ["cat", "CAT"]
    assert project_draft(d, package, "sha")["prediction"]["options"] == ["cat", "CAT"]
    for bad in (["CAT", "cat"], ["cat", "cat"], ["cat", " CAT "]):
        d["formative_prediction"]["options"] = bad
        assert project_draft(d, package, "sha") is None
