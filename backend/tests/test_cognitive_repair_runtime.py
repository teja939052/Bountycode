from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from unittest.mock import AsyncMock

from app.services import cognitive_repair_runtime as runtime


class _Result:
    def __init__(self, value):
        self.value = value

    def one_or_none(self):
        return self.value

    def scalar_one_or_none(self):
        return self.value


class _Session:
    def __init__(self, mission, skill, row):
        self.mission = mission
        self.skill = skill
        self.row = row
        self.mission_statement = None
        self.calls = 0

    async def execute(self, statement):
        self.calls += 1
        rendered = str(statement)
        if self.calls == 1:
            self.mission_statement = rendered
            # Model the database rejecting the old status-filtered lookup. A
            # completed mission must still be returned for an exact replay.
            if "status IN" in rendered:
                return _Result(None)
            return _Result((self.mission, self.skill))
        return _Result(self.row)


@pytest.mark.asyncio
async def test_final_cognitive_answer_replays_after_mission_close(monkeypatch):
    uid = uuid4()
    mission_id = uuid4()
    operation_id = uuid4()
    encounter_id = uuid4()
    history = [{
        "role": "diagnostic",
        "discriminator": "stall",
        "family": "family-a",
        "item": "diagnostic-a",
        "version": "v1",
        "encounter": str(encounter_id),
        "operation_id": str(operation_id),
        "option": "1",
        "correct": False,
        "signal": "stall",
        "attempt_id": None,
        "at": datetime(2026, 12, 10, tzinfo=timezone.utc).isoformat(),
        "feedback": "Response recorded.",
        "estimated_minutes": 3,
    }]
    mission = SimpleNamespace(id=mission_id, status="completed")
    row = SimpleNamespace(
        id=uuid4(),
        step_results={"history": history},
        simulation_states={"skill_id": "dsa.arrays"},
        completed=True,
    )
    session = _Session(mission, "dsa.arrays", row)
    monkeypatch.setattr(runtime, "_lock_user", AsyncMock())

    replay = await runtime.answer(
        session,
        uid,
        mission_id,
        operation_id,
        encounter_id,
        "1",
        "v1",
    )

    assert replay == {
        "mission_id": str(mission_id),
        "skill_id": "dsa.arrays",
        "stage": "diagnostic",
        "verified": True,
        "history_count": 1,
        "feedback": "Response recorded.",
    }
    assert "status IN" not in session.mission_statement
