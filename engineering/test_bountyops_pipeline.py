import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch, AsyncMock

import bountyops_pipeline as p
from bountyops_gate import build_result, evidence, Stage, verdict


def save(path, data):
    path.write_text(json.dumps(data))


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.base=Path(temp.name);self.root=self.base/'repo';self.root.mkdir()
        self.git('init','-q'); (self.root/'frontend').mkdir()
        (self.root/'.gitignore').write_text('frontend/dist/\n')
        self.git('add','.');self.git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','baseline')
        self.out=self.base/'pipeline';self.out.mkdir()
        self.artifact=self.out/'build/dist';self.artifact.mkdir(parents=True)
        (self.artifact/'index.html').write_text('new');(self.artifact/'main.js').write_text('new js')
        bundle=self.out/'build/bundle-report.html';bundle.write_text('report')
        self.validation=build_result(self.artifact,bundle)
        save(self.out/'build/result.json',{'status':'PASS','commit':self.git('rev-parse','HEAD'),'validation':self.validation})
        self.dist=self.root/'frontend/dist'; self.dist.mkdir();(self.dist/'index.html').write_text('old')
    def git(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.root,text=True).strip()
    def test_plan_keeps_all_original_stages(self):
        plan=p.pipeline_plan(self.root,self.out,{},Mock(),save,self.git,Mock(),600,True,'secret')
        self.assertEqual([s.name for s in plan],['kernel','baseline','frontend-build','discovery-20261211','discovery-42','race-4','race-8','faults','mutation-20261211','mutation-42','npm-audit','interfaces','schema','live-core','live-learning'])
    def test_artifact_verified(self):
        self.assertEqual(p.verified_build(self.out,self.git('rev-parse','HEAD')),(self.artifact,self.validation['artifact_sha256']))
        (self.artifact/'main.js').write_text('changed')
        with self.assertRaises(ValueError):p.verified_build(self.out,self.git('rev-parse','HEAD'))
    def test_preview_restores_old_dist(self):
        with patch.object(p,'require_free_ports'):
            with p.preview_artifact(self.root,self.artifact,self.validation['artifact_sha256']):
                self.assertEqual((self.dist/'index.html').read_text(),'new')
            self.assertEqual((self.dist/'index.html').read_text(),'old')
            self.assertFalse(list(self.dist.parent.glob('.bountyops-preview-*')))
    def test_preview_restores_on_failure(self):
        with patch.object(p,'require_free_ports'):
            with self.assertRaises(RuntimeError):
                with p.preview_artifact(self.root,self.artifact,self.validation['artifact_sha256']):
                    raise RuntimeError('failure')
        self.assertEqual((self.dist/'index.html').read_text(),'old')
    def test_preview_mutation_detected(self):
        with patch.object(p,'require_free_ports'):
            with self.assertRaises(ValueError):
                with p.preview_artifact(self.root,self.artifact,self.validation['artifact_sha256']):
                    (self.dist/'main.js').write_text('changed')
        self.assertEqual((self.dist/'index.html').read_text(),'old')
    def test_tracked_dist_blocked(self):
        self.git('add','-f','frontend/dist/index.html')
        with self.assertRaises(ValueError):p.ignored_dist(self.root)
    def test_unignored_dist_blocked(self):
        (self.root/'.gitignore').write_text('')
        with self.assertRaises(ValueError):p.ignored_dist(self.root)
    def fake_session(self,root,output,save,**kw):
        self.assertEqual(kw['db_password'],'secret')
        output.mkdir()
        reports=['runtime','learning'] if kw['with_learning'] else ['runtime','browser','student','load','sustained']
        for name in reports:save(output/(name+'.json'),{'status':'PASS'})
        result={'status':'PASS','cleanup':{'frontend':'STOPPED','backend':'STOPPED'}}
        save(output/'session.json',result);return result
    def test_live_core_binds_child_evidence(self):
        target=self.out/'live-core'
        with patch.object(p,'require_free_ports'),patch.object(p,'session_run',side_effect=self.fake_session):
            self.assertEqual(p.live_stage(self.root,self.out,target,self.git,save,'secret',False),0)
        report,_=evidence(target/'result.json',self.git('rev-parse','HEAD'))
        self.assertEqual(len(report['child_evidence']),6)
        (target/'session/student.json').write_text('{}')
        with self.assertRaises(ValueError):evidence(target/'result.json',self.git('rev-parse','HEAD'))
    def test_empty_catalog_blocks(self):
        def blocked(root,output,save,**kw):
            result=self.fake_session(root,output,save,**kw)
            result['status']='NOT_VERIFIED';save(output/'session.json',result)
            save(output/'learning.json',{'status':'NOT_VERIFIED','checks':[{'status':'BLOCKED'}]});return result
        target=self.out/'live-learning'
        with patch.object(p,'require_free_ports'),patch.object(p,'session_run',side_effect=blocked):
            self.assertEqual(p.live_stage(self.root,self.out,target,self.git,save,'secret',True),1)
        self.assertEqual(json.loads((target/'result.json').read_text())['status'],'BLOCKED')
    def test_missing_child_cannot_pass(self):
        def missing(root,output,save,**kw):
            result=self.fake_session(root,output,save,**kw);(output/'browser.json').unlink();return result
        target=self.out/'live-core'
        with patch.object(p,'require_free_ports'),patch.object(p,'session_run',side_effect=missing):
            self.assertEqual(p.live_stage(self.root,self.out,target,self.git,save,'secret',False),1)
    def test_bad_build_blocks_session(self):
        (self.artifact/'main.js').write_text('bad')
        with patch.object(p,'session_run') as run:
            self.assertEqual(p.live_stage(self.root,self.out,self.out/'live-core',self.git,save,'secret',False),1)
            run.assert_not_called()
    def test_review_status_preserved(self):
        for status in ('BLOCKED','REVIEW_REQUIRED'):
            self.assertEqual(verdict(Stage('x',self.out,Mock()),1,{'status':status}),status)
    def test_schema_drift_remains_review(self):
        report={'status':'REVIEW_REQUIRED','tables':{'a':{'orm':['x']}},'issues':[]}
        with patch.object(p,'schema_audit',return_value=report),patch.object(p,'live_columns',new=AsyncMock(return_value={'a':['x']})):
            self.assertEqual(p.schema_stage(self.root,self.out/'schema',self.git,save,'secret'),1)
    def test_interface_findings_remain_review(self):
        with patch.object(p,'interfaces_audit',return_value={'status':'REVIEW_REQUIRED'}):
            self.assertEqual(p.interface_stage(self.root,self.out/'interfaces',self.git,save),1)
