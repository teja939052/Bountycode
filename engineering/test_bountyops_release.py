import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from bountyops_gate import fingerprint, summary, build_result
from bountyops_release import EXPECTED, inspect, rehearse

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base/'repo'; self.root.mkdir()
        self.run = base/'evidence'; self.run.mkdir()
        subprocess.run(['git','init','-q',str(self.root)],check=True)
        (self.root/'file.txt').write_text('source')
        subprocess.run(['git','-C',str(self.root),'add','.'],check=True)
        subprocess.run(['git','-C',str(self.root),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture'],check=True)
        self.snap = summary(fingerprint(self.root))
        self.dist = self.run/'build/dist'; self.dist.mkdir(parents=True)
        (self.dist/'index.html').write_text('candidate')
        (self.dist/'app.js').write_text('candidate js')
        bundle = self.run/'build/bundle-report.html'; bundle.write_text('report')
        stages = []
        for name, rel in EXPECTED.items():
            p = self.run/rel; p.parent.mkdir(parents=True,exist_ok=True)
            status = 'ALL_KILLED' if name.startswith('mutation-') else 'AUDIT_CLEAN' if name=='npm-audit' else 'PASS'
            report = {'status':status,'commit':self.snap['head']}
            if name=='frontend-build': report['validation']=build_result(self.dist,bundle)
            p.write_text(json.dumps(report))
            stages.append({'name':name,'report':str(p),'report_status':status,'status':'PASS','exit_code':0,'report_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        self.gate = {'schema':1,'release_authorized':False,'source_unchanged':True,'evidence_unchanged':True,'source_before':self.snap,'source_after':self.snap,'required':list(EXPECTED),'stages':stages,'status':'CHECKS_PASSED'}
        self.save()
    def save(self): (self.run/'gate.json').write_text(json.dumps(self.gate))
    def test_intact(self): self.assertEqual(inspect(self.root,self.run)[0],{})
    def test_stale(self):
        (self.root/'file.txt').write_text('changed')
        with self.assertRaises(ValueError): inspect(self.root,self.run)
    def test_report_changed(self):
        (self.run/EXPECTED['kernel']).write_text('{}')
        with self.assertRaises(ValueError): inspect(self.root,self.run)
    def test_artifact_changed(self):
        (self.dist/'app.js').write_text('changed')
        with self.assertRaises(ValueError): inspect(self.root,self.run)
    def test_missing_stage(self):
        self.gate['stages'].pop(); self.save()
        with self.assertRaises(ValueError): inspect(self.root,self.run)
    def test_blocker_preserved(self):
        s = self.gate['stages'][-1]; p = Path(s['report'])
        p.write_text(json.dumps({'status':'BLOCKED','commit':self.snap['head']}))
        s.update(status='BLOCKED',report_status='BLOCKED',exit_code=1,report_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        self.gate['status']='NOT_VERIFIED'; self.save()
        self.assertEqual(inspect(self.root,self.run)[0],{'live-learning':'BLOCKED'})
    def test_rehearse(self):
        _,artifact,digest = inspect(self.root,self.run)
        rehearse(artifact,digest)
