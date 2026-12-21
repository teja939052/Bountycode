"""Read-only 2,000-module migration inventory; no content release or DB writes."""
from collections import Counter
import json
from app.content.cresnel_catalogue import INTAKE, ROOT, load_candidates
from app.content.cresnel_quality import QUALITY_GROUPS, QUALITY_GROUP_DOMAINS
from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.lesson_release import approved_projection, load_approvals


# Map inventory's explicit domain labels to the existing allocation. Shared
# programming stays separate until objectives are mapped, never counted twice.
INVENTORY_DOMAINS = {
    "C": ("c",), "C++": ("cpp",), "Python": ("python",), "Java": ("java",),
    "DSA": ("dsa",), "Computational thinking": ("ct",), "Quantitative aptitude": ("quant",),
    "Logical reasoning": ("reasoning",), "Verbal": ("verbal",), "Pseudocode": ("pseudocode",),
    "SQL and DBMS": ("sql", "dbms"), "Operating systems": ("os",), "Networks": ("cn",),
    "OOP, SE, Git, architecture, system design": ("oop", "git_se"),
    "Interview and OA preparation": ("interview",),
}


def audit():
    allocation = json.loads((ROOT / INTAKE / "placement_mastery_plan.json").read_text())["allocation"]
    drafts = load_kinetic_intake()
    raw_counts = Counter(r["domain"] for r in drafts.values())
    candidates = load_candidates()
    approvals = load_approvals()
    groups = []
    assigned = set()
    domain_counts = Counter()
    issues = []
    allocation_domains = {entry["domain"] for entry in allocation}
    for orphan in sorted(set(QUALITY_GROUP_DOMAINS) - set(QUALITY_GROUPS)):
        issues.append({"group_id": orphan, "issue": "domain_mapping_without_group"})
    for group_id, (_, ids) in QUALITY_GROUPS.items():
        assert len(ids) == 5 and not assigned.intersection(ids)
        assigned.update(ids)
        domain = QUALITY_GROUP_DOMAINS.get(group_id)
        if domain not in allocation_domains:
            issues.append({"group_id": group_id, "issue": "missing_or_unknown_allocation_domain", "domain": domain})
        group = {"group_id": group_id, "domain": domain, "modules": []}
        for slug in ids:
            row = candidates.get(slug)
            if row is None:
                issues.append({"group_id": group_id, "lesson_id": slug, "issue": "candidate_unresolved"})
                group["modules"].append({"lesson_id": slug, "publication": "UNRESOLVED"})
                continue
            if domain in allocation_domains:
                domain_counts[domain] += 1
            projection = approved_projection(row, slug, approvals.get(slug))
            group["modules"].append({
                "lesson_id": slug, "skill_id": row["skill_id"],
                "title": row["title"], "prerequisites": row["prerequisites"],
                "source_revision": row["source_revision"],
                "publication": projection["publication_status"],
                "authored_traces": sum("authored_trace" in s for s in row["steps"]),
                "scene_hints": sum(len(s.get("hints", [])) for s in row["steps"]),
            })
        group["independent_checkpoint"] = "NOT_VERIFIED_LIVE"
        groups.append(group)
    rows = []
    for entry in allocation:
        domain, target = entry["domain"], entry["lessons"]
        assert target % 5 == 0
        inventory = sum(raw_counts[k] for k in INVENTORY_DOMAINS[domain])
        rows.append({"domain": domain, "target": target, "five_module_groups": target // 5,
                     "kinetic_draft_records": inventory,
                     "quality_enriched_existing_modules": domain_counts.get(domain, 0),
                     "remaining_quality_target": target - domain_counts.get(domain, 0)})
    assert sum(r["target"] for r in rows) == 2000
    return {"status": "PLANNING_AND_AUTHOR_REVIEW_ONLY", "target_modules": 2000,
            "target_checkpoints": sum(r["five_module_groups"] for r in rows),
            "kinetic_draft_records": len(drafts), "cresnel_candidate_records": len(candidates),
            "unmapped_shared_programming_drafts": raw_counts["shared_programming"],
            "quality_enriched_modules": len(assigned),
            "resolved_enriched_modules": sum(domain_counts.values()),
            "quality_enriched_groups": len(groups),
            "approved_enriched_modules": sum(m["publication"] == "PUBLISHED" for g in groups for m in g["modules"]),
            "domains": rows, "groups": groups, "issues": issues,
            "limitations": ["Draft records can overlap pedagogically across source formats; do not add them as unique completed lessons.",
                            "quality_enriched_modules counts registered IDs; resolved_enriched_modules counts only resolved candidates with an explicit allocation domain.",
                            "Allocation is not a new curriculum registry. Existing canonical prerequisite and skill owners remain authoritative.",
                            "Independent items, human review, browser/runtime acceptance, and live database coverage require separate verification."]}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, ensure_ascii=False))
