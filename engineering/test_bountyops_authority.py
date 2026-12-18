import hashlib
import unittest
import tempfile
from pathlib import Path

from bountyops_journal import Journal
from bountyops_orchestrator import Orchestrator, SimulatedProvider

from bountyops_authority import EvidenceAuthority, Subject, STAGES, MAX_AGE, allowed_action

KEY = b"fixture-key-not-for-production!!" * 2
SUBJECT = Subject("a"*40, "b"*64, "c"*32)
NOW = 10000


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.authority = EvidenceAuthority(KEY)
        self.reports = {stage: stage.encode() for stage in STAGES}
        self.envelopes = [self.sign(stage) for stage in STAGES]

    def sign(self, stage, status="PASS", time=NOW, subject=SUBJECT):
        return self.authority.attest(subject, stage, status,
                                     hashlib.sha256(self.reports[stage]).hexdigest(),
                                     issued_at=time)

    def verdict(self):
        return self.authority.evaluate(SUBJECT, self.envelopes, self.reports, now=NOW)

    def blocked(self):
        self.assertEqual(self.verdict().status, "BLOCKED")
        self.assertFalse(self.verdict().release_authorized)

    def test_complete_evidence(self):
        result = self.verdict()
        self.assertEqual(result.status, "EVIDENCE_ACCEPTED")
        self.assertFalse(result.release_authorized)

    def test_missing_stage(self):
        self.envelopes.pop()
        self.blocked()

    def test_duplicate_stage(self):
        self.envelopes.append(self.envelopes[0])
        self.blocked()

    def test_failed_stage(self):
        self.envelopes[0] = self.sign(STAGES[0], "FAIL")
        self.blocked()

    def test_payload_tampering(self):
        self.envelopes[0] = self.sign(STAGES[0], "FAIL")
        self.envelopes[0]["payload"]["status"] = "PASS"
        self.blocked()

    def test_wrong_key(self):
        self.authority = EvidenceAuthority(b"x"*32)
        self.blocked()

    def test_other_commit(self):
        self.envelopes[0] = self.sign(STAGES[0], subject=Subject("d"*40, "b"*64, "c"*32))
        self.blocked()

    def test_other_artifact(self):
        self.envelopes[0] = self.sign(STAGES[0], subject=Subject("a"*40, "d"*64, "c"*32))
        self.blocked()

    def test_other_run(self):
        self.envelopes[0] = self.sign(STAGES[0], subject=Subject("a"*40, "b"*64, "d"*32))
        self.blocked()

    def test_expired(self):
        self.envelopes[0] = self.sign(STAGES[0], time=NOW-MAX_AGE-1)
        self.blocked()

    def test_future(self):
        self.envelopes[0] = self.sign(STAGES[0], time=NOW+1)
        self.blocked()

    def test_report_changed(self):
        self.reports[STAGES[0]] = b"changed"
        self.blocked()

    def test_missing_report(self):
        self.reports.pop(STAGES[0])
        self.blocked()

    def test_unexpected_report(self):
        self.reports["untrusted"] = b"unexpected"
        self.blocked()

    def test_malformed_mac(self):
        self.envelopes[0]["mac"] = None
        self.blocked()

    def test_extra_payload_field(self):
        self.envelopes[0]["payload"]["extra"] = "secret"
        self.blocked()
        self.assertNotIn("secret", str(self.verdict()))

    def test_short_key_rejected(self):
        with self.assertRaises(ValueError):
            EvidenceAuthority(b"short")

    def test_implementer_cannot_attest(self):
        self.assertTrue(allowed_action("implementer", "propose_patch"))
        self.assertFalse(allowed_action("implementer", "attest_evidence"))
        self.assertFalse(allowed_action("implementer", "evaluate_evidence"))

    def test_verifier_cannot_mutate(self):
        self.assertTrue(allowed_action("verifier", "attest_evidence"))
        self.assertFalse(allowed_action("verifier", "propose_patch"))
        self.assertFalse(allowed_action("verifier", "simulate_release"))

    def test_no_role_can_deploy_production(self):
        for role in ("implementer", "verifier", "controller", "unknown"):
            self.assertFalse(allowed_action(role, "deploy_production"))

    def test_unknown_role_or_action(self):
        self.assertFalse(allowed_action("unknown", "attest_evidence"))
        self.assertFalse(allowed_action("controller", "unknown"))
        self.assertFalse(allowed_action([], "attest_evidence"))

    def test_simulated_controller_blocks_unverified_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            provider = SimulatedProvider()
            journal = Journal(Path(directory) / "journal.sqlite", SUBJECT.commit)
            engine = Orchestrator(journal, provider,
                lambda op: allowed_action("controller", "simulate_release")
                and self.verdict().status == "EVIDENCE_ACCEPTED",
                lambda op, obs: self.verdict().status == "EVIDENCE_ACCEPTED")
            self.reports[STAGES[0]] = b"tampered"
            self.assertEqual(engine.run().status, "AUTHORIZATION_REQUIRED")
            self.assertEqual(provider.writes, [])
            self.reports[STAGES[0]] = STAGES[0].encode()
            self.assertEqual(engine.run().status, "SIMULATION_COMPLETE")

    def test_invalid_subject(self):
        with self.assertRaises(ValueError):
            Subject("bad", "b"*64, "c"*32)


if __name__ == "__main__":
    unittest.main()
