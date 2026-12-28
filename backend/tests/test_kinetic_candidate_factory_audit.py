"""Focused audit tests for Kinetic topic selection and blocked candidates."""

from __future__ import annotations

import json
from copy import deepcopy

import app.content.curriculum.kinetic_lesson_upgrade as factory
from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.kinetic_lesson_upgrade import (
    _scenario,
    assert_public_package,
    upgrade_recovered_lessons,
    upgrade_row_to_package,
)


def _row(*, domain: str, title: str, lesson_id: str) -> dict:
    source = deepcopy(next(iter(load_kinetic_intake().values())))
    source.update(
        {
            "lesson_id": lesson_id,
            "slug": lesson_id,
            "planning_id": f"planning:{lesson_id}",
            "domain": domain,
            "title": title,
            "description": title,
        }
    )
    return source


def test_unmatched_topic_is_auditable_and_explicitly_blocked():
    row = _row(
        domain="quantum_computing",
        title="Quantum entanglement for placement systems",
        lesson_id="kinetic.test.unsupported.v1",
    )

    spec, scenario = _scenario(row)
    assert spec.key == "unsupported_topic"
    assert spec.engine is None
    assert spec.selection_status == "blocked"
    assert spec.selection_rule == "blocked.unsupported_topic"
    assert spec.block_reason == "domain_has_no_registered_topic_rules"
    assert scenario["topic_selection"] == {
        "audit_version": "kinetic-topic-selection-v1",
        "rule_id": "blocked.unsupported_topic",
        "status": "blocked",
        "topic_key": "unsupported_topic",
        "source_domain": "quantum_computing",
        "source_skill_id": row["skill_id"],
        "matched_terms": ["domain:quantum_computing", "blocked:domain_has_no_registered_topic_rules"],
        "engine_id": None,
        "rendering_mode": "blocked",
        "blocked_reason": "domain_has_no_registered_topic_rules",
    }

    package, contracts = upgrade_row_to_package(row)
    assert_public_package(package)
    selection = package["personalization_metadata"]["topic_selection"]
    assert selection["status"] == "blocked"
    assert selection["rendering_mode"] == "blocked"
    assert all(activity["simulation_engine_id"] is None for activity in package["activities"])
    assert all(activity["allowed_actions"] == [] for activity in package["activities"])
    assert all(
        activity["parameters"]["availability"] == "blocked"
        for activity in package["activities"]
    )
    assert all(
        activity["completion_condition"] == "blocked_pending_authoring"
        for activity in package["activities"]
    )
    assert all(contract["status"] == "UNVERIFIED" for contract in contracts)
    assert all(contract["topic_selection"]["status"] == "blocked" for contract in contracts)
    public_json = json.dumps(package)
    assert not any(
        forbidden in public_json
        for forbidden in ("answer_key", "correct_index", "private_tests", "expected_output")
    )


def test_supported_topic_records_rule_evidence_without_fabricating_an_engine():
    row = _row(
        domain="python",
        title="Variables and assignment",
        lesson_id="kinetic.test.variables.v1",
    )

    package, _ = upgrade_row_to_package(row)
    selection = package["personalization_metadata"]["topic_selection"]
    assert selection["status"] == "matched"
    assert selection["rule_id"] == "topic.arithmetic_state"
    assert selection["matched_terms"] == ["domain:python", "rule:explicit_domain_mapping"]
    assert selection["rendering_mode"] == "deterministic_engine"
    discover = next(activity for activity in package["activities"] if activity["intent"] == "discover")
    assert discover["simulation_engine_id"] == "programming_state_v1"
    assert all(
        activity["personalization_metadata"]["topic_selection"] == selection
        for activity in package["activities"]
    )


def test_debug_explicit_dns_selection():
    row = _row(domain="cn", title="DNS TTL resolver cache", lesson_id="kinetic.test.dns.v1")
    package, _ = upgrade_row_to_package(row)
    print("DEBUG_DNS", package["personalization_metadata"]["topic_selection"], next(a for a in package["activities"] if a["intent"] == "discover"))


def test_unregistered_dsa_topic_does_not_fall_through_to_array_engine():
    row = _row(
        domain="dsa",
        title="Heap memory allocation strategy",
        lesson_id="kinetic.test.heap.v1",
    )

    package, _ = upgrade_row_to_package(row)
    selection = package["personalization_metadata"]["topic_selection"]
    assert selection["status"] == "blocked"
    assert selection["blocked_reason"] == "dsa_topic_has_no_registered_visual_rule"
    assert all(activity["simulation_engine_id"] is None for activity in package["activities"])


def test_report_contains_selection_audit_and_blocked_lesson_inventory(monkeypatch):
    supported = _row(
        domain="python",
        title="Variables and assignment",
        lesson_id="kinetic.test.variables.v1",
    )
    blocked = _row(
        domain="quantum_computing",
        title="Quantum entanglement",
        lesson_id="kinetic.test.unsupported.v1",
    )
    monkeypatch.setattr(
        factory,
        "load_kinetic_intake",
        lambda: {supported["lesson_id"]: supported, blocked["lesson_id"]: blocked},
    )

    _, _, report = upgrade_recovered_lessons(minimum=2)

    audit = report["selection_audit"]
    assert audit["version"] == "kinetic-topic-selection-v1"
    assert audit["statuses"] == {"blocked": 1, "matched": 1}
    assert audit["rules"]["blocked.unsupported_topic"] == 1
    assert audit["blocked_lessons"] == [
        {
            "lesson_id": "kinetic.test.unsupported.v1",
            "domain": "quantum_computing",
            "reason": "domain_has_no_registered_topic_rules",
        }
    ]
