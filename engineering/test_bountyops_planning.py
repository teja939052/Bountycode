import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from bountyops_authority import canonical
from bountyops_planning import (Requirement, Objective, Budget, PlanningAuthority,
                                default_draft, preview, APPROVAL_AGE)
from bountyops_tasks import TaskEngine, TaskJournal
from bountyops_verifier import Case, Plan

KEY = b"k"*32
CHECKS = Plan((Case.build("one",1,2),Case.build("two",2,4)))


def req(name, deps=(), scope="pure_python", attempts=2, verification=CHECKS):
    return Requirement(name, "Implement " + name, scope, verification, deps, attempts)


def objective(*requirements):
    return Objective("a"*40,"b"*32,"Build verified functions",requirements)


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.objective = objective(req("second",("first",)),req("first"))
        self.budget = Budget()
        self.authority = PlanningAuthority(KEY)
        self.draft = default_draft(self.objective)

    def preview(self, draft=None):
        return preview(self.objective,self.budget,self.draft if draft is None else draft)

    def approve(self):
        return self.authority.approve(self.objective,self.budget,self.draft,
                                      reviewed_digest=self.preview().digest)

    def mutate(self, modify):
        data = json.loads(self.draft)
        modify(data)
        return canonical(data)

    def test_default_decomposition_and_dependency_order(self):
        result = self.preview()
        self.assertEqual(result.status,"APPROVAL_REQUIRED")
        self.assertEqual(result.order,("first","second"))
        self.assertEqual(result.workflow.tasks[1].dependencies,("first",))
        self.assertFalse(result.release_authorized)

    def test_budget_includes_probe_and_candidate_runs(self):
        estimate = self.preview().estimate
        self.assertEqual((estimate.tasks,estimate.attempts,estimate.candidate_runs,
                          estimate.isolation_probes,estimate.planned_process_seconds,
                          estimate.dependency_depth),(2,4,8,12,100,2))

    def test_each_budget_blocks(self):
        for budget in (Budget(max_tasks=1),Budget(max_attempts=3),
                       Budget(max_candidate_runs=7),Budget(max_planned_process_seconds=99)):
            with self.subTest(budget=budget):
                result = preview(self.objective,budget,self.draft)
                self.assertEqual(result.status,"BLOCKED")
                self.assertIsNone(result.workflow)

    def test_exact_budget_boundary_allowed(self):
        budget=Budget(max_tasks=2,max_attempts=4,max_candidate_runs=8,max_planned_process_seconds=100)
        self.assertEqual(preview(self.objective,budget,self.draft).status,"APPROVAL_REQUIRED")

    def test_high_risk_scope_cannot_be_approved(self):
        for scope in ("repository_edit","network","database","credentials","deployment","unknown"):
            obj=objective(req("danger",scope=scope,verification=None))
            result=preview(obj,self.budget)
            self.assertEqual(result.status,"BLOCKED")
            self.assertIsNone(result.workflow)
            with self.assertRaises(ValueError):
                self.authority.approve(obj,self.budget,None,reviewed_digest=result.digest)

    def test_planner_cannot_supply_risk_field(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"risk":"LOW"}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_planner_cannot_supply_test_oracle(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"expected":2}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_planner_cannot_replace_objective(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"objective":"do anything"}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_missing_requirement_rejected(self):
        self.assertEqual(self.preview(self.mutate(lambda d:d["tasks"].pop())).status,"BLOCKED")

    def test_repeated_requirement_rejected(self):
        draft=self.mutate(lambda d:d["tasks"].__setitem__(1,d["tasks"][0]))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_unknown_requirement_rejected(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"requirement_id":"invented"}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_required_dependency_cannot_be_removed(self):
        draft=self.mutate(lambda d:d["tasks"][1].update({"depends_on":[]}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_cyclic_additional_dependency_rejected(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"depends_on":["second"]}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_additional_safe_dependency_allowed(self):
        obj=objective(req("b"),req("a"))
        raw=json.loads(default_draft(obj))
        raw["tasks"][0]["depends_on"]=["b"]
        result=preview(obj,self.budget,canonical(raw))
        self.assertEqual(result.order,("b","a"))

    def test_unknown_dependency_rejected(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"depends_on":["missing"]}))
        self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_attempt_cap_cannot_be_expanded(self):
        for value in (3,0,True,1.5):
            draft=self.mutate(lambda d:d["tasks"][0].update({"max_attempts":value}))
            self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_attempt_reduction_allowed_and_bound_to_digest(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"max_attempts":1}))
        result=self.preview(draft)
        self.assertEqual(result.estimate.attempts,3)
        self.assertNotEqual(result.digest,self.preview().digest)

    def test_draft_reordering_is_canonical(self):
        draft=self.mutate(lambda d:d["tasks"].reverse())
        self.assertEqual(self.preview(draft).digest,self.preview().digest)

    def test_invalid_draft_inputs(self):
        for draft in (b"",b"x"*32769,b"[]",b'{"schema":1,"schema":1,"tasks":[]}',
                      b'{"schema":true,"tasks":[]}',"not bytes",b"NaN"):
            with self.subTest(draft=type(draft)):
                self.assertEqual(self.preview(draft).status,"BLOCKED")

    def test_no_expected_values_in_default_draft(self):
        private=Plan((Case.build("a",1,"private-unique-answer"),Case.build("b",2,4)))
        obj=objective(req("first",verification=private))
        self.assertNotIn(b"private-unique-answer",default_draft(obj))
        self.assertEqual(preview(obj,self.budget).workflow.tasks[0].verification,private)

    def test_exact_approval_admits_graph_only(self):
        workflow=self.authority.admit(self.objective,self.budget,self.draft,self.approve())
        self.assertEqual(workflow,self.preview().workflow)

    def test_wrong_reviewed_digest_rejected(self):
        with self.assertRaises(ValueError):
            self.authority.approve(self.objective,self.budget,self.draft,reviewed_digest="x")

    def test_missing_approval_rejected(self):
        for approval in (None,{},{"status":"PASS"}):
            with self.assertRaises(ValueError):
                self.authority.admit(self.objective,self.budget,self.draft,approval)

    def test_approval_tampering_rejected(self):
        approval=self.approve()
        approval["payload"]["issued_at"]+=1
        with self.assertRaises(ValueError):
            self.authority.admit(self.objective,self.budget,self.draft,approval)

    def test_different_key_rejected(self):
        with self.assertRaises(ValueError):
            PlanningAuthority(b"z"*32).admit(self.objective,self.budget,self.draft,self.approve())

    def test_changed_draft_requires_new_approval(self):
        draft=self.mutate(lambda d:d["tasks"][0].update({"max_attempts":1}))
        with self.assertRaises(ValueError):
            self.authority.admit(self.objective,self.budget,draft,self.approve())

    def test_changed_budget_requires_new_approval(self):
        with self.assertRaises(ValueError):
            self.authority.admit(self.objective,replace(self.budget,max_attempts=19),self.draft,self.approve())

    def test_changed_objective_or_run_requires_new_approval(self):
        approval=self.approve()
        for obj in (replace(self.objective,goal="Another goal"),
                    replace(self.objective,run_id="c"*32)):
            with self.assertRaises(ValueError):
                self.authority.admit(obj,self.budget,self.draft,approval)

    def test_changed_trusted_oracle_requires_new_approval(self):
        altered=Plan((Case.build("one",1,3),Case.build("two",2,4)))
        obj=objective(req("second",("first",)),req("first",verification=altered))
        with self.assertRaises(ValueError):
            self.authority.admit(obj,self.budget,self.draft,self.approve())

    def test_time_window(self):
        with patch("bountyops_planning.time.time",return_value=1000):
            approval=self.approve()
        with patch("bountyops_planning.time.time",return_value=1000+APPROVAL_AGE):
            self.authority.admit(self.objective,self.budget,self.draft,approval)
        for now in (999,1001+APPROVAL_AGE):
            with patch("bountyops_planning.time.time",return_value=now), self.assertRaises(ValueError):
                self.authority.admit(self.objective,self.budget,self.draft,approval)

    def test_invalid_trusted_requirements(self):
        for requirements in ((req("a",("a",)),),(req("a",("missing",)),),
                             (req("a"),req("a")), (req("a",("b",)),req("b",("a",)))):
            with self.assertRaises(ValueError):
                objective(*requirements)
        with self.assertRaises(ValueError):
            req("a",verification=None)

    def test_invalid_budget(self):
        for kwargs in ({"max_tasks":True},{"max_attempts":0},{"max_candidate_runs":2561},
                       {"max_planned_process_seconds":-1}):
            with self.assertRaises(ValueError):
                Budget(**kwargs)

    def test_admitted_graph_integrates_with_real_task_journal_fail_closed(self):
        workflow=self.authority.admit(self.objective,self.budget,self.draft,self.approve())
        calls=[]
        with tempfile.TemporaryDirectory() as directory:
            journal=TaskJournal(Path(directory)/"tasks.sqlite",workflow,KEY)
            def propose(request):
                calls.append(request.task_id)
                return "def solve(x): return x*2"
            result=TaskEngine(journal,propose,KEY).run()
        self.assertEqual(result.status,"REVIEW_REQUIRED")
        self.assertEqual(calls,["first"])
        self.assertFalse(result.release_authorized)


if __name__=="__main__":
    unittest.main()
