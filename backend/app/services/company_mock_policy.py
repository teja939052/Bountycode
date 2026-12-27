"""Deterministic timed formative practice over public, released MCQs.

Not a company exam blueprint, independent assessment or mastery writer.
"""
from collections import Counter
from datetime import datetime
from .company_lens import relevance

SIZES={5:10,10:20,20:40}

def eligible_pool(items, company, weights, language):
    """One inventory predicate for preview and timed selection."""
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
        if not isinstance(opts,list) or not 2<=len(opts)<=6 or not all(isinstance(x,str) and x.strip() for x in opts):
            continue
        if len({x.strip().casefold() for x in opts})!=len(opts):
            continue
        rel=relevance(q,company,weights,language)
        if rel:
            pool.append((q,rel))
    return pool


def pool_coverage(items, company, weights, language):
    pool=eligible_pool(items,company,weights,language)
    skills=Counter(q["skill_id"] for q,_ in pool)
    return {"total":len(pool), "covered_skills":len(skills), "mapped_skills":len(weights),
            "source_tagged":sum(rel=="source_company_tag" for _,rel in pool),
            "sizes":[{"count":n,"minutes":m,"available":len(pool)>=n} for n,m in SIZES.items()],
            "skills":[{"skill_id":sid,"questions":n} for sid,n in sorted(skills.items())],
            "scope":"released_formative_inventory"}


def select_questions(items, company, weights, language, count, *, prior_use=None):
    if type(count) is not int or count not in SIZES:
        raise ValueError("Unsupported practice size")
    pool=eligible_pool(items,company,weights,language)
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


def skill_review(bindings, answers):
    """Post-session practice observations, not independent mastery estimates."""
    grouped={}
    for item in bindings:
        skill=item.get("skill_id")
        if not isinstance(skill,str) or not skill:
            continue
        stats=grouped.setdefault(skill,{"skill_id":skill,"total":0,"answered":0,"correct":0})
        stats["total"]+=1
        answer=answers.get(item["id"])
        if isinstance(answer,dict) and type(answer.get("correct")) is bool:
            stats["answered"]+=1
            stats["correct"]+=int(answer["correct"])
    for stats in grouped.values():
        stats["incorrect"]=stats["answered"]-stats["correct"]
        stats["unanswered"]=stats["total"]-stats["answered"]
    return sorted(grouped.values(),key=lambda s:(-s["incorrect"],-s["unanswered"],s["skill_id"]))
