import unittest,tempfile,pathlib,zipfile,hashlib,json
from check_delivery import validate,Invalid,ROOT

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=pathlib.Path(self.tmp.name)/'return.zip'
        self.scope=json.loads((ROOT/'work-orders.json').read_text());self.lock=json.loads((ROOT/'source-lock.json').read_text());self.rel=self.scope['scopes']['TW5-01'][0]
        self.blob=next(x['git_blob_sha1'] for x in self.lock['files'] if x['path']=='baseline-source/'+self.rel)
        self.payload=b'# candidate replacement\n';self.manifest={'schema_version':1,'work_order':'TW5-01','base_commit':self.scope['base_commit'],'review_status':'CANDIDATE_UNPUBLISHED','test_status':'UNRUN','changes':[{'path':self.rel,'base_blob_sha1':self.blob,'sha256':hashlib.sha256(self.payload).hexdigest()}]}
    def tearDown(self):self.tmp.cleanup()
    def build(self,*,extra=(),omit=()):
        with zipfile.ZipFile(self.path,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('manifest.json',json.dumps(self.manifest))
            for n in ['REPORT.md','TESTS.md','CONTRACT_GAPS.md']:
                if n not in omit:z.writestr('reports/'+n,'not an actual product test')
            for c in self.manifest['changes']:z.writestr('changes/'+c['path'],self.payload)
            for n,data in extra:z.writestr(n,data)
    def test_valid(self):self.build();self.assertEqual(validate(self.path)['changed_files'],1)
    def test_blocked(self):self.manifest['changes']=[];self.manifest['review_status']='BLOCKED';self.build();self.assertEqual(validate(self.path)['changed_files'],0)
    def test_traversal(self):
        self.build(extra=[('../escape','x')]);self.assertRaises(Invalid,validate,self.path)
    def test_bad_hash(self):
        self.manifest['changes'][0]['sha256']='0'*64;self.build();self.assertRaises(Invalid,validate,self.path)
    def test_wrong_base(self):
        self.manifest['base_commit']='0'*40;self.build();self.assertRaises(Invalid,validate,self.path)
    def test_wrong_blob(self):
        self.manifest['changes'][0]['base_blob_sha1']='0'*40;self.build();self.assertRaises(Invalid,validate,self.path)
    def test_out_of_scope(self):
        self.manifest['changes'][0]['path']=self.scope['scopes']['TW5-05'][0];self.build();self.assertRaises(Invalid,validate,self.path)
    def test_unlisted_change(self):
        self.build(extra=[('changes/secret.py','oops')]);self.assertRaises(Invalid,validate,self.path)
    def test_missing_report(self):
        self.build(omit=['TESTS.md']);self.assertRaises(Invalid,validate,self.path)
    def test_fake_approval(self):
        self.manifest['review_status']='APPROVED';self.build();self.assertRaises(Invalid,validate,self.path)
    def test_case_collision(self):
        self.build(extra=[('reports/report.md','x')]);self.assertRaises(Invalid,validate,self.path)
if __name__=='__main__': unittest.main(verbosity=2)
