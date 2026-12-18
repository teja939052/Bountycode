"""Integration tests for the simulated release protocol, no network or credentials."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bountyops_journal import Journal
from bountyops_orchestrator import Orchestrator, SimulatedProvider, Operation, Observation
from bountyops_transaction import STEPS

SHA = "a" * 40


class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "release.sqlite"
        self.journal = Journal(self.path, SHA)
        self.provider = SimulatedProvider()
        self.allowed = set(STEPS)
        self.healthy = set(STEPS)
        self.engine = self.reopen()

    def reopen(self):
        return Orchestrator(Journal(self.path, SHA), self.provider,
                            lambda op: op.step in self.allowed,
                            lambda op, obs: op.step in self.healthy)

    def test_complete_release(self):
        self.assertEqual(self.engine.run().status, "SIMULATION_COMPLETE")
        self.assertEqual(self.journal.snapshot()["count"], 12)
        self.assertEqual(self.provider.writes, [SHA + ":" + step for step in STEPS])

    def test_reopen_complete_no_writes(self):
        self.engine.run()
        self.assertEqual(self.reopen().run().status, "SIMULATION_COMPLETE")
        self.assertEqual(len(self.provider.writes), 4)

    def test_denied_has_no_intent_or_write(self):
        self.allowed.clear()
        self.assertEqual(self.engine.run().status, "AUTHORIZATION_REQUIRED")
        self.assertEqual(self.journal.snapshot()["count"], 0)
        self.assertEqual(self.provider.writes, [])

    def test_step_specific_approval(self):
        self.allowed.remove("backend")
        result = self.engine.run()
        self.assertEqual((result.status, result.step, result.events),
                         ("AUTHORIZATION_REQUIRED", "backend", 6))
        self.assertEqual(len(self.provider.writes), 2)

    def test_falsey_verifier_rejects(self):
        self.engine.verify = lambda op, obs: 1
        self.assertEqual(self.engine.run().status, "VERIFICATION_FAILED")
        self.assertEqual(self.journal.snapshot()["count"], 2)

    def test_intent_durable_before_write(self):
        original = self.provider.apply
        def checked(operation):
            state = Journal(self.path, SHA).state()
            self.assertEqual(state.phase, "INTENT")
            self.assertEqual(state.operation_id, operation.key)
            return original(operation)
        with patch.object(self.provider, "apply", side_effect=checked):
            self.assertEqual(self.engine.run().status, "SIMULATION_COMPLETE")

    def test_lost_response_reconciled_without_second_write(self):
        self.provider.fail_after.add("backend")
        self.assertEqual(self.engine.run().status, "RECONCILIATION_REQUIRED")
        self.assertEqual(self.journal.state().phase, "INTENT")
        self.assertEqual(self.reopen().run().status, "SIMULATION_COMPLETE")
        self.assertEqual(len(self.provider.writes), 4)

    def test_lost_request_not_retried(self):
        self.provider.fail_before.add("staging")
        self.assertEqual(self.engine.run().status, "RECONCILIATION_REQUIRED")
        self.provider.fail_before.clear()
        self.assertEqual(self.reopen().run().status, "RECONCILIATION_REQUIRED")
        self.assertEqual(len(self.provider.writes), 1)
        self.assertEqual(self.journal.snapshot()["count"], 1)

    def test_verification_blocks_next_write(self):
        self.healthy.remove("staging")
        self.assertEqual(self.engine.run().status, "VERIFICATION_FAILED")
        self.assertEqual(self.provider.writes, [SHA + ":staging"])
        self.assertEqual(self.journal.state().phase, "ACKNOWLEDGED")
        self.healthy.add("staging")
        self.assertEqual(self.reopen().run().status, "SIMULATION_COMPLETE")
        self.assertEqual(len(self.provider.writes), 4)

    def test_foreign_observation_rejected(self):
        self.provider.fail_before.add("staging")
        self.engine.advance()
        op = Operation(SHA, "staging")
        self.provider.observations[op.key] = Observation(Operation("b"*40, "staging"), "foreign")
        self.assertEqual(self.reopen().run().status, "RECONCILIATION_REQUIRED")
        self.assertEqual(self.journal.snapshot()["count"], 1)

    def test_changed_identity_after_ack(self):
        self.engine.advance()
        op = Operation(SHA, "staging")
        self.provider.observations[op.key] = Observation(op, "other")
        self.assertEqual(self.reopen().run().status, "OBSERVATION_MISMATCH")
        self.assertEqual(self.journal.snapshot()["count"], 2)

    def test_missing_observation_after_ack(self):
        self.engine.advance()
        self.provider.observations.clear()
        self.assertEqual(self.reopen().run().status, "OBSERVATION_MISMATCH")
        self.assertEqual(len(self.provider.writes), 1)

    def test_conflicting_writer_cannot_apply(self):
        original = self.journal.append
        engine = Orchestrator(self.journal, self.provider, lambda op: True, lambda op, obs: True)
        def stale(event, *, expected_count):
            original(event, expected_count=expected_count)
            raise ValueError("Stale journal writer")
        with patch.object(self.journal, "append", side_effect=stale):
            with self.assertRaisesRegex(ValueError, "Stale"):
                engine.advance()
        self.assertEqual(self.provider.writes, [])

    def test_arbitrary_provider_rejected(self):
        with self.assertRaises(TypeError):
            Orchestrator(self.journal, object(), lambda op: True, lambda op, obs: True)

    def test_verifier_exception_does_not_advance(self):
        self.engine.advance()
        with patch.object(self.engine, "verify", side_effect=RuntimeError("unavailable")):
            with self.assertRaises(RuntimeError):
                self.engine.advance()
        self.assertEqual(self.journal.snapshot()["count"], 2)
        self.assertEqual(len(self.provider.writes), 1)


if __name__ == "__main__":
    unittest.main()
