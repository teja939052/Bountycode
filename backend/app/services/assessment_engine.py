"""Legacy staged role definition catalog; not an assessment or grading authority.

Existing source definitions are preserved for human review and later canonical
question-family/rubric binding. The old memory session and heuristic grading
path is intentionally unavailable to every caller.
"""
import json
import logging
import os
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class AssessmentDefinition:
    """Represents a structured assessment with stages, competencies, and rubrics."""

    def __init__(self, definition_data: dict):
        self.id = definition_data.get("id")
        self.role = definition_data.get("role")
        self.level = definition_data.get("level")
        self.duration_minutes = definition_data.get("duration_minutes", 60)
        self.competencies = definition_data.get("competencies", [])
        self.stages = definition_data.get("stages", [])
        self.rubric = definition_data.get("rubric", {})

    def validate_stage(self, stage_name: str, answer: dict) -> Optional[dict]:
        """Legacy interface cannot grade a client answer or award readiness."""
        raise AssessmentUnavailable("Staged definitions need canonical reviewed grading")

    def _score_stage(self, stage: dict, answer: dict) -> dict:
        raise AssessmentUnavailable("Staged definitions need canonical reviewed grading")

    def generate_evidence_report(self, stage_results: list) -> dict:
        raise AssessmentUnavailable("Staged definitions have no authoritative evidence")


class AssessmentUnavailable(RuntimeError):
    """The staged role definition has no approved durable grading contract."""


class AssessmentSession:
    """Compatibility type only; sessions belong in the canonical PostgreSQL store."""

    def __init__(self, definition: AssessmentDefinition):
        self.definition = definition

    def start(self, ai_mode: str = "prohibited") -> dict:
        raise AssessmentUnavailable("Legacy staged assessment sessions are unavailable")

    def submit_stage(self, stage_name: str, answer: dict) -> dict:
        raise AssessmentUnavailable("Legacy staged assessment sessions are unavailable")

    def get_report(self) -> dict:
        raise AssessmentUnavailable("Legacy staged assessment sessions are unavailable")


class AssessmentEngine:
    """Read-only catalog of legacy role assessment definitions."""

    def __init__(self, user_id: str = None):
        self.definitions: Dict[str, AssessmentDefinition] = {}
        self._load_definitions()

    def _load_definitions(self) -> None:
        """Load assessment definitions from JSON file."""
        try:
            # Resolve path relative to this module file
            base_dir = os.path.dirname(os.path.abspath(__file__))
            definitions_path = os.path.join(base_dir, "..", "data", "assessment_definitions.json")
            with open(definitions_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for name, def_data in data.get("assessment_definitions", {}).items():
                self.definitions[name] = AssessmentDefinition(def_data)
            logger.info(f"Loaded {len(self.definitions)} assessment definitions")
        except Exception as e:
            logger.warning(f"Could not load assessment definitions: {e}")

    def get_definition(self, definition_id: str) -> Optional[AssessmentDefinition]:
        """Get an assessment definition by ID."""
        return self.definitions.get(definition_id)

    def create_session(self, definition_id: str, ai_mode: str = "prohibited") -> Optional[dict]:
        raise AssessmentUnavailable("Legacy staged assessment sessions are unavailable")

    def submit_answer(self, session_id: str, stage_name: str, answer: dict) -> dict:
        raise AssessmentUnavailable("Legacy staged assessment sessions are unavailable")

    def end_session(self, session_id: str) -> Optional[dict]:
        raise AssessmentUnavailable("Legacy staged assessment sessions are unavailable")


# Legacy name retained for the read-only definition catalog
engine = AssessmentEngine()

# For FastAPI dependency injection
get_assessment_engine = lambda: engine

async def AssessmentDefinition_stub(user_id: str) -> dict:
    """Stub for AssessmentDefinition."""
    return {"user_id": user_id}


async def AssessmentEngine_stub(user_id: str) -> dict:
    """Stub for AssessmentEngine."""
    return {"user_id": user_id}


async def AssessmentSession_stub(user_id: str) -> dict:
    """Stub for AssessmentSession."""
    return {"user_id": user_id}
