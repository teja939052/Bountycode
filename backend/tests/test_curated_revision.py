"""Exact founder-approved source catalog and public/private projections."""
from app.services.curated_revision import inventory,browse,question,answer,hybrid,blob_sha

def test_exact_approved_banks_are_all_loaded():
    rows,status=inventory()
    assert status["approved_source_records"]==7210
    assert status["loaded_banks"]==26,status
    assert status["loaded_records"]==7210,status
    assert len(rows)==7210
    assert not status["blocked_banks"]

def test_company_filters_and_hybrid_use_same_identities():
    all_rows=browse(limit=1)
    assert all_rows["total"]==7210
    tcs=browse("tcs_nqt",tagged_only=True,limit=100)
    assert tcs["total"]>0
    assert all("tcs_nqt" in q["companies"] for q in tcs["items"])
    dsa=browse(domain="dsa",language="java",limit=100)
    assert dsa["total"]==500
    assert all("java" in q["languages"] for q in dsa["items"])
    assert hybrid()["patterns"]

def test_all_items_have_public_prompt_and_no_private_fields():
    rows,_=inventory()
    for item_id in rows:
        q=question(item_id)
        assert q["question"] and q["graded"] is False
        assert not {"correct_answer","correct_index","answer","reference_code","reference_implementations","hidden_tests","evaluation"} & q.keys()
        a=answer(item_id)
        assert a["graded"] is False
        assert a["answer"] or a["explanation"] or a["reference_implementations"] or a["reference_code"] or a["answer_key"],item_id

def test_real_dsa_four_language_references():
    q=question("curated-06:DSA-001")
    assert set(q["languages"])=={"c","cpp","python","java"}
    a=answer(q["id"],"java")
    assert set(a["reference_implementations"])=={"java"}
    assert "maximum" in a["reference_implementations"]["java"]

def test_known_git_blob_sha():
    assert blob_sha(b"hello\n")=="ce013625030ba8dba906f756967f9e9ca394464a"


def test_hybrid_patterns_are_complete_and_exact():
    from app.services.company_lens import directory
    rows,_=inventory()
    patterns=hybrid()["patterns"]
    assert len(directory())==20
    assert sum(p["questions"] for p in patterns)==len(rows)
    assert len({(p["domain"],p["pattern"]) for p in patterns})==len(patterns)
    for p in patterns[:15]:
        result=browse(domain=p["domain"],pattern=p["pattern"],limit=100)
        assert result["total"]==p["questions"]
        assert all(q["pattern"]==p["pattern"] for q in result["items"])
        assert question(p["worked_example_id"])["pattern"]==p["pattern"]


def test_topic_binding_is_domain_scoped_and_never_generic():
    from app.services.curated_revision import revision_skill,company_coverage,revision_version
    assert revision_skill({"topic":"Percentages"},"aptitude")=="aptitude.percentage_fundamentals"
    assert revision_skill({"topic":"Arrays"},"dsa")=="dsa.arrays"
    assert revision_skill({"topic":"unknown"},"dsa") is None
    assert len(company_coverage())==20
    assert len(revision_version("curated-06:DSA-001"))==64
    assert revision_version("not-a-source")==None

def test_format_filter_matches_exact_catalog():
    first=browse(limit=1)["items"][0]
    result=browse(question_format=first["format"],limit=100)
    assert result["total"]>0
    assert all(q["format"]==first["format"] for q in result["items"])
