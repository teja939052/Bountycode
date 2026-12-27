"""Canonical company relevance policy shared by planner and company workspace.

Company labels are source tags, not proof of actual exam provenance.
All recommendations are lenses over existing canonical skills and released items.
"""
from app.data.company_blueprints import company_blueprints
from app.services.question_release import normalize_tag
from app.services.skill_taxonomy import all_canonical_ids

BLUEPRINTS = company_blueprints["company_blueprints"]
# The founder's initial company-lens target.  Keep this ordered tuple as the
# source of directory order; blueprint and planned dictionaries are lookup
# tables, not an implicit product roster.
FOUNDER_TARGET_COMPANY_IDS = (
    "tcs_nqt", "infosys", "wipro_nlth", "accenture", "cognizant",
    "capgemini", "hcltech", "tech_mahindra", "ltimindtree", "ibm",
    "deloitte", "cgi", "mphasis", "hexaware", "persistent", "virtusa",
    "ntt_data", "dxc", "coforge", "genpact",
)

# These labels occur in historical source material, but are not part of the
# founder target and have no configured employer blueprint here.
LEGACY_SOURCE_LABELS = {"birlasoft": "Birlasoft", "ust": "UST"}

ALIASES = {
    "tcs": "tcs_nqt", "tcs_nqt": "tcs_nqt",
    "tata_consultancy_services": "tcs_nqt",
    "wipro": "wipro_nlth", "wipro_nlth": "wipro_nlth",
    "cognizant_genc": "cognizant", "cognizant_gen_c": "cognizant",
    "cap_gemini": "capgemini",
    "hcl_tech": "hcltech", "hcl_technologies": "hcltech",
    "lti_mindtree": "ltimindtree", "nttdata": "ntt_data",
    "dxc_technology": "dxc", "persistent_systems": "persistent",
    "techmahindra": "tech_mahindra",
    # Historical source labels are normalized only; they do not become target
    # blueprints or acquire employer-specific requirements.
    "birlasoft": "birlasoft", "birla_soft": "birlasoft",
    "ust": "ust", "u_s_t": "ust", "ust_global": "ust",
}
GROUPS = {
    "quantitative_aptitude":{"aptitude"}, "numerical_ability":{"aptitude"},
    "logical_reasoning":{"reasoning","pseudocode"}, "reasoning_ability":{"reasoning","pseudocode"},
    "verbal_ability":{"verbal","communication"}, "analytical_reasoning":{"reasoning","computational_thinking"},
    "problem_solving":{"dsa","computational_thinking","pseudocode"},
    "programming_fundamentals":{"coding","c","cpp","python","java"},
    "coding":{"coding","dsa","c","cpp","python","java"},
    "technical_fundamentals":{"sql","dbms","cs_fundamentals","os","networking","cn","oop","software_engineering","architecture","computer_architecture"},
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

def _directory_row(key):
    blueprint = BLUEPRINTS.get(key)
    if blueprint:
        return {"id": key, "name": blueprint.get("name", key),
                "status": "configured_unverified",
                "roles": blueprint.get("hiring_tracks", [])}
    return {"id": key, "name": PLANNED[key], "status": "blueprint_pending",
            "roles": []}


def directory(include_legacy=False):
    """Return the deterministic founder target directory.

    Legacy source labels are opt-in so historical tags remain inspectable
    without changing the 20-company target or presenting them as configured.
    """
    rows = [_directory_row(key) for key in FOUNDER_TARGET_COMPANY_IDS]
    if include_legacy:
        rows.extend({"id": key, "name": name, "status": "blueprint_pending",
                     "roles": []} for key, name in LEGACY_SOURCE_LABELS.items())
    return rows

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


def selected_role(company, role=""):
    """Resolve the existing default track without inventing an employer role.

    Explicit choices remain unchanged and are validated by preparation_weights.
    Unconfigured and unified lenses retain their role-free shared practice mode.
    """
    if role:
        return role
    bp = BLUEPRINTS.get(company_id(company))
    return next(iter(bp.get("hiring_tracks", [])), "") if bp else ""


def preparation_weights(company, role="", language="python"):
    """Use the same language-scoped canonical lens in prep and timed practice."""
    key = company_id(company)
    bp = BLUEPRINTS.get(key)
    if key != "unified" and not bp and key not in PLANNED:
        raise ValueError("Unknown company lens")
    if language not in LANGUAGES:
        raise ValueError("Unsupported preparation language")
    if bp:
        role = selected_role(key, role)
        if role not in bp.get("hiring_tracks", []):
            raise ValueError("Select a configured role")
        weights = role_weights(bp, role, key)
    else:
        if role and not (key in PLANNED and role == "general"):
            raise ValueError("Role blueprint is not configured")
        weights = {s:1.0 for s in all_canonical_ids() if s.split(".",1)[0] in GENERAL}
    return {s:w for s,w in weights.items()
            if s.split(".",1)[0] not in LANGUAGES or s.split(".",1)[0] == language}


def coverage_summary(weights, known, levels):
    """Tracked canonical skill coverage, never a hiring probability."""
    required = set(weights)
    measured = required & set(known)
    mastered = {s for s in measured if levels.get(s,0)==5}
    return {"status":"blueprint_unverified","score":None,
            "required_skills":len(required),"measured_skills":len(measured),
            "mastered_skills":len(mastered),
            "measurement_coverage":round(len(measured)/len(required),4) if required else 0,
            "scope":"language_scoped_canonical_skills_not_employer_certification"}
