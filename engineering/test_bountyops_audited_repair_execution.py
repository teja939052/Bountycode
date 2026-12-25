"""Batch 052 protocol and search regression; no host execution of candidates."""
import ast,subprocess,sys,unittest
from dataclasses import replace
from unittest.mock import patch
from bountyops_audited_repair_execution import AuditedRepairExecutor
from bountyops_autonomous_repair import _fair_mutations,_round_robin
from bountyops_frozen_repair_execution import FIXTURES,FrozenRepairExecutor
from bountyops_repo_test_exec import FunctionCase,RepositoryModule,RepositoryPythonPlan,_wrapper,_expected_stdout
from bountyops_sandbox import SandboxResult
from bountyops_repair_generalization import GeneralizationResult

class FairOrderingTests(unittest.TestCase):
 def test_literal_decrement_within_budget(self):
  labels=[l for l,_ in _fair_mutations("def f(x): return x+9","f")]
  self.assertEqual(labels[0],"int-1");self.assertIn("int+1",labels[:4])
 def test_multiplication_literal_and_operator_within_budget(self):
  labels=[l for l,_ in _fair_mutations("def f(x): return x*12","f")]
  self.assertEqual(labels[:3],["int-1","op-add","int+1"])
 def test_comparison_boundary_priority(self):
  self.assertEqual(next(_fair_mutations("def g(x): return x>=4","g"))[0],"cmp-gt")
 def test_index_correct_after_priority_sort(self):
  _,t=next(_fair_mutations("def g(x): return x*12","g"))
  self.assertEqual(ast.unparse(t),"def g(x):\n    return x * 11")
 def test_round_robin_hypotheses(self):
  self.assertEqual(list(_round_robin([[1,2,3],[],[4,5]])),[1,4,2,5,3])
 def test_legacy_and_fair_policy_distinct(self):
  x=FrozenRepairExecutor();y=AuditedRepairExecutor()
  self.assertEqual(x.generator.ordering,"legacy-v1")
  self.assertNotEqual(x.generator.policy_sha256,y.generator.policy_sha256)
 def test_unknown_ordering_rejected(self):
  with self.assertRaises(ValueError):FrozenRepairExecutor(ordering="unknown")

class ExceptionContractTests(unittest.TestCase):
 def case(self,expected=b'"ValueError"',mode="exception"):
  return FunctionCase("fixture","f",b"[null]",expected,mode)
 def observe(self,source,case=None):
  # Only fixed, authored unit-test fixtures run here; candidate execution
  # remains exclusively in CandidateSandbox in the production harness.
  c=case or self.case()
  w=_wrapper({"fixture":source.encode()},c)
  return subprocess.run([sys.executable,"-I","-S","-c",w],capture_output=True,timeout=3)
 def test_expected_type_is_not_embedded_as_selection(self):
  self.assertEqual(_wrapper({"fixture":b"def f(x): return x"},self.case()),
                   _wrapper({"fixture":b"def f(x): return x"},self.case(b'"TypeError"')))
 def test_real_expected_exception(self):
  r=self.observe("def f(x): raise ValueError()")
  self.assertEqual((r.returncode,r.stdout,r.stderr),(0,_expected_stdout(self.case()),b""))
 def test_returned_name_does_not_pass(self):
  self.assertNotEqual(self.observe("def f(x): return 'ValueError'").stdout,_expected_stdout(self.case()))
 def test_wrong_builtin_class_fails(self):
  self.assertNotEqual(self.observe("def f(x): raise TypeError()").stdout,_expected_stdout(self.case()))
 def test_same_named_custom_class_fails(self):
  self.assertNotEqual(self.observe("class ValueError(Exception): pass\ndef f(x): raise ValueError()").stdout,_expected_stdout(self.case()))
 def test_import_error_not_function_exception(self):
  self.assertNotEqual(self.observe("raise ValueError()\ndef f(x): return x").returncode,0)
 def test_system_exit_not_exception_success(self):
  self.assertNotEqual(self.observe("def f(x): raise SystemExit(0)").stdout,_expected_stdout(self.case()))
 def test_invalid_contract_rejected(self):
  for value in (b'null',b'"SystemExit"',b'"MyError"',b'[]'):
   with self.subTest(value=value),self.assertRaises(ValueError):self.case(value)
 def test_plan_digest_commits_outcome_mode(self):
  mods=(RepositoryModule("fixture","fixture.py"),)
  p=lambda c:RepositoryPythonPlan("behavior.python.tests",mods,(c,))
  self.assertNotEqual(p(self.case()).sha256,p(self.case(mode="return")).sha256)

class AuditTests(unittest.TestCase):
 def setUp(self):self.x=AuditedRepairExecutor()
 def result(self,value):return SandboxResult("EXECUTED",value,returncode=0)
 def test_historical_fixture_unchanged(self):
  f=next(f for f in FIXTURES if f.case_id=="exception.contract")
  self.assertEqual(FrozenRepairExecutor()._plan(f).cases[0].expected_json,b"null")
  self.assertEqual(self.x._plan(f).cases[0].outcome_mode,"exception")
 def test_all_plans_have_positive_and_negative_inputs(self):
  for f in FIXTURES:self.assertEqual(len(self.x._plan(f).cases),3)
 def test_budget_changes_protocol(self):
  other=AuditedRepairExecutor(max_attempts=3)
  self.assertEqual(self.x.manifest()["fixtures_sha256"],other.manifest()["fixtures_sha256"])
  self.assertNotEqual(self.x.manifest()["protocol_sha256"],other.manifest()["protocol_sha256"])
 def test_effective_budget_cannot_exceed_candidate_limit(self):
  self.assertEqual(AuditedRepairExecutor(max_candidates=2).manifest()["effective_max_attempts"],2)
 def test_fixture_bytes_change_digest(self):
  import bountyops_audited_repair_execution as a
  previous=self.x.manifest()
  f=FIXTURES[0]
  with patch.object(a,"FIXTURES",(replace(f,files=(("calc.py",f.files[0][1]+"\n"),)),)+FIXTURES[1:]):
   self.assertNotEqual(previous["fixtures_sha256"],self.x.manifest()["fixtures_sha256"])
 def test_valid_fixture_audit(self):
  f=FIXTURES[0];cases=self.x._plan(f).cases
  correct=[self.result(_expected_stdout(c)) for c in cases]
  defect=[self.result(b"99\n"),*correct[1:]]
  with patch.object(self.x.sandbox,"run",side_effect=correct+defect):
   r=self.x._audit(f)
  self.assertTrue(r["valid"]);self.assertEqual((r["clean"],r["defective"]),("PASS","FAIL"))
 def test_clean_failure_blocks_before_defect(self):
  with patch.object(self.x,"_fixture_side",return_value=("FAIL",[])) as side:
   a=self.x._audit(FIXTURES[0])
  self.assertFalse(a["valid"]);self.assertEqual(side.call_count,1)
 def test_fault_also_passes_invalid(self):
  with patch.object(self.x,"_fixture_side",return_value=("PASS",[])):
   self.assertFalse(self.x._audit(FIXTURES[0])["valid"])
 def test_crash_not_valid_fault_reproduction(self):
  with patch.object(self.x.sandbox,"run",return_value=SandboxResult("FAILED",returncode=1)):
   self.assertEqual(self.x._fixture_side(FIXTURES[0],True)[0],"INVALID")
 def test_no_isolation_all_blocked(self):
  with patch.object(self.x.sandbox,"probe",return_value=SandboxResult("UNAVAILABLE")),patch.object(self.x,"_run_case") as run:
   r=self.x.run()
  run.assert_not_called();self.assertEqual((r["total_cases"],r["blocked"],r["valid_fixtures"]),(8,8,0));self.assertFalse(r["release_authorized"])
 def test_invalid_audit_never_scores_repair(self):
  with patch.object(self.x.sandbox,"probe",return_value=SandboxResult("ISOLATION_PROBE_PASSED")),patch.object(self.x,"_audit",return_value={"valid":False}),patch.object(self.x,"_run_case") as run:
   r=self.x.run()
  run.assert_not_called();self.assertEqual(r["blocked"],8)
 def test_valid_audit_historical_labels_and_budget(self):
  def result(f,now):return GeneralizationResult(f.case_id,"PASS",True,True,True,True,1)
  with patch.object(self.x.sandbox,"probe",return_value=SandboxResult("ISOLATION_PROBE_PASSED")),patch.object(self.x,"_audit",return_value={"valid":True}),patch.object(self.x,"_run_case",side_effect=result):
   r=self.x.run()
  self.assertTrue(r["benchmark_integrity_passed"]);self.assertEqual(r["pass"],8)
  self.assertTrue(all(row["declared_max_attempts"]==8 and row["effective_max_attempts"]==4 for row in r["rows"]))
  self.assertEqual([row["case_id"] for row in r["rows"] if row["historical_expected_status"]=="FAIL"],["exception.contract","algorithm.structural"])
  self.assertFalse(r["release_authorized"])
 def test_budget_overrun_never_reported(self):
  def result(f,now):return GeneralizationResult(f.case_id,"PASS",True,True,True,True,5)
  with patch.object(self.x.sandbox,"probe",return_value=SandboxResult("ISOLATION_PROBE_PASSED")),patch.object(self.x,"_audit",return_value={"valid":True}),patch.object(self.x,"_run_case",side_effect=result):
   with self.assertRaises(ValueError):self.x.run()
