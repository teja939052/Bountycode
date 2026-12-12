import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bountyops import execute, save
from bountyops_candidates import (TARGET, PROBE, ORIGINAL, REPAIRED, FAILURES,
    digest, generate, expected_ids, probe_evidence, select_failure, run_candidate)
from bountyops_incidents import FRONT_SOURCES, FRONT_TEST

BASE = b'// Only local, non-auth application destinations may be restored after signing in.\nconst BASE="https://bountycode.invalid";\nexport function safeReturnTo(value:unknown):string {\n  if(typeof value!=="string" || !value.startsWith("/") || value.startsWith("//") || /[\\\\\\u0000-\\u001f\\u007f]/.test(value)) return "/dashboard";\n  try {\n    const url=new URL(value,BASE);\n    if(url.origin!==BASE || /^\\/(?:api|login|register|onboarding|forgot-password|reset-password)(?:\\/|$)/i.test(url.pathname) || /%2f|%5c/i.test(url.pathname))return "/dashboard";\n    return url.pathname+url.search+url.hash;\n  }catch{return "/dashboard";}\n}\nexport function returnState(location:{pathname:string;search:string;hash:string}){\n  return {returnTo:safeReturnTo(location.pathname+location.search+location.hash)};\n}\n'
RUN_ID = '20261211T115609Z-d5e45ca2'


class CandidateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'repo'
        self.home = Path(temp.name) / 'history'
        self.output = self.home / 'repairs' / 'test'
        self.run = self.home / 'discovery' / RUN_ID
        self.run.mkdir(parents=True)
        for p in FRONT_SOURCES | {PROBE}:
            file = self.root / p
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(BASE if p == TARGET else (Path(__file__).parent / 'bountyops_repair_probe.mjs').read_bytes() if p == PROBE else b'fixture')
        self.git('init', '-q')
        self.git('add', '.')
        self.git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture')
        commit = self.git('rev-parse','HEAD').strip()
        statuses = {k:'failed' for k in FAILURES} | {'other':'passed'}
        self.report = {'schema':1,'status':'NOT_VERIFIED','commit':commit,'seed':42,'cases_per_generator':8,
                       'source_unchanged':True,'source_hashes':{p:digest((self.root/p).read_bytes()) for p in FRONT_SOURCES},
                       'results':[{'name':'frontend-properties','outcome':'ASSERTION_FAIL','execution':{'status':'FAIL','exit_code':1},
                                   'evidence':{'complete':True,'successful':False,'assertions':3,'passed':1,'failures':[{'test':k} for k in FAILURES]}}]}
        save(self.run/'discovery.json', self.report)
        save(self.run/'frontend.json', {'success':False,'testResults':[{'name':str(self.root/FRONT_TEST),'status':'failed',
                                  'assertionResults':[{'fullName':k,'status':v} for k,v in statuses.items()]}]})
        self.log = self.home / 'probe.json'

    def git(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.root,text=True,timeout=15)

    def mock_probe(self, failed=(), *, missing=False, duplicate=False):
        rows = [{'id':k,'passed':k not in failed} for k in sorted(expected_ids(8))]
        if missing: rows.pop()
        if duplicate: rows[-1] = rows[0]
        save(self.log, {'schema':1,'seed':42,'count':8,'results':rows})
        return {'status':'FAIL' if failed else 'PASS','exit_code':1 if failed else 0}

    def run_rule(self, runner=execute):
        return run_candidate(self.root,self.home,self.output,RUN_ID,30,dict(os.environ),runner,save)

    def test_exact_rule(self):
        self.assertEqual(digest(BASE), ORIGINAL)
        self.assertEqual(digest(generate(BASE)), REPAIRED)
        with self.assertRaises(ValueError): generate(BASE+b'\n')

    def test_probe_pass_and_fail(self):
        self.assertEqual(probe_evidence(self.log,self.mock_probe(),42,8)['passed'],56)
        self.assertEqual(probe_evidence(self.log,self.mock_probe({'counterexample-0'}),42,8)['failed'],['counterexample-0'])

    def test_strengthened_probe_rejects_legacy_case_inventory(self):
        rows = [{'id': k, 'passed': True} for k in sorted(expected_ids(8))
                if not k.startswith(('contract-', 'return-state-'))]
        save(self.log, {'schema':1,'seed':42,'count':8,'results':rows})
        with self.assertRaises(ValueError):
            probe_evidence(self.log, {'status':'PASS','exit_code':0},42,8)

    def test_changed_independent_verifier_blocks_candidate(self):
        with (self.root/PROBE).open('ab') as f: f.write(b'\n')
        with self.assertRaises(ValueError): self.run_rule()
        self.assertFalse(self.output.exists())

    def test_unrelated_new_contract_failure_blocks_candidate(self):
        def runner(name,argv,cwd,log,timeout,env,**kwargs):
            result = self.mock_probe({f'counterexample-{i}' for i in range(4)} | {'contract-relative'})
            shutil.copyfile(self.log,log)
            return result
        self.assertEqual(self.run_rule(runner),1)
        self.assertFalse((self.output/'candidate.patch').exists())
        self.assertIn('unrelated',json.loads((self.output/'candidate.json').read_text())['reason'])

    def test_probe_incomplete(self):
        with self.assertRaises(ValueError): probe_evidence(self.log,self.mock_probe(missing=True),42,8)

    def test_probe_duplicate(self):
        with self.assertRaises(ValueError): probe_evidence(self.log,self.mock_probe(duplicate=True),42,8)

    def test_probe_wrong_config_or_process(self):
        execution=self.mock_probe()
        with self.assertRaises(ValueError): probe_evidence(self.log,execution,43,8)
        with self.assertRaises(ValueError): probe_evidence(self.log,{'status':'TIMEOUT','exit_code':None},42,8)

    def test_select_failure(self):
        obs, hashes=select_failure(self.root,self.home,RUN_ID)
        self.assertEqual(obs['config'],{'seed':42,'cases':8})
        self.assertNotIn(TARGET,hashes)

    def test_changed_test_blocks(self):
        (self.root/FRONT_TEST).write_text('changed')
        with self.assertRaises(ValueError): self.run_rule()
        self.assertFalse(self.output.exists())

    def test_unrecognized_source_blocks(self):
        (self.root/TARGET).write_bytes(BASE+b'\n')
        with self.assertRaises(ValueError): self.run_rule()
        self.assertFalse(self.output.exists())

    def test_bad_run_id_and_tampered_summary(self):
        with self.assertRaises(ValueError): select_failure(self.root,self.home,'../bad')
        self.report['results'][0]['evidence']['passed']=2
        save(self.run/'discovery.json',self.report)
        with self.assertRaises(ValueError): self.run_rule()

    def test_false_pass_does_not_export(self):
        def runner(name,argv,cwd,log,timeout,env,**kwargs):
            result=self.mock_probe()
            shutil.copyfile(self.log,log)
            return result
        self.assertEqual(self.run_rule(runner),1)
        self.assertFalse((self.output/'candidate.patch').exists())
        self.assertEqual(json.loads((self.output/'candidate.json').read_text())['status'],'NOT_VERIFIED')

    def test_failed_candidate_does_not_export(self):
        def runner(name,argv,cwd,log,timeout,env,**kwargs):
            result=self.mock_probe({f'counterexample-{i}' for i in range(4)})
            shutil.copyfile(self.log,log)
            self.assertNotIn('SUPABASE_DB_URL',env)
            self.assertNotEqual(env['HOME'],os.environ.get('HOME'))
            return result
        self.assertEqual(self.run_rule(runner),1)
        self.assertFalse((self.output/'candidate.patch').exists())

    @unittest.skipUnless(shutil.which('node'), 'Node required for live pure-function verifier')
    def test_live_candidate_and_patch(self):
        self.assertEqual(self.run_rule(),1)  # review-only, not authorization
        data=json.loads((self.output/'candidate.json').read_text())
        self.assertEqual(data['status'],'CANDIDATE_REVIEW')
        self.assertEqual(data['results'][1]['evidence']['passed'],56)
        self.assertEqual((self.root/TARGET).read_bytes(),BASE)
        self.git('apply','--check',str(self.output/'candidate.patch'))

    @unittest.skipUnless(shutil.which('node'), 'Node required for live pure-function verifier')
    def test_live_replay_current_repaired(self):
        (self.root/TARGET).write_bytes(generate(BASE))
        self.assertEqual(self.run_rule(),0)
        data=json.loads((self.output/'candidate.json').read_text())
        self.assertEqual(data['status'],'REPLAY_VERIFIED')
        self.assertFalse((self.output/'candidate.patch').exists())
        self.assertEqual((self.root/TARGET).read_bytes(),generate(BASE))
