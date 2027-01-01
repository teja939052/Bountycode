"""Public rendering contracts for the source-bound Teja 100-module cohort."""
import csv
from pathlib import Path

import pytest

from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.scripts.audit_learning_release import digest, private_paths
from app.services.skill_taxonomy import is_canonical


COHORT = Path(__file__).resolve().parents[2] / "docs/final-sprint/TEJA_100_MODULE_BATCH.tsv"
with COHORT.open(encoding="utf-8", newline="") as stream:
    MODULES = list(csv.DictReader(stream, delimiter="\t"))


def test_cohort_has_one_hundred_distinct_source_identities():
    assert len(MODULES) == 100
    assert len({row["module_id"] for row in MODULES}) == 100


@pytest.mark.parametrize("entry", MODULES, ids=[row["module_id"] for row in MODULES])
def test_module_public_notebook_contract(entry):
    raw = get_lesson_dict(entry["module_id"])
    assert digest(raw) == entry["source_sha256"]
    assert is_canonical(entry["canonical_skill"])
    public = public_lesson_content(adapt_for_lesson_player(raw, entry["module_id"]))
    assert not list(private_paths(public))
    assert public["steps"]
    step_ids = [step["step_id"] for step in public["steps"]]
    assert len(step_ids) == len(set(step_ids))
    assert all(step.get("title", "").strip() for step in public["steps"])
    for step in public["steps"]:
        model = step.get("example_visual")
        if model is None:
            continue
        assert model["version"] == "source-example-v1"
        assert model["execution_verified"] is False
        assert len(model["frames"]) >= 2
        for frame in model["frames"]:
            assert frame["layout"] in {"array", "flow", "relation", "timeline", "passage"}
            assert isinstance(frame["caption"], str) and frame["caption"].strip()
            assert len({cell["label"] for cell in frame["cells"]}) == len(frame["cells"])
            assert all(isinstance(cell["value"], str) for cell in frame["cells"])
