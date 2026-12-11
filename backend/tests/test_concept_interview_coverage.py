import json
from pathlib import Path
from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake
from scripts.audit_concept_interview_coverage import audit, locked_units, BANK

def test_locked_candidate_coverage():
    plan = json.loads((INTAKE/"kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    assert len(locked_units(plan)) == 2050
    result = audit(plan, load_kinetic_intake(), bank)
    assert not result["issues"], result["issues"]
    assert result["covered"] >= 101
    assert result["covered"] + result["missing"] == result["target"]
    assert result["status"] == "candidate_coverage_only"
