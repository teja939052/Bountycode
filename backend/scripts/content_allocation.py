"""Operator-only PRD allocation view over the existing source registry.

No new content, canonical skill, question bank, grading or publication path.
Counts are review workload, not completed teaching slots or approved items.
The current targets mirror Final PRD section 3 and J1.
"""
from collections import Counter, defaultdict
import ast
import hashlib
import json
import re
from pathlib import Path

from app.services.question_release import digest
from app.services.skill_taxonomy import (all_canonical_ids, graph_skill_id, CANONICAL_SKILL_DOMAINS,
                                         OA_SECTION_MAP, SPACED_REP_MAP)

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
    "computational_thinking": "programming_ct_pseudocode", "programming": "programming_ct_pseudocode",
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


# Review-only source label mapping; do not use broad fallback taxonomy
# aliases (e.g. "coding" -> arrays) or inspect question prose/title.
def _label(value):
    return re.sub(r"[\s_-]+", "_", value.strip().casefold()) if isinstance(value, str) else ""


_DSA_ALIASES = {
    _label(key): value for mapping in (OA_SECTION_MAP, SPACED_REP_MAP)
    for key, value in mapping.items()
    if key not in {"coding", "dsa"} and value.startswith("dsa.") and graph_skill_id(value)
}
# Exact existing canonical skill labels, scoped by declared source type.
_DOMAIN_LABELS = defaultdict(lambda: defaultdict(set))
for domain, skills in CANONICAL_SKILL_DOMAINS.items():
    for key, label in skills.items():
        for spelling in (key, label):
            _DOMAIN_LABELS[domain][_label(spelling)].add(f"{domain}.{key}")
_ORACLE_SKILLS = {
    "percentage_of": "aptitude.percentage_fundamentals",
    "ratio_share": "aptitude.ratio_proportion",
    "speed": "aptitude.speed_time_distance",
    "mean": "aptitude.averages",
    "selling_price": "aptitude.profit_loss",
    "combined_work": "aptitude.combined_work",
    "distinct_linear_arrangements": "aptitude.permutations_combinations",
    "letter_shift_no_wrap": "reasoning.coding_decoding",
    "net_direction": "reasoning.direction_sense",
}
_TYPE_DOMAINS = {
    "aptitude": {"aptitude"}, "logical": {"reasoning"}, "reasoning": {"reasoning"},
    "verbal": {"verbal"}, "sql": {"sql"}, "pseudocode": {"pseudocode"},
    "cs": {"cs_fundamentals", "os", "networking", "architecture", "software_engineering"},
    "cs_fundamentals": {"cs_fundamentals", "os", "networking", "architecture", "software_engineering"},
}
_LANGUAGE_TOPICS = {"python_basics", "java_basics", "c_basics", "c++_basics",
                    "cpp_basics", "programming"}


def source_skill_review(raw, oracle_kind=None):
    """Suggest exact existing skill IDs from source tags or a proven oracle.

    This is a review hint, never a canonical assignment. Conflicting tags
    remain visible and no question title, prose, or fuzzy similarity is used.
    """
    kind = raw.get("type") or raw.get("question_type")
    if not isinstance(kind, str):
        return None
    domains = _TYPE_DOMAINS.get(kind, set())
    languages = kind == "coding" and _label(raw.get("topic")) in _LANGUAGE_TOPICS
    found = defaultdict(set)
    for field in ("skill", "skill_id", "canonical_skill_id", "topic", "sub_topic", "pattern"):
        value = raw.get(field)
        if not isinstance(value, str) or not value.strip():
            continue
        normalized = _label(value)
        # Strip only an explicit trailing topic bracket qualifier; never
        # search for keywords inside question statements.
        if field == "topic" and "[" in value and value.rstrip().endswith("]"):
            normalized = _label(value.split("[", 1)[0])
        candidates = set()
        direct = graph_skill_id(value)
        if direct:
            candidates.add(direct)
        if kind == "coding":
            suggested = _DSA_ALIASES.get(normalized)
            if suggested:
                candidates.add(suggested)
            else:
                for domain in ("dsa", "coding", "c", "cpp", "python", "java"):
                    candidates.update(_DOMAIN_LABELS[domain].get(normalized, ()))
        else:
            for domain in domains:
                candidates.update(_DOMAIN_LABELS[domain].get(normalized, ()))
        for candidate in candidates:
            if candidate in {"aptitude.quantitative", "reasoning.logical"}:
                continue  # broad default, not a concrete skill.
            found[candidate].add(field)
    oracle_skill = _ORACLE_SKILLS.get(oracle_kind)
    if oracle_skill and graph_skill_id(oracle_skill):
        found[oracle_skill].add("exact_deterministic_oracle")
    groups = {SKILL_GROUP.get(skill.partition(".")[0], "unallocated") for skill in found}
    if languages:
        groups.add("programming_ct_pseudocode")
    groups.discard("unallocated")
    if not found and not languages:
        return None
    return {"status": "REVIEW_SUGGESTION_ONLY", "candidate_skills": [
                {"skill_id": skill, "evidence_fields": sorted(fields)} for skill, fields in sorted(found.items())],
            "suggested_group": next(iter(groups)) if len(groups) == 1 else None,
            "group_conflict": len(groups) > 1}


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
        ("ct_questions.py", "CT_QUESTIONS", "computational_thinking"),
        ("reasoning_questions.py", "REASONING_QUESTIONS", "reasoning"),
        ("tcs_nqt_reasoning.py", "TCS_NQT_REASONING", "reasoning"),
        ("c_questions.py", "C_QUESTIONS", "c"),
        ("cpp_questions.py", "CPP_QUESTIONS", "cpp"),
        ("java_questions.py", "JAVA_QUESTIONS", "java"),
        ("python_questions.py", "PYTHON_QUESTIONS", "python"),
        ("pseudocode_questions.py", "PSEUDOCODE_QUESTIONS", "pseudocode"),
        ("pseudocode_bank.py", "PSEUDOCODE_QUESTIONS", "pseudocode"),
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
    # The numerical archive is primarily surplus aptitude. Review its 400
    # explicitly labeled Python Basics records for the remaining programming
    # shortfall; keep the entire original bank untouched.
    parametric = data / "parametric_practice_bank.json"
    if parametric.is_file():
        for index, row in enumerate(json.loads(parametric.read_text(encoding="utf-8-sig"))):
            if row.get("type") == "coding" and row.get("topic") == "Python Basics":
                yield parametric.relative_to(root).as_posix(), "records", index, "python", row
    # Focused programming slices of existing campus/OA catalogs. Surplus
    # non-programming material remains preserved in the original source.
    for filename in ("all_campus_questions.json", "infosys_infytq_verified.json", "tcs_nqt_mcq_verified.json"):
        path = data / filename
        if not path.is_file():
            continue
        for index, row in enumerate(json.loads(path.read_text(encoding="utf-8-sig"))):
            topic, kind = row.get("topic"), row.get("type")
            if filename == "all_campus_questions.json" and kind == "coding" and topic in {"Programming", "Java", "C Programming", "Python"}:
                yield path.relative_to(root).as_posix(), "records", index, "programming", row
            elif filename == "infosys_infytq_verified.json" and kind == "pseudocode":
                yield path.relative_to(root).as_posix(), "records", index, "pseudocode", row
            elif filename == "tcs_nqt_mcq_verified.json" and topic == "Programming Logic":
                yield path.relative_to(root).as_posix(), "records", index, "programming", row
    yield from _intake_programming_sources(root)
    python_prep = data / "python_preparation_bank.py"
    if python_prep.is_file():
        for index, row in enumerate(_python_prep_literal_arguments(python_prep)):
            yield python_prep.relative_to(root).as_posix(), "PYTHON_PREP_QUESTIONS.extend", index, "python", row


def _intake_programming_sources(root):
    """Recover the original quarantined authoring packs, not a new bank."""
    directory = root / "app" / "data" / "intake" / "questions _json_files"
    for filename, subject, declared_subject in (
        ("BountyCode_C_300.json", "c", "c_programming"),
        ("BountyCode_CPP_300 (1).json", "cpp", "cpp_programming"),
        ("BountyCode_Java_300.json", "java", "java"),
        ("BountyCode_Python_300.json", "python", "python"),
        ("BountyCode_Pseudocode_300.json", "pseudocode", "Pseudocode and Programming Logic"),
    ):
        path = directory / filename
        if not path.is_file():
            continue
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
        rows = doc.get("questions")
        if not isinstance(rows, list):
            raise ValueError(f"Expected original question envelope: {filename}")
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or row.get("subject") != declared_subject:
                raise ValueError(f"Unexpected source subject: {filename}:{index}")
            yield path.relative_to(root).as_posix(), "questions", index, subject, row


def _python_prep_literal_arguments(path):
    """Extract literal arguments from the known source constructor, not run it."""
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    packs = [node.value for node in tree.body if isinstance(node, ast.Expr)
             and isinstance(node.value, ast.Call)
             and isinstance(node.value.func, ast.Attribute)
             and isinstance(node.value.func.value, ast.Name)
             and node.value.func.value.id == "PYTHON_PREP_QUESTIONS" and node.value.func.attr == "extend"]
    if len(packs) != 1 or len(packs[0].args) != 1 or packs[0].keywords or not isinstance(packs[0].args[0], ast.List):
        raise ValueError("Unsupported Python preparation source shape")
    parameters = ("qid", "question", "answer", "explanation", "sub_topic", "difficulty", "code", "output")
    for call in packs[0].args[0].elts:
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "_q":
            raise ValueError("Nonliteral Python preparation source call")
        args = [ast.literal_eval(arg) for arg in call.args]
        if len(args) > len(parameters):
            raise ValueError("Unexpected Python preparation arguments")
        values = dict(zip(parameters, args))
        for kw in call.keywords:
            if kw.arg not in parameters or kw.arg in values:
                raise ValueError("Unexpected Python preparation keyword")
            values[kw.arg] = ast.literal_eval(kw.value)
        if not all(isinstance(values.get(k), str) for k in parameters[:5]):
            raise ValueError("Missing literal Python preparation source fields")
        yield {"id": values["qid"], "question": values["question"], "type": "aptitude",
               "topic": "python", "sub_topic": values["sub_topic"], "literal_constructor_arguments": values,
               "source_format": "literal_call_arguments_not_runtime_payload"}


def load_historical_lesson_fragments():
    """Recover existing explanations/worked examples as draft source references."""
    root = Path(__file__).resolve().parents[1]
    for subject in ("aptitude", "reasoning", "verbal", "cs", "sql", "dsa"):
        for path in sorted((root / "app" / "data" / "content" / subject).glob("*.json")):
            obj = json.loads(path.read_text(encoding="utf-8-sig"))
            for index, row in enumerate(obj.get("lessons", [])):
                if isinstance(row, dict):
                    yield path.relative_to(root).as_posix(), index, obj.get("subject"), obj.get("topic"), row


def _lesson_gap_work(missing_skills, fragments):
    """A missing exact source mapping is a review task, not a new lesson."""
    missing = set(missing_skills)
    by_skill = defaultdict(list)
    unmatched = []
    count = 0
    types = {"quantitative_aptitude": "aptitude", "reasoning": "logical", "verbal": "verbal",
             "cs": "cs_fundamentals", "sql": "sql", "dsa": "coding"}
    for path, index, subject, topic, row in fragments:
        count += 1
        suggestion = source_skill_review({"type": types.get(subject, ""), "topic": topic})
        proposed = {x["skill_id"] for x in (suggestion or {}).get("candidate_skills", [])}
        ref = {"source": path, "source_field": "lessons", "source_index": index,
               "fragment_id": row.get("id"), "parent_subject": subject, "parent_topic": topic,
               "source_hash": digest(row), "source_skill_review": suggestion}
        if len(proposed) == 1 and proposed <= missing:
            by_skill[next(iter(proposed))].append(ref)
        else:
            unmatched.append({"task_kind": "legacy_fragment_review", "subject": subject or "unallocated",
                              "source_reference": ref, "review_status": "not_a_canonical_lesson"})
    tasks = [{"task_kind": "missing_skill_coverage_review", "canonical_skill_id": skill,
              "domain": skill.partition(".")[0], "historical_fragment_candidates": by_skill[skill],
              "review_status": "no_exact_registered_draft_mapping", "publication_authorized": False}
             for skill in sorted(missing)]
    return {"fragment_source_count": count, "skill_gap_tasks": tasks, "unmatched_fragment_tasks": unmatched,
            "matched_fragment_count": sum(len(rows) for rows in by_skill.values())}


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
    "computational_thinking": "programming_ct_pseudocode", "programming": "programming_ct_pseudocode",
    "c": "programming_ct_pseudocode", "cpp": "programming_ct_pseudocode",
    "java": "programming_ct_pseudocode", "python": "programming_ct_pseudocode",
    "pseudocode": "programming_ct_pseudocode",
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
    """Exact choice family across legacy envelopes; no fuzzy prompt matching."""
    prompt = q.get("question") or q.get("prompt")
    opts = q.get("options")
    content = q.get("content")
    if isinstance(content, dict):
        nested_prompt = content.get("question") or content.get("prompt")
        if isinstance(prompt, str) and isinstance(nested_prompt, str) and prompt.strip() != nested_prompt.strip():
            return None
        prompt = prompt or nested_prompt
        opts = opts if opts else content.get("options")
    if isinstance(opts, dict):
        labels = sorted(opts)
        if labels != list("ABCDEFGHIJ"[:len(labels)]):
            return None
        opts = [opts[label] for label in labels]
    if not isinstance(opts, list):
        return None
    values = [x.get("text") if isinstance(x, dict) else x for x in opts]
    if (not isinstance(prompt, str) or not prompt.strip() or len(values) < 2
            or any(not isinstance(x, str) or not x.strip() for x in values)):
        return None
    if all(re.fullmatch(r"\s*(?:option|choice)\s*\d+\s*", x, re.I) for x in values):
        return None
    return digest({"prompt": prompt.strip(), "options": sorted(x.strip() for x in values)})


def _mark_family_review_representatives(tasks, families):
    """One review representative per exact connected family, not a publication choice."""
    by_id = {t["question_id"]: t for t in tasks}
    parent = {}
    def root(key):
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key
    for ids in families.values():
        if len(ids) < 2:
            continue
        ordered = sorted(ids)
        for qid in ordered[1:]:
            parent[root(qid)] = root(ordered[0])
    components = defaultdict(list)
    for qid in parent:
        components[root(qid)].append(by_id[qid])
    for members in components.values():
        roles = {o["role"] for t in members for o in t["occurrences"] if o["role"] != "unassigned"}
        groups = {t["review_group"] for t in members}
        unsafe = len(roles) > 1 or len(groups) != 1 or any(
            "source_metadata_group_conflict" in t["flags"] for t in members)
        if unsafe:
            for task in members:
                task["family_review_status"] = "hold_conflicting_family"
            continue
        representative = min(members, key=lambda t: (
            t["historical_only"], t["review_priority"], t["question_id"]))
        for task in members:
            task["family_review_status"] = ("review_representative" if task is representative
                                            else "reserve_exact_family_alias")
            if roles:
                task["family_role_constraint"] = next(iter(roles))
            task["family_review_representative_id"] = representative["question_id"]


def _plan_review_purposes(tasks):
    """Non-authoritative shortlist for the frozen PRD purpose budget.

    One identity, at most one proposed role; never recycle a known formative
    source into independent review. Exact choice-family aliases are reserved;
    conflicting families are held. Unassigned records may be selected for review
    only, with exposure, semantic and release evidence still required.
    """
    by_group = defaultdict(list)
    for task in tasks:
        task["purpose_plan"] = "reserve_unallocated"
        by_group[task["review_group"]].append(task)
    result = {}
    for group, (formative, independent) in QUESTION_TARGETS.items():
        targets = {"formative_candidate": formative, "independent_candidate": independent}
        selected = Counter()
        held = Counter()
        flexible = []
        rows = sorted(by_group[group], key=lambda t: (t["review_priority"], t["question_id"]))
        for task in rows:
            observed = {o["role"] for o in task["occurrences"] if o["role"] != "unassigned"}
            flags = set(task["flags"])
            if task.get("family_review_status") == "reserve_exact_family_alias":
                task["purpose_plan"] = "reserve_exact_family_alias"
                continue
            if task.get("family_role_constraint"):
                observed.add(task["family_role_constraint"])
            if (len(observed) > 1 or "formative_independent_family_collision" in flags
                    or task.get("family_review_status") == "hold_conflicting_family"
                    or "source_metadata_group_conflict" in flags):
                task["purpose_plan"] = "hold_conflict_review"
                held["conflict_review"] += 1
                continue
            if not observed:
                flexible.append(task)
                continue
            role = next(iter(observed))
            if role not in targets or selected[role] >= targets[role]:
                task["purpose_plan"] = "reserve_declared_role"
                continue
            selected[role] += 1
            task["purpose_plan"] = role + "_review"
        for task in flexible:
            eligible = [role for role, target in targets.items() if selected[role] < target]
            if not eligible:
                continue
            # Keep proportional balance, using integer comparisons; never
            # exceed either target to compensate for the other.
            if len(eligible) == 2:
                role = ("formative_candidate" if selected["formative_candidate"]*independent
                        <= selected["independent_candidate"]*formative else "independent_candidate")
            else:
                role = eligible[0]
            selected[role] += 1
            task["purpose_plan"] = role + "_review"
            task["flags"].append("proposed_purpose_requires_review")
        for task in rows:
            if task["purpose_plan"] == "independent_candidate_review":
                task["flags"].append("independent_exposure_family_and_grade_evidence_required")
        result[group] = {
            "formative_target": formative, "independent_target": independent,
            "formative_review_shortlist": selected["formative_candidate"],
            "independent_review_shortlist": selected["independent_candidate"],
            "formative_shortfall": formative - selected["formative_candidate"],
            "independent_shortfall": independent - selected["independent_candidate"],
            "held_conflicts": held["conflict_review"],
            "reserve_ids": sum(t["purpose_plan"].startswith("reserve") for t in rows),
        }
    return result


def build_allocation(report, lesson_sources, historical_sources=(), historical_lesson_fragments=None):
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
                "canonical_skill": item.get("canonical_skill"), "source_skill_review": item.get("source_skill_review"),
                "structural_status": ("legacy_structural_pass" if "hash" in item else
                                      "schema_proposal" if "schema_repair" in item else
                                      "content_proposal" if "content_repair" in item else "blocked"),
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
        purpose = raw.get("purpose")
        role = "formative_candidate" if field == "practice" else "unassigned"
        if field in {"CT_QUESTIONS", "C_QUESTIONS", "CPP_QUESTIONS", "JAVA_QUESTIONS", "PYTHON_QUESTIONS", "PSEUDOCODE_QUESTIONS", "REASONING_QUESTIONS"}:
            if purpose in {"diagnostic", "retest", "transfer", "retention", "assessment"}:
                role = "independent_candidate"
            elif purpose in {"formative", "practice"}:
                role = "formative_candidate"
        questions[qid].append({
            "kind": "historical_candidate", "source": source, "source_field": field,
            "source_index": index, "source_hash": digest(raw), "group": group,
            "role": role, "declared_source_purpose": purpose,
            "canonical_skill": skill, "structural_status": "archive_not_declared_review",
            "source_skill_review": source_skill_review(raw),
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
        suggestions = [o.get("source_skill_review") for o in route_occurrences if o.get("source_skill_review")]
        proposed_groups = {s["suggested_group"] for s in suggestions if s.get("suggested_group")}
        coding_pool = g <= {"coding_unallocated", "dsa", "programming_ct_pseudocode"} and "coding_unallocated" in g
        routing_status = "source_group"
        if coding_pool and not any(s.get("group_conflict") for s in suggestions):
            combined = (g - {"coding_unallocated"}) | proposed_groups
            if combined in ({"dsa"}, {"programming_ct_pseudocode"}):
                group = next(iter(combined))
                routing_status = "source_metadata_review_suggestion"
        flags = []
        if routing_status == "source_metadata_review_suggestion":
            flags.append("suggested_route_requires_review")
        if any(s.get("group_conflict") for s in suggestions):
            flags.append("source_metadata_group_conflict")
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
        if any(o["structural_status"] in {"blocked", "schema_proposal", "content_proposal"} for o in occurrences):
            flags.append("schema_review")
        counts = groups[group] if primary else archive_groups[group]
        counts[role] += 1
        counts["source_ids"] += 1
        if flags:
            counts["flagged_ids"] += 1
        if routing_status == "source_metadata_review_suggestion":
            counts["suggested_route_ids"] += 1
        if not primary:
            priority = 4
        elif len(occurrences) > 1 or qid in cross_role or group == "mapping_conflict":
            priority = 5
        elif role != "unassigned" and all(o["canonical_skill"] for o in primary):
            priority = 1
        elif any(o["structural_status"] == "legacy_structural_pass" for o in primary):
            priority = 2
        elif any(o["structural_status"] in {"schema_proposal", "content_proposal"} for o in primary):
            priority = 3
        else:
            priority = 5
        question_queue.append({"question_id": qid, "review_group": group, "candidate_role": role,
                               "occurrences": occurrences, "flags": flags, "historical_only": not bool(primary),
                               "review_priority": priority, "routing_status": routing_status, "publication_authorized": False})
    _mark_family_review_representatives(question_queue, family_questions)
    purpose_plan = _plan_review_purposes(question_queue)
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
    gap_work = (_lesson_gap_work(all_skills - lesson_skills, historical_lesson_fragments)
                if historical_lesson_fragments is not None else
                {"fragment_source_count": 0, "skill_gap_tasks": [], "unmatched_fragment_tasks": [],
                 "matched_fragment_count": 0})
    return {
        "summary": {
            "historical_lesson_fragment_sources": gap_work["fragment_source_count"],
            "historical_fragments_linked_to_gap_review": gap_work["matched_fragment_count"],
            "teja_missing_skill_review_tasks": len(gap_work["skill_gap_tasks"]),
            "teja_unmatched_fragment_review_tasks": len(gap_work["unmatched_fragment_tasks"]),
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
            "purpose_review_plan": purpose_plan,
            "purpose_review_shortlist_ids": sum(g["formative_review_shortlist"] + g["independent_review_shortlist"]
                                                for g in purpose_plan.values()),
            "purpose_review_shortlist_is_not_release": True,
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
        "teja_missing_skill_review_queue": gap_work["skill_gap_tasks"],
        "teja_legacy_fragment_review_queue": gap_work["unmatched_fragment_tasks"],
        "jagadeesh_question_review_queue": sorted(question_queue, key=lambda x: (
            x["review_group"], not x["purpose_plan"].endswith("_candidate_review"),
            x["review_priority"], x["candidate_role"], x["question_id"])),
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
        ("teja", allocation.get("teja_missing_skill_review_queue", []), "domain",
         set(CANONICAL_SKILL_DOMAINS)),
        ("teja", allocation.get("teja_legacy_fragment_review_queue", []), "subject",
         {"quantitative_aptitude", "reasoning", "verbal", "cs", "sql", "dsa"}),
        ("jagadeesh", allocation["jagadeesh_question_review_queue"], "review_group",
         set(QUESTION_TARGETS) | {"coding_unallocated", "cross_stream_unallocated", "mapping_conflict"}),
    )
    for owner, tasks, field, known in lanes:
        by_group = defaultdict(list)
        for task in tasks:
            group = task.get(field)
            safe_group = group if group in known else "unallocated"
            if field == "domain":
                safe_group = "gap_" + safe_group
            elif field == "subject":
                safe_group = "legacy_" + safe_group
            by_group[safe_group].append(task)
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
