"""Allocation is a review queue, never an authoritative release or a new bank."""
from unittest import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.content_allocation import LESSON_TARGETS, QUESTION_TARGETS, build_allocation, _static_assignment, write_owner_queues
from scripts.release_preflight import scan_bank


def raw(qid, **kw):
    q = {"id": qid, "type": "aptitude", "question": "What is 2 + 2?", "options": ["3", "4"],
         "correct_index": 1, "correct_answer": "4", "topic": "arithmetic", "difficulty": "easy"}
    q.update(kw)
    return q


class AllocationTests(TestCase):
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
        r = build_allocation({"banks": []}, [("source.json", 0, lesson)])
        self.assertEqual(r["summary"]["lesson_source_ids"], 1)
        self.assertEqual(r["summary"]["question_source_ids"], 2)
        self.assertEqual(r["summary"]["approved_by_this_report"], 0)
        for q in r["jagadeesh_question_review_queue"]:
            self.assertIn("formative_independent_family_collision", q["flags"])
            self.assertEqual(q["occurrences"][0]["lesson_id"], "l")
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
            self.assertEqual(sum(p["records"] for p in index["packets"]), 2)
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
