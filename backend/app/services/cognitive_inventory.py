"""Content coverage audit. Does not publish, review, or certify questions."""
from collections import defaultdict
from .cognitive_evidence import mapping_snapshot
from .cognitive_protocol import protocol_item
from .repair_route_matching import route_possible
from .cognitive_checks import check_mapping, DELAYS

def audit(items):
    groups=defaultdict(list)
    for q in items:
        if q.get("trust_status")!="TRUSTED" or q.get("serving_status")!="PUBLISHED":
            continue
        groups[q["skill_id"]].append(q)
    report=[]
    for skill,questions in sorted(groups.items()):
        mapped=[q for q in questions if mapping_snapshot(q)]
        protocols=defaultdict(lambda: defaultdict(set))
        invalid=0
        for q in questions:
            if "cognitive_protocol" not in q:
                continue
            m=protocol_item(q)
            if not m:
                invalid+=1
                continue
            protocols[m["discriminator"]][m["role"]].add(m["family"])
        routes=[]
        for target,roles in sorted(protocols.items()):
            d,i,t=(roles[role] for role in ("diagnostic","intervention","retest"))
            collision=bool((d&i)|(d&t)|(i&t))
            ready=route_possible(roles, {"diagnostic":2,"intervention":1,"retest":2})
            routes.append({"discriminator":target,"diagnostic_families":len(d),
                "intervention_families":len(i),"retest_families":len(t),
                "cross_role_family_collision":collision,"minimum_inventory_present":ready})
        checks=defaultdict(lambda: {"acquisition":set(),"transfer":defaultdict(set),"retention":defaultdict(set)})
        invalid_checks=0
        for q in questions:
            if "cognitive_check" not in q:
                continue
            m=check_mapping(q)
            if not m:
                invalid_checks+=1
                continue
            source=m["context"] if m["kind"]=="acquisition" else m["source_context"]
            group=checks[(m["component"],source)]
            if m["kind"]=="acquisition":
                group["acquisition"].add(m["family"])
            elif m["kind"]=="transfer":
                group["transfer"][m["context"]].add(m["family"])
            else:
                group["retention"][m["delay_days"]].add(m["family"])
        contexts=[]
        for (component,source),g in sorted(checks.items()):
            pools=[g["acquisition"],*g["transfer"].values(),*g["retention"].values()]
            collision=sum(map(len,pools))!=len(set().union(*pools))
            contexts.append({"component":component,"source_context":source,
                "acquisition_families":len(g["acquisition"]),"transfer_contexts":len(g["transfer"]),
                "retention_milestones":sorted(g["retention"]),
                "cross_context_family_collision":collision,
                "full_context_inventory_present":not collision and len(g["acquisition"])>=2
                    and len(g["transfer"])>=5 and set(g["retention"])==set(DELAYS)})
        report.append({"skill_id":skill,"context_checks":contexts,"invalid_context_metadata":invalid_checks,
            "minimum_context_inventory_present":any(c["full_context_inventory_present"] for c in contexts),"released_items":len(questions),"mapped_items":len(mapped),
            "unmapped_items":len(questions)-len(mapped),"mapped_families":len({mapping_snapshot(q)["family"] for q in mapped}),
            "invalid_protocol_metadata":invalid,"repair_routes":routes,
            "minimum_repair_inventory_present":any(x["minimum_inventory_present"] for x in routes)})
    return {"status":"structural_inventory_only","released_items":sum(r["released_items"] for r in report),
        "mapped_items":sum(r["mapped_items"] for r in report),
        "skills_with_released_items":len(report),
        "skills_with_minimum_repair_inventory":sum(r["minimum_repair_inventory_present"] for r in report),
        "skills_with_minimum_context_inventory":sum(r["minimum_context_inventory_present"] for r in report),
        "skills":report,"limitations":["Counts do not establish semantic family distinctness, diagnostic validity, student-specific availability or learning efficacy.",
        "Skills without any released question are absent; compare against the canonical taxonomy."]}

async def audit_live(session):
    from .question_store import _release_query, _resolve
    from .skill_taxonomy import all_canonical_ids
    rows=(await session.execute(_release_query())).scalars().all()
    resolved=[q for row in rows if (q:=_resolve(row)) is not None]
    report=audit(resolved)
    report["metadata_rows_not_resolved"]=len(rows)-len(resolved)
    report["canonical_skills_without_released_questions"]=sorted(set(all_canonical_ids())-{s["skill_id"] for s in report["skills"]})
    return report
