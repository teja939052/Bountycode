"""Deterministic evidence rules. Only server-owned graded evidence is eligible."""
from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class State(str, Enum):
    UNKNOWN = 'unknown'
    SUPPORTING = 'supporting'
    CONFLICTING = 'conflicting'
    CONFIRMED = 'confirmed'
    NOT_SUPPORTED = 'not_supported'


@dataclass(frozen=True)
class Evidence:
    learner_id: str
    skill_id: str
    misconception_id: str
    question_id: str
    content_version: str
    outcome: str
    purpose: str
    server_graded: bool
    independent: bool
    trusted: bool
    published: bool

    def eligible(self, learner_id, skill_id, misconception_id):
        return (
            bool(self.question_id and self.content_version)
            and (self.learner_id, self.skill_id, self.misconception_id)
                == (learner_id, skill_id, misconception_id)
            and self.server_graded is True and self.independent is True
            and self.trusted is True and self.published is True
            and self.outcome in ('correct', 'supporting', 'other')
        )


def classify(learner_id: str, skill_id: str, misconception_id: str,
             observations: Iterable[Evidence]) -> State:
    unique = {}
    for item in observations:
        if item.purpose == 'diagnostic' and item.eligible(learner_id, skill_id, misconception_id):
            unique.setdefault(item.question_id, set()).add(item.outcome)
    support = sum(outcomes == {'supporting'} for outcomes in unique.values())
    contrary = any('correct' in outcomes or len(outcomes) > 1 for outcomes in unique.values())
    if support and contrary or any(len(o) > 1 for o in unique.values()):
        return State.CONFLICTING
    if support >= 2:
        return State.CONFIRMED
    if support:
        return State.SUPPORTING
    if contrary:
        return State.NOT_SUPPORTED
    return State.UNKNOWN


def can_resolve(learner_id: str, skill_id: str, misconception_id: str,
                diagnosis: State, diagnostic_ids: set, previously_exposed_ids: set,
                retest: Evidence, *, repair_completed: bool) -> bool:
    return (
        diagnosis == State.CONFIRMED and repair_completed is True
        and retest.eligible(learner_id, skill_id, misconception_id)
        and retest.purpose == 'transfer' and retest.outcome == 'correct'
        and retest.question_id not in diagnostic_ids
        and retest.question_id not in previously_exposed_ids
    )


def next_action(state: State, *, resolved: bool = False) -> str:
    if resolved and state == State.CONFIRMED:
        return 'schedule_retention'
    return {
        State.UNKNOWN: 'collect_discriminating_evidence',
        State.SUPPORTING: 'assign_second_diagnostic',
        State.CONFLICTING: 'assign_disambiguating_diagnostic',
        State.CONFIRMED: 'targeted_repair',
        State.NOT_SUPPORTED: 'continue_skill_assessment',
    }[state]
