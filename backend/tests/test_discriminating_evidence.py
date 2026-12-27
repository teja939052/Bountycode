"""Pure unit tests for cross-domain evidence policies and draft catalog."""
import unittest
from dataclasses import replace

from app.services.discriminating_evidence import Evidence, State, classify, can_resolve, next_action
from app.data.discriminating_probes import MODELS, PROBES, REPAIR_PROBES, RETENTION_PROBES, ALL_PROBES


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
        self.assertEqual(len(MODELS), 23)
        self.assertEqual(len(PROBES), 69)
        self.assertEqual(len(REPAIR_PROBES), 23)
        self.assertEqual(len(RETENTION_PROBES), 23)
        self.assertEqual(len(ALL_PROBES), 115)
        self.assertEqual(set(MODELS), set(REPAIR_PROBES))
        self.assertEqual(set(MODELS), set(RETENTION_PROBES))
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


class TestReleaseBridge(unittest.TestCase):
    def test_review_candidates_and_live_gate(self):
        import json
        from pathlib import Path
        from app.services.question_release import digest, resolve_release, public_question
        from app.services.skill_taxonomy import is_canonical
        from app.services.released_diagnostic_evidence import observation_for_release, summarize, matched_probe

        bank = Path(__file__).resolve().parents[1] / "app/data/releases/discriminating_review_candidates.json"
        data = json.loads(bank.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "UNVERIFIED_UNPUBLISHED")
        self.assertEqual(len(data["questions"]), 85)
        for raw in data["questions"]:
            with self.subTest(question=raw["id"]):
                self.assertTrue(is_canonical(raw["skill_id"]))
                metadata = {
                    "question_id": raw["id"], "trust_status": "TRUSTED",
                    "serving_status": "PUBLISHED", "is_active": True,
                    "content_version": "1", "content_hash": digest(raw),
                    "canonical_skill_id": raw["skill_id"], "estimated_minutes": 2,
                }
                self.assertIsNone(resolve_release(raw, {**metadata, "trust_status":"UNVERIFIED"}))
                self.assertIsNone(resolve_release(raw, {**metadata, "serving_status":"UNPUBLISHED"}))
                self.assertIsNone(resolve_release(raw, {**metadata, "content_hash":"bad"}))
                released = resolve_release(raw, metadata)
                self.assertIsNotNone(released)
                self.assertNotIn("correct_index", public_question(released))
                self.assertNotIn("repair_activity", public_question(released))
                self.assertIsNone(observation_for_release(raw, "0", "u", raw["skill_id"]))
                for index, option in enumerate(released["options"]):
                    observation = observation_for_release(released, str(index), "u", raw["skill_id"])
                    if raw["diagnostic_purpose"] == "repair":
                        self.assertIsNone(observation)
                        self.assertEqual(matched_probe(released, raw["skill_id"]), ALL_PROBES[raw["id"]])
                    else:
                        self.assertIsNotNone(observation)
                        self.assertEqual(observation.outcome, ALL_PROBES[raw["id"]].grade(option))
                self.assertIsNone(observation_for_release(released, "99", "u", raw["skill_id"]))
                self.assertIsNone(observation_for_release({**released, "question":"changed"}, "0", "u", raw["skill_id"]))

    def test_targeted_repair_requires_confirmation(self):
        from app.services.released_diagnostic_evidence import summarize
        model = MODELS["prog.scalar_copy"]
        first = Evidence("u", model.suggested_skill_id, model.id, model.probes[0].id, "1",
                         "supporting", "diagnostic", True, True, True, True)
        second = replace(first, question_id=model.probes[1].id)
        self.assertNotIn("repair_activity", summarize("u", model.suggested_skill_id, model.id, [first]))
        self.assertIn("repair_activity", summarize("u", model.suggested_skill_id, model.id, [first, second]))
