"""Offline, review-only curriculum mapping and inventory.

Nothing here changes the teaching registry, question bank, user evidence, or release
status. The canonical skill namespace remains the source of skill identity.
"""
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
import json
import re

from app.services.question_release import digest
from app.services.skill_taxonomy import all_canonical_ids, graph_skill_id, is_canonical

SCHEMA_VERSION = 1


def git_blob_sha(data: bytes) -> str:
    return sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _identity(row):
    return row.get("slug") or row.get("lesson_id") or row.get("id")


def _skill(row):
    """Resolve explicit identities only. Conflicting explicit identities abstain."""
    binding = row.get("candidate_binding")
    values = [row.get(k) for k in ("skill_id", "canonical_skill_id", "canonical_skill", "srs_concept_tag")]
    if isinstance(binding, dict):
        values.append(binding.get("skill_id"))
    present = [v for v in values if v is not None and v != ""]
    ids = [graph_skill_id(v) for v in present]
    if not ids:
        return None, "missing_explicit_skill"
    if any(v is None for v in ids):
        return None, "unrecognized_explicit_skill"
    if len(set(ids)) != 1:
        return None, "conflicting_skill_bindings"
    return ids[0], None


def prompt_key(value):
    return " ".join(value.casefold().split()) if isinstance(value, str) else ""


def numeric_template(value):
    # A review hint, never an assertion of semantic equivalence. Replacing
    # numbers can erase important boundary conditions (zero, negatives, etc.).
    return re.sub(r"(?<![\w])[-+]?\d+(?:\.\d+)?(?![\w])", "<number>", prompt_key(value))


def validate_catalogue(catalogue):
    if catalogue.get("schema_version") != SCHEMA_VERSION or catalogue.get("status") != "UNVERIFIED_UNPUBLISHED":
        raise ValueError("unsupported or promoted proposal catalogue")
    nodes = {}
    for node in catalogue["components"]:
        key, skill = node["id"], node["skill_id"]
        if (not isinstance(skill, str) or not is_canonical(skill) or not isinstance(key, str)
                or not key.startswith(skill+".") or key == skill+"." or key in nodes
                or node.get("status") != "PROPOSED" or not node.get("principle")):
            raise ValueError(f"invalid or duplicate component: {key}")
        deps = node.get("prerequisites")
        if not isinstance(deps,list) or any(not isinstance(d,str) for d in deps) or len(deps)!=len(set(deps)):
            raise ValueError(f"invalid prerequisites: {key}")
        nodes[key] = node
    active, done = set(), set()
    def visit(key):
        if key in active:
            raise ValueError(f"component prerequisite cycle: {key}")
        if key in done:
            return
        if key not in nodes:
            raise ValueError(f"unknown component prerequisite: {key}")
        active.add(key)
        for d in nodes[key]["prerequisites"]:
            visit(d)
        active.remove(key)
        done.add(key)
    for key in nodes:
        visit(key)
    sources = {}
    for src in catalogue["sources"]:
        name = src["path"]
        sha = src["git_blob_sha"]
        if (name in sources or not isinstance(name,str) or not name.startswith("app/data/intake/")
                or not re.fullmatch(r"[0-9a-f]{40}",sha) or type(src["count"]) is not int or src["count"]<1):
            raise ValueError(f"invalid source: {name}")
        sources[name]=src
    bindings = {}
    for row in catalogue["lesson_bindings"]:
        lid = row["lesson_id"]
        if (lid in bindings or not isinstance(lid,str) or not lid
                or row["source"] not in sources or row.get("review_status")!="UNVERIFIED"
                or not row.get("lesson_version") or not row.get("title") or not row.get("contract")
                or not isinstance(row.get("components"),list) or not row["components"]
                or len(set(row["components"]))!=len(row["components"])
                or any(c not in nodes or nodes[c]["skill_id"]!=row["skill_id"] for c in row["components"])):
            raise ValueError(f"invalid lesson binding: {lid}")
        bindings[lid]=row
    question_sources,question_bindings={},{}
    for src in catalogue.get("question_sources",[]):
        name,sha=src["path"],src["git_blob_sha"]
        if (not isinstance(name,str) or not name.startswith("app/") or name in question_sources
                or not re.fullmatch(r"[0-9a-f]{40}",sha) or type(src["count"]) is not int or src["count"]<1):
            raise ValueError(f"invalid question source: {name}")
        question_sources[name]=src
    for row in catalogue.get("question_bindings",[]):
        qid=row["question_id"]
        skill=row["skill_id"]
        if (not isinstance(qid,str) or not qid or qid in question_bindings
                or row["source"] not in question_sources or row.get("review_status")!="UNVERIFIED"
                or not isinstance(skill,str) or not is_canonical(skill)
                or not isinstance(row.get("proposed_family"),str) or not row["proposed_family"].strip()
                or not isinstance(row.get("contract"),str) or not row["contract"].strip()
                or not isinstance(row.get("components"),list) or not row["components"]
                or len(set(row["components"]))!=len(row["components"])
                or any(c not in nodes or nodes[c]["skill_id"]!=skill for c in row["components"])):
            raise ValueError(f"invalid question binding: {qid}")
        question_bindings[qid]=row
    return nodes,sources,bindings,question_sources,question_bindings


def _questions(row):
    for group in ("interactive_practice","assessment"):
        values=row.get(group,[])
        if isinstance(values,dict):
            values=values.get("questions",[])
        if isinstance(values,list):
            for i,q in enumerate(values):
                if isinstance(q,dict):
                    yield group,i,q


def inventory(catalogue, lesson_sources, question_sources):
    """Build deterministic review-only inventory from (source, blob_sha, rows).

    Lesson and question inputs are deliberately separate. Embedded lesson checks
    remain formative; they are never proposed as independent assessments.
    """
    nodes,sources,bindings,question_pins,question_bindings=validate_catalogue(catalogue)
    lessons,questions=[],[]
    prompt_groups,templates=defaultdict(list),defaultdict(list)
    lesson_ids,question_ids=Counter(),Counter()
    current_sources={}
    for name,sha,rows in sorted(lesson_sources,key=lambda x:x[0]):
        if name in current_sources:
            raise ValueError("duplicate lesson source: "+name)
        current_sources[name]=(sha,len(rows))
        for row in rows:
            if not isinstance(row,dict):
                lessons.append({"source":name,"blockers":["invalid_lesson_record"]})
                continue
            lid=_identity(row)
            skill,issue=_skill(row)
            if isinstance(lid,str) and lid:
                lesson_ids[lid]+=1
            entry={"source":name,"lesson_id":lid,"skill_id":skill,"source_sha256":digest(row),
                   "title":row.get("title"),"version":row.get("content_version",row.get("version")),
                   "proposed_components":[],"blockers":[],"publication_authorized":False}
            if not isinstance(lid,str) or not lid:
                entry["blockers"].append("missing_lesson_identity")
            if issue:
                entry["blockers"].append(issue)
            binding=bindings.get(lid) if isinstance(lid,str) else None
            if binding:
                src=sources[binding["source"]]
                if (name!=binding["source"] or sha!=src["git_blob_sha"] or len(rows)!=src["count"]
                        or entry["version"]!=binding["lesson_version"] or skill!=binding["skill_id"]
                        or entry["title"]!=binding["title"]):
                    entry["blockers"].append("binding_source_drift")
                else:
                    entry["proposed_components"]=list(binding["components"])
                    entry["review_contract"]=binding["contract"]
            else:
                entry["blockers"].append("micro_component_authoring_required")
            entry["blockers"].append("independent_semantic_review_required")
            lessons.append(entry)
            example=row.get("worked_example")
            if isinstance(example,dict):
                p=prompt_key(example.get("problem"))
                if p:
                    prompt_groups[p].append({"source":name,"lesson_id":lid,"role":"worked_example"})
            for group,i,q in _questions(row):
                p=prompt_key(q.get("question") or q.get("prompt"))
                if p:
                    ref={"source":name,"lesson_id":lid,"role":group,"index":i}
                    prompt_groups[p].append(ref)
                    if numeric_template(p)!=p:
                        templates[numeric_template(p)].append(ref)
    current_question_sources={}
    for name,sha,rows in sorted(question_sources,key=lambda x:x[0]):
        if name in current_question_sources:
            raise ValueError('duplicate question source: '+name)
        current_question_sources[name]=(sha,len(rows))
        for row in rows:
            if not isinstance(row,dict):
                questions.append({"source":name,"blockers":["invalid_question_record"]})
                continue
            qid=row.get("id")
            if isinstance(qid,str) and qid:
                question_ids[qid]+=1
            skill,issue=_skill(row)
            proposed=[c for c,n in nodes.items() if n["skill_id"]==skill]
            # Broad skill match is only a reviewer navigation aid.
            entry={"source":name,"question_id":qid,"skill_id":skill,"source_sha256":digest(row),
                   "candidate_components_in_skill":sorted(proposed),"assigned_components":[],
                   "family_assigned":False,"proposed_components":[],"proposed_family":None,
                   "publication_authorized":False,"blockers":[]}
            if not isinstance(qid,str) or not qid:
                entry["blockers"].append("missing_question_identity")
            if issue:
                entry["blockers"].append(issue)
            binding=question_bindings.get(qid) if isinstance(qid,str) else None
            if binding:
                src=question_pins[binding["source"]]
                if (name!=binding["source"] or sha!=src["git_blob_sha"] or len(rows)!=src["count"]
                        or row.get("skill_id")!=binding.get("original_skill_binding")
                        or issue not in (None,"missing_explicit_skill")
                        or (skill is not None and skill!=binding["skill_id"])):
                    entry["blockers"].append("binding_source_drift")
                else:
                    entry["proposed_skill_id"]=binding["skill_id"]
                    entry["proposed_components"]=list(binding["components"])
                    entry["proposed_family"]=binding["proposed_family"]
                    entry["review_contract"]=binding["contract"]
            entry["blockers"]+=["micro_component_review_required","semantic_family_review_required"]
            questions.append(entry)
            p=prompt_key(row.get("question") or row.get("prompt") or row.get("text"))
            if p:
                ref={"source":name,"question_id":qid,"role":"question_bank"}
                prompt_groups[p].append(ref)
                if numeric_template(p)!=p:
                    templates[numeric_template(p)].append(ref)
    for rows,id_key,counts in ((lessons,"lesson_id",lesson_ids),(questions,"question_id",question_ids)):
        for e in rows:
            key=e.get(id_key)
            if isinstance(key,str) and counts[key]>1:
                e["blockers"].append("duplicate_identity")
                e["proposed_components"]=[]
                if id_key=="question_id":
                    e["proposed_family"]=None
                    e.pop("proposed_skill_id",None)
                    e.pop("review_contract",None)
    by_skill=defaultdict(lambda:{"lessons":0,"proposed_lessons":0,"questions":0,"proposed_questions":0})
    for e in lessons:
        if e.get("skill_id"):
            by_skill[e["skill_id"]]["lessons"]+=1
            by_skill[e["skill_id"]]["proposed_lessons"]+=bool(e.get("proposed_components"))
    for e in questions:
        if e.get("skill_id"):
            by_skill[e["skill_id"]]["questions"]+=1
        if e.get("proposed_components"):
            by_skill[e["proposed_skill_id"]]["proposed_questions"]+=1
    proposed_families=defaultdict(list)
    for e in questions:
        if e.get("proposed_family"):
            proposed_families[e["proposed_family"]].append({"source":e["source"],"question_id":e["question_id"]})
    drift=[name for name,src in sources.items() if current_sources.get(name)!=(src["git_blob_sha"],src["count"])]
    drift+= [name for name,src in question_pins.items() if current_question_sources.get(name)!=(src["git_blob_sha"],src["count"])]
    return {"mode":"review_only","schema_version":SCHEMA_VERSION,"published":0,
            "summary":{"lessons":len(lessons),"questions":len(questions),
                       "proposed_lessons":sum(bool(e.get("proposed_components")) for e in lessons),
                       "proposed_questions":sum(bool(e.get("proposed_components")) for e in questions),
                       "unmapped_questions":len(questions),
                       "distinct_proposed_question_families":len(proposed_families),"components":len(nodes),
                       "drifted_or_missing_catalogue_sources":sorted(drift),
                       "lesson_blockers":dict(Counter(b for e in lessons for b in e["blockers"])),
                       "question_blockers":dict(Counter(b for e in questions for b in e["blockers"]))},
            "skills":[{"skill_id":sid,**by_skill[sid]} for sid in sorted(all_canonical_ids())],
            "lessons":lessons,"questions":questions,
            "proposed_shared_question_families":[{"family":k,"locations":v} for k,v in sorted(proposed_families.items()) if len(v)>1],
            "exact_prompt_review_groups":[{"locations":v} for _,v in sorted(prompt_groups.items()) if len(v)>1],
            "numeric_template_review_groups":[{"locations":v} for _,v in sorted(templates.items()) if len(v)>1],
            "limitations":["Component proposals are not reviewed mappings, prerequisite authority or release approval.",
                           "Source-pinned question proposals require semantic review; other candidates only share the explicit broad skill. No authoritative family or component is assigned.",
                           "Prompt similarity flags are triage, not semantic equivalence. Embedded lesson checks remain formative."]}


def read_source(root, name):
    root=Path(root).resolve()
    p=(root/name).resolve()
    if not p.is_relative_to(root):
        raise ValueError("source path escapes root")
    data=p.read_bytes()
    rows=json.loads(data.decode("utf-8-sig"))
    if isinstance(rows,dict):
        rows=rows.get("questions",rows.get("lessons"))
    if not isinstance(rows,list):
        raise ValueError("unsupported source envelope: "+name)
    return name,git_blob_sha(data),rows
