"""Adapt Cresnel intake into the canonical formative lesson catalogue.

Intake remains immutable and unpublished. Only existing human approvals can
authorize publication. No independent assessment keys or synthetic attempts.
"""
from functools import lru_cache
from pathlib import Path
import json

from app.content.cresnel_review import BATCHES, PHASES, project_draft, git_blob_hash, distinct_options, normalized_text, nonblank
from app.content.lesson_release import lesson_digest
from app.services.skill_taxonomy import graph_skill_id

ROOT = Path(__file__).resolve().parents[1]
INTAKE = "data/intake/cresnel_v1"
CHECKS = "golden_formative_checks.json"

# Explicit source-specific correction; not a global skill alias. The legacy
# vector package names a noncanonical umbrella skill. Keep the source hash
# binding and require human approval of this mapping with the candidate.
SKILL_CORRECTIONS = {
    ("dsa.trie.ops.01", "372ec1b680bfd2cbf379aead08b689ed9f2168db", "dsa.foundations"): "dsa.tries",
    ("dsa.sorting.merge.01", "9343a1c80a81f290b2bd962efb4496467f50b56b", "dsa.foundations"): "dsa.sorting_efficient",
    ("dsa.arrays.two_sum.01", "96141697a2adb5a953316beaa9436f6324e63828", "dsa.foundations"): "dsa.two_pointers",
    ("dsa.intervals.01", "bbbe35328518553a95dd759e17d7639bb2ead416", "dsa.graph"): "dsa.sorting",
    ("dsa.heap.ops.01", "7a1bb6209f24d30b9d6f056a55632ef5f5859f95", "dsa.foundations"): "dsa.heap",
    ("aptitude.mixtures.01", "6e36d80b52f59aed74a0976c959f34b8c5b78894", "aptitude.foundations"): "aptitude.mixtures_alligation",
    ("interview.problem_solving.01", "6c5a4af38d1a1d3ede5d69a8e677c4401b508de4", "technical_interviews"): "interview.problem_solving",
    ("dsa.backtracking.01", "f0d09f8377f7eb7e4447effae00904efb6949b97", "dsa.foundations"): "dsa.backtracking",
    ("sql.normalization.01", "cb1104b7dd7f99d94370ad7cced83aaeb3c0cf1a", "sql.foundations"): "sql.normalization",
    ("sql.indexes.01", "899e73bd5d58801c1e2b729526339cad450032c4", "sql.foundations"): "sql.indexes",
    ("aptitude.averages.01", "9e1b8d5b1c7b0b97bea958dd165ddd91c7a7c159", "aptitude.foundations"): "aptitude.quantitative",
    ("cpp.stl.vector.01", "ee69289309c27d757989107c2ce80b13f2d90c3d", "cpp.fundamentals"): "cpp.stl_containers",
}


def make_candidate(draft, package, blob_sha, check, *, quality=None):
    story = project_draft(draft, package, blob_sha, quality=quality)
    if story is None or not isinstance(check, dict) or check.get("kind") != "formative_only":
        return None
    original_skill = package.get("skill_id")
    skill = graph_skill_id(SKILL_CORRECTIONS.get((package["lesson_id"], blob_sha, original_skill), original_skill))
    if not skill:
        return None
    options = check.get("options")
    key = check.get("correct_index")
    if (not distinct_options(options)
            or type(key) is not int or not 0 <= key < len(options)
            or any(not nonblank(check.get(k)) for k in ("prompt", "explanation"))):
        return None
    if normalized_text(check["prompt"]) == normalized_text(story["prediction"]["prompt"]):
        return None
    minutes = package.get("estimated_minutes")
    prereqs = package.get("prerequisites", [])
    if type(minutes) is not int or not 1 <= minutes <= 720 or not isinstance(prereqs, list):
        return None
    # Retain exact authored lesson prerequisites if they are not graph IDs.
    # The existing planner resolves only released prerequisite lessons. Do not
    # guess or erase an unresolved prerequisite to make a candidate schedulable.
    if any(not isinstance(p, str) or not p.strip() for p in prereqs):
        return None
    prerequisites = [graph_skill_id(p) or p for p in prereqs]
    if skill in prerequisites:
        return None
    slug = story["lesson_id"]
    example = story["example"]
    language = example["language"]
    steps = []
    for i, scene in enumerate(story["scenes"]):
        phase = scene["phase"]
        step = {"step_id": f"{slug}:cresnel:{phase}", "step_number": i+1,
                "step_type": "explain", "title": phase.title(),
                "content": scene["narration"], "cresnel_phase": phase}
        if scene.get("hints"):
            step["hints"] = scene["hints"]
        if phase == "predict":
            p = story["prediction"]
            step.update(step_type="practice", prompt=p["prompt"], options=p["options"],
                        correct_index=p["correct_index"], hints=p["hints"], explanation=p["explanation"])
        if phase == "discover" and example["code"]:
            step.update(code=example["code"], language=language)
        if phase == "build":
            if example["expected"]:
                step["content"] += "\n\nIllustrative result: " + example["expected"]
            if story["visual_lab_available"]:
                step["cresnel_lab"] = True
            if example.get("authored_trace"):
                step.update(code=example["code"], language=language, authored_trace=example["authored_trace"])
        if phase == "transfer" and story["transfer"]["prompt"]:
            step["content"] += "\n\n" + story["transfer"]["prompt"]
        if phase == "transfer" and story["transfer"]["code"]:
            step.update(code=story["transfer"]["code"], language=language)
            if story["transfer"].get("authored_trace"):
                step["authored_trace"] = story["transfer"]["authored_trace"]
        if phase == "return" and story["transfer"]["expected"]:
            step["content"] += "\n\nTransfer reference: " + story["transfer"]["expected"]
        if phase == "return" and story.get("interview"):
            step["interview_practice"] = story["interview"]
        steps.append(step)
    source_data = {"draft": draft, "package_blob": blob_sha, "check": check,
                            "adapter": ("cresnel-canonical-v1-transfer-code-v1" if story["transfer"]["code"]
                                        else "cresnel-canonical-v1"), "resolved_skill": skill,
                            "prerequisites": prerequisites}
    if quality is not None:
        source_data["quality_enrichment"] = quality
    source = lesson_digest(source_data)
    candidate = {"id": slug, "slug": slug, "lesson_id": slug, "skill_id": skill,
                 "authoring_schema": "cresnel-canonical-v1",
                 "source_revision": source, "source_skill_id": original_skill, "content_version": "cresnel-v1-" + source[:24],
                 "trust_status": "UNVERIFIED", "publication_status": "UNPUBLISHED",
                 "title": story["title"], "description": story["objective"],
                 "domain": skill.split(".", 1)[0], "difficulty": "beginner",
                 "duration_min": minutes, "estimated_minutes": minutes,
                 "learning_objectives": [story["objective"]],
                 "prerequisites": sorted(set(prerequisites)), "steps": steps,
                 "cresnel_theme": story["theme"], "teaching_mode": "interactive_lab" if story["visual_lab_available"] else "worked_example",
                 "xp_reward": 0, "mode": "formative", "mastery_threshold": 1,
                 "practice_questions": [], "srs_cards": [],
                 "assessment": {"questions": [{"step_id": slug + ":cresnel:formative",
                      "step_number": 1, "step_type": "practice", "title": check["prompt"],
                      "prompt": check["prompt"], "options": options, "correct_index": key,
                      "explanation": check["explanation"]}],
                      "mastery_threshold": 1, "duration_sec": 0}}
    if language in ("c", "cpp", "python", "java") and not slug.startswith("dsa."):
        candidate["language"] = language
    return candidate


def load_candidates(root=ROOT):
    """Load once at startup. Duplicate, stale or invalid entries fail closed."""
    directory = root / INTAKE
    try:
        doc = json.loads((directory / CHECKS).read_text(encoding="utf-8"))
        if doc.get("schema_version") != 1 or not isinstance(doc.get("checks"), dict):
            return {}
        result = {}
        seen = set()
        for name in BATCHES:
            batch = json.loads((directory / name).read_text(encoding="utf-8"))
            for draft in batch["lessons"]:
                slug = draft["base_lesson_id"]
                if (not isinstance(slug, str) or not slug or ".." in slug or
                        not all(c.isascii() and (c.isalnum() or c in "._-") for c in slug)
                        or slug in seen):
                    return {}
                seen.add(slug)
                raw = (root / "content/lesson_packages" / (slug + ".json")).read_bytes()
                from app.content.cresnel_quality import quality_for
                try:
                    quality = quality_for(root, draft)
                except (OSError, ValueError, TypeError, KeyError, AttributeError):
                    continue
                candidate = make_candidate(draft, json.loads(raw), git_blob_hash(raw), doc["checks"].get(slug), quality=quality)
                if candidate is not None:
                    result[slug] = candidate
        return result
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


@lru_cache(maxsize=1)
def candidates():
    return load_candidates()
