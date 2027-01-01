"""Link server-observed formative compiler evidence to the existing repair protocol.

No source, stdout, private mappings or additional mastery write is persisted.
A linked execution may reserve only the first reviewed diagnostic encounter.
"""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_session_factory
from app.models.learning import RepairMission
from app.services.cognitive_protocol import COMPILER_HYPOTHESES
from app.services.cognitive_repair_runtime import advance


async def verify_owned_mission(user_id, mission_id):
    """Reject unrelated or closed missions before running/queueing student code."""
    async with get_session_factory()() as session:
        mission = (await session.execute(select(RepairMission.status).where(
            RepairMission.id == UUID(str(mission_id)),
            RepairMission.user_id == UUID(str(user_id)),
        ))).scalar_one_or_none()
    if mission is None:
        raise HTTPException(404, "Repair mission not found")
    if mission not in {"open", "in_progress"}:
        raise HTTPException(409, "Repair mission is not open")


async def attach_owned_repair(response, user_id, mission_id):
    """Use only diagnostics derived by the server, never fields from student input.

    Re-check ownership under the same canonical lock used by the repair routes.
    Async jobs may arrive after a mission changed; they cannot advance its history.
    """
    if mission_id is None:
        return response
    diagnostic = response["diagnostics"]
    status = "not_matched"
    if diagnostic["category"] in {"compilation_failure", "runtime_failure"}:
        kinds = tuple(sorted({h["kind"] for h in diagnostic["hypotheses"]
                              if h["kind"] in COMPILER_HYPOTHESES and h["status"] == "unconfirmed"}))
        if kinds:
            try:
                async with get_session_factory().begin() as session:
                    view = await advance(session, UUID(str(user_id)), UUID(str(mission_id)),
                                         compiler_hypotheses=kinds)
                if view and view.get("question"):
                    return {**response, "repair": {"status": "probe_available", "view": view}}
            except (HTTPException, SQLAlchemyError, ValueError, TypeError):
                # A linked practice run remains valid even if the mission was
                # closed/revoked or the database failed. Never leak private details.
                status = "unavailable"
    return {**response, "repair": {"status": status}}
