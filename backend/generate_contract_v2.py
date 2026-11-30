import json
from app.content.curriculum_manifest import CURRICULUM_MANIFEST, SKILL_COUNTS_BY_DOMAIN
from app.services.skill_taxonomy import CANONICAL_SKILL_DOMAINS, LEGACY_SKILL_ALIASES

domains = {}
for domain_id, subskills in CANONICAL_SKILL_DOMAINS.items():
    skills = []
    for sub_id, label in subskills.items():
        skill_id = f"{domain_id}.{sub_id}"
        manifest_skill = CURRICULUM_MANIFEST.skill_by_id(skill_id)
        status = manifest_skill.status if manifest_skill else "planned"
        lesson_count = len(manifest_skill.lesson_ids) if manifest_skill else 0
        skills.append({
            "id": skill_id,
            "label": label,
            "topic": f"{domain_id}.{sub_id}",
            "status": status,
            "lesson_count": lesson_count,
        })
    domains[domain_id] = {
        "label": list(subskills.values())[0] if subskills else domain_id,
        "skills": skills,
    }

prereqs = {}
for domain in CURRICULUM_MANIFEST.domains:
    for topic in domain.topics:
        for skill in topic.atomic_skills:
            prereqs[skill.id] = skill.prerequisite_skills

misconceptions = {}
for domain in CURRICULUM_MANIFEST.domains:
    for topic in domain.topics:
        for skill in topic.atomic_skills:
            if skill.misconceptions:
                misconceptions[skill.id] = skill.misconceptions

patterns = {}
for domain in CURRICULUM_MANIFEST.domains:
    for topic in domain.topics:
        for skill in topic.atomic_skills:
            if skill.pattern_family:
                patterns[skill.id] = skill.pattern_family

languages = {}
for domain in CURRICULUM_MANIFEST.domains:
    for topic in domain.topics:
        for skill in topic.atomic_skills:
            if skill.language_applicability:
                languages[skill.id] = skill.language_applicability

companies = {}
for domain in CURRICULUM_MANIFEST.domains:
    for topic in domain.topics:
        for skill in topic.atomic_skills:
            if skill.company_relevance:
                companies[skill.id] = skill.company_relevance

interactions = {}
for domain in CURRICULUM_MANIFEST.domains:
    for topic in domain.topics:
        for skill in topic.atomic_skills:
            if skill.supported_intents:
                interactions[skill.id] = skill.supported_intents

contract = {
    "$schema": "https://bountycode.ai/schema/skill-contract-1.0.json",
    "title": "BountyCode — Canonical Skill Contract for Question Contributors",
    "version": "1.2.0-foundation1-expanded",
    "generated_by": "backend/app/content/curriculum_manifest.py",
    "total_canonical_skills": len(CURRICULUM_MANIFEST.all_skill_ids()),
    "published_skills": len(CURRICULUM_MANIFEST.published_skill_ids()),
    "planned_skills": len(CURRICULUM_MANIFEST.planned_skill_ids()),
    "domains": len(CURRICULUM_MANIFEST.domains),
    "canonical_skill_namespace": {
        "format": "domain.subskill",
        "example": "dsa.binary_search",
        "rule": "Identifiers are stable and do not depend on display names, lesson order, or company names.",
        "legacy_aliases_supported": True,
    },
    "domains": domains,
    "prerequisite_relationships": prereqs,
    "misconceptions_by_skill": misconceptions,
    "pattern_families_by_skill": patterns,
    "language_applicability_by_skill": languages,
    "company_relevance_by_skill": companies,
    "supported_interaction_types": [
        "discover", "manipulate", "predict", "build", "break", "debug",
        "retrieve", "transfer", "mastery", "numerical", "trace", "visualize",
        "memory", "sql", "os_sim", "network_sim", "constraint", "code_exec",
    ],
    "learning_dimensions": [
        "foundational_knowledge", "conceptual_intuition", "mental_model",
        "recognition", "mechanism", "correctness", "implementation",
        "complexity", "edge_cases", "failure_conditions", "debugging",
        "pattern_selection", "independent_application", "transfer",
        "delayed_retrieval",
    ],
    "legacy_aliases": LEGACY_SKILL_ALIASES,
    "question_mapping_rules": {
        "required_fields": [
            "id", "skill_id", "type", "difficulty", "company", "section",
            "topic", "question_text", "expected_output", "trust_status", "source_url",
        ],
        "skill_id_rule": "Must be a canonical skill ID from this contract (domain.subskill format).",
        "trust_status_rule": "Only TRUSTED questions may be served to students for placement assessment.",
        "no_second_store": "Do not create a second question store. All questions go through question_store or quiz_service.",
        "no_self_declared_trust": "Generated content must not self-declare TRUSTED. Trust is assigned through the verification pipeline.",
        "expected_output_required": "Coding questions must have expected_output for automated verification.",
        "source_url_required": "Every question must have source_url and company attribution.",
        "company_tagging_rule": "Company-pattern practice is labeled 'Company-pattern practice' NOT 'Asked at [Company]' unless evidence exists.",
    },
    "validation_instructions": {
        "command": "cd backend && python -m app.tools.validate_curriculum",
        "exit_code_0": "All checks passed — skill references are valid.",
        "exit_code_1": "Issues found — fix before publishing questions.",
        "canonical_skill_check": "Use backend/app/services/skill_taxonomy.py:canonical_skill_id() to map any legacy skill name to canonical ID.",
        "is_canonical_check": "Use backend/app/services/skill_taxonomy.py:is_canonical() to verify a skill ID is canonical.",
        "prerequisite_check": "Use backend/app/services/prerequisite_graph.py:build_prerequisite_plan() to verify prerequisite eligibility.",
        "duplicate_id_check": "Lesson IDs and question IDs must be unique across all content files. Duplicate IDs cause silent overwrites.",
    },
    "skill_count_summary": {
        "total_canonical_skills": len(CURRICULUM_MANIFEST.all_skill_ids()),
        "published_skills": len(CURRICULUM_MANIFEST.published_skill_ids()),
        "planned_skills": len(CURRICULUM_MANIFEST.planned_skill_ids()),
        "domains": len(CURRICULUM_MANIFEST.domains),
        "by_domain": SKILL_COUNTS_BY_DOMAIN,
    },
}

with open("app/content/skill_contract.json", "w", encoding="utf-8") as f:
    json.dump(contract, f, indent=2)

print("Generated skill contract with", len(CURRICULUM_MANIFEST.all_skill_ids()), "skills across", len(CURRICULUM_MANIFEST.domains), "domains")
