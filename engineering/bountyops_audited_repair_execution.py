"""Versioned audit of the original eight synthetic repair fixtures (Ultimate 052).

This protocol is not the historical 049/051 score.  Validate exact clean and
defective source/oracles inside real isolation before any candidate is scored.
Expected values remain in the controller.  This is not a hostile-code oracle
attestation, held-out accuracy estimate, or release grant.
"""
import hashlib,json,time
from dataclasses import asdict
from bountyops_authority import canonical
from bountyops_frozen_repair_execution import FrozenRepairExecutor,FIXTURES,summary
from bountyops_repair_generalization import CORPUS,GeneralizationResult
from bountyops_repo_test_exec import FunctionCase,RepositoryPythonPlan,_wrapper,_expected_stdout,MAX_WRAPPER
from bountyops_sandbox import SandboxResult

VERSION="audited-frozen-repair-v2"
# Additional fixed contracts test behavior on other inputs, not merely a single
# successful example. Historical fixture data and declared labels are unchanged.
EXTRA={
 "arith.offbyone": (([0],1),([-7],-6)),
 "arith.multiplier": (([0],0),([-3],-6)),
 "compare.boundary": (([1],True),([-1],False)),
 "ops.wrong-operator": (([-3,4],1),([0,2],2)),
 "dependency.helper-constant": (([0],0),([-3],-6)),
 "dependency.helper-boundary": (([1],True),([-1],False)),
 "exception.contract": (([5],5),([""],"")),
 "algorithm.structural": (([[4,-1,4]],[-1,4,4]),([[]],[])),
}

def _digest(x):return hashlib.sha256(canonical(x)).hexdigest()

class AuditedRepairExecutor(FrozenRepairExecutor):
 _suite_id="audited.frozen.repair.052"
 @property
 def effective_attempts(self):return min(self.loop.max_attempts,self.generator.max_candidates)
 def __init__(self,*,sandbox=None,max_candidates=16,max_attempts=4):
  super().__init__(sandbox=sandbox,max_candidates=max_candidates,max_attempts=max_attempts,ordering="fair-v2")
 def _plan(self,f):
  previous=super()._plan(f)
  first=previous.cases[0]
  if f.case_id=="exception.contract":
   first=FunctionCase(f.module,f.function,f.args,b'"ValueError"',"exception")
  more=tuple(FunctionCase(f.module,f.function,canonical(a),canonical(v)) for a,v in EXTRA[f.case_id])
  return RepositoryPythonPlan(previous.check_id,previous.modules,(first,)+more)
 def manifest(self):
  fixtures=[{"id":f.case_id,"clean_files":f.files,"defective_changes":f.defective_changes,
             "plan_sha256":self._plan(f).sha256} for f in FIXTURES]
  # Bind source and exact plans, plus implementation policies and effective budgets.
  manifest={"version":VERSION,"suite_id":self._suite_id,"fixtures_sha256":_digest(fixtures),
   "legacy_corpus_sha256":self.generalization.corpus_sha256,
   "generator_policy_sha256":self.generator.policy_sha256,"executor_policy_sha256":self.executor._policy,
   "chain_policy_sha256":self.chain._policy,"diagnosis_policy_sha256":self.diagnoser._policy,
   "loop_policy_sha256":self.loop._policy,"max_candidates":self.generator.max_candidates,
   "loop_max_attempts":self.loop.max_attempts,"effective_max_attempts":self.effective_attempts,
   "sandbox_limits":asdict(self.sandbox._limits),"release_authorized":False}
  return {**manifest,"protocol_sha256":_digest(manifest)}
 def _fixture_side(self,f,defective):
  files=dict(f.files)
  if defective:files.update(f.defective_changes)
  sources={m:files[p].encode("utf-8") for m,p in f.modules}
  statuses=[];observations=[]
  for case in self._plan(f).cases:
   wrapped=_wrapper(sources,case)
   if len(wrapped.encode())>MAX_WRAPPER:return "BLOCKED",observations
   result=self.sandbox.run(wrapped)
   if type(result) is not SandboxResult:return "BLOCKED",observations
   observations.append(_digest({"status":result.status,"returncode":result.returncode,
    "stdout":hashlib.sha256(result.stdout).hexdigest(),"stderr":hashlib.sha256(result.stderr).hexdigest(),
    "wrapper":hashlib.sha256(wrapped.encode()).hexdigest()}))
   if result.status in {"BLOCKED","UNAVAILABLE","TIMED_OUT","OUTPUT_LIMIT"}:return "BLOCKED",observations
   # A trusted fixture must import and execute normally. A crash is not a
   # valid demonstration of an expected return-value mismatch.
   if result.status!="EXECUTED" or result.returncode!=0 or result.stderr:return "INVALID",observations
   statuses.append(result.stdout==_expected_stdout(case))
  return ("PASS" if all(statuses) else "FAIL"),observations
 def _audit(self,f):
  clean,clean_evidence=self._fixture_side(f,False)
  if clean!="PASS":
   return {"case_id":f.case_id,"clean":clean,"defective":"NOT_RUN","valid":False,"clean_evidence":clean_evidence,"defective_evidence":[]}
  defective,defective_evidence=self._fixture_side(f,True)
  return {"case_id":f.case_id,"clean":clean,"defective":defective,"valid":defective=="FAIL",
          "clean_evidence":clean_evidence,"defective_evidence":defective_evidence}
 def run(self,*,now=100):
  """Audited entry point; never execute the inherited unaudited run."""
  return self.run_audited(now=now)
 def run_audited(self,*,now=100):
  manifest=self.manifest();probe=self.sandbox.probe();audits=[];results=[]
  if probe.status!="ISOLATION_PROBE_PASSED":
   results=list(self._blocked_all("ISOLATION_UNAVAILABLE"))
   audits=[{"case_id":f.case_id,"clean":"NOT_RUN","defective":"NOT_RUN","valid":False,"clean_evidence":[],"defective_evidence":[]} for f in FIXTURES]
  else:
   for f in FIXTURES:
    try:a=self._audit(f)
    except (OSError,ValueError,RuntimeError):
     a={"case_id":f.case_id,"clean":"BLOCKED","defective":"NOT_RUN","valid":False,"clean_evidence":[],"defective_evidence":[]}
    audits.append(a)
    if a["valid"]:results.append(self._run_case(f,now=now))
    else:results.append(GeneralizationResult(f.case_id,"BLOCKED",False,False,False,False,0,"FIXTURE_ORACLE_INVALID_OR_UNAVAILABLE"))
  report=summary(self.generalization.report(tuple(results)),self.generalization)
  for row in report["rows"]:
   row["historical_expected_status"]=row.pop("expected_status")
   row["matched_historical_expected"]=row.pop("matched_expected")
   row["declared_max_attempts"]=row.pop("max_attempts")
   row["effective_max_attempts"]=self.effective_attempts
   if row["attempts_used"]>self.effective_attempts:raise ValueError("Effective budget exceeded")
  report.update(manifest)
  report["isolation_probe_status"]=probe.status
  report["fixture_audits"]=audits
  report["valid_fixtures"]=sum(a["valid"] for a in audits)
  report["benchmark_integrity_passed"]=all(a["valid"] for a in audits) and len(audits)==len(CORPUS)
  report["release_authorized"]=False
  return report

if __name__=="__main__":
 print(json.dumps(AuditedRepairExecutor().run_audited(now=int(time.time())),indent=2,sort_keys=True))
