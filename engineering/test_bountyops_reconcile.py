"""Synthetic reconciliation cases; no provider credentials or network required."""
import copy
import unittest

from bountyops_reconcile import reconcile

OLD = "a" * 40
NEW = "b" * 40


def deployment(name, commit=OLD):
    return {"id": name, "commit": commit}


def fixture():
    old = {k: deployment(k) for k in ("render", "frontend", "staging")}
    journal = {"schema": 1, "commit": NEW, "previous": old,
               "phase": "STOPPED_REVIEW_REQUIRED",
               "events": [{"phase": "BACKEND_INTENT"}]}
    audit = {"schema": 1, "phase": "AUDIT_PASSED",
             "deployments": copy.deepcopy(old)}
    return journal, audit


class ReconciliationTests(unittest.TestCase):
    def test_403_like_interruption_does_not_authorize_retry(self):
        j, a = fixture()
        r = reconcile(j, a)
        self.assertEqual(r["status"], "PREVIOUS_PRODUCTION_OBSERVED")
        self.assertEqual(r["unacknowledged_intents"], ["BACKEND"])
        self.assertFalse(r["retry_authorized"])
        self.assertFalse(r["release_authorized"])

    def test_partial_deployment_requires_review(self):
        j, a = fixture()
        a["deployments"]["render"] = deployment("new-backend", NEW)
        r = reconcile(j, a)
        self.assertFalse(r["production_aligned"])
        self.assertEqual(r["status"], "MANUAL_REVIEW_REQUIRED")

    def test_completed_release_observed_not_authorized(self):
        j, a = fixture()
        j["events"].append({"phase": "BACKEND_REQUESTED"})
        j["phase"] = "RELEASE_SMOKE_PASSED"
        for k in ("render", "frontend"):
            a["deployments"][k] = deployment("new-" + k, NEW)
        r = reconcile(j, a)
        self.assertEqual(r["status"], "CANDIDATE_LIVE_OBSERVED")
        self.assertFalse(r["release_authorized"])

    def test_unacknowledged_frontend_remains_ambiguous(self):
        j, a = fixture()
        j["events"] += [{"phase": "BACKEND_REQUESTED"}, {"phase": "FRONTEND_INTENT"}]
        for k in ("render", "frontend"):
            a["deployments"][k] = deployment("new-" + k, NEW)
        r = reconcile(j, a)
        self.assertEqual(r["status"], "MANUAL_REVIEW_REQUIRED")
        self.assertEqual(r["unacknowledged_intents"], ["FRONTEND"])

    def test_failed_audit_rejected(self):
        j, a = fixture()
        a["phase"] = "STOPPED_REVIEW_REQUIRED"
        with self.assertRaises(ValueError):
            reconcile(j, a)

    def test_invalid_commit_rejected(self):
        j, a = fixture()
        a["deployments"]["render"]["commit"] = "bad"
        with self.assertRaises(ValueError):
            reconcile(j, a)

    def test_same_commit_different_id_is_not_unchanged(self):
        j, a = fixture()
        a["deployments"]["render"]["id"] = "other"
        self.assertFalse(reconcile(j, a)["production_unchanged"])


if __name__ == "__main__":
    unittest.main()
