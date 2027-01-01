"""Canonical company relevance policy shared by planner and company workspace.

Company labels are source tags, not proof of actual exam provenance.
All recommendations are lenses over existing canonical skills and released items.
"""
from app.data.company_blueprints import company_blueprints
from app.services.question_release import normalize_tag
from app.services.skill_taxonomy import all_canonical_ids

BLUEPRINTS = company_blueprints["company_blueprints"]
ALIASES = {"tcs":"tcs_nqt","tcs_nqt":"tcs_nqt","tata_consultancy_services":"tcs_nqt",
           "wipro":"wipro_nlth","wipro_nlth":"wipro_nlth",
           "cognizant_genc":"cognizant","cognizant_gen_c":"cognizant","hcl_tech":"hcltech",
           "hcl_technologies":"hcltech","lti_mindtree":"ltimindtree","nttdata":"ntt_data",
           "dxc_technology":"dxc","persistent_systems":"persistent","techmahindra":"tech_mahindra"}
GROUPS = {
    "quantitative_aptitude":{"aptitude"}, "numerical_ability":{"aptitude"},
    "logical_reasoning":{"reasoning","pseudocode"}, "reasoning_ability":{"reasoning","pseudocode"},
    "verbal_ability":{"verbal","communication"}, "analytical_reasoning":{"reasoning","computational_thinking"},
    "problem_solving":{"dsa","computational_thinking","pseudocode"},
    "programming_fundamentals":{"coding","c","cpp","python","java"},
    "coding":{"coding","dsa","c","cpp","python","java"},
    "technical_fundamentals":{"sql","dbms","cs_fundamentals","os","networking","cn","oop","software_engineering"},
}
LANGUAGES = {"c","cpp","python","java"}
GENERAL = set().union(*GROUPS.values()) | {"interview","git","hr","oop","dbms","cn"}
# Names only; no invented hiring format, cutoff, role, or verified employer claim.
PLANNED = {"cognizant":"Cognizant","hcltech":"HCLTech","tech_mahindra":"Tech Mahindra",
           "ltimindtree":"LTIMindtree","deloitte":"Deloitte","cgi":"CGI","mphasis":"Mphasis",
           "hexaware":"Hexaware","persistent":"Persistent","virtusa":"Virtusa","ntt_data":"NTT DATA",
           "dxc":"DXC","coforge":"Coforge","genpact":"Genpact"}

def company_id(value):
    key=normalize_tag(value)
    return ALIASES.get(key,key)

def role_weights(blueprint, role="", company=""):
    domains=set().union(*(GROUPS.get(x,set()) for x in blueprint.get("competencies",[])))
    weights={d:1.0 for d in domains}
    coding=GROUPS["coding"]
    foundation={"aptitude","verbal","communication","reasoning","pseudocode","computational_thinking"}
    if company=="tcs_nqt" and role in {"ninja","digital","prime"}:
        for d in domains:
            weights[d]=(1.0 if d in foundation else .55) if role=="ninja" else (
                1.0 if d in coding else .8 if role=="digital" else .65)
    elif company=="infosys" and role in {"infytq","specialist_program"}:
        for d in domains:
            weights[d]=(1.0 if d in coding else .6) if role=="specialist_program" else (
                1.0 if d in foundation or d=="coding" else .8)
    return {sid:weights[sid.split(".",1)[0]] for sid in all_canonical_ids() if sid.split(".",1)[0] in weights}

def directory():
    return [{"id":key,"name":bp.get("name",key),"status":"configured_unverified",
             "roles":bp.get("hiring_tracks",[])} for key,bp in BLUEPRINTS.items()]+[
             {"id":key,"name":name,"status":"blueprint_pending","roles":[]} for key,name in PLANNED.items()]

def relevance(question, company, weights, language):
    skill=question.get("skill_id","")
    domain=skill.split(".",1)[0]
    lang=question.get("language") or (domain if domain in LANGUAGES else None)
    if lang and lang!=language and lang!="sql":
        return None
    if not weights.get(skill):
        return None
    tagged=company is not None and company in {company_id(x) for x in question.get("companies",[]) if isinstance(x,str)}
    return "source_company_tag" if tagged else "shared_pattern"

def ordered_questions(questions, company, weights, language, levels):
    rows=[]
    for q in questions:
        relation=relevance(q,company,weights,language)
        if not relation:
            continue
        sid=q["skill_id"]
        rows.append({**q,"relevance":relation,"launchable":q.get("format")=="single"})
    return sorted(rows,key=lambda q:(not q["launchable"], q["relevance"]!="source_company_tag",
        levels.get(q["skill_id"],0),-weights[q["skill_id"]],q["id"]))


def preparation_coverage(weights, records, skills, levels):
    """Evidence counts within the configured pattern lens, not hiring readiness.

    Never remove missing or unassessed skills from the denominator. Released
    supply and observed independent outcomes are separate sets.
    """
    required = set(weights)
    supplied = {r.skill_id for r in records if r.skill_id in required}
    observed = {s["skill_id"] for s in skills if s.get("skill_id") in required
                and s.get("distinct_questions", 0) > 0}
    demonstrated = {sid for sid in observed if levels.get(sid, 0) >= 3}
    mastered = {sid for sid in observed if levels.get(sid, 0) == 5}
    return {"basis": "configured_pattern_scope_not_verified_employer_requirements",
            "required_skills": len(required), "skills_with_released_supply": len(supplied),
            "skills_without_released_supply": len(required - supplied),
            "independently_observed_skills": len(observed),
            "unassessed_skills": len(required - observed),
            "demonstrated_skills": len(demonstrated), "mastered_skills": len(mastered),
            "demonstrated_coverage": round(len(demonstrated) / len(required), 4) if required else None}
