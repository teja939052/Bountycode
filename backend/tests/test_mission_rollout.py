"""Verify the 400 existing draft records through canonical runtime boundaries."""
from copy import deepcopy
import json
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import MANIFEST, checkpoint_groups, checkpoint_for, validate_checkpoint_batch
from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.scripts.audit_learning_release import private_paths
from app.services.lesson_learning_context import read_five_module_checkpoint
from app.services.lesson_service import get_public_lesson

GROUPS = checkpoint_groups(1)
ALL_GROUPS = checkpoint_groups()
ALL_IDS = [slug for ids in ALL_GROUPS.values() for slug in ids]
IDS = [slug for ids in GROUPS.values() for slug in ids]

def test_400_exact_existing_candidates():
    assert len(GROUPS) == 80
    assert len(IDS) == len(set(IDS)) == 400
    assert all(len(ids) == 5 for ids in GROUPS.values())
    assert all(checkpoint_for(slug) is None for ids in GROUPS.values() for slug in ids[:-1])

@pytest.mark.asyncio
@pytest.mark.parametrize("slug", ALL_IDS)
async def test_module_resolves_and_preserves_formative_boundary(slug):
    raw = get_lesson_dict(slug)
    assert raw["slug"] == slug
    assert not lesson_available(raw, slug, preview=False)
    with patch("app.services.lesson_service.preview_enabled", return_value=False):
        assert await get_public_lesson(slug) is None
    with patch("app.services.lesson_service.preview_enabled", return_value=True):
        lesson = await get_public_lesson(slug)
    assert lesson is not None
    assert lesson == adapt_for_lesson_player(raw, slug)
    public = public_lesson_content(lesson)
    assert not list(private_paths(public))
    assert public["skill_id"] == raw["skill_id"]
    assert public["mode"] == "formative" and public["xp_reward"] == 0
    assert public["learning_objectives"]
    assert any(s.get("hints") for s in public["steps"] if s["step_type"] == "practice")
    assert public["assessment"]["questions"]
    assert all("correct_index" not in q and "hints" not in q for q in public["assessment"]["questions"])
    assert any(s["step_id"].endswith(":transfer") for s in public["steps"])

@pytest.mark.asyncio
async def test_every_checkpoint_uses_canonical_release_boundary():
    session = AsyncMock()
    with patch("app.services.released_assessment.catalog", new_callable=AsyncMock) as catalog:
        for gid, ids in ALL_GROUPS.items():
            result = await read_five_module_checkpoint(session, uuid4(), ids[-1])
            assert result["group_id"] == gid and result["status"] == "coverage_gap"
            assert [m["lesson_id"] for m in result["modules"]] == list(ids)
            assert all(m["status"] == "unreleased" for m in result["modules"])
        catalog.assert_not_awaited()

@pytest.mark.asyncio
async def test_checkpoint_reuses_eligible_question_resolver():
    gid, ids = next(iter(GROUPS.items()))
    rows = {s: {**get_lesson_dict(s), "trust_status": "TRUSTED", "publication_status": "PUBLISHED"} for s in ids}
    async def eligible(session, uid, *, skill_id, lesson_id):
        assert lesson_id in rows and rows[lesson_id]["skill_id"] == skill_id
        return [{"skill_id": skill_id, "available": 1}]
    with patch("app.content.curriculum.registry.get_lesson_dict", side_effect=rows.get), patch("app.services.released_assessment.completed_concept_checks", new_callable=AsyncMock, return_value={}), patch("app.services.lesson_learning_context.passed_scopes", new_callable=AsyncMock, return_value=set(ids)), patch("app.services.released_assessment.catalog", side_effect=eligible) as catalog:
        result = await read_five_module_checkpoint(AsyncMock(), uuid4(), ids[-1])
        assert result["status"] == "available"
        assert catalog.await_count == 5

def test_changed_source_duplicate_and_missing_group_fail_closed():
    rows = load_kinetic_intake()
    document = json.loads(MANIFEST.read_text())
    for mutation in (
        lambda d: d["groups"][0]["modules"][0].update(source_sha256="0"*64),
        lambda d: d["groups"][0]["modules"].__setitem__(1, d["groups"][0]["modules"][0]),
        lambda d: d["groups"].pop(),
    ):
        altered = deepcopy(document)
        mutation(altered)
        with pytest.raises(ValueError):
            validate_checkpoint_batch(altered, rows)


def test_rollout_audit_distinguishes_registered_content_from_release():
    from scripts.audit_mission_rollout import audit
    report = audit()
    assert report["modules"] == report["registered"] == 400
    assert report["checkpoint_groups"] == 80
    assert report["skills_in_canonical_prerequisite_graph"] == 400
    assert not report["prerequisite_graph_errors"]
    inventory = report["assessment_draft_inventory"]
    assert inventory["structurally_valid_draft_items"] == 242
    assert inventory["modules_with_draft_items"] == 242
    assert len(inventory["modules_without_valid_draft_items"]) == 158
    assert inventory["live_eligible_question_supply"] == "not_verified"
    assert report["domains"] == {"c": 100, "cpp": 120, "python": 110, "java": 70}
    assert report["release_eligible"] == report["production_gate_open"] == 0
    assert report["blockers"]["independent_review_not_recorded"] == 400

@pytest.mark.parametrize("slug", ALL_IDS)
def test_each_module_has_canonical_prerequisite_plan(slug):
    from app.content.lesson_access import lesson_skill_id
    from app.services.prerequisite_graph import SKILL_PREREQUISITES, build_prerequisite_plan
    skill = lesson_skill_id(get_lesson_dict(slug))
    assert skill in SKILL_PREREQUISITES
    plan = build_prerequisite_plan(skill)
    assert plan["status"] in {"ready", "prerequisites_unassessed"}
    assert all(item["status"] == "not_assessed" for item in plan["prerequisites"])
    assert all(item["attempts"] == 0 for item in plan["prerequisites"])


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome,availability,expected,passed", [
    ("passed", 0, "completed", 5),
    ("attempted", 0, "coverage_gap", 0),
    ("attempted", 1, "available", 0),
])
async def test_checkpoint_keeps_accepted_outcomes_when_bank_is_exhausted(outcome, availability, expected, passed):
    gid, ids = next(iter(GROUPS.items()))
    rows = {s: {**get_lesson_dict(s), "trust_status": "TRUSTED", "publication_status": "PUBLISHED"} for s in ids}
    async def catalog(session, uid, *, skill_id, lesson_id):
        return [{"skill_id": skill_id, "available": availability}]
    with patch("app.content.curriculum.registry.get_lesson_dict", side_effect=rows.get), \
         patch("app.services.released_assessment.completed_concept_checks", new_callable=AsyncMock, return_value={s:outcome for s in ids}), \
         patch("app.services.lesson_learning_context.passed_scopes", new_callable=AsyncMock, return_value=set(ids)), \
         patch("app.services.released_assessment.catalog", side_effect=catalog) as check:
        result = await read_five_module_checkpoint(AsyncMock(), uuid4(), ids[-1])
    assert result["status"] == expected and result["passed_modules"] == passed
    if outcome == "passed":
        assert all(m["status"] == "passed" for m in result["modules"])
        check.assert_not_awaited()
    elif not availability:
        assert all(m["status"] == "fresh_check_needed" for m in result["modules"])


def test_second_batch_is_disjoint_and_complete():
    from scripts.audit_mission_rollout import audit
    assert len(checkpoint_groups(1)) + len(checkpoint_groups(2)) == 160
    assert len(ALL_GROUPS) == 400 and len(ALL_IDS) == len(set(ALL_IDS)) == 2000
    assert set(IDS).isdisjoint({slug for ids in checkpoint_groups(2).values() for slug in ids})
    report = audit(2)
    assert report["domains"] == {"java":50,"dsa":350}
    assert report["registered"] == report["skills_in_canonical_prerequisite_graph"] == 400
    assert report["release_eligible"] == 0
    assert len(report["assessment_draft_inventory"]["review_queue"]) == 400
    assert len(audit(None)["assessment_draft_inventory"]["review_queue"]) == 2000


def test_cross_batch_duplicate_is_not_accepted():
    from app.content.curriculum.mission_rollout import MANIFESTS, validate_rollout
    from app.content.lesson_release import lesson_digest
    records = load_kinetic_intake()
    docs = {n:json.loads(p.read_text()) for n,p in MANIFESTS.items()}
    java = next(s for s in IDS if records[s]["domain"] == "java")
    docs[2]["groups"][0]["modules"][0] = {"lesson_id":java,"source_sha256":lesson_digest(records[java])}
    with pytest.raises(ValueError,match="across batches"):
        validate_rollout(records, docs)


def test_live_inventory_counts_only_exact_released_and_installed(monkeypatch):
    from scripts import audit_mission_rollout as audit
    from app.content.lesson_access import lesson_skill_id
    from app.services.concept_assessment_scope import lesson_identity
    slug = IDS[0]
    raw = {**get_lesson_dict(slug),"trust_status":"TRUSTED","publication_status":"PUBLISHED"}
    skill = lesson_skill_id(raw)
    scope = lesson_identity(raw,slug,skill)
    snapshot = {"assessment_draft_inventory":{"review_queue":[{"lesson_scope":scope}]}}
    q = {"id":"fixture-exact","assessment_only":True,"format":"single","skill_id":skill,
         "lesson_scope":scope,"trust_status":"TRUSTED","serving_status":"PUBLISHED",
         "cognitive_mapping":{"review_status":"HUMAN_REVIEWED","family":"fixture-family",
                              "version":"1","components":[skill+".component"]}}
    monkeypatch.setattr(audit,"get_lesson_dict",lambda _:raw)
    assert audit.intelligence_inventory(snapshot,[q],set())["modules_with_exact_released_questions"]==0
    stale = {**q,"id":"stale","lesson_scope":{**scope,"version":"stale"}}
    duplicate = {**q,"id":"duplicate"}
    draft = {**q,"id":"draft","trust_status":"UNVERIFIED"}
    report = audit.intelligence_inventory(snapshot,[q,stale,duplicate,draft],{skill})
    assert report["entries"][0]["exact_released_questions"] == 2
    assert report["entries"][0]["reviewed_distinct_families"] == 1
    assert report["modules_with_two_reviewed_families"] == 0
    assert report["modules_with_skill_context_inventory"] == 0
    assert "correct_index" not in str(report)


@pytest.mark.asyncio
async def test_all_rollout_lesson_http_preview_journeys_and_production_rejection():
    """Real ASGI routes and authored grader, isolated auth + no DB access."""
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient
    from app.routes import lessons
    from app.database import get_session
    from app.middleware.auth import get_current_user
    app = FastAPI()
    app.include_router(lessons.router)
    uid = uuid4()
    session = AsyncMock()
    async def owned_user():
        return {"id": str(uid)}
    async def forbidden_database():
        yield session
    app.dependency_overrides[get_current_user] = owned_user
    app.dependency_overrides[get_session] = forbidden_database
    last = {ids[-1] for ids in ALL_GROUPS.values()}
    async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test") as client:
        with patch("app.services.lesson_service.preview_enabled",return_value=True):
            for slug in ALL_IDS:
                base = "/api/v1/lessons/"
                lesson = await client.get(base+slug)
                assert lesson.status_code == 200,slug
                assert not list(private_paths(lesson.json())),slug
                authored = adapt_for_lesson_player(get_lesson_dict(slug),slug)
                qs = authored["assessment"]["questions"]
                correct = {str(i):q["correct_index"] for i,q in enumerate(qs)}
                wrong = {str(i):(q["correct_index"]+1)%len(q["options"]) for i,q in enumerate(qs)}
                for answers, expected in [(wrong,False),(correct,True)]:
                    result = await client.post(base+"formative-check",json={"lesson_id":slug,"answers":answers})
                    assert result.status_code == 200,(slug,result.text)
                    body = result.json()
                    assert body["passed"] is expected and body["score"] == (100 if expected else 0),slug
                    assert body["formative_progress_saved"] is False
                    assert body["verified_completion"] is False
                    assert body["mode"] == "formative"
                    for index, result_item in enumerate(body["results"]):
                        assert result_item["review_choice_index"] == qs[index]["correct_index"]
                        assert result_item["explanation"] == qs[index]["explanation"]
                context = await client.get(base+slug+"/learning-context?include_checkpoint=true")
                assert context.status_code == 200,slug
                info = context.json()
                assert info["status"] == "preview_only" and info["mastery"] is None
                assert info["assessment_available"] == info["concept_assessment_available"] == 0
                if slug in last:
                    assert info["checkpoint"]["status"] == "coverage_gap"
                    assert info["checkpoint"]["passed_modules"] == 0
                else:
                    assert info["checkpoint"] is None
        with patch("app.services.lesson_service.preview_enabled",return_value=False):
            for slug in ALL_IDS:
                base = "/api/v1/lessons/"
                assert (await client.get(base+slug)).status_code == 404,slug
                assert (await client.get(base+slug+"/learning-context?include_checkpoint=true")).status_code == 404,slug
                assert (await client.post(base+"formative-check",json={"lesson_id":slug,"answers":{}})).status_code == 404,slug
    session.execute.assert_not_awaited()
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome,formative_ready,expected", [("passed",False,"passed"),("attempted",True,"fresh_check_needed"),(None,True,"no_eligible_check"),(None,False,"formative_required")])
async def test_per_lesson_handoff_keeps_independent_history_and_cognitive_kind(outcome, formative_ready, expected):
    from types import SimpleNamespace
    from app.services.lesson_learning_context import read_context
    slug = IDS[0]
    raw = {**get_lesson_dict(slug),"trust_status":"TRUSTED","publication_status":"PUBLISHED"}
    skill = raw["skill_id"]
    db = AsyncMock()
    db.execute.side_effect = [SimpleNamespace(scalar_one_or_none=lambda:SimpleNamespace(id=uuid4())),
        SimpleNamespace(scalar_one_or_none=lambda:None), SimpleNamespace(scalars=lambda:SimpleNamespace(all=lambda:[]))]
    async def catalog(db,uid,*,skill_id,lesson_id=None):
        return [] if lesson_id else [{"skill_id":skill_id,"available":1,"next_kind":"retention"}]
    with patch("app.content.curriculum.registry.get_lesson_dict",return_value=raw), \
         patch("app.services.released_assessment.catalog",side_effect=catalog), \
         patch("app.services.lesson_learning_context.passed_scopes",new_callable=AsyncMock,return_value={slug} if formative_ready else set()), \
         patch("app.services.released_assessment.completed_concept_checks",new_callable=AsyncMock,return_value={slug:outcome}):
        result = await read_context(db,uuid4(),skill,released=True,lesson_id=slug)
    assert result["concept_check_status"] == expected
    assert result["next_check_kind"] == "retention"
    assert result["mastery"] is None



def test_remaining_batches_match_allocation():
    from scripts.audit_mission_rollout import audit
    from app.content.curriculum.mission_rollout import EXPECTED_COUNTS
    report = audit(None)
    assert [len(checkpoint_groups(n)) for n in (3, 4, 5)] == [80, 80, 80]
    assert report["registered"] == report["skills_in_canonical_prerequisite_graph"] == 2000
    assert report["production_gate_open"] == report["release_eligible"] == 0
    assert report["prerequisite_graph_errors"] == []
    allocation = report["allocation_inventory"]
    assert allocation["target"] == 2000
    assert allocation["remaining_target"] == 0
    assert all(r["checkpoint_candidates"] <= r["target"] for r in allocation["domains"])
    assert all(r["remaining_target"] == 0 for r in allocation["domains"])
    assert sum(EXPECTED_COUNTS[5].values()) == 400


def test_exact_worked_example_prompts_are_predictions_before_reveal():
    from app.scripts.audit_learning_release import text_key
    records = load_kinetic_intake()
    count = 0
    for slug in ALL_IDS:
        raw = records[slug]
        key = text_key(raw.get("worked_example", {}).get("problem"))
        matches = [q for q in raw.get("interactive_practice", []) if text_key(q.get("question")) == key]
        if not key or not matches:
            continue
        steps = adapt_for_lesson_player(raw, slug)["steps"]
        example_index = next(i for i, s in enumerate(steps) if s["step_id"] == slug + ":example")
        for q in matches:
            prediction_index = next(i for i, s in enumerate(steps) if s["step_id"] == q["id"])
            assert prediction_index < example_index
            assert steps[prediction_index]["step_type"] == "practice"
            assert steps[prediction_index]["correct_index"] == q["correct_index"]
        assert [s["step_number"] for s in steps] == list(range(1, len(steps)+1))
        count += 1
    assert count == 246


def test_closure_drafts_are_distinct_formative_records():
    records = load_kinetic_intake()
    closure = [raw for slug, raw in records.items() if slug.startswith("kinetic.rollout-closure.")]
    assert len(closure) == 138
    from collections import Counter
    assert Counter(raw["domain"] for raw in closure) == {
        "ct": 60, "pseudocode": 30, "java": 10,
        "quant": 2, "reasoning": 23, "interview": 13,
    }
    titles = {(raw["domain"], raw["title"].casefold()) for raw in closure}
    assert len(titles) == len(closure)
    assert titles.isdisjoint({(r["domain"], r["title"].casefold()) for r in records.values()
                              if not r["slug"].startswith("kinetic.rollout-closure.")})
    for raw in closure:
        assert raw["trust_status"] == "UNVERIFIED" and raw["publication_status"] == "UNPUBLISHED"
        assert raw["formative_acknowledgment"] == "feedback_only"
        assert raw["interactive_practice"][0]["question"] != raw["assessment"][0]["question"]
        assert raw["worked_example"]["problem"] not in {raw["interactive_practice"][0]["question"],
                                                        raw["assessment"][0]["question"]}
        assert raw["lesson_id"] in ALL_IDS

@pytest.mark.asyncio
async def test_checkpoint_distinguishes_formative_gate_from_question_supply():
    gid, ids = next(iter(GROUPS.items()))
    rows = {s: {**get_lesson_dict(s), "trust_status": "TRUSTED", "publication_status": "PUBLISHED"} for s in ids}
    rows[ids[4]]["publication_status"] = "UNPUBLISHED"
    # 0 is previously verified; 1 needs formative work; 2 passed formative
    # but has no fresh items; 3 has eligible items; 4 is not yet released.
    async def catalog(session, uid, *, skill_id, lesson_id):
        assert lesson_id in ids[2:4]
        return [{"skill_id":skill_id,"available":1 if lesson_id==ids[3] else 0}]
    with patch("app.content.curriculum.registry.get_lesson_dict", side_effect=rows.get), \
         patch("app.services.released_assessment.completed_concept_checks", new_callable=AsyncMock, return_value={ids[0]:"passed"}), \
         patch("app.services.lesson_learning_context.passed_scopes", new_callable=AsyncMock, return_value=set(ids[2:4])) as passes, \
         patch("app.services.released_assessment.catalog", side_effect=catalog) as check:
        result=await read_five_module_checkpoint(AsyncMock(),uuid4(),ids[-1])
    assert result["status"]=="coverage_gap" and result["passed_modules"]==1
    assert [m["status"] for m in result["modules"]]==["passed","formative_required","no_eligible_check","available","unreleased"]
    assert check.await_count==2
    passes.assert_awaited_once()
    assert set(passes.await_args.args[2])==set(ids[1:4])

def test_checkpoint_draft_supply_exact_coverage_and_review_bindings():
    from scripts.audit_mission_rollout import assessment_draft_inventory
    from app.services.question_release import digest
    from scripts.audit_mission_rollout import CONCEPT_BANK
    records=load_kinetic_intake()
    inv=assessment_draft_inventory(ALL_IDS,records,ALL_GROUPS)
    supply=inv["checkpoint_draft_supply"]
    assert supply["groups"]==400
    assert supply["groups_by_covered_module_count"]=={"0":227,"1":8,"2":9,"3":13,"4":22,"5":121}
    assert supply["modules_with_distinct_draft_candidates"]==758
    assert supply["all_five_modules_have_distinct_draft_candidates"]==121
    assert not supply["live_supply_verified"] and not supply["reviewed_family_separation_verified"]
    assert len({s for g in supply["details"] for s in g["missing_module_ids"]})==1242
    assert sum(supply["missing_modules_by_skill"].values())==1242
    assert sum(supply["missing_modules_by_domain"].values())==1242
    assert len(supply["missing_modules_by_skill"])==236
    assert {(r["group_id"], r["module_position"]) for r in inv["review_queue"]} == {
        (gid, i+1) for gid, ids in ALL_GROUPS.items() for i in range(len(ids))}
    questions={q["id"]:q for q in json.loads(CONCEPT_BANK.read_text())["questions"]}
    for row in inv["review_queue"]:
        for binding in row["candidate_source_bindings"]:
            assert binding["source_sha256"]==digest(questions[binding["id"]])
            assert len(binding["choice_sha256"])==64

def test_checkpoint_supply_does_not_double_count_cross_scope_duplicate_or_conflicting_key(tmp_path,monkeypatch):
    from scripts import audit_mission_rollout as audit
    ids=list(next(iter(ALL_GROUPS.values())))
    records=load_kinetic_intake()
    from app.services.concept_assessment_scope import lesson_identity
    qs=[]
    for i,slug in enumerate(ids):
        raw=records[slug]
        qs.append({"id":f"fixture-{i}","question":"same question?" if i<2 else f"unique question {i}?",
            "type":"mcq","topic":"fixture","difficulty":"easy","options":["a","b"],"correct_index":i%2,
            "assessment_only":True,"skill_id":raw["skill_id"],"lesson_scope":lesson_identity(raw,slug,raw["skill_id"])})
    p=tmp_path/"bank.json"
    p.write_text(json.dumps({"status":"UNVERIFIED_UNPUBLISHED","questions":qs}))
    monkeypatch.setattr(audit,"CONCEPT_BANK",p)
    inv=audit.assessment_draft_inventory(ids,records,{"fixture":ids})
    supply=inv["checkpoint_draft_supply"]
    assert supply["modules_with_distinct_draft_candidates"]==3
    assert supply["candidate_ids_blocked_by_literal_scope_or_key_conflict"]==["fixture-0","fixture-1"]
    assert supply["details"][0]["missing_module_ids"]==ids[:2]
    assert [row["action"] for row in inv["review_queue"][:2]]==["resolve_literal_candidate_conflict"]*2
    # When one alias is outside the selected batch, the selected record
    # must remain blocked even though the other scope is not in its report.
    partial=audit.assessment_draft_inventory(ids[:1],records,{"fixture":ids[:1]})
    assert partial["checkpoint_draft_supply"]["modules_with_distinct_draft_candidates"]==0
    assert partial["checkpoint_draft_supply"]["candidate_ids_blocked_by_literal_scope_or_key_conflict"]==["fixture-0"]
    assert partial["checkpoint_draft_supply"]["literal_conflicts_checked_across_source_bank"]
    assert partial["review_queue"][0]["action"]=="resolve_literal_candidate_conflict"
    assert partial["review_queue"][0]["blocked_candidate_ids"]==["fixture-0"]
    assert partial["review_queue"][0]["distinct_reviewable_candidate_ids"]==[]
    qs[3]["id"]=qs[2]["id"]
    p.write_text(json.dumps({"status":"UNVERIFIED_UNPUBLISHED","questions":qs}))
    repeated=audit.assessment_draft_inventory(ids,records,{"fixture":ids})["checkpoint_draft_supply"]
    assert repeated["candidate_ids_blocked_by_repeated_id"]==["fixture-2"]
    assert repeated["modules_with_distinct_draft_candidates"]==1
