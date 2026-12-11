"""Pure unit tests for cross-domain evidence policies and draft catalog."""
import unittest
from dataclasses import replace

from app.services.discriminating_evidence import Evidence, State, classify, can_resolve, next_action
from app.data.discriminating_probes import MODELS, PROBES


class TestEvidence(unittest.TestCase):
    def setUp(self):
        self.a = Evidence("learner", "skill", "model", "q1", "1",
                          "supporting", "diagnostic", True, True, True, True)
        self.b = replace(self.a, question_id="q2")
        self.r = replace(self.a, question_id="q3", purpose="transfer", outcome="correct")

    def classify(self, *rows):
        return classify("learner", "skill", "model", rows)

    def resolve(self, row, state=State.CONFIRMED, exposed=(), repaired=True):
        return can_resolve("learner", "skill", "model", state, {"q1","q2"},
                           set(exposed), row, repair_completed=repaired)

    def test_distinct_support(self):
        self.assertEqual(self.classify(self.a, self.a), State.SUPPORTING)
        self.assertEqual(self.classify(self.a, self.b), State.CONFIRMED)

    def test_conflicts(self):
        self.assertEqual(self.classify(self.a, replace(self.b, outcome="correct")), State.CONFLICTING)
        self.assertEqual(self.classify(self.a, replace(self.a, outcome="correct")), State.CONFLICTING)

    def test_ineligible(self):
        for field, value in [
            ("learner_id","other"), ("skill_id","other"), ("misconception_id","other"),
            ("server_graded",False), ("independent",False), ("trusted",False),
            ("published",False), ("content_version",""), ("purpose","transfer"),
        ]:
            with self.subTest(field=field):
                self.assertEqual(self.classify(replace(self.a, **{field:value})), State.UNKNOWN)

    def test_correct_and_other(self):
        self.assertEqual(self.classify(replace(self.a, outcome="correct")), State.NOT_SUPPORTED)
        self.assertEqual(self.classify(replace(self.a, outcome="other")), State.UNKNOWN)

    def test_resolution(self):
        self.assertTrue(self.resolve(self.r))
        self.assertFalse(self.resolve(self.r, repaired=False))
        self.assertFalse(self.resolve(self.r, state=State.SUPPORTING))
        self.assertFalse(self.resolve(self.r, exposed={"q3"}))
        self.assertFalse(self.resolve(replace(self.r, question_id="q1")))
        for field, value in [("independent",False), ("published",False), ("trusted",False),
                             ("server_graded",False), ("outcome","other"), ("learner_id","other"),
                             ("skill_id","other"), ("misconception_id","other")]:
            with self.subTest(field=field):
                self.assertFalse(self.resolve(replace(self.r, **{field:value})))

    def test_actions(self):
        self.assertEqual(next_action(State.CONFIRMED), "targeted_repair")
        self.assertEqual(next_action(State.CONFIRMED, resolved=True), "schedule_retention")

    def test_catalog(self):
        self.assertEqual(len(MODELS), 17)
        self.assertEqual(len(PROBES), 51)
        for code, model in MODELS.items():
            with self.subTest(code=code):
                self.assertEqual(len(model.probes), 3)
                self.assertEqual([p.purpose for p in model.probes], ["diagnostic","diagnostic","transfer"])
                for probe in model.probes:
                    self.assertEqual(probe.trust_status, "draft")
                    self.assertEqual(probe.publication_status, "unpublished")
                    self.assertEqual(len({probe.correct, probe.misconception, probe.other}), 3)
                    self.assertEqual(probe.grade(probe.correct), "correct")
                    self.assertEqual(probe.grade(probe.misconception), "supporting")
                    self.assertEqual(probe.grade(probe.other), "other")
                    with self.assertRaises(ValueError):
                        probe.grade("not a valid option")
