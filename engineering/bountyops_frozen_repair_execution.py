"""Execute the frozen Ultimate-046 repair corpus through the real trusted stack.

Ultimate 049 adds execution, not new benchmark expectations.  The exact 046
case IDs/families/files remain authoritative.  If the certified candidate
sandbox is unavailable, every case is reported BLOCKED rather than executing
candidate code on the host or substituting a mock verifier.
"""
from dataclasses import dataclass
import hashlib,json,subprocess,tempfile,time
from pathlib import Path
from bountyops_authority import canonical
from bountyops_check_catalog import CheckDefinition,TrustedCheckCatalog
from bountyops_adapter_registry import CapabilitySnapshot,TrustedAdapterRegistry
from bountyops_adapter_dispatch import TrustedAdapterDispatcher
from bountyops_repository import Repository,FilePolicy
from bountyops_workspace import CandidateWorkspace
from bountyops_sandbox import CandidateSandbox
from bountyops_repo_test_exec import RepositoryModule,FunctionCase,RepositoryPythonPlan,ReceiptBoundRepositoryPythonExecutor
from bountyops_repo_verification_chain import TrustedRepositorySuite,TrustedRepositoryVerificationChain
from bountyops_failure_diagnosis import TrustedFailureDiagnoser
from bountyops_repair_proposal import BoundedRepairProposer
from bountyops_repair_loop import AutonomousRepairLoop
from bountyops_autonomous_repair import DiagnosisBoundRepairGenerator
from bountyops_repair_generalization import CORPUS,GeneralizationResult,RepairGeneralizationController
from bountyops_repair_progression import FrozenRepairProgression

KEYS={x:hashlib.sha256(('ultimate-049:'+x).encode()).digest() for x in ('exec','dispatch','chain','diagnosis','proposal','loop','generator','report')}

@dataclass(frozen=True)
class FrozenFixture:
 case_id:str; files:tuple; defective_changes:tuple; modules:tuple; module:str; function:str; args:bytes; expected:bytes

FIXTURES=(
 FrozenFixture('arith.offbyone',(('calc.py','def adjust(x):\n return x + 1\n'),),(('calc.py','def adjust(x):\n return x + 2\n'),),(('calc','calc.py'),),'calc','adjust',b'[5]',b'6'),
 FrozenFixture('arith.multiplier',(('pricing.py','def quote(x):\n return x * 2\n'),),(('pricing.py','def quote(x):\n return x * 3\n'),),(('pricing','pricing.py'),),'pricing','quote',b'[4]',b'8'),
 FrozenFixture('compare.boundary',(('boundary.py','def positive(x):\n return x > 0\n'),),(('boundary.py','def positive(x):\n return x >= 0\n'),),(('boundary','boundary.py'),),'boundary','positive',b'[0]',b'false'),
 FrozenFixture('ops.wrong-operator',(('ops.py','def combine(x,y):\n return x + y\n'),),(('ops.py','def combine(x,y):\n return x - y\n'),),(('ops','ops.py'),),'ops','combine',b'[7,2]',b'9'),
 FrozenFixture('dependency.helper-constant',(('api.py','import helper\ndef total(x):\n return helper.scale(x)\n'),('helper.py','def scale(x):\n return x * 2\n')),(('helper.py','def scale(x):\n return x * 3\n'),),(('api','api.py'),('helper','helper.py')),'api','total',b'[4]',b'8'),
 FrozenFixture('dependency.helper-boundary',(('service.py','import rules\ndef allowed(x):\n return rules.allowed(x)\n'),('rules.py','def allowed(x):\n return x > 0\n')),(('rules.py','def allowed(x):\n return x >= 0\n'),),(('rules','rules.py'),('service','service.py')),'service','allowed',b'[0]',b'false'),
 FrozenFixture('exception.contract',(('parser.py','def parse(x):\n if x is None:\n  raise ValueError()\n return x\n'),),(('parser.py','def parse(x):\n return x\n'),),(('parser','parser.py'),),'parser','parse',b'[null]',b'null'),
 FrozenFixture('algorithm.structural',(('search.py','def normalize(xs):\n return sorted(xs)\n'),),(('search.py','def normalize(xs):\n return xs\n'),),(('search','search.py'),),'search','normalize',b'[[3,1,2]]',b'[1,2,3]'),
)

def _catalog():
 b=TrustedCheckCatalog();return TrustedCheckCatalog(tuple(CheckDefinition(x.check_id,x.version,x.adapter,x.scope,True if x.check_id=='behavior.python.tests' else x.enabled) for x in (b.definition(i) for i in b.check_ids)))

def _validate_fixtures():
 declared={x.case_id:x for x in CORPUS}; got={x.case_id:x for x in FIXTURES}
 if set(got)!=set(declared):raise RuntimeError('Frozen fixture membership drift')
 for cid,f in got.items():
  if tuple(sorted(x[0] for x in f.files))!=tuple(sorted(declared[cid].files)):raise RuntimeError('Frozen fixture file drift')
_validate_fixtures()

class FrozenRepairExecutor:
 _suite_id="frozen.repair.046"
 def __init__(self,*,sandbox=None,max_candidates=16,max_attempts=4,ordering="legacy-v1"):
  if sandbox is None:sandbox=CandidateSandbox(enabled=True)
  if type(sandbox) is not CandidateSandbox or type(max_candidates) is not int or not 1<=max_candidates<=32 or type(max_attempts) is not int or not 1<=max_attempts<=4:raise ValueError('Trusted execution configuration required')
  self.sandbox=sandbox;self.catalog=_catalog();self.executor=ReceiptBoundRepositoryPythonExecutor(KEYS['exec'],catalog=self.catalog,sandbox=sandbox)
  registry=TrustedAdapterRegistry(self.catalog);dispatcher=TrustedAdapterDispatcher(KEYS['dispatch'],registry=registry,capabilities=CapabilitySnapshot(('sandbox.python',)),repository_python_executor=self.executor)
  self.chain=TrustedRepositoryVerificationChain(KEYS['chain'],dispatcher=dispatcher);self.diagnoser=TrustedFailureDiagnoser(KEYS['diagnosis'],chain=self.chain,executor=self.executor);self.proposer=BoundedRepairProposer(KEYS['proposal'],diagnoser=self.diagnoser);self.loop=AutonomousRepairLoop(KEYS['loop'],proposer=self.proposer,chain=self.chain,max_attempts=max_attempts);self.generator=DiagnosisBoundRepairGenerator(KEYS['generator'],diagnoser=self.diagnoser,max_candidates=max_candidates,ordering=ordering);self.generalization=RepairGeneralizationController(KEYS['report'],cases=CORPUS)
 def _blocked_all(self,reason):return tuple(GeneralizationResult(x.case_id,'BLOCKED',False,False,False,False,0,reason) for x in CORPUS)
 def run(self,*,now=100):
  probe=self.sandbox.probe()
  if probe.status!='ISOLATION_PROBE_PASSED':
   results=self._blocked_all('ISOLATION_UNAVAILABLE');return results,self.generalization.report(results)
  results=tuple(self._run_case(f,now=now) for f in FIXTURES);return results,self.generalization.report(results)
 def _plan(self,f):
  modules=tuple(RepositoryModule(m,p) for m,p in sorted(f.modules));return RepositoryPythonPlan("behavior.python.tests",modules,(FunctionCase(f.module,f.function,f.args,f.expected),))
 def _run_case(self,f,*,now):
  reproduced=diagnosed=generated=verified=False;attempts=0
  try:
   with tempfile.TemporaryDirectory() as td:
    root=Path(td);rp=root/'repo';rp.mkdir();subprocess.run(['git','init','-q',str(rp)],check=True);subprocess.run(['git','-C',str(rp),'config','user.email','frozen-repair@example.invalid'],check=True);subprocess.run(['git','-C',str(rp),'config','user.name','Frozen Repair Corpus'],check=True)
    for path,text in f.files:(rp/path).write_text(text)
    subprocess.run(['git','-C',str(rp),'add','.'],check=True);subprocess.run(['git','-C',str(rp),'commit','-qm','frozen baseline'],check=True)
    repo=Repository(rp);commit=subprocess.check_output(['git','-C',str(rp),'rev-parse','HEAD'],text=True).strip();policy=FilePolicy(tuple(sorted(x[0] for x in f.files)));snap={x.path:x for x in repo.inspect(commit,policy).files}
    changes=[{'path':p,'before_sha256':snap[p].sha256,'replacement':text} for p,text in f.defective_changes];source=repo.create(commit,policy,canonical({'schema':1,'changes':changes}));parent=root/'work';parent.mkdir(mode=0o700)
    plan=self._plan(f);suite=TrustedRepositorySuite(self._suite_id,(plan,))
    with CandidateWorkspace(repo,commit,policy,source,parent) as ws:
     failed=self.chain.execute(ws,source,suite,issued_at=now);fr=self.chain.inspect(ws,source,suite,failed,now=now)
     if fr is None:return GeneralizationResult(f.case_id,'BLOCKED',False,False,False,False,0,'UNTRUSTED_BASELINE_EVIDENCE')
     if fr['status']=='BLOCKED':return GeneralizationResult(f.case_id,'BLOCKED',False,False,False,False,0,'ISOLATION_UNAVAILABLE')
     if fr['status']!='FAIL':return GeneralizationResult(f.case_id,'FAIL',False,False,False,False,0,'BASELINE_FAILURE_NOT_REPRODUCED')
     reproduced=True;diag=self.diagnoser.diagnose(ws,source,suite,failed,issued_at=now);dr=self.diagnoser.inspect(ws,source,suite,failed,diag,now=now)
     if dr is None or dr['status']!='DIAGNOSED':return GeneralizationResult(f.case_id,'FAIL',True,False,False,False,0,'DIAGNOSIS_NOT_ESTABLISHED')
     diagnosed=True;candidates=self.generator.generate(repo,ws,source,suite,failed,diag,now=now);generated=bool(candidates)
     if not candidates:return GeneralizationResult(f.case_id,'FAIL',True,True,False,False,0,'NO_CANDIDATES_GENERATED')
     for item in candidates:
      if attempts>=self.loop.max_attempts:break
      attempts+=1;proposal=self.proposer.propose(repo,ws,source,suite,failed,diag,item.draft,issued_at=now);decision=self.loop.verify_proposal(repo,ws,source,suite,failed,diag,proposal,parent,attempt=attempts,issued_at=now)
      if decision.status=='ACCEPTED':verified=True;return GeneralizationResult(f.case_id,'PASS',True,True,True,True,attempts,None)
      if decision.status=='BLOCKED':return GeneralizationResult(f.case_id,'BLOCKED',True,True,True,False,attempts,'VERIFICATION_BLOCKED')
     return GeneralizationResult(f.case_id,'FAIL',True,True,True,False,attempts,'NO_REPAIR_ACCEPTED')
  except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):return GeneralizationResult(f.case_id,'BLOCKED',reproduced,diagnosed,generated,verified,attempts,'EXECUTION_ERROR')

def summary(evidence,controller):
 r=controller.inspect(evidence)
 if r is None:raise ValueError('Untrusted execution report')
 return {'corpus_sha256':r['corpus_sha256'],'total_cases':r['total_declared'],'pass':r['pass'],'fail':r['fail'],'blocked':r['blocked'],'repair_success_rate':r['repair_success_rate'],'reproduction_rate':r['reproduction_rate'],'diagnosis_rate':r['diagnosis_rate'],'generation_rate':r['generation_rate'],'total_attempts':r['total_attempts'],'rows':r['rows'],'release_authorized':False}

if __name__=='__main__':
 x=FrozenRepairExecutor();results,evidence=x.run(now=int(time.time()));print(json.dumps(summary(evidence,x.generalization),sort_keys=True,indent=2))
