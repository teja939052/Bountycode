"""Held-out autonomous repair benchmark corpus (Ultimate 045).

The corpus is generic and independently initialized per case. A case can only
PASS after baseline failure, authenticated diagnosis, generator-created repair,
and fresh independent verification. Isolation unavailability is BLOCKED.
"""
from dataclasses import dataclass
import hashlib,subprocess,tempfile,time
from pathlib import Path
from bountyops_authority import canonical
from bountyops_repository import Repository,FilePolicy
from bountyops_workspace import CandidateWorkspace
from bountyops_repo_test_exec import RepositoryModule,FunctionCase,RepositoryPythonPlan
from bountyops_repo_verification_chain import TrustedRepositorySuite
from bountyops_heldout_repair_evaluation import HeldoutRepairCase
from bountyops_benchmark_protocol import BenchmarkCase,BenchmarkProtocol
from bountyops_benchmark_execution import CaseMeasurement

@dataclass(frozen=True)
class RepairFixture:
 case_id:str; filename:str; clean:str; defective:str; module:str; function:str; args:bytes; expected:bytes
CORPUS=(
 RepairFixture('math.increment.offbyone','mathops.py','def adjust(x):\n return x + 1\n','def adjust(x):\n return x + 2\n','mathops','adjust',b'[5]',b'6'),
 RepairFixture('pricing.multiplier.constant','pricing.py','def quote(x):\n return x * 2\n','def quote(x):\n return x * 3\n','pricing','quote',b'[4]',b'8'),
 RepairFixture('boundary.positive.compare','boundary.py','def positive(x):\n return x > 0\n','def positive(x):\n return x >= 0\n','boundary','positive',b'[0]',b'false'),
)
def protocol():return BenchmarkProtocol('heldout-repair-corpus.v1',1,20261221,tuple(BenchmarkCase(x.case_id,'repair','python',10,8,'PASS') for x in CORPUS))
def materialize(fixture,parent):
 p=Path(parent)/fixture.case_id.replace('.','-');p.mkdir();subprocess.run(['git','init','-q',str(p)],check=True);subprocess.run(['git','-C',str(p),'config','user.email','repair-corpus@example.invalid'],check=True);subprocess.run(['git','-C',str(p),'config','user.name','Repair Corpus'],check=True);(p/fixture.filename).write_text(fixture.clean);subprocess.run(['git','-C',str(p),'add','.'],check=True);subprocess.run(['git','-C',str(p),'commit','-qm','clean baseline'],check=True);return p

def run_case(fixture,*,chain,diagnoser,proposer,loop,generator,evaluator,now=100):
 """Execute one real trusted repair mission. Returns (evidence|None, measurement, detail)."""
 start=time.monotonic_ns();attempts=0
 with tempfile.TemporaryDirectory() as td:
  p=materialize(fixture,td);repo=Repository(p);commit=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip();policy=FilePolicy((fixture.filename,));snap=repo.inspect(commit,policy);base=snap.files[0]
  source=repo.create(commit,policy,canonical({'schema':1,'changes':[{'path':fixture.filename,'before_sha256':base.sha256,'replacement':fixture.defective}]}));wparent=Path(td)/'work';wparent.mkdir(mode=0o700)
  plan=RepositoryPythonPlan('behavior.python.tests',(RepositoryModule(fixture.module,fixture.filename),),(FunctionCase(fixture.module,fixture.function,fixture.args,fixture.expected),));suite=TrustedRepositorySuite('heldout.repair',(plan,))
  with CandidateWorkspace(repo,commit,policy,source,wparent) as ws:
   failed=chain.execute(ws,source,suite,issued_at=now);fr=chain.inspect(ws,source,suite,failed,now=now)
   if fr is None or fr['status']!='FAIL':return None,CaseMeasurement(fixture.case_id,hashlib.sha256(failed.report).hexdigest(),max(0,(time.monotonic_ns()-start)//1_000_000),1),{'status':'BLOCKED','reason':'BASELINE_FAILURE_NOT_REPRODUCED'}
   diagnosis=diagnoser.diagnose(ws,source,suite,failed,issued_at=now);dr=diagnoser.inspect(ws,source,suite,failed,diagnosis,now=now)
   if dr is None or dr['status']!='DIAGNOSED':return None,CaseMeasurement(fixture.case_id,hashlib.sha256(diagnosis.report).hexdigest(),max(0,(time.monotonic_ns()-start)//1_000_000),1),{'status':'BLOCKED','reason':'DIAGNOSIS_NOT_ESTABLISHED'}
   generated=generator.generate(repo,ws,source,suite,failed,diagnosis,now=now)
   last=None
   for attempts,item in enumerate(generated[:loop.max_attempts],1):
    proposal=proposer.propose(repo,ws,source,suite,failed,diagnosis,item.draft,issued_at=now)
    decision=loop.verify_proposal(repo,ws,source,suite,failed,diagnosis,proposal,wparent,attempt=attempts,issued_at=now)
    last=(proposal,decision)
    if decision.status=='ACCEPTED':
     ev=evaluator.evaluate(HeldoutRepairCase(fixture.case_id),ws,source,suite,failed,diagnosis,proposal,decision,now=now);elapsed=max(0,(time.monotonic_ns()-start)//1_000_000);return ev,CaseMeasurement(fixture.case_id,hashlib.sha256(ev.report).hexdigest(),elapsed,attempts),{'status':'PASS','reason':None,'generated':len(generated),'attempts':attempts}
    if decision.status=='BLOCKED':break
   elapsed=max(0,(time.monotonic_ns()-start)//1_000_000)
   return None,None,{'status':'BLOCKED' if last and last[1].status=='BLOCKED' else 'FAIL','reason':'VERIFICATION_BLOCKED' if last and last[1].status=='BLOCKED' else 'NO_GENERATED_REPAIR_ACCEPTED','generated':len(generated),'attempts':attempts}
