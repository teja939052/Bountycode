"""Frozen multi-repository held-out corpus for Ultimate 044.

Fixtures are intentionally generic and contain no BountyCode/BountyOps source.
The corpus measures repository-intelligence generalization; repair benchmarks are
kept as a separate task class so unsupported capability is never hidden.
"""
from dataclasses import dataclass
import hashlib,subprocess,tempfile,time
from pathlib import Path
from bountyops_repository import Repository
from bountyops_heldout_evaluation import HeldoutCase,HeldoutRepositoryEvaluator
from bountyops_benchmark_protocol import BenchmarkCase,BenchmarkProtocol
from bountyops_benchmark_execution import CaseMeasurement

@dataclass(frozen=True)
class RepositoryFixture:
 case_id:str; language:str; files:tuple; expected_symbols:tuple; expected_edges:tuple

CORPUS=(
 RepositoryFixture('ledger.normalize','python',(('ledger.py','def clean(value):\n return value.strip()\n\ndef total(value):\n return len(clean(value))\n'),),('ledger:clean','ledger:total'),(('ledger:total','ledger:clean','call'),)),
 RepositoryFixture('catalog.lookup','python',(('catalog.py','def key(name):\n return name.lower()\n\ndef lookup(name):\n return key(name)\n'),),('catalog:key','catalog:lookup'),(('catalog:lookup','catalog:key','call'),)),
 RepositoryFixture('queue.priority','python',(('queueing.py','def weight(x):\n return x + 1\n\ndef priority(x):\n return weight(x) * 2\n'),),('queueing:priority','queueing:weight'),(('queueing:priority','queueing:weight','call'),)),
 RepositoryFixture('profile.label','python',(('profile.py','def normalize(x):\n return x.strip().title()\n\ndef label(x):\n return normalize(x)\n'),),('profile:label','profile:normalize'),(('profile:label','profile:normalize','call'),)),
 RepositoryFixture('frontend.typescript','typescript',(('index.ts','export function twice(x:number){ return x*2 }\n'),),(),()),
)
def protocol():
 return BenchmarkProtocol('heldout-corpus.v1',1,20261221,tuple(BenchmarkCase(x.case_id,'repository',x.language,5,1,'UNSUPPORTED' if x.language!='python' else 'PASS') for x in CORPUS))
def execute(evaluator):
 if type(evaluator) is not HeldoutRepositoryEvaluator:raise ValueError('Trusted repository evaluator required')
 results=[];measurements=[]
 with tempfile.TemporaryDirectory() as td:
  for i,f in enumerate(CORPUS):
   p=Path(td)/('repo'+str(i));p.mkdir();subprocess.run(['git','init','-q',str(p)],check=True);subprocess.run(['git','-C',str(p),'config','user.email','corpus@example.invalid'],check=True);subprocess.run(['git','-C',str(p),'config','user.name','Heldout Corpus'],check=True)
   for name,body in f.files:(p/name).write_text(body)
   subprocess.run(['git','-C',str(p),'add','.'],check=True);subprocess.run(['git','-C',str(p),'commit','-qm','fixture'],check=True)
   commit=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip();case=HeldoutCase(f.case_id,f.language,commit,tuple(name for name,_ in f.files),f.expected_symbols,f.expected_edges)
   start=time.monotonic_ns();e=evaluator.evaluate(Repository(p),case);elapsed=max(0,(time.monotonic_ns()-start)//1_000_000);results.append(e);measurements.append(CaseMeasurement(f.case_id,hashlib.sha256(e.report).hexdigest(),elapsed,1))
 return tuple(results),tuple(measurements)
