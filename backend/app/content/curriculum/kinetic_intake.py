"""Load explicitly staged Kinetic lessons into the existing formative registry.

This is not a publication mechanism. The existing lesson_available gate
still requires TRUSTED + PUBLISHED in production. This intake is draft-only.
"""
import json
from pathlib import Path
from app.services.skill_taxonomy import is_canonical

INTAKE = Path(__file__).resolve().parents[2] / "data" / "intake" / "experience_v1" / "consolidated"
DRAFT_FILE = INTAKE / "kinetic_cross_subject_v1.json"

def load_kinetic_intake():
    if not DRAFT_FILE.exists():
        return {}
    rows = json.loads(DRAFT_FILE.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("Kinetic intake must be a list")
    result = {}
    for row in rows:
        slug = row["slug"]
        if not slug.startswith("kinetic.") or slug != row["lesson_id"] or slug in result:
            raise ValueError(f"Invalid or duplicate intake identity: {slug}")
        if row["trust_status"] != "UNVERIFIED" or row["publication_status"] != "UNPUBLISHED":
            raise ValueError(f"Draft intake cannot promote content: {slug}")
        if not is_canonical(row["skill_id"]):
            raise ValueError(f"Unmapped skill: {slug}")
        result[slug] = row
    return result
