import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from bountyops_browser import ROUTES, COUNTERS, valid_results, audit


def sample():
    return {'schema':'bountyops.browser-worker/v1','results':[dict(route=r,finalPath='/login' if i>=7 else r,rendered=True,status='PASS',**dict.fromkeys(COUNTERS,0)) for i,r in enumerate(ROUTES)]}


class BrowserTests(unittest.TestCase):
    def test_pass(self):
        self.assertTrue(valid_results(sample()))
    def test_missing_route(self):
        d=sample();d['results'].pop();self.assertFalse(valid_results(d))
    def test_duplicate_route(self):
        d=sample();d['results'][1]=d['results'][0];self.assertFalse(valid_results(d))
    def test_protected_route(self):
        d=sample();d['results'][8]['finalPath']='/dashboard';self.assertFalse(valid_results(d))
    def test_demo_redirect(self):
        d=sample()
        d['results'][7]['finalPath']='/demo/journey'
        self.assertFalse(valid_results(d))
    def test_error_counters(self):
        for counter in COUNTERS[:5]:
            d=sample();d['results'][0][counter]=1;self.assertFalse(valid_results(d))
    def test_render_required(self):
        d=sample();d['results'][0]['rendered']=False;self.assertFalse(valid_results(d))
    def test_runtime_block(self):
        with tempfile.TemporaryDirectory() as tmp,patch('bountyops_browser.runtime_audit',return_value={'status':'NOT_VERIFIED'}),patch('bountyops_browser.worker') as worker:
            self.assertEqual(audit(Path(tmp))['status'],'NOT_VERIFIED');worker.assert_not_called()
    def test_runtime_change(self):
        a=dict(status='PASS',processes={'backend':1},index_sha256='x');b=dict(a,processes={'backend':2})
        with tempfile.TemporaryDirectory() as tmp,patch('bountyops_browser.runtime_audit',side_effect=[a,b]),patch('bountyops_browser.inputs',return_value={}),patch('bountyops_browser.worker',return_value=sample()):
            self.assertEqual(audit(Path(tmp))['status'],'NOT_VERIFIED')
    def test_full_contract(self):
        a=dict(status='PASS',processes={'backend':1},index_sha256='x')
        with tempfile.TemporaryDirectory() as tmp,patch('bountyops_browser.runtime_audit',return_value=a),patch('bountyops_browser.inputs',return_value={}),patch('bountyops_browser.worker',return_value=sample()):
            self.assertEqual(audit(Path(tmp))['status'],'PASS')
