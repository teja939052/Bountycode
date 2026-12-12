import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from bountyops import execute, save
from bountyops_candidates import TARGET, PROBE, generate, expected_ids
from bountyops_mutation import mutants, classify, run_mutation, RULES
from test_bountyops_candidates import BASE


class MutationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'repo'
        self.home = Path(temp.name) / 'history'
        self.output = self.home / 'mutations' / 'test'
        self.source = self.root / TARGET
        self.probe = self.root / PROBE
        self.source.parent.mkdir(parents=True)
        self.probe.parent.mkdir(parents=True)
        self.source.write_bytes(generate(BASE))
        self.probe.write_bytes((Path(__file__).parent / 'bountyops_repair_probe.mjs').read_bytes())
        for args in [('init','-q'), ('add','.'), ('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture')]:
            subprocess.run(['git',*args],cwd=self.root,check=True,timeout=15)
        self.log = Path(temp.name) / 'probe.json'

    def evidence(self, log, failed=False, incomplete=False):
        rows = [{'id':k,'passed':not (failed and k=='counterexample-0')} for k in sorted(expected_ids(8))]
        if incomplete: rows.pop()
        save(log,{'schema':1,'seed':42,'count':8,'results':rows})
        return {'status':'FAIL' if failed else 'PASS','exit_code':1 if failed else 0}

    def run_probe(self, runner=execute):
        return run_mutation(self.root,self.home,self.output,42,8,30,dict(os.environ),runner,save)

    def report(self):
        return json.loads((self.output/'mutation.json').read_text())

    def test_catalog_unique(self):
        source = self.source.read_bytes()
        catalog = mutants(source)
        self.assertEqual(len(catalog),12)
        self.assertEqual(len(set(catalog.values())),12)
        self.assertTrue(all(raw!=source for raw in catalog.values()))
        self.assertEqual(list(catalog),[rule[0] for rule in RULES])

    def test_unknown_source_blocks(self):
        self.source.write_bytes(BASE)
        with self.assertRaises(ValueError): self.run_probe()
        self.assertFalse(self.output.exists())

    def test_changed_verifier_blocks(self):
        self.probe.write_bytes(self.probe.read_bytes()+b'\n')
        with self.assertRaises(ValueError): self.run_probe()
        self.assertFalse(self.output.exists())

    def test_classify_complete(self):
        self.assertEqual(classify(self.log,self.evidence(self.log),42,8)[0],'SURVIVED')
        self.assertEqual(classify(self.log,self.evidence(self.log,True),42,8)[0],'KILLED')

    def test_incomplete_or_crash_not_killed(self):
        self.assertEqual(classify(self.log,self.evidence(self.log,True,True),42,8)[0],'INCONCLUSIVE')
        self.assertEqual(classify(self.log,{'status':'FAIL','exit_code':2},42,8)[0],'INCONCLUSIVE')
        self.assertEqual(classify(self.log,{'status':'TIMEOUT'},42,8)[0],'INCONCLUSIVE')

    def test_baseline_failure_blocks_score(self):
        def runner(name,argv,cwd,log,timeout,env,**kw): return self.evidence(log,True)
        self.assertEqual(self.run_probe(runner),1)
        self.assertEqual(self.report()['status'],'NOT_VERIFIED')
        self.assertEqual(self.report()['mutants'],[])
        self.assertIsNone(self.report()['score_percent'])

    def test_inconclusive_blocks_score(self):
        def runner(name,argv,cwd,log,timeout,env,**kw):
            return {'status':'TIMEOUT'} if name=='normalized-path-guard' else self.evidence(log,name!='baseline')
        self.assertEqual(self.run_probe(runner),1)
        self.assertEqual(self.report()['status'],'NOT_VERIFIED')
        self.assertIsNone(self.report()['score_percent'])
        self.assertEqual(self.report()['counts']['INCONCLUSIVE'],1)

    def test_all_killed(self):
        def runner(name,argv,cwd,log,timeout,env,**kw):
            self.assertNotIn('SUPABASE_DB_URL',env)
            self.assertEqual(Path(env['HOME']).parent,cwd)
            return self.evidence(log,name!='baseline')
        self.assertEqual(self.run_probe(runner),0)
        self.assertEqual(self.report()['score_percent'],100)
        self.assertEqual(self.report()['status'],'ALL_KILLED')

    def test_source_drift_blocks_score(self):
        def runner(name,argv,cwd,log,timeout,env,**kw):
            self.source.write_bytes(BASE)
            return self.evidence(log,name!='baseline')
        self.assertEqual(self.run_probe(runner),1)
        self.assertEqual(self.report()['status'],'NOT_VERIFIED')
        self.assertIsNone(self.report()['score_percent'])

    def test_interrupted(self):
        def runner(name,argv,cwd,log,timeout,env,**kw): return {'status':'INTERRUPTED'}
        self.assertEqual(self.run_probe(runner),1)
        self.assertEqual(self.report()['status'],'INTERRUPTED')
        self.assertIsNone(self.report()['score_percent'])

    @unittest.skipUnless(shutil.which('node'),'Node required for real mutation probe')
    def test_live_mutation(self):
        original=self.source.read_bytes()
        self.assertEqual(self.run_probe(),0)
        report=self.report()
        self.assertEqual(report['status'],'ALL_KILLED')
        statuses={r['id']:r['status'] for r in report['mutants']}
        self.assertEqual(statuses['normalized-path-guard'],'KILLED')
        self.assertEqual(statuses['drop-query'],'KILLED')
        self.assertEqual(statuses['return-state-drop-fragment'],'KILLED')
        self.assertTrue(all(v == 'KILLED' for v in statuses.values()))
        self.assertEqual(report['counts'],{'KILLED':12,'SURVIVED':0,'INCONCLUSIVE':0})
        self.assertEqual(report['score_percent'],100)
        self.assertEqual(report['ordinary_input_score_percent'],91.67)
        self.assertEqual(report['ordinary_input_survivors'],['origin-guard'])
        self.assertEqual(report['probe_revision'],3)
        self.assertEqual(report['survivor_review'],[])
        failures={r['id']:r['evidence']['failed'] for r in report['mutants']}
        self.assertEqual(failures['origin-guard'],['fault-parser-foreign-origin'])
        for mutation,case in [('raw-control-guard','contract-raw-tab'),
                              ('raw-network-path-guard','contract-network-same-origin'),
                              ('local-prefix-guard','contract-relative'),
                              ('case-sensitive-blocklist','contract-case-login'),
                              ('return-state-drop-fragment','return-state-0')]:
            self.assertIn(case,failures[mutation])
        self.assertEqual(report['counts']['INCONCLUSIVE'],0)
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(subprocess.check_output(['git','status','--porcelain'],cwd=self.root),b'')
