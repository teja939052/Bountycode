import unittest
from unittest.mock import Mock, patch
import bountyops_load as l


class LoadTests(unittest.TestCase):
    def test_percentiles(self):
        self.assertEqual(l.percentile(list(range(1,21)),.95),19)
        self.assertIsNone(l.percentile([], .5))
    def test_fixed_bounds(self):
        for args in [('health',5000,5000),('other',1,16),('identity',4,16),('health',1,16,[{}])]:
            with self.assertRaises(ValueError): l.stage(*args)
    def test_stage_success(self):
        with patch.object(l,'request',return_value={'status':200,'pass':True,'reason':None,'ms':2}):
            r=l.stage('health',4,16)
        self.assertEqual((r['status'],r['completed'],r['p95_ms']),('PASS',16,2))
    def test_stage_failure(self):
        with patch.object(l,'request',return_value={'status':429,'pass':False,'reason':'response-contract','ms':3}):
            r=l.stage('identity',4,16,[{},{}])
        self.assertEqual((r['status'],r['http_statuses']),('NOT_VERIFIED',{'429':16}))
    def test_identity_mismatch(self):
        with patch.object(l.http.client,'HTTPConnection') as connection:
            response=connection.return_value.getresponse.return_value
            response.status=200; response.getheader.return_value='application/json'
            response.read.return_value=b'{"id":"other","email":"a","plan":"free","is_admin":false}'
            r=l.request('identity',{'id':'a','email':'a','token':'secret'})
        self.assertFalse(r['pass']); self.assertNotIn('secret',str(r))
    def test_identity_success(self):
        with patch.object(l.http.client,'HTTPConnection') as connection:
            response=connection.return_value.getresponse.return_value
            response.status=200; response.getheader.return_value='application/json'
            response.read.return_value=b'{"id":"a","email":"a","plan":"free","is_admin":false}'
            self.assertTrue(l.request('identity',{'id':'a','email':'a','token':'secret'})['pass'])
        connection.assert_called_once_with('127.0.0.1',8000,timeout=10)
    def test_failure_stops_before_registration(self):
        with patch.object(l,'stage',return_value={'status':'NOT_VERIFIED','passed':0,'p95_ms':1,'requests_per_second':1}) as stage, patch.object(l,'client') as client:
            r=l.audit(Mock())
        self.assertEqual(r['status'],'NOT_VERIFIED'); stage.assert_called_once(); client.assert_not_called()
    def test_lost_owner_stops(self):
        with patch.object(l,'stage') as stage:
            r=l.audit(Mock(side_effect=ValueError('private')))
        self.assertEqual(r['status'],'NOT_VERIFIED');stage.assert_not_called();self.assertNotIn('private',str(r))
