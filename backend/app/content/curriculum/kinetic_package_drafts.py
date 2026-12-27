"""Deterministic conversion of the registered Kinetic intake to draft packages.

This module is intentionally an authoring/export boundary, not a runtime loader.
It reads the registered intake, adapts each row to the canonical
``LessonPackage`` contract, and can emit files only below the draft-only output
directory.  It never edits ``content/lesson_packages`` and it never promotes a
row: the source trust and publication states are copied into draft metadata and
remain ``UNVERIFIED``/``UNPUBLISHED``.

The source intake contains answer keys because it is an authoring artifact.  A
converted package contains public prompts/options and opaque assessment refs,
but no answer index, explanation, hints, expected output, or private tests.
Those values remain with the authoring source until the existing release gate
resolves them server-side.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Mapping

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum_manifest import (
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)
from app.services.skill_taxonomy import is_canonical


BACKEND_ROOT = Path(__file__).resolve().parents[3]
RUNTIME_PACKAGE_DIR = BACKEND_ROOT / "app" / "content" / "lesson_packages"
DRAFT_PACKAGE_DIR = BACKEND_ROOT / "app" / "data" / "drafts" / "lesson_packages" / "kinetic"
DRAFT_MANIFEST_PATH = DRAFT_PACKAGE_DIR.with_name("kinetic.manifest.json")

PROGRAMMING_DOMAINS = frozenset({"c", "cpp", "python", "java", "pseudocode", "ct", "shared_programming"})

# The first widget is the domain's canonical visual surface.  The remaining
# activities can reuse it unless an activity genuinely needs a code/query
# authoring surface.  These are registry IDs, not ad-hoc frontend components.
DOMAIN_WIDGETS: dict[str, str] = {
    "c": "execution_lab",
    "cpp": "execution_lab",
    "python": "execution_lab",
    "java": "execution_lab",
    "pseudocode": "execution_lab",
    "ct": "execution_lab",
    "shared_programming": "execution_lab",
    "dsa": "data_structure_lab",
    "quant": "math_lab",
    "reasoning": "constraint_lab",
    "verbal": "language_lab",
    "sql": "relational_lab",
    "dbms": "relational_lab",
    "os": "system_lab",
    "cn": "network_lab",
    "git_se": "git_lab",
    "oop": "execution_lab",
    "interview": "interview_lab",
}

DOMAIN_ENGINES: dict[str, str | None] = {
    "quant": "mathematical_v1",
    "reasoning": "constraint_v1",
    "sql": "relational_table_v1",
    "dbms": "relational_table_v1",
    "cn": None,
    "os": "constraint_v1",
    "dsa": "array_algorithm_v1",
    "c": "programming_state_v1",
    "cpp": "programming_state_v1",
    "python": "programming_state_v1",
    "java": "programming_state_v1",
    "pseudocode": "programming_state_v1",
    "ct": "programming_state_v1",
    "shared_programming": "programming_state_v1",
    "git_se": None,
    "oop": "programming_state_v1",
    "verbal": None,
    "interview": None,
}

@dataclass(frozen=True)
class DraftEmission:
    """Result of an explicit draft emission."""

    output_dir: Path
    manifest_path: Path
    emitted_ids: tuple[str, ...]
    skipped_existing_ids: tuple[str, ...]


def _existing_package_ids(package_dir: Path) -> set[str]:
    """Read both filenames and declared IDs from existing runtime packages."""

    result: set[str] = set()
    if not package_dir.is_dir():
        return result
    for path in sorted(package_dir.rglob("*.json")):
        result.add(path.stem)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(raw, Mapping) and isinstance(raw.get("lesson_id"), str):
            result.add(raw["lesson_id"])
    return result


def _public_question(question: Mapping[str, Any] | None) -> dict[str, Any]:
    """Keep only prompt/options from an intake question.

    Explicit allowlisting is used instead of copying-and-deleting fields so a
    future intake field cannot accidentally become a public answer channel.
    """

    if not isinstance(question, Mapping):
        return {}
    result: dict[str, Any] = {}
    for key in ("id", "question", "options"):
        value = question.get(key)
        if key == "options" and isinstance(value, list):
            result[key] = [str(option) for option in value]
        elif key == "id" and isinstance(value, str):
            result[key] = value
        elif key == "question" and isinstance(value, str):
            result[key] = value
    return result


def _public_example(example: Mapping[str, Any] | None) -> dict[str, Any]:
    """Return the non-answer portion of a worked example."""

    if not isinstance(example, Mapping):
        return {}
    result: dict[str, Any] = {}
    for key in ("title", "problem", "code"):
        value = example.get(key)
        if isinstance(value, str) and value.strip():
            result[key] = value
    return result


def _safe_text(value: Any, fallback: str) -> str:
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def _domain_widget(row: Mapping[str, Any]) -> str:
    domain = str(row.get("domain", "")).strip()
    if domain not in DOMAIN_WIDGETS:
        raise ValueError(f"No deterministic widget mapping for Kinetic domain: {domain!r}")
    widget = DOMAIN_WIDGETS[domain]
    if widget not in WIDGET_TYPES:
        raise ValueError(f"Domain widget is not registered: {domain!r} -> {widget!r}")
    return widget


def _domain_engine(row: Mapping[str, Any]) -> str | None:
    domain = str(row.get("domain", "")).strip()
    title = f"{row.get('title', '')} {row.get('description', '')}".lower()

    # Specialized deterministic engines are selected only when the intake
    # explicitly describes the corresponding mechanism; otherwise use the
    # general engine or no engine rather than pretending a trace exists.
    if domain == "c" and any(term in title for term in ("pointer", "memory", "allocation", "dereference")):
        return "c_memory_v1"
    if domain == "python" and any(term in title for term in ("mutable", "alias", "reference", "mutation")):
        return "python_reference_v1"
    if domain == "java" and any(term in title for term in ("dispatch", "polymorph", "override")):
        return "java_dispatch_v1"
    if domain == "cpp" and any(term in title for term in ("polymorph", "virtual", "override")):
        return "cpp_polymorphism_v1"
    return DOMAIN_ENGINES.get(domain)


def _activity_widget(row: Mapping[str, Any], intent: str) -> str:
    domain = str(row.get("domain", "")).strip()
    if intent == "construct":
        if domain in {"c", "cpp", "python", "java", "pseudocode", "ct", "shared_programming", "oop"}:
            return "code_sandbox"
        if domain in {"sql", "dbms"}:
            return "sql_lab"
    if intent in {"predict", "retrieve"}:
        return "decision_card"
    if intent == "compare":
        return "decision_card"
    return _domain_widget(row)


def _activity_engine(row: Mapping[str, Any], intent: str) -> str | None:
    engine = _domain_engine(row)
    if intent in {"construct", "debug", "transfer"} and engine in SIMULATION_ENGINE_TYPES:
        return engine
    if intent == "discover" and engine in SIMULATION_ENGINE_TYPES:
        return engine
    return None


def _assessment_ref(lesson_id: str, intent: str) -> str:
    # This is an opaque lookup identity, not an answer or an answer-bearing ID.
    return f"draft:{lesson_id}:{intent}"


def _activity(
    row: Mapping[str, Any],
    *,
    intent: str,
    objective: str,
    parameters: Mapping[str, Any],
    scored: bool,
) -> dict[str, Any]:
    lesson_id = str(row["lesson_id"])
    result: dict[str, Any] = {
        "id": f"{lesson_id}.{intent}",
        "intent": intent,
        "widget_id": _activity_widget(row, intent),
        "simulation_engine_id": _activity_engine(row, intent),
        "scored": scored,
        "objective": objective,
        "parameters": dict(parameters),
        "allowed_actions": ["observe", "reset"] if not scored else ["submit", "reset"],
        "assessment_ref": _assessment_ref(lesson_id, intent) if scored else None,
        "hints": [],
        "misconception_ids": [],
        "completion_condition": "server_evidence" if scored else "student_action_required",
        "personalization_metadata": {"source_planning_id": row["planning_id"]},
    }
    return result


def draft_to_package(row: Mapping[str, Any]) -> dict[str, Any]:
    """Convert one intake row without copying private answer-bearing fields."""

    lesson_id = _safe_text(row.get("lesson_id"), "")
    skill_id = _safe_text(row.get("skill_id"), "")
    if not lesson_id or not lesson_id.startswith("kinetic."):
        raise ValueError(f"Invalid Kinetic lesson identity: {lesson_id!r}")
    if not is_canonical(skill_id):
        raise ValueError(f"Non-canonical skill in Kinetic intake: {lesson_id} -> {skill_id}")
    if row.get("trust_status") != "UNVERIFIED" or row.get("publication_status") != "UNPUBLISHED":
        raise ValueError(f"Kinetic row is not a draft: {lesson_id}")

    title = _safe_text(row.get("title"), lesson_id)
    description = _safe_text(row.get("description"), title)
    objectives = row.get("learning_objectives")
    primary_objective = _safe_text(objectives[0] if isinstance(objectives, list) and objectives else None, description)
    example = _public_example(row.get("worked_example"))
    practice = _public_question((row.get("interactive_practice") or [None])[0])
    assessment = _public_question((row.get("assessment") or [None])[0])
    transfer = row.get("transfer_task") if isinstance(row.get("transfer_task"), Mapping) else {}
    transfer_problem = _safe_text(transfer.get("problem"), f"Apply {title} to a new example.")

    activities = [
        _activity(
            row,
            intent="discover",
            objective=f"Notice the core mechanism: {description}",
            parameters={"concept": title, "description": description, "worked_example": example},
            scored=False,
        ),
        _activity(
            row,
            intent="predict",
            objective=f"Predict the result before revealing feedback for {title}.",
            parameters={"prompt": practice.get("question", primary_objective), "options": practice.get("options", [])},
            scored=True,
        ),
        _activity(
            row,
            intent="construct",
            objective=f"Build a solution using {title}.",
            parameters={"prompt": _safe_text(example.get("problem"), primary_objective), "starter_code": ""},
            scored=True,
        ),
        _activity(
            row,
            intent="debug",
            objective=f"Find the first incorrect assumption in {title}.",
            parameters={"prompt": assessment.get("question", primary_objective), "options": assessment.get("options", [])},
            scored=True,
        ),
        _activity(
            row,
            intent="compare",
            objective=f"Compare the worked mechanism with its transfer context for {title}.",
            parameters={"left": description, "right": transfer_problem, "prompt": "Which invariant remains the same?"},
            scored=False,
        ),
        _activity(
            row,
            intent="transfer",
            objective=f"Apply {title} in an unfamiliar context.",
            parameters={"prompt": transfer_problem},
            scored=True,
        ),
        _activity(
            row,
            intent="retrieve",
            objective=f"Recall the rule for {title} without reopening the explanation.",
            parameters={"prompt": assessment.get("question", primary_objective), "options": assessment.get("options", [])},
            scored=True,
        ),
    ]

    return {
        "schema_version": 1,
        "lesson_id": lesson_id,
        "content_version": 1,
        "skill_id": skill_id,
        "title": title,
        "estimated_minutes": max(1, int(row.get("est_minutes", 15))),
        "experience": "discovery_lab" if row.get("teaching_mode") == "interactive_lab" else "concept_journey",
        "activities": activities,
        "hints": [],
        "misconception_ids": [],
        "completion_condition": "all_draft_activities_complete",
        "personalization_metadata": {
            "draft_only": True,
            "source": "kinetic_intake",
            "planning_id": row["planning_id"],
            "source_version": row.get("version"),
            "domain": row["domain"],
            "language": row.get("language"),
            "trust_status": "UNVERIFIED",
            "publication_status": "UNPUBLISHED",
            "review_state": row.get("review_state", "unverified"),
            "srs_concept_tag": row.get("srs_concept_tag"),
        },
        "prerequisites": [],
    }


def convert_kinetic_intake(existing_package_ids: Collection[str] | None = None) -> list[dict[str, Any]]:
    """Return deterministic draft packages, excluding existing package IDs."""

    existing = set(existing_package_ids or ())
    rows = load_kinetic_intake()
    return [
        draft_to_package(row)
        for lesson_id, row in sorted(rows.items())
        if lesson_id not in existing
    ]


def emit_kinetic_drafts(
    output_dir: Path | str | None = None,
    *,
    existing_package_dir: Path | str | None = None,
) -> DraftEmission:
    """Explicitly write drafts below the draft-only directory.

    This function is never called by the runtime loader.  The destination is
    guarded so an accidental invocation cannot write into runtime packages.
    """

    destination = Path(output_dir) if output_dir is not None else DRAFT_PACKAGE_DIR
    destination = destination.resolve()
    runtime = RUNTIME_PACKAGE_DIR.resolve()
    if destination == runtime or runtime in destination.parents:
        raise ValueError(f"Refusing to emit draft packages under runtime directory: {destination}")

    package_dir = Path(existing_package_dir) if existing_package_dir is not None else RUNTIME_PACKAGE_DIR
    existing = _existing_package_ids(package_dir.resolve())
    rows = load_kinetic_intake()
    skipped = tuple(sorted(set(rows) & existing))
    packages = convert_kinetic_intake(existing)
    destination.mkdir(parents=True, exist_ok=True)
    emitted: list[str] = []
    for package in packages:
        path = destination / f"{package['lesson_id']}.json"
        path.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        emitted.append(package["lesson_id"])
    manifest_path = destination.with_name(f"{destination.name}.manifest.json")
    manifest = {
        "schema_version": 1,
        "source": "kinetic_intake",
        "output_directory": str(destination),
        "converted_count": len(emitted),
        "skipped_existing_count": len(skipped),
        "trust_status": "UNVERIFIED",
        "publication_status": "UNPUBLISHED",
        "runtime_serving": False,
        "runtime_package_directory": str(runtime),
        "conversion_policy": "public prompts only; answer-bearing fields are quarantined in the source intake",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return DraftEmission(destination, manifest_path, tuple(emitted), skipped)


if __name__ == "__main__":  # pragma: no cover - explicit authoring command
    result = emit_kinetic_drafts()
    print(f"emitted={len(result.emitted_ids)} skipped_existing={len(result.skipped_existing_ids)} output={result.output_dir}")
