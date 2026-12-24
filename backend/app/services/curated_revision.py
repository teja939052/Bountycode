"""Founder-authorized source revision catalog.

This is a reference-learning projection of the existing curated banks, not a
second grading/evidence engine. Exact approved bank bytes are checked before
use. Never serve hidden tests, private grading contracts or reserved checks.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import re
from app.services.company_lens import company_id, BLUEPRINTS, PLANNED, GROUPS
from app.services.skill_taxonomy import graph_skill_id, CANONICAL_SKILL_DOMAINS

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"app/data/releases/founder_curated_revision_manifest.json"
LANGS={"c","cpp","python","java","sql"}

def blob_sha(data):
    return hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()

def strings(value):
    if isinstance(value,str):
        return [value] if value.strip() else []
    if isinstance(value,list):
        return [s for s in value if isinstance(s,str) and s.strip()]
    return []

def plain(value):
    if isinstance(value,str):
        return value
    if isinstance(value,(int,float,bool)):
        return str(value)
    if isinstance(value,list):
        return "\n".join(plain(v) for v in value)
    return ""

def options(raw):
    value=raw.get("options")
    if isinstance(value,dict):
        return [{"id":str(k),"text":plain(v)} for k,v in sorted(value.items()) if plain(v)]
    if isinstance(value,list):
        return [{"id":str(v.get("id",i)) if isinstance(v,dict) else str(i),
                 "text":plain(v.get("text")) if isinstance(v,dict) else plain(v)}
                for i,v in enumerate(value) if plain(v.get("text") if isinstance(v,dict) else v)]
    return []

def source_tags(raw):
    tags=strings(raw.get("companies"))+strings(raw.get("company"))+strings(raw.get("company_tags"))
    assoc=raw.get("company_associations")
    if isinstance(assoc,list):
        tags.extend(a["company"] for a in assoc if isinstance(a,dict) and isinstance(a.get("company"),str))
    return sorted({company_id(x) for x in tags if x.strip()})

def source_domain(raw,default):
    if default=="aptitude":
        return {"logical_reasoning":"reasoning","verbal_ability":"verbal"}.get(raw.get("section"),default)
    return default

def structure(raw,domain):
    candidate=raw.get("skill_id") or raw.get("skill_id_candidate") or ""
    if domain=="dsa" and isinstance(candidate,str) and candidate.startswith("dsa."):
        return candidate.split(".")[1]
    return plain(raw.get("topic") or raw.get("topic_slug")) or "General"

def language_set(raw,domain):
    refs=raw.get("reference_implementations")
    langs=set(refs)&LANGS if isinstance(refs,dict) else set()
    language=raw.get("language")
    if isinstance(language,str) and language.lower() in LANGS:
        langs.add(language.lower())
    if domain in LANGS:
        langs.add(domain)
    return sorted(langs)

def topic_key(value):
    return re.sub(r"[^a-z0-9]+","_",plain(value).casefold()).strip("_")

# Exact, domain-scoped topic aliases. Never assign a generic fallback skill.
TOPIC_ALIASES = {
    ("aptitude","number_system"): "aptitude.number_systems",
    ("aptitude","percentages"): "aptitude.percentage_fundamentals",
    ("aptitude","simplification_and_approximation"): "aptitude.simplification",
    ("aptitude","hcf_and_lcm"): "aptitude.hcf_lcm",
    ("aptitude","fractions_and_decimals"): "aptitude.fractions_decimals",
    ("aptitude","ratio_and_proportion"): "aptitude.ratio_proportion",
    ("aptitude","problems_on_ages"): "aptitude.ages",
    ("aptitude","time_speed_and_distance"): "aptitude.speed_time_distance",
    ("aptitude","trains_boats_and_streams"): "aptitude.trains_boats_streams",
    ("aptitude","pipes_and_cisterns"): "aptitude.pipes_cisterns",
    ("aptitude","permutations_and_combinations"): "aptitude.permutations_combinations",
    ("aptitude","mixtures_and_alligation"): "aptitude.mixtures_alligation",
    ("reasoning","coding_and_decoding"): "reasoning.coding_decoding",
    ("reasoning","directions"): "reasoning.direction_sense",
    ("reasoning","ranking_and_ordering"): "reasoning.ordering_ranking",
    ("reasoning","clocks_and_calendars"): "reasoning.clocks_calendars",
    ("verbal","vocabulary_synonyms"): "verbal.vocabulary",
    ("verbal","vocabulary_antonyms"): "verbal.vocabulary",
    ("verbal","subject_verb_agreement"): "verbal.grammar",
    ("verbal","tenses_and_verb_forms"): "verbal.grammar",
    ("verbal","articles_and_prepositions"): "verbal.grammar",
    ("verbal","sentence_ordering"): "verbal.para_jumbles",
}

def revision_skill(raw,domain):
    for key in ("canonical_skill_id","skill_id","skill_id_candidate","canonical_skill"):
        candidate=graph_skill_id(raw.get(key))
        if candidate:
            return candidate
    topic=topic_key(raw.get("topic") or raw.get("topic_slug"))
    alias=TOPIC_ALIASES.get((domain,topic))
    if alias:
        return graph_skill_id(alias)
    candidates={domain+"."+key for key,label in CANONICAL_SKILL_DOMAINS.get(domain,{}).items()
                if topic and topic in {topic_key(key),topic_key(label)}}
    return next(iter(candidates)) if len(candidates)==1 else None

def revision_item(bank,raw):
    domain=source_domain(raw,bank["domain"])
    prompt=plain(raw.get("question") or raw.get("prompt") or raw.get("text"))
    if not prompt or not isinstance(raw.get("id"),str) or not raw["id"]:
        raise ValueError("Missing source question identity or prompt")
    return {"id":bank["bank_id"]+":"+raw["id"],"source_id":raw["id"],
        "domain":domain,"topic":structure(raw,domain),"subtopic":plain(raw.get("subtopic") or raw.get("sub_topic")),
        "title":plain(raw.get("title")) or prompt[:160],"difficulty":plain(raw.get("difficulty")).lower() or "unspecified",
        "format":plain(raw.get("question_type") or raw.get("type")) or ("single_choice" if options(raw) else "reference"),
        "languages":language_set(raw,domain),"companies":source_tags(raw),
        "canonical_skill":revision_skill(raw,domain),
        "pattern":plain(raw.get("pattern_id") or raw.get("pattern")) or structure(raw,domain),
        "mode":"founder_reviewed_revision","graded":False}

@lru_cache(maxsize=1)
def inventory():
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("schema_version")!=1 or not manifest.get("authorization",{}).get("statement"):
        raise ValueError("Missing founder authorization")
    result={};errors=[];loaded=0
    for bank in manifest["banks"]:
        try:
            path=(ROOT/bank["path"]).resolve()
            if not path.is_relative_to(ROOT):raise ValueError("path escapes repository")
            data=path.read_bytes()
            if blob_sha(data)!=bank["git_blob_sha"]:raise ValueError("approved source hash changed")
            doc=json.loads(data.decode("utf-8-sig"))
            rows=doc if isinstance(doc,list) else doc["questions"]
            if not isinstance(rows,list) or len(rows)!=bank["count"]:raise ValueError("source count mismatch")
            batch={}
            for raw in rows:
                if not isinstance(raw,dict):raise ValueError("invalid question")
                if raw.get("assessment_only") is True or str(raw.get("trust_status","")).upper() in {"REVOKED","QUARANTINED"}:
                    continue
                item=revision_item(bank,raw)
                if item["id"] in batch or item["id"] in result:raise ValueError("duplicate source identity")
                batch[item["id"]]=(item,raw,doc if isinstance(doc,dict) else {})
            result.update(batch);loaded+=1
        except (OSError,ValueError,TypeError,KeyError) as exc:
            errors.append({"bank":bank["bank_id"],"reason":str(exc)})
    return result,{"approved_source_records":sum(b["count"] for b in manifest["banks"]),
                   "loaded_banks":loaded,"loaded_records":len(result),"blocked_banks":errors}

def company_relation(item,company):
    if company=="unified":return "shared_pattern"
    if company in item["companies"]:return "source_company_tag"
    bp=BLUEPRINTS.get(company)
    if bp:
        domains=set().union(*(GROUPS.get(c,set()) for c in bp.get("competencies",[])))
        if item["domain"] in domains or (item["domain"]=="cn" and "networking" in domains):
            return "shared_pattern"
        return None
    if company in PLANNED:return "shared_pattern"
    return None

def browse(company="unified",domain="",topic="",difficulty="",language="",search="",page=1,limit=24,tagged_only=False,pattern="",question_format=""):
    rows,status=inventory()
    items=[]
    for item,_,_ in rows.values():
        relation=company_relation(item,company)
        if relation is None or tagged_only and relation!="source_company_tag":continue
        items.append({**item,"relevance":relation})
    facets={"domains":dict(Counter(q["domain"] for q in items)),
            "topics":dict(Counter(q["topic"] for q in items if not domain or q["domain"]==domain)),
            "difficulties":dict(Counter(q["difficulty"] for q in items)),
            "languages":dict(Counter(lang for q in items for lang in q["languages"])),
            "formats":dict(Counter(q["format"] for q in items))}
    filtered=[q for q in items if (not domain or q["domain"]==domain) and (not topic or q["topic"]==topic)
        and (not question_format or q["format"]==question_format)
        and (not pattern or q["pattern"]==pattern)
        and (not difficulty or q["difficulty"]==difficulty) and (not language or not q["languages"] or language in q["languages"])
        and (not search or search.casefold() in (q["title"]+" "+q["source_id"]+" "+q["topic"]+" "+q["pattern"]).casefold())]
    filtered.sort(key=lambda q:(q["relevance"]!="source_company_tag",q["domain"],q["topic"],q["source_id"],q["id"]))
    total=len(filtered)
    return {"items":filtered[(page-1)*limit:page*limit],"total":total,"pages":max(1,(total+limit-1)//limit),"page":page,
            "facets":facets,"inventory":status}

def hybrid():
    rows,status=inventory()
    groups=defaultdict(lambda:{"count":0,"companies":set(),"skills":set(),"example":None})
    for item,_,_ in rows.values():
        key=(item["domain"],item["pattern"])
        group=groups[key];group["count"]+=1;group["companies"].update(set(item["companies"]) & (set(BLUEPRINTS) | set(PLANNED)))
        if item["canonical_skill"]:group["skills"].add(item["canonical_skill"])
        if group["example"] is None or (item["difficulty"]=="easy" and group["example"]["difficulty"]!="easy"):
            group["example"]={"id":item["id"],"difficulty":item["difficulty"]}
    result=[{"domain":domain,"pattern":pattern,"questions":g["count"],"companies":sorted(g["companies"]),
             "skills":sorted(g["skills"]),"worked_example_id":g["example"]["id"]} for (domain,pattern),g in groups.items()]
    return {"patterns":sorted(result,key=lambda g:(-len(g["companies"]),-g["questions"],g["domain"],g["pattern"])),
            "inventory":status,"basis":"Distinct company source associations in the curated bank, not measured employer exam frequency."}

def public_datasets(raw,doc):
    datasets=doc.get("datasets")
    if not isinstance(datasets,dict):return []
    ids=strings(raw.get("dataset_ids"))+strings(raw.get("dataset_id"))
    result=[]
    for dataset_id in dict.fromkeys(ids):
        data=datasets.get(dataset_id)
        if not isinstance(data,dict):continue
        selected={k:data[k] for k in ("title","description","assumptions","columns","rows",
            "holes_kb","requests_kb","references","cylinder_range","start","requests","initial_direction") if k in data}
        tables=data.get("tables")
        if isinstance(tables,dict):
            names=strings(raw.get("referenced_tables"))
            selected["tables"]={name:{k:table[k] for k in ("ddl","columns","rows","types") if k in table}
                for name,table in tables.items() if isinstance(table,dict) and (not names or name in names)}
        result.append({"id":dataset_id,**selected})
    return result

def question(item_id):
    found=inventory()[0].get(item_id)
    if found is None:return None
    item,raw,doc=found
    # Only authored public example fields; never arbitrary nested evaluation data.
    examples=raw.get("public_examples")
    if isinstance(examples,list):
        examples=[{k:plain(e[k]) for k in ("input_display","output_display","input","output","explanation") if k in e}
                  for e in examples if isinstance(e,dict)]
    else:examples=[]
    return {**item,"version":revision_version(item_id),"question":plain(raw.get("question") or raw.get("prompt") or raw.get("text")),
            "code":plain(raw.get("question_code") or raw.get("code_snippet") or raw.get("starter_code") or raw.get("code")),
            "options":options(raw),"hints":strings(raw.get("hints")),"examples":examples,
            "dataset_ids":strings(raw.get("dataset_ids"))+strings(raw.get("dataset_id")),
            "datasets":public_datasets(raw,doc),
            "reference_available":True}

def first_present(raw,*keys):
    return next((raw[k] for k in keys if k in raw and raw[k] is not None and raw[k]!=""),None)

def answer(item_id,language=""):
    found=inventory()[0].get(item_id)
    if found is None:return None
    item,raw,_=found
    refs=raw.get("reference_implementations")
    implementations={}
    if isinstance(refs,dict):
        for lang,value in refs.items():
            if lang in LANGS and isinstance(value,dict) and isinstance(value.get("source"),str):
                implementations[lang]=value["source"]
    # Source answer letters are preserved, not silently regraded.
    # Inspect existing source only after the authorized reference is opened.
    # Python uses AST; C/C++/Java expose lexical landmarks, never runtime traces.
    from app.services.source_analysis import inspect_source, LANGUAGES
    from app.services.revision_visuals import source_replay
    analysis = {lang: inspect_source(code, lang) for lang, code in implementations.items()
                if lang in LANGUAGES and (not language or lang == language)}
    reference_code = plain(raw.get("reference_code") or raw.get("solution_code") or raw.get("corrected_code") or raw.get("repaired_code"))
    explicit_lang = raw.get("language") or (item["languages"][0] if len(item["languages"]) == 1 else "")
    if reference_code and isinstance(explicit_lang, str) and explicit_lang in LANGUAGES and explicit_lang not in implementations and (not language or language == explicit_lang):
        analysis[explicit_lang] = inspect_source(reference_code, explicit_lang)
    # Code-output and debugging questions often have authored question source
    # but no separate reference implementation. Inspect that source only
    # after answer reveal; never reinterpret it as an optimal solution.
    question_code = plain(raw.get("question_code") or raw.get("code_snippet") or raw.get("starter_code") or raw.get("code"))
    question_analysis = None
    if question_code and isinstance(explicit_lang, str) and explicit_lang in LANGUAGES and (not language or language == explicit_lang):
        question_analysis = {"language": explicit_lang, "trace": inspect_source(question_code, explicit_lang)}
    return {"id":item_id,"version":revision_version(item_id),"reference_analysis":analysis,"question_analysis":question_analysis,"source_replay":source_replay(raw),"reference_code_language":explicit_lang if isinstance(explicit_lang, str) and explicit_lang in LANGUAGES and explicit_lang in analysis and explicit_lang not in implementations else None,"answer":plain(first_present(raw,"correct_answer","answer_text","answer","reference_solution","solution")),
            "answer_key":plain(first_present(raw,"correct_option_id","answer_key","correct_index")),
            "explanation":plain(raw.get("explanation") or raw.get("solution") or raw.get("reference_solution")),
            "reference_implementations":{k:v for k,v in implementations.items() if not language or k==language},
            "reference_code":reference_code,
            "graded":False,"mode":"reference_review"}


def revision_version(item_id):
    found=inventory()[0].get(item_id)
    if not found:
        return None
    return hashlib.sha256(json.dumps(found[1],sort_keys=True,ensure_ascii=False,
                                      separators=(",",":")).encode()).hexdigest()

@lru_cache(maxsize=1)
def company_coverage():
    rows,_=inventory()
    counts=Counter(c for item,_,_ in rows.values() for c in item["companies"])
    return {c:counts[c] for c in sorted(set(BLUEPRINTS)|set(PLANNED))}

REVISION_PREFIX="curated-revision:"
REVISION_STATE="reference_review"

async def reviewed_items(session,uid,item_ids):
    from sqlalchemy import select
    from app.models.learning import LearningSession
    keys={REVISION_PREFIX+i:i for i in item_ids}
    if not keys:
        return set()
    rows=(await session.execute(select(LearningSession.lesson_id,LearningSession.content_version).where(
        LearningSession.user_id==uid,LearningSession.state==REVISION_STATE,
        LearningSession.completed.is_(True),LearningSession.lesson_id.in_(keys)))).all()
    return {keys[key] for key,version in rows if revision_version(keys[key])==version}

async def mark_reviewed(session,uid,item_id,version):
    from sqlalchemy.dialects.postgresql import insert
    from app.models.learning import LearningSession
    from datetime import datetime, timezone
    current=revision_version(item_id)
    if current is None or version!=current or len(REVISION_PREFIX+item_id)>255:
        raise ValueError("Question unavailable or source version changed")
    now=datetime.now(timezone.utc)
    stmt=insert(LearningSession).values(user_id=uid,lesson_id=REVISION_PREFIX+item_id,
        content_version=current,state=REVISION_STATE,current_step_index=0,step_results={"reference_reviewed":True},
        submissions=[],hints_used={},simulation_states={},max_retries_per_step=1,completed=True,completed_at=now)
    stmt=stmt.on_conflict_do_update(index_elements=["user_id","lesson_id"],
        set_={"content_version":current,"completed":True,"completed_at":now,"updated_at":now,
              "step_results":{"reference_reviewed":True}},
        where=(LearningSession.state==REVISION_STATE)&
              ((LearningSession.content_version!=current)|LearningSession.completed.is_(False)))
    await session.execute(stmt)
    return item_id in await reviewed_items(session,uid,[item_id])
