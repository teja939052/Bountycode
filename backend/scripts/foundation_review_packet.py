"""Read-only founder/reviewer packet for the first real learning path.

Run from backend: python -m scripts.foundation_review_packet
This does not approve any item, change the manifest or write a database.
"""
import json
from pathlib import Path
from app.content.curriculum.registry import LESSON_REGISTRY
from app.content.lesson_release import lesson_digest
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.services.question_release import digest, normalize_question
from app.services.question_store import BACKEND_ROOT

SLUGS = tuple(f"kinetic.beginner.state.{i:02}.v1" for i in range(1, 7))
BANK = "app/data/releases/foundation_review_candidates.json"


def build_packet():
    lessons = []
    for slug in SLUGS:
        raw = LESSON_REGISTRY[slug]
        dto = adapt_for_lesson_player(raw, slug)
        assert dto["skill_id"] == "coding.variables"
        lessons.append({"lesson_id":slug,"title":raw["title"],"source_sha256":lesson_digest(raw),
            "skill_id":raw["skill_id"],"version":str(raw["version"]),"minutes":raw["est_minutes"],
            "decision":"PENDING","reviewer":None,"review_evidence":None,"reviewed_at":None})
    raw_bank = json.loads((BACKEND_ROOT / BANK).read_text(encoding="utf-8"))
    questions = []
    for raw in raw_bank["questions"]:
        q = normalize_question(raw)
        questions.append({"bank":BANK,"id":q["id"],"source_sha256":digest(raw),
            **raw["candidate_binding"],"assessment_only":raw["assessment_only"],
            "family":raw["family"],"decision":"PENDING","reviewer":None,"review_evidence":None})
    return {"mode":"review_only","lessons":lessons,"questions":questions,
            "publication_authorized":False}


if __name__ == "__main__":
    print(json.dumps(build_packet(), indent=2, ensure_ascii=False))
