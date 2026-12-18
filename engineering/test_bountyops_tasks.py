import hashlib
import os
import subprocess
import sys
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bountyops_sandbox import SandboxResult
from bountyops_tasks import Task, WorkflowPlan, TaskJournal, TaskEngine, _operation
from bountyops_verifier import Case, Plan

KEY = b"k"*32
CHECKS = Plan((Case.build("one", 1, 2), Case.build("two", 2, 4)))
SOURCE = "def solve(x): return x*2"
BAD = "def solve(x): return 0"


def plan(*tasks):
    return WorkflowPlan("a"*40, "b"*32, tasks)


def task(name, dependencies=(), attempts=2):
    return Task(name, f"Implement {name}", CHECKS, dependencies, attempts)


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "tasks.sqlite"
        self.plan = plan(task("second", ("first",)), task("first"))
        self.journal = TaskJournal(self.path, self.plan, KEY)
        self.requests = []

    def engine(self, source=SOURCE):
        def propose(request):
            self.requests.append(request)
            return source(request) if callable(source) else source
        return TaskEngine(self.journal, propose, KEY)

    def simulate(self, engine, *, bad=False, infra=False):
        # Inject sandbox observations only; the genuine verifier and journal
        # independently create, authenticate, and validate evidence.
        patches = []
        for verifier in engine._verifiers.values():
            probe = patch.object(verifier._sandbox, "probe",
                                 return_value=SandboxResult("ISOLATION_PROBE_PASSED"))
            probe.start()
            patches.append(probe)
            def execute(wrapper):
                output = b"0" if bad or BAD in wrapper else (
                    b"2" if "loads(b'1')" in wrapper else b"4")
                return SandboxResult("BLOCKED" if infra else "EXECUTED", output,
                                     returncode=0, source_sha256=hashlib.sha256(wrapper.encode()).hexdigest())
            run = patch.object(verifier._sandbox, "run", side_effect=execute)
            run.start()
            patches.append(run)
        for p in patches:
            self.addCleanup(p.stop)
        return engine

    def test_dependency_order_and_complete(self):
        engine = self.simulate(self.engine())
        outcome = engine.run()
        self.assertEqual(outcome.status, "WORKFLOW_COMPLETE")
        self.assertFalse(outcome.release_authorized)
        self.assertEqual([r.task_id for r in self.requests], ["first", "second"])
        states, count = self.journal.snapshot()
        self.assertEqual(count, 6)
        self.assertTrue(all(s.phase == "VERIFIED" for s in states.values()))

    def test_default_sandbox_blocks_without_retry(self):
        outcome = self.engine().run()
        self.assertEqual(outcome.status, "REVIEW_REQUIRED")
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.journal.snapshot()[0]["first"].phase, "REVIEW")

    def test_bounded_repair_then_success(self):
        engine = self.simulate(self.engine(lambda r: BAD if r.attempt == 1 else SOURCE))
        self.assertEqual(engine.run().status, "WORKFLOW_COMPLETE")
        self.assertEqual([(r.task_id,r.attempt) for r in self.requests],
                         [("first",1),("first",2),("second",1),("second",2)])
        self.assertEqual(self.requests[1].previous_source, BAD)
        self.assertEqual(self.requests[1].previous_reason, "TEST_MISMATCH")

    def test_exhaustion_blocks_dependents(self):
        outcome = self.simulate(self.engine(), bad=True).run()
        self.assertEqual(outcome.status, "ATTEMPTS_EXHAUSTED")
        self.assertEqual([r.task_id for r in self.requests], ["first","first"])
        self.assertEqual(self.journal.snapshot()[0]["second"].phase, "PENDING")

    def test_infrastructure_error_no_repair(self):
        self.assertEqual(self.simulate(self.engine(), infra=True).run().status, "REVIEW_REQUIRED")
        self.assertEqual(len(self.requests), 1)

    def test_intent_committed_before_proposal(self):
        def source(request):
            states, count = self.journal.snapshot()
            self.assertEqual(count, 1)
            self.assertEqual(states[request.task_id].phase, "INTENT")
            return SOURCE
        self.assertEqual(self.engine(source).advance().status, "PROPOSAL_RECORDED")

    def test_lost_proposal_does_not_retry_after_restart(self):
        def source(_):
            raise ConnectionError("lost")
        self.assertEqual(self.engine(source).advance().status, "REVIEW_REQUIRED")
        self.journal = TaskJournal(self.path, self.plan, KEY)
        self.assertEqual(self.engine().run().status, "REVIEW_REQUIRED")
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.journal.snapshot()[1], 1)

    def test_abrupt_process_exit_retains_intent(self):
        fixture = '''
import os,sys
from bountyops_tasks import Task,WorkflowPlan,TaskJournal,TaskEngine
from bountyops_verifier import Case,Plan
checks=Plan((Case.build("one",1,2),Case.build("two",2,4)))
plan=WorkflowPlan("a"*40,"b"*32,(
    Task("second","Implement second",checks,("first",),2),
    Task("first","Implement first",checks,(),2)))
journal=TaskJournal(sys.argv[1],plan,b"k"*32)
TaskEngine(journal,lambda request:os._exit(17),b"k"*32).advance()
'''
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent))
        result = subprocess.run([sys.executable,"-c",fixture,str(self.path)],
                                env=env,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,17,result.stderr)
        self.journal=TaskJournal(self.path,self.plan,KEY)
        self.assertEqual(self.journal.snapshot()[0]["first"].phase,"INTENT")
        self.assertEqual(self.engine().run().status,"REVIEW_REQUIRED")
        self.assertEqual(self.requests,[])

    def test_invalid_proposal_remains_ambiguous(self):
        self.assertEqual(self.engine({"status":"PASS"}).run().status, "REVIEW_REQUIRED")
        self.assertEqual(self.engine().run().status, "REVIEW_REQUIRED")
        self.assertEqual(len(self.requests), 1)

    def test_restart_resumes_verification_without_new_proposal(self):
        self.assertEqual(self.engine().advance().status, "PROPOSAL_RECORDED")
        self.journal = TaskJournal(self.path, self.plan, KEY)
        engine = self.simulate(self.engine())
        self.assertEqual(engine.advance().status, "TASK_VERIFIED")
        self.assertEqual(len(self.requests), 1)

    def test_reopen_complete_no_proposals(self):
        self.assertEqual(self.simulate(self.engine()).run().status, "WORKFLOW_COMPLETE")
        self.journal = TaskJournal(self.path, self.plan, KEY)
        self.assertEqual(self.engine().run().status, "WORKFLOW_COMPLETE")
        self.assertEqual(len(self.requests), 2)

    def test_old_certification_can_replay_but_not_authorize_release(self):
        self.assertEqual(self.simulate(self.engine()).run().status, "WORKFLOW_COMPLETE")
        with patch("bountyops_verifier.time.time", return_value=10**12):
            journal = TaskJournal(self.path, self.plan, KEY)
            result = TaskEngine(journal, lambda _: SOURCE, KEY).run()
        self.assertEqual(result.status, "WORKFLOW_COMPLETE")
        self.assertFalse(result.release_authorized)

    def test_stale_writer_rejected(self):
        operation = _operation(self.plan,"first",1)
        event = {"kind":"intent","task":"first","attempt":1,"operation":operation}
        self.journal.append(event,expected_count=0)
        other = TaskJournal(self.path,self.plan,KEY)
        with self.assertRaises(ValueError):
            other.append(event,expected_count=0)
        self.assertEqual(other.snapshot()[1],1)

    def test_cannot_start_dependent_first(self):
        with self.assertRaises(ValueError):
            self.journal.append({"kind":"intent","task":"second","attempt":1,
                                 "operation":_operation(self.plan,"second",1)},expected_count=0)
        self.assertEqual(self.journal.snapshot()[1],0)

    def test_fake_acceptance_rejected_at_journal(self):
        self.engine().advance()
        with self.assertRaises(ValueError):
            self.journal.append({"kind":"verification","task":"first","attempt":1,
                                 "operation":_operation(self.plan,"first",1),"decision":"ACCEPT",
                                 "evidence":{"reports":{},"envelopes":[]}},expected_count=2)
        self.assertEqual(self.journal.snapshot()[0]["first"].phase,"PROPOSED")

    def test_foreign_task_evidence_rejected(self):
        engine = self.simulate(self.engine())
        engine.advance()
        engine.advance()
        engine.advance()
        with sqlite3.connect(self.path) as db:
            import json
            prior = json.loads(db.execute("SELECT payload FROM events WHERE seq=3").fetchone()[0])
        with self.assertRaises(ValueError):
            self.journal.append({"kind":"verification","task":"second","attempt":1,
                                 "operation":_operation(self.plan,"second",1),"decision":"ACCEPT",
                                 "evidence":prior["evidence"]}, expected_count=5)

    def test_wrong_key_rejected(self):
        with self.assertRaises(ValueError):
            TaskJournal(self.path,self.plan,b"x"*32)
        with self.assertRaises(ValueError):
            TaskEngine(self.journal,lambda _:SOURCE,b"x"*32)

    def test_changed_plan_rejected(self):
        different = plan(task("first", attempts=3),task("second",("first",)))
        with self.assertRaises(ValueError):
            TaskJournal(self.path,different,KEY)

    def test_corruption_detected(self):
        self.engine().advance()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE events SET digest=? WHERE seq=1", ("0"*64,))
        with self.assertRaises(ValueError):
            self.journal.snapshot()

    def test_rehashed_forged_acceptance_fails_authentication(self):
        import json
        from bountyops_authority import canonical
        self.simulate(self.engine()).run()
        with sqlite3.connect(self.path) as db:
            rows=db.execute("SELECT seq,payload FROM events ORDER BY seq").fetchall()
            previous="0"*64
            for seq,payload in rows:
                event=json.loads(payload)
                if seq==3:
                    event["evidence"]["envelopes"][0]["mac"]="0"*64
                head=hashlib.sha256(canonical([self.plan.sha256,seq,previous,event])).hexdigest()
                db.execute("UPDATE events SET payload=?,digest=? WHERE seq=?",
                           (canonical(event),head,seq))
                previous=head
        with self.assertRaises(ValueError):
            self.journal.snapshot()

    def test_invalid_event_rejected(self):
        for event in ({"kind":"verification"}, {"kind":"intent","task":"first","attempt":True,
                                              "operation":_operation(self.plan,"first",1)}):
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.journal.append(event,expected_count=0)

    def test_journal_private(self):
        self.assertEqual(self.path.stat().st_mode & 0o777,0o600)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            TaskJournal(self.path,self.plan,KEY)

    def test_plan_cycles_unknown_and_duplicates_rejected(self):
        for tasks in ((task("a",("a",)),), (task("a",("b",)),task("b",("a",))),
                      (task("a",("missing",)),), (task("a"),task("a"))):
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                plan(*tasks)

    def test_invalid_retry_budget(self):
        for attempts in (0,6,True):
            with self.assertRaises(ValueError):
                task("a",attempts=attempts)

    def test_static_contract_failure_repair_is_bounded(self):
        self.assertEqual(self.engine("print(1)").run().status,"ATTEMPTS_EXHAUSTED")
        self.assertEqual(len(self.requests),2)

    def test_dependency_diamond(self):
        self.plan = plan(task("end",("left","right")),task("left",("root",)),
                         task("right",("root",)),task("root"))
        self.journal = TaskJournal(Path(self.directory.name)/"diamond.sqlite", self.plan, KEY)
        self.assertEqual(self.simulate(self.engine()).run().status,"WORKFLOW_COMPLETE")
        self.assertEqual([r.task_id for r in self.requests],["root","left","right","end"])


if __name__ == "__main__":
    unittest.main()
