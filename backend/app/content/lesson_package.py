"""Versioned lesson package schema — canonical authoring format for BountyCode.

A lesson package is a declarative, versioned data package. It is the single
authoring contract between content authors and the student renderer.

Design rules (permanent constraints):
  * Scored activities carry NO correct answer. They reference a private
    ``assessment_ref`` that the backend resolves server-authoritatively.
  * Unscored activities describe public teaching state only.
  * ``skill_id`` must reference a canonical skill from the skill contract.
  * ``widget_id`` / ``simulation_engine_id`` / ``intent`` must reference the
    canonical registries in ``curriculum_manifest``.
  * Validation is the authoritative content boundary; the frontend mirrors the
    schema with TypeScript + Zod and never trusts client-provided scores.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from pydantic import BaseModel, Field, field_validator, model_validator

from app.content.curriculum_manifest import (
    INSTRUCTIONAL_INTENT,
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)
from app.content.lesson_public import _PRIVATE_KEYS


def _has_private_scored_parameters(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            key in _PRIVATE_KEYS or key in {"expected", "explanation", "hidden_tests", "feedback"}
            or _has_private_scored_parameters(child)
            for key, child in value.items()
        )
    if isinstance(value, list):
        return any(_has_private_scored_parameters(child) for child in value)
    return False

# ─── Experience templates ───────────────────────────────────────────────────

EXPERIENCE_TEMPLATES = (
    "discovery_lab",
    "concept_journey",
    "practice_arena",
    "assessment",
    "repair_revision",
    "personalized_journey",
)

# ─── Validation error ───────────────────────────────────────────────────────


class PackageValidationError(BaseModel):
    """A single structured validation error."""

    lesson_id: str
    activity_id: Optional[str]
    field_path: str
    category: str  # schema | skill | widget | engine | intent | scoring | prerequisite | duplicate
    message: str
    expected: Optional[str] = None


# ─── Activity ───────────────────────────────────────────────────────────────


class ChoreographyRecipe(BaseModel):
    """Versioned authoring constraints; never executable content."""

    recipe_id: str = Field(..., min_length=1)
    version: int = Field(1, ge=1, le=1, strict=True)
    anchors: List[str] = Field(..., min_length=1, max_length=12)
    required_actions: List[str] = Field(..., min_length=1, max_length=12)

    @field_validator("anchors", "required_actions")
    @classmethod
    def _nonempty_unique(cls, values: List[str]) -> List[str]:
        if any(not v.strip() or v != v.strip() for v in values) or len(set(values)) != len(values):
            raise ValueError("recipe anchors and actions must be nonempty and unique")
        return values


class Activity(BaseModel):
    """One ordered or bounded activity within a lesson."""

    id: str = Field(..., min_length=1, description="Stable activity identity within the lesson")
    intent: str = Field(..., description="Canonical instructional intent")
    widget_id: str = Field(..., description="Canonical widget identity")
    simulation_engine_id: Optional[str] = Field(None, description="Deterministic simulation engine")
    scored: bool = Field(False, description="Whether the activity is server-evaluated")
    objective: str = Field("", description="Learning objective for this activity")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Validated simulation parameters")
    allowed_actions: List[str] = Field(default_factory=list, description="Actions the student may take")
    choreography: Optional[ChoreographyRecipe] = None
    assessment_ref: Optional[str] = Field(
        None,
        description="Private assessment reference resolved server-side (scored activities only)",
    )
    hints: List[str] = Field(default_factory=list)
    misconception_ids: List[str] = Field(default_factory=list)
    completion_condition: Optional[str] = Field(
        None, description="Predicate over public teaching state that marks the activity complete"
    )
    personalization_metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("intent")
    @classmethod
    def _valid_intent(cls, v: str) -> str:
        if v not in INSTRUCTIONAL_INTENT:
            raise ValueError(f"unknown intent '{v}'; expected one of {sorted(INSTRUCTIONAL_INTENT)}")
        return v

    @field_validator("widget_id")
    @classmethod
    def _valid_widget(cls, v: str) -> str:
        if v not in WIDGET_TYPES:
            raise ValueError(f"unknown widget_id '{v}'; expected one of {sorted(WIDGET_TYPES)}")
        return v

    @field_validator("simulation_engine_id")
    @classmethod
    def _valid_engine(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in SIMULATION_ENGINE_TYPES:
            raise ValueError(
                f"unknown simulation_engine_id '{v}'; expected one of {sorted(SIMULATION_ENGINE_TYPES)}"
            )
        return v

    @model_validator(mode="after")
    def _assessment_scoped(self) -> "Activity":
        if self.scored and not self.assessment_ref:
            raise ValueError(f"scored activity '{self.id}' must reference an assessment_ref")
        if self.scored and (_has_private_scored_parameters(self.parameters) or
                            _has_private_scored_parameters(self.personalization_metadata)):
            raise ValueError(f"scored activity '{self.id}' must not carry private grading parameters")
        if not self.scored and self.assessment_ref is not None:
            raise ValueError(f"unscored activity '{self.id}' must not reference an assessment_ref")
        return self


# ─── LessonPackage ──────────────────────────────────────────────────────────


class LessonPackage(BaseModel):
    """A validated, versioned lesson package."""

    schema_version: int = Field(1, ge=1, le=2, strict=True, description="Schema version of the package format")
    lesson_id: str = Field(..., min_length=1, description="Stable lesson identity")
    content_version: int = Field(1, ge=1, description="Content version for the lesson")
    skill_id: str = Field(..., min_length=1, description="Canonical skill identity")
    title: str = Field(..., min_length=1)
    estimated_minutes: int = Field(..., gt=0, description="Estimated effort in minutes")
    experience: str = Field(..., description="Master experience template")
    activities: List[Activity] = Field(..., min_length=1, description="Ordered activities")
    hints: List[str] = Field(default_factory=list)
    misconception_ids: List[str] = Field(default_factory=list)
    completion_condition: Optional[str] = None
    personalization_metadata: Dict[str, Any] = Field(default_factory=dict)
    prerequisites: List[str] = Field(default_factory=list, description="Canonical skill prerequisite IDs")

    @field_validator("experience")
    @classmethod
    def _valid_experience(cls, v: str) -> str:
        if v not in EXPERIENCE_TEMPLATES:
            raise ValueError(f"unknown experience '{v}'; expected one of {sorted(EXPERIENCE_TEMPLATES)}")
        return v

    @model_validator(mode="after")
    def _unique_activity_ids(self) -> "LessonPackage":
        if self.schema_version == 2 and any(a.choreography is None for a in self.activities):
            raise ValueError("schema v2 requires an activity-level choreography recipe")
        if self.schema_version == 1 and any(a.choreography is not None for a in self.activities):
            raise ValueError("schema v1 cannot declare choreography")
        ids = [a.id for a in self.activities]
        if len(ids) != len(set(ids)):
            dupes = {i for i in ids if ids.count(i) > 1}
            raise ValueError(f"duplicate activity ids in lesson '{self.lesson_id}': {sorted(dupes)}")
        return self


# ─── Validator ──────────────────────────────────────────────────────────────


def validate_lesson_package(
    package: LessonPackage,
    *,
    skill_ids: Set[str],
    widget_ids: Optional[Set[str]] = None,
    engine_ids: Optional[Set[str]] = None,
    intent_ids: Optional[Set[str]] = None,
    prerequisite_skills: Optional[Set[str]] = None,
) -> List[PackageValidationError]:
    """Return structured validation errors for a lesson package.

    Empty list means the package is valid. Errors carry lesson_id, activity_id,
    field_path, category, message, and expected contract for actionable feedback.
    """
    errors: List[PackageValidationError] = []
    lid = package.lesson_id
    # An explicitly empty registry means no capabilities are supported.  Only
    # an omitted registry should fall back to the global authoring registry.
    widget_ids = set(WIDGET_TYPES) if widget_ids is None else widget_ids
    engine_ids = set(SIMULATION_ENGINE_TYPES) if engine_ids is None else engine_ids
    intent_ids = set(INSTRUCTIONAL_INTENT) if intent_ids is None else intent_ids

    # Skill reference (skipped when no canonical contract was supplied)
    if skill_ids and package.skill_id not in skill_ids:
        errors.append(
            PackageValidationError(
                lesson_id=lid,
                activity_id=None,
                field_path="skill_id",
                category="skill",
                message=f"skill_id '{package.skill_id}' is not a canonical skill",
                expected="one of the published canonical skill IDs",
            )
        )

    # Prerequisite skills
    if prerequisite_skills is not None:
        for prereq in package.prerequisites:
            if prereq not in prerequisite_skills:
                errors.append(
                    PackageValidationError(
                        lesson_id=lid,
                        activity_id=None,
                        field_path="prerequisites",
                        category="prerequisite",
                        message=f"prerequisite skill '{prereq}' is not canonical",
                        expected="a published canonical skill ID",
                    )
                )

    # Experience
    if package.experience not in EXPERIENCE_TEMPLATES:
        errors.append(
            PackageValidationError(
                lesson_id=lid,
                activity_id=None,
                field_path="experience",
                category="schema",
                message=f"unknown experience '{package.experience}'",
                expected=f"one of {sorted(EXPERIENCE_TEMPLATES)}",
            )
        )

    seen_activity_ids: Set[str] = set()
    for idx, act in enumerate(package.activities):
        aid = act.id
        prefix = f"activities[{idx}]"

        # Duplicate activity id
        if aid in seen_activity_ids:
            errors.append(
                PackageValidationError(
                    lesson_id=lid,
                    activity_id=aid,
                    field_path=f"{prefix}.id",
                    category="duplicate",
                    message=f"duplicate activity id '{aid}'",
                    expected="a unique activity id within the lesson",
                )
            )
        seen_activity_ids.add(aid)

        # Intent / widget / engine (Pydantic field validators already cover these,
        # but we surface structured errors here too for the CLI).
        if act.intent not in intent_ids:
            errors.append(
                PackageValidationError(
                    lesson_id=lid,
                    activity_id=aid,
                    field_path=f"{prefix}.intent",
                    category="intent",
                    message=f"unknown intent '{act.intent}'",
                    expected=f"one of {sorted(intent_ids)}",
                )
            )
        if act.widget_id not in widget_ids:
            errors.append(
                PackageValidationError(
                    lesson_id=lid,
                    activity_id=aid,
                    field_path=f"{prefix}.widget_id",
                    category="widget",
                    message=f"unknown widget_id '{act.widget_id}'",
                    expected=f"one of {sorted(widget_ids)}",
                )
            )
        if act.simulation_engine_id is not None and act.simulation_engine_id not in engine_ids:
            errors.append(
                PackageValidationError(
                    lesson_id=lid,
                    activity_id=aid,
                    field_path=f"{prefix}.simulation_engine_id",
                    category="engine",
                    message=f"unknown simulation_engine_id '{act.simulation_engine_id}'",
                    expected=f"one of {sorted(engine_ids)}",
                )
            )

        # Scoring contract: answers never leak to the frontend package
        if act.scored and not act.assessment_ref:
            errors.append(
                PackageValidationError(
                    lesson_id=lid,
                    activity_id=aid,
                    field_path=f"{prefix}.assessment_ref",
                    category="scoring",
                    message="scored activity must reference a private assessment_ref",
                    expected="a non-empty assessment_ref resolved server-side",
                )
            )
        if act.scored and (_has_private_scored_parameters(act.parameters) or
                           _has_private_scored_parameters(act.personalization_metadata)):
            errors.append(PackageValidationError(
                lesson_id=lid, activity_id=aid, field_path=f"{prefix}.parameters",
                category="scoring", message="scored activity contains private grading parameters",
                expected="public prompts and choices only; grading material resolved server-side",
            ))
        if not act.scored and act.assessment_ref is not None:
            errors.append(
                PackageValidationError(
                    lesson_id=lid,
                    activity_id=aid,
                    field_path=f"{prefix}.assessment_ref",
                    category="scoring",
                    message="unscored activity must not reference an assessment_ref",
                    expected="null (assessment_ref is private to scored activities)",
                )
            )

    return errors


# ─── Compatibility adapter ──────────────────────────────────────────────────


def activity_to_step(act: Activity, index: int) -> Dict[str, Any]:
    """Convert an Activity into a LessonStep-compatible dict for the existing runtime."""
    return {
        "id": act.id,
        "step_type": "interactive" if not act.scored else "assessment",
        "title": act.objective or act.id,
        "content": "",
        "instructional_intent": act.intent,
        "widget_id": act.widget_id,
        "simulation_engine_id": act.simulation_engine_id or (
            "mathematical_v1" if not act.scored and act.widget_id in {"math_slider", "slider"}
            and act.parameters.get("problem_type") in {"percentage", "successive_percentage", "ratio"} else None
        ),
        "simulation_parameters": act.parameters,
        "misconception_feedback": {},
        "expected_assignment": {},
        "hints": act.hints,
        "correct_index": None,
    }


def package_to_lesson_definition(package: LessonPackage) -> Dict[str, Any]:
    """Adapt a LessonPackage into a LessonDefinition-compatible dict.

    This keeps the existing canonical runtime working while authoring happens
    against the versioned lesson-package schema. Scored activities expose no
    answers; the backend resolves assessment_ref at evaluation time.
    """
    if package.schema_version != 1:
        raise ValueError("candidate choreography cannot be adapted to the legacy runtime")
    return {
        "id": package.lesson_id,
        "title": package.title,
        "concept": package.title,
        "mental_model": "",
        "canonical_skill": package.skill_id,
        "estimated_minutes": package.estimated_minutes,
        "diamonds": 50,
        "mastery_evidence": [],
        "why_this_matters": "",
        "builds_toward": package.skill_id,
        "steps": [activity_to_step(a, i) for i, a in enumerate(package.activities)],
        "unlocks": "",
        "experience": package.experience,
        "content_version": package.content_version,
        "schema_version": package.schema_version,
        "personalization_metadata": package.personalization_metadata,
        "prerequisites": package.prerequisites,
    }
