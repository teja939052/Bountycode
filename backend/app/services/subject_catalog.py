"""Read-only subject projection over exactly the released public practice bank."""
from collections import Counter
from app.services.skill_taxonomy import CANONICAL_SKILL_DOMAINS
from app.services.question_release import matches_skill_domain

SUBJECTS = ("aptitude", "reasoning", "verbal")


def summarize_subject(domain, questions, curriculum=None):
    if domain not in SUBJECTS:
        raise ValueError("Unsupported practice subject")
    counts = Counter()
    companies = {}
    seen = set()
    for item in questions:
        sid = item.get("skill_id")
        identity = item.get("id")
        if (not identity or identity in seen or not matches_skill_domain(sid, domain)
                or item.get("format") != "single" or
                item.get("trust_status") != "TRUSTED" or item.get("serving_status") != "PUBLISHED"):
            continue
        seen.add(identity)
        counts[sid] += 1
        companies.setdefault(sid, set()).update(item.get("companies") or [])
    from app.services.curriculum_sequence import build_sequence
    curriculum = curriculum if curriculum is not None else build_sequence()
    skills = [{"skill_id": domain + "." + key, "title": title,
               "released_questions": counts[domain + "." + key],
               "company_tags": len(companies.get(domain + "." + key, set())),
               "curriculum": curriculum[domain + "." + key]}
              for key, title in CANONICAL_SKILL_DOMAINS[domain].items()]
    skills.sort(key=lambda s: s["curriculum"]["rank"])
    return {"domain": domain, "skills": skills, "total_released_questions": sum(s["released_questions"] for s in skills),
            "basis": "Current trusted, published, non-reserved single-choice practice questions. Company tags are catalog associations, not verified employer exam frequency."}
