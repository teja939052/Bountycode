from copy import deepcopy
import json

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import checkpoint_groups
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.content.rollout_activity import MANIFEST, activity_model
from app.content.lesson_release import approved_projection, lesson_digest
from app.scripts.audit_learning_release import inspect_lesson, private_paths


def test_all_specification_only_rollout_activities_have_exact_runtime_bindings():
    records = load_kinetic_intake()
    ids = [s for group in checkpoint_groups().values() for s in group]
    expected = {s for s in ids if records[s].get("activity_design", {}).get("status") == "SPEC_ONLY"}
    bindings = json.loads(MANIFEST.read_text())["bindings"]
    assert len(expected) == 96 and set(bindings) == expected
    for slug in ids:
        row = records[slug]
        model = activity_model(row, slug)
        adapted = public_lesson_content(adapt_for_lesson_player(row, slug))
        steps = [s for s in adapted["steps"] if "activity_model" in s]
        assert not list(private_paths(adapted))
        if slug not in expected:
            assert model is None and not steps
            continue
        assert model == bindings[slug]["model_id"]
        assert len(steps) == 1 and steps[0]["activity_model"] == model
        # Never inject an answer-revealing lab before a same-example prediction.
        assert steps[0]["step_id"] == slug + ":example"
        assert not any(s.get("activity_model") for s in adapted["assessment"]["questions"])
        output = inspect_lesson(slug, row, registered=True, source="fixture")
        assert "interactive_activity_spec_only" not in output["blockers"]
        assert "interactive_activity_browser_unverified" in output["blockers"]
        assert not output["production_gate_open"] and not output["release_candidate"]


def test_modified_source_and_wrong_identity_disable_lab():
    slug = next(iter(json.loads(MANIFEST.read_text())["bindings"]))
    row = load_kinetic_intake()[slug]
    for key, value in [("version", "99"), ("skill_id", "wrong"), ("title", "changed")]:
        changed = deepcopy(row)
        changed[key] = value
        assert activity_model(changed, slug) is None
    assert activity_model(row, "other") is None
    # Exercise canonical approved projection with synthetic approval; no real review.
    approval = {"lesson_id":slug,"decision":"APPROVED","version":row["version"],
                "skill_id":row["skill_id"],"source_sha256":lesson_digest(row),
                "reviewer":"fixture","review_evidence":"fixture","reviewed_at":"fixture"}
    approved = approved_projection(row, slug, approval)
    assert approved["publication_status"] == "PUBLISHED"
    assert activity_model(approved, slug) == activity_model(row, slug)
    approved["title"] = "tampered"
    assert activity_model(approved, slug) is None
