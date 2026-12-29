"""Deterministic conceptual visual experiences for questions without a trace.

This adapter is the second lane of the question visual system.  The first lane
(`question_visual_binding`) is an execution-backed trace for a released,
visible input.  This lane is deliberately different: it gives a learner a
bounded, concept-specific learning model when the question has no safe input
to execute.  It never claims to have run the question and never exposes an
answer, expected output, hidden test, or solution.

The conceptual lane reuses the existing Learning Studio model registry as its
source of canonical teaching families.  Its steps are static instructional
states, not fabricated execution frames.
"""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from typing import Any, Mapping


_SECRET_KEYS = frozenset(
    {
        "answer",
        "answer_key",
        "answers",
        "correct_answer",
        "correct_index",
        "correct_option",
        "expected",
        "expected_answer",
        "expected_output",
        "output",
        "solution",
        "reference_solution",
        "hidden",
        "hidden_input",
        "hidden_inputs",
        "hidden_tests",
        "hidden_test_cases",
        "private",
        "private_tests",
        "private_test_cases",
        "test_cases",
        "testcases",
    }
)


_SECRET_KEY_PARTS = (
    "answer",
    "correct",
    "expected",
    "hidden",
    "private",
    "solution",
    "test_case",
    "testcase",
    "output",
)


def _interaction_spec(
    family: str,
    controls: tuple[str, ...],
    manipulable: tuple[str, ...],
    semantics: str,
    prompts: tuple[str, ...],
) -> dict[str, Any]:
    """Build immutable-in-practice metadata for one conceptual family.

    These controls describe safe teaching affordances only.  They do not
    authorize code execution, answer checking, test-case access, or mutation
    of the released question.
    """

    return {
        "family": family,
        "safe_controls": list(controls),
        "manipulable": list(manipulable),
        "playback": {
            "mode": "manual",
            "step_unit": "conceptual_state",
            "semantics": semantics,
            "loop": False,
            "reversible": True,
            "runtime_execution": False,
        },
        "checkpoint_prompts": [
            {"step": index, "prompt": prompt}
            for index, prompt in enumerate(prompts, start=1)
        ],
        "evidence_boundary": "conceptual_only",
    }


# The registry is keyed by the interaction family, not by question data.  A
# family can therefore be reused by many questions without becoming a second
# question bank or a second runtime engine.
_INTERACTION_METADATA: dict[str, dict[str, Any]] = {
    "dsa.invariant": _interaction_spec(
        "dsa.invariant",
        ("previous", "next", "replay", "reset", "focus_invariant"),
        ("candidate_region", "loop_invariant", "algorithm_move", "complexity_note"),
        "Advance one authored conceptual state at a time; changing a focus item changes the explanation only and never executes an algorithm.",
        (
            "What must remain true before this algorithmic move is safe?",
            "Which part of the state changed, and which part must remain unchanged?",
            "What progress and boundary condition would you check next?",
        ),
    ),
    "dsa.two_pointers": _interaction_spec(
        "dsa.two_pointers",
        ("previous", "next", "replay", "reset", "move_left_boundary", "move_right_boundary"),
        ("left_boundary", "right_boundary", "active_interval", "comparison_relation"),
        "Step through one boundary decision at a time; moving a conceptual boundary updates the invariant explanation, not a runtime array or answer.",
        (
            "What does the interval between the two boundaries still represent?",
            "Which boundary can move without discarding a possible match, and why?",
            "How do you know the remaining interval is complete when the pointers meet?",
        ),
    ),
    "dsa.sequence": _interaction_spec(
        "dsa.sequence",
        ("previous", "next", "replay", "reset", "adjust_boundary"),
        ("scan_boundary", "candidate_segment", "ordering_relation", "progress_measure"),
        "Replay and inspect the authored scan states; boundary adjustments are conceptual what-if controls and do not recalculate hidden data.",
        (
            "What region has already been proved or ruled out?",
            "What invariant justifies the next boundary or candidate change?",
            "What edge case would falsify this scan strategy?",
        ),
    ),
    "aptitude.formula": _interaction_spec(
        "aptitude.formula",
        ("previous", "next", "replay", "reset", "toggle_units", "focus_relation"),
        ("known_quantity", "unknown_quantity", "unit_label", "governing_relation"),
        "Move through the authored quantity map and relation choices; controls expose reasoning structure without calculating or revealing a response.",
        (
            "Which quantities are known, unknown, and measured in which units?",
            "Why is this relation the smallest one that fits the stated quantities?",
            "What scale or boundary check would catch a mistaken base or unit?",
        ),
    ),
    "aptitude.percentages": _interaction_spec(
        "aptitude.percentages",
        ("previous", "next", "replay", "reset", "adjust_base", "adjust_rate", "toggle_order"),
        ("original_base", "percentage_rate", "operation_order", "unit_label"),
        "Step through base, rate, and transformation states; changing a displayed parameter is a conceptual prompt and never computes a hidden result.",
        (
            "What is the original base for this percentage?",
            "Did the rate change the intended quantity, direction, and unit?",
            "How would reversing the operations change the sanity check?",
        ),
    ),
    "aptitude.ratio": _interaction_spec(
        "aptitude.ratio",
        ("previous", "next", "replay", "reset", "adjust_scale", "swap_terms"),
        ("ratio_parts", "common_multiplier", "allocation_order", "total_check"),
        "Replay each ratio-part state and inspect the common multiplier; swapping terms is a conceptual comparison, not a solved variant.",
        (
            "What does one part represent in the stated ratio?",
            "Which visible quantity determines the common multiplier?",
            "Do the allocated parts preserve both the total and the original ratio?",
        ),
    ),
    "aptitude.work": _interaction_spec(
        "aptitude.work",
        ("previous", "next", "replay", "reset", "toggle_rate_direction"),
        ("individual_rate", "combined_rate", "remaining_work", "time_unit"),
        "Advance one rate or timeline state at a time; rate-direction toggles only compare authored cases and do not solve the question.",
        (
            "What is each worker or pipe's rate per unit time?",
            "Which rates may be combined under the stated direction of work?",
            "What remaining-work boundary proves the timeline is complete?",
        ),
    ),
    "aptitude.speed": _interaction_spec(
        "aptitude.speed",
        ("previous", "next", "replay", "reset", "toggle_direction", "toggle_units"),
        ("distance", "speed", "time", "travel_direction", "unit_map"),
        "Replay the visible travel legs and inspect units or direction; no route or numeric output is inferred for an unseen case.",
        (
            "Are distance, speed, and time expressed in compatible units?",
            "Should this leg add or subtract speed, or remain separate?",
            "Does the total distance-time relation still hold at the journey boundary?",
        ),
    ),
    "aptitude.probability": _interaction_spec(
        "aptitude.probability",
        ("previous", "next", "replay", "reset", "toggle_case_type"),
        ("sample_space", "favorable_cases", "conditioning", "independence_assumption"),
        "Step through the authored outcome-space model; case-type controls compare reasoning frames without exposing a favorable count or answer.",
        (
            "What outcomes belong to the complete sample space?",
            "Are favorable cases ordered, unordered, conditional, or independent?",
            "Is the resulting probability bounded by zero and one?",
        ),
    ),
    "aptitude.sequence": _interaction_spec(
        "aptitude.sequence",
        ("previous", "next", "replay", "reset", "toggle_difference_view"),
        ("term_index", "adjacent_change", "candidate_rule", "boundary_term"),
        "Replay authored term comparisons and switch between difference or ratio views without generating a next term.",
        (
            "What index and relation are visible for each adjacent term?",
            "Does one simple rule explain every visible transition?",
            "Which boundary term would expose an overfit pattern?",
        ),
    ),
    "sql.relational": _interaction_spec(
        "sql.relational",
        ("previous", "next", "replay", "reset", "inspect_schema", "focus_row_set"),
        ("relation_schema", "row_set", "predicate", "projected_columns"),
        "Step through authored relational states in semantic order; row-set focus changes the explanation only and never runs a query.",
        (
            "Which relations, keys, and columns are visible before the operation?",
            "Which rows survive the stated predicate without inventing values?",
            "Does the projected relation preserve the requested columns and boundaries?",
        ),
    ),
    "sql.join": _interaction_spec(
        "sql.join",
        ("previous", "next", "replay", "reset", "inspect_match", "toggle_unmatched_rows"),
        ("join_type", "join_key", "visible_row_pair", "cardinality_effect"),
        "Advance through authored join matches and cardinality states; join toggles are safe comparisons and never execute SQL or reveal result rows.",
        (
            "Which columns are the stated join keys?",
            "Is this row preserved, multiplied, or dropped under the join type?",
            "What cardinality check should be made before projection?",
        ),
    ),
    "sql.aggregate": _interaction_spec(
        "sql.aggregate",
        ("previous", "next", "replay", "reset", "inspect_group", "toggle_having"),
        ("row_predicate", "group_key", "aggregate_state", "group_filter"),
        "Replay filtering, grouping, aggregation, and group-filter states in authored SQL order; controls do not evaluate the query.",
        (
            "Which row predicate applies before grouping?",
            "Which rows belong to each group without mixing groups?",
            "Does the group-level filter apply before projection and ordering?",
        ),
    ),
    "sql.window": _interaction_spec(
        "sql.window",
        ("previous", "next", "replay", "reset", "inspect_partition", "toggle_frame"),
        ("partition_key", "window_order", "frame_bounds", "row_identity"),
        "Move one authored partition or frame state at a time; frame controls are explanatory and never materialize a result value.",
        (
            "Which rows share this partition while keeping their identities?",
            "What order and tie behavior define the current frame?",
            "Does the frame stay within the intended boundary for the current row?",
        ),
    ),
    "sql.query": _interaction_spec(
        "sql.query",
        ("previous", "next", "replay", "reset", "inspect_clause_order"),
        ("schema", "row_predicate", "query_operation", "projected_columns"),
        "Replay the authored clause-order storyboard; inspecting a clause does not execute SQL or expose a returned relation.",
        (
            "What schema and requested columns are visible?",
            "Which operation applies to the surviving row set next?",
            "What tie, empty-set, or projection boundary must be checked?",
        ),
    ),
    "os.timeline": _interaction_spec(
        "os.timeline",
        ("previous", "next", "replay", "reset", "advance_clock", "select_policy"),
        ("ready_queue", "active_process", "time_quantum", "system_event"),
        "Advance one authored scheduler or system event at a time; policy and clock controls compare conceptual states and never run a scheduler.",
        (
            "What processes, pages, or resources are ready at this time?",
            "Which policy rule selects the next event or process?",
            "Which waiting, fault, or utilization measure is valid only after the timeline ends?",
        ),
    ),
    "networking.packet_flow": _interaction_spec(
        "networking.packet_flow",
        ("previous", "next", "replay", "reset", "inspect_layer", "advance_hop", "toggle_acknowledgement"),
        ("payload_boundary", "protocol_layer", "route_hop", "transmission_timing"),
        "Advance one authored layer, hop, or timing state at a time; hop and acknowledgement controls do not perform network I/O or infer an unobserved route.",
        (
            "Which bytes are payload and which are protocol overhead at this layer?",
            "What addressing or sequencing information is preserved across this hop?",
            "Which delay belongs to transmission, propagation, acknowledgement, or retry?",
        ),
    ),
    "verbal.evidence": _interaction_spec(
        "verbal.evidence",
        ("previous", "next", "replay", "reset", "focus_evidence", "toggle_qualifier"),
        ("claim", "sentence_evidence", "qualifier", "option_filter"),
        "Replay the authored evidence ladder and toggle visible qualifiers; controls change attention, not the selected answer or rubric outcome.",
        (
            "What exactly is the claim asking: agreement, meaning, inference, or support?",
            "Which explicit word, clause, or qualifier controls the interpretation?",
            "What information would an option add, reverse, or ignore?",
        ),
    ),
    "verbal.vocabulary": _interaction_spec(
        "verbal.vocabulary",
        ("previous", "next", "replay", "reset", "focus_context", "toggle_tone"),
        ("sentence_context", "grammatical_role", "semantic_direction", "register"),
        "Step through context and meaning evidence; tone or context toggles are safe prompts and do not reveal the correct word.",
        (
            "What grammatical role and tone does the sentence give the target word?",
            "Can the target meaning be restated without using an option?",
            "Which option changes polarity, register, or context?",
        ),
    ),
    "verbal.grammar": _interaction_spec(
        "verbal.grammar",
        ("previous", "next", "replay", "reset", "focus_dependency", "toggle_clause"),
        ("subject", "verb", "modifier", "clause_dependency"),
        "Replay the authored grammar dependency path and focus one clause at a time; no correction is revealed or applied automatically.",
        (
            "Which subject, verb, modifier, and clause boundary control the sentence?",
            "What dependency carries agreement or tense across the clause?",
            "Can the complete sentence be read precisely after the proposed change?",
        ),
    ),
    "verbal.comprehension": _interaction_spec(
        "verbal.comprehension",
        ("previous", "next", "replay", "reset", "focus_passage", "toggle_inference"),
        ("evidence_location", "supported_claim", "inference_link", "outside_knowledge_check"),
        "Move through passage evidence and inference states; toggling a claim never adds text or discloses a correct option.",
        (
            "Where in the visible passage is the claim addressed?",
            "What is directly supported, and what would require an unstated assumption?",
            "Which option overstates, reverses, or imports information?",
        ),
    ),
    "reasoning.constraints": _interaction_spec(
        "reasoning.constraints",
        ("previous", "next", "replay", "reset", "branch_case", "focus_constraint"),
        ("constraint", "position_or_set", "candidate_branch", "contradiction_marker"),
        "Replay authored constraint propagation and branch states; branching is a learner what-if and never asserts which option is correct.",
        (
            "Which statement becomes a constraint rather than an intuition?",
            "What is forced, impossible, or still unresolved after propagation?",
            "What recorded clue would eliminate this branch?",
        ),
    ),
    "dbms.transactions": _interaction_spec(
        "dbms.transactions",
        ("previous", "next", "replay", "reset", "inspect_visibility", "toggle_lock"),
        ("transaction_boundary", "operation_order", "isolation_rule", "lock_or_version"),
        "Advance the authored transaction timeline one operation at a time; visibility and lock toggles explain rules without reading a database.",
        (
            "Where does each transaction begin its visible read or write boundary?",
            "Which operation order and isolation rule determine visibility here?",
            "What commit, rollback, or consistency property must be checked last?",
        ),
    ),
    "pseudocode.state": _interaction_spec(
        "pseudocode.state",
        ("previous", "next", "replay", "reset", "inspect_guard", "focus_variable"),
        ("variable_state", "guard", "loop_progress", "termination_condition"),
        "Step through authored state transitions and guards; focusing a variable never runs the pseudocode or predicts its output.",
        (
            "Which variables can this statement change?",
            "What is the guard value before this branch or iteration?",
            "What progress proves termination instead of a repeated state?",
        ),
    ),
    "computational_thinking.logic": _interaction_spec(
        "computational_thinking.logic",
        ("previous", "next", "replay", "reset", "toggle_operator", "inspect_predicate"),
        ("atomic_predicate", "logical_operator", "branch", "boundary_fact"),
        "Replay authored predicate and branch states; operator toggles compare logic frames without evaluating a hidden case.",
        (
            "Which visible fact supports each atomic predicate?",
            "What precedence and operator combine those predicates?",
            "Which smallest boundary change could flip the decision?",
        ),
    ),
    "behavioral.star": _interaction_spec(
        "behavioral.star",
        ("previous", "next", "replay", "reset", "focus_evidence", "toggle_tradeoff"),
        ("situation", "task", "action", "observable_result"),
        "Replay the authored response arc and focus one evidence component at a time; controls do not score, rewrite, or reveal a response.",
        (
            "What concrete situation and stakes establish the context?",
            "Which responsibility and action belonged to the speaker?",
            "What observable result or learning closes the evidence arc?",
        ),
    ),
    "interview.rubric": _interaction_spec(
        "interview.rubric",
        ("previous", "next", "replay", "reset", "focus_competency", "toggle_tradeoff"),
        ("competency", "assumption", "decision", "validation_check"),
        "Move through authored rubric lenses and validation prompts; controls organize reflection and never produce an interview score.",
        (
            "What competency and task should be framed before the approach?",
            "Which assumption, decision, or trade-off needs evidence?",
            "What limitation or next check would validate the approach?",
        ),
    ),
    "coding.decomposition": _interaction_spec(
        "coding.decomposition",
        ("previous", "next", "replay", "reset", "focus_contract", "toggle_edge_case"),
        ("input_contract", "state_model", "edge_case", "verification_plan"),
        "Replay the authored problem-decomposition states; edge-case toggles are planning prompts and never compile or judge code.",
        (
            "What input, output, constraints, and interface form the contract?",
            "Which smallest state preserves the information needed next?",
            "Which independent check covers output shape, complexity, and boundaries?",
        ),
    ),
    "cs_fundamentals.systems": _interaction_spec(
        "cs_fundamentals.systems",
        ("previous", "next", "replay", "reset", "focus_component", "toggle_constraint"),
        ("component_state", "system_transition", "governing_constraint", "observable_evidence"),
        "Advance authored system transitions and constraints; component focus is explanatory and never observes a live system or private state.",
        (
            "Which component owns each piece of state before the interaction?",
            "What operation, schedule, or message changes the system state?",
            "Which observable behavior would distinguish the competing explanations?",
        ),
    ),
}


_DOMAIN_INTERACTION_FAMILIES = {
    "aptitude": "aptitude.formula",
    "reasoning": "reasoning.constraints",
    "sql": "sql.relational",
    "dbms": "dbms.transactions",
    "os": "os.timeline",
    "networking": "networking.packet_flow",
    "verbal": "verbal.evidence",
    "behavioral": "behavioral.star",
    "interview": "interview.rubric",
    "pseudocode": "pseudocode.state",
    "computational_thinking": "computational_thinking.logic",
    "dsa": "dsa.invariant",
    "coding": "coding.decomposition",
    "cs_fundamentals": "cs_fundamentals.systems",
}


def _interaction_family(concept: Mapping[str, Any]) -> str:
    """Resolve a stable interaction family from the existing concept model."""

    lesson = _text(concept.get("lesson"))
    direct = {
        "dsa.two_pointers": "dsa.two_pointers",
        "dsa.sliding_window": "dsa.sequence",
        "dsa.binary_search": "dsa.sequence",
        "aptitude.percentages": "aptitude.percentages",
        "aptitude.ratios": "aptitude.ratio",
        "aptitude.time_work": "aptitude.work",
        "aptitude.speed_distance": "aptitude.speed",
        "aptitude.probability": "aptitude.probability",
        "aptitude.series": "aptitude.sequence",
        "sql.joins": "sql.join",
        "sql.aggregation": "sql.aggregate",
        "sql.window_functions": "sql.window",
        "sql.query_semantics": "sql.query",
        "os.state_transitions": "os.timeline",
        "networking.state_transitions": "networking.packet_flow",
        "verbal.vocabulary": "verbal.vocabulary",
        "verbal.grammar": "verbal.grammar",
        "verbal.comprehension": "verbal.comprehension",
    }
    if lesson in direct:
        return direct[lesson]
    domain = _text(concept.get("domain"))
    return _DOMAIN_INTERACTION_FAMILIES.get(domain, "dsa.invariant")


def _interaction_metadata(concept: Mapping[str, Any]) -> dict[str, Any]:
    family = _interaction_family(concept)
    return deepcopy(_INTERACTION_METADATA[family])


_CONCEPTS: dict[str, dict[str, Any]] = {
    "aptitude": {
        "experience_id": "aptitude.formula_ladder",
        "title": "Formula ladder",
        "objective": "Translate the wording into quantities, choose the governing relation, then check units and bounds.",
        "family": "ratio",
        "lesson": "aptitude.formula_ladder",
        "steps": (
            ("parse", "Separate the known quantities, the unknown, and the unit attached to each quantity.", "quantity map"),
            ("choose", "Place the quantities on the smallest applicable formula rung; do not combine rates, totals, or percentages prematurely.", "formula selection"),
            ("compute", "Carry the relation one rung at a time and keep the original base visible while transforming it.", "ordered calculation"),
            ("check", "Check scale, unit, and boundary cases before committing to an option or numeric response.", "sanity check"),
        ),
    },
    "reasoning": {
        "experience_id": "reasoning.constraint_map",
        "title": "Constraint map",
        "objective": "Turn each statement into a constraint, propagate what is forced, and test alternatives against every constraint.",
        "family": "syllogism",
        "lesson": "reasoning.constraint_map",
        "steps": (
            ("extract", "Write each clue as a relation, ordering rule, set membership, or exclusion instead of relying on intuition.", "clue ledger"),
            ("propagate", "Apply the strongest constraint first and mark which positions, members, or directions become impossible.", "constraint propagation"),
            ("branch", "When two possibilities remain, branch explicitly and discard a branch only when it violates a recorded clue.", "controlled branching"),
            ("verify", "Re-read every clue against the surviving model; a plausible arrangement is not enough without full consistency.", "global consistency"),
        ),
    },
    "sql": {
        "experience_id": "sql.relational_operation",
        "title": "Relational operation map",
        "objective": "Follow rows through selection, join, grouping, and projection while preserving cardinality and NULL semantics.",
        "family": "sql_join",
        "lesson": "sql.relational_operation",
        "steps": (
            ("relations", "Identify the input relations, their keys, and the columns that can match; keep each relation as its own row set.", "relation schema"),
            ("select", "Apply row predicates before aggregation and projection; record which rows survive without inventing values.", "selection"),
            ("combine", "For a join, match keys and account for one-to-many multiplication or unmatched-row preservation.", "join cardinality"),
            ("aggregate", "Group only after the row set is correct, then apply HAVING and projection in their semantic order.", "group and project"),
        ),
    },
    "dbms": {
        "experience_id": "dbms.transaction_timeline",
        "title": "Transaction timeline",
        "objective": "Trace transaction boundaries, visibility, locks, and commit/rollback effects without guessing a database result.",
        "family": "db_keys",
        "lesson": "dbms.transaction_timeline",
        "steps": (
            ("begin", "Place each transaction on a timeline and mark its first read or write boundary.", "transaction start"),
            ("interleave", "Order overlapping operations exactly as stated; do not reorder them because a final state seems convenient.", "operation interleaving"),
            ("isolate", "Apply the named isolation rule to decide which versions or locks are visible at each read.", "visibility and locks"),
            ("finish", "Mark commit or rollback explicitly, then check whether the schedule satisfies the required consistency property.", "commit boundary"),
        ),
    },
    "os": {
        "experience_id": "os.scheduler_timeline",
        "title": "Scheduler timeline",
        "objective": "Move processes through ready, running, blocked, and completed states under the named scheduling policy.",
        "family": "os_rr",
        "lesson": "os.scheduler_timeline",
        "steps": (
            ("ready", "Place arrivals in the ready queue in stated order and record the initial CPU state.", "ready queue"),
            ("dispatch", "Apply the policy to choose the next process; distinguish a preemption from a normal completion.", "dispatch rule"),
            ("slice", "Advance the clock by the actual burst or quantum and update remaining work before choosing again.", "time slice"),
            ("measure", "Read waiting, turnaround, or response time only after the full timeline is complete.", "schedule metrics"),
        ),
    },
    "networking": {
        "experience_id": "networking.packet_flow",
        "title": "Packet flow",
        "objective": "Follow an application payload through segmentation, transmission, propagation, routing, and acknowledgement.",
        "family": "cn_latency",
        "lesson": "networking.packet_flow",
        "steps": (
            ("payload", "Start with the application payload and separate useful data from protocol overhead or a maximum payload limit.", "payload boundary"),
            ("segment", "Split the payload into bounded units and label the sequence information needed for reassembly.", "segmentation"),
            ("transmit", "Separate serialization time from propagation time and keep the link rate in the correct unit.", "wire time"),
            ("deliver", "Follow routing, delivery, and acknowledgement as distinct events; do not collapse them into one invented trace.", "delivery path"),
        ),
    },
    "verbal": {
        "experience_id": "verbal.evidence_ladder",
        "title": "Evidence ladder",
        "objective": "Move from the claim to the grammatical or verbal evidence that supports one unambiguous interpretation.",
        "family": "verbal_agreement",
        "lesson": "verbal.evidence_ladder",
        "steps": (
            ("claim", "Restate what the question is asking: agreement, meaning, inference, or the strongest supported statement.", "claim"),
            ("evidence", "Underline the subject, modifier, qualifier, or explicit sentence evidence that controls the decision.", "evidence"),
            ("eliminate", "Reject choices that add information, ignore a qualifier, or rely only on the nearest word.", "option filter"),
            ("read", "Read the selected construction or inference back in context and check that it remains precise.", "context check"),
        ),
    },
    "behavioral": {
        "experience_id": "behavioral.star_framework",
        "title": "STAR evidence arc",
        "objective": "Build a concise, evidence-backed response that shows judgment, action, and measurable result.",
        "family": None,
        "lesson": "behavioral.star_framework",
        "steps": (
            ("situation", "Set the context and stakes in one or two concrete sentences; avoid a biography or a hypothetical claim.", "situation"),
            ("task", "Name the responsibility, constraint, or decision that belonged to you.", "task"),
            ("action", "Describe the specific choices you made, including trade-offs and how you collaborated.", "action"),
            ("result", "Close with an observable outcome and what you learned or would repeat in a similar situation.", "result"),
        ),
    },
    "interview": {
        "experience_id": "interview.rubric_lens",
        "title": "Interview rubric lens",
        "objective": "Turn an open response into observable evidence across structure, correctness, communication, and trade-offs.",
        "family": None,
        "lesson": "interview.rubric_lens",
        "steps": (
            ("frame", "Identify the competency and restate the task before presenting an approach.", "problem framing"),
            ("reason", "Make assumptions, decisions, and trade-offs explicit so another person can follow the reasoning.", "reasoning"),
            ("evidence", "Use a concrete example, test, or measurable outcome instead of an unsupported assertion.", "evidence"),
            ("reflect", "Name a limitation, alternative, or next check; strong answers show how they would be validated.", "reflection"),
        ),
    },
    "pseudocode": {
        "experience_id": "pseudocode.state_machine",
        "title": "Pseudocode state machine",
        "objective": "Trace state, guards, loop progress, and termination without skipping a branch or iteration.",
        "family": "pseudo_nested",
        "lesson": "pseudocode.state_machine",
        "steps": (
            ("state", "List the initial variables and mark which statement can change each one.", "initial state"),
            ("guard", "Evaluate the current condition before entering a branch or loop body; record the chosen transition.", "guard"),
            ("transition", "Apply one statement or one loop body, then write the new state before continuing.", "state transition"),
            ("halt", "Check progress toward termination and distinguish a final state from a repeated state.", "termination"),
        ),
    },
    "computational_thinking": {
        "experience_id": "computational_thinking.decision_flow",
        "title": "Decision flow",
        "objective": "Decompose a decision into predicates, combine them with the correct logic, and test boundary cases.",
        "family": "boolean_logic",
        "lesson": "computational_thinking.decision_flow",
        "steps": (
            ("decompose", "Split the statement into atomic predicates and label the truth value of each from the visible facts.", "predicates"),
            ("combine", "Apply AND, OR, NOT, or XOR in precedence order; do not replace one operator with another by intuition.", "logic gate"),
            ("branch", "Follow the branch selected by the combined predicate and note any short-circuit boundary.", "decision branch"),
            ("test", "Try the smallest boundary change that could flip the decision and verify which predicate changed.", "boundary test"),
        ),
    },
    "dsa": {
        "experience_id": "dsa.invariant_walkthrough",
        "title": "Invariant walkthrough",
        "objective": "Make the data structure state and loop invariant visible before choosing an algorithmic move.",
        "family": "binary",
        "lesson": "dsa.invariant_walkthrough",
        "steps": (
            ("state", "Name the active data structure, the candidate region, and the information already known to be correct.", "working state"),
            ("invariant", "State what remains true before and after one operation; that invariant is the reason the move is safe.", "loop invariant"),
            ("move", "Apply one bounded operation and update only the state that the operation can change.", "algorithm move"),
            ("bound", "Check progress, termination, and complexity against the size of the original problem.", "proof and cost"),
        ),
    },
    "coding": {
        "experience_id": "coding.problem_decomposition",
        "title": "Problem decomposition",
        "objective": "Move from contract to state transitions, edge cases, and a verifiable implementation plan.",
        "family": "binary",
        "lesson": "coding.problem_decomposition",
        "steps": (
            ("contract", "Underline input shape, output shape, constraints, and the required function or standard-I/O boundary.", "contract"),
            ("model", "Choose the smallest state representation that preserves the information needed for the next decision.", "state model"),
            ("cases", "Walk through the empty, minimum, maximum, duplicate, and adversarial cases named or implied by the contract.", "edge cases"),
            ("verify", "Plan visible tests and an independent check for output shape, complexity, and boundary behavior.", "verification plan"),
        ),
    },
    "cs_fundamentals": {
        "experience_id": "cs_fundamentals.systems_model",
        "title": "Systems model",
        "objective": "Connect the named system concept to state, transitions, constraints, and observable consequences.",
        "family": "db_keys",
        "lesson": "cs_fundamentals.systems_model",
        "steps": (
            ("components", "Name the components and the state each component owns before following an interaction.", "system state"),
            ("transition", "Place the operation, schedule, or message on a timeline and identify what changes.", "transition"),
            ("constraint", "Apply the governing invariant such as isolation, capacity, ordering, or addressability.", "system constraint"),
            ("observe", "State which observable behavior would distinguish the competing explanations.", "observable evidence"),
        ),
    },
}


def _specialized_model(
    experience_id: str,
    title: str,
    objective: str,
    lesson: str,
    steps: tuple[tuple[str, str, str], ...],
    *,
    family: str | None = None,
) -> dict[str, Any]:
    """Create a bounded storyboard model without copying answer state."""

    return {
        "experience_id": experience_id,
        "title": title,
        "objective": objective,
        "family": family,
        "lesson": lesson,
        "steps": steps,
    }


def _specialized_concept(candidate: Mapping[str, Any], payload: Mapping[str, Any], domain: str) -> dict[str, Any] | None:
    """Select a concept-specific storyboard from explicit tags and visible prose.

    This is not an execution inference.  It only chooses the teaching grammar;
    actual values still have to come from a visible released input and the
    deterministic runtime lane.
    """

    pattern = " ".join(
        _text(value)
        for value in (
            candidate.get("pattern"),
            candidate.get("visualization_pattern"),
            payload.get("pattern"),
            payload.get("topic"),
            payload.get("sub_topic"),
            _question_text(candidate, payload),
        )
    ).lower().replace("-", " ").replace("_", " ")

    def has(*terms: str) -> bool:
        return any(term in pattern for term in terms)

    if domain in {"dsa", "coding"}:
        if has("sql query", "employee table", "second highest salary", "department and salary"):
            return _specialized_model("sql.query_story", "SQL result pipeline", "Keep the table rows, predicate, grouping, and projected columns visible in the order the query applies them.", "sql.query_semantics", (("schema", "Place the visible table columns and identify the fields required by the requested result.", "table schema"), ("filter", "Apply the stated predicate to rows before projecting or aggregating.", "row filter"), ("compute", "Perform the requested aggregate, ordering, or ranking on the surviving rows.", "query operation"), ("project", "Return only the requested columns and verify the boundary case for ties or empty results.", "result relation")))
        if has("rotate image", "matrix"):
            return _specialized_model("dsa.matrix_story", "Matrix transformation", "Make coordinate layers and in-place swaps visible while preserving the matrix boundary.", "dsa.matrix_transform", (("layers", "Mark the outer layer and the coordinate pairs that participate in one rotation.", "matrix layers"), ("hold", "Save the visible value that would otherwise be overwritten in the next swap.", "temporary value"), ("rotate", "Move each coordinate to its target position using the stated rotation direction.", "coordinate mapping"), ("check", "Advance to the next layer and verify dimensions, corners, and in-place constraints.", "matrix invariant")))
        if has("swap two numbers", "sum of digits", "even or odd", "digit of"):
            return _specialized_model("pseudocode.output_story", "Scalar-state walkthrough", "Connect each visible statement to the scalar state that determines the returned or printed value.", "pseudocode.output_prediction", (("inputs", "List the visible initial values and the statements that can change them.", "initial state"), ("trace", "Apply one statement at a time in source order and record only the changed state.", "state transition"), ("emit", "Evaluate the return or print expression from the traced state, preserving operator precedence.", "output expression"), ("check", "Replay the boundary path and confirm the output contract without using hidden cases.", "output check")))
        if has("for loop", "while loop", "factorial"):
            return _specialized_model("pseudocode.loop_story", "Loop state machine", "Expose variable state, guard checks, and termination for every iteration.", "pseudocode.loops", (("seed", "Write the initial variables and identify which statement can change each one.", "initial state"), ("guard", "Evaluate the loop condition before entering the body and record the branch taken.", "guard"), ("body", "Apply one body iteration and write the new state before incrementing or repeating.", "iteration"), ("halt", "Check progress toward termination and distinguish a final state from a repeated state.", "termination")))
        if has("invert binary tree"):
            return _specialized_model("dsa.tree_story", "Tree transformation map", "Keep parent/child relationships and the swap at each visited node visible.", "dsa.trees", (("root", "Place the root and identify the supplied child relationships.", "root"), ("visit", "Select the next node according to the traversal order and record its current children.", "visit order"), ("swap", "Exchange the visible left and right child references without losing either subtree.", "child swap"), ("close", "Confirm every reachable node was handled and the transformed tree remains connected.", "tree invariant")))
        if has("two pointer", "two sum", "pair sum", "k sum"):
            return _specialized_model("dsa.two_pointers_story", "Two-pointer decision path", "Make the left/right invariant visible and move only the boundary justified by the comparison.", "dsa.two_pointers", (("anchor", "Place the two boundaries on the visible sequence and state what the active interval means.", "left and right"), ("compare", "Compare the boundary values with the target relation before moving anything.", "comparison"), ("move", "Move exactly one boundary according to the invariant; the discarded region must be provably safe.", "pointer move"), ("prove", "Check termination and confirm the surviving interval still represents every possible match.", "invariant proof")))
        if has("sliding window", "window", "longest subarray", "substring"):
            return _specialized_model("dsa.sliding_window_story", "Sliding-window journey", "Show how the window expands, contracts, and preserves the constraint while scanning once.", "dsa.sliding_window", (("open", "Place the window at the first visible item and name the constraint it must preserve.", "window bounds"), ("expand", "Advance the right edge and update only the state that the new item changes.", "right edge"), ("repair", "When the constraint breaks, move the left edge until the window is valid again.", "left edge"), ("record", "Record the best valid window and verify that each item enters and leaves at most once.", "best window")))
        if has("binary search", "lower bound", "search in sorted"):
            return _specialized_model("dsa.binary_search_story", "Binary-search halving", "Make the sorted invariant, midpoint decision, and discarded half explicit.", "dsa.binary_search", (("bound", "Mark the inclusive search interval and the sorted condition that makes elimination safe.", "low and high"), ("probe", "Inspect the midpoint and compare it with the target without scanning outside the interval.", "midpoint"), ("halve", "Discard the half that cannot contain a valid answer and keep the remaining interval explicit.", "interval reduction"), ("finish", "Stop only when the interval is empty or the contract's answer position is identified.", "termination")))
        if has("sort", "sorting", "merge sort", "quick sort", "selection sort", "bubble sort"):
            return _specialized_model("dsa.sorting_story", "Sorting transformation", "Follow the ordering invariant as unsorted regions become fixed without inventing intermediate values.", "dsa.sorting", (("scan", "Mark the unsorted region and the ordering relation the algorithm is trying to establish.", "unsorted region"), ("compare", "Compare the next candidates using the algorithm's stated selection or partition rule.", "comparison"), ("place", "Commit the item or partition boundary only after the comparison justifies it.", "placement"), ("verify", "Shrink the unresolved region and check the final ordering invariant.", "sorted boundary")))
        if has("linked list", "linkedlist", "list reversal", "list cycle"):
            return _specialized_model("dsa.linked_list_story", "Linked-list pointer walk", "Keep node ownership and pointer rewiring visible so no link is lost during traversal or reversal.", "dsa.linked_list", (("inspect", "Identify the current node and the link that will be read before any pointer is reassigned.", "current node"), ("hold", "Keep a safe reference to the next node so the remaining list stays reachable.", "next reference"), ("rewire", "Change only the link required by the operation and show the new ownership direction.", "pointer rewiring"), ("advance", "Advance through the remaining nodes and check the termination link explicitly.", "list boundary")))
        if has("stack", "queue", "monotonic"):
            return _specialized_model("dsa.stack_queue_story", "Stack and queue state", "Show the active end of the structure and how each operation changes ordering and membership.", "dsa.stack_queue", (("seed", "Place the visible items in the structure and mark the active top or front.", "initial state"), ("operate", "Apply one push, pop, enqueue, or dequeue exactly as named by the contract.", "operation"), ("inspect", "Read the active end and preserve the stated ordering invariant after the operation.", "active end"), ("drain", "Continue until the stopping condition and check empty or overflow boundaries.", "boundary")))
        if has("tree", "bst", "binary tree", "traversal", "heap"):
            return _specialized_model("dsa.tree_story", "Tree traversal map", "Make parent/child relationships, traversal order, and the frontier visible.", "dsa.trees", (("root", "Place the root and identify the child relationships supplied by the visible tree representation.", "root"), ("frontier", "Select the next node according to the traversal or heap rule and keep the frontier visible.", "frontier"), ("visit", "Record the node action before adding or removing children from the active structure.", "visit order"), ("close", "Confirm every reachable node was handled and the traversal invariant held at each step.", "completion")))
        if has("graph", "bfs", "dfs", "dijkstra", "shortest path", "topological", "union find", "disjoint"):
            return _specialized_model("dsa.graph_story", "Graph frontier", "Follow a graph's frontier, visited set, and edge rule without implying an unobserved route.", "dsa.graphs", (("seed", "Choose the visible start node and initialize the frontier and visited set.", "start node"), ("expand", "Remove the next frontier item according to BFS, DFS, or priority order.", "frontier"), ("relax", "Inspect each visible edge and update reachability only when the algorithm's rule allows it.", "edge decision"), ("prove", "Stop when the frontier is exhausted or the target contract is met, then check coverage.", "visited proof")))
        if has("recursion", "backtracking", "recursive", "call stack"):
            return _specialized_model("dsa.recursion_story", "Recursive call stack", "Show the call, base case, return path, and choice restoration explicitly.", "dsa.recursion", (("call", "Place the current arguments on the call stack and identify the progress measure.", "call frame"), ("branch", "Expand one recursive choice or subproblem while preserving the parent frame.", "branch"), ("base", "Evaluate the base condition before making another call.", "base case"), ("return", "Return through the stack and restore mutable choice state before exploring the next branch.", "unwind")))
        if has("dynamic programming", "1d dp", "2d dp", "knapsack", "fibonacci", "house robber", "coin change", "climbing stairs", "memo"):
            return _specialized_model("dsa.dynamic_programming_story", "DP state table", "Turn overlapping subproblems into explicit states, transitions, and a dependency order.", "dsa.dynamic_programming", (("state", "Name the smallest state that captures the remaining subproblem without leaking the answer.", "state definition"), ("base", "Place base states and boundary values before filling dependent states.", "base states"), ("transition", "Draw the dependency edges and apply the recurrence one state at a time.", "transition"), ("reconstruct", "Read the final state and, when required, follow predecessor choices to validate the construction.", "dependency path")))
        if has("greedy", "interval", "activity selection", "minimum spanning"):
            return _specialized_model("dsa.greedy_story", "Greedy choice proof", "Separate the locally best choice from the exchange argument that makes it safe.", "dsa.greedy", (("sort", "Order candidates by the criterion named by the strategy and make ties explicit.", "candidate order"), ("choose", "Take the next feasible choice while keeping the remaining constraint visible.", "greedy choice"), ("exchange", "State why replacing a different first choice cannot improve the remaining solution.", "exchange argument"), ("finish", "Complete the feasible set and compare the resulting complexity with alternatives.", "completion")))
        if has("hash", "frequency", "count distinct", "hash map", "anagram"):
            return _specialized_model("dsa.hashing_story", "Hash-map ledger", "Show key creation, frequency updates, and lookup decisions as a bounded ledger.", "dsa.hashing", (("key", "Choose the key that represents the visible item or equivalence relation.", "key"), ("update", "Update only the affected bucket or count and keep its meaning explicit.", "frequency ledger"), ("lookup", "Use constant-time lookup as a decision, not as a hidden scan.", "lookup"), ("verify", "Check collisions, missing keys, and the final ledger invariant.", "ledger proof")))
        if has("bit", "bitwise", "xor", "mask"):
            return _specialized_model("dsa.bit_story", "Bitwise state", "Expose bit positions, masks, and the operation's truth table without hiding the binary representation.", "dsa.bit_manipulation", (("encode", "Write the visible operands as aligned bit positions and label the mask or flag.", "bit lanes"), ("operate", "Apply the named AND, OR, XOR, shift, or toggle operation per position.", "bit operation"), ("read", "Interpret only the changed positions and preserve leading-zero context where relevant.", "changed bits"), ("check", "Test the boundary mask and confirm the operation's identity or parity property.", "bit invariant")))
        if has("string", "substring", "palindrome", "trie", "pattern matching"):
            return _specialized_model("dsa.string_story", "String window", "Make character positions, matching constraints, and the scan invariant visible.", "dsa.strings", (("index", "Mark the active character positions and the comparison or matching rule.", "character index"), ("match", "Advance through matching characters while preserving the current candidate region.", "match state"), ("repair", "On a mismatch, apply the stated fallback or boundary movement instead of skipping evidence.", "mismatch"), ("verify", "Check the final segment or prefix against the contract and edge cases.", "string proof")))

    if domain == "aptitude":
        if has("unit digit", "last digit", "power"):
            return _specialized_model("aptitude.power_story", "Power-cycle map", "Reduce a repeated power using the visible cycle of last digits instead of expanding the whole number.", "aptitude.number_system", (("base", "Write the base and identify the repeating last-digit cycle it produces.", "base cycle"), ("period", "Measure the cycle length and reduce the exponent using the correct remainder rule.", "cycle period"), ("select", "Choose the cycle position for the visible exponent without changing the base.", "cycle position"), ("check", "Raise the selected small power and verify only its final digit is used.", "digit check")))
        if has("percentage", "percent", "profit", "loss", "discount"):
            return _specialized_model("aptitude.percent_story", "Percentage transformation", "Keep the original base, rate, and transformed quantity visible through each percentage operation.", "aptitude.percentages", (("base", "Identify the original quantity that the rate is applied to; do not silently change the base.", "original base"), ("rate", "Place the percentage as a ratio and label whether it is increase, decrease, profit, loss, or discount.", "rate"), ("transform", "Apply the rate to the correct base and preserve units through the transformation.", "transformed value"), ("check", "Reverse-check the relation and test the zero, boundary, and order-of-operations cases.", "sanity check")))
        if has("ratio", "proportion", "partnership"):
            return _specialized_model("aptitude.ratio_story", "Ratio balance", "Turn quantities into equal parts, preserve the common multiplier, and compare the requested shares.", "aptitude.ratios", (("parts", "Reduce the stated ratio to parts and label which quantity each part represents.", "ratio parts"), ("scale", "Find the common multiplier from the visible total or known share.", "scale factor"), ("allocate", "Map each part back to its quantity without swapping the order of the terms.", "allocation"), ("check", "Sum the shares and compare the ratio of the result with the original statement.", "ratio check")))
        if has("time and work", "work", "pipes", "efficiency"):
            return _specialized_model("aptitude.work_story", "Work-rate timeline", "Separate individual rates, combine them with units, and show the completion boundary.", "aptitude.time_work", (("rate", "Convert each worker or pipe into a per-unit-time rate before combining.", "individual rate"), ("combine", "Add or subtract rates only when the direction of work is stated.", "combined rate"), ("timeline", "Advance the shared work total by one time unit and keep the remaining work visible.", "work completed"), ("check", "Verify the completion time against each individual rate and the unit contract.", "completion check")))
        if has("speed", "distance", "train", "boat", "average speed"):
            return _specialized_model("aptitude.speed_story", "Speed-distance map", "Keep distance, speed, direction, and time on one consistent unit timeline.", "aptitude.speed_distance", (("units", "Normalize the visible speed, distance, and time units before comparing quantities.", "unit map"), ("direction", "Mark whether speeds add, subtract, or belong to separate legs of the journey.", "direction"), ("travel", "Move along the timeline using distance = speed × time for the stated leg.", "travel leg"), ("check", "Reconcile total distance and time, including rest or return boundaries.", "journey check")))
        if has("average", "mean"):
            return _specialized_model("aptitude.average_story", "Average balance", "Make total, count, and replacement effects visible rather than treating an average as an isolated number.", "aptitude.averages", (("total", "Convert the known average into a total using the correct count.", "total"), ("change", "Add, remove, or replace only the item named by the question.", "changed total"), ("rebalance", "Divide the new total by the new count and preserve units.", "new average"), ("check", "Compare the result with the old average and test the count boundary.", "balance check")))
        if has("interest", "principal", "compound"):
            return _specialized_model("aptitude.interest_story", "Interest growth ladder", "Separate principal, rate, period, and compounding so each growth step remains auditable.", "aptitude.interest", (("principal", "Place the starting principal and the unit period on the ledger.", "principal"), ("rate", "Apply the stated rate to the correct period and distinguish simple from compound growth.", "rate"), ("grow", "Advance one period at a time while keeping the accumulated amount separate from interest.", "growth"), ("check", "Reverse-check the period count and units before selecting a response.", "growth check")))
        if has("probability", "permutation", "combination", "counting"):
            return _specialized_model("aptitude.probability_story", "Outcome space", "Expose the sample space, favorable cases, and independence assumptions before calculating probability.", "aptitude.probability", (("space", "Define the complete outcome space from the visible constraints.", "sample space"), ("count", "Count favorable outcomes without double-counting ordered and unordered cases.", "favorable cases"), ("ratio", "Place favorable outcomes over the correct total and preserve conditioning when stated.", "probability ratio"), ("check", "Bound the result between zero and one and test mutually exclusive edge cases.", "probability check")))
        if has("number system", "remainder", "divisibility", "hcf", "lcm", "prime"):
            return _specialized_model("aptitude.number_story", "Number-system factor map", "Turn divisibility, factors, and remainders into a visible arithmetic structure.", "aptitude.number_system", (("decompose", "Write the relevant factors, place values, or divisor relationship from the visible statement.", "number structure"), ("reduce", "Apply the smallest divisibility or remainder rule that preserves the constraint.", "reduction"), ("combine", "Combine factors or remainders without changing the modulus or order.", "number operation"), ("verify", "Substitute the result back into the original divisibility or remainder condition.", "arithmetic check")))
        if has("series", "sequence", "progression", "next number"):
            return _specialized_model("aptitude.series_story", "Sequence difference map", "Expose the change between terms before selecting a continuation or sum.", "aptitude.series", (("terms", "Place the visible terms in order and mark the index of each term.", "term order"), ("difference", "Compare adjacent terms and test the smallest consistent difference or ratio rule.", "difference rule"), ("extend", "Apply the identified rule to one new position without skipping an index.", "next term"), ("check", "Replay the rule across every visible term and reject a pattern that only fits the last pair.", "sequence check")))
        if has("clock", "calendar", "age", "mixture", "alligation", "equation"):
            return _specialized_model("aptitude.constraint_story", "Constraint equation map", "Translate the word problem into labeled quantities and preserve each stated constraint while solving.", "aptitude.word_problem", (("name", "Assign a symbol or quantity to each visible unknown and keep units attached.", "quantity map"), ("relate", "Convert each sentence into an equation, ratio, or timeline relation.", "constraint"), ("solve", "Eliminate or combine one constraint at a time while preserving the original meaning.", "equation step"), ("validate", "Substitute the result into every relation and test the boundary assumptions.", "constraint check")))

    if domain == "sql":
        if has("join", "relation", "foreign key"):
            return _specialized_model("sql.join_story", "Join cardinality map", "Follow rows through join-key matching and make one-to-many multiplication or NULL preservation explicit.", "sql.joins", (("relations", "Place each visible relation and label the candidate join keys.", "relation schema"), ("match", "Compare keys row by row and mark matches without inventing rows.", "join match"), ("cardinality", "Show whether a row is preserved, multiplied, or dropped by the join type.", "cardinality"), ("project", "Apply selection and projection after the row set is correct.", "result relation")))
        if has("group by", "having", "aggregate", "count", "sum", "avg"):
            return _specialized_model("sql.aggregate_story", "Aggregation pipeline", "Show row filtering, grouping, aggregate state, and HAVING in SQL semantic order.", "sql.aggregation", (("filter", "Apply the row predicate before grouping and keep surviving rows visible.", "WHERE"), ("group", "Partition rows by the grouping key and keep each group separate.", "GROUP BY"), ("aggregate", "Accumulate the named aggregate per group without mixing groups.", "aggregate state"), ("filter groups", "Apply HAVING to group-level results, then project and order the released columns.", "HAVING and SELECT")))
        if has("window", "over(", "rank", "row number", "partition"):
            return _specialized_model("sql.window_story", "Window frame", "Keep partition, order, and frame boundaries visible while preserving row identity.", "sql.window_functions", (("partition", "Split rows into the stated partitions without losing each row's identity.", "partition"), ("order", "Order each partition by the named columns and mark tie behavior.", "window order"), ("frame", "Place the current row's frame bounds before computing the window value.", "frame bounds"), ("project", "Attach the derived value to the original row set and verify boundary rows.", "row output")))

    if domain == "reasoning":
        if has("seating", "arrangement", "row", "circular"):
            return _specialized_model("reasoning.seating_story", "Seating constraint map", "Place people or objects under explicit adjacency, position, and exclusion constraints.", "reasoning.seating", (("slots", "Draw the available positions and mark fixed or anchored placements first.", "position slots"), ("place", "Apply the strongest adjacency or ordering clue and record its consequences.", "placement"), ("branch", "Branch only when the remaining arrangement is genuinely ambiguous; discard a branch on the first violated clue.", "controlled branch"), ("verify", "Read every clue against the completed arrangement before selecting a conclusion.", "global check")))
        if has("direction", "north", "south", "east", "west"):
            return _specialized_model("reasoning.direction_story", "Direction vector", "Turn movement statements into a coordinate path and distinguish displacement from distance traveled.", "reasoning.direction_sense", (("origin", "Place the starting point at an explicit origin and choose one consistent axis orientation.", "coordinate origin"), ("move", "Apply each stated movement as a signed vector in order.", "movement vector"), ("combine", "Reduce the path to its final coordinate while preserving intermediate turns.", "vector sum"), ("measure", "Read direction, displacement, or total distance from the requested coordinate relation.", "path measure")))
        if has("rank", "ranking", "position"):
            return _specialized_model("reasoning.ranking_story", "Ranking ledger", "Track relative positions and ties as a partial order before deriving a final rank.", "reasoning.ranking", (("entities", "List the entities and the direction of each ranking relation.", "entity ledger"), ("order", "Apply direct comparisons before inferring transitive positions.", "partial order"), ("tie", "Keep equal positions or skipped ranks explicit instead of assuming consecutive ranks.", "tie handling"), ("verify", "Check the derived rank against every comparison and the requested counting convention.", "rank check")))
        if has("syllogism", "all a", "conclusion"):
            return _specialized_model("reasoning.syllogism_story", "Syllogism set map", "Represent quantified statements as set relations and test a conclusion only when it follows necessarily.", "reasoning.syllogisms", (("sets", "Create one set node for each named group and label inclusion, exclusion, or overlap.", "set nodes"), ("link", "Propagate only relations explicitly forced by the statements.", "set relation"), ("test", "Check the candidate conclusion against a model that satisfies all premises.", "countermodel test"), ("decide", "Accept only conclusions true in every valid model; a plausible example is not proof.", "necessity")))
        if has("set", "union", "intersection", "only a", "venn"):
            return _specialized_model("reasoning.set_story", "Set overlap map", "Separate totals, overlaps, and exclusive regions before applying inclusion-exclusion.", "reasoning.set_relations", (("regions", "Draw one region for each set and label the known totals or exclusions.", "set regions"), ("overlap", "Place intersections before exclusive counts so no element is counted twice.", "overlap"), ("combine", "Apply union or inclusion-exclusion in the order required by the question.", "set operation"), ("check", "Sum the disjoint regions and compare with the stated total population.", "region check")))
        if has("series", "analogy", "code", "pattern"):
            return _specialized_model("reasoning.pattern_story", "Pattern evidence map", "Make positions and transformations explicit before selecting the next relation.", "reasoning.patterns", (("encode", "Write the visible symbols or positions in a stable index order.", "index"), ("compare", "Compare adjacent or paired elements and label the transformation that is actually repeated.", "relation"), ("project", "Apply the repeated transformation to the requested position or case.", "projection"), ("check", "Replay the rule from the beginning and test for a competing simpler pattern.", "pattern check")))

    if domain == "verbal":
        if has("synonym", "antonym", "vocabulary", "meaning", "word"):
            return _specialized_model("verbal.vocabulary_story", "Vocabulary meaning map", "Use sentence context and semantic direction to eliminate words without relying on a visual guess.", "verbal.vocabulary", (("context", "Read the sentence around the target word and mark its grammatical role and tone.", "sentence context"), ("meaning", "Restate the target meaning in plain language before looking at options.", "meaning"), ("eliminate", "Reject options that reverse polarity, change register, or ignore the sentence context.", "option filter"), ("verify", "Read the chosen word back into the original sentence and check precision.", "context check")))
        if has("grammar", "error", "sentence", "agreement", "fill"):
            return _specialized_model("verbal.grammar_story", "Grammar evidence path", "Make the grammatical dependency visible so the correction is driven by structure, not proximity.", "verbal.grammar", (("parse", "Mark the subject, verb, modifier, and clause boundary that control the sentence.", "sentence structure"), ("link", "Follow agreement or tense dependencies across the clause.", "grammar dependency"), ("repair", "Change only the construction that violates the stated rule.", "correction"), ("read", "Read the complete sentence and check meaning and agreement together.", "final read")))
        if has("reading", "passage", "inference", "comprehension", "according to"):
            return _specialized_model("verbal.comprehension_story", "Passage evidence trail", "Keep claims tied to explicit passage evidence and distinguish inference from outside knowledge.", "verbal.comprehension", (("locate", "Locate the sentence or paragraph that addresses the question's claim.", "evidence location"), ("quote", "Restate only the information supported by the visible passage.", "supported fact"), ("infer", "Connect two supported facts only when the inference does not add an unstated assumption.", "inference"), ("reject", "Eliminate choices that overstate, reverse, or import information from outside the passage.", "evidence check")))

    if domain == "pseudocode":
        if has("array problem", "minimum element", "maximum element", "duplicate element"):
            return _specialized_model("pseudocode.array_scan_story", "Array scan state", "Keep the scan index, candidate value, and update condition visible for each array pass.", "pseudocode.arrays", (("seed", "Place the visible array and initialize the candidate or seen-state before scanning.", "initial state"), ("inspect", "Read one indexed element and compare it with the current candidate or seen set.", "array index"), ("update", "Apply the minimum, maximum, duplicate, or membership rule only when the comparison justifies it.", "candidate update"), ("finish", "Stop at the array boundary and check the result against the scan invariant.", "scan invariant")))
        if has("loop", "iteration", "for", "while", "nested"):
            return _specialized_model("pseudocode.loop_story", "Loop state machine", "Expose variable state, guard checks, and termination for every iteration.", "pseudocode.loops", (("seed", "Write the initial variables and identify which statement can change each one.", "initial state"), ("guard", "Evaluate the loop condition before entering the body and record the branch taken.", "guard"), ("body", "Apply one body iteration and write the new state before incrementing or repeating.", "iteration"), ("halt", "Check progress toward termination and distinguish a final state from a repeated state.", "termination")))
        if has("if", "else", "boolean", "condition", "logic"):
            return _specialized_model("pseudocode.branch_story", "Branch decision flow", "Follow boolean predicates and branch transitions in source order.", "pseudocode.conditions", (("inputs", "List the visible variable values and the predicate each condition reads.", "inputs"), ("evaluate", "Evaluate one predicate with its operator precedence intact.", "predicate"), ("branch", "Take the selected branch and mark any short-circuit behavior.", "branch"), ("continue", "Return to the next statement and check whether the state changes the next decision.", "control flow")))
        if has("output", "code snippet", "return value", "function", "programming logic"):
            return _specialized_model("pseudocode.output_story", "Output-state walkthrough", "Connect each visible statement to the state that determines the returned or printed value.", "pseudocode.output_prediction", (("inputs", "List the visible initial values and the statements that can change them.", "initial state"), ("trace", "Apply one statement at a time in source order and record only the changed state.", "state transition"), ("emit", "Evaluate the return or print expression from the traced state, preserving operator precedence.", "output expression"), ("check", "Replay the boundary path and confirm the output contract without using hidden cases.", "output check")))

    if domain == "computational_thinking":
        return _specialized_model("computational_thinking.logic_story", "Logic decision flow", "Decompose a problem into predicates, transitions, and boundary tests.", "computational_thinking.logic", (("decompose", "Split the prompt into atomic predicates and label which visible fact supports each one.", "predicates"), ("combine", "Apply AND, OR, NOT, or XOR with the stated precedence.", "logic gate"), ("decide", "Follow the branch selected by the combined predicate and record the state change.", "decision"), ("stress", "Change one boundary fact and check whether the decision flips for the stated reason.", "boundary test")))

    if domain in {"os", "dbms", "networking", "cs_fundamentals"}:
        if domain == "os" or has("scheduler", "scheduling", "round robin", "fcfs", "page replacement", "semaphore", "process"):
            return _specialized_model("os.state_story", "Operating-system timeline", "Trace process, memory, or synchronization state on an explicit timeline with no invented events.", "os.state_transitions", (("initial", "Place the supplied processes, pages, or resources in their initial state.", "initial state"), ("event", "Apply the next stated scheduling, page, lock, or synchronization event.", "system event"), ("transition", "Update only the state affected by that event and mark any wait or preemption.", "state transition"), ("measure", "Read waiting, faults, utilization, or safety only after the timeline is complete.", "observable metric")))
        if domain == "dbms" or has("transaction", "isolation", "deadlock", "normalization", "index", "acid"):
            return _specialized_model("dbms.state_story", "Database state timeline", "Keep transaction visibility, lock ownership, schema dependencies, or index traversal explicit.", "dbms.state_transitions", (("schema", "Place tables, keys, or dependencies before following the requested operation.", "schema state"), ("event", "Order each read, write, lock, or dependency edge exactly as stated.", "database event"), ("visibility", "Apply the named isolation, normalization, or index rule to the current state.", "constraint"), ("commit", "Check the final consistency property and identify which observation supports it.", "consistency check")))
        if domain == "networking" or has("network", "packet", "tcp", "udp", "subnet", "latency", "bandwidth"):
            return _specialized_model("network.state_story", "Network path animation", "Follow payload, protocol, route, and timing layers as separate observable events.", "networking.state_transitions", (("payload", "Start with the application payload and label protocol overhead separately.", "payload"), ("encapsulate", "Move through the named protocol layers and preserve addressing information.", "encapsulation"), ("route", "Follow only the stated hops or routing rule; do not invent an unobserved path.", "route"), ("deliver", "Separate transmission, propagation, acknowledgement, and loss/retry timing.", "delivery timing")))

    return None


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _normal_key(value: Any) -> str:
    return _text(value).lower().replace("-", "_").replace(" ", "_")


def _is_secret_key(value: Any) -> bool:
    key = _normal_key(value)
    return key in _SECRET_KEYS or any(part in key for part in _SECRET_KEY_PARTS)


def _safe_value(value: Any, *, depth: int = 0) -> Any:
    """Copy only small, visible JSON values into the conceptual context."""

    if depth > 3:
        return None
    if value is None or type(value) in (bool, int, float):
        return value
    if isinstance(value, str):
        return value[:500]
    if isinstance(value, list):
        return [_safe_value(item, depth=depth + 1) for item in value[:12]]
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for raw_key, raw_value in list(value.items())[:24]:
            key = _text(raw_key) or str(raw_key)
            if _is_secret_key(key):
                continue
            safe = _safe_value(raw_value, depth=depth + 1)
            if safe is not None:
                result[key] = safe
        return result
    return None


def _is_private_row(row: Mapping[str, Any]) -> bool:
    for field in ("hidden", "is_hidden", "private", "is_private"):
        if row.get(field) is True:
            return True
    visibility = _normal_key(row.get("visibility"))
    return visibility in {"hidden", "private", "secret"}


def _visible_context(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Preserve visible input/schema context, never answer-bearing fields."""

    context: dict[str, Any] = {}
    explicit = payload.get("visualization_input")
    if isinstance(explicit, Mapping):
        safe = _safe_value(explicit)
        if safe:
            context["input"] = safe
            context["source"] = "payload.visualization_input"

    for field in ("examples", "test_cases", "testcases"):
        rows = payload.get(field)
        if not isinstance(rows, list):
            continue
        for index, row in enumerate(rows[:12]):
            if not isinstance(row, Mapping) or _is_private_row(row):
                continue
            if "input" in row and "input" not in context:
                safe = _safe_value(row.get("input"))
                if safe is not None:
                    context["input"] = safe
                    context["source"] = f"payload.{field}[{index}].input"
            if "schema" in row and "schema" not in context:
                safe = _safe_value(row.get("schema"))
                if safe is not None:
                    context["schema"] = safe
            if "input" in context and "schema" in context:
                break

    for field in ("sql_schema", "schema", "tables"):
        if field in payload and "schema" not in context:
            safe = _safe_value(payload.get(field))
            if safe is not None:
                context["schema"] = safe
                context.setdefault("source", f"payload.{field}")
                break
    return context


def _domain(candidate: Mapping[str, Any], payload: Mapping[str, Any]) -> str:
    mapping = _mapping(candidate.get("mapping"))
    raw = (
        candidate.get("domain")
        or mapping.get("domain")
        or payload.get("domain")
        or payload.get("primary_section")
    )
    key = _normal_key(raw)
    classification_text = " ".join(
        _text(payload.get(field))
        for field in ("id", "type", "topic", "sub_topic", "title", "question_title", "question", "description")
    ).lower()
    # Some legacy imports put verbal and output-prediction records in the
    # aptitude bucket. Prefer strong visible subject signals over that stale
    # source label when selecting a visual teaching grammar.
    if key in {"aptitude", "quantitative_aptitude", "quant"}:
        if "verbal" in classification_text or any(
            marker in classification_text
            for marker in ("synonym", "antonym", "grammar", "comprehension", "passage", "vocabulary", "sentence correction")
        ):
            return "verbal"
        if "programming_logic" in classification_text or any(
            marker in classification_text
            for marker in ("output prediction", "return value", "code snippet", "loop code", "what is the output")
        ):
            return "pseudocode"
    aliases = {
        "database": "dbms",
        "database_management": "dbms",
        "database_systems": "dbms",
        "operating_system": "os",
        "operating_systems": "os",
        "computer_networks": "networking",
        "computer_networking": "networking",
        "cn": "networking",
        "hr": "behavioral",
    }
    return aliases.get(key, key)


def _question_text(candidate: Mapping[str, Any], payload: Mapping[str, Any]) -> str:
    return " ".join(
        _text(payload.get(key))
        for key in ("title", "question_title", "question", "description", "problem_statement", "topic", "sub_topic")
    ).lower()


def _concept(candidate: Mapping[str, Any], payload: Mapping[str, Any], domain: str) -> tuple[str, dict[str, Any]] | None:
    source_domain = domain
    base = _CONCEPTS.get(domain)
    if base is None and domain == "cs_fundamentals":
        base = _CONCEPTS["cs_fundamentals"]
    if base is None:
        return None
    if domain == "cs_fundamentals":
        text = _question_text(candidate, payload)
        if any(word in text for word in ("transaction", "isolation", "commit", "rollback", "deadlock", "lock")):
            base = _CONCEPTS["dbms"]
            domain = "dbms"
        elif any(word in text for word in ("scheduler", "scheduling", "process", "round robin", "fcfs", "page replacement", "semaphore")):
            base = _CONCEPTS["os"]
            domain = "os"
        elif any(word in text for word in ("network", "packet", "tcp", "udp", "ipv4", "subnet", "latency", "bandwidth")):
            base = _CONCEPTS["networking"]
            domain = "networking"
    specialized = _specialized_concept(candidate, payload, domain)
    # Keep the canonical systems models for cs_fundamentals; their identifiers
    # are shared with the lesson registry and are already concept-specific.
    specialized_selected = specialized is not None and not (
        source_domain == "cs_fundamentals" and domain in {"dbms", "os", "networking"}
    )
    if specialized_selected:
        base = specialized
    result = deepcopy(base)
    result["domain"] = domain
    mapping = _mapping(candidate.get("mapping"))
    if specialized_selected:
        # The specialized selector used visible subject/prompt signals. Keep
        # that evidence authoritative instead of carrying forward a stale
        # imported pattern such as aptitude.formula_ladder.
        concept_ref = _text(result.get("lesson")) or _text(result.get("experience_id"))
    else:
        concept_ref = next(
            (
                _text(value)
                for value in (
                    candidate.get("canonical_skill_id"),
                    candidate.get("concept_id"),
                    mapping.get("canonical_skill_id"),
                    mapping.get("concept_id"),
                    candidate.get("pattern"),
                    payload.get("sub_topic"),
                    payload.get("topic"),
                )
                if _text(value)
            ),
        )
    result["concept_ref"] = concept_ref or result["experience_id"]
    return result["experience_id"], result


@lru_cache(maxsize=32)
def _studio_reference(family: str | None) -> dict[str, str]:
    """Validate a canonical Learning Studio family once per process.

    The returned metadata is intentionally all that crosses the boundary.  No
    model answer or model frame is copied into a conceptual experience.
    """

    if family:
        try:
            from app.services.learning_studio import domains

            if family in domains.SPECS:
                values = [spec[1] for spec in domains.SPECS[family][3]]
                domains.model(family, values)
                return {
                    "engine": "learning_studio_domains",
                    "source": "app.services.learning_studio.domains.model",
                    "engine_version": "domains-v1",
                }
        except (ImportError, KeyError, TypeError, ValueError):
            pass
        try:
            from app.services.learning_studio import engine

            if family in engine.FAMILIES:
                engine.initial(family, seed=0)
                return {
                    "engine": "learning_studio",
                    "source": "app.services.learning_studio.engine",
                    "engine_version": "engine-v1",
                }
        except (ImportError, KeyError, TypeError, ValueError):
            pass
    return {
        "engine": "learning_studio_concept_models",
        "source": "app.services.question_visual_experience",
        "engine_version": "concept-model-v1",
    }


def build_question_visual_experience(candidate: Mapping[str, Any], *, reasons: list[str] | None = None) -> dict[str, Any] | None:
    """Return a static, domain-specific experience for a trace-less question."""

    payload = _mapping(candidate.get("payload"))
    domain = _domain(candidate, payload)
    resolved = _concept(candidate, payload, domain)
    if resolved is None:
        return None
    experience_id, concept = resolved
    context = _visible_context(payload)
    studio = _studio_reference(concept.get("family"))
    interaction = _interaction_metadata(concept)
    steps = [
        {
            "step": index,
            "kind": kind,
            "message": message,
            "focus": focus,
            "state": "conceptual_model",
        }
        for index, (kind, message, focus) in enumerate(concept["steps"], start=1)
    ]
    input_source = "visible_question_context" if context else "bounded_concept_model"
    return {
        "status": "conceptual",
        "available": True,
        "visualization_kind": "conceptual_model",
        "experience_id": experience_id,
        "canonical_topic": experience_id,
        "title": concept["title"],
        "objective": concept["objective"],
        "domain": concept["domain"],
        "concept_ref": concept["concept_ref"],
        "lesson_ref": concept["lesson"],
        "adapter": "learning_studio_conceptual",
        "engine": studio["engine"],
        "trace_kind": "conceptual_model",
        "mode": "static",
        "execution_trace_available": False,
        "input_source": input_source,
        "context": context,
        "interaction": interaction,
        "steps": steps,
        "playback": {
            "mode": "manual",
            "start_step": 0,
            "loop": False,
            "step_count": len(steps),
            "controls": ["previous", "next", "replay"],
        },
        "provenance": {
            "engine": studio["engine"],
            "engine_version": studio["engine_version"],
            "source": studio["source"],
            "trace_kind": "conceptual_model",
            "mode": "static",
            "execution_verified": False,
            "runtime_state_inferred": False,
            "answer_key_included": False,
            "private_tests_included": False,
            "fallback_reasons": list(reasons or [])[:4],
        },
    }


__all__ = ["build_question_visual_experience"]
