"""Contracts for the canonical immutable question-bank registry.

The registry is the allow-list used by question_store. A missing or duplicate
entry is a release defect: it either makes an approved source unreachable or
creates ambiguous ownership. This test is intentionally inventory-only; it
does not promote, rewrite, or persist content.
"""

from pathlib import Path

from app.services.question_governance import BANK_OWNERSHIP


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_registered_question_banks_are_unique_and_present():
    banks = [row["bank"] for row in BANK_OWNERSHIP]

    assert len(banks) == len(set(banks)), "duplicate question-bank registry entry"
    assert all((BACKEND_ROOT / bank).is_file() for bank in banks), [
        bank for bank in banks if not (BACKEND_ROOT / bank).is_file()
    ]


def test_registered_question_banks_stay_inside_backend():
    root = BACKEND_ROOT.resolve()

    for row in BANK_OWNERSHIP:
        path = (BACKEND_ROOT / row["bank"]).resolve()
        assert path.is_relative_to(root), row["bank"]
