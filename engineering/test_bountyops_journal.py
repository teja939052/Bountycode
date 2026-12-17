"""Local journal durability and integrity tests; no provider calls."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from bountyops_journal import Journal

SHA = "a" * 40
OP = SHA + ":staging"
INTENT = {"event": "intent", "operation_id": OP}
ACK = {"event": "ack", "operation_id": OP, "observed_id": "deployment-1"}
VERIFIED = {"event": "verified", "operation_id": OP, "observed_id": "deployment-1"}


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "transaction.sqlite"
        self.journal = Journal(self.path, SHA)

    def test_empty(self):
        self.assertEqual(self.journal.snapshot()["count"], 0)
        self.assertEqual(self.journal.state().phase, "READY")

    def test_restart_retains_intent(self):
        self.journal.append(INTENT, expected_count=0)
        self.assertTrue(Journal(self.path, SHA).state().requires_reconciliation)

    def test_restart_retains_ack(self):
        self.journal.append(INTENT, expected_count=0)
        self.journal.append(ACK, expected_count=1)
        self.assertEqual(Journal(self.path, SHA).state().phase, "ACKNOWLEDGED")

    def test_verified_advances(self):
        for i, event in enumerate((INTENT, ACK, VERIFIED)):
            self.journal.append(event, expected_count=i)
        self.assertEqual(Journal(self.path, SHA).state().step, "main")

    def test_stale_writer_rejected(self):
        other = Journal(self.path, SHA)
        self.journal.append(INTENT, expected_count=0)
        with self.assertRaises(ValueError):
            other.append(INTENT, expected_count=0)
        self.assertEqual(other.snapshot()["count"], 1)

    def test_illegal_transition_not_committed(self):
        with self.assertRaises(ValueError):
            self.journal.append(ACK, expected_count=0)
        self.assertEqual(self.journal.snapshot()["count"], 0)

    def test_candidate_mismatch(self):
        with self.assertRaises(ValueError):
            Journal(self.path, "b" * 40)

    def test_payload_corruption_detected(self):
        self.journal.append(INTENT, expected_count=0)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE events SET payload='{}'")
        with self.assertRaises(ValueError):
            self.journal.state()

    def test_sequence_gap_detected(self):
        self.journal.append(INTENT, expected_count=0)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE events SET seq=2")
        with self.assertRaises(ValueError):
            self.journal.state()

    def test_private_file(self):
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_insecure_permissions_rejected(self):
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            Journal(self.path, SHA)

    def test_head_changes(self):
        before = self.journal.snapshot()["head"]
        self.journal.append(INTENT, expected_count=0)
        self.assertNotEqual(before, self.journal.snapshot()["head"])


if __name__ == "__main__":
    unittest.main()
