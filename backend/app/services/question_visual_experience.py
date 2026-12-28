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
        "answers",
        "correct_answer",
        "correct_index",
        "expected",
        "expected_output",
        "output",
        "solution",
        "reference_solution",
        "hidden",
        "hidden_tests",
        "hidden_test_cases",
        "test_cases",
        "testcases",
    }
)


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


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _normal_key(value: Any) -> str:
    return _text(value).lower().replace("-", "_").replace(" ", "_")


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
            if _normal_key(key) in _SECRET_KEYS:
                continue
            safe = _safe_value(raw_value, depth=depth + 1)
            if safe is not None:
                result[key] = safe
        return result
    return None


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
            if not isinstance(row, Mapping) or row.get("hidden") is True:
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
    result = deepcopy(base)
    result["domain"] = domain
    mapping = _mapping(candidate.get("mapping"))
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
