import unittest
from collections import Counter
from dataclasses import replace
from datetime import date
from app.services.curriculum_sequence import build_sequence, reference_signal, STAGES
from app.services.skill_taxonomy import all_canonical_ids
from app.services.prerequisite_graph import SKILL_PREREQUISITES
from app.services.study_horizon import scope_skills
from app.services.subject_catalog import summarize_subject
from app.services.preparation_schedule import Candidate, PlanningContext, schedule_day
from app.services.adaptive_action_planner import score_action


class SequenceTests(unittest.TestCase):
    def test_complete_and_topological(self):
        rows = build_sequence()
        self.assertEqual(set(rows), set(all_canonical_ids()))
        self.assertEqual(list(range(1, len(rows) + 1)), [r["rank"] for r in rows.values()])
        for sid, node in rows.items():
            for dep in SKILL_PREREQUISITES.get(sid, {}).get("prerequisites", ()):
                self.assertLess(rows[dep]["rank"], node["rank"])
                self.assertLessEqual(STAGES.index(rows[dep]["stage"]), STAGES.index(node["stage"]))
        for subject, total in Counter(s.split(".")[0] for s in rows).items():
            self.assertEqual(list(range(1, total+1)), [r["subject_rank"] for s,r in rows.items() if s.startswith(subject+".")])

    def test_reference_counts_distinct_records_and_known_company_tags(self):
        sid = "aptitude.percentage_fundamentals"
        a = {"id":"a", "canonical_skill":sid, "companies":["tcs","unknown"]}
        b = {"id":"b", "canonical_skill":sid, "companies":["infosys","tcs"]}
        inv = {"a":(a,None,None), "dup":(a,None,None), "b":(b,None,None)}
        self.assertEqual(reference_signal(inv, ("tcs","infosys"))[sid], (2,2))
        seq = build_sequence(inv, ("tcs","infosys"))
        self.assertEqual(seq[sid]["reference_records"], 2)
        self.assertEqual(seq[sid]["source_company_tags"], 2)
        self.assertEqual(seq, build_sequence(dict(reversed(list(inv.items()))), ("tcs","infosys")))

    def test_signal_promotes_breadth_without_breaking_prereqs(self):
        base = build_sequence()
        sid = next(s for s,r in base.items() if r["stage"]=="breadth")
        source = {"x":({"id":"x","canonical_skill":sid,"companies":["a","b"]},None,None)}
        seq = build_sequence(source, ("a","b"))
        self.assertEqual(seq[sid]["stage"], "models")
        for dep in SKILL_PREREQUISITES.get(sid, {}).get("prerequisites", ()):
            self.assertLess(seq[dep]["rank"], seq[sid]["rank"])

    def test_scope_respects_selected_languages_and_goal(self):
        scope = scope_skills({"preparation_goal":"placements","language":"java","additional_languages":["c"]})
        self.assertTrue(any(s.startswith("java.") for s in scope))
        self.assertTrue(any(s.startswith("c.") for s in scope))
        self.assertFalse(any(s.startswith(("python.","cpp.")) for s in scope))
        self.assertTrue(any(s.startswith("aptitude.") for s in scope))
        foundations = scope_skills({"preparation_goal":"foundations","language":"java"})
        self.assertFalse(any(s.startswith("aptitude.") for s in foundations))
        self.assertTrue(foundations <= set(build_sequence()))

    def test_subject_uses_same_order_without_releases(self):
        seq = build_sequence()
        for domain in ("aptitude","reasoning","verbal"):
            rows = summarize_subject(domain, [], seq)["skills"]
            self.assertEqual([r["skill_id"] for r in rows], [sid for sid in seq if sid.startswith(domain+".")])
            self.assertTrue(all(r["released_questions"]==0 for r in rows))

    def test_priority_preference_does_not_override_release_prereqs_or_budget(self):
        a = Candidate("a","coding.variables","coding","lesson","a","v1",15,"TRUSTED","PUBLISHED",True,True,.9,.9)
        b = replace(a,action_id="b",content_id="b",curriculum_priority=1.)
        bad = replace(a,action_id="c",content_id="c",curriculum_priority=1.,prerequisites_met=False)
        draft = replace(a,action_id="d",content_id="d",curriculum_priority=1.,serving_status="DRAFT")
        context = PlanningContext(date(2026,12,29),15,"python",{})
        plan = schedule_day(context,[a,b,bad,draft],score_action=score_action)
        self.assertEqual(plan.next_action_id,"b")
        self.assertEqual(plan.scheduled_minutes,15)
        self.assertIn("c",plan.excluded)
        self.assertIn("d",plan.excluded)
