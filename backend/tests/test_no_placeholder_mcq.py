"""Read-only source checks for the current release resolver.

The former test depended on a removed synchronous in-memory serving cache.
These checks inspect only authorized source banks and never claim that an item
is currently published; live serving eligibility still comes from PostgreSQL.
"""
import re

import pytest

from app.services.question_release import normalize_question
from app.services.question_store import ALLOWED_BANKS, BACKEND_ROOT, _bank_index

PLACEHOLDER = re.compile(r"Option [A-D0-9]+", re.IGNORECASE)
MCQ_TYPES = ("aptitude", "logical", "verbal", "cs_fundamentals")


@pytest.fixture(scope="module")
def source_candidates():
    out = {kind: [] for kind in MCQ_TYPES}
    for bank in sorted(ALLOWED_BANKS):
        if not (BACKEND_ROOT / bank).is_file():
            continue  # Missing declared tranche remains a separate preflight blocker.
        for raw in _bank_index(bank).values():
            if raw.get("type") in out:
                out[raw["type"]].append(raw)
    return out


def _option_list(question):
    options = question.get("options")
    return list(options.values()) if isinstance(options, dict) else list(options or [])


@pytest.mark.parametrize("qtype", MCQ_TYPES)
def test_authorized_source_mcqs_have_no_placeholder_options(source_candidates, qtype):
    bad = [q.get("id") for q in source_candidates[qtype]
           if any(PLACEHOLDER.fullmatch(str(value).strip()) for value in _option_list(q))]
    assert not bad, f"{len(bad)} source {qtype} items have placeholder options: {bad[:10]}"


@pytest.mark.parametrize("qtype", ("aptitude", "logical", "verbal"))
def test_normalizable_source_answer_key_matches_option_text(source_candidates, qtype):
    checked = []
    for raw in source_candidates[qtype]:
        try:
            checked.append(normalize_question(raw))
        except (TypeError, ValueError):
            continue  # A malformed source record is already excluded by the resolver.
    assert checked, f"No structurally valid {qtype} source candidates were inspected"
    bad = []
    for question in checked:
        options = [str(option).strip() for option in question["options"]]
        index = question.get("correct_index")
        if not (type(index) is int and 0 <= index < len(options)
                and options[index] == str(question.get("correct_answer")).strip()):
            bad.append(question.get("id"))
    assert not bad, f"{len(bad)} normalizable {qtype} source keys mismatch: {bad[:10]}"


@pytest.mark.parametrize("qtype", ("aptitude", "logical", "verbal"))
def test_source_answer_positions_are_not_constant(source_candidates, qtype):
    checked = []
    for raw in source_candidates[qtype]:
        try:
            checked.append(normalize_question(raw))
        except (TypeError, ValueError):
            continue
    positions = {question.get("correct_index") for question in checked}
    if len(checked) >= 10:
        assert len(positions) > 1, f"all normalized {qtype} source answers sit at one position"
