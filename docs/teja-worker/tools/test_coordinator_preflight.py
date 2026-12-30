import hashlib,json,pathlib,shutil,subprocess,tempfile,unittest,zipfile
from coordinator_preflight import inspect
KIT=pathlib.Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); root=pathlib.Path(self.temp.name);self.repo=root/'repo';self.repo.mkdir();self.kit=root/'kit';self.kit.mkdir();(self.kit/'tools').mkdir();shutil.copy(KIT/'tools/check_delivery.py',self.kit/'tools/check_delivery.py')
        self.git('init','-q');self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid');self.paths=['a.py','b.py'];self.blobs={}
        for p in self.paths:(self.repo/p).write_text('old '+p+'\n')
        self.git('add','.');self.git('commit','-qm','base');self.base=self.git('rev-parse','HEAD')
        for p in self.paths:self.blobs[p]=self.git('rev-parse','HEAD:'+p)
        self.scopes={'TW-01':['a.py'],'TW-02':['b.py'],'TW-03':['a.py']};(self.kit/'work-orders.json').write_text(json.dumps({'base_commit':self.base,'scopes':self.scopes}));self.write_lock();self.root=root
    def tearDown(self):self.temp.cleanup()
    def git(self,*args):return subprocess.check_output(['git','-C',str(self.repo),*args],text=True).strip()
    def write_lock(self):
        (self.kit/'source-lock.json').write_text(json.dumps({'base_commit':self.base,'files':[{'path':'baseline-source/'+p,'git_blob_sha1':h,'source_ref':self.base} for p,h in self.blobs.items()]}))
    def archive(self,order,path,n='delivery'):
        a=self.root/(n+'.zip');b=b'new candidate\n';m={'schema_version':1,'work_order':order,'base_commit':self.base,'review_status':'CANDIDATE_UNPUBLISHED','test_status':'UNRUN','changes':[{'path':path,'base_blob_sha1':self.blobs[path],'sha256':hashlib.sha256(b).hexdigest()}]}
        with zipfile.ZipFile(a,'w') as z:
            z.writestr('manifest.json',json.dumps(m));z.writestr('changes/'+path,b)
            for f in ['REPORT.md','TESTS.md','CONTRACT_GAPS.md']:z.writestr('reports/'+f,'fixture report')
        return a
    def test_disjoint(self):
        r=inspect(self.kit,self.repo,[self.archive('TW-01','a.py','a'),self.archive('TW-02','b.py','b')]);self.assertEqual(r['total_changed_paths'],2);self.assertFalse(r['integration_ready'])
    def test_duplicate_order(self):
        with self.assertRaisesRegex(ValueError,'duplicate work order'):inspect(self.kit,self.repo,[self.archive('TW-01','a.py','a'),self.archive('TW-01','a.py','b')])
    def test_collision(self):
        with self.assertRaisesRegex(ValueError,'path collision'):inspect(self.kit,self.repo,[self.archive('TW-01','a.py','a'),self.archive('TW-03','a.py','b')])
    def test_dirty(self):
        (self.repo/'a.py').write_text('dirty');
        with self.assertRaisesRegex(ValueError,'dirty'):inspect(self.kit,self.repo,[self.archive('TW-01','a.py')])
    def test_stale_head(self):
        (self.repo/'a.py').write_text('other');self.git('add','.');self.git('commit','-qm','another commit');
        with self.assertRaisesRegex(ValueError,'pinned baseline'):inspect(self.kit,self.repo,[self.archive('TW-01','a.py')])
    def test_blob_mismatch(self):
        self.blobs['a.py']='0'*40;self.write_lock()
        with self.assertRaisesRegex(ValueError,'current Git blob differs'):inspect(self.kit,self.repo,[self.archive('TW-01','a.py')])
if __name__=='__main__':unittest.main(verbosity=2)
