"""Read-only candidate coverage by company, role, language and canonical skill.

Run from backend: python -m scripts.candidate_company_coverage
This audits draft content through the existing company lens. It does not
authorize publication, estimate hiring readiness or assert employer relevance.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from app.services.company_lens import directory, preparation_weights, relevance
from scripts.stage_parametric_review import build_bank

LANGUAGES = ("c", "cpp", "python", "java")


def coverage(questions, weights, company, language):
    counts = Counter()
    families = set()
    for q in questions:
        if relevance(q, company, weights, language) != "shared_pattern":
            continue
        counts[q["skill_id"]] += 1
        families.add(q["family"])
    return {
        "candidate_questions": sum(counts.values()),
        "distinct_families": len(families),
        "covered_skills": len(counts),
        "required_skills": len(weights),
        "candidate_counts_by_skill": dict(sorted(counts.items())),
        "skills_without_candidates": sorted(set(weights) - set(counts)),
        "publication_certified": False,
    }


def build_report():
    bank, stage = build_bank()
    questions = bank["questions"]
    companies = []
    for row in directory():
        roles = row["roles"] or ["general"]
        tracks = []
        for role in roles:
            for language in LANGUAGES:
                weights = preparation_weights(row["id"], role, language)
                tracks.append({
                    "role": role, "language": language,
                    **coverage(questions, weights, row["id"], language),
                })
        companies.append({
            "company": row["id"], "blueprint_status": row["status"],
            "tracks": tracks,
        })
    return {
        "mode": "unverified_candidate_coverage",
        "source_batches": stage["batches"],
        "candidate_questions": len(questions),
        "rejected_candidates": len(stage["rejected"]),
        "companies": companies,
        "publication_certified": False,
        "note": "Shared practice only; no verified employer exam attribution.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_report()
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "companies"} |
                     {"company_count": len(report["companies"])}, indent=2))


if __name__ == "__main__":
    main()
