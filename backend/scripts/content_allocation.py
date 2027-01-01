"""Operator-only PRD allocation view over the existing source registry.

No new content, canonical skill, question bank, grading or publication path.
Counts are review workload, not completed teaching slots or approved items.
The current targets mirror Final PRD section 3 and J1.
"""
from collections import Counter, defaultdict
import ast
import hashlib
import json
from pathlib import Path

from app.services.question_release import digest
from app.services.skill_taxonomy import all_canonical_ids, graph_skill_id

LESSON_TARGETS = {
    "ct": 152, "pseudocode": 122, "c": 101, "cpp": 121, "python": 111,
    "java": 131, "dsa": 408, "quant": 338, "reasoning": 146, "verbal": 96,
    "sql": 79, "dbms": 57, "os": 62, "cn": 62, "oop": 61, "git_se": 61,
    "interview": 92,
}
QUESTION_TARGETS = {
    "quantitative": (1200, 1200),
    "programming_ct_pseudocode": (1840, 1740),
    "dsa": (1650, 1550),
    "reasoning": (785, 685),
    "verbal_communication": (735, 635),
    "sql_dbms": (640, 640),
    "cs_career": (1100, 1100),
}
COHORT_GROUP = {
    "ct": "programming_ct_pseudocode", "pseudocode": "programming_ct_pseudocode",
    "c": "programming_ct_pseudocode", "cpp": "programming_ct_pseudocode",
    "python": "programming_ct_pseudocode", "java": "programming_ct_pseudocode",
    "shared_programming": "programming_ct_pseudocode", "dsa": "dsa",
    "quant": "quantitative", "reasoning": "reasoning", "verbal": "verbal_communication",
    "sql": "sql_dbms", "dbms": "sql_dbms", "os": "cs_career", "cn": "cs_career",
    "oop": "cs_career", "git_se": "cs_career", "interview": "cs_career",
}
SKILL_GROUP = {
    **{k: "programming_ct_pseudocode" for k in
       ("coding", "computational_thinking", "pseudocode", "c", "cpp", "python", "java")},
    "dsa": "dsa", "aptitude": "quantitative", "reasoning": "reasoning",
    "verbal": "verbal_communication", "communication": "verbal_communication",
    "sql": "sql_dbms",
    **{k: "cs_career" for k in
       ("cs_fundamentals", "os", "networking", "architecture", "internet", "system_design",
        "software_engineering", "sdlc", "projects", "resume", "interview", "behavioral",
        "technical_interview", "behavioral_interview")},
}
TYPE_GROUP = {
    "aptitude": "quantitative", "logical": "reasoning", "reasoning": "reasoning",
    "verbal": "verbal_communication", "sql": "sql_dbms", "pseudocode": "programming_ct_pseudocode",
    "cs": "cs_career", "cs_fundamentals": "cs_career", "interview": "cs_career",
    "behavioral": "cs_career", "hr": "cs_career", "system_design": "cs_career",
    "coding": "coding_unallocated", "debugging": "cross_stream_unallocated",
}


def load_lesson_sources():
    """Use the canonical intake loader; retain exact source file identity."""
    from app.content.curriculum.kinetic_intake import DRAFT_FILES, load_kinetic_intake
    lessons = load_kinetic_intake()
    rows = []
    for path in DRAFT_FILES:
        for index, row in enumerate(json.loads(path.read_text(encoding="utf-8"))):
            slug = row["lesson_id"]
            if digest(lessons[slug]) != digest(row):
                raise ValueError(f"Intake source mismatch: {slug}")
            rows.append((path.name, index, row))
    return rows


def load_historical_sources():
    """Recover known topic archives for review, never register a new bank."""
    root = Path(__file__).resolve().parents[1]
    data = root / "app" / "data"
    files = set((data / "generated").rglob("*.json"))
    for subject in ("aptitude", "reasoning", "verbal", "cs", "sql", "dsa"):
        files.update((data / "content" / subject).glob("*.json"))
    for name in ("expanded_question_bank.json", "verified_verbal.json",
                 "verified_cs_fundamentals.json", "system_design_bank.json"):
        path = data / name
        if path.is_file():
            files.add(path)
    for path in sorted(files):
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
        name = path.relative_to(root).as_posix()
        if isinstance(obj, list):
            for index, row in enumerate(obj):
                yield name, "records", index, None, row
        elif isinstance(obj, dict):
            for field in ("practice", "questions"):
                if isinstance(obj.get(field), list):
                    for index, row in enumerate(obj[field]):
                        yield name, field, index, obj.get("subject"), row
    # Read only the named static data assignments, never import/execute the
    # historical Python question bank or its helper functions.
    for filename, variable, subject in (
        ("tcs_nqt_verbal.py", "TCS_NQT_VERBAL", "verbal"),
        ("hr_question_bank.py", "HR_QUESTIONS", "hr"),
        ("interview_question_bank.py", "COMPANY_QUESTIONS", "interview"),
    ):
        path = data / filename
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        value = _static_assignment(path, variable)
        if isinstance(value, list):
            for index, row in enumerate(value):
                yield name, variable, index, subject, row
        elif variable == "COMPANY_QUESTIONS" and isinstance(value, dict):
            for company, pack in value.items():
                if not isinstance(pack, dict) or not isinstance(pack.get("questions"), dict):
                    raise ValueError(f"Unexpected static company bank envelope: {company}")
                for category, rows in pack["questions"].items():
                    if not isinstance(rows, list):
                        raise ValueError(f"Unexpected category envelope: {company}/{category}")
                    for index, row in enumerate(rows):
                        yield name, f"{variable}.{company}.questions.{category}", index, subject, row
        else:
            raise ValueError(f"Unsupported static source envelope: {name}")


def _static_assignment(path, variable):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    matches = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == variable for target in targets):
            matches.append(node.value)
    if len(matches) != 1:
        raise ValueError(f"Expected one literal source assignment: {path.name}:{variable}")
    return ast.literal_eval(matches[0])


ARCHIVE_SUBJECT_GROUP = {
    "quantitative_aptitude": "quantitative", "Quantitative Aptitude": "quantitative",
    "reasoning": "reasoning", "Logical Reasoning": "reasoning", "verbal": "verbal_communication",
    "Verbal": "verbal_communication", "sql": "sql_dbms", "cs": "cs_career",
    "CS Fundamentals": "cs_career", "interview": "cs_career", "hr": "cs_career",
    "dsa": "dsa", "Pseudocode": "programming_ct_pseudocode",
    "Programming Logic": "programming_ct_pseudocode", "Coding": "coding_unallocated",
}


def _standalone_group(item):
    skill = item.get("canonical_skill")
    source_type = item.get("source_type")
    typed = TYPE_GROUP.get(source_type, "unallocated") if isinstance(source_type, str) else "unallocated"
    if item.get("skill_metadata_conflict"):
        return "mapping_conflict"
    if skill:
        group = SKILL_GROUP.get(skill.partition(".")[0], "unallocated")
        if typed in QUESTION_TARGETS and group != typed:
            return "mapping_conflict"
        if typed == "coding_unallocated" and group not in {"dsa", "programming_ct_pseudocode"}:
            return "mapping_conflict"
        return group
    return typed  # broad source-type routing only, NOT a skill mapping.


def _choice_family(q):
    prompt = q.get("question") or q.get("prompt")
    opts = q.get("options")
    if (not isinstance(prompt, str) or not prompt.strip() or not isinstance(opts, list)
            or len(opts) < 2 or any(not isinstance(x, str) or not x.strip() for x in opts)):
        return None
    return digest({"prompt": prompt.strip(), "options": sorted(x.strip() for x in opts)})


def build_allocation(report, lesson_sources, historical_sources=()):
    """Generate two disjoint owner review queues, deduplicated by identity.

    Standalone collisions are held together, never deleted or selected by
    arbitrary source priority. A source label is only an initial work lane.
    Embedded assessment labels are candidate intent, not private release.
    """
    questions = defaultdict(list)
    lesson_queue = []
    cohort_counts = Counter()
    family_roles = defaultdict(set)
    family_questions = defaultdict(set)
    for bank in report["banks"]:
        for item in bank["items"]:
            qid = item.get("id")
            if not qid:
                continue
            group = _standalone_group(item)
            role = item.get("declared_role", "unassigned")
            questions[qid].append({
                "kind": "standalone", "bank": bank["bank"], "source_index": item.get("source_index"),
                "source_hash": item.get("source_hash"), "group": group, "role": role,
                "canonical_skill": item.get("canonical_skill"),
                "structural_status": ("legacy_structural_pass" if "hash" in item else
                                      "schema_proposal" if "schema_repair" in item else "blocked"),
            })
            if (family := item.get("choice_fingerprint")) is not None:
                family_roles[family].add(role)
                family_questions[family].add(qid)

    seen_lessons = set()
    embedded_missing_ids = 0
    for source, index, row in lesson_sources:
        slug = row["lesson_id"]
        if slug in seen_lessons:
            raise ValueError(f"Duplicate lesson source: {slug}")
        seen_lessons.add(slug)
        cohort = row.get("domain") or "unallocated"
        cohort_counts[cohort] += 1
        src_hash = digest(row)
        skill = graph_skill_id(row.get("skill_id"))
        group = COHORT_GROUP.get(cohort, "unallocated")
        lesson_queue.append({
            "lesson_id": slug, "planning_id": row.get("planning_id"), "cohort": cohort,
            "canonical_skill": skill, "source": source, "source_index": index,
            "source_hash": src_hash, "status": "source_draft_review",
        })
        for field, role in (("interactive_practice", "formative_candidate"), ("assessment", "independent_candidate")):
            items = row.get(field, [])
            items = items.get("questions", []) if isinstance(items, dict) else items
            if not isinstance(items, list):
                continue
            for question_index, q in enumerate(items):
                if not isinstance(q, dict) or not isinstance(q.get("id"), str) or not q["id"]:
                    embedded_missing_ids += 1
                    continue
                qid = q["id"]
                questions[qid].append({
                    "kind": "embedded", "lesson_id": slug, "lesson_source_hash": src_hash,
                    "source": source, "source_index": index, "question_index": question_index,
                    "source_hash": digest(q), "group": group, "role": role,
                    "canonical_skill": skill, "structural_status": "embedded_source_review",
                })
                if (family := _choice_family(q)) is not None:
                    family_roles[family].add(role)
                    family_questions[family].add(qid)
    primary_ids = set(questions)
    archive_count = 0
    archive_missing_ids = 0
    for source, field, index, subject, raw in historical_sources:
        archive_count += 1
        if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not raw["id"]:
            archive_missing_ids += 1
            continue
        qid = raw["id"]
        explicit_subject = subject if isinstance(subject, str) else raw.get("domain")
        source_type = raw.get("type") or raw.get("question_type")
        skill = graph_skill_id(raw.get("skill_id") or raw.get("canonical_skill_id"))
        routed = _standalone_group({"canonical_skill": skill, "source_type": source_type})
        group = ARCHIVE_SUBJECT_GROUP.get(explicit_subject, routed) if isinstance(explicit_subject, str) else routed
        questions[qid].append({
            "kind": "historical_candidate", "source": source, "source_field": field,
            "source_index": index, "source_hash": digest(raw), "group": group,
            "role": "formative_candidate" if field == "practice" else "unassigned",
            "canonical_skill": skill, "structural_status": "archive_not_declared_review",
            "source_subject": explicit_subject, "source_type": source_type,
            "source_type_subject_disagreement": routed in QUESTION_TARGETS and group != routed,
        })
        if (family := _choice_family(raw)) is not None:
            family_roles[family].add(questions[qid][-1]["role"])
            family_questions[family].add(qid)
    collisions = {qid for family, ids in family_questions.items()
                  if len(ids) > 1 for qid in ids}
    cross_role = {qid for family, roles in family_roles.items()
                  if {"formative_candidate", "independent_candidate"} <= roles
                  for qid in family_questions[family]}
    question_queue = []
    groups = defaultdict(Counter)
    archive_groups = defaultdict(Counter)
    for qid, occurrences in sorted(questions.items()):
        # Archive copies cannot override a primary source role/group.
        primary = [o for o in occurrences if o["kind"] != "historical_candidate"]
        route_occurrences = primary or occurrences
        g = {o["group"] for o in route_occurrences}
        roles = {o["role"] for o in route_occurrences}
        group = next(iter(g)) if len(g) == 1 else "mapping_conflict"
        role = next(iter(roles)) if len(roles) == 1 else "unassigned"
        flags = []
        if len(occurrences) > 1:
            flags.append("repeated_source_identity_review")
        if not primary:
            flags.append("historical_source_intake_review")
        if any(o.get("source_type_subject_disagreement") for o in occurrences):
            flags.append("historical_type_subject_disagreement")
        if qid in collisions:
            flags.append("exact_choice_family_reuse_review")
        if qid in cross_role:
            flags.append("formative_independent_family_collision")
        if group not in QUESTION_TARGETS:
            flags.append("allocation_group_unresolved")
        if role == "unassigned":
            flags.append("purpose_unassigned")
        if any(not o["canonical_skill"] for o in occurrences):
            flags.append("canonical_skill_review")
        if any(o["structural_status"] in {"blocked", "schema_proposal"} for o in occurrences):
            flags.append("schema_review")
        counts = groups[group] if primary else archive_groups[group]
        counts[role] += 1
        counts["source_ids"] += 1
        if flags:
            counts["flagged_ids"] += 1
        if not primary:
            priority = 4
        elif len(occurrences) > 1 or qid in cross_role or group == "mapping_conflict":
            priority = 5
        elif role != "unassigned" and all(o["canonical_skill"] for o in primary):
            priority = 1
        elif any(o["structural_status"] == "legacy_structural_pass" for o in primary):
            priority = 2
        elif any(o["structural_status"] == "schema_proposal" for o in primary):
            priority = 3
        else:
            priority = 5
        question_queue.append({"question_id": qid, "review_group": group, "candidate_role": role,
                               "occurrences": occurrences, "flags": flags, "historical_only": not bool(primary),
                               "review_priority": priority, "publication_authorized": False})
    lesson_summary = {
        cohort: {"target": target, "source_drafts": cohort_counts[cohort],
                 "raw_count_shortfall": max(0, target - cohort_counts[cohort]),
                 "raw_count_surplus": max(0, cohort_counts[cohort] - target)}
        for cohort, target in LESSON_TARGETS.items()
    }
    question_summary = {}
    for group, (f, i) in QUESTION_TARGETS.items():
        data = dict(groups[group])
        question_summary[group] = {
            "formative_target": f, "independent_target": i, **data,
            "formative_intent_shortfall": max(0, f - data.get("formative_candidate", 0)),
            "independent_intent_shortfall": max(0, i - data.get("independent_candidate", 0)),
        }
    all_skills = set(all_canonical_ids())
    lesson_skills = {x["canonical_skill"] for x in lesson_queue if x["canonical_skill"]}
    standalone_skills = {o["canonical_skill"] for occurrences in questions.values() for o in occurrences
                         if o["kind"] == "standalone" and o["canonical_skill"]}
    embedded_skills = {o["canonical_skill"] for occurrences in questions.values() for o in occurrences
                       if o["kind"] == "embedded" and o["canonical_skill"]}
    for item in lesson_queue:
        cohort = item["cohort"]
        item["review_priority"] = ("raw_cohort_shortfall" if cohort in LESSON_TARGETS
                                   and cohort_counts[cohort] < LESSON_TARGETS[cohort]
                                   else "cross_cohort" if cohort not in LESSON_TARGETS
                                   else "source_review")
    return {
        "summary": {
            "teaching_slot_target": sum(LESSON_TARGETS.values()),
            "formative_target": sum(x[0] for x in QUESTION_TARGETS.values()),
            "independent_target": sum(x[1] for x in QUESTION_TARGETS.values()),
            "lesson_source_ids": len(lesson_queue), "question_source_ids": len(primary_ids),
            "all_question_review_ids": len(question_queue),
            "historical_source_records": archive_count,
            "historical_missing_question_ids": archive_missing_ids,
            "historical_only_question_ids": len(question_queue) - len(primary_ids),
            "historical_only_groups": {k: dict(v) for k, v in archive_groups.items()},
            "lesson_cohorts": lesson_summary,
            "cross_cohort_lesson_sources": {k: n for k, n in cohort_counts.items() if k not in LESSON_TARGETS},
            "question_groups": question_summary,
            "unallocated_question_groups": {k: dict(v) for k, v in groups.items() if k not in QUESTION_TARGETS},
            "embedded_missing_question_ids": embedded_missing_ids,
            "canonical_skill_source_coverage": {
                "taxonomy_skills": len(all_skills),
                "lesson_explicit": len(lesson_skills),
                "standalone_explicit": len(standalone_skills),
                "embedded_parent_explicit": len(embedded_skills),
                "lesson_missing_skill_ids": sorted(all_skills - lesson_skills),
                "standalone_missing_skill_ids": sorted(all_skills - standalone_skills),
            },
            "approved_by_this_report": 0,
        },
        "teja_lesson_review_queue": sorted(lesson_queue, key=lambda x: (
            x["review_priority"] != "raw_cohort_shortfall", x["cohort"], x["lesson_id"])),
        "jagadeesh_question_review_queue": sorted(question_queue, key=lambda x: (
            x["review_group"], x["review_priority"], x["candidate_role"], x["question_id"])),
    }

def write_owner_queues(allocation, destination):
    """Write small owner/group JSONL packets with deterministic hashes.

    Operator artifacts only. Refuse a pre-existing destination to avoid
    overwriting active work and never derive paths from arbitrary source IDs.
    """
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    manifest = {"publication_authorized": False, "packets": []}
    lanes = (
        ("teja", allocation["teja_lesson_review_queue"], "cohort",
         set(LESSON_TARGETS) | {"shared_programming"}),
        ("jagadeesh", allocation["jagadeesh_question_review_queue"], "review_group",
         set(QUESTION_TARGETS) | {"coding_unallocated", "cross_stream_unallocated", "mapping_conflict"}),
    )
    for owner, tasks, field, known in lanes:
        by_group = defaultdict(list)
        for task in tasks:
            group = task.get(field)
            by_group[group if group in known else "unallocated"].append(task)
        for group, rows in sorted(by_group.items()):
            folder = destination / owner
            folder.mkdir(exist_ok=True)
            for offset in range(0, len(rows), 500):
                packet = rows[offset:offset + 500]
                path = folder / f"{group}-{offset // 500 + 1:03d}.jsonl"
                payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                                  for row in packet).encode("utf-8")
                path.write_bytes(payload)
                manifest["packets"].append({"owner": owner, "group": group,
                                            "path": path.relative_to(destination).as_posix(),
                                            "records": len(packet),
                                            "sha256": hashlib.sha256(payload).hexdigest()})
    (destination / "index.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
