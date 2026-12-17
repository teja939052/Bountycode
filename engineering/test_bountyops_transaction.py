"""Unit tests for the pure transaction reducer; no provider operations."""
import unittest
from bountyops_transaction import Transaction, transition, replay, STEPS

SHA = "a" * 40


def events():
    for step in STEPS:
        op = f"{SHA}:{step}"
        yield {"event": "intent", "operation_id": op}
        yield {"event": "ack", "operation_id": op, "observed_id": step + "-id"}
        yield {"event": "verified", "operation_id": op, "observed_id": step + "-id"}


class TransactionTests(unittest.TestCase):
    def test_complete_replay(self):
        self.assertEqual(replay(SHA, list(events())).phase, "COMPLETE")

    def test_interrupted_intent(self):
        state = replay(SHA, list(events())[:1])
        self.assertTrue(state.requires_reconciliation)

    def test_ack_not_verified(self):
        state = replay(SHA, list(events())[:2])
        self.assertEqual(state.step, "staging")
        self.assertEqual(state.phase, "ACKNOWLEDGED")

    def test_every_prefix_replays_deterministically(self):
        log = list(events())
        for i in range(len(log) + 1):
            self.assertEqual(replay(SHA, log[:i]), replay(SHA, log[:i]))

    def test_duplicate_intent_rejected(self):
        e = list(events())[0]
        with self.assertRaises(ValueError):
            replay(SHA, [e, e])

    def test_out_of_order_rejected(self):
        with self.assertRaises(ValueError):
            replay(SHA, list(events())[1:2])

    def test_wrong_operation_rejected(self):
        with self.assertRaises(ValueError):
            transition(Transaction(SHA), "intent", operation_id=SHA + ":frontend")

    def test_wrong_observation_rejected(self):
        state = replay(SHA, list(events())[:2])
        with self.assertRaises(ValueError):
            transition(state, "verified", operation_id=state.operation_id, observed_id="wrong")

    def test_terminal_rejects_events(self):
        with self.assertRaises(ValueError):
            transition(replay(SHA, list(events())), "intent")

    def test_invalid_commit_rejected(self):
        with self.assertRaises(ValueError):
            Transaction("bad")

    def test_missing_ack_identity_rejected(self):
        state = replay(SHA, list(events())[:1])
        with self.assertRaises(ValueError):
            transition(state, "ack", operation_id=state.operation_id)

    def test_original_state_unchanged(self):
        state = Transaction(SHA)
        transition(state, **list(events())[0])
        self.assertEqual(state.phase, "READY")


if __name__ == "__main__":
    unittest.main()
