import json

from app.content.cresnel_catalogue import INTAKE, ROOT, load_candidates
from app.content.cresnel_review import BATCHES, git_blob_hash, load_review
from app.content.lesson_release import approved_projection, lesson_digest
from app.content.lesson_public import public_lesson_content


# These drafts are intentionally quarantined. Their source pins refer to the
# pre-c7646b92 lesson packages, whose versions, canonical skills, prerequisites
# or runtime parameters changed. Rebinding them would bypass the hash-bound
# review gate; refresh each draft from its authored source instead.
STALE_SOURCE_PIN_IDS = {
    "aptitude.averages.01", "aptitude.mixtures.01", "aptitude.profit_loss.01",
    "c.loops.for.01", "c.structs.definition.01", "coding.variables.intro.01",
    "dsa.backtracking.01", "dsa.dp.fibonacci.01", "dsa.graph.bfs.01",
    "dsa.heap.ops.01", "dsa.sliding_window.max_sum.01", "dsa.sorting.bubble.01",
    "dsa.trees.traversal.01", "java.interfaces.01", "java.methods.01",
    "python.collections.dicts.01", "python.collections.lists.01", "sql.indexes.01",
    "sql.join.inner.01", "sql.normalization.01",
}


def _intake_drafts():
    drafts = {}
    for filename in BATCHES:
        document = json.loads((ROOT / INTAKE / filename).read_text(encoding="utf-8"))
        drafts.update({draft["base_lesson_id"]: draft for draft in document["lessons"]})
    return drafts


def test_golden_catalogue_uses_existing_ids_and_private_formative_keys():
    candidates = load_candidates()
    intake_ids = set(_intake_drafts())
    assert len(intake_ids) == 70
    assert len(STALE_SOURCE_PIN_IDS) == 20
    assert len(candidates) == 50
    assert set(candidates) == intake_ids - STALE_SOURCE_PIN_IDS
    for slug, raw in candidates.items():
        assert raw["lesson_id"] == slug
        assert raw["trust_status"] == "UNVERIFIED"
        assert raw["publication_status"] == "UNPUBLISHED"
        assert len(raw["steps"]) == 7
        assert len(raw["assessment"]["questions"]) == 1
        public = public_lesson_content(raw)
        assert "correct_index" not in str(public)
        assert "assessment_ref" not in str(public)
        assert raw["assessment"]["questions"][0]["correct_index"] in (0, 1, 2)


def test_cresnel_approval_requires_release_and_assessment_evidence_and_exact_source():
    raw = load_candidates()["dsa.binary_search.01"]
    slug = raw["lesson_id"]
    approval = dict(lesson_id=slug, decision="APPROVED", release_kind="cresnel-canonical-v1",
                    version=raw["content_version"], skill_id=raw["skill_id"],
                    source_revision=raw["source_revision"], source_sha256=lesson_digest(raw),
                    reviewer="test-only", review_evidence="fixture", reviewed_at="fixture",
                    assessment_evidence="fixture", runtime_evidence="fixture")
    assert approved_projection(raw, slug, None) is raw
    assert approved_projection(raw, slug, {**approval, "assessment_evidence": ""}) is raw
    assert approved_projection(raw, slug, {**approval, "source_revision": "wrong"}) is raw
    assert approved_projection({**raw, "title": "Changed"}, slug, approval)["trust_status"] == "UNVERIFIED"
    assert approved_projection(raw, slug, approval)["trust_status"] == "TRUSTED"
    assert raw["trust_status"] == "UNVERIFIED"


def test_preserves_authored_prerequisites_and_reviewable_skill_correction():
    candidates = load_candidates()
    assert candidates["cpp.stl.vector.01"]["skill_id"] == "cpp.stl_containers"
    assert candidates["cpp.stl.vector.01"]["source_skill_id"] == "cpp.fundamentals"
    assert "cpp.vectors" in candidates["cpp.stl.vector.01"]["prerequisites"]
    java_methods = json.loads((ROOT / "content/lesson_packages/java.methods.01.json").read_text(encoding="utf-8"))
    assert java_methods["personalization_metadata"]["authored_prerequisite_lesson_ids"] == [
        "java.classes.objects.02"
    ]
    assert "java.methods.01" in STALE_SOURCE_PIN_IDS


def test_stale_drafts_fail_closed_against_current_package_pins():
    drafts = _intake_drafts()
    for slug in STALE_SOURCE_PIN_IDS:
        package_path = ROOT / "content/lesson_packages" / (slug + ".json")
        package = json.loads(package_path.read_text(encoding="utf-8"))
        draft = drafts[slug]
        current_pin = (package["content_version"], package["skill_id"],
                       git_blob_hash(package_path.read_bytes()))
        draft_pin = (draft["base_content_version"], draft["skill_id"], draft["base_blob_sha"])
        assert draft_pin != current_pin
        assert load_review(slug) is None


def test_programming_foundations_are_exact_source_bound_and_formative():
    expected = ["cpp.stl.map.01","python.variables.types.01","pseudocode.tracing.01"]
    candidates = load_candidates()
    for slug in expected:
        raw = candidates[slug]
        assert raw["trust_status"] == "UNVERIFIED"
        assert raw["publication_status"] == "UNPUBLISHED"
        assert raw["xp_reward"] == 0 and raw["mode"] == "formative"
        assert [s["cresnel_phase"] for s in raw["steps"]] == [
            "feel", "discover", "predict", "build", "break", "transfer", "return"]
        assert raw["steps"][3]["cresnel_lab"] is True
        assert raw["steps"][2]["prompt"] != raw["assessment"]["questions"][0]["prompt"]
        assert "correct_index" not in str(public_lesson_content(raw))


def test_dsa_patterns_preserve_source_bound_formative_contract():
    candidates = load_candidates()
    for slug in ["dsa.arrays.traversal.01","dsa.prefix_sum.01","dsa.hashing.frequency.01","dsa.recursion.factorial.01","dsa.greedy.01"]:
        raw = candidates[slug]
        assert raw["trust_status"] == "UNVERIFIED"
        assert raw["publication_status"] == "UNPUBLISHED"
        assert raw["mode"] == "formative" and raw["xp_reward"] == 0
        assert raw["steps"][3]["cresnel_lab"] is True
        assert "correct_index" not in str(public_lesson_content(raw))


def test_placement_stories_are_formative_and_source_bound():
    candidates = load_candidates()
    for slug in ["aptitude.percentage.fundamentals.01","aptitude.compound_interest.01","aptitude.combined_work.01","aptitude.relative_speed.01","aptitude.probability.01","aptitude.hcf_lcm.01","reasoning.number_series.01","reasoning.direction_sense.01","verbal.sentence_correction.01"]:
        raw = candidates[slug]
        assert raw["trust_status"] == "UNVERIFIED"
        assert raw["publication_status"] == "UNPUBLISHED"
        assert raw["mode"] == "formative" and raw["xp_reward"] == 0
        assert raw["steps"][3]["cresnel_lab"] is True
        assert "correct_index" not in str(public_lesson_content(raw))


def test_core_cs_stories_are_formative_and_source_bound():
    candidates = load_candidates()
    for slug in ["sql.select.01","sql.constraints.01","sql.acid.01","os.cpu_scheduling_fcfs.01","os.virtual_memory_paging.01","os.deadlocks.01","networking.subnetting.01","networking.http_https.01","networking.routing.01","software_engineering.testing_unit.01","software_engineering.ci_cd.01"]:
        raw = candidates[slug]
        assert raw["trust_status"] == "UNVERIFIED"
        assert raw["publication_status"] == "UNPUBLISHED"
        assert raw["mode"] == "formative" and raw["xp_reward"] == 0
        assert raw["steps"][3]["cresnel_lab"] is True
        assert "correct_index" not in str(public_lesson_content(raw))


def test_depth_curriculum_uses_source_specific_skill_mappings_and_labs():
    candidates = load_candidates()
    expected = {"dsa.graph.dfs.01": "dsa.graph",
                "reasoning.blood_relations.01": "reasoning.blood_relations"}
    for slug, skill in expected.items():
        row = candidates[slug]
        assert row["skill_id"] == skill
        assert row["trust_status"] == "UNVERIFIED"
        assert row["publication_status"] == "UNPUBLISHED"
        assert row["mode"] == "formative"
        assert row["steps"][3]["cresnel_lab"] is True
        assert row["steps"][2]["prompt"] != row["assessment"]["questions"][0]["prompt"]


def test_application_depth_drafts_bind_only_implemented_labs():
    expected = {"dsa.linked_list.reversal.01":"dsa.linked_list",
        "pseudocode.nested.01":"pseudocode.nested_iteration", "sql.group_by_having.01":"sql.group_by_aggregation",
        "sql.null_three_valued.01":"sql.where_filtering",
        "interview.problem_solving.01":"interview.problem_solving"}
    rows = load_candidates()
    for slug, skill in expected.items():
        row = rows[slug]
        assert row["skill_id"] == skill
        is_lab = slug != "interview.problem_solving.01"
        assert row["teaching_mode"] == ("interactive_lab" if is_lab else "worked_example")
        assert row["trust_status"] == "UNVERIFIED"
        assert row["publication_status"] == "UNPUBLISHED"
        assert row["steps"][2]["prompt"] != row["assessment"]["questions"][0]["prompt"]
        assert bool(row["steps"][3].get("cresnel_lab")) == is_lab


def test_java_transfer_programs_survive_canonical_student_projection():
    import json
    from app.content.cresnel_catalogue import ROOT, INTAKE
    from app.content.cresnel_review import project_draft, git_blob_hash
    doc = json.loads((ROOT / INTAKE / "batch_001_java.json").read_text(encoding="utf-8"))
    rows = load_candidates()
    assert len(doc["lessons"]) == 5
    for draft in doc["lessons"]:
        slug = draft["base_lesson_id"]
        if slug in STALE_SOURCE_PIN_IDS:
            assert slug not in rows
            continue
        row = rows[slug]
        transfer = row["steps"][5]
        assert transfer["cresnel_phase"] == "transfer"
        assert transfer["code"] == draft["formative_transfer"]["code"]
        assert transfer["language"] == "java"
        assert transfer["step_type"] == "explain"
        assert row["mode"] == "formative" and row["xp_reward"] == 0
        assert row["publication_status"] == "UNPUBLISHED"
        public = public_lesson_content(row)
        assert public["steps"][5]["code"] == transfer["code"]
        assert "correct_index" not in str(public)
        raw = (ROOT / "content/lesson_packages" / (slug + ".json")).read_bytes()
        package = json.loads(raw)
        bad = {**draft, "formative_transfer": {**draft["formative_transfer"], "scored": True}}
        assert project_draft(bad, package, git_blob_hash(raw)) is None


def test_four_language_transfer_examples_are_unscored_and_preserved():
    import json
    from app.content.cresnel_catalogue import ROOT, INTAKE
    from app.content.cresnel_review import project_draft, git_blob_hash
    rows = load_candidates()
    seen = set()
    for filename in ("batch_002_golden_cross_domain.json", "batch_003_programming_foundations.json"):
        doc = json.loads((ROOT / INTAKE / filename).read_text(encoding="utf-8"))
        for draft in doc["lessons"]:
            transfer = draft["formative_transfer"]
            if not transfer.get("code"):
                continue
            slug = draft["base_lesson_id"]
            language = draft["example"]["language"]
            if slug in STALE_SOURCE_PIN_IDS:
                assert slug not in rows
                continue
            seen.add(slug)
            row = rows[slug]
            step = public_lesson_content(row)["steps"][5]
            assert step["cresnel_phase"] == "transfer"
            assert step["code"] == transfer["code"]
            assert step["language"] == language
            assert row["mode"] == "formative" and row["xp_reward"] == 0
            assert row["publication_status"] == "UNPUBLISHED"
            raw = (ROOT / "content/lesson_packages" / (slug + ".json")).read_bytes()
            package = json.loads(raw)
            for invalid in ({"scored": True}, {"code": " "}, {"code": "x" * 20001}):
                bad = {**draft, "formative_transfer": {**transfer, **invalid}}
                assert project_draft(bad, package, git_blob_hash(raw)) is None
            bad = {**draft, "example": {**draft["example"], "language": "shell"}}
            assert project_draft(bad, package, git_blob_hash(raw)) is None
    assert seen == {
        "c.pointers.dereference.01", "cpp.references.intro.01", "cpp.stl.vector.01",
        "python.aliasing.mutation.01", "python.loops.for_range.01", "cpp.stl.map.01",
        "python.variables.types.01",
    }
