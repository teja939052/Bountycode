"""Advisory instructional policy, never authoritative grading or writes."""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TutorState:
    knowledge_observations: int
    recent_independent_correct: int
    recent_independent_incorrect: int
    guided_success: bool
    prerequisite_gap: bool
    due_review: bool
    diagnostic_candidate: str | None = None
    diagnostic_calibrated: bool = False

    def __post_init__(self):
        counts=(self.knowledge_observations,self.recent_independent_correct,self.recent_independent_incorrect)
        if any(type(v) is not int or v<0 for v in counts) or sum(counts[1:])>counts[0]:
            raise ValueError("invalid evidence counts")
        if any(type(v) is not bool for v in (self.guided_success,self.prerequisite_gap,self.due_review,self.diagnostic_calibrated)):
            raise ValueError("invalid evidence flags")


def next_intervention(state, available):
    """Return only an available action. No implied completion or learner diagnosis."""
    available=set(available)
    if state.prerequisite_gap:
        order=("prerequisite_repair","worked_example","diagnostic_probe")
        reason="prerequisite_evidence_missing"
    elif state.recent_independent_incorrect>=2:
        order=("targeted_repair","contrast","worked_example") if state.diagnostic_calibrated and state.diagnostic_candidate else ("diagnostic_probe","contrast","worked_example")
        reason="repeated_independent_errors"
    elif state.due_review:
        order=("delayed_retrieval","independent_check")
        reason="recorded_review_due"
    elif state.knowledge_observations==0 and not state.guided_success:
        order=("worked_example","predict_trace","guided_experiment")
        reason="cold_start"
    elif state.recent_independent_correct>=3 and state.recent_independent_incorrect==0:
        order=("novel_family_transfer","construct","independent_check")
        reason="recent_independent_success"
    elif state.guided_success:
        order=("scaffold_fade","construct","independent_check")
        reason="guided_success_is_not_independent_evidence"
    else:
        order=("predict_trace","guided_experiment","contrast","independent_check")
        reason="developing_skill"
    action=next((a for a in order if a in available),None)
    return {"action":action,"reason":reason if action else "no_matching_eligible_intervention",
            "mode":"advisory_unvalidated"}


@dataclass(frozen=True)
class RetestProof:
    learner: str
    mission: str
    skill: str
    discriminator: str
    item: str
    family: str
    version: str
    event: str
    at: datetime
    correct: bool
    assistance: int | None
    server_graded: bool
    released_at_encounter: bool


def evaluate_repair(*, learner, mission, skill, discriminator, reviewed_at,
                    exposed_items, exposed_families, proofs, required_families=2):
    """Proposed canonical-writer gate, NOT called to close production repairs.

    Independent discriminators must be linked to this repair, unseen before the
    intervention, and correct on distinct item families after repair review.
    """
    if required_families<2 or not learner or not mission or not skill or not discriminator or reviewed_at.utcoffset() is None:
        raise ValueError("invalid repair contract")
    families, items, events, attempted_families = set(),set(),set(),set()
    exposed_items, exposed_families = set(exposed_items),set(exposed_families)
    for p in sorted(proofs,key=lambda row:(row.at,row.event)):
        if (p.learner,p.mission,p.skill,p.discriminator)!=(learner,mission,skill,discriminator):
            continue
        if (not all((p.item,p.family,p.version,p.event)) or p.at.utcoffset() is None or p.at<=reviewed_at
                or p.server_graded is not True or p.released_at_encounter is not True
                or type(p.assistance) is not int or p.assistance!=0 or type(p.correct) is not bool):
            continue
        if p.event in events or p.item in items or p.family in attempted_families or p.item in exposed_items or p.family in exposed_families:
            continue
        events.add(p.event)
        items.add(p.item)
        attempted_families.add(p.family)
        # A new wrong independent answer invalidates the current success run.
        if not p.correct:
            families.clear()
            exposed_families.add(p.family)
        else:
            families.add(p.family)
    return {"status":"candidate_resolution" if len(families)>=required_families else "more_evidence_required",
            "distinct_correct_families":len(families),"required_families":required_families,
            "authoritative":False}
