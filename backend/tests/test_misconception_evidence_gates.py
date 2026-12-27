"""Regression tests: generic failure evidence must not confirm mental models."""
import pytest

from app.services.misconception_intelligence import diagnose_misconceptions
from app.services.diagnosis import (
    CONCEPT_GAP, PATTERN_RECOGNITION, IMPLEMENTATION_ERROR,
    EDGE_CASE_FAILURE, CARELESS_ERROR,
)


@pytest.mark.parametrize("subject", [
    "programming", "c", "cpp", "python", "java", "dsa",
    "computational_thinking", "aptitude", "reasoning", "sql", "os",
    "verbal", "dbms", "cn", "oop",
])
def test_generic_failure_codes_do_not_confirm_specific_misconceptions(subject):
    assert diagnose_misconceptions(
        [CONCEPT_GAP, PATTERN_RECOGNITION, IMPLEMENTATION_ERROR,
         EDGE_CASE_FAILURE, CARELESS_ERROR],
        {"passed": False}, subject,
    ) == []


@pytest.mark.parametrize("message", [
    "IndexError: list index out of range",
    "AttributeError: 'NoneType' object has no attribute 'split'",
])
def test_ambiguous_runtime_symptom_is_not_confirmation(message):
    assert diagnose_misconceptions(
        [IMPLEMENTATION_ERROR] * 20,
        {"passed": False, "error_message": message}, "programming",
    ) == []


def test_success_is_not_negative_evidence():
    assert diagnose_misconceptions(
        [CONCEPT_GAP] * 20, {"passed": True}, "dsa",
    ) == []
