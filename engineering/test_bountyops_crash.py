"""Process-level crash and concurrent writer experiments on disposable journals."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bountyops_journal import Journal

SHA = "a" * 40
OP = SHA + ":staging"
INTENT = {"event": "intent", "operation_id": OP}
ACK = {"event": "ack", "operation_id": OP, "observed_id": "deployment-1"}

CHILD = r"""
import os, sys, sqlite3
from bountyops_journal import Journal
path, sha, mode = sys.argv[1:]
op = sha + ":staging"
event = {"event": "intent", "operation_id": op}
if mode == "uncommitted":
    db = sqlite3.connect(path)
    db.execute("BEGIN IMMEDIATE")
    db.execute("INSERT INTO events VALUES (1, '{}', 'invalid')")
    os._exit(73)
j = Journal(path, sha)
if mode == "race":
    print("READY", flush=True)
    if sys.stdin.readline().strip() != "GO":
        sys.exit(3)
    try:
        j.append(event, expected_count=0)
    except ValueError as exc:
        if str(exc) != "Stale journal writer":
            raise
        sys.exit(2)
    sys.exit(0)
j.append(event, expected_count=0)
if mode == "ack":
    j.append({"event": "ack", "operation_id": op,
              "observed_id": "deployment-1"}, expected_count=1)
os._exit(73)
"""


class CrashTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "journal.sqlite"
        self.journal = Journal(self.path, SHA)
        self.cwd = Path(__file__).resolve().parent

    def child(self, mode):
        return [sys.executable, "-c", CHILD, str(self.path), SHA, mode]

    def crash(self, mode):
        result = subprocess.run(self.child(mode), cwd=self.cwd,
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 73, result.stderr)

    def test_uncommitted_write_rolled_back(self):
        self.crash("uncommitted")
        self.assertEqual(self.journal.snapshot()["count"], 0)
        self.journal.append(INTENT, expected_count=0)

    def test_committed_intent_survives_abrupt_exit(self):
        self.crash("intent")
        state = Journal(self.path, SHA).snapshot()
        self.assertEqual(state["count"], 1)
        self.assertTrue(state["state"].requires_reconciliation)

    def test_ack_survives_without_verification(self):
        self.crash("ack")
        state = Journal(self.path, SHA).snapshot()
        self.assertEqual(state["count"], 2)
        self.assertEqual(state["state"].phase, "ACKNOWLEDGED")
        self.assertEqual(state["state"].step, "staging")

    def test_duplicate_after_crash_rejected(self):
        self.crash("intent")
        with self.assertRaises(ValueError):
            self.journal.append(INTENT, expected_count=1)
        self.assertEqual(self.journal.snapshot()["count"], 1)

    def test_two_processes_only_one_append(self):
        # Both processes submit the same expected journal revision.
        # No timing-dependent assertion about which process wins.
        processes = []
        try:
            for _ in range(2):
                p = subprocess.Popen(self.child("race"), cwd=self.cwd,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)
                processes.append(p)
            for p in processes:
                p.stdin.write("GO\n")
                p.stdin.flush()
            results = []
            for p in processes:
                out, err = p.communicate(timeout=20)
                self.assertIn(p.returncode, (0, 2), err)
                self.assertIn("READY", out)
                results.append(p.returncode)
            self.assertEqual(sorted(results), [0, 2])
            self.assertEqual(self.journal.snapshot()["count"], 1)
        finally:
            for p in processes:
                if p.poll() is None:
                    p.kill()
                p.communicate()


if __name__ == "__main__":
    unittest.main()
