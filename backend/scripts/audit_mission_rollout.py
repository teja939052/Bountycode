"""Audit the actual source-bound checkpoint batches, no writes."""
from collections import Counter
import json

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import MANIFESTS, validate_rollout
from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
from app.content.lesson_access import lesson_skill_id
from app.content.lesson_release import lesson_digest
from app.content.lesson_player_adapter import formative_hint_ladder
from app.scripts.audit_learning_release import inspect_lesson
from app.services.prerequisite_graph import SKILL_PREREQUISITES, validate_prerequisite_graph
from app.services.concept_assessment_scope import lesson_identity, matches_scope
from app.services.question_release import digest, normalize_question
from app.services.question_identity import choice_identity
from app.services.content_duplicate_audit import audit_duplicates
from pathlib import Path

CONCEPT_BANK = Path(__file__).resolve().parents[1] / "app/data/releases/concept_interview_candidates.json"
ALLOCATION = CONCEPT_BANK.parents[1] / "intake/cresnel_v1/placement_mastery_plan.json"
ALLOCATION_DOMAINS = {
    "C": ("c",), "C++": ("cpp",), "Python": ("python",), "Java": ("java",),
    "DSA": ("dsa",), "Computational thinking": ("ct",),
    "Quantitative aptitude": ("quant",), "Logical reasoning": ("reasoning",),
    "Verbal": ("verbal",), "Pseudocode": ("pseudocode",),
    "SQL and DBMS": ("sql", "dbms"), "Operating systems": ("os",),
    "Networks": ("cn",), "OOP, SE, Git, architecture, system design": ("oop", "git_se"),
    "Interview and OA preparation": ("interview",),
}


def allocation_inventory(records, ids):
    """Compare candidate identities to the approved allocation, not release counts."""
    selected = Counter(records[slug]["domain"] for slug in ids)
    supply = Counter(row["domain"] for row in records.values())
    plan = json.loads(ALLOCATION.read_text(encoding="utf-8"))["allocation"]
    rows = []
    for item in plan:
        domains = ALLOCATION_DOMAINS[item["domain"]]
        count = sum(selected[d] for d in domains)
        available = sum(supply[d] for d in domains)
        rows.append({"domain": item["domain"], "target": item["lessons"],
                     "checkpoint_candidates": count, "registered_drafts": available,
                     "remaining_target": max(0, item["lessons"] - count),
                     "source_record_shortfall": max(0, item["lessons"] - available)})
    return {"target": sum(r["target"] for r in rows),
            "remaining_target": sum(r["remaining_target"] for r in rows),
            "unassigned_shared_programming_drafts": supply["shared_programming"],
            "domains": rows}


def assessment_draft_inventory(ids, records, groups=None):
    """Inventory only; a structurally valid draft is never assessment supply."""
    scopes = {slug:lesson_identity(records[slug], slug, lesson_skill_id(records[slug])) for slug in ids}
    valid, invalid, candidate_ids, evidence = Counter(), [], {}, {}
    choices = {}
    doc = json.loads(CONCEPT_BANK.read_text(encoding="utf-8"))
    if doc.get("status") != "UNVERIFIED_UNPUBLISHED":
        raise ValueError("Unexpected draft-bank status")
    id_counts = Counter(raw.get("id") for raw in doc["questions"]
                        if isinstance(raw, dict) and isinstance(raw.get("id"), str))
    for raw in doc["questions"]:
        if not isinstance(raw, dict) or not isinstance(raw.get("lesson_scope"), dict):
            continue
        slug = raw["lesson_scope"].get("slug")
        if not isinstance(slug, str) or slug not in records:
            continue
        try:
            # A single-batch audit still checks all source-bound scopes. A
            # literal alias in a different batch cannot provide independent credit.
            scope = scopes.get(slug) if slug in scopes else lesson_identity(
                records[slug], slug, lesson_skill_id(records[slug]))
            normalized = normalize_question(raw)
            if not scope or not matches_scope(normalized, scope):
                raise ValueError("Scope mismatch")
            identity = choice_identity(normalized)
            if identity is not None:
                choices.setdefault(identity[0], []).append((slug, raw["id"], identity[1]))
            if slug not in scopes:
                continue
            source_sha256 = digest(raw)
            valid[slug] += 1
            candidate_ids.setdefault(slug, []).append(raw["id"])
            evidence.setdefault(slug, []).append({
                "id": raw["id"], "source_sha256": source_sha256,
                "difficulty": normalized.get("difficulty"),
                "choice_sha256": identity[0] if identity else None,
            })
        except (KeyError, ValueError, TypeError):
            if slug in scopes:
                invalid.append({"id":raw.get("id"), "lesson_id":slug})
    # Literal duplicates across module scopes require a reviewer to choose
    # independent exercise families. Do not count one exercise twice.
    blocked = {qid for rows in choices.values()
               if len({slug for slug, _, _ in rows}) > 1 or len({key for _, _, key in rows}) > 1
               for _, qid, _ in rows}
    duplicate_ids = {row["id"] for rows in evidence.values() for row in rows if id_counts[row["id"]] > 1}
    selected_ids = {row["id"] for rows in evidence.values() for row in rows}
    literal_blocked = blocked & selected_ids
    blocked |= duplicate_ids
    reviewable = {}
    for slug in ids:
        distinct = {}
        for row in evidence.get(slug, []):
            if row["choice_sha256"] and row["id"] not in blocked:
                distinct.setdefault(row["choice_sha256"], row)
        reviewable[slug] = list(distinct.values())
    group_rows = []
    for gid, members in (groups or {}).items():
        missing = [slug for slug in members if not reviewable[slug]]
        difficulty = Counter(r["difficulty"] or "unknown" for slug in members for r in reviewable[slug])
        group_rows.append({"group_id": gid, "required_modules": len(members),
                           "modules_with_distinct_draft_candidates": len(members)-len(missing),
                           "missing_module_ids": missing, "candidate_difficulty": dict(sorted(difficulty.items())),
                           "publication_authorized": False})
    group_counts = Counter(r["modules_with_distinct_draft_candidates"] for r in group_rows)
    group_member_info = {slug: {"group_id": gid, "module_position": index + 1}
                         for gid, members in (groups or {}).items()
                         for index, slug in enumerate(members)}
    missing_by_skill = Counter(scopes[slug]["skill_id"] if scopes[slug] else "unmapped"
                               for slug in ids if not reviewable[slug])
    missing_by_domain = Counter(records[slug]["domain"] for slug in ids if not reviewable[slug])
    return {"structurally_valid_draft_items":sum(valid.values()),
            "modules_with_draft_items":len(valid),
            "modules_without_valid_draft_items":[slug for slug in ids if not valid[slug]],
            "invalid_draft_items":invalid,
            "checkpoint_draft_supply": {
                "groups":len(group_rows),
                "groups_by_covered_module_count": {str(k):v for k,v in sorted(group_counts.items())},
                "all_five_modules_have_distinct_draft_candidates":sum(r["modules_with_distinct_draft_candidates"]==r["required_modules"] for r in group_rows),
                "candidate_ids_blocked_by_literal_scope_or_key_conflict":sorted(literal_blocked),
                "candidate_ids_blocked_by_repeated_id":sorted(duplicate_ids),
                "modules_with_distinct_draft_candidates":sum(bool(rows) for rows in reviewable.values()),
                "missing_modules_by_skill":dict(sorted(missing_by_skill.items())),
                "missing_modules_by_domain":dict(sorted(missing_by_domain.items())),
                "literal_conflicts_checked_across_source_bank":True,
                "difficulty_is_source_label_not_calibrated":True,
                "reviewed_family_separation_verified":False,
                "live_supply_verified":False,
                "details":group_rows},

            "review_queue":[{"lesson_scope":scopes[slug], "title":records[slug]["title"],
                **group_member_info.get(slug, {}),
                "lesson_source_sha256":lesson_digest(records[slug]),
                "learning_objectives":records[slug].get("learning_objectives", []),
                "candidate_ids":candidate_ids.get(slug, []),
                "candidate_source_bindings":evidence.get(slug, []),
                "distinct_reviewable_candidate_ids":[row["id"] for row in reviewable[slug]],
                "blocked_candidate_ids":sorted({row["id"] for row in evidence.get(slug, [])
                                               if row["id"] in blocked}),
                "action":("review_candidate" if reviewable[slug] else "resolve_literal_candidate_conflict" if valid[slug]
                          else "author_fresh_independent_candidate"),
                "needs_reviewed_family_separation":True} for slug in ids],
            "live_eligible_question_supply":"not_verified"}



def formative_placement_inventory(ids, records, groups):
    """Exact draft inventory; no title-to-skill inference or release claims."""
    rows = [records[slug] for slug in ids]
    skills = {}
    guidance = Counter()
    dsa = Counter()
    for row in rows:
        domain = row["domain"]
        skill = lesson_skill_id(row)
        skills.setdefault(domain, Counter())[skill] += 1
        for name in ("interactive_practice", "assessment"):
            questions = row.get(name, [])
            if isinstance(questions, dict):
                questions = questions.get("questions", [])
            for q in questions:
                guidance[name + "_questions"] += 1
                guidance[name + "_authored_hints"] += len(q.get("hints", []))
                guidance[name + "_nonduplicate_hints"] += len(formative_hint_ladder(q))
                guidance[name + "_with_explanation"] += bool(q.get("explanation"))
                guidance[name + "_without_guarded_hint"] += not bool(formative_hint_ladder(q))
        guidance["modules_with_transfer"] += bool(row.get("transfer_task"))
        if domain == "dsa":
            lenses = row.get("worked_example", {}).get("language_lenses", {})
            dsa["modules"] += 1
            dsa["four_language_modules"] += set(lenses) == {"c", "cpp", "python", "java"}
            dsa["authored_language_cases"] += sum(len(lens.get("teaching_cases", [])) for lens in lenses.values())
    # An unrepresented canonical skill may still be mentioned by another
    # lesson, but cannot be counted as an explicitly mapped objective.
    inventory = {}
    for domain, prefixes in {
        "dsa": ("dsa.",), "quant": ("aptitude.",), "reasoning": ("reasoning.",),
        "verbal": ("verbal.",), "sql_dbms": ("sql.",), "os": ("os.",),
        "cn": ("networking.",), "git_se": ("software_engineering.",),
        "c": ("c.",), "cpp": ("cpp.",), "python": ("python.",), "java": ("java.",),
        "ct": ("computational_thinking.",), "pseudocode": ("pseudocode.",),
    }.items():
        scope = ("sql", "dbms") if domain == "sql_dbms" else (domain,)
        actual = set().union(*(skills.get(d, {}).keys() for d in scope))
        expected = {skill for skill in SKILL_PREREQUISITES if skill.startswith(prefixes)}
        inventory[domain] = {"exact_mapped": sorted(expected & actual),
                             "unrepresented_canonical_ids": sorted(expected - actual)}
    return {
        "status": "DRAFT_STRUCTURE_ONLY",
        "guidance": dict(guidance), "dsa": dict(dsa),
        "checkpoint_questions": {
            "groups": len(groups),
            "formative_checks_at_five_module_scope": sum(
                len(records[s]["assessment"] if isinstance(records[s]["assessment"], list) else records[s]["assessment"]["questions"])
                for members in groups.values() for s in members),
            "independent_supply": "not_verified"},
        "distinct_skills_by_domain": {d: dict(sorted(c.items())) for d, c in skills.items()},
        "canonical_skill_mapping_review": inventory,
        "limitations": ["Exact mapping is not exhaustive topical or pedagogical verification.",
                        "Broad skill identities may cover subtopics that still need explicit reviewed mapping.",
                        "Authored answers and hints are formative; independent assessment supply requires human review.",
                        "Compilation and browser animation coverage are separate runtime gates."],
    }

def audit(batch=1):
    records = load_kinetic_intake()
    groups = validate_rollout(records, {n:json.loads(p.read_text(encoding="utf-8")) for n,p in MANIFESTS.items()})
    if batch is not None:
        if batch not in MANIFESTS:
            raise ValueError("Unknown batch")
        groups = {gid: ids for gid, ids in groups.items() if gid.startswith(f"rollout-{batch:02d}-")}
    ids = [slug for members in groups.values() for slug in members]
    sources = {slug:MANIFESTS[int(gid.split("-")[1])].name for gid, members in groups.items() for slug in members}
    registered = set(LESSON_SLUGS)
    rows = [inspect_lesson(slug, get_lesson_dict(slug), registered=slug in registered, source=sources[slug])
            for slug in ids]
    gaps = Counter(gap for row in rows for gap in row["blockers"])
    findings = Counter(gap for row in rows for gap in row["findings"])
    return {
        "status": "DRAFT_REVIEW_ONLY", "batch": batch,
        "modules": len(ids), "checkpoint_groups": len(groups),
        "domains": dict(Counter(records[s]["domain"] for s in ids)),
        "registered": sum(row["registered"] for row in rows),
        "release_eligible": sum(row["release_candidate"] for row in rows),
        "production_gate_open": sum(row["production_gate_open"] for row in rows),
        "explicit_lesson_prerequisites": sum(bool(records[s].get("prerequisites")) for s in ids),
        "skills_in_canonical_prerequisite_graph": sum(lesson_skill_id(records[s]) in SKILL_PREREQUISITES for s in ids),
        "skills_with_graph_prerequisites": sum(bool(SKILL_PREREQUISITES.get(lesson_skill_id(records[s]), {}).get("prerequisites")) for s in ids),
        "prerequisite_graph_errors": validate_prerequisite_graph(),
        "assessment_draft_inventory": assessment_draft_inventory(ids, records, groups),
        "formative_placement_inventory": formative_placement_inventory(ids, records, groups),
        "allocation_inventory": allocation_inventory(records, ids) if batch is None else None,
        "duplicate_inventory": audit_duplicates(records, ids, CONCEPT_BANK.parents[3]) if batch is None else None,
        "blockers": dict(gaps), "findings": dict(findings),
        "modules_by_checkpoint": groups,
        "entries": rows,
    }


def intelligence_inventory(snapshot, resolved_questions, installed):
    """Read-only release coverage, not learner-specific availability or mastery.

    Inputs must be obtained from the canonical release resolver and actual
    active skill rows. No prompts, grading keys, or learner identifiers leave
    this operator report.
    """
    from app.services.cognitive_inventory import audit as cognitive_audit
    from app.services.cognitive_evidence import mapping_snapshot
    from app.content.lesson_access import lesson_available
    from collections import defaultdict

    released = [q for q in resolved_questions if q.get("trust_status") == "TRUSTED"
                and q.get("serving_status") == "PUBLISHED"]
    by_slug = defaultdict(list)
    for q in released:
        scope = q.get("lesson_scope")
        if isinstance(scope, dict) and isinstance(scope.get("slug"), str):
            by_slug[scope["slug"]].append(q)
    skill_inventory = {row["skill_id"]:row for row in cognitive_audit(released)["skills"]}
    results = []
    for entry in snapshot["assessment_draft_inventory"]["review_queue"]:
        scope = entry["lesson_scope"]
        slug, skill = scope["slug"], scope["skill_id"]
        raw = get_lesson_dict(slug)
        candidates = {q["id"]:q for q in by_slug[slug] if matches_scope(q,scope)}
        released_lesson = lesson_available(raw,slug,preview=False)
        usable = list(candidates.values()) if released_lesson and skill in installed else []
        families = {m["family"] for q in usable if (m:=mapping_snapshot(q)) is not None}
        inv = skill_inventory.get(skill,{})
        results.append({"lesson_id":slug,"skill_id":skill,
            "released_lesson":released_lesson,"skill_installed":skill in installed,
            "exact_released_questions":len(usable),"reviewed_distinct_families":len(families),
            "unmapped_exact_items":sum(mapping_snapshot(q) is None for q in usable),
            "skill_repair_inventory_present":bool(inv.get("minimum_repair_inventory_present")),
            "skill_context_inventory_present":bool(inv.get("minimum_context_inventory_present"))})
    return {"status":"live_structural_inventory_only",
            "modules":len(results),
            "modules_with_exact_released_questions":sum(bool(r["exact_released_questions"]) for r in results),
            "modules_with_two_reviewed_families":sum(r["reviewed_distinct_families"]>=2 for r in results),
            "modules_with_skill_repair_inventory":sum(r["skill_repair_inventory_present"] for r in results),
            "modules_with_skill_context_inventory":sum(r["skill_context_inventory_present"] for r in results),
            "entries":results}


async def live_inventory(snapshot, session):
    from sqlalchemy import select
    from app.models.learning import Skill
    from app.services.question_store import _release_query, _resolve
    rows = (await session.execute(_release_query())).scalars().all()
    questions = [q for row in rows if (q:=_resolve(row)) is not None]
    installed = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    return intelligence_inventory(snapshot,questions,installed)


if __name__ == "__main__":
    import argparse
    import asyncio
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=[*(str(n) for n in MANIFESTS), "all"], default="1")
    parser.add_argument("--live", action="store_true", help="Read actual resolved releases using the configured DB; no writes")
    args = parser.parse_args()
    result = audit(None if args.batch=="all" else int(args.batch))
    if args.live:
        from app.database import get_session_factory
        async def inspect():
            async with get_session_factory()() as session:
                return await live_inventory(result,session)
        result["live_intelligence_inventory"] = asyncio.run(inspect())
    print(json.dumps(result, indent=2))
