"""Pure transition policy for existing durable daily plan records.
Persist with row lock/CAS and canonical evidence transaction; no in-memory service.
"""
from dataclasses import dataclass, replace
from datetime import datetime

@dataclass(frozen=True)
class MissionState:
    id: str
    content_id: str
    version: str
    status: str='planned'
    revision: int=0
    session_id: str|None=None
    started_at: datetime|None=None
    finished_at: datetime|None=None
    evidence_id: str|None=None
    actual_seconds: int|None=None


def transition(mission, *, event, expected_revision, now, session_id=None, evidence_id=None, actual_seconds=None, eligible=False, canonical_completion=False):
    """Server-only inputs. Caller checks unique operation ID/fingerprint and locks plan.
    Completion means verified activity finished, not necessarily mastery or correctness.
    """
    if mission.revision!=expected_revision: raise ValueError('stale_revision')
    if now.tzinfo is None or now.utcoffset() is None: raise ValueError('timezone_required')
    if mission.status in {'completed','cancelled'}: raise ValueError('terminal_mission')
    if event=='start' and mission.status=='planned':
        if not eligible or not session_id: raise ValueError('ineligible_or_missing_session')
        return replace(mission,status='in_progress',revision=mission.revision+1,session_id=session_id,started_at=now)
    if event=='complete' and mission.status=='in_progress':
        if not canonical_completion or not evidence_id or not session_id or session_id!=mission.session_id: raise ValueError('canonical_completion_required')
        if mission.started_at is None or now<mission.started_at or type(actual_seconds) is not int or not 0<=actual_seconds<=(now-mission.started_at).total_seconds(): raise ValueError('invalid_elapsed_time')
        return replace(mission,status='completed',revision=mission.revision+1,finished_at=now,evidence_id=evidence_id,actual_seconds=actual_seconds)
    if event=='cancel' and mission.status in {'planned','in_progress'}:
        return replace(mission,status='cancelled',revision=mission.revision+1,finished_at=now)
    raise ValueError('invalid_transition')
