"""Deterministic quality upgrade for the recovered Kinetic lesson intake.

The first Kinetic conversion made structurally valid draft packages.  This
module is the next authoring boundary: it adds concept-specific scenarios,
progressive guidance, misconception links, prerequisites and private
assessment contracts without changing the production lesson registry.

The output is deliberately candidate-only.  Candidate packages are suitable
for an authenticated review environment, but remain ``UNVERIFIED`` and
``UNPUBLISHED`` until the normal content trust pipeline and human review pass.
Answer keys are written only to the backend private contract store and are
never copied into a package or a public preview response.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum_manifest import INSTRUCTIONAL_INTENT, SIMULATION_ENGINE_TYPES, WIDGET_TYPES
from app.content.lesson_package import LessonPackage
from app.services.skill_taxonomy import is_canonical


BACKEND_ROOT = Path(__file__).resolve().parents[3]
RUNTIME_PACKAGE_DIR = BACKEND_ROOT / "app" / "content" / "lesson_packages"
CANDIDATE_PACKAGE_DIR = BACKEND_ROOT / "app" / "data" / "candidates" / "lesson_packages" / "kinetic"
CANDIDATE_MANIFEST_PATH = CANDIDATE_PACKAGE_DIR.with_name("kinetic_candidates.manifest.json")
PRIVATE_ASSESSMENT_PATH = BACKEND_ROOT / "app" / "data" / "private_assessments" / "kinetic_contracts.json"

_FORBIDDEN_PUBLIC_KEYS = frozenset({
    "answer", "answers", "correct", "correct_index", "correct_answer", "correct_order",
    "correct_option_id", "correct_option_ids", "expected_output", "expected_result",
    "expected_value", "hidden_tests", "hidden_test_cases", "private_tests", "grading_key",
    "answer_key", "solution", "solutions", "test_cases", "test_cases_hidden",
})
_WORD_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class TopicSpec:
    key: str
    widget: str
    engine: str | None
    misconception: str


def _text(value: Any, fallback: str) -> str:
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def _joined(row: Mapping[str, Any]) -> str:
    return " ".join(
        _text(row.get(name), "") for name in ("title", "description", "skill_id", "srs_concept_tag")
    ).lower()


def _question(row: Mapping[str, Any], key: str) -> dict[str, Any]:
    values = row.get(key)
    if isinstance(values, list) and values and isinstance(values[0], Mapping):
        return dict(values[0])
    return {}


def _public_options(question: Mapping[str, Any]) -> list[str]:
    options = question.get("options")
    return [str(value) for value in options] if isinstance(options, list) else []


def _scenario(row: Mapping[str, Any]) -> tuple[TopicSpec, dict[str, Any]]:
    """Select a real visual scenario from the concept, not only its domain."""

    text = _joined(row)
    domain = _text(row.get("domain"), "")
    skill = _text(row.get("skill_id"), "")

    if any(term in text for term in ("dns", "ttl", "resolver", "hostname", "a record")):
        return TopicSpec("dns_ttl_cache", "network_lab", None, "network.misconception.ttl_latency"), {
            "network_scenario": "dns_ttl_cache",
            "resolver": "recursive",
            "records": [
                {"host": "api.example.com", "address": "198.51.100.42", "ttl_seconds": 30},
                {"host": "cdn.example.com", "address": "198.51.100.77", "ttl_seconds": 120},
            ],
            "clock_seconds": 0,
            "actions": ["query", "advance_time", "inspect_cache", "reset"],
        }
    if domain in {"sql", "dbms"} or any(term in text for term in ("sql", "join", "select", "group by", "where", "aggregation")):
        tables = [
            {"name": "orders", "columns": ["id", "student_id", "status"], "rows": [
                [1, 10, "paid"], [2, 11, "pending"], [3, 10, "paid"],
            ]},
            {"name": "students", "columns": ["id", "name"], "rows": [[10, "Asha"], [11, "Kabir"]]},
        ]
        return TopicSpec("relational_query", "relational_lab", "relational_table_v1", "sql.misconception.join_cardinality"), {
            "operation": "join" if "join" in text else "filter",
            "tables": tables,
            "left_table": "orders",
            "right_table": "students",
            "left_key": "student_id",
            "right_key": "id",
            "join_kind": "inner",
        }
    if domain == "c" and any(term in text for term in ("pointer", "memory", "address", "dereference", "malloc")):
        return TopicSpec("c_pointer_memory", "memory_pointer", "c_memory_v1", "c.misconception.pointer_holds_value"), {
            "array_size": 5,
            "element_size": 4,
            "base_address": 1000,
            "initial_values": [10, 20, 30, 40, 50],
            "array_values": [10, 20, 30, 40, 50],
            "initial_pointers": {"p": 2},
        }
    if domain == "python" and any(term in text for term in ("mutable", "alias", "reference", "mutation", "list")):
        return TopicSpec("python_reference", "memory_layout", "python_reference_v1", "python.misconception.alias_vs_copy"), {
            "stack": [{"name": "a", "points_to": "list_1"}, {"name": "b", "points_to": "list_1"}],
            "heap": [{"id": "list_1", "type": "list", "value": [1, 2], "ref_count": 2}],
            "objects": [{"id": "list_1", "type": "list", "value": [1, 2]}],
            "names": {"a": "list_1", "b": "list_1"},
        }
    if domain == "java" and any(term in text for term in ("dispatch", "polymorph", "override", "inheritance")):
        return TopicSpec("java_dispatch", "execution_stepper", "java_dispatch_v1", "java.misconception.static_dispatch"), {
            "program": [{"op": "class_def", "name": "Animal"}, {"op": "method_call", "method": "speak"}],
            "classes": [
                {"name": "Animal", "methods": [{"name": "speak", "class": "Animal"}]},
                {"name": "Dog", "super": "Animal", "methods": [{"name": "speak", "class": "Dog"}]},
            ],
            "objects": [{"id": "pet", "class": "Dog", "fields": {}}],
        }
    if domain == "cpp" and any(term in text for term in ("polymorph", "virtual", "override", "vtable")):
        return TopicSpec("cpp_polymorphism", "execution_stepper", "cpp_polymorphism_v1", "cpp.misconception.static_binding"), {
            "program": [{"op": "class_def", "name": "Shape"}, {"op": "virtual_call", "method": "draw"}],
            "classes": [
                {"name": "Shape", "virtual_methods": [{"name": "draw", "class": "Shape"}]},
                {"name": "Circle", "base": "Shape", "virtual_methods": [{"name": "draw", "class": "Circle"}]},
            ],
            "objects": [{"id": "shape", "static_type": "Shape", "dynamic_type": "Circle", "fields": {}}],
        }
    if domain == "dsa" or any(term in text for term in ("array", "two pointer", "sliding window", "binary search", "sorting")):
        if any(term in text for term in ("binary search", "binary_search")):
            return TopicSpec("binary_search", "binary_search", "array_algorithm_v1", "dsa.misconception.boundary_update"), {
                "algorithm": "binary_search", "array": [2, 5, 8, 11, 14, 19], "target": 11,
                "pointers": {"lo": 0, "hi": 5}, "window_size": 1,
            }
        if "sort" in text:
            return TopicSpec("sorting", "sorting_lab", None, "dsa.misconception.invariant_break"), {
                "algorithm": "bubble_sort", "array": [7, 2, 9, 1, 5], "highlight": "compare_adjacent",
            }
        if "linked" in text:
            return TopicSpec("linked_list", "linked_list_lab", None, "dsa.misconception.pointer_rewire"), {
                "operation": "insert_after", "initial_values": [10, 20, 30], "position": 1,
            }
        if "tree" in text or "bst" in text:
            return TopicSpec("tree", "tree_lab", None, "dsa.misconception.order_property"), {
                "tree_type": "bst", "operation": "search", "initial_values": [8, 3, 10, 1, 6], "target": 6,
            }
        if "graph" in text or "bfs" in text or "dfs" in text:
            return TopicSpec("graph", "graph_lab", None, "dsa.misconception.visited_timing"), {
                "algorithm": "bfs", "nodes": ["A", "B", "C", "D"], "edges": [["A", "B"], ["A", "C"], ["B", "D"]], "start": "A",
            }
        if "stack" in text or "queue" in text:
            structure = "queue" if "queue" in text else "stack"
            return TopicSpec("stack_queue", "stack_queue_lab", None, "dsa.misconception.lifo_fifo"), {
                "structure": structure, "max_size": 5, "initial_values": [1, 2, 3],
            }
        if "hash" in text:
            return TopicSpec("hash_table", "hash_table_lab", None, "dsa.misconception.collision_handling"), {
                "capacity": 8, "load_factor": 0.75, "collision_strategy": "chaining", "keys": [12, 20, 28],
            }
        return TopicSpec("array_state", "array_lab", "array_algorithm_v1", "dsa.misconception.pointer_invariant"), {
            "algorithm": "traverse", "array": [12, 7, 19, 3, 15], "pointers": {"left": 0, "right": 4},
        }
    if domain == "quant":
        return TopicSpec("quantitative_model", "math_lab", None, "aptitude.misconception.operation_order"), {
            "problem_type": "percentage_change", "base_value": 1000, "increase_percent": 20, "decrease_percent": 10,
            "steps": ["base", "increase", "decrease"],
        }
    if domain == "reasoning":
        # The manifest reserves constraint_v1, but the runtime registry does
        # not currently expose it as a playable engine. Keep the visual
        # constraint lab honest until that engine is implemented and tested.
        return TopicSpec("constraint_reasoning", "constraint_lab", None, "reasoning.misconception.constraint_scope"), {
            "entities": ["A", "B", "C"], "constraints": [{"type": "before", "left": "A", "right": "B"}],
            "question": "Which ordering satisfies every constraint?",
        }
    if domain == "os":
        return TopicSpec("operating_system", "system_lab", None, "os.misconception.waiting_time"), {
            "system_scenario": "cpu_scheduling", "processes": [{"id": "P1", "arrival": 0, "burst": 4}, {"id": "P2", "arrival": 1, "burst": 2}], "quantum": 2,
        }
    if domain == "cn":
        return TopicSpec("network_protocol", "network_lab", None, "network.misconception.layer_responsibility"), {
            "network_scenario": "packet_path", "layers": ["application", "transport", "network", "link"], "events": ["request", "segment", "route", "frame"],
        }
    if domain == "git_se":
        return TopicSpec("version_control", "git_lab", None, "git.misconception.branch_pointer"), {
            "operation": "merge", "branches": {"main": ["A", "B"], "feature": ["A", "C"]}, "conflict_policy": "inspect_then_resolve",
        }
    if domain == "verbal":
        return TopicSpec("verbal_structure", "language_lab", None, "verbal.misconception.grammar_role"), {
            "language_scenario": "sentence_correction", "tokens": ["The", "students", "practice", "daily"], "focus": "subject_verb_agreement",
        }
    if domain == "interview":
        return TopicSpec("interview_reasoning", "interview_lab", None, "interview.misconception.unsupported_claim"), {
            "scenario": "explain_tradeoff", "constraints": ["clarity", "evidence", "tradeoff"],
        }

    # Programming and computational-thinking fallback.  This is still a real
    # deterministic state machine rather than a text-only placeholder.
    program = [
        {"op": "assign", "variable": "total", "expression": {"kind": "literal", "value": 0}},
        {"op": "assign", "variable": "value", "expression": {"kind": "literal", "value": 3}},
        {"op": "assign", "variable": "total", "expression": {"kind": "binary", "operator": "+", "left": {"kind": "variable", "name": "total"}, "right": {"kind": "variable", "name": "value"}}},
        {"op": "print", "expression": {"kind": "variable", "name": "total"}},
        {"op": "halt"},
    ]
    return TopicSpec("program_state", "execution_lab", "programming_state_v1", "programming.misconception.state_transition"), {"program": program, "variables": {}, "trace_focus": "assignment_and_output"}


def _prerequisites(skill_id: str, domain: str) -> list[str]:
    candidates = {
        "dsa": ["coding.variables", "coding.conditions"],
        "c": ["coding.variables"], "cpp": ["coding.variables"], "python": ["coding.variables"],
        "java": ["coding.variables"], "pseudocode": ["computational_thinking.variables_state"],
        "ct": ["computational_thinking.problem_decomposition"], "shared_programming": ["coding.variables"],
        "oop": ["coding.variables"], "sql": ["cs_fundamentals.databases"], "dbms": ["cs_fundamentals.databases"],
        "os": ["cs_fundamentals.operating_systems"], "cn": ["cs_fundamentals.networking"],
        "quant": ["aptitude.quantitative"], "reasoning": ["reasoning.logical"], "verbal": ["verbal.grammar"],
        "git_se": ["software_engineering.git_version_control"], "interview": ["interview.communication"],
    }.get(domain, ["computational_thinking.problem_decomposition", "coding.variables"])
    # Some intake rows use the prerequisite itself as their skill. Keep the
    # graph useful by falling back to the other foundational node instead of
    # emitting an empty prerequisite list.
    candidates = list(candidates) + ["coding.variables", "computational_thinking.problem_decomposition"]
    result: list[str] = []
    for value in candidates:
        if value != skill_id and value not in result and is_canonical(value):
            result.append(value)
        if len(result) == 2:
            break
    return result


def _misconceptions(spec: TopicSpec, skill_id: str) -> list[str]:
    return [spec.misconception, f"{skill_id}.misconception.transfer"]


def _hints(title: str, spec: TopicSpec, intent: str) -> list[str]:
    focus = {
        "discover": f"Watch how {title} changes the visible {spec.key} state one action at a time.",
        "predict": f"Trace the {spec.key} state before choosing an outcome for {title}.",
        "construct": f"Start with the invariant for {title}, then change one input at a time.",
        "debug": f"Find the earliest state transition that contradicts the rule for {title}.",
        "compare": f"Compare the visible state, not just the final label, in both {title} examples.",
        "transfer": f"Name the invariant that survives when the {spec.key} context changes.",
        "retrieve": f"Recall the rule for {title} before reopening the worked example.",
    }
    return [focus[intent], f"Use the {spec.key} visual to isolate the relevant variable or constraint.", "Explain why the other plausible choice fails."]


def _fallback_options(title: str, spec: TopicSpec) -> list[str]:
    return [
        f"Apply the {spec.key} invariant to {title}",
        "Change the state without checking the invariant",
        "Treat the final output as the only evidence",
    ]


def _private_question(row: Mapping[str, Any], intent: str) -> dict[str, Any]:
    if intent == "predict":
        return _question(row, "interactive_practice")
    return _question(row, "assessment")


def _assessment_ref(lesson_id: str, intent: str) -> str:
    return f"kinetic-candidate:{lesson_id}:{intent}"


def _contract(row: Mapping[str, Any], intent: str, ref: str) -> dict[str, Any]:
    source = _private_question(row, intent)
    options = _public_options(source)
    answer_index = source.get("correct_index")
    mode = "choice" if options and type(answer_index) is int and 0 <= answer_index < len(options) else "manual_review_required"
    result = {
        "assessment_ref": ref,
        "lesson_id": row["lesson_id"],
        "activity_intent": intent,
        "source_question_id": source.get("id"),
        "question": _text(source.get("question"), f"Demonstrate the {row['title']} rule."),
        "options": options,
        "grading_mode": mode,
        "status": "UNVERIFIED",
        "independent": intent in {"transfer", "retrieve"},
        "source_provenance": row.get("source_provenance", {}),
    }
    if mode == "choice":
        result["answer_key"] = {"correct_index": answer_index, "explanation": source.get("explanation", "")}
    return result


def _activity(
    row: Mapping[str, Any],
    spec: TopicSpec,
    scenario: Mapping[str, Any],
    intent: str,
    index: int,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    title = _text(row.get("title"), row["lesson_id"])
    skill_id = row["skill_id"]
    practice = _question(row, "interactive_practice")
    assessment = _question(row, "assessment")
    transfer = row.get("transfer_task") if isinstance(row.get("transfer_task"), Mapping) else {}
    scored = intent in {"predict", "construct", "debug", "transfer", "retrieve"}
    ref = _assessment_ref(row["lesson_id"], intent) if scored else None
    public_scenario = dict(scenario)

    if intent == "discover":
        widget, engine = spec.widget, spec.engine
        params = {**public_scenario, "concept": title, "description": _text(row.get("description"), title)}
        allowed = ["inspect", "step_forward", "reset"]
    elif intent == "predict":
        widget, engine = (spec.widget, spec.engine) if spec.widget in {"array_lab", "binary_search", "execution_lab", "execution_stepper"} else ("decision_card", None)
        params = {**public_scenario, "prompt": f"Predict: {_text(practice.get('question'), title)}", "options": _public_options(practice) or _fallback_options(title, spec)}
        allowed = ["select_option", "submit"]
    elif intent == "construct":
        if _text(row.get("domain"), "") in {"c", "cpp", "python", "java", "pseudocode", "ct", "shared_programming", "oop"}:
            widget, engine = "code_sandbox", None
            example = row.get("worked_example") if isinstance(row.get("worked_example"), Mapping) else {}
            params = {"language": row.get("language") or row.get("domain"), "prompt": f"Build: {title}", "starter_code": _text(example.get("code"), "# implement the concept\n")}
        else:
            widget, engine = spec.widget, spec.engine
            params = {**public_scenario, "prompt": f"Build an explanation or solution for {title}."}
        allowed = ["write_code", "step_forward", "submit", "reset"]
    elif intent == "debug":
        widget, engine = "decision_card", None
        params = {"prompt": f"Debug: {_text(assessment.get('question'), title)}", "options": _public_options(assessment) or _fallback_options(title, spec), "failure_focus": spec.key}
        allowed = ["select_option", "submit"]
    elif intent == "compare":
        widget, engine = "decision_card", None
        transfer_text = _text((transfer or {}).get("problem"), f"Apply {title} in a new context.")
        params = {"prompt": f"Compare the rule in the worked case and this transfer: {transfer_text}", "options": ["The invariant is preserved", "The invariant is replaced", "There is no rule to compare"]}
        allowed = ["select_option", "inspect"]
        scored = False
        ref = None
    elif intent == "transfer":
        widget, engine = "decision_card", None
        transfer_text = _text((transfer or {}).get("problem"), f"Apply {title} to a new example.")
        params = {"prompt": f"Transfer: {transfer_text}", "options": _fallback_options(title, spec)}
        allowed = ["select_option", "submit"]
    else:
        widget, engine = "decision_card", None
        params = {"prompt": f"Recall without looking: {_text(assessment.get('question'), title)}", "options": _public_options(assessment) or _fallback_options(title, spec)}
        allowed = ["select_option", "submit"]

    # Do not attach engines to widgets that cannot consume their action model.
    if engine and widget not in WIDGET_TYPES:
        engine = None
    activity = {
        "id": f"{row['lesson_id']}.{intent}",
        "intent": intent,
        "widget_id": widget,
        "simulation_engine_id": engine if engine in SIMULATION_ENGINE_TYPES else None,
        "scored": scored,
        "objective": f"{intent.title()} {title} through a {spec.key} scenario.",
        "parameters": params,
        "allowed_actions": allowed,
        "assessment_ref": ref,
        "hints": _hints(title, spec, intent),
        "misconception_ids": _misconceptions(spec, skill_id),
        "completion_condition": "server_evidence" if scored else "student_action_required",
        "personalization_metadata": {"topic_key": spec.key, "source_planning_id": row["planning_id"]},
    }
    return activity, (_contract(row, intent, ref) if ref else None)


def upgrade_row_to_package(row: Mapping[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Upgrade one intake row without copying answer-bearing source fields."""
    lesson_id = _text(row.get("lesson_id"), "")
    skill_id = _text(row.get("skill_id"), "")
    if not lesson_id.startswith("kinetic.") or not is_canonical(skill_id):
        raise ValueError(f"Invalid Kinetic row: {lesson_id} / {skill_id}")
    if row.get("trust_status") != "UNVERIFIED" or row.get("publication_status") != "UNPUBLISHED":
        raise ValueError(f"Only unreleased Kinetic rows may become candidates: {lesson_id}")

    spec, scenario = _scenario(row)
    activities: list[dict[str, Any]] = []
    contracts: list[dict[str, Any]] = []
    for index, intent in enumerate(INSTRUCTIONAL_INTENT):
        activity, contract = _activity(row, spec, scenario, intent, index)
        activities.append(activity)
        if contract:
            contracts.append(contract)

    package = {
        "schema_version": 1,
        "lesson_id": lesson_id,
        "content_version": 2,
        "skill_id": skill_id,
        "title": _text(row.get("title"), lesson_id),
        "estimated_minutes": max(1, int(row.get("est_minutes", 15))),
        "experience": "discovery_lab" if row.get("teaching_mode") == "interactive_lab" else "concept_journey",
        "activities": activities,
        "hints": _hints(_text(row.get("title"), lesson_id), spec, "discover"),
        "misconception_ids": sorted({item for activity in activities for item in activity["misconception_ids"]}),
        "completion_condition": "all_activities_complete",
        "personalization_metadata": {
            "candidate_only": True,
            "preview_only": True,
            "source": "kinetic_intake",
            "candidate_upgrade_version": "2.0.0",
            "planning_id": row["planning_id"],
            "domain": row.get("domain"),
            "language": row.get("language"),
            "trust_status": "UNVERIFIED",
            "publication_status": "UNPUBLISHED",
            "review_state": row.get("review_state", "unverified"),
            "topic_key": spec.key,
            "engine_id": spec.engine,
            "repair_links": {"misconception_ids": sorted({item for activity in activities for item in activity["misconception_ids"]}), "retest_required": True},
            "independent_assessment": {"required": True, "contract_refs": [item["assessment_ref"] for item in contracts]},
        },
        "prerequisites": _prerequisites(skill_id, _text(row.get("domain"), "")),
    }
    LessonPackage.model_validate(package)
    return package, contracts


def _walk_keys(value: Any) -> Iterable[str]:
    if isinstance(value, Mapping):
        for key, child in value.items():
            yield str(key)
            yield from _walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_keys(child)


def assert_public_package(package: Mapping[str, Any]) -> None:
    leaked = sorted(set(_walk_keys(package)) & _FORBIDDEN_PUBLIC_KEYS)
    if leaked:
        raise ValueError(f"private assessment fields leaked into candidate package: {leaked}")


def upgrade_recovered_lessons(*, minimum: int = 1452) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
    """Upgrade the complete registered intake and return a review report."""
    rows = load_kinetic_intake()
    packages: list[dict[str, Any]] = []
    contracts: dict[str, dict[str, Any]] = {}
    rules = Counter()
    for lesson_id, row in sorted(rows.items()):
        package, package_contracts = upgrade_row_to_package(row)
        assert_public_package(package)
        packages.append(package)
        for contract in package_contracts:
            contracts[contract["assessment_ref"]] = contract
        rules[package["personalization_metadata"]["topic_key"]] += 1
    if len(packages) < minimum:
        raise ValueError(f"Only {len(packages)} candidate lessons were upgraded; minimum is {minimum}")
    report = {
        "source_count": len(rows),
        "candidate_count": len(packages),
        "assessment_contract_count": len(contracts),
        "topic_rules": dict(sorted(rules.items())),
        "all_activity_intents": list(INSTRUCTIONAL_INTENT),
        "trust_status": "UNVERIFIED",
        "publication_status": "UNPUBLISHED",
        "runtime_serving": False,
        "answer_keys_in_public_packages": False,
        "human_review_required": True,
    }
    return packages, contracts, report


def emit_candidate_artifacts(
    output_dir: Path | str | None = None,
    *,
    private_contract_path: Path | str | None = None,
) -> dict[str, Any]:
    """Explicitly emit candidate files; never write the runtime package tree."""
    destination = (Path(output_dir) if output_dir is not None else CANDIDATE_PACKAGE_DIR).resolve()
    runtime = RUNTIME_PACKAGE_DIR.resolve()
    if destination == runtime or runtime in destination.parents:
        raise ValueError(f"Refusing to emit candidate packages under runtime directory: {destination}")
    private_path = (Path(private_contract_path) if private_contract_path is not None else PRIVATE_ASSESSMENT_PATH).resolve()
    packages, contracts, report = upgrade_recovered_lessons()
    destination.mkdir(parents=True, exist_ok=True)
    for package in packages:
        (destination / f"{package['lesson_id']}.json").write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    private_path.parent.mkdir(parents=True, exist_ok=True)
    private_path.write_text(json.dumps({"schema_version": 1, "status": "UNVERIFIED", "contracts": contracts}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest = {**report, "output_directory": str(destination), "private_contract_path": str(private_path), "candidate_namespace": "kinetic."}
    manifest_path = destination.parent / "kinetic_candidates.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"manifest_path": manifest_path, "private_contract_path": private_path, **report}


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(emit_candidate_artifacts(), indent=2, default=str))
