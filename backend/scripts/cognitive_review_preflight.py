"""Read-only authoring review queue. Run from backend.

python -m scripts.cognitive_review_preflight --output cognitive_review.json
Never copies items into serving banks or changes trust/review labels on disk.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import is_canonical
from app.services.cognitive_protocol import protocol_item
from app.services.cognitive_checks import check_mapping

ROOT=Path(__file__).resolve().parents[1]/"app/data/research"
BANKS=("binary_search_repair_candidates.json","dsa_misconception_curriculum_v1.json",
       "cross_domain_misconception_curriculum_v1.json","cognitive_context_checks_v1.json",
       "cognitive_core_subject_repairs_v1.json","cognitive_linked_structures_repairs_v1.json")


def inspect(banks):
    items=[]
    ids=Counter()
    prompts=defaultdict(list)
    families=defaultdict(list)
    for name,payload in banks.items():
        for raw in payload["questions"]:
            if not isinstance(raw,dict):
                items.append({"bank":name,"error":"invalid item"})
                continue
            qid=raw.get("id")
            entry={"bank":name,"id":qid,"publication_authorized":False}
            try:
                q=normalize_question(raw)
                binding=raw["candidate_binding"]
                skill=binding["skill_id"]
                minutes=binding["estimated_minutes"]
                if not is_canonical(skill) or type(minutes) is not int or not 1<=minutes<=120:
                    raise ValueError("invalid canonical skill or time binding")
                if raw.get("trust_status")!="UNVERIFIED" or raw.get("serving_status")!="UNPUBLISHED":
                    raise ValueError("research draft must not be marked released")
                if raw.get("cognitive_mapping",{}).get("review_status")!="UNVERIFIED":
                    raise ValueError("draft mapping must be unreviewed")
                role_keys=[k for k in ("cognitive_protocol","cognitive_check") if k in raw]
                if len(role_keys)!=1 or raw[role_keys[0]].get("review_status")!="UNVERIFIED":
                    raise ValueError("exactly one unreviewed cognitive contract required")
                # In-memory shape simulation ONLY; neither a review nor a release.
                q=deepcopy(q)
                q.update(skill_id=skill,estimated_minutes=minutes,trust_status="TRUSTED",serving_status="PUBLISHED")
                q["cognitive_mapping"]["review_status"]="HUMAN_REVIEWED"
                q[role_keys[0]]["review_status"]="HUMAN_REVIEWED"
                mapping=protocol_item(q) if role_keys[0]=="cognitive_protocol" else check_mapping(q)
                if not mapping:
                    raise ValueError("cognitive contract shape rejected")
                entry.update(hash=digest(raw),skill_id=skill,contract=role_keys[0],
                    family=mapping["family"],role=mapping.get("role",mapping.get("kind")),
                    interactive_lab=bool(mapping.get("lab")),
                    review_tasks=["independently solve the item","validate distractor signal or transfer context",
                       "compare all semantically equivalent question families","review intervention explanation if applicable",
                       "confirm versioned skill and time binding","explicitly authorize exact final reviewed content hash"])
                ids[qid]+=1
                prompts[" ".join(q["question"].casefold().split())].append(qid)
                families[mapping["family"]].append(qid)
            except (TypeError,ValueError,KeyError,AttributeError) as exc:
                entry["error"]=str(exc)
            items.append(entry)
    duplicate_ids=sorted(k for k,v in ids.items() if v>1)
    repeated_prompts=[v for v in prompts.values() if len(v)>1]
    repeated_families={k:v for k,v in families.items() if len(v)>1}
    return {"mode":"review_only","published":0,"items":items,
        "summary":{"total":len(items),"structurally_valid":sum("hash" in x for x in items),
            "invalid":sum("error" in x for x in items),
            "interactive_lab_candidates":sum(x.get("interactive_lab",False) for x in items),
            "duplicate_ids":duplicate_ids,"repeated_normalized_prompts":repeated_prompts,
            "reused_family_labels":repeated_families},
        "limitations":["Structural validity is not semantic validity or review.",
           "Near duplicates and genuinely distinct contexts require independent human review.",
           "Hashes cover draft source; final reviewed content needs a new release hash."]}


def curriculum_coverage(catalogue, banks, *, preflight=None):
    """Draft authoring coverage, never learner mastery or released availability."""
    from app.services.cognitive_curriculum import validate_catalogue
    nodes, _, bindings, _, question_bindings = validate_catalogue(catalogue)
    report = inspect(banks) if preflight is None else preflight
    duplicate_ids = set(report["summary"]["duplicate_ids"])
    valid = {(e["bank"], e["id"]) for e in report["items"]
             if "hash" in e and e["id"] not in duplicate_ids}
    lesson_counts = Counter(c for row in bindings.values() for c in row["components"])
    question_counts = Counter(c for row in question_bindings.values() for c in row["components"])
    labs = Counter()
    roles = defaultdict(Counter)
    unknown = set()
    pathways = defaultdict(lambda: defaultdict(set))
    for name, bank in banks.items():
        for q in bank["questions"]:
            if not isinstance(q,dict):
                continue
            mapping = q.get("cognitive_mapping") or {}
            contract = q.get("cognitive_protocol") or q.get("cognitive_check") or {}
            if not isinstance(mapping,dict) or not isinstance(contract,dict):
                continue
            components = mapping.get("components")
            if not isinstance(components,list):
                continue
            role = contract.get("role") or contract.get("kind")
            for c in components:
                if not isinstance(c,str):
                    continue
                if c not in nodes:
                    unknown.add(c)
                    continue
                if (name,q.get("id")) not in valid:
                    continue
                if role:
                    roles[c][role] += 1
                if role=="intervention" and contract.get("lab"):
                    labs[c] += 1
                target = contract.get("discriminator")
                family = mapping.get("family")
                if target and family and role in {"diagnostic","intervention","retest"}:
                    pathways[(c,target)][role].add(family)
    complete = {c for (c,_),g in pathways.items() if
        len(g["diagnostic"]) >= 2 and len(g["intervention"]) >= 1 and len(g["retest"]) >= 2
        and sum(map(len,g.values())) == len(set().union(*g.values()))}
    return {
        "mode":"proposed_content_only",
        "components":len(nodes),
        "structurally_valid_unique_drafts":len(valid),
        "components_with_lesson_proposal":sum(bool(lesson_counts[c]) for c in nodes),
        "components_with_minimum_repair_draft":len(complete),
        "components_with_interactive_lab_draft":len(labs),
        "components_with_lesson_and_minimum_repair_draft":sum(bool(lesson_counts[c]) for c in complete),
        "unknown_draft_components":sorted(unknown),
        "rows":[{"component":c,"lesson_proposals":lesson_counts[c],
            "existing_question_proposals":question_counts[c],"draft_roles":dict(roles[c]),
            "interactive_lab_drafts":labs[c],
            "minimum_repair_draft_present":c in complete,
            "missing_lesson_proposal":not lesson_counts[c]} for c in sorted(nodes)],
        "limitations":["Draft counts do not establish semantic family independence, valid review, or release availability.",
            "A skill with several components may have only partial repair coverage."]
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    banks={name:json.loads((ROOT/name).read_text(encoding="utf-8")) for name in BANKS}
    report=inspect(banks)
    report["curriculum_coverage"]=curriculum_coverage(json.loads((ROOT/"cognitive_lesson_bindings_v1.json").read_text(encoding="utf-8")),banks,preflight=report)
    if args.output:
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report["summary"],indent=2))
    if report["summary"]["invalid"] or report["summary"]["duplicate_ids"] or report["curriculum_coverage"]["unknown_draft_components"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
