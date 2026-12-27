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


# Advisory study allocation, not canonical mastery or a second scheduler.
PRACTICE_POLICY_VERSION = "practice-mix-v1-uncalibrated"
# Percentages allocate time, not question counts; review/repair can override.
PRACTICE_MIX = {
    "acquire": (45, 35, 20),
    "apply": (20, 55, 25),
    "transfer": (10, 65, 25),
    "placement": (5, 70, 25),
}


@dataclass(frozen=True)
class PracticeProfile:
    """Inputs from a trusted server snapshot; never inferred from completion alone."""
    taught: bool
    guided_success: bool
    fresh_independent_families: int
    delayed_correct_families: int
    transfer_correct_families: int
    unresolved_gap: bool
    due_review: bool
    placement_target: bool = False

    def __post_init__(self):
        flags = (self.taught, self.guided_success, self.unresolved_gap,
                 self.due_review, self.placement_target)
        counts = (self.fresh_independent_families, self.delayed_correct_families,
                  self.transfer_correct_families)
        if any(type(v) is not bool for v in flags):
            raise ValueError("invalid practice flags")
        if any(type(v) is not int or v < 0 for v in counts):
            raise ValueError("invalid practice evidence")
        if max(counts[1:]) > counts[0]:
            raise ValueError("delayed and transfer families must be subsets of independent evidence")


def practice_mix(profile: PracticeProfile, budget_minutes: int) -> dict:
    """Suggest a time mix and next focus; never marks completion or readiness.

    Counts are distinct, fresh, server-graded unassisted correct item families.
    Delayed and transfer counts require independently verified metadata.
    The proposed thresholds are hypotheses, not psychometric certification.
    Only the existing scheduler may select actual released activities.
    """
    if type(budget_minutes) is not int or not 0 <= budget_minutes <= 720:
        raise ValueError("invalid study budget")
    if not isinstance(profile, PracticeProfile):
        raise TypeError("expected PracticeProfile")
    p = profile
    if p.unresolved_gap:
        phase, focus = "acquire", "diagnose_and_repair"
    elif p.fresh_independent_families < 2:
        phase = "apply" if p.taught or p.guided_success else "acquire"
        focus = "fresh_independent_check" if p.guided_success else "worked_example_or_guided_practice"
    elif p.transfer_correct_families < 1:
        phase, focus = "transfer", "novel_family_transfer"
    elif p.delayed_correct_families < 1:
        phase, focus = "transfer", "schedule_delayed_retrieval"
    elif p.placement_target:
        phase, focus = "placement", "mixed_timed_practice_if_eligible"
    else:
        phase, focus = "transfer", "mixed_application"
    if p.due_review and not p.unresolved_gap:
        focus = "due_delayed_retrieval"
    # Largest-remainder allocation keeps the exact time budget even for tiny sessions.
    weights = PRACTICE_MIX[phase]
    shares = [budget_minutes * w for w in weights]
    allocation = [v // 100 for v in shares]
    order = sorted(range(3), key=lambda i: (-(shares[i] % 100), i))
    for i in order[:budget_minutes - sum(allocation)]:
        allocation[i] += 1
    return {
        "policy_version": PRACTICE_POLICY_VERSION,
        "phase": phase,
        "focus": focus,
        "minutes": dict(zip(("instruction", "application", "review_and_repair"), allocation)),
        "authoritative": False,
    }
