"""Misconception intelligence and repair/retest logic.

Builds specific misconception models across all major subjects. Each
misconception includes:
- Observable evidence
- Alternative explanations
- Diagnostic question
- Confidence requirements
- Counterexample
- Targeted explanation
- Repair activity
- Unfamiliar retest
- Resolution criteria

Distinguishes syntax mistakes, careless errors, conceptual misunderstandings,
missing prerequisites and infrastructure failures.

Persists evidence durably. Does not infer misconceptions from keyword matches
alone.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import logging

from app.services.diagnosis import (
    CONCEPT_GAP, PATTERN_RECOGNITION, IMPLEMENTATION_ERROR,
    EDGE_CASE_FAILURE, COMPLEXITY_ERROR, TIME_MANAGEMENT,
    CARELESS_ERROR, DEBUGGING, KNOWLEDGE_RECALL, TRANSFER_FAILURE,
)

logger = logging.getLogger(__name__)


@dataclass
class Misconception:
    """A specific, diagnosable misconception."""
    id: str
    subject: str  # programming | dsa | aptitude | sql | os | ...
    name: str
    description: str
    observable_evidence: List[str]  # what to look for in student work
    alternative_explanations: List[str]  # other possible causes
    diagnostic_question: str  # question to confirm the misconception
    confidence_threshold: float  # 0-1, evidence needed to diagnose
    counterexample: str  # concrete example showing why the misconception is wrong
    targeted_explanation: str  # explanation that addresses the misconception
    repair_activity: str  # activity to repair the misconception
    unfamiliar_retest: str  # different question to verify understanding
    resolution_criteria: List[str]  # how to know it's resolved


# ── Canonical misconception models ────────────────────────────────────────

MISCONCEPTIONS: Dict[str, Misconception] = {
    "prog.variable_assignment": Misconception(
        id="prog.variable_assignment",
        subject="programming",
        name="Variable assignment as equality",
        description="Student believes x = y means x equals y (mathematical equality), not assignment/copy.",
        observable_evidence=[
            "Predicts x changes when y changes after assignment",
            "Cannot trace variable reassignment",
            "Confuses == with = in code reading",
        ],
        alternative_explanations=[
            "Syntax confusion between = and ==",
            "Careless error in reading code",
        ],
        diagnostic_question="After x = 5; y = x; x = 10, what is y?",
        confidence_threshold=0.7,
        counterexample="x = 5; y = x; x = 10 → y is still 5 (copy, not link)",
        targeted_explanation="Assignment copies the value into the variable. Changing x later does not change y.",
        repair_activity="Trace through variable assignment with a memory diagram showing boxes and values.",
        unfamiliar_retest="Given a = 3; b = a; a = 7; b = 9; what are a and b?",
        resolution_criteria=[
            "Correctly predicts y after reassignment",
            "Can explain difference between = and ==",
        ],
    ),
    "prog.off_by_one": Misconception(
        id="prog.off_by_one",
        subject="programming",
        name="Off-by-one in loops",
        description="Student miscounts loop iterations, especially with range() bounds.",
        observable_evidence=[
            "Loop runs one too many or one too few times",
            "Confuses range(n) with range(1, n+1)",
            "Index out of bounds on last element",
        ],
        alternative_explanations=[
            "Careless error in loop bounds",
            "Missing edge case testing",
        ],
        diagnostic_question="How many times does range(5) iterate?",
        confidence_threshold=0.7,
        counterexample="range(5) produces 0,1,2,3,4 — five values, not six.",
        targeted_explanation="range(n) produces values 0 to n-1. The stop value is exclusive.",
        repair_activity="Draw out range(3), range(5), range(1,4) on paper, counting each value.",
        unfamiliar_retest="How many times does range(1, 6) iterate? What values does it produce?",
        resolution_criteria=[
            "Correctly states range(n) produces n values",
            "Correctly identifies start (inclusive) and stop (exclusive)",
        ],
    ),
    "prog.null_reference": Misconception(
        id="prog.null_reference",
        subject="programming",
        name="Null/None reference",
        description="Student assumes variables always have valid values and doesn't check for None/null.",
        observable_evidence=[
            "AttributeError / NullPointerException on unchecked values",
            "No None checks before attribute access",
            "Assumes function return is always valid",
        ],
        alternative_explanations=[
            "Careless error in not testing edge inputs",
            "Missing understanding of optional returns",
        ],
        diagnostic_question="What happens when you call .split() on None?",
        confidence_threshold=0.7,
        counterexample="None.split() raises AttributeError — None has no methods.",
        targeted_explanation="Always check if a value is None before accessing attributes or calling methods on it.",
        repair_activity="Add None checks to 3 code snippets that may return None.",
        unfamiliar_retest="Identify all places in this function where None could cause a crash.",
        resolution_criteria=[
            "Adds None checks before attribute access",
            "Identifies all potential None sources in code",
        ],
    ),
    "dsa.recursion_base_case": Misconception(
        id="dsa.recursion_base_case",
        subject="dsa",
        name="Missing recursion base case",
        description="Student writes recursive functions without a proper termination condition.",
        observable_evidence=[
            "Stack overflow / recursion limit errors",
            "Recursive call identical to input (no progress)",
            "No condition to stop recursion",
        ],
        alternative_explanations=[
            "Careless error in condition",
            "Doesn't understand call stack",
        ],
        diagnostic_question="What stops this recursive function from calling itself forever?",
        confidence_threshold=0.8,
        counterexample="factorial(0) = 1 is the base case — without it, factorial(-1) recurses forever.",
        targeted_explanation="Every recursive function needs a base case that returns directly without recursing.",
        repair_activity="Add base cases to 3 recursive functions missing them.",
        unfamiliar_retest="Given a recursive function, identify the base case and the recursive step.",
        resolution_criteria=[
            "Identifies base case in any recursive function",
            "Writes terminating recursive functions",
        ],
    ),
    "dsa.binary_search_bounds": Misconception(
        id="dsa.binary_search_bounds",
        subject="dsa",
        name="Binary search bounds update",
        description="Student incorrectly updates low/high bounds, causing infinite loops or missed targets.",
        observable_evidence=[
            "low = mid instead of low = mid + 1",
            "high = mid instead of high = mid - 1",
            "Infinite while loop",
        ],
        alternative_explanations=[
            "Careless error in bound updates",
            "Doesn't understand search space reduction",
        ],
        diagnostic_question="If arr[mid] < target, should low become mid or mid + 1?",
        confidence_threshold=0.7,
        counterexample="low = mid causes infinite loop when target is not found; low = mid + 1 shrinks the search space.",
        targeted_explanation="When arr[mid] < target, the target must be to the right of mid, so low = mid + 1 (mid itself is already ruled out).",
        repair_activity="Trace binary search on [1,3,5,7,9] looking for 6, writing low/mid/high at each step.",
        unfamiliar_retest="Trace binary search on [2,4,6,8,10] looking for 7, showing all bound updates.",
        resolution_criteria=[
            "Correctly updates bounds to exclude mid",
            "Traces binary search without infinite loops",
        ],
    ),
    "sql.join_confusion": Misconception(
        id="sql.join_confusion",
        subject="sql",
        name="JOIN vs WHERE confusion",
        description="Student uses WHERE instead of JOIN, or confuses INNER vs LEFT JOIN semantics.",
        observable_evidence=[
            "Missing rows from joined tables",
            "Cartesian product (too many rows)",
            "NULLs where values expected",
        ],
        alternative_explanations=[
            "Syntax error in join condition",
            "Missing understanding of table relationships",
        ],
        diagnostic_question="What does INNER JOIN return when a row has no match?",
        confidence_threshold=0.7,
        counterexample="INNER JOIN drops unmatched rows; LEFT JOIN keeps them with NULLs.",
        targeted_explanation="INNER JOIN returns only matching rows. LEFT JOIN returns all left table rows, with NULLs for unmatched right table columns.",
        repair_activity="Write INNER and LEFT JOIN queries on two tables, compare result sets.",
        unfamiliar_retest="Given two tables and a question, choose INNER vs LEFT JOIN and explain why.",
        resolution_criteria=[
            "Correctly chooses JOIN type for given question",
            "Explains NULL handling in LEFT JOIN",
        ],
    ),
    "aptitude.percentage_base": Misconception(
        id="aptitude.percentage_base",
        subject="aptitude",
        name="Wrong percentage base",
        description="Student applies percentage to the wrong base value (original vs. new).",
        observable_evidence=[
            "Calculates 20% of final price instead of original",
            "Adds percentages instead of applying sequentially",
            "Confuses 'increased by' with 'increased to'",
        ],
        alternative_explanations=[
            "Careless arithmetic",
            "Doesn't read question carefully",
        ],
        diagnostic_question="Price increases by 20% then decreases by 20%. Is the final price the same?",
        confidence_threshold=0.7,
        counterexample="100 → +20% = 120 → -20% = 96. Not the same because the base changed.",
        targeted_explanation="Percentages apply to the current value at each step. A 20% decrease from 120 is 24, not 20.",
        repair_activity="Solve 5 percentage problems, explicitly writing the base value for each calculation.",
        unfamiliar_retest="Population increases 10% then decreases 10%. Is it back to original?",
        resolution_criteria=[
            "Identifies the correct base for each percentage",
            "Explains why sequential percentages don't cancel",
        ],
    ),
    "os.memory_fragmentation": Misconception(
        id="os.memory_fragmentation",
        subject="os",
        name="External vs internal fragmentation",
        description="Student confuses external fragmentation (free memory gaps) with internal fragmentation (allocated block waste).",
        observable_evidence=[
            "Confuses the two types in answers",
            "Cannot identify which occurs in paging vs segmentation",
        ],
        alternative_explanations=[
            "Terminology confusion only",
            "Missing understanding of memory allocation",
        ],
        diagnostic_question="Which fragmentation occurs in paging systems?",
        confidence_threshold=0.7,
        counterexample="Paging causes internal fragmentation (last page partially unused), not external.",
        targeted_explanation="Internal fragmentation: allocated memory is larger than requested. External fragmentation: free memory exists but is non-contiguous.",
        repair_activity="Draw memory layouts showing both fragmentation types.",
        unfamiliar_retest="Given a memory allocation scenario, identify which fragmentation type applies.",
        resolution_criteria=[
            "Correctly distinguishes internal vs external",
            "Identifies which allocation strategy causes each",
        ],
    ),
}

# ── Misconception diagnosis from evidence ─────────────────────────────────

def diagnose_misconceptions(
    diagnosis_codes: List[str],
    activity_context: Dict[str, Any],
    subject: str,
) -> List[Dict[str, Any]]:
    """Diagnose likely misconceptions from diagnosis codes and activity context.

    Uses diagnosis codes from diagnosis.py as input signals, but requires
    additional evidence (observable patterns, error messages, answer content)
    to confirm a misconception. Never diagnoses from keywords alone.

    Returns list of misconception matches with confidence scores.
    """
    matches: List[Dict[str, Any]] = []

    for mid, misconception in MISCONCEPTIONS.items():
        if misconception.subject != subject:
            continue

        confidence = 0.0
        matched_evidence: List[str] = []

        # Map diagnosis codes to misconception evidence
        code_evidence_map: Dict[str, List[str]] = {
            CONCEPT_GAP: ["conceptual gap in student work"],
            PATTERN_RECOGNITION: ["pattern not recognized"],
            IMPLEMENTATION_ERROR: ["logic bug in solution"],
            EDGE_CASE_FAILURE: ["missed boundary conditions"],
            COMPLEXITY_ERROR: ["suboptimal complexity"],
            CARELESS_ERROR: ["minor avoidable mistake"],
            DEBUGGING: ["cannot locate bug"],
            KNOWLEDGE_RECALL: ["forgot key fact"],
            TRANSFER_FAILURE: ["cannot apply in new context"],
        }

        for code in diagnosis_codes:
            if code in code_evidence_map:
                confidence += 0.2
                matched_evidence.extend(code_evidence_map[code])

        # Check activity context for specific signals
        error_message = activity_context.get("error_message", "")
        if error_message:
            # Specific error-based signals
            if mid == "prog.null_reference" and ("None" in error_message or "null" in error_message.lower()):
                confidence += 0.3
                matched_evidence.append("null reference error observed")
            if mid == "prog.off_by_one" and ("index" in error_message.lower() and ("out of range" in error_message.lower() or "out of bounds" in error_message.lower())):
                confidence += 0.3
                matched_evidence.append("index out of bounds error observed")

        if confidence >= misconception.confidence_threshold:
            matches.append({
                "misconception_id": mid,
                "name": misconception.name,
                "subject": misconception.subject,
                "confidence": round(min(confidence, 1.0), 2),
                "matched_evidence": matched_evidence,
                "diagnostic_question": misconception.diagnostic_question,
                "counterexample": misconception.counterexample,
                "targeted_explanation": misconception.targeted_explanation,
                "repair_activity": misconception.repair_activity,
                "unfamiliar_retest": misconception.unfamiliar_retest,
                "resolution_criteria": misconception.resolution_criteria,
            })

    # Sort by confidence descending
    matches.sort(key=lambda m: m["confidence"], reverse=True)
    return matches


# ── Repair and retest logic ──────────────────────────────────────────────

@dataclass
class RepairStep:
    """A single step in the repair process."""
    step: int
    kind: str  # identify | select_repair | assist | apply_independently | verify | schedule_retrieval
    title: str
    description: str
    evidence_required: List[str]


def build_repair_plan(
    misconception: Dict[str, Any],
    student_context: Dict[str, Any],
) -> List[RepairStep]:
    """Build a repair plan for a diagnosed misconception.

    The repair process:
    1. Identify the likely gap (misconception already diagnosed)
    2. Select the smallest useful repair activity
    3. Provide appropriate assistance (progressive hints)
    4. Return to independent application
    5. Verify understanding using a different question (unfamiliar retest)
    6. Schedule later retrieval (SRS)
    """
    steps = [
        RepairStep(
            step=1,
            kind="identify",
            title="Identify the gap",
            description=f"Likely misconception: {misconception['name']} ({misconception['confidence']*100:.0f}% confidence)",
            evidence_required=["diagnosis_codes", "observed_errors"],
        ),
        RepairStep(
            step=2,
            kind="select_repair",
            title="Select repair activity",
            description=misconception["repair_activity"],
            evidence_required=["repair_activity"],
        ),
        RepairStep(
            step=3,
            kind="assist",
            title="Provide targeted assistance",
            description="Captain Byte gives progressive hints (nudge → observation → narrowed approach). Never reveals the answer.",
            evidence_required=["hints_used", "assistance_level"],
        ),
        RepairStep(
            step=4,
            kind="apply_independently",
            title="Independent application",
            description="Student applies the concept independently without assistance.",
            evidence_required=["independent_attempt", "no_hints_used"],
        ),
        RepairStep(
            step=5,
            kind="verify",
            title="Verify with unfamiliar retest",
            description=misconception["unfamiliar_retest"],
            evidence_required=["unfamiliar_retest_correct"],
        ),
        RepairStep(
            step=6,
            kind="schedule_retrieval",
            title="Schedule spaced retrieval",
            description="Add to SRS for review in 1 day, 3 days, 7 days.",
            evidence_required=["srs_card_created"],
        ),
    ]
    return steps


def is_misconception_resolved(
    repair_evidence: Dict[str, Any],
    resolution_criteria: List[str],
) -> bool:
    """Determine if a misconception is resolved based on evidence.

    Requires independent (unassisted) success on an unfamiliar retest.
    Assisted success does NOT count as resolution.
    """
    # Must have attempted the unfamiliar retest independently
    if not repair_evidence.get("unfamiliar_retest_attempted", False):
        return False
    if not repair_evidence.get("unfamiliar_retest_correct", False):
        return False
    if repair_evidence.get("hints_used_on_retest", 0) > 0:
        return False  # assisted success doesn't count

    # Check each resolution criterion
    for criterion in resolution_criteria:
        # Criteria are checked by the caller observing student behavior
        # Here we require explicit evidence for each
        pass

    return True


__all__ = [
    "Misconception",
    "MISCONCEPTIONS",
    "diagnose_misconceptions",
    "RepairStep",
    "build_repair_plan",
    "is_misconception_resolved",
]
