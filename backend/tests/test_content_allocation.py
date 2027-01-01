"""Allocation is a review queue, never an authoritative release or a new bank."""
from unittest import TestCase
from pathlib import Path
import json
from tempfile import TemporaryDirectory

from scripts.content_allocation import LESSON_TARGETS, QUESTION_TARGETS, build_allocation, _static_assignment, write_owner_queues, source_skill_review, _python_prep_literal_arguments, _choice_family, _intake_programming_sources, load_private_check_pairs, source_feature_presence, source_company_topic_review, _intake_company_sources
from scripts.release_preflight import scan_bank


def raw(qid, **kw):
    q = {"id": qid, "type": "aptitude", "question": "What is 2 + 2?", "options": ["3", "4"],
         "correct_index": 1, "correct_answer": "4", "topic": "arithmetic", "difficulty": "easy"}
    q.update(kw)
    return q


class AllocationTests(TestCase):
    def test_company_labels_are_source_only_and_normalized(self):
        result = source_company_topic_review({"companies": ["TCS", "Wipro", "Unknown Employer"],
            "company_associations": [{"company": "Cognizant", "source": "PRIVATE"}],
            "topic_slug": "time_work", "answer": "PRIVATE"})
        self.assertEqual(set(result["source_company_tags"]), {"tcs_nqt", "wipro_nlth", "cognizant"})
        self.assertEqual(result["unrecognized_company_tags"], ["unknown_employer"])
        self.assertEqual(result["topic_labels"], ["time_work"])
        self.assertNotIn("PRIVATE", str(result))

    def test_company_lenses_share_one_identity_and_do_not_publish(self):
        item = raw("shared", company_tags=["TCS", "Cognizant"],
                   skill_id="aptitude.successive_percentage")
        result = build_allocation({"banks": [scan_bank("a", [item])]}, [])
        self.assertEqual(len(result["jagadeesh_question_review_queue"]), 1)
        task = result["jagadeesh_question_review_queue"][0]["company_topic_review"]
        self.assertEqual(set(task["source_tagged_company_ids"]), {"tcs_nqt", "cognizant"})
        self.assertNotIn("cognizant", task["configured_skill_pattern_company_ids"])
        self.assertFalse(task["publication_authorized"])
        coverage = result["summary"]["company_topic_review_coverage"]
        self.assertEqual(coverage["company_count"], 20)
        self.assertEqual(coverage["configured_blueprints"], 6)

    def test_company_intake_rejects_wrong_declared_subject(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "app/data/intake/New folder/BountyCode_SQL_Additional_100.json"
            target.parent.mkdir(parents=True)
            row = {"id": "SQL-001", "subject": "SQL"}
            target.write_text(json.dumps({"questions": [row]}))
            self.assertEqual(list(_intake_company_sources(root))[0][1:], ("questions", 0, "sql", row))
            target.write_text(json.dumps({"questions": [{**row, "subject": "wrong"}]}))
            with self.assertRaises(ValueError):
                list(_intake_company_sources(root))

    def test_original_programming_intake_requires_explicit_subject(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "app/data/intake/questions _json_files/BountyCode_C_300.json"
            target.parent.mkdir(parents=True)
            row = {"id": "C-001", "subject": "c_programming", "question": "What is a pointer?"}
            target.write_text(json.dumps({"questions": [row]}))
            recovered = list(_intake_programming_sources(root))
            self.assertEqual(recovered[0][1:], ("questions", 0, "c", row))
            target.write_text(json.dumps({"questions": [{**row, "subject": "other"}]}))
            with self.assertRaises(ValueError):
                list(_intake_programming_sources(root))

    def test_question_links_keep_direct_and_skill_pool_distinct(self):
        skill = "aptitude.successive_percentage"
        f = raw("f", question="Formative distinct", options=["1", "2"])
        a = raw("a", question="Independent distinct", options=["2", "3"])
        result = build_allocation({"banks": []}, [("lesson", 0, {
            "lesson_id": "l", "planning_id": "p", "domain": "quant", "skill_id": skill,
            "interactive_practice": [f], "assessment": [a]})])
        pool = result["skill_question_review_pools"][skill]
        self.assertEqual(set(pool["formative_review_ids"]), {"f", "a"})
        self.assertEqual(pool["independent_review_ids"], [])
        link = result["teja_lesson_review_queue"][0]["question_links"]
        self.assertTrue(link["direct_lesson_check_shortlisted"])
        self.assertFalse(link["direct_independent_shortlisted"])
        self.assertFalse(link["objective_alignment_verified"])
        self.assertNotIn("correct_index", str(link))

    def test_cross_cohort_explicit_parent_keeps_shared_skill(self):
        result = build_allocation({"banks": []}, [("lesson", 0, {
            "lesson_id": "l", "domain": "oop", "skill_id": "coding.oop",
            "interactive_practice": [raw("f")]})])
        task = result["jagadeesh_question_review_queue"][0]
        self.assertTrue(task["skill_link"]["cross_cohort_explicit_parent"])
        self.assertEqual(task["skill_link"]["skill_id"], "coding.oop")

    def test_conflicting_skills_are_not_selected(self):
        data = [raw("same", skill_id="aptitude.successive_percentage"),
                raw("same", skill_id="aptitude.averages")]
        result = build_allocation({"banks": [scan_bank("a", data[:1]), scan_bank("b", data[1:])]}, [])
        task = result["jagadeesh_question_review_queue"][0]
        self.assertEqual(task["skill_link"]["status"], "hold_conflicting_skill")
        self.assertEqual(task["purpose_plan"], "hold_conflict_review")

    def test_private_check_pairs_only_expose_hashes_and_hold_unknown_skill(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "app/data/intake/experience_v1/content_enrichment_v2_a"
            public = base / "lessons/c.json"
            private = base / "private/c.assessments.json"
            public.parent.mkdir(parents=True)
            private.parent.mkdir()
            public.write_text(json.dumps([{"assessment_id": "a", "planning_id": "p",
                "canonical_skill_id": None, "check": {"id": "a", "prompt": "A question", "response_type": "integer"}}]))
            private.write_text(json.dumps([{"assessment_id": "a", "planning_id": "p",
                "response_type": "integer", "reference_answer": "PRIVATE_KEY"}]))
            pairs = list(load_private_check_pairs(root))
            self.assertNotIn("PRIVATE_KEY", str(pairs))
            result = build_allocation({"banks": []}, [("lesson", 0, {"lesson_id": "l",
                "planning_id": "p", "domain": "c", "skill_id": "coding.variables"})], private_check_pairs=pairs)
            check = result["teja_lesson_review_queue"][0]["historical_check_review"][0]
            self.assertEqual(check["status"], "planning_id_only_skill_unverified")
            self.assertFalse(check["publication_authorized"])

    def test_feature_presence_does_not_export_private_values(self):
        fields = source_feature_presence({"hints": ["PRIVATE_HINT"], "hidden_test_cases": [{"output": "PRIVATE"}],
                                          "explanation": " ", "misconception_tags": []})
        self.assertTrue(fields["hint_material"])
        self.assertTrue(fields["hidden_case_material"])
        self.assertFalse(fields["explanation_material"])
        self.assertFalse(fields["misconception_material"])
        self.assertNotIn("PRIVATE", str(fields))

    def test_locked_totals(self):
        self.assertEqual(sum(LESSON_TARGETS.values()), 2200)
        self.assertEqual(sum(n[0] for n in QUESTION_TARGETS.values()), 7950)
        self.assertEqual(sum(n[1] for n in QUESTION_TARGETS.values()), 7550)

    def test_duplicate_identity_one_task_and_no_automatic_role(self):
        a = scan_bank("a", [raw("same")])
        b = scan_bank("b", [raw("same", assessment_only=True)])
        result = build_allocation({"banks": [a, b]}, [])
        self.assertEqual(result["summary"]["question_source_ids"], 1)
        task = result["jagadeesh_question_review_queue"][0]
        self.assertEqual(len(task["occurrences"]), 2)
        self.assertEqual(task["candidate_role"], "unassigned")
        self.assertIn("repeated_source_identity_review", task["flags"])
        self.assertFalse(task["publication_authorized"])

    def test_embedded_role_collision_is_held_and_parent_link_retained(self):
        f = raw("f", assessment_only=False)
        a = raw("a", assessment_only=True, options=["4", "3"], correct_index=0)
        lesson = {"lesson_id": "l", "planning_id": "p", "domain": "quant",
                  "skill_id": "aptitude.successive_percentage",
                  "interactive_practice": [f], "assessment": [a]}
        reserved = raw("reserved", assessment_only=True, skill_id="aptitude.successive_percentage")
        r = build_allocation({"banks": [scan_bank("reserved", [reserved])]}, [("source.json", 0, lesson)])
        self.assertEqual(r["summary"]["lesson_source_ids"], 1)
        self.assertEqual(r["summary"]["question_source_ids"], 3)
        self.assertEqual(r["summary"]["approved_by_this_report"], 0)
        for q in r["jagadeesh_question_review_queue"]:
            self.assertIn("formative_independent_family_collision", q["flags"])
            if q["question_id"] != "reserved":
                self.assertEqual(q["occurrences"][0]["lesson_id"], "l")
            self.assertEqual(q["purpose_plan"], "hold_conflict_review")
            self.assertNotIn("correct_index", q["occurrences"][0])

    def test_coding_without_explicit_skill_is_not_assigned_dsa(self):
        bank = scan_bank("A", [raw("q", type="coding")])
        result = build_allocation({"banks": [bank]}, [])
        task = result["jagadeesh_question_review_queue"][0]
        self.assertEqual(task["review_group"], "coding_unallocated")
        self.assertIn("allocation_group_unresolved", task["flags"])

    def test_conflicting_skill_metadata_not_silently_resolved(self):
        bank = scan_bank("A", [raw("q", skill_id="coding.variables",
                                    canonical_skill_id="aptitude.successive_percentage")])
        self.assertTrue(bank["items"][0]["skill_metadata_conflict"])
        task = build_allocation({"banks": [bank]}, [])["jagadeesh_question_review_queue"][0]
        self.assertEqual(task["review_group"], "mapping_conflict")

    def test_cohort_extra_not_automatic_other_domain_credit(self):
        r = build_allocation({"banks": []}, [
            ("s", 0, {"lesson_id": "l", "domain": "shared_programming", "skill_id": "coding.variables"})
        ])
        self.assertEqual(r["summary"]["cross_cohort_lesson_sources"], {"shared_programming": 1})
        self.assertEqual(r["summary"]["lesson_cohorts"]["quant"]["raw_count_shortfall"], 338)

    def test_archive_candidates_do_not_override_primary_role_or_count(self):
        primary = scan_bank("A", [raw("q", assessment_only=True, skill_id="aptitude.successive_percentage")])
        historical = [
            ("old", "practice", 0, "verbal", raw("q")),
            ("old", "questions", 1, "verbal", raw("new", type="verbal")),
        ]
        r = build_allocation({"banks": [primary]}, [], historical)
        self.assertEqual(r["summary"]["question_source_ids"], 1)
        self.assertEqual(r["summary"]["all_question_review_ids"], 2)
        self.assertEqual(r["summary"]["historical_only_question_ids"], 1)
        tasks = {q["question_id"]: q for q in r["jagadeesh_question_review_queue"]}
        self.assertEqual(tasks["q"]["candidate_role"], "independent_candidate")
        self.assertEqual(tasks["q"]["review_group"], "quantitative")
        self.assertTrue(tasks["new"]["historical_only"])
        self.assertIn("historical_source_intake_review", tasks["new"]["flags"])
        self.assertFalse(tasks["new"]["publication_authorized"])

    def test_static_archive_never_executes_source(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "archive.py"
            path.write_text("raise RuntimeError('must not execute')\nDATA = [{'id': 'q'}]\n")
            self.assertEqual(_static_assignment(path, "DATA"), [{"id": "q"}])
            path.write_text("DATA = dict(id='q')\n")
            with self.assertRaises(ValueError):
                _static_assignment(path, "DATA")

    def test_packet_paths_are_safe_and_existing_directory_is_not_overwritten(self):
        a = build_allocation({"banks": [scan_bank("A", [raw("q")])]}, [
            ("s", 0, {"lesson_id": "l", "domain": "quant", "skill_id": "aptitude.successive_percentage"})
        ])
        with TemporaryDirectory() as tmp:
            destination = Path(tmp) / "packets"
            index = write_owner_queues(a, destination)
            self.assertEqual({p["owner"] for p in index["packets"]}, {"teja", "jagadeesh"})
            self.assertEqual(sum(p["records"] for p in index["packets"]), 2 + len(a["jagadeesh_skill_gap_review_queue"]))
            self.assertTrue((destination / "index.json").is_file())
            with self.assertRaises(FileExistsError):
                write_owner_queues(a, destination)

    def test_packets_limit_500_and_cover_each_identity_once(self):
        allocation = {"teja_lesson_review_queue": [], "jagadeesh_question_review_queue": [
            {"question_id": f"q{i}", "review_group": "dsa"} for i in range(501)
        ]}
        with TemporaryDirectory() as tmp:
            destination = Path(tmp) / "packets"
            index = write_owner_queues(allocation, destination)
            self.assertEqual([p["records"] for p in index["packets"]], [500, 1])
            import json
            ids = [json.loads(line)["question_id"] for p in index["packets"]
                   for line in (destination / p["path"]).read_text().splitlines()]
            self.assertEqual(len(set(ids)), 501)

    def test_dsa_source_metadata_routes_without_assigning_canonical_skill(self):
        bank = scan_bank("bank", [raw("a", type="coding", topic="Dynamic Programming")])
        result = build_allocation({"banks": [bank]}, [])
        task = result["jagadeesh_question_review_queue"][0]
        self.assertEqual(task["review_group"], "dsa")
        self.assertEqual(task["routing_status"], "source_metadata_review_suggestion")
        self.assertIsNone(task["occurrences"][0]["canonical_skill"])
        self.assertIn("suggested_route_requires_review", task["flags"])

    def test_language_topic_conflict_and_no_title_based_route(self):
        x = source_skill_review({"type": "coding", "topic": "Python Basics", "skill": "arrays"})
        self.assertTrue(x["group_conflict"])
        self.assertIsNone(x["suggested_group"])
        self.assertIsNone(source_skill_review({"type": "coding", "title": "Binary Search", "question": "Sort an array"}))

    def test_legacy_fragment_is_linked_only_to_unique_exact_missing_skill(self):
        row = {"id": "old", "title": "Not used for mapping"}
        r = build_allocation({"banks": []}, [], historical_lesson_fragments=[
            ("old.json", 0, "quantitative_aptitude", "Averages", row),
            ("old.json", 1, "quantitative_aptitude", "Unknown", row),
        ])
        self.assertEqual(r["summary"]["historical_lesson_fragment_sources"], 2)
        self.assertEqual(r["summary"]["historical_fragments_linked_to_gap_review"], 1)
        self.assertEqual(r["summary"]["teja_unmatched_fragment_review_tasks"], 1)
        task = next(x for x in r["teja_missing_skill_review_queue"] if x["canonical_skill_id"] == "aptitude.averages")
        self.assertEqual(task["historical_fragment_candidates"][0]["source_index"], 0)
        self.assertFalse(task["publication_authorized"])

    def test_purpose_plan_never_reuses_formative_as_independent_or_conflicting_family(self):
        f = raw("f", assessment_only=False)
        i = raw("i", assessment_only=True, question="Different check", options=["x", "y"], correct_answer="y")
        u = raw("u", question="Another prompt")
        q = scan_bank("bank", [f, i, u])
        r = build_allocation({"banks": [q]}, [])
        tasks = {t["question_id"]: t for t in r["jagadeesh_question_review_queue"]}
        self.assertEqual(tasks["f"]["purpose_plan"], "formative_candidate_review")
        self.assertEqual(tasks["i"]["purpose_plan"], "independent_candidate_review")
        self.assertIn("independent_exposure_family_and_grade_evidence_required", tasks["i"]["flags"])
        self.assertTrue(tasks["u"]["purpose_plan"].endswith("candidate_review"))
        self.assertEqual(tasks["u"]["candidate_role"], "unassigned")
        self.assertFalse(tasks["u"]["publication_authorized"])

    def test_static_programming_purpose_is_candidate_only(self):
        q = raw("old", type="mcq", skill_id="coding.variables", purpose="retest")
        r = build_allocation({"banks": []}, [], [("app/data/c_questions.py", "C_QUESTIONS", 0, "c", q)])
        task = r["jagadeesh_question_review_queue"][0]
        self.assertEqual(task["review_group"], "programming_ct_pseudocode")
        self.assertEqual(task["candidate_role"], "independent_candidate")
        self.assertEqual(task["occurrences"][0]["declared_source_purpose"], "retest")
        self.assertFalse(task["publication_authorized"])

    def test_known_constructor_literal_arguments_without_execution(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.py"
            path.write_text("raise RuntimeError('never execute')\nPYTHON_PREP_QUESTIONS.extend([_q('id','q','a','ex','loops')])")
            rows = list(_python_prep_literal_arguments(path))
            self.assertEqual(rows[0]["id"], "id")
            self.assertEqual(rows[0]["source_format"], "literal_call_arguments_not_runtime_payload")
            path.write_text("PYTHON_PREP_QUESTIONS.extend([_q('id',danger(),'a','ex','loops')])")
            with self.assertRaises(ValueError):
                list(_python_prep_literal_arguments(path))

    def test_historical_choice_fingerprint_recovers_nested_and_keyed_envelopes(self):
        direct = {"question": "A question", "options": ["first", "second"]}
        keyed = {"question": "A question", "options": {"A": "second", "B": "first"}}
        nested = {"question": "A question", "content": {"question": "A question", "options": ["second", "first"]}}
        self.assertEqual(_choice_family(direct), _choice_family(keyed))
        self.assertEqual(_choice_family(direct), _choice_family(nested))
        self.assertIsNone(_choice_family({"question": "A question", "content": {"question": "Different", "options": ["first", "second"]}}))
        self.assertIsNone(_choice_family({"question": "A question", "options": ["Option 1", "Option 2"]}))

    def test_exact_family_gets_at_most_one_review_representative(self):
        q = scan_bank("bank", [raw("first", assessment_only=False), raw("second")])
        r = build_allocation({"banks": [q]}, [])
        tasks = r["jagadeesh_question_review_queue"]
        self.assertEqual(sum(t["purpose_plan"] == "formative_candidate_review" for t in tasks), 1)
        self.assertEqual(sum(t["purpose_plan"] == "reserve_exact_family_alias" for t in tasks), 1)
        self.assertFalse(any(t["purpose_plan"] == "independent_candidate_review" for t in tasks))
