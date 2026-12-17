"""Deterministic timed formative practice over public, released MCQs.

Not a company exam blueprint, independent assessment or mastery writer.
"""
from collections import Counter
from datetime import datetime
from .company_lens import relevance

SIZES={5:10,10:20}

def select_questions(items, company, weights, language, count, *, prior_use=None):
    if count not in SIZES:
        raise ValueError("Unsupported practice size")
    ids=Counter(q.get("id") for q in items if isinstance(q,dict) and isinstance(q.get("id"),str))
    pool=[]
    for q in items:
        if not isinstance(q,dict) or not isinstance(q.get("id"),str) or not q["id"] or ids[q["id"]]!=1:
            continue
        if q.get("trust_status")!="TRUSTED" or q.get("serving_status")!="PUBLISHED" or q.get("format")!="single":
            continue
        if q.get("assessment_only") is True or "cognitive_protocol" in q or "cognitive_check" in q:
            continue
        if not isinstance(q.get("version"),str) or not q["version"] or not isinstance(q.get("skill_id"),str):
            continue
        opts=q.get("options")
        if not isinstance(opts,list) or len(opts)<2 or not all(isinstance(x,str) and x.strip() for x in opts):
            continue
        rel=relevance(q,company,weights,language)
        if rel:
            pool.append((q,rel))
    if len(pool)<count:
        return []
    prior_use=prior_use or {}
    chosen=[]
    domains=Counter()
    skills=Counter()
    for _ in range(count):
        q,rel=min(pool,key=lambda x:(domains[x[0]["skill_id"].split(".",1)[0]],
            skills[x[0]["skill_id"]],prior_use.get(x[0]["id"],0),-weights[x[0]["skill_id"]],
            x[1]!="source_company_tag",x[0]["id"]))
        pool.remove((q,rel))
        chosen.append({"id":q["id"],"version":q["version"],"skill_id":q["skill_id"]})
        domains[q["skill_id"].split(".",1)[0]]+=1
        skills[q["skill_id"]]+=1
    return chosen

def remaining_seconds(ends_at, now):
    try:
        end=datetime.fromisoformat(ends_at)
        if end.utcoffset() is None or now.utcoffset() is None:
            return 0
        from math import ceil
        return max(0,ceil((end-now).total_seconds()))
    except (ValueError,TypeError,AttributeError,OverflowError):
        return 0

def score_practice(bindings, answers):
    total=len(bindings)
    ids={q["id"] for q in bindings}
    accepted={k:v for k,v in answers.items() if k in ids and isinstance(v,dict) and type(v.get("correct")) is bool}
    correct=sum(v["correct"] for v in accepted.values())
    return {"total":total,"answered":len(accepted),"correct":correct,
            "score":round(100*correct/total) if total else 0,
            "scope":"formative_timed_practice","mastery_credit":False,
            "employer_certified":False}
