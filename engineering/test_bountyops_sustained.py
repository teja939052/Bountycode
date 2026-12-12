import unittest
from unittest.mock import Mock, patch
import bountyops_sustained as s

OK = {'status':200,'pass':True,'reason':None,'ms':2}
BAD = {'status':429,'pass':False,'reason':'response-contract','ms':3}

class SustainedTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(s.PLANS, {'health':(16,20,1),'identity':(4,12,5)})
        for kind, accounts in [('unknown',()),('health',[{}]),('identity',())]:
            with self.assertRaises(ValueError): s.stage(kind, Mock(), accounts)
    def test_health_all_batches(self):
        with patch.object(s,'request',return_value=OK) as request, patch.object(s.time,'sleep') as sleep:
            r=s.stage('health',Mock())
        self.assertEqual((r['status'],r['passed'],len(r['batches']),request.call_count,sleep.call_count),('PASS',320,20,320,19))
    def test_identity_alternates(self):
        a,b={'id':'a'},{'id':'b'}
        with patch.object(s,'request',return_value=OK) as request, patch.object(s.time,'sleep'):
            r=s.stage('identity',Mock(),[a,b])
        self.assertEqual((r['status'],r['passed']),('PASS',48))
        self.assertEqual(sum(c.args[1] is a for c in request.call_args_list),24)
    def test_failure_stops_no_retry(self):
        with patch.object(s,'request',return_value=BAD) as request, patch.object(s.time,'sleep') as sleep:
            r=s.stage('health',Mock())
        self.assertEqual((r['status'],r['completed'],r['http_statuses']),('NOT_VERIFIED',16,{'429':16}))
        self.assertEqual(request.call_count,16);sleep.assert_not_called()
    def test_overrun_stops(self):
        with patch.object(s,'request',return_value=OK), patch.object(s.time,'monotonic',side_effect=[0,0,2,2]),patch.object(s.time,'sleep') as sleep:
            r=s.stage('health',Mock())
        self.assertEqual((r['status'],r['batch_overruns'],r['completed']),('NOT_VERIFIED',1,16));sleep.assert_not_called()
    def test_failure_before_registration(self):
        with patch.object(s,'stage',return_value={'status':'NOT_VERIFIED','passed':0,'requested':320,'p95_ms':1,'requests_per_second':1,'batch_overruns':0}),patch.object(s,'register_accounts') as register:
            r=s.audit(Mock())
        self.assertEqual(r['status'],'NOT_VERIFIED');register.assert_not_called()
    def test_success(self):
        def row(kind,*args):
            return {'status':'PASS','passed':1,'requested':1,'p95_ms':2,'requests_per_second':1,'batch_overruns':0}
        with patch.object(s,'stage',side_effect=row) as stage,patch.object(s,'register_accounts',return_value=[{},{}]) as register:
            r=s.audit(Mock())
        self.assertEqual(r['status'],'PASS');self.assertEqual(stage.call_count,2);register.assert_called_once()
    def test_lost_ownership(self):
        with patch.object(s,'stage') as stage:
            r=s.audit(Mock(side_effect=ValueError('secret')))
        self.assertEqual(r['status'],'NOT_VERIFIED');stage.assert_not_called();self.assertNotIn('secret',str(r))
