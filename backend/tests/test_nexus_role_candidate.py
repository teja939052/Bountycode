"""Run against candidate-integrated pinned checkout. No persistent writes."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import pytest
from app.content.curriculum.registry import get_lesson_dict
from app.content.curriculum.nexus_role_candidates import NEXUS_ROLE_CANDIDATES
from app.content.lesson_access import lesson_available, lesson_skill_id
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.content.lesson_release import lesson_digest
from app.services import lesson_service

SLUGS = [*NEXUS_ROLE_CANDIDATES,"cs_http_api","cs_oop_basics","cs_git_testing","cs_debugging"]
PRIVATE = {"correct_index","correct_order","expected_output","deterministic_answer_key"}
DOMAINS = {"os","cn","oop","git_se","interview"}

def keys(obj):
    if isinstance(obj, dict):
        for k,v in obj.items():
            yield k
            yield from keys(v)
    elif isinstance(obj,list):
        for v in obj:
            yield from keys(v)

@pytest.mark.parametrize("slug", SLUGS)
def test_content_and_grading(slug):
    raw = get_lesson_dict(slug)
    assert raw["xp_reward"] == 0 and not raw["company_relevance"]
    assert lesson_skill_id(raw) and lesson_available(raw,slug,preview=True)
    assert not lesson_available(raw,slug)
    public = public_lesson_content(adapt_for_lesson_player(raw,slug))
    assert not PRIVATE.intersection(keys(public))
    assert len(public["steps"]) >= 8
    assert len(public["assessment"]["questions"]) == 4
    assert all("explanation" not in q for q in public["assessment"]["questions"])
    ids = [i["step_id"] for i in raw["steps"] + raw["assessment"]["questions"]]
    assert len(ids) == len(set(ids))
    for step in raw["steps"] + raw["assessment"]["questions"]:
        if "correct_index" in step:
            assert len(set(step["options"])) == len(step["options"])
            assert [i for i in range(len(step["options"])) if lesson_service._grade_step_answer(step,str(i))[0]] == [step["correct_index"]]
        if "correct_order" in step:
            p = list(itertools.permutations(range(len(step["options"]))))
            assert [list(a) for a in p if lesson_service._grade_step_answer(step,",".join(map(str,a)))[0]] == [step["correct_order"]]
    for s in public["steps"]:
        if s.get("options"):
            assert "explanation" not in s
        for case in s.get("teaching_cases",[]):
            assert set(case) == {"label","code","illustrative_output","reasoning"}

@pytest.mark.parametrize("slug", SLUGS)
def test_real_route_preview_and_check(monkeypatch,slug):
    from uuid import UUID
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.routes import lessons
    from app.middleware.auth import get_current_user
    from app.database import get_session
    app=FastAPI()
    app.include_router(lessons.router)
    app.dependency_overrides[get_current_user]=lambda: {"id":str(UUID(int=1))}
    def no_db():
        yield object()
    app.dependency_overrides[get_session]=no_db
    monkeypatch.setattr(lesson_service,"preview_enabled",lambda:True)
    client=TestClient(app); prefix=lessons.router.prefix
    raw=get_lesson_dict(slug)
    r=client.get(f"{prefix}/{slug}")
    assert r.status_code==200 and not PRIVATE.intersection(keys(r.json()))
    for step in raw["steps"]:
        if "correct_index" in step:
            answer=str(step["correct_index"]); wrong=str((step["correct_index"]+1)%len(step["options"]))
        elif "correct_order" in step:
            answer=",".join(map(str,step["correct_order"])); wrong=",".join(map(str,reversed(step["correct_order"])))
        else:
            continue
        for value, expected in [(answer,True),(wrong,False)]:
            r=client.post(f"{prefix}/step",json={"lesson_id":slug,"step_id":step["step_id"],"answer":value})
            assert r.status_code==200,r.text
            result=r.json()
            assert result["correct"] is expected and not result["verified"] and result["xp_earned"]==0
    answers={str(i): q["correct_index"] for i,q in enumerate(raw["assessment"]["questions"])}
    for expected, values in [(100,answers),(0,{i:(k+1)%4 for i,k in answers.items()})]:
        r=client.post(f"{prefix}/formative-check",json={"lesson_id":slug,"answers":values})
        assert r.status_code==200,r.text
        d=r.json(); assert d["score"]==expected
        assert d["mode"]=="formative" and not d["verified_completion"] and not d["formative_progress_saved"]
    r=client.get(f"{prefix}/{slug}/learning-context")
    assert r.status_code==200 and r.json()["status"]=="preview_only" and r.json()["assessment_available"]==0
    monkeypatch.setattr(lesson_service,"preview_enabled",lambda:False)
    assert client.get(f"{prefix}/{slug}").status_code==404

def test_existing_rollout_sources():
    counts={d:0 for d in DOMAINS}; seen=set()
    for file in Path("app/data/intake/cresnel_v1").glob("rollout*.json"):
        for group in json.loads(file.read_text())["groups"]:
            d=group["domain"]
            if d not in DOMAINS: continue
            for item in group["modules"]:
                slug=item["lesson_id"]; raw=get_lesson_dict(slug)
                assert slug not in seen; seen.add(slug)
                assert lesson_digest(raw)==item["source_sha256"]
                assert lesson_available(raw,slug,preview=True) and not lesson_available(raw,slug)
                public=public_lesson_content(adapt_for_lesson_player(raw,slug))
                assert public["steps"] and public["assessment"]["questions"]
                counts[d]+=1
    assert counts=={"os":60,"cn":60,"oop":60,"git_se":60,"interview":90}

@pytest.mark.parametrize("slug",["cs_oop_basics","cs_git_testing","nexus_oop_policy_refactor","nexus_interview_live_debug"])
def test_actual_authored_python_teaching_examples(slug):
    steps=get_lesson_dict(slug)["steps"]
    cases=[case for s in steps for case in s.get("teaching_cases",[])]
    assert len(cases)==2
    for case in cases:
        run=subprocess.run([sys.executable,"-I","-c",case["code"]],capture_output=True,text=True,timeout=5)
        assert run.returncode==0,run.stderr
        assert run.stdout.strip()==case["illustrative_output"]

def test_toy_cache_isolation():
    # Executable test for the stated toy design, not a test of production edge caches.
    profiles={"A":"profile A","B":"profile B"}; shared={}
    def private_response(user):
        if user not in profiles: raise PermissionError
        return profiles[user], "private, no-store"
    def fetch(user,path):
        if path=="/profile": return private_response(user)
        return shared.setdefault(path,("logo","public"))
    assert fetch("A","/profile")==("profile A","private, no-store")
    assert fetch("B","/profile")==("profile B","private, no-store")
    with pytest.raises(PermissionError): fetch("C","/profile")
    assert fetch("A","/logo")==fetch("B","/logo")
    assert "/profile" not in shared

def test_real_git_staging_and_fast_forward(tmp_path):
    def git(*args):
        p=subprocess.run(["git","-C",str(tmp_path),*args],check=True,capture_output=True,text=True,timeout=5)
        return p.stdout.strip()
    git("init","-b","main"); git("config","user.email","nexus@example.invalid"); git("config","user.name","NEXUS Test")
    f=tmp_path/"value.txt"; f.write_text("base\n"); git("add","value.txt"); git("commit","-m","base")
    git("switch","-c","fix"); f.write_text("staged\n"); git("add","value.txt"); f.write_text("unstaged\n"); git("commit","-m","fix")
    assert git("show","HEAD:value.txt")=="staged"
    git("restore","value.txt"); git("switch","main"); git("merge","--ff-only","fix")
    assert git("show","HEAD:value.txt")=="staged"
